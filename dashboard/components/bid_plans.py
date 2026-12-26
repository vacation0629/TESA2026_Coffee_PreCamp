"""Shared bid-plan cards for the recorder and the practice market."""
from __future__ import annotations

import streamlit as st

from dashboard.planning import BidPlan, Candidate, PlanOptions


def price_columns(candidate: Candidate) -> dict:
    return {
        "Latest price (THB/kg)": candidate.price.thb_per_kg if candidate.price else None,
        "Price source": candidate.price.source if candidate.price else "Unavailable",
        "Sack weight (kg)": candidate.kg_per_sack,
        "Lot reference (THB/kg)": candidate.match.value,
        "Spread (THB/kg)": float(gap) if (gap := candidate.spread_per_kg) is not None else None,
    }


def render_plan_choices(options: PlanOptions, scope: str, action: str) -> BidPlan | None:
    st.subheader("Bid plans")
    if not options.plans:
        st.info("No plan fits the selected demand, inventory and sack limit.")
        return None
    picked = None
    for column, plan in zip(st.columns(len(options.plans)), options.plans):
        with column, st.container(border=True):
            lines = [f"**{plan.goals[0]}**"]
            if len(plan.goals) > 1:
                lines.append("Also " + " · ".join(plan.goals[1:]))
            buyer_label = "buyer" if plan.buyers_served == 1 else "buyers"
            sack_label = "sack" if plan.sacks == 1 else "sacks"
            lines.append(
                f"{plan.sacks} {sack_label} · {plan.buyers_served} {buyer_label} · {options.demand - plan.sacks} unfilled"
            )
            total = plan.offer_total
            lines.append(f"**{total:,.2f} THB** if filled" if total is not None else "Offer total unavailable")
            spread = plan.spread_total
            if spread is not None:
                lines.append(f"{spread:+,.2f} THB spread vs lot reference")
            elif any(bid.candidate.spread_per_kg is not None for bid in plan.bids):
                gaps = [gap for bid in plan.bids if (gap := bid.candidate.spread_per_kg) is not None]
                summary = f"{min(gaps):+,.2f}" if min(gaps) == max(gaps) else f"{min(gaps):+,.2f} to {max(gaps):+,.2f}"
                lines.append(f"Recorded spreads {summary} THB/kg")
            prices = [bid.candidate.price.thb_per_kg for bid in plan.bids if bid.candidate.price]
            if prices:
                shown = f"{min(prices):,.2f}" if min(prices) == max(prices) else f"{min(prices):,.2f} to {max(prices):,.2f}"
                lines.append(f"Latest prices {shown} THB/kg")
            st.markdown("  \n".join(lines))
            if st.button(f"{action} {plan.goals[0]}", key=f"{scope}_{plan.goals[0]}", use_container_width=True):
                picked = plan
    if options.notices:
        st.caption(" ".join(options.notices))
    return picked
