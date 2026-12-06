# Cascades comparison: Ghana_V3 vs Ghana_Auto

- Baseline result: `Cascades_CFS_AC_12-Oct-2026_15-58.mat`
- Generated result: `Cascades_CFS_AC_12-Oct-2026_16-05.mat`
- Hours are left out when more than 50% of their events collapse (lose the hour's entire demand); these are AC non-convergence, not physical blackouts.
- Excluded hours: Ghana_V3: none; Ghana_Auto: [1201, 5727, 5743, 8022].

## Summary

|  | Ghana_V3 all hours | Ghana_V3 kept | Ghana_Auto all hours | Ghana_Auto kept |
|---|---|---|---|---|
| Events | 18,000 | 18,000 | 18,000 | 14,000 |
| Events with any DNS | 12,890 | 12,890 | 13,350 | 9,365 |
| Events with outage-caused DNS | 2,557 | 2,557 | 5,173 | 1,192 |
| Collapses | 123 | 123 | 3,847 | 0 |
| Hours with a pre-contingency cut | 12 | 12 | 10 | 9 |
| Sum of DNS over all events (GW) | 10,447 | 10,447 | 11,377 | 4,206 |
| Share of total DNS that is pre-contingency cut | 96% | 96% | 45% | 97% |
| Sum of outage-caused DNS (GW) | 460 | 460 | 6,256 | 126 |
| Mean outage-caused DNS per event (MW) | 25.55 | 25.55 | 347.56 | 8.97 |
| Largest outage-caused DNS (MW) | 2,656 | 2,656 | 2,114 | 2,114 |

*Pre-contingency cut*: load shed before any outage because the starting AC OPF could not be solved at that hour's demand. Cascades adds it to every event of that hour. *Outage-caused DNS*: the rest.

![Risk curves](risk_curves.png)

## Agreement between the two grids (kept hours)

- Spearman rank correlation of corridor impact shares (+1 = same order, 0 = unrelated):
  - over the 57 corridors that exist in both grids (zero damage counts as lowest): **-0.02**
  - over the 33 corridors that caused damage in both grids: **0.22**
- Of the baseline's top 10 corridors, **7** exist in the generated grid and **0** are also in the generated grid's top 10.
- Topology overlap: 50 of 122 baseline line corridors also exist in the generated grid (after substation matching).
- Substation matching: 93 of 94 generated buses matched within 25 km; see `substation_matching.csv` to check them.

## Published critical components (Koomson et al., Table II) in both runs

Ranks below are corridor ranks (parallel circuits combined), so the paper's two Akosombo-Tafo circuits share one corridor rank.

| Paper rank | Component | Paper DNS (MW) | Ghana_V3 corridor rank | Ghana_Auto corridor rank |
|---|---|---|---|---|
| 1 | line: Akosombo to Tafo (161 kV) | 46.69 | 1 | 72 |
| 2 | line: Akosombo to Tafo (161 kV) | 39.99 | 1 | 72 |
| 3 | line: Nkawkaw to Tafo (161 kV) | 29.00 | 2 | 36 |
| 4 | transformer: Asiekpe 161/69 kV | 10.22 | 7 | no such corridor |
| 5 | line: Prestea to Tarkwa (161 kV) | 9.45 | 3 | exists, no impact |
| 6 | transformer: NewTamale 161/330 kV | 9.14 | 9 | 68 |
| 7 | transformer: Bolgatanga2 330/225 kV | 8.72 | 8 | exists, no impact |
| 8 | line: Asiekpe to Ho (69 kV) | 8.58 | 5 | no such corridor |
| 9 | line: Ho to Kpevee (69 kV) | 8.08 | 10 | no such corridor |
| 10 | line: Bolgatanga2 to NewTamale (330 kV) | 7.20 | 4 | exists, no impact |

## Most critical corridors in Ghana_V3

| Rank | Corridor (baseline substation names) | Circuits | Share | Rank in other grid | Share in other grid | Circuits in other grid |
|---|---|---|---|---|---|---|
| 1 | Akosombo - Tafo | 2 | 58.9% | 72 | 0.0% | 2 |
| 2 | Nkawkaw - Tafo | 1 | 6.9% | 36 | 0.1% | 4 |
| 3 | Prestea - Tarkwa | 1 | 4.3% | 0 impact | 0.0% | 1 |
| 4 | Bolgatanga2 - NewTamale | 1 | 2.0% | 0 impact | 0.0% | 1 |
| 5 | Asiekpe - Ho | 1 | 1.6% | absent | - | 0 |
| 6 | Sunyani - Techiman | 1 | 1.6% | 37 | 0.1% | 2 |
| 7 | Asiekpe (transformer) | 1 | 1.6% | absent | - | 0 |
| 8 | Bolgatanga2 (transformer) | 1 | 1.5% | 0 impact | 0.0% | 2 |
| 9 | NewTamale (transformer) | 1 | 1.5% | 68 | 0.0% | 1 |
| 10 | Ho - Kpevee | 1 | 1.4% | absent | - | 0 |
| 11 | Bogoso - Prestea | 1 | 1.4% | 0 impact | 0.0% | 1 |
| 12 | Bolgatanga - Zebilla | 1 | 1.3% | 6 | 2.4% | 1 |
| 13 | Kpandue - Kpevee | 1 | 1.2% | absent | - | 0 |
| 14 | Bogoso - Dunkwa | 1 | 0.9% | 61 | 0.0% | 1 |
| 15 | Berekum - Sunyani | 1 | 0.8% | 9 | 2.2% | 1 |

## Most critical corridors in Ghana_Auto

| Rank | Corridor (baseline substation names) | Circuits | Share | Rank in other grid | Share in other grid | Circuits in other grid |
|---|---|---|---|---|---|---|
| 1 | Aboadze - K2BSP | 1 | 53.9% | absent | - | 0 |
| 2 | Asawinso - Dunkwa | 1 | 6.0% | absent | - | 0 |
| 3 | LomeAflao - SunonAsogli | 1 | 5.1% | absent | - | 0 |
| 4 | Juabeso - Mim | 1 | 2.8% | 117 | 0.0% | 1 |
| 5 | LomeAflao (transformer) | 1 | 2.5% | absent | - | 0 |
| 6 | Bolgatanga - Zebilla | 1 | 2.4% | 12 | 1.3% | 1 |
| 7 | Asiekpe - Kpevee | 1 | 2.3% | absent | - | 0 |
| 8 | Kenyase - Kumasi | 1 | 2.3% | 23 | 0.5% | 1 |
| 9 | Berekum - Sunyani | 1 | 2.2% | 15 | 0.8% | 1 |
| 10 | Akosombo - Asiekpe | 1 | 2.1% | 48 | 0.1% | 2 |
| 11 | Bolgatanga (internal line) | 1 | 1.8% | absent | - | 0 |
| 12 | Kasoa - Mallam | 2 | 1.6% | absent | - | 0 |
| 13 | Kumasi - Obuasi | 2 | 1.6% | absent | - | 0 |
| 14 | Volta (internal line) | 4 | 1.4% | absent | - | 0 |
| 15 | Aboadze (internal line) | 4 | 1.3% | absent | - | 0 |

## Branch ranking, Ghana_V3 (kept hours)

| Rank | Type | Branch | Impact (MW) | Share | Overloads |
|---|---|---|---|---|---|
| 1 | line | Akosombo_161kV - Tafo_161kV | 154,528 | 30.2% | 56 |
| 2 | line | Akosombo_161kV - Tafo_161kV | 147,076 | 28.7% | 59 |
| 3 | line | Nkawkaw_161kV - Tafo_161kV | 35,202 | 6.9% | 0 |
| 4 | line | Prestea_161kV - Tarkwa_161kV | 22,087 | 4.3% | 0 |
| 5 | line | Bolgatanga2_330kV - NewTamale_330kV | 10,089 | 2.0% | 0 |
| 6 | line | Asiekpe_69kV - Ho_69kV | 8,329 | 1.6% | 0 |
| 7 | line | Sunyani_161kV - Techiman_161kV | 7,968 | 1.6% | 0 |
| 8 | transformer | Asiekpe_161kV - Asiekpe_69kV | 7,967 | 1.6% | 0 |
| 9 | transformer | Bolgatanga2_330kV - Bolgatanga2_225kV | 7,790 | 1.5% | 0 |
| 10 | transformer | NewTamale_161kV - NewTamale_330kV | 7,785 | 1.5% | 0 |
| 11 | line | Ho_69kV - Kpevee_69kV | 7,395 | 1.4% | 0 |
| 12 | line | Bogoso_161kV - Prestea_161kV | 7,138 | 1.4% | 0 |
| 13 | line | Bolgatanga_161kV - Zebilla_161kV | 6,799 | 1.3% | 0 |
| 14 | line | Kpandue_69kV - Kpevee_69kV | 6,094 | 1.2% | 0 |
| 15 | line | Bogoso_161kV - Dunkwa_161kV | 4,803 | 0.9% | 0 |

## Branch ranking, Ghana_Auto (kept hours)

| Rank | Type | Branch | Impact (MW) | Share | Overloads |
|---|---|---|---|---|---|
| 1 | line | Aboadze Substation_330kV - Mamponteng Substation 2_330kV | 75,954 | 53.9% | 0 |
| 2 | line | Dunkwa_161kV - Asawinso Substation_161kV | 8,484 | 6.0% | 0 |
| 3 | line | Tema Substation 3_330kV - Lome Substation_330kV | 7,216 | 5.1% | 0 |
| 4 | line | Juabeso Substation_161kV - Mim Substation_161kV | 3,883 | 2.8% | 0 |
| 5 | transformer | Lome Substation_161kV - Lome Substation_330kV | 3,588 | 2.5% | 0 |
| 6 | line | Bolgatanga Substation 2_161kV - Zebilla Substation_161kV | 3,315 | 2.4% | 0 |
| 7 | line | Kpeve Substation_161kV - Asiekpe Substaion_161kV | 3,194 | 2.3% | 0 |
| 8 | line | Ahafo Site_161kV - Kumasi Substation_161kV | 3,184 | 2.3% | 0 |
| 9 | line | Berekum Substation_161kV - Volta River Authority_161kV | 3,133 | 2.2% | 0 |
| 10 | line | Akropong Substation_161kV - Asiekpe Substaion_161kV | 2,979 | 2.1% | 0 |
| 11 | line | Bolgatanga Substation 2_161kV - Bolgatanga Substation 1_161kV | 2,605 | 1.9% | 0 |
| 12 | line | Obuasi Substation_161kV - ECG Substation_161kV | 2,208 | 1.6% | 0 |
| 13 | line | Tema Substation 1_161kV - Tema Substation 2_161kV | 1,786 | 1.3% | 0 |
| 14 | line | Shama Junction Substation_330kV - Aboadze Substation_330kV | 1,774 | 1.3% | 0 |
| 15 | line | Kasoa_161kV - Gbawe Substation_161kV | 1,702 | 1.2% | 0 |

## Hour by hour, Ghana_V3

| Hour | Demand (MW) | x case load | Pre-contingency cut | Events with outage DNS | Collapses | Flag |
|---|---|---|---|---|---|---|
| 8565 | 3,952 | 1.49 | 1,383 (35%) | 160 | 11 |  |
| 8757 | 3,938 | 1.49 | 1,378 (35%) | 101 | 0 |  |
| 1004 | 3,385 | 1.28 | 846 (25%) | 121 | 0 |  |
| 1201 | 2,209 | 0.83 | 0 (0%) | 115 | 0 |  |
| 2637 | 3,604 | 1.36 | 1,081 (30%) | 132 | 1 |  |
| 2877 | 3,604 | 1.36 | 1,081 (30%) | 115 | 0 |  |
| 1620 | 2,608 | 0.98 | 0 (0%) | 148 | 14 |  |
| 2801 | 2,858 | 1.08 | 286 (10%) | 146 | 14 |  |
| 4245 | 3,541 | 1.34 | 885 (25%) | 167 | 10 |  |
| 4341 | 3,537 | 1.34 | 884 (25%) | 161 | 13 |  |
| 5727 | 2,347 | 0.89 | 0 (0%) | 143 | 0 |  |
| 5743 | 2,178 | 0.82 | 0 (0%) | 137 | 0 |  |
| 6213 | 3,462 | 1.31 | 865 (25%) | 164 | 14 |  |
| 7845 | 3,459 | 1.31 | 865 (25%) | 132 | 16 |  |
| 7911 | 2,776 | 1.05 | 139 (5%) | 129 | 14 |  |
| 6881 | 2,669 | 1.01 | 0 (0%) | 180 | 0 |  |
| 3695 | 2,931 | 1.11 | 293 (10%) | 139 | 16 |  |
| 8022 | 2,376 | 0.90 | 0 (0%) | 167 | 0 |  |

## Hour by hour, Ghana_Auto

| Hour | Demand (MW) | x case load | Pre-contingency cut | Events with outage DNS | Collapses | Flag |
|---|---|---|---|---|---|---|
| 8565 | 3,134 | 1.49 | 783 (25%) | 113 | 0 |  |
| 8757 | 3,123 | 1.49 | 781 (25%) | 101 | 0 |  |
| 1004 | 2,684 | 1.28 | 268 (10%) | 81 | 0 |  |
| 1201 | 1,752 | 0.83 | 0 (0%) | 993 | 959 | **excluded** |
| 2637 | 2,858 | 1.36 | 429 (15%) | 77 | 0 |  |
| 2877 | 2,857 | 1.36 | 429 (15%) | 79 | 0 |  |
| 1620 | 2,068 | 0.98 | 0 (0%) | 59 | 0 |  |
| 2801 | 2,266 | 1.08 | 0 (0%) | 71 | 0 |  |
| 4245 | 2,808 | 1.34 | 421 (15%) | 91 | 0 |  |
| 4341 | 2,805 | 1.34 | 421 (15%) | 95 | 0 |  |
| 5727 | 1,861 | 0.89 | 0 (0%) | 996 | 960 | **excluded** |
| 5743 | 1,727 | 0.82 | 1,040 (60%) | 996 | 964 | **excluded** |
| 6213 | 2,745 | 1.31 | 274 (10%) | 104 | 0 |  |
| 7845 | 2,743 | 1.31 | 274 (10%) | 86 | 0 |  |
| 7911 | 2,201 | 1.05 | 0 (0%) | 78 | 0 |  |
| 6881 | 2,116 | 1.01 | 0 (0%) | 59 | 0 |  |
| 3695 | 2,324 | 1.11 | 0 (0%) | 98 | 0 |  |
| 8022 | 1,884 | 0.90 | 0 (0%) | 996 | 964 | **excluded** |

## Files

- `corridor_comparison.csv`: every corridor in either grid with its rank and share in both
- `branch_ranking_<grid>.csv`: every branch with impact > 0
- `hourly_<grid>.csv`: the hour-by-hour decomposition
- `substation_matching.csv`: how each generated bus was matched to a baseline substation
- `risk_curves.png`: complementary cumulative distribution of DNS, as in the paper's Fig. 4
