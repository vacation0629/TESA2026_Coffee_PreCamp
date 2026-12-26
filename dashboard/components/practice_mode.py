from __future__ import annotations

from dataclasses import replace
from typing import Any

import pandas as pd
import streamlit as st

from dashboard import v3_config
from dashboard.components.bid_plans import price_columns, render_plan_choices
from dashboard.components.breakdown_chart import render_cohort_breakdown
from dashboard.components.kpi_card import render_kpi_row
from dashboard.matching import requirement_summary
from dashboard.planning import Candidate, PlannedBid, PlanningSnapshot
from dashboard.practice_market import PracticeFill, PracticeMarket, practice_price_index

_GAME_KEY = f"practice_game_{v3_config.DASHBOARD_VERSION}"

def _stock_chart(lots: list[dict[str, Any]]) -> None:
    inventory = pd.DataFrame([
        {"Lot": lot["lot_id"].removeprefix("LOT_").replace("_", " ").title(),
         "Available sacks": lot["remaining_sacks"]}
        for lot in lots
    ])
    render_cohort_breakdown(inventory, "Lot", "Available sacks", agg_fn="sum", title="Available inventory")


def _set_draft(rows: list[dict[str, Any]]) -> None:
    st.session_state["practice_draft"] = rows
    st.session_state["practice_editor_version"] = st.session_state.get("practice_editor_version", 0) + 1


def _edit_bids(market: PracticeMarket, eligible: dict[str, dict[str, Candidate]]) -> list[dict[str, Any]]:
    if not eligible:
        st.caption("No eligible stock is available this round.")
        return []
    bids = []
    removed = None
    buyer_options = list(eligible)
    version = st.session_state["practice_editor_version"]
    for index, row in enumerate(st.session_state["practice_draft"]):
        key = f"practice_bid_{version}_{index}"
        buyer_col, lot_col, sacks_col, price_col, remove_col = st.columns([1.55, 1.7, 0.8, 1.15, 0.8])
        with buyer_col:
            buyer_default = buyer_options.index(row["buyer_id"]) if row["buyer_id"] in eligible else 0
            buyer_id = st.selectbox("Buyer", buyer_options, index=buyer_default, key=f"{key}_buyer")
        with lot_col:
            lot_options = list(eligible[buyer_id])
            lot_default = lot_options.index(row["lot_id"]) if row["lot_id"] in eligible[buyer_id] else 0
            lot_id = st.selectbox("Lot", lot_options, index=lot_default, key=f"{key}_{buyer_id}_lot")
        item = eligible[buyer_id][lot_id]
        max_sacks = min(market.round_cap, item.match.stock)
        with sacks_col:
            sacks = st.number_input(
                "Sacks", min_value=1, max_value=max_sacks, value=min(row["sacks"], max_sacks),
                key=f"{key}_{lot_id}_sacks",
            )
        with price_col:
            same_match = item.key == (row["buyer_id"], row["lot_id"])
            latest = item.price.thb_per_kg if item.price else None
            default_price = row["price_per_kg"] if same_match else latest
            price = st.number_input(
                "Your price (THB/kg)", min_value=0.01, value=default_price, step=0.01, format="%.2f",
                key=f"{key}_{buyer_id}_{lot_id}_price",
                help=item.price.source if item.price else "Enter the offer price.",
            )
        with remove_col:
            if st.button("Remove", key=f"{key}_remove", help=f"Remove bid {index + 1}."):
                removed = index
        bids.append({"buyer_id": buyer_id, "lot_id": lot_id, "sacks": sacks, "price_per_kg": price})
    if removed is not None:
        bids.pop(removed)
        _set_draft(bids)
        st.rerun()
    return bids


