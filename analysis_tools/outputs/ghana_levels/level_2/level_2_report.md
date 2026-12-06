# Level 2: electrical parameters (Ghana): Validated V3 vs. Automated

This level asks whether the lines, transformers and generators that Level 1 matched also have similar electrical data: impedances, ratings and reactive-power limits. Nothing is solved yet; that starts at Level 3 (power flow).

* **Baseline:** Validated V3 (`GhanaGrid_V3.m`). **Generated:** Automated (`ghana_ac_feasible.m`).
* **Comparable voltages:** lines at 161 kV and above (the lowest line voltage both grids model), and transformers whose low side is at 161 kV or above.
* **Units:** per-km line values are in physical units (R and X in ohms per km, B in microsiemens per km), so different voltages can be compared. Corridor and transformer values are in per unit (pu) on a 100 MVA base, which is what a power flow uses.
* **Matching:** the same substation matching as Level 1 (`levels/common/sites.py`). "Similar" means the generated value is within 30% of the baseline value.
* The baseline is a validated synthetic model, not the real grid. Section 2 checks each grid's data on its own; where the baseline's data look wrong, disagreeing with it is not necessarily a fault of the generated grid.

## Scorecard

The bands (high / moderate / low) are only a reading aid, not a published standard: for percentages high is 80% or more and low is under 50%; for ratios high is within 10% of 1 and low is more than 30% away.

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

## 1. Lines, voltage by voltage (161 kV+)

Median values over every in-service line at each voltage, matched or not. Lengths are straight-line distances between the two ends (as in Level 1); lines under 1 km are left out of the per-km figures. X/R is reactance divided by resistance; rating is rateA.

| Voltage | Grid | Lines | R (ohm/km) | X (ohm/km) | B (uS/km) | X/R | Rating (MVA) |
|---|---|---:|---:|---:|---:|---:|---:|
| 330 kV | Validated V3 | 18 | 0.320 | 1.701 | 0.000 | 5.3 | 875 |
| 330 kV | Automated | 19 | 0.021 | 0.252 | 1.427 | 11.9 | 1,122 |
| 225 kV | Validated V3 | 7 | 0.160 | 0.797 | 0.000 | 5.0 | 740 |
| 225 kV | Automated | 1 | 0.052 | 0.428 | 3.954 | 8.3 | 542 |
| 161 kV | Validated V3 | 136 | 0.127 | 0.415 | 0.002 | 3.3 | 213 |
| 161 kV | Automated | 199 | 0.050 | 0.301 | 4.252 | 6.0 | 287 |

All values are in `line_parameters_by_kv.csv`.

## 2. Data checks on each grid by itself

These checks look at each grid alone, not at agreement. For an overhead line, reactance and charging per km are tied together by physics: from them one can work out the grid frequency, which should come out near 50 or 60 Hz. Other warning signs are lines with far less reactance per km than the rest at their voltage, higher-voltage lines with much more reactance per km than lower-voltage ones, and many transformers sharing exactly the same reactance.

