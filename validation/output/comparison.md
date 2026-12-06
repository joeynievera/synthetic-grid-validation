# Element-by-Element Comparison: Validated V3 Grid vs. Automatically Generated Grid

Baseline = `GhanaGrid_V3.m` (validated). Comparison = `ghana_ac_feasible.m` (automated).
Difference is shown as (generated - baseline), i.e. positive means the automated grid
reports a higher value than the validated grid.

Note: fuel-type strings are taken directly from each file's own `mpc.fuel` field, then
normalized for known synonyms only (`"ng"` and `"natural gas"` -> `"gas"`); any other
mismatch such as `"unknown"` or `"https:"` appearing only on one side reflects a real
data-quality difference between the two files, not a comparison error.

<!---not really too sure what Claude is talking about here --->
**Fuel-type breakdown not computed for the affected grid(s): V3 has 25 fuel entries for 24 generators. Rather than guess an alignment between generators and fuel labels, this section is left blank for that grid so a mismatch isn't hidden behind misleading zeros.**


## Buses & substations

| Element | Validated V3 (baseline) | Auto-generated | Difference |
|---|---:|---:|---:|
| Total buses | 107 | 94 | -13 (-12.1%) |
| Total substations (grouped) | 90 | 77 | -13 (-14.4%) |
| Buses with nonzero load | 63 | 78 | +15 (+23.8%) |
| Buses with zero load | 44 | 16 | -28 (-63.6%) |

## Buses by voltage level

| Element | Validated V3 (baseline) | Auto-generated | Difference |
|---|---:|---:|---:|
| Buses at 30 kV | 2 | 0 | -2 (-100.0%) |
| Buses at 35 kV | 2 | 0 | -2 (-100.0%) |
| Buses at 69 kV | 5 | 0 | -5 (-100.0%) |
| Buses at 161 kV | 72 | 75 | +3 (+4.2%) |
| Buses at 225 kV | 8 | 3 | -5 (-62.5%) |
| Buses at 330 kV | 18 | 16 | -2 (-11.1%) |

## Substations by voltage level

| Element | Validated V3 (baseline) | Auto-generated | Difference |
|---|---:|---:|---:|
| Substations with a 30 kV bus | 2 | 0 | -2 (-100.0%) |
| Substations with a 35 kV bus | 2 | 0 | -2 (-100.0%) |
| Substations with a 69 kV bus | 5 | 0 | -5 (-100.0%) |
| Substations with a 161 kV bus | 71 | 75 | +4 (+5.6%) |
| Substations with a 225 kV bus | 8 | 3 | -5 (-62.5%) |
| Substations with a 330 kV bus | 18 | 15 | -3 (-16.7%) |

## Branches

| Element | Validated V3 (baseline) | Auto-generated | Difference |
|---|---:|---:|---:|
| Total branches (all statuses) | 188 | 236 | +48 (+25.5%) |
| In-service branches | 188 | 236 | +48 (+25.5%) |
| Transmission lines (non-transformer) | 167 | 219 | +52 (+31.1%) |
| Transformer branches | 21 | 17 | -4 (-19.0%) |

## Lines by voltage level

| Element | Validated V3 (baseline) | Auto-generated | Difference |
|---|---:|---:|---:|
| Lines at 30 kV | 1 | 0 | -1 (-100.0%) |
| Lines at 35 kV | 1 | 0 | -1 (-100.0%) |
| Lines at 69 kV | 4 | 0 | -4 (-100.0%) |
| Lines at 161 kV | 136 | 199 | +63 (+46.3%) |
| Lines at 225 kV | 7 | 1 | -6 (-85.7%) |
| Lines at 330 kV | 18 | 19 | +1 (+5.6%) |

## Generators

| Element | Validated V3 (baseline) | Auto-generated | Difference |
|---|---:|---:|---:|
| Total generators | 24 | 39 | +15 (+62.5%) |
| Committed generators (status=1) | 24 | 31 | +7 (+29.2%) |
| Total generation capacity (MW, Pmax sum) | 5590.2 | 5323.4 | -266.80 (-4.8%) |
| Total dispatched generation (MW, Pg sum) | 2898.0 | 2136.2 | -761.80 (-26.3%) |

## Load

| Element | Validated V3 (baseline) | Auto-generated | Difference |
|---|---:|---:|---:|
| Total system load (MW, Pd sum) | 2648.4 | 2100.0 | -548.40 (-20.7%) |
| Average load per loaded bus (MW) | 42.04 | 26.92 | -15.12 (-36.0%) |

## Overall balance

| Element | Validated V3 (baseline) | Auto-generated | Difference |
|---|---:|---:|---:|
| Generation capacity / load ratio | 2.11 | 2.53 | +0.42 (+19.9%) |

## Geographic footprint

| Element | Validated V3 (baseline) | Auto-generated | Difference |
|---|---:|---:|---:|
| Latitude range | 4.939 to 12.340 | 4.943 to 11.057 |  |
| Longitude range | -4.328 to 1.223 | -2.832 to 1.185 |  |