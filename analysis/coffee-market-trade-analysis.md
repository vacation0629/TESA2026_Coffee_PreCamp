# Coffee Market trade page analysis

Observed on 17 November 2026 (Bangkok time) in the T42 Siam sandbox. The page identifies the sandbox as a practice market outside competition scoring. [Coffee Market trade page](http://161.246.199.191:8000/trade)

## Market workflow and observed status

- **Appraisal (ประเมินมูลค่า).** The seller submits a value in THB/kg for each lot once before the market opens. All four T42 appraisals were marked as submitted, with the fields locked.
- **Offers open (เปิดรับข้อเสนอ).** Round 1 of 6 opened during the review. Each request for quotation (RFQ) showed a buyer, demand in sacks, quality limits, and a form for the seller's lot, quantity, and price. The lot selector marked samples outside the buyer's specs. The page says open offers reserve inventory and that cancellation releases the sacks. Offers can be edited or canceled until the round ends.
- **Team status.** At the round 1 snapshot, T42 had zero open offers, zero sacks sold, ฿0 in revenue, and all 32 sacks available. The latest-round results section had yet to populate.

## Recalculating the appraisals

The page publishes `value = 120 × G × M × S` in THB/kg. `G` multiplies the non-defective share by the defect grade multiplier. The defect ceilings are 1%, 3%, 5%, 7%, 15%, and 100%, with respective multipliers of 1.08, 1.04, 1.00, 0.96, 0.85, and 0.60. `M` is 1 through 12.5% moisture, `(1 − m/100) / 0.875 − 0.02 × (m − 12.5)` through 15%, and 0.60 above 15%. `S` maps screens 12–18 to 0.92, 0.97, 1.00, 1.00, 1.03, 1.03, and 1.06. The starter code uses the same method with market-supplied rules. [Starter appraisal code](../Coffee-TESA-starter/appraisal.py)

All value columns are in THB/kg. The gap is the submitted appraisal minus the formula estimate. The last column applies the page's 80% payout rule to the sample estimate as a proxy. Settlement uses the lot's true value, which the sandbox can reveal after close. Calculations use the displayed sample measurements and round at the end.

| Lot | Sacks | Moisture | Defects | Screen | Sample grade | Submitted | Formula estimate | Gap | 80% close proxy |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| LOT-T42-1 | 10 | 13.78% | 5.44% | 16 | GRADE_3 | 133.42 | 107.69 | +25.73 | 86.15 |
| LOT-T42-2 | 9 | 10.57% | 4.12% | 14 | GRADE_2 | 129.55 | 115.06 | +14.49 | 92.04 |
| LOT-T42-3 | 5 | 11.40% | 12.75% | 17 | BELOW_STANDARD | 133.32 | 91.66 | +41.66 | 73.33 |
| LOT-T42-4 | 8 | 12.15% | 1.77% | 14 | GRADE_1 | 129.58 | 122.59 | +6.99 | 98.07 |

Every submitted value exceeds the sample-based estimate. Lot 3 has the biggest gap and the lowest formula value. Its 12.75% defect reading puts it in `BELOW_STANDARD`, even with the 1.03 screen multiplier. Lot 4 has the highest formula value and the fewest defects. Lot 1 is the only sample with a moisture penalty in the formula.

## Round 1 buyer fit

| Buyer ID and type | RFQs and demand (sacks) | Total demand | Quality limits | T42 lots that pass |
| --- | --- | ---: | --- | --- |
| 4 · Commercial | R1-01 (10), R1-05 (13) | 23 | Defects ≤7%, moisture ≤12.5% | 2 and 4 |
| 3 · Commercial | R1-07 (8), R1-08 (12) | 20 | Defects ≤7%, moisture ≤12.5% | 2 and 4 |
| 6 · Instant | R1-02 (12), R1-06 (4) | 16 | Defects ≤15%, moisture ≤14% | 1, 2, 3, and 4 |
| 5 · Instant | R1-03 (14), R1-04 (6) | 20 | Defects ≤15%, moisture ≤14% | 1, 2, 3, and 4 |

The eight RFQs total **79 sacks** of market demand across teams. T42 has **15 sacks eligible only for Instant**. Lot 1 exceeds the Commercial moisture limit, and lot 3 exceeds its defect limit. Lots 2 and 4 account for the other **17 sacks** and qualify for both buyer types. Those same sacks are shared across eligible requests, so an Instant offer on either lot reduces what's available for a Commercial offer.

Each buyer posted two distinct RFQs, so the request ID matters when tracking demand and offers. The starter API guide specifies 60 kg increments, prices in THB/kg, and a team-wide round capacity when one applies. At 60 kg per sack, the displayed stock represents 1,920 kg. The active capacity and clearing prices were unverified in this snapshot, so the eligibility figures describe potential matches. [Starter market API guide](../Coffee-TESA-starter/คู่มือ-API.md)

## Timer and round results

### Phase observations

The table records browser checkpoints on 17 November 2026 in Bangkok time (UTC+7). The countdown is the value displayed at each checkpoint.

| Time | Phase | Countdown | Page state |
| --- | --- | --- | --- |
| 11:02:03 | Round 2 open | 00:58 | Eight live RFQs asked for 78 sacks. The results panel showed Round 1. |
| 11:02:44 | Round 2 open | 00:16 | Round 2 offers were still open with the same demand. |
| 11:03:08 | Round 2 matching | 00:02 | The offer forms disappeared and the results panel showed Round 2. |
| 11:03:14 | Round 3 open | 02:57 | Eight new RFQs asked for 79 sacks. Round 2 results stayed visible. |
| 11:06:12 | Round 3 matching | 00:00 | Round 3 results were visible and offer forms had disappeared. |
| 11:06:22 | Round 4 open | 00:00 | Eight new RFQs asked for 79 sacks. |
| 11:06:29 | Round 4 open | 02:52 | The countdown now showed time remaining on the same Round 4 RFQs. |
| 11:09:22 | Round 4 matching | 00:00 | The page showed T42's first fills, 10 sacks and ฿69,360 in revenue. |
| 11:09:36 | Round 5 open | 02:55 | Eight new RFQs asked for 78 sacks. The Round 4 results stayed visible. |
| 11:11:01 | Round 5 open | 01:29 | Four open offers reserved 9 sacks across lots 2 and 4. The team still had 22 unsold sacks. |
| 11:12:32 | Round 5 matching | 00:00 | T42 sold 13 additional sacks. The team reached 23 sacks sold and ฿153,717 in sales. |
| 11:13:24 | Round 6 open | 02:16 | Eight new RFQs asked for 79 sacks. T42 had four sacks of lot 2 and five sacks of lot 3 available. |
| 11:15:55 | Market closed | --:-- | All four Round 6 offers filled. T42 finished with 32 sacks sold and ฿204,387 in sales. |

The page updates the latest results during matching and keeps those results visible when the next round opens. The round label above the results identifies which round generated the fills. At the Round 4 transition, the phase and RFQs advanced before the countdown showed the new time. The phase and round labels distinguish that brief `00:00` from a closed round.

### Market fills across teams

The price range uses the lowest and highest completed sale prices shown for that round. Quantities are in sacks and fill rate is bought divided by requested.

| Round | RFQs | Requested | Bought | Fill rate | Offers | Sale price range (THB/kg) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 8 | 79 | 62 | 78.5% | 61 | 78.08–132.61 |
| 2 | 8 | 78 | 63 | 80.8% | 60 | 81.22–129.81 |
| 3 | 8 | 79 | 58 | 73.4% | 60 | 80.35–134.88 |
| 4 | 8 | 79 | 61 | 77.2% | 66 | 73.29–132.61 |
| 5 | 8 | 78 | 60 | 76.9% | 59 | 84.89–128.52 |
| 6 | 8 | 79 | 51 | 64.6% | 42 | 82.50–127.03 |

Round 1 Commercial request `R1-07` asked for 8 sacks and drew zero offers. The same buyer filled all 12 sacks on `R1-08`. In Round 2, Commercial buyers filled 40 of 43 sacks and Instant buyers filled 23 of 35.

Over six rounds, buyers filled 355 of 472 requested sacks (75.2%). Commercial buyers filled 217 of 258 (84.1%), and Instant buyers filled 138 of 214 (64.5%). Round 6 had the lowest fill rate at 64.6%. Two Instant requests drew offers and filled zero sacks. The same buyers' other Instant requests filled 7 of 9 and 10 of 10 sacks.

### T42 offers and sales

Revenue in this table comes from offers that sold during each round.

| Round | Offers | Sacks offered | Sacks sold | Sale revenue (THB) |
| --- | ---: | ---: | ---: | ---: |
| 1–3 | 0 | 0 | 0 | 0 |
| 4 | 8 | 17 | 10 | 69,360 |
| 5 | 12 | 22 | 13 | 84,357 |
| 6 | 4 | 9 | 9 | 50,670 |
| **Total** | **24** | **48** | **32** | **204,387** |

T42 entered Round 4 with all 32 sacks. It sold eight Commercial sacks from lots 2 and 4 at ฿118/kg and two Instant sacks from lot 1 at ฿106/kg. Four offers filled in full. For lot 1, ฿106/kg cleared on `R4-05`, exceeded the buyer ceilings on `R4-06` and `R4-07`, and lost to a competing offer on `R4-02`. This gives two observable causes for zero fills at the same price. T42 entered Round 5 with 22 unsold sacks.

During Round 5, four open offers reserved six sacks from lot 2 and three from lot 4. Both lots showed zero available. Lots 1 and 3 still had 13 sacks available between them. This reconciles the per-lot availability with the team total at that checkpoint (13 available + 9 reserved = 22 unsold).

Round 5 sold the last eight sacks of lot 1 at ฿101–103/kg. The same price band exceeded the buyers' ceilings on both lot 3 offers. This is a direct example of the same RFQ accepting one lot at an ask and rejecting a different lot at the same ask.

### Round 6 offers and fills

| RFQ | Lot | Buyer type | Sacks offered | Sacks sold | Ask (THB/kg) |
| --- | --- | --- | ---: | ---: | ---: |
| R6-04 | LOT-T42-2 | Commercial | 2 | 2 | 108.00 |
| R6-08 | LOT-T42-2 | Commercial | 2 | 2 | 106.00 |
| R6-07 | LOT-T42-3 | Instant | 3 | 3 | 82.50 |
| R6-03 | LOT-T42-3 | Instant | 2 | 2 | 84.50 |

The page confirmed four offers covering all nine available sacks. Lot 2's ฿106–108/kg asks were within observed Commercial sale ranges and above its ฿92.04/kg sample-based close proxy. Lot 3's ฿82.50–84.50/kg asks were ฿9.17–11.17/kg above its ฿73.33/kg proxy. Lot 3 could go only to Instant buyers and its Round 5 asks at ฿101–103/kg had hit buyer ceilings, so the Round 6 quantity was split across two Instant buyers at lower asks.

### Market close

All nine Round 6 sacks sold for **฿50,670**. The 80% payout for those sacks would have been about ฿44,090 using the revealed values, so the offers earned about **฿6,580** more. Lot 3 alone earned ฿24,990, about ฿2,990 above its close payout.

T42 sold **32 of 32 sacks** for **฿204,387**, averaging **฿106.45/kg**. The sandbox reveal reported **rank 8**, **price realization 0.959**, and **80 points**. The revealed true values match the appraisal formula estimates above to two decimals. The submitted appraisals averaged 19.5% absolute error when weighted by initial lot mass. Using the displayed true values, the starting inventory was worth about ฿213,088, consistent with the reported price realization.
