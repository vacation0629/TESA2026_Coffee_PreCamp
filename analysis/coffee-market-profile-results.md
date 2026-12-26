# Local coffee trading profile comparison

Replay covers 6 of 6 settled rounds using 300 shared seeds per competition regime. Each profile uses the same starting stock and simulated rivals for every seed.

Profiles are ranked by mean price realization (PR), which divides revenue including the 80% unsold payout by true inventory value. P10 is the 10th percentile across all scenarios.

| Profile | Mean PR | P10 PR | Crowded PR | Base PR | Loose PR | Mean sacks sold | Mean total payout (THB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Premium then clear | 0.936 | 0.920 | 0.922 | 0.938 | 0.949 | 24.0 | 209,887 |
| Step down | 0.929 | 0.921 | 0.924 | 0.931 | 0.933 | 24.0 | 208,383 |
| Near value | 0.925 | 0.900 | 0.910 | 0.932 | 0.934 | 22.3 | 207,391 |
| Buyer adaptive | 0.915 | 0.906 | 0.909 | 0.917 | 0.919 | 24.0 | 205,180 |
| Adaptive volume | 0.907 | 0.900 | 0.904 | 0.908 | 0.908 | 24.0 | 203,328 |
| Clear early | 0.875 | 0.870 | 0.875 | 0.875 | 0.875 | 24.0 | 196,174 |

## Premium then clear by round

| Round | Mean offered sacks | Mean sold sacks | Mean cumulative offer revenue (THB) |
| --- | ---: | ---: | ---: |
| 1 | 9.0 | 1.4 | 11,831 |
| 2 | 10.0 | 4.6 | 43,909 |
| 3 | 10.0 | 4.7 | 75,553 |
| 4 | 10.0 | 8.4 | 128,020 |
| 5 | 4.9 | 4.6 | 156,446 |
| 6 | 0.3 | 0.3 | 157,983 |

## Earlier sandbox run cross-check

The same profiles were replayed on the earlier six-round capture. The two-run column gives each completed run equal weight.

| Profile | New run PR | Earlier run PR | Two-run mean PR |
| --- | ---: | ---: | ---: |
| Premium then clear | 0.936 | 1.003 | 0.969 |
| Step down | 0.929 | 0.992 | 0.961 |
| Near value | 0.925 | 0.988 | 0.956 |
| Buyer adaptive | 0.915 | 0.982 | 0.949 |
| Adaptive volume | 0.907 | 0.959 | 0.933 |
| Clear early | 0.875 | 0.913 | 0.894 |

## Profile settings

Asks start at the listed multiples of each lot's formula estimate. Pace scales the fraction of remaining stock offered per round. Round 6 offers all eligible stock. Step-down profiles lower asks across rounds, and adaptive profiles also adjust by lot and buyer after their own fills or rejections.

| Profile | Instant ask | Commercial ask | Pace | Final discount | Learns by buyer |
| --- | ---: | ---: | ---: | ---: | --- |
| Clear early | 89.0% | 93.0% | 6× | 0.0% | — |
| Near value | 98.0% | 100.0% | 1.7× | 0.0% | — |
| Premium then clear | 104.0% | 109.0% | 2× | 14.0% | — |
| Step down | 99.0% | 104.0% | 2.4× | 9.0% | — |
| Buyer adaptive | 96.0% | 101.0% | 2.2× | 4.5% | Yes |
| Adaptive volume | 93.0% | 98.0% | 4× | 3.5% | Yes |

## Named buyers and observed prices

All price columns use THB/kg. Each buyer can post multiple RFQs with different outcomes. Market ranges pool lots with different quality. The T42 columns show actual paid asks and explicit ceiling rejects by lot.

| Buyer | Type | Requested | Bought | Fill rate | Market paid range | T42 asks that filled | T42 asks above ceiling |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| สยามคอมเมิร์ซ (3) | Commercial | 140 | 120 | 85.7% | 91.39–133.88 | Lot 4 119.49–124.89 | — |
| ชุมพรคั่วบด (4) | Commercial | 130 | 94 | 72.3% | 90.09–132.55 | Lot 4 119.89–127.89 | — |
| อินสแตนท์ไทย (5) | Instant | 110 | 57 | 51.8% | 81.05–119.79 | Lot 1 105.49–109.49 | Lot 1 109.49–115.89, Lot 2 103.89–116.89 |
| ทรีอินวันฟู้ดส์ (6) | Instant | 108 | 87 | 80.6% | 76.63–118.87 | Lot 1 106.65 | Lot 2 102.89–108.89 |

## Replay assumptions

The browser provides demand, sample eligibility, and aggregate market fills per request. Recorded T42 fills are subtracted from market fills to estimate rival volume. Rival bids and hidden ceilings are modeled as price-to-value ratios. The crowded and loose regimes shift those ratios by 0.035. Observed T42 fills and explicit ceiling rejections bound a simulated ceiling when they imply a consistent interval. Lot values vary by ±2% around the sample formula. The same sample eligibility applies in every scenario. The replay assumes no extra team-wide capacity cap.

Completed rounds supply the modeled competition volumes. Profiles see only the open requests and their own prior fills when setting asks. These numbers compare profiles under the stated assumptions. Individual rival bids and actual buyer ceilings are unavailable from the page.
