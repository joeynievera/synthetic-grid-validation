# Grid validation results: South Korea

This file explains the numbers in `south_korea_kpg_birchfield_results.json` in plain words.

## What was done

Each grid was measured with the validation checks from Birchfield et al. (2017), *A Metric-Based Validation Process to Assess the Realism of Synthetic Power Grids*. That paper measured real power grids and reported the range of values they normally fall in. A grid whose value falls inside the range looks realistic on that check; a value outside it is worth a closer look.

**Where the expected ranges come from:** Birchfield et al. (2017), real US grids.

**Important:** unless changed for this country, the expected ranges describe grids in the United States. A value outside the range does not automatically mean a grid is wrong. It can also mean the country is genuinely different, or that the model is simplified (for example, many real substations merged into one bus).

## Summary

26 checks were applied to each grid.

| Grid | Within range | Outside range | Not available |
|---|---:|---:|---:|
| KPG 193 (2025) | 6 | 19 | 1 |

## All checks

- **Within range**: the grid looks like real grids on this check.
- **Too low / Too high**: the value is outside the expected range.
- **Not available**: the grid lacks the data this check needs (the reason is given).

Network-shape checks are done separately for lower-voltage lines (`<200kV tier`) and higher-voltage lines (`>=200kV tier`), using only the largest connected part of each.

| Check | What it measures | Expected | KPG 193 (2025) |
|---|---|---|---|
| Buses per substation | Average number of buses (connection points) inside one substation. | 1.7-3.5 | 1.00: **Too low** |
| Substations below 200 kV | Share of substations that have a bus below 200 kV. | 85-100% | 51.3%: **Too low** |
| Substations above 200 kV | Share of substations that have a bus above 200 kV. | 7-25% | 48.7%: **Too high** |
| Substations with load | Share of substations that supply customers. | 75-90% | 98.4%: **Too high** |
| Load per bus | Average load at the buses that have any load. | 6-18 MW | 307.2 MW: **Too high** |
| Substations with a generator | Share of substations with a power plant connected. | 5-25% | 29.5%: **Too high** |
| Generation capacity / load | Total power plant capacity divided by total load (how much spare capacity there is). | 1.2-1.6 | 1.92: **Too high** |
| Generation capacity / load, incl. extra capacity | Same, also counting capacity listed outside the main generator table (e.g. separate solar/wind files). | 1.2-1.6 | 2.63: **Too high** |
| Generators of 25-200 MW | Share of generators that are mid-sized (25 to 200 MW). | >=40% | 8.9%: **Too low** |
| Generators above 200 MW | Share of generators that are large (over 200 MW). | 5-20% | 90.0%: **Too high** |
| Generators switched on | Share of generators that are running in this snapshot. | 60-80% | 51.1%: **Too low** |
| Generators running above 80% | Share of running generators producing more than 80% of their maximum. | >=50% | 76.3%: **Within range** |
| Generator reactive-power limits | Share of generators whose reactive-power limit is 40-55% of their real-power limit. | >=70% | 100.0%: **Within range** |
| Transformer reactance | Share of transformers whose reactance (on their own rating) is between 0.05 and 0.2 per unit. | >=80% | **Not available (no transformers in this grid)** |
| Lines per substation (<200kV tier) | How meshed the network is: number of lines divided by number of substations. | 1.1-1.4 | 2.69: **Too high** |
| Lines on the shortest possible network (<200kV tier) | Share of lines that are part of the minimum spanning tree (the shortest set of lines that still connects every substation). | 45-55% | 74.8%: **Too high** |
| Total line length / shortest possible length (<200kV tier) | How much longer the real network is than the minimum spanning tree. | 1.2-2.2 | 1.54: **Within range** |
| Lines between next-door neighbours (<200kV tier) | Share of lines joining substations that are direct map neighbours (Delaunay separation 1). | 65-80% | 91.3%: **Too high** |
| Lines skipping one neighbour (<200kV tier) | Share of lines joining substations one neighbour apart (Delaunay separation 2). | 15-25% | 8.7%: **Too low** |
| Lines skipping two or more neighbours (<200kV tier) | Share of lines joining substations farther apart (Delaunay separation 3 or more). | 3-10% | 0.0%: **Too low** |
| Lines per substation (>=200kV tier) | How meshed the network is: number of lines divided by number of substations. | 1.1-1.4 | 2.65: **Too high** |
| Lines on the shortest possible network (>=200kV tier) | Share of lines that are part of the minimum spanning tree (the shortest set of lines that still connects every substation). | 45-55% | 76.4%: **Too high** |
| Total line length / shortest possible length (>=200kV tier) | How much longer the real network is than the minimum spanning tree. | 1.2-2.2 | 1.73: **Within range** |
| Lines between next-door neighbours (>=200kV tier) | Share of lines joining substations that are direct map neighbours (Delaunay separation 1). | 65-80% | 74.0%: **Within range** |
| Lines skipping one neighbour (>=200kV tier) | Share of lines joining substations one neighbour apart (Delaunay separation 2). | 15-25% | 24.4%: **Within range** |
| Lines skipping two or more neighbours (>=200kV tier) | Share of lines joining substations farther apart (Delaunay separation 3 or more). | 3-10% | 1.6%: **Too low** |

## Basic facts (for context; no expected range)

| Fact | KPG 193 (2025) |
|---|---:|
| Buses | 193 |
| Substations | 193 |
| Total load | 58,077.4 MW |
| Generators | 190 |
| Lines and cables | 746 |
| Transformers | 0 |
| HVDC links | 2 |
| Buses with negative load | 3 |
| Areas | 14 |
| Lines between areas | 31.6% |

## Where each grid's data came from

**KPG 193 (2025)**

- transformers identified by rule: comment
- coordinates from korea_bus_metadata_2025.csv (columns bus_id, Latitude, Longitude, name name_English, area area)
- area names from korea_bus_area_codes_2025.csv (columns area, area_name_eng)
- generator metadata row order verified against mpc.gen using column bus_id
- generator names from korea_generator_metadata_2025.csv columns ['plant_name_kor', 'unit_name']
- generator fuel from korea_generator_metadata_2025.csv column gen_type
- extra capacity from korea_solar_generators_2025.csv (columns bus_ID, Pmax [MW]): 193 buses with capacity, 31,964 MW
- extra capacity from korea_wind_generators_2025.csv (columns bus_ID, Pmax [MW]): 94 buses with capacity, 3,017 MW
- extra capacity from korea_hydropower_generators_2025.csv (columns bus_ID, Pmax [MW]): 19 buses with capacity, 6,270 MW

## Words used here

- **Bus**: a connection point in the grid model. A substation can contain several buses (for example, one per voltage level).
- **Substation**: a physical site where lines meet and voltage is changed.
- **Load**: electricity used by customers, in megawatts (MW).
- **Line / branch**: a connection between two buses. Transformers are also branches.
- **kV**: kilovolts, the voltage level of a line or bus.
- **Minimum spanning tree**: the shortest possible set of lines that still connects every substation.
- **Delaunay triangulation**: a way of linking each substation to its nearest neighbours on the map; real lines mostly connect neighbours.
