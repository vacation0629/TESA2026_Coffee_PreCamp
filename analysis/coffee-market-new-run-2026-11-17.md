# Coffee Market sandbox run | 17 November 2026

T42 Siam began this run with 34 sacks. The first capture was during appraisal at 11:22:26 Bangkok time (UTC+7), with 08:31 on the countdown. The page marked all four appraisals as submitted. [Coffee Market trade page](http://161.246.199.191:8000/trade)

## Opening inventory and appraisal

The formula estimates use the displayed samples and published `120 × G × M × S` rule. The unsold payout proxy is 80% of the sample estimate. All prices are in THB/kg.

| Lot | Sacks | Moisture | Defects | Size | Submitted | Formula estimate | Difference | Unsold payout proxy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LOT-T42-1 | 9 | 12.64% | 3.95% | 15 | 103.64 | 114.75 | -11.11 | 91.80 |
| LOT-T42-2 | 7 | 11.72% | 11.84% | 13 | 100.45 | 87.23 | 13.22 | 69.78 |
| LOT-T42-3 | 10 | 14.25% | 4.62% | 14 | 103.63 | 108.16 | -4.53 | 86.53 |
| LOT-T42-4 | 8 | 10.58% | 1.51% | 17 | 106.77 | 126.60 | -19.83 | 101.28 |

## Timer checkpoints

Times are browser observations in Bangkok time. The timer column records the displayed countdown.

| Time | Phase | Timer | What the page showed |
| --- | --- | --- | --- |
| 11:22:26 | Appraisal | 08:31 | Four appraisals submitted and 34 sacks available. |
| 11:31:06 | Round 1 open | 02:51 | Eight RFQs requested 81 sacks. The live selectors showed that lot 3 passed none of the posted specs. |
| 11:34:14 | Round 2 open | 02:53 | Round 1 results showed 5 T42 sacks sold in the round. 8 new RFQs requested 82 sacks. T42 had 5 cumulative sacks sold. |
| 11:37:21 | Round 3 open | 02:56 | Round 2 results showed 8 T42 sacks sold in the round. 7 new RFQs requested 81 sacks. T42 had 13 cumulative sacks sold. |
| 11:40:31 | Round 4 open | 02:56 | Round 3 results showed 0 T42 sacks sold in the round. 8 new RFQs requested 81 sacks. T42 had 13 cumulative sacks sold. |
| 11:43:46 | Round 5 open | 02:51 | Round 4 results showed 3 T42 sacks sold in the round. 7 new RFQs requested 82 sacks. T42 had 16 cumulative sacks sold. |
| 11:46:58 | Round 6 open | 02:49 | Round 5 results showed 0 T42 sacks sold in the round. 8 new RFQs requested 81 sacks. T42 had 16 cumulative sacks sold. |
| 11:50:15 | Market closed | --:-- | T42 sold one sack in Round 6, bringing the run total to 17. |

## Market and team results

| Round | RFQs | Market requested | Market bought | Market fill rate | Market offers | Sale price range (THB/kg) | T42 sales (sacks) | T42 cumulative sales revenue (THB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | 81 | 65 | 80.2% | 74 | 76.63–132.55 | 5 | 35,319 |
| 2 | 8 | 82 | 62 | 75.6% | 74 | 77.27–127.89 | 8 | 91,090 |
| 3 | 7 | 81 | 73 | 90.1% | 67 | 81.05–132.30 | 0 | 91,090 |
| 4 | 8 | 81 | 73 | 90.1% | 68 | 78.14–131.23 | 3 | 110,556 |
| 5 | 7 | 82 | 55 | 67.1% | 54 | 79.88–133.88 | 0 | 110,556 |
| 6 | 8 | 81 | 30 | 37.0% | 44 | 81.61–128.71 | 1 | 116,969 |

## Local profile replay

The local trials replay the captured RFQs with an independent T42 inventory. They compare six profiles across the same modeled buyer ceilings and rival offers. The comparison includes buyer names, paid ranges, and T42 asks that filled or exceeded a ceiling. [Profile comparison and buyer prices](coffee-market-profile-results.md)

Run `python -B analysis/coffee_market_profiles.py` from the workspace root to reproduce the comparison. [Replay code](coffee_market_profiles.py) · [New run capture](coffee-market-new-run.json) · [Earlier run capture](coffee-market-prior-run.json)

## Settlement

T42 sold **17 of 34 sacks** for **฿116,969** in offer revenue. The reveal reported **rank 17**, **0.884 price realization**, and **35.7 points**. True values for lots 1–4 were ฿114.75, ฿87.23, ฿108.16, and ฿126.60/kg. They matched the sample calculations to two decimals.

Seven sacks of Lot 2 and ten sacks of Lot 3 remained. At the 80% unsold rate, those sacks were worth about **฿81,226** at close, for an estimated total payout of **฿198,195**. Lot 3's 14.25% moisture exceeded every posted moisture limit across all six rounds. Lot 2 qualified for Instant requests. Its observed Instant asks of ฿102.89–116.89/kg exceeded the respective buyers' ceilings.

ชุมพรคั่วบด (Buyer 4) paid ฿119.89–127.89/kg for T42's Lot 4. อินสแตนท์ไทย (Buyer 5) filled Lot 1 at ฿105.49–109.49/kg across several requests. The same buyer rejected ฿109.49/kg on another Round 1 request. For Lot 2, both Instant buyers explicitly rejected asks above their ceilings. [Named buyer price table](coffee-market-profile-results.md#named-buyers-and-observed-prices)
