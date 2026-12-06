# Validation scorecard: South Korea

Baseline: **KPG 193 (2025)**. No generated grid in this config.

Each level compares the two grids in one more demanding way. Bands (high / moderate / low) are a reading aid only, not a published standard; each level's report explains its numbers.

| Level | Topic | Status |
|---:|---|---|
| 0 | Inventory and statistics: Right amount of everything? Realistic general statistics? | done: Baseline only: the comparison rows need a generated grid. |
| 1 | Geometry and topology: Substations, lines, load and generation in the same places, connected the same way? | skipped: Needs a generated grid; this config has a baseline only. |
| 2 | Electrical parameters: Line impedances, ratings and transformer data comparable on matched elements? | skipped: Needs a generated grid; this config has a baseline only. |
| 3 | Power flow: Same demand, same solver: similar flows, voltages and losses? | not built yet |
| 4 | Optimal power flow: Similar dispatch, costs, congestion and loadability? | not built yet |
| 5 | N-1 contingency screening: Do the same outages cause overloads or voltage problems? | not built yet |
| 6 | Cascading failures: Same vulnerable corridors and demand-not-served risk (Cascades)? | not built yet |
| 7 | Transient stability: Similar dynamic response to faults? | not built yet |

## Level 0: Inventory and statistics

Details: `level_0/level_0_report.md`

| Check | Result | Agreement | What it means |
|---|---:|---|---|
| Birchfield checks within range: KPG 193 (2025) | 6 of 25 | - | checks with data where the grid falls in the expected range (realism against the reference grids, not agreement between the two grids) |