def _render_draft(market: PracticeMarket, snapshot: PlanningSnapshot) -> None:
    lots, buyers = snapshot.lots, snapshot.buyers
    buyer_ids = [buyer["buyer_id"] for buyer in buyers]
    previous_buyers = st.session_state.get("practice_selected_buyers", buyer_ids[:1])
    selected_ids = st.multiselect(
        "Buyer IDs", buyer_ids, default=[buyer_id for buyer_id in previous_buyers if buyer_id in buyer_ids],
        key="practice_buyers", help="Changing buyers loads a fresh Most sacks draft.",
    )
    st.session_state["practice_selected_buyers"] = selected_ids
    selected = [buyer for buyer in buyers if buyer["buyer_id"] in selected_ids]
    options = v3_config.plan_snapshot(replace(snapshot, buyers=selected))
    picked = render_plan_choices(options, "practice_plans", "Use")
    scope = market.round_number, tuple(sorted(selected_ids))
    if picked or st.session_state.get("practice_draft_scope") != scope:
        plan = picked or (options.plans[0] if options.plans else None)
        _set_draft([bid.draft_row() for bid in plan.bids] if plan else [])
        st.session_state["practice_draft_scope"] = scope
        st.session_state["practice_draft_goal"] = plan.goals[0] if plan else None

    active_buyers = {buyer["buyer_id"] for buyer in selected if buyer["demand_sacks"]}
    eligible: dict[str, dict[str, Candidate]] = {}
    for item in options.candidates.values():
        if item.match.buyer_id in active_buyers:
            eligible.setdefault(item.match.buyer_id, {})[item.match.lot_id] = item

    editor_column, stock_column = st.columns([1.8, 1])
    with editor_column:
        st.subheader("Bid draft")
        if st.session_state.get("practice_draft_goal"):
            st.caption(f"Loaded from {st.session_state['practice_draft_goal']}")
        if len(selected) == 1:
            st.caption(requirement_summary(selected[0]))
        rows = _edit_bids(market, eligible)
        st.caption(f"{sum(row['sacks'] for row in rows)} of {market.round_cap} sacks in draft")
        send_col, add_col, pass_col = st.columns([1.55, 1, 1])
        with send_col:
            sent = st.button("Send practice bids", type="primary", disabled=not rows)
        with add_col:
            add = st.button("Add bid", disabled=not eligible or len(rows) >= market.round_cap)
        with pass_col:
            passed = st.button("Pass round")
        if add:
            item = next(item for item in options.candidates.values() if item.match.buyer_id in active_buyers)
            _set_draft([*rows, PlannedBid(item, 1).draft_row()])
            st.rerun()
        if sent:
            try:
                market.submit(rows)
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()
        if passed:
            market.pass_round()
            st.rerun()

    with stock_column:
        _stock_chart(lots)

    with st.expander("Buyer requirements and matching lots"):
        for buyer in selected:
            st.write(buyer["buyer_id"], requirement_summary(buyer))
        candidates = [
            {"Buyer": item.match.buyer_id, "Lot": item.match.lot_id, "Available sacks": item.match.stock,
             **price_columns(item)}
            for item in options.candidates.values()
        ]
        if candidates:
            st.dataframe(candidates, hide_index=True, use_container_width=True)
        else:
            st.caption("Select a buyer with eligible stock to show matching lots.")


def _average_spread(fills: list[PracticeFill]) -> str:
    fills = [fill for fill in fills if fill.sacks_sold]
    sold = sum(fill.sacks_sold for fill in fills)
    if not sold or any(not fill.reference_value for fill in fills):
        return "—"
    weighted = sum(
        fill.sacks_sold * (fill.bid.price_per_kg / fill.reference_value - 1)
        for fill in fills
    )
    return f"{100 * weighted / sold:+.2f}%"


def _render_pending(market: PracticeMarket, lots: list[dict[str, Any]]) -> None:
    st.info("Bids submitted for practice. Enter the filled sacks to settle this round.")
    details, stock_column = st.columns([1.8, 1])
    with details:
        st.subheader("Record fills")
        quantities = []
        for index, (bid, maximum) in enumerate(zip(market.pending, market.suggested_fills()), start=1):
            description, fill = st.columns([2.4, 1])
            with description:
                st.write(f"**{bid.buyer_id} · {bid.lot_id}**")
                st.caption(f"{bid.sacks} submitted · {bid.price_per_kg:,.2f} THB/kg")
            with fill:
                quantities.append(st.number_input(
                    f"Filled sacks for bid {index}", min_value=0, max_value=bid.sacks,
                    value=maximum, key=f"practice_fills_{market.round_number}_{index}",
                ))
        if st.button("Record fills", type="primary"):
            try:
                market.record_fills(quantities)
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()
    with stock_column:
        _stock_chart(lots)


