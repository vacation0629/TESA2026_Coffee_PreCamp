"""Translate capture frames into the inventory and observed prices used by the planner."""
from __future__ import annotations

import pandas as pd

from dashboard.field_catalog import BUYER_GROUPS, LOT_GROUPS, count, number, read_record
from dashboard.planning import ObservedPrice, PlanningSnapshot, Record


def frame_rows(frame: pd.DataFrame) -> list[Record]:
    return frame.astype(object).where(frame.notna(), None).to_dict("records")


def _round_rows(frame: pd.DataFrame, round_number: int) -> list[Record]:
    return frame_rows(frame.loc[frame["round"] == round_number]) if "round" in frame else []


def _read_prices(frames: dict[str, pd.DataFrame], round_number: int) -> tuple[ObservedPrice, ...]:
    prices = []

    def observe(raw_value: object, r: int, source: str, buyer_id: str | None = None, lot_id: str | None = None) -> None:
        value = number(raw_value)
        if value is not None and value > 0:
            prices.append(ObservedPrice(value, r, f"{source} · R{r}", buyer_id=buyer_id, lot_id=lot_id))

    buyer_ids = set(frames["buyers_df"].get("buyer_id", ()))
    lot_ids = set(frames["lots_df"].get("lot_id", ()))
    for event in frame_rows(frames["raw_df"]):
        r = count(event.get("round"))
        if r is None or r > round_number:
            continue
        payload = event.get("payload") or event.get("response_payload")
        if not isinstance(payload, dict):
            continue
        if event.get("event_type") == "BOARD_POLL":
            observe(payload.get("latest_price_per_kg"), r, "Market observation")
            for entity, groups, key in (("buyers", BUYER_GROUPS, "buyer_id"), ("lots", LOT_GROUPS, "lot_id")):
                records = payload.get(entity)
                if not isinstance(records, list):
                    continue
                for row in records:
                    if not isinstance(row, dict) or row.get("latest_price_per_kg") is None:
                        continue
                    entity_id = read_record(row, groups)[key]
                    if entity_id is not None:
                        observe(row["latest_price_per_kg"], r, "Board observation", **{key: entity_id})
        elif event.get("event_type") == "ROUND_SETTLEMENT" and r < round_number:
            clearing = payload.get("clearing_prices")
            if isinstance(clearing, dict):
                for key, price in clearing.items():
                    if key in buyer_ids and key not in lot_ids:
                        observe(price, r, "Buyer clearing", buyer_id=key)
                    elif key in lot_ids and key not in buyer_ids:
                        observe(price, r, "Lot clearing", lot_id=key)
            fills = payload.get("allocations")
            if isinstance(fills, list):
                for fill in fills:
                    if isinstance(fill, dict) and count(fill.get("sacks_allocated")):
                        buyer, lot = fill.get("buyer_id"), fill.get("lot_id")
                        if isinstance(buyer, str) and isinstance(lot, str):
                            observe(fill.get("clearing_price"), r, "Recorded fill", buyer_id=buyer, lot_id=lot)
    return tuple(prices)


def capture_snapshot(
    frames: dict[str, pd.DataFrame], round_number: int, round_cap: int | None,
) -> PlanningSnapshot:
    return PlanningSnapshot(
        lots=_round_rows(frames["lots_df"], round_number),
        buyers=_round_rows(frames["buyers_df"], round_number),
        round_number=round_number,
        round_cap=round_cap,
        prices=_read_prices(frames, round_number),
    )
