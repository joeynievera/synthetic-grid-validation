# Element-by-Element Comparison (Ghana): Validated V3 vs. Automated

Baseline = `GhanaGrid_V3.m` (Validated V3). Comparison = `ghana_ac_feasible.m` (Automated).
Difference is (generated - baseline): positive means the generated grid has more.

## How each grid was read

**Validated V3**: transformers identified by `voltage_mismatch`; substations grouped by `name_suffix`.
- transformers identified by rule: voltage_mismatch
- coordinates from embedded mpc.coordinates (lat,lon)
- fuel list had one surplus 'ng' entry; removed per config fuel_fix
- generator fuel from embedded mpc.fuel

**Automated**: transformers identified by `voltage_mismatch`; substations grouped by `name_suffix`.
- transformers identified by rule: voltage_mismatch
- coordinates from embedded mpc.coordinates (lat,lon)
- generator fuel from embedded mpc.fuel

Fuel labels are normalized for known synonyms only (e.g. `ng`, `lng` -> `gas`); any other label appearing on one side only reflects a real difference between the files.

## Buses & substations

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| Total buses | 107 | 94 | -13 (-12.1%) |
| Total substations (grouped) | 90 | 77 | -13 (-14.4%) |
| Buses with positive load | 63 | 78 | +15 (+23.8%) |
| Buses with zero load | 44 | 16 | -28 (-63.6%) |
| Buses with negative (net) load | 0 | 0 | +0 (n/a (baseline is 0)) |

## Buses by voltage level

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| Buses at 30 kV | 2 | 0 | -2 (-100.0%) |
| Buses at 35 kV | 2 | 0 | -2 (-100.0%) |
| Buses at 69 kV | 5 | 0 | -5 (-100.0%) |
| Buses at 161 kV | 72 | 75 | +3 (+4.2%) |
| Buses at 225 kV | 8 | 3 | -5 (-62.5%) |
| Buses at 330 kV | 18 | 16 | -2 (-11.1%) |

## Substations by voltage level

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| Substations with a 30 kV bus | 2 | 0 | -2 (-100.0%) |
| Substations with a 35 kV bus | 2 | 0 | -2 (-100.0%) |
| Substations with a 69 kV bus | 5 | 0 | -5 (-100.0%) |
| Substations with a 161 kV bus | 71 | 75 | +4 (+5.6%) |
| Substations with a 225 kV bus | 8 | 3 | -5 (-62.5%) |
| Substations with a 330 kV bus | 18 | 15 | -3 (-16.7%) |

## Branches

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| Total AC branches (all statuses) | 188 | 236 | +48 (+25.5%) |
| In-service AC branches | 188 | 236 | +48 (+25.5%) |
| Lines and cables (non-transformer) | 167 | 219 | +52 (+31.1%) |
|   of which cables | 0 | 0 | +0 (n/a (baseline is 0)) |
|   of which join buses at different kV | 0 | 0 | +0 (n/a (baseline is 0)) |
| Transformer branches | 21 | 17 | -4 (-19.0%) |
| HVDC links (mpc.dcline) | 0 | 0 | +0 (n/a (baseline is 0)) |
| HVDC link capacity (MW) | 0 | 0 | +0 (n/a (baseline is 0)) |

## Lines by voltage level

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| Lines at 30 kV | 1 | 0 | -1 (-100.0%) |
| Lines at 35 kV | 1 | 0 | -1 (-100.0%) |
| Lines at 69 kV | 4 | 0 | -4 (-100.0%) |
| Lines at 161 kV | 136 | 199 | +63 (+46.3%) |
| Lines at 225 kV | 7 | 1 | -6 (-85.7%) |
| Lines at 330 kV | 18 | 19 | +1 (+5.6%) |

## Generators (mpc.gen)

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| Total generators | 24 | 39 | +15 (+62.5%) |
| Committed generators (status=1) | 24 | 31 | +7 (+29.2%) |
| Total capacity (MW, Pmax sum) | 5590.2 | 5323.4 | -266.80 (-4.8%) |
| Total dispatched generation (MW, Pg sum) | 2898.0 | 2136.2 | -761.80 (-26.3%) |

## Generator count by fuel type

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| "biogas" | 1 | 1 | +0 (+0.0%) |
| "coal" | 0 | 1 | +1 (n/a (baseline is 0)) |
| "gas" | 14 | 12 | -2 (-14.3%) |
| "hydro" | 3 | 3 | +0 (+0.0%) |
| "oil" | 0 | 3 | +3 (n/a (baseline is 0)) |
| "solar" | 6 | 15 | +9 (+150.0%) |
| "unknown" | 0 | 3 | +3 (n/a (baseline is 0)) |
| "waste" | 0 | 1 | +1 (n/a (baseline is 0)) |

## Generator capacity by fuel type (MW)

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| "biogas" | 0.1 | 0.0 | -0.10 (-100.0%) |
| "coal" | 0.0 | 0.0 | +0.00 (n/a (baseline is 0)) |
| "gas" | 3872.4 | 2047.5 | -1824.90 (-47.1%) |
| "hydro" | 1605.8 | 1580.0 | -25.80 (-1.6%) |
| "oil" | 0.0 | 1502.0 | +1502.00 (n/a (baseline is 0)) |
| "solar" | 112.0 | 193.8 | +81.80 (+73.0%) |
| "unknown" | 0.0 | 0.0 | +0.00 (n/a (baseline is 0)) |
| "waste" | 0.0 | 0.1 | +0.10 (n/a (baseline is 0)) |

## Load

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| Total system load (MW, Pd sum) | 2648.4 | 2100.0 | -548.40 (-20.7%) |
| Average load per loaded bus (MW) | 42.04 | 26.92 | -15.12 (-36.0%) |

## Overall balance

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| Generation capacity / load ratio (mpc.gen only) | 2.11 | 2.53 | +0.42 (+19.9%) |

## Geographic footprint

| Element | Validated V3 (baseline) | Automated | Difference |
|---|---:|---:|---:|
| Latitude range | 4.939 to 12.340 | 4.943 to 11.057 |  |
| Longitude range | -4.328 to 1.223 | -2.832 to 1.185 |  |
