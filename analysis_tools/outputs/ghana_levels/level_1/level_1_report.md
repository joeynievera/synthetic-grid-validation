# Level 1: geometry and topology (Ghana): Validated V3 vs. Automated

This level asks whether the generated grid puts its substations, lines, load and generation in the same places as the baseline, and connects them the same way. No electrical data (impedances, ratings) is used yet; that is Level 2.

* **Baseline:** Validated V3 (`GhanaGrid_V3.m`). **Generated:** Automated (`ghana_ac_feasible.m`).
* **Comparable voltages:** lines at 161 kV and above, the lowest line voltage both grids model. (All-voltage figures are given where they differ.)
* **Matching:** each generated substation is matched to the nearest baseline substation; a same-named one wins a near tie. Matches farther than 25 km are not made. The full list is in `site_matches.csv`.
* The baseline is a validated synthetic model, not the real grid; agreement with it means "as realistic as the validated model", not "identical to reality".

## Scorecard

The bands (high / moderate / low) are only a reading aid, not a published standard: for percentages high is 80% or more and low is under 50%; for ratios high is within 10% of 1 and low is more than 30% away; for correlations high is 0.7 or more and low is under 0.4.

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

## 1. Substations: are they in the same places?

The generated grid has 77 substations (sites); 76 of them (99%) lie within 25 km of a baseline site and were matched. The median distance to the matched site is 0.1 km; 67% are within 1 km and 75% within 5 km. The names agree for 62% of the matches.

The baseline has 90 sites, of which 84 have equipment at 161 kV or above. 10 of these lie outside the generated grid's area (the outline around its substations, widened by 25 km), for example in a neighbouring country it does not model: Abobo, Bingerville, Efasu, Kara, Kodeni, Moyassue, OuagaSud, Riviera, Sinkasse, Zagtouli. Sites outside the area hold 5% of the baseline load.

Of the 74 sites inside the area, 56 (76%) have at least one generated site matched to them (67% if the sites outside the area are counted too). The covered sites hold 86% of the baseline load.

**Baseline sites at 161 kV+ inside the area with no generated counterpart (18):** A4BSP, Adubuliyili, BRElubo, Davie, Dunkwa2, ESAyanfuri, ESKenyase, K3BSP, KarPower, Karpower, Kintampo, KpongGS, Nayagnia, NewAbirem, NewObuasi, NewTarkwa, PP330, SmelterI.

**Generated sites with no baseline site within 25 km:** Savelugu Substation 2 (nearest baseline site is Tamale at 28.9 km).

**Baseline sites that several generated sites were matched to** (the generated grid splits one baseline site, or places two sites close together):

| Baseline site | Generated sites (distance) |
|---|---|
| Aboadze | Aboadze Substation (0.1 km); Shama Junction Substation (0.7 km) |
| Achimota | Station D (3.5 km); Medina Estates Substation 2 (6.1 km) |
| Akyempim | Akyempim (0.1 km); Aboso Substation 2 (15.6 km) |
| Bolgatanga | Bolgatanga Substation 1 (18.8 km); Bolgatanga Substation 2 (0.0 km) |
| CapeCoast | Elmina Substation (11.1 km); Saltpond Substation (23.7 km); Cape Coast Substation 1 (0.0 km); Cape Coast Substation 2 (10.9 km) |
| JNSunonAsogli | Aburi Substation (10.3 km); Tema Substation 6 (4.9 km) |
| K2BSP | Mamponteng Substation 1 (7.5 km); Mamponteng Substation 2 (0.1 km) |
| Kasoa | Kasoa (0.0 km); Kasoa Substation (8.0 km) |
| Kpong | Kpong Generating Station (9.3 km); Kpong (0.0 km) |
| Kumasi | Kumasi Substation (0.1 km); ECG Substation (4.5 km) |
| NewTema | Tema Substation 2 (6.9 km); Tema Substation 5 (0.8 km) |
| Sunyani | Volta River Authority (0.1 km); Duayaw Nkwanta Substation (16.5 km) |
| Tamale | Gridco Substation Tamale (0.0 km); Savelugu Substation 1 (15.1 km) |
| Tarkwa | Tarkwa Substation 1 (0.1 km); Aboso Substation 1 (7.2 km); Tarkwa Substation 2 (3.3 km) |
| Volta | Tema Substation 1 (0.0 km); Kpone (4.5 km) |

**Matches more than 5 km apart** (check these first; the generated site may be misplaced or may be a site the baseline does not have):

