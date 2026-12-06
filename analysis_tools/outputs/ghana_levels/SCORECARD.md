# Validation scorecard: Ghana

Baseline: **Validated V3**. Generated: **Automated**.

Each level compares the two grids in one more demanding way. Bands (high / moderate / low) are a reading aid only, not a published standard; each level's report explains its numbers.

| Level | Topic | Status |
|---:|---|---|
| 0 | Inventory and statistics: Right amount of everything? Realistic general statistics? | done |
| 1 | Geometry and topology: Substations, lines, load and generation in the same places, connected the same way? | done |
| 2 | Electrical parameters: Line impedances, ratings and transformer data comparable on matched elements? | done |
| 3 | Power flow: Same demand, same solver: similar flows, voltages and losses? | not built yet |
| 4 | Optimal power flow: Similar dispatch, costs, congestion and loadability? | not built yet |
| 5 | N-1 contingency screening: Do the same outages cause overloads or voltage problems? | not built yet |
| 6 | Cascading failures: Same vulnerable corridors and demand-not-served risk (Cascades)? | not built yet |
| 7 | Transient stability: Similar dynamic response to faults? | not built yet |

## Level 0: Inventory and statistics

Details: `level_0/level_0_report.md`

| Check | Result | Agreement | What it means |
|---|---:|---|---|
| Birchfield checks within range: Validated V3 | 7 of 25 | - | checks with data where the grid falls in the expected range (realism against the reference grids, not agreement between the two grids) |
| Birchfield checks within range: Automated | 7 of 25 | - | checks with data where the grid falls in the expected range (realism against the reference grids, not agreement between the two grids) |
| Same Birchfield verdict as the baseline | 64% | moderate | 16 of 25 checks give both grids the same verdict |
| Substations (generated / baseline) | 0.86 | moderate | 77 vs 90 |
| Lines (in service) (generated / baseline) | 1.31 | low | 219 vs 167 |
| Total load (MW) (generated / baseline) | 0.79 | moderate | 2,100 vs 2,648 |
| Generating capacity (MW) (generated / baseline) | 0.95 | high | 5,323 vs 5,590 |

## Level 1: Geometry and topology

Details: `level_1/level_1_report.md`

| Check | Result | Agreement | What it means |
|---|---:|---|---|
| Generated substations matched | 99% | high | generated sites within 25 km of a baseline site |
| Baseline substations covered | 76% | moderate | baseline sites at >= 161 kV inside the generated grid's area that some generated site was matched to (10 more lie outside that area) |
| Matches at the same spot | 67% | moderate | matched sites within 1 km (median distance 0.1 km) |
| Baseline corridors reproduced | 50% | moderate | 50 of 100 baseline corridors (>= 161 kV, inside the generated grid's area) also in the generated grid |
| Generated corridors that exist in baseline | 60% | moderate | 50 of 83 generated corridors |
| Baseline corridors reproduced or bypassed | 62% | moderate | as above, also counting missing corridors whose two ends are 2 corridors apart in the generated grid |
| Total line length (generated / baseline) | 0.66 | low | 6,596 km vs 9,929 km, straight-line |
| Load in the same substations | 49% | low | overlap of each grid's load shares, substation by substation |
| Load in the same regions | 61% | moderate | same, using 1-degree squares instead of substations |
| Generation in the same substations | 30% | low | overlap of each grid's capacity shares, substation by substation |
| Generated capacity near a same-fuel baseline plant | 64% | moderate | MW within 25 km of a baseline site with that fuel |
| Connection counts agree (rank correlation) | 0.47 | moderate | Spearman rho of corridors per site, over 56 matched sites |
| Top-5 hubs in common | 3 of 5 | moderate | sites that the most paths pass through (betweenness), after matching |

## Level 2: Electrical parameters

Details: `level_2/level_2_report.md`

| Check | Result | Agreement | What it means |
|---|---:|---|---|
| Line reactance per km, 330 kV (generated / baseline) | 0.15 | low | median 0.252 vs 1.701 ohm/km |
| Line rating, 330 kV (generated / baseline) | 1.28 | moderate | median 1,122 vs 875 MVA |
| Line reactance per km, 225 kV (generated / baseline) | 0.54 | low | median 0.428 vs 0.797 ohm/km |
| Line rating, 225 kV (generated / baseline) | 0.73 | moderate | median 542 vs 740 MVA |
| Line reactance per km, 161 kV (generated / baseline) | 0.72 | moderate | median 0.301 vs 0.415 ohm/km |
| Line rating, 161 kV (generated / baseline) | 1.35 | low | median 287 vs 213 MVA |
| Shared corridors with similar reactance | 40% | low | of 50 corridors in both grids, combined reactance within 30% of the baseline's |
| Shared corridors with similar rating | 16% | low | of 50 corridors in both grids, total rating within 30% |
| Shared corridors with similar charging (B) | 0% | low | of 50 corridors in both grids, total line charging within 30% |
| Matched substations with similar transformer capacity | 57% | moderate | of 7 substations with transformers in both grids, total MVA within 30% |
| Transformer reactance on own rating (generated / baseline) | 0.10 | low | median 0.016 vs 0.160 pu |
| Matched generation sites with similar capacity | 57% | moderate | of 7 substations with generation in both grids, total Pmax within 30% |
| Generator Qmax / Pmax (generated / baseline) | 1.23 | moderate | median 0.47 vs 0.38 Mvar per MW |
| Generator Qmin / Pmax (generated / baseline) | 2.27 | low | median -0.11 vs -0.05 Mvar per MW |
