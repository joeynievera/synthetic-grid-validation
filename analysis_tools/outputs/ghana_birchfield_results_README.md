# Grid validation results: Ghana

This file explains the numbers in `ghana_birchfield_results.json` in plain words.

## What was done

Each grid was measured with the validation checks from Birchfield et al. (2017), *A Metric-Based Validation Process to Assess the Realism of Synthetic Power Grids*. That paper measured real power grids and reported the range of values they normally fall in. A grid whose value falls inside the range looks realistic on that check; a value outside it is worth a closer look.

**Where the expected ranges come from:** Birchfield et al. (2017), real US grids.

**Important:** unless changed for this country, the expected ranges describe grids in the United States. A value outside the range does not automatically mean a grid is wrong. It can also mean the country is genuinely different, or that the model is simplified (for example, many real substations merged into one bus).

## Summary

25 checks were applied to each grid.

| Grid | Within range | Outside range | Not available |
|---|---:|---:|---:|
| Validated V3 | 7 | 18 | 0 |
| Automated | 7 | 18 | 0 |

## All checks

- **Within range**: the grid looks like real grids on this check.
- **Too low / Too high**: the value is outside the expected range.
- **Not available**: the grid lacks the data this check needs (the reason is given).

Network-shape checks are done separately for lower-voltage lines (`<200kV tier`) and higher-voltage lines (`>=200kV tier`), using only the largest connected part of each.

| Check | What it measures | Expected | Validated V3 | Automated |
|---|---|---|---|---|
| Buses per substation | Average number of buses (connection points) inside one substation. | 1.7-3.5 | 1.19: **Too low** | 1.22: **Too low** |
| Substations below 200 kV | Share of substations that have a bus below 200 kV. | 85-100% | 85.6%: **Within range** | 97.4%: **Within range** |
| Substations above 200 kV | Share of substations that have a bus above 200 kV. | 7-25% | 27.8%: **Too high** | 22.1%: **Within range** |
| Substations with load | Share of substations that supply customers. | 75-90% | 70.0%: **Too low** | 100.0%: **Too high** |
| Load per bus | Average load at the buses that have any load. | 6-18 MW | 42.0 MW: **Too high** | 26.9 MW: **Too high** |
| Substations with a generator | Share of substations with a power plant connected. | 5-25% | 13.3%: **Within range** | 32.5%: **Too high** |
| Generation capacity / load | Total power plant capacity divided by total load (how much spare capacity there is). | 1.2-1.6 | 2.11: **Too high** | 2.53: **Too high** |
| Generators of 25-200 MW | Share of generators that are mid-sized (25 to 200 MW). | >=40% | 33.3%: **Too low** | 35.5%: **Too low** |
| Generators above 200 MW | Share of generators that are large (over 200 MW). | 5-20% | 41.7%: **Too high** | 29.0%: **Too high** |
| Generators switched on | Share of generators that are running in this snapshot. | 60-80% | 100.0%: **Too high** | 79.5%: **Within range** |
| Generators running above 80% | Share of running generators producing more than 80% of their maximum. | >=50% | 41.7%: **Too low** | 74.2%: **Within range** |
| Generator reactive-power limits | Share of generators whose reactive-power limit is 40-55% of their real-power limit. | >=70% | 25.0%: **Too low** | 41.9%: **Too low** |
| Transformer reactance | Share of transformers whose reactance (on their own rating) is between 0.05 and 0.2 per unit. | >=80% | 85.7%: **Within range** | 0.0%: **Too low** |
| Lines per substation (<200kV tier) | How meshed the network is: number of lines divided by number of substations. | 1.1-1.4 | 1.96: **Too high** | 2.65: **Too high** |
| Lines on the shortest possible network (<200kV tier) | Share of lines that are part of the minimum spanning tree (the shortest set of lines that still connects every substation). | 45-55% | 72.9%: **Too high** | 77.9%: **Too high** |
| Total line length / shortest possible length (<200kV tier) | How much longer the real network is than the minimum spanning tree. | 1.2-2.2 | 1.74: **Within range** | 1.46: **Within range** |
| Lines between next-door neighbours (<200kV tier) | Share of lines joining substations that are direct map neighbours (Delaunay separation 1). | 65-80% | 72.9%: **Within range** | 82.1%: **Too high** |
| Lines skipping one neighbour (<200kV tier) | Share of lines joining substations one neighbour apart (Delaunay separation 2). | 15-25% | 24.0%: **Within range** | 15.8%: **Within range** |
| Lines skipping two or more neighbours (<200kV tier) | Share of lines joining substations farther apart (Delaunay separation 3 or more). | 3-10% | 3.1%: **Within range** | 2.1%: **Too low** |
| Lines per substation (>=200kV tier) | How meshed the network is: number of lines divided by number of substations. | 1.1-1.4 | 1.00: **Too low** | 1.27: **Within range** |
| Lines on the shortest possible network (>=200kV tier) | Share of lines that are part of the minimum spanning tree (the shortest set of lines that still connects every substation). | 45-55% | 100.0%: **Too high** | 100.0%: **Too high** |
| Total line length / shortest possible length (>=200kV tier) | How much longer the real network is than the minimum spanning tree. | 1.2-2.2 | 1.00: **Too low** | 1.00: **Too low** |
| Lines between next-door neighbours (>=200kV tier) | Share of lines joining substations that are direct map neighbours (Delaunay separation 1). | 65-80% | 100.0%: **Too high** | 85.7%: **Too high** |
| Lines skipping one neighbour (>=200kV tier) | Share of lines joining substations one neighbour apart (Delaunay separation 2). | 15-25% | 0.0%: **Too low** | 14.3%: **Too low** |
| Lines skipping two or more neighbours (>=200kV tier) | Share of lines joining substations farther apart (Delaunay separation 3 or more). | 3-10% | 0.0%: **Too low** | 0.0%: **Too low** |

## Basic facts (for context; no expected range)

| Fact | Validated V3 | Automated |
|---|---:|---:|
| Buses | 107 | 94 |
| Substations | 90 | 77 |
| Total load | 2,648.4 MW | 2,100.0 MW |
| Generators | 24 | 39 |
| Lines and cables | 167 | 219 |
| Transformers | 21 | 17 |
| HVDC links | 0 | 0 |
| Buses with negative load | 0 | 0 |

## Where each grid's data came from

**Validated V3**

- transformers identified by rule: voltage_mismatch
- coordinates from embedded mpc.coordinates (lat,lon)
- fuel list had one surplus 'ng' entry; removed per config fuel_fix
- generator fuel from embedded mpc.fuel

**Automated**

- transformers identified by rule: voltage_mismatch
- coordinates from embedded mpc.coordinates (lat,lon)
- generator fuel from embedded mpc.fuel

## Words used here

- **Bus**: a connection point in the grid model. A substation can contain several buses (for example, one per voltage level).
- **Substation**: a physical site where lines meet and voltage is changed.
- **Load**: electricity used by customers, in megawatts (MW).
- **Line / branch**: a connection between two buses. Transformers are also branches.
- **kV**: kilovolts, the voltage level of a line or bus.
- **Minimum spanning tree**: the shortest possible set of lines that still connects every substation.
- **Delaunay triangulation**: a way of linking each substation to its nearest neighbours on the map; real lines mostly connect neighbours.