| Generated site | Matched baseline site | km | How matched |
|---|---|---:|---|
| Saltpond Substation | CapeCoast | 23.7 | location only |
| Bibiani Substation | Bibiani | 20.7 | name, 3.4 km farther than the nearest site (Asawinso) |
| Bolgatanga Substation 1 | Bolgatanga | 18.8 | location + name |
| Duayaw Nkwanta Substation | Sunyani | 16.5 | location only |
| Aboso Substation 2 | Akyempim | 15.6 | location only |
| Savelugu Substation 1 | Tamale | 15.1 | location only |
| Elmina Substation | CapeCoast | 11.1 | location only |
| Cape Coast Substation 2 | CapeCoast | 10.9 | location + name |
| Aburi Substation | JNSunonAsogli | 10.3 | location only |
| Kpong Generating Station | Kpong | 9.3 | location + name |
| Prestea Substation | Bogoso | 8.2 | location only |
| Kasoa Substation | Kasoa | 8.0 | location + name |
| Mamponteng Substation 1 | K2BSP | 7.5 | location only |
| Aboso Substation 1 | Tarkwa | 7.2 | location only |
| Tema Substation 2 | NewTema | 6.9 | name, 1.6 km farther than the nearest site (Volta) |
| Navrongo Substation | Navrongo | 6.4 | name, 2.2 km farther than the nearest site (Nayagnia) |
| Medina Estates Substation 2 | Achimota | 6.1 | location only |
| Leo Substation | Tumu | 5.5 | location only |
| Lome Substation | LomeAflao | 5.1 | location + name |

**Highest voltage at matched sites:** the same in 79% of matches.

| Baseline highest kV | Generated highest kV | Matched sites |
|---:|---:|---:|
| 330 | 330 | 8 |
| 330 | 161 | 7 |
| 225 | 225 | 2 |
| 161 | 330 | 7 |
| 161 | 161 | 50 |
| 69 | 161 | 1 |
| 30 | 161 | 1 |

## 2. Corridors: are the same places connected? (161 kV+)

A corridor is the connection between two substations; parallel circuits count once. Generated corridors are written in baseline names using the matches above.

* Inside the generated grid's area the baseline has 100 corridors (11 more reach sites outside it), and the generated grid has 83. **50 are in both**: 50% of the baseline's and 60% of the generated grid's.
* Of the 50 baseline corridors the generated grid lacks, 12 are bypassed: their two ends are joined through one intermediate substation. Counting those, 62% of baseline corridors are reproduced or bypassed.
* Where a corridor is in both grids, it has the same voltage in 98% of cases and the same number of circuits in 56%.
* 1 generated corridors touch an unmatched site, and 38 generated lines join two generated sites that matched the same baseline site (not counted as corridors).
* At all voltages and with no area limit: 51 of the baseline's 117 corridors are among the generated grid's 83.

Every corridor and its status is in `corridors.csv`; `corridor_map.html` draws them (black = in both, blue = baseline only, dashed blue = bypassed, orange = generated only).

## 3. Line lengths (161 kV+)

Lengths are straight-line distances between the two ends (real routes are longer, but both grids are measured the same way).

| Voltage | Validated V3 lines | Validated V3 km | median km | Automated lines | Automated km | median km |
|---|---:|---:|---:|---:|---:|---:|
| 330 kV | 18 | 2,406 | 158.8 | 19 | 1,136 | 5.3 |
| 225 kV | 7 | 1,115 | 169.3 | 1 | 70 | 69.9 |
| 161 kV | 136 | 6,408 | 45.4 | 199 | 5,390 | 15.0 |
| **All** | 161 | 9,929 | 48.6 | 219 | 6,596 | 14.5 |

The largest gap between the two length distributions (Kolmogorov-Smirnov statistic) is 0.30 (0 = identical, 1 = no overlap).

## 4. Load and generation: are they in the same places?

Each grid's load is turned into shares (percent of its own total), so a different national total does not count against it. The overlap is the share both grids put in the same place: 100% means the same spatial pattern.

* Total load: 2,648 MW (Validated V3) vs 2,100 MW (Automated). Total generating capacity: 5,590 MW vs 5,323 MW.
* Load overlap: 49% substation by substation, 61% by 1-degree region. The load-weighted centres are 30 km apart.
* Generation overlap: 30% substation by substation, 66% by region; the capacity-weighted centres are 19 km apart.
* 64% of the generated grid's capacity is within 25 km of a baseline site with the same fuel; 76% of the baseline's capacity has a same-fuel generated plant that close.

| Fuel | Validated V3 MW | Automated MW | Same-substation overlap | Same-region overlap |
|---|---:|---:|---:|---:|
| biogas | 0.1 | 0 | n/a | n/a |
| gas | 3,872 | 2,048 | 0% | 44% |
| hydro | 1,606 | 1,580 | 99% | 100% |
| oil | 0 | 1,502 | n/a | n/a |
| solar | 112 | 194 | 38% | 39% |
| waste | 0 | 0.1 | n/a | n/a |