def _render_results(market: PracticeMarket, lots: list[dict[str, Any]]) -> None:
    fills = market.history[market.round_number]
    sold = sum(fill.sacks_sold for fill in fills)
    if fills:
        st.success(f"Round {market.round_number} settled · {sold} sacks sold")
    else:
        st.info(f"Round {market.round_number} passed.")
    if market.complete:
        st.subheader("Simulation complete")
        if st.button("Start new simulation", type="primary"):
            st.session_state[_GAME_KEY] = PracticeMarket()
            st.session_state.pop("practice_draft_scope", None)
            st.rerun()
    elif st.button("Next round", type="primary"):
        market.advance()
        st.rerun()

    results_column, stock_column = st.columns([1.8, 1])
    with results_column:
        if fills:
            st.subheader("Bid results")
            st.dataframe([
                {"Buyer": fill.bid.buyer_id, "Lot": fill.bid.lot_id, "Offered": fill.bid.sacks,
                 "Sold": fill.sacks_sold, "Your price (THB/kg)": fill.bid.price_per_kg,
                 "Lot reference (THB/kg)": fill.reference_value, "Result": fill.outcome}
                for fill in fills
            ], hide_index=True, use_container_width=True)
        with st.expander("Round history", expanded=market.complete):
            st.dataframe([
                {"Round": round_number, "Offered": sum(fill.bid.sacks for fill in results),
                 "Sold": sum(fill.sacks_sold for fill in results), "Spread vs reference": _average_spread(results)}
                for round_number, results in market.history.items()
            ], hide_index=True, use_container_width=True)
    with stock_column:
        _stock_chart(lots)


def render_practice() -> None:
    if _GAME_KEY not in st.session_state:
        st.session_state[_GAME_KEY] = PracticeMarket()
        st.session_state.pop("practice_draft_scope", None)
    market = st.session_state[_GAME_KEY]
    snapshot = market.snapshot()
    all_fills = [fill for fills in market.history.values() for fill in fills]
    render_kpi_row([
        {"label": "Round", "value": f"{market.round_number} / {market.round_count}"},
        {"label": "Sack limit per round", "value": market.round_cap},
        {"label": "Demo price index", "value": f"{practice_price_index(market.round_number):.0%}",
         "help": "The mock price history changes with this round’s index."},
        {"label": "Sold / in stock", "value": f"{sum(fill.sacks_sold for fill in all_fills)} / {sum(market.stock.values())}"},
        {"label": "Avg. spread vs reference", "value": _average_spread(all_fills),
         "help": "Percentage above lot reference, weighted by the number of filled sacks."},
    ], columns_per_row=5)
    st.progress(len(market.history) / market.round_count,
                text=f"{len(market.history)} of {market.round_count} rounds settled")
    if market.settled:
        _render_results(market, snapshot.lots)
    elif market.pending:
        _render_pending(market, snapshot.lots)
    else:
        _render_draft(market, snapshot)
    if market.round_number > 1:
        with st.expander("Demo price history"):
            price_history = pd.DataFrame({
                "Round": range(1, market.round_number + 1),
                "Price index (% of starting price)": [
                    100 * practice_price_index(r) for r in range(1, market.round_number + 1)
                ],
            })
            st.line_chart(price_history, x="Round", y="Price index (% of starting price)", height=155)
    with st.expander("Practice rules"):
        st.write(
            "Suggested prices use the demo price history for each buyer. Send bids, then record a simulated "
            "filled quantity for each bid. The demo records fills at the submitted offer price. "
            "Stock decreases by the recorded fills."
        )