* Validated V3, 330 kV lines: X and B per km imply 1 Hz, far from 50-60 Hz (median X 1.701 ohm/km, B 0.000 uS/km); one of the two is probably not realistic.
* Validated V3: 1 of its 18 lines at 330 kV has less than a quarter of the median reactance per km (1.701 ohm/km), for example K2BSP - Yendi, 0.0071 ohm/km over 349 km. Such lines draw much more flow than a real line would.
* Validated V3, 225 kV lines: X and B per km imply 0 Hz, far from 50-60 Hz (median X 0.797 ohm/km, B 0.000 uS/km); one of the two is probably not realistic.
* Validated V3, 161 kV lines: X and B per km imply 1 Hz, far from 50-60 Hz (median X 0.415 ohm/km, B 0.002 uS/km); one of the two is probably not realistic.
* Validated V3: 9 of its 136 lines at 161 kV have less than a quarter of the median reactance per km (0.415 ohm/km), for example Kasoa - Nkawkaw, 0.0035 ohm/km over 120 km; Mallam - A4BSP, 0.0036 ohm/km over 13 km; Kumasi - Konongo, 0.0036 ohm/km over 44 km. Such lines draw much more flow than a real line would.
* Validated V3: 225 kV lines have 1.9 times the reactance per km of 161 kV lines (0.80 vs 0.42 ohm/km); higher-voltage lines normally have about the same or lower reactance per km.
* Validated V3: 330 kV lines have 2.1 times the reactance per km of 225 kV lines (1.70 vs 0.80 ohm/km); higher-voltage lines normally have about the same or lower reactance per km.
* Validated V3: 15 of its 18 transformers (at 161 kV and above) have exactly the same reactance (0.016 pu on 100 MVA), which suggests a default value rather than transformer-by-transformer data.
* Automated, 330 kV lines: X and B per km imply 29 Hz, far from 50-60 Hz (median X 0.252 ohm/km, B 1.427 uS/km); one of the two is probably not realistic.
* Automated: 5 of its 19 lines at 330 kV have less than a quarter of the median reactance per km (0.252 ohm/km), for example Tamale Substation - Savelugu Substation 1, 0.0018 ohm/km over 27 km; Tema Substation 1 - Tema Substation 4, 0.0072 ohm/km over 2 km; Tema Substation 1 - Tema Substation 4, 0.0206 ohm/km over 2 km. Such lines draw much more flow than a real line would.
* Automated: 65 of its 199 lines at 161 kV have less than a quarter of the median reactance per km (0.301 ohm/km), for example Akwatia Substation - Tafo Substation, 0.0006 ohm/km over 55 km; Winneba Substation - Kasoa, 0.0008 ohm/km over 28 km; Ahafo Site - Mim Substation, 0.0008 ohm/km over 27 km. Such lines draw much more flow than a real line would.

Implied frequency from the median X and B per km: Validated V3 330 kV: 1 Hz; Validated V3 225 kV: 0 Hz; Validated V3 161 kV: 1 Hz; Automated 330 kV: 29 Hz; Automated 225 kV: 62 Hz; Automated 161 kV: 54 Hz.

## 3. Corridors in both grids (161 kV+)

A corridor is the connection between two substations (from Level 1). For each corridor that both grids have, its parallel circuits are combined: reactance in parallel, charging and rating added up. The two grids' corridors may differ in length, voltage and number of circuits; this compares what a power flow would see.

* 50 corridors are in both grids.
* Combined reactance is similar (within 30%) on 40% of them; the median generated / baseline ratio is 1.08.
* Total rating is similar on 16%; median ratio 1.35.
* Total charging (B) is similar on 0%; median ratio 5,077.61.

The corridors whose reactance differs most:

| Corridor | Validated V3 kV x circuits | Automated kV x circuits | Validated V3 X (pu) | Automated X (pu) | Ratio |
|---|---|---|---:|---:|---:|
| Akwatia - Tafo | 161 x 1 | 161 x 2 | 0.0874 | 0.0001 | 0.00 |
| Ayanfuri - Dunkwa | 161 x 1 | 161 x 2 | 0.0275 | 0.0001 | 0.00 |
| Buipe - Savannah | 161 x 1 | 161 x 1 | 0.1366 | 0.0005 | 0.00 |
| NewTamale - Tamale | 161 x 2 | 161/330 x 2 | 0.0094 | 0.0000 | 0.00 |
| Sawla - Wa | 161 x 1 | 161 x 2 | 0.1445 | 0.0008 | 0.01 |
| K2BSP - Kumasi | 161 x 1 | 161/330 x 2 | 0.0283 | 0.0002 | 0.01 |
| CapeCoast - Winneba | 161 x 2 | 161 x 7 | 0.0572 | 0.0005 | 0.01 |
| Nkawkaw - Tafo | 161 x 1 | 161 x 4 | 0.0942 | 0.0011 | 0.01 |
| Aboadze - CapeCoast | 161 x 2 | 161 x 3 | 0.0459 | 0.0011 | 0.02 |
| A3BSP - Achimota | 161 x 3 | 161 x 4 | 0.0064 | 0.0002 | 0.03 |

Every shared corridor is in `corridor_parameters.csv`.

## 4. Transformers at matched substations (161 kV+ on both sides)