Fuels with 1 MW or more in only one grid: oil (1,502 MW, Automated only). This often means the two files label the same plants differently (e.g. a gas plant that can also burn oil); compare the plant names in the two case files before reading it as a real difference.

Largest baseline generation sites and what the generated grid has there:

| Baseline site | Validated V3 MW | Automated MW | Generated sites matched here |
|---|---:|---:|---|
| Takoradi | 1,663 | 0 | Takoradi Sub-Station |
| Akosombo | 1,387 | 1,020 | Akropong Substation |
| Mallam | 904 | 0 | Gbawe Substation |
| NewTema | 472 | 0 | Tema Substation 2; Tema Substation 5 |
| KarPower | 470 | 0 | none |
| Bui | 399 | 455 | Bui Hydro Substation |
| Kpong | 184 | 160 | Kpong Generating Station; Kpong |
| Sunyani | 50 | 0 | Volta River Authority; Duayaw Nkwanta Substation |
| Winneba | 40 | 40 | Winneba Substation |
| Wa | 20 | 42 | Wa Substation |

Per-site load and generation for both grids are in `baseline_sites.csv`.

## 5. Network shape (161 kV+)

Each substation is a point and each corridor a link. These numbers describe how the network is wired, independent of where it is. Each grid is measured whole, in its own substations (the baseline including any sites outside the generated grid's area).

| Measure | Validated V3 | Automated |
|---|---:|---:|
| Substations with lines | 82 | 77 |
| Corridors | 111 | 107 |
| Average corridors per substation | 2.71 | 2.78 |
| Most corridors at one substation | 8 | 8 |
| Substations at the end of a single corridor (%) | 28 | 21 |
| Clustering (how often two neighbours are also linked) | 0.14 | 0.17 |
| Separate islands | 2 | 1 |
| Largest island (% of substations) | 98 | 100 |
| Longest shortest route (corridors) | 13 | 15 |
| Average route length (corridors) | 5.4 | 5.8 |
| Corridors whose loss splits the network | 32 | 23 |
| ... as % of corridors | 29 | 21 |
| Substations whose loss splits the network | 21 | 23 |
| Busiest substation | Volta | Tema Substation 1 (= Volta) |

How many substations have 1, 2, 3, ... corridors:

| Corridors | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Validated V3 | 23 | 19 | 15 | 16 | 5 | 2 | 1 | 1 |
| Automated | 16 | 19 | 23 | 8 | 9 | 1 | 0 | 1 |

**Hubs** (the 5 substations most routes pass through):

| Rank | Validated V3 | Automated (matched baseline site) |
|---:|---|---|
| 1 | Kumasi | Aboadze Substation (Aboadze) |
| 2 | Akosombo | Mamponteng Substation 2 (K2BSP) |
| 3 | Volta | Tema Substation 1 (Volta) |
| 4 | Aboadze | Bui Hydro Substation (Bui) |
| 5 | K2BSP | Tamale Substation (NewTamale) |

3 of the 5 hubs are the same site in both grids. Over the 56 matched substations, the number of corridors per substation has a rank correlation of 0.47 between the grids (1 = the same order).

## How to read this

* Low corridor agreement with high substation agreement means the generated grid has the right places but wires them differently; the bypass figure shows whether it at least connects the same neighbourhoods.
* A matched pair far apart, or a baseline site with no counterpart, is worth checking by name and map before drawing conclusions: the generated grid's names and positions come from public data and are not always right.
* Agreement here is necessary but not sufficient for realism: Levels 2 to 7 check whether the same places also behave the same electrically.

## Summary in plain words

Automated places its substations mostly where Validated V3 has them: 76 of its 77 substations sit on or near a Validated V3 substation (half of them within 0.1 km), and it has a counterpart for 76% of the Validated V3 substations in the area it models. The wiring between those places agrees partly: only 50% of Validated V3's direct connections (161 kV and above) also exist in Automated (62% if a one-stop detour counts), and 60% of Automated's connections exist in Validated V3. Automated's lines are typically 70% shorter (median 15 km against 49 km), and its network has 34% less line length in total. Load is spread partly like Validated V3's at the regional level (61% overlap) and generation mostly (66%). By fuel, hydro plants are in the same regions (100%) but gas plants much less so (44%). Part of the generation difference is labelling: oil appears in only one grid. In overall shape the two networks are similar (about 2.7 and 2.8 connections per substation), 3 of the 5 most important hubs are the same, and Validated V3's main hub, Kumasi, is not one of Automated's top 5. Bottom line: at this level Automated is most like Validated V3 in substation placement and least like it in which places are connected; differences found at later levels (power flow, outages) may partly trace back to that.
