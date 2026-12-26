# Coffee2026 Dashboard v3

Version **3.0.0** adds alternative bid plans, a practice flow based on recorded outcomes, and configuration for replacing the inventory and lot suggestion logic. The [v2 blueprint](../v2/v2_part5_telemetry_dashboard_blueprint.md) records the previous dashboard design.

## Run the dashboard

From the repository root:

```powershell
python -m pip install -r dashboard/requirements-dashboard.txt
python -m streamlit run dashboard/app.py
```

In **Quick Match**, select a capture, round, and buyer IDs. Pick a plan to see its rows and allocation charts. In **Play simulation**, the first plan prefills the draft. Selecting different buyers creates a fresh draft, and **Use** loads the selected alternative.

## Bid plans

| Plan | Ranking |
| --- | --- |
| Most sacks | Maximizes sacks assigned across recorded buyer demand, available stock, and the round cap. Among equal-volume plans it prefers the lower recorded lot reference. |
| Highest offer total | Maximizes the total in THB at the latest observed prices if the proposed quantities fill. It uses eligible rows with both price and sack weight. |
| Best spread | Maximizes positive THB above lot reference when the relevant sack weights are known. With incomplete weights, it prioritizes the highest positive spread in THB/kg and fills as many sacks as possible at that rate. |

The cards merge objectives that produce the same allocation. The plan detail shows buyer, lot, quantity, latest price and source, sack weight, lot reference, and spread. A proposal uses each sack at most once. Offer totals are conditional on fills, and spread measures the difference from lot reference.

## Inventory and price contract

The planner consumes a [PlanningSnapshot](../dashboard/planning.py) per round.

| Input | Contract |
| --- | --- |
| `lots` | One normalized row per distinct stock pool. Provide `lot_id`, `remaining_sacks`, and the recorded quality fields used by buyer limits. Supply `lot_evaluated_value` in THB/kg and `sack_weight_kg` when observed. An individually tracked bag can use its own ID and a count of one. |
| `buyers` | One normalized row per buyer ID, with `demand_sacks` and the buyer's recorded requirements. |
| `prices` | `ObservedPrice` records carry THB/kg, the observed round, source, and optional buyer, lot, or grade scope. The most recent compatible record wins. More specific scope breaks ties within a round. |
| Round context | `round_number` and an optional `round_cap` in sacks. Stock and buyer demand also bound allocations. |

Use [field_catalog.py](../dashboard/field_catalog.py) to normalize aliases and keep missing measurements unavailable. The stock pool key is how the allocator prevents reuse across buyers. Give physically distinct stock separate keys and keep each pool's available count and weight consistent with its contents.

The [capture adapter](../dashboard/recorded_market.py) recognizes explicit `latest_price_per_kg` observations at market, buyer, or lot scope. It also uses recorded fills and identifiable clearing prices from earlier rounds. Captures can provide weights as `sack_weight_kg`, `kg_per_sack`, or `bag_weight_kg`. With prices and quantities alone, the UI can still compare rates in THB/kg. Total THB requires recorded mass.

## Replace a component

Use [v3_config.py](../dashboard/v3_config.py) as the wiring point.

- **Inventory or price source.** Set `load_snapshot(frames, round_number, round_cap)` to a callable returning a `PlanningSnapshot`. It feeds Quick Match, Coffee Lots, and Buyers. To replace one input, call `capture_snapshot` as the base and use `dataclasses.replace` to substitute `lots`, `buyers`, or `prices`.
- **Lot eligibility.** Set `match_lots(lots, buyers)` to a function returning `Match` records keyed by buyer and lot. Use observed stock counts and values from the snapshot. The shared planner and practice bid validation use this binding.
- **Ranking.** Edit `PLAN_GOALS`. Each entry has a label and a callable that takes eligible `Candidate` rows, the selected buyers, and the sack cap. Return an allocation list and an optional explanation for the UI. Use `allocate_sacks` for volume or `maximize_allocation_value` with per-sack scores keyed by `(buyer_id, lot_id)`. The planner checks each returned plan against eligibility, stock, demand, and the round cap before displaying it.
- **Practice inputs.** Set `load_practice_profiles` to a callable supplying the mock lot map and buyer rows. Practice lots have `initial_sacks`. Adjust the mock sack weight, round cap, buyer starting prices, and price index in the same configuration file.

A replacement dashboard can consume `plan_snapshot(snapshot)` directly for candidate details, ranked options, and editable draft rows.

## Practice flow

Select **B1 Specialty Roaster**, **B2 Cafe Chain**, and **B5 Instant Factory** in round one to see three distinct plans. The mock uses a configured **50 kg per sack** and a round index that changes the synthetic latest prices.

1. Select a plan and edit the bid draft.
2. Select **Send practice bids** to create a pending submission.
3. Enter a simulated filled quantity for each bid and choose **Record fills**. The practice game records fills at the submitted price and deducts only those sacks from inventory.
4. Select **Next round**. Use **Pass round** to advance an open round with zero bids.

Progress lives in the browser session. A v3 practice game starts from the v3 mock inventory.