* Validated V3 has 18 such transformers (17,490 MVA); Automated has 17 (17,000 MVA), of which 0 are at substations with no baseline match.
* 7 matched substations have transformers in both grids; their total MVA is similar (within 30%) at 57% of them.
* Substations with transformers in Validated V3 only: Dunkwa, Elubo, Nkawkaw, Yendi.
* Substations with transformers in Automated only: Bui, EnclavedPower, Kumasi, LomeAflao, Navrongo, NewTema, Savannah, Tamale.
* Median reactance on the transformer's own rating: 0.160 pu (Validated V3) and 0.016 pu (Automated). Real power transformers usually lie between about 0.05 and 0.20 pu on their own rating.

Per-substation values are in `transformers_by_site.csv`.

## 5. Generators at matched substations

* 7 matched substations have generation in both grids; their total Pmax is similar (within 30%) at 57% of them.
* Reactive limits per MW of capacity, median over units: Qmax/Pmax 0.38 (Validated V3) vs 0.47 (Automated); Qmin/Pmax -0.05 vs -0.11.

| Fuel | Validated V3 units | Validated V3 MW | Qmax/Pmax | Qmin/Pmax | Automated units | Automated MW | Qmax/Pmax | Qmin/Pmax |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| biogas | 1 | 0 | 0.50 | -0.50 | 1 | 0 | n/a | n/a |
| coal | 0 | 0 | n/a | n/a | 1 | 0 | n/a | n/a |
| gas | 14 | 3,872 | 0.38 | -0.05 | 12 | 2,048 | 0.51 | -0.11 |
| hydro | 3 | 1,606 | 0.38 | -0.05 | 3 | 1,580 | 0.38 | -0.05 |
| oil | 0 | 0 | n/a | n/a | 3 | 1,502 | 0.56 | -0.06 |
| solar | 6 | 112 | 0.50 | -0.50 | 15 | 194 | 0.33 | -0.33 |
| unknown | 0 | 0 | n/a | n/a | 3 | 0 | n/a | n/a |
| waste | 0 | 0 | n/a | n/a | 1 | 0 | 0.47 | -0.12 |

Largest baseline generation sites:

| Baseline site | Validated V3 MW | Automated MW | Validated V3 Qmax | Automated Qmax | Fuels |
|---|---:|---:|---:|---:|---|
| Takoradi | 1,663 | 0 | 637 | 0 | gas vs - |
| Akosombo | 1,387 | 1,020 | 531 | 392 | gas/hydro vs hydro |
| Mallam | 904 | 0 | 346 | 0 | gas vs - |
| NewTema | 472 | 0 | 181 | 0 | gas vs unknown/waste |
| Bui | 399 | 455 | 153 | 172 | hydro vs hydro/solar |
| Kpong | 184 | 160 | 70 | 61 | hydro vs hydro |
| Sunyani | 50 | 0 | 19 | 0 | solar vs - |
| Winneba | 40 | 40 | 20 | 13 | solar vs solar |
| Wa | 20 | 42 | 10 | 14 | solar vs solar |
| Bolgatanga | 2 | 0 | 1 | 0 | solar vs - |

Per-substation values are in `generators_by_site.csv`.

## How to read this

* Ratios near 1 mean the generated grid's data are like the baseline's. A ratio far from 1 is worth checking against Section 2 first: if the baseline's own values fail the data checks, the generated grid may be the more realistic one.
* Corridor values combine circuit count, length and per-km values, so a corridor can disagree because one grid has an extra circuit (see Level 1's circuit counts) rather than different line data.
* Agreement here is necessary but not sufficient: Level 3 checks whether the same data also give similar flows and voltages.

## Summary in plain words

Compared with Validated V3, Automated's lines have a reactance per km that is 85% lower at 330 kV, 46% lower at 225 kV, 28% lower at 161 kV. Their typical ratings are 28% higher at 330 kV, 27% lower at 225 kV, 35% higher at 161 kV. On the 50 corridors both grids share, the combined reactance agrees poorly (40% within 30%) and the ratings poorly (16%). Transformer capacity agrees partly at the 7 substations that have transformers in both grids, and generator capacity partly at the 7 shared generation sites; generators' reactive limits per MW are 23% larger in Automated. The data checks (Section 2) flag 8 problems in Validated V3's own data and 3 in Automated's, so some disagreements reflect doubtful data on one side rather than a fault of the generated grid. Bottom line: electrically, Automated is most like Validated V3 in transformer capacity and least like it in corridor ratings; power-flow differences at Level 3 may partly trace back to that.
