# Ghana & Ukraine Grid Comparison

| Parameter | Criteria | Ghana | Ukraine |
|------------|----------|-----------:|-----------:|
| Mean buses per substation | Mean 1.7–3.5 | 1.189 | 1.4 |
| Substations < 200 kV (%) | <200 kV, 85–100% | 85.56% | 97% |
| Substations ≥ 201 kV (%) | >201 kV, 7–25% | 27.78% | 32% |
| Substations with load (%) | 75–90% | 70.00% | 93% |
| Mean load per bus (MW) | Mean 6–18 MW | 42.04 | 11.3 |
| Generation capacity / load ratio | 1.2–1.6 | 2.111 | 3.40 |
| Substations with generation (%) | 5–25% | 13.33% | 4.1% |
| Generators 25–200 MW (%) | 25–200 MW, 40+% | 33.33% | 23.48% |
| Generators >200 MW (%) | 200+ MW, 5–20% | 41.67% | 53.1% |
| Generators committed (%) | 60–80% | 100.00% | 62.5% |
| Generators dispatched >80% (%) | 50+% | 41.67% | 59.4% |
| Generator Q/P ratio in range (%) | 0.40–0.55, >70% | 25.00% | 100% |

# Ukraine Specific Test Case Value

| Parameter | Criteria | 110 kV | 220 kV | 330 kV | 500 kV | 750 kV |
|---|---|---:|---:|---:|---:|---:|
| Transformers with X in 0.05–0.2 range (%) | 80% within [0.05, 0.2] | N/A | 92% | 95% | 100% | N/A |
| Per-km reactance distribution (below median) | 40% below median | N/A | 55%/47% | 49%/41% | 33%/0% | N/A |
| Per-km reactance distribution (above median) | 40% above median | N/A | 45%/53% | 51%/59%% | 67%/100% | N/A |
| Reactance within 10–90 percentile range | 80% within 10–90 range | N/A | 93%/97% | 95%/89% | 100%/100% | N/A |
| Lines per substation, lower voltage tier | 70% within 10–90 range | 100% | 100% | 100% | 0% | N/A |
| Lines per substation, higher voltage tier | 70% within 10–90 range | 100%/0.2% | 100%/3% | 100%/7% | 100%/0% | N/A |
| Lines per substation | 1.1–1.4 | 1.37 | 1.37 | 1.31 | 1.00 | 1.23 |
| Lines on MST (%) | 45–55% | 73% | 73% | 76% | 67% | 75% |
| Delaunay separation 1 (%) | 1, 65–80% | 100% | 100% | 83% | 100% | 100% |
| Delaunay separation 2 (%) | 2, 15–25% | 0% | 0% | 13% | 0% | 0% |
| Delaunay separation 3+ (%) | 3+, 3–10% | 0% | 0% | 4% | 0% | 0% |
| Length / MST ratio | 1.2–2.2 | 1.65 | 1.75 | 1.84 | 1.98 | 1.57 |

# Similarities 
- Mean buses per substation: both were below the mean

They said that the model only accounted for one bus per voltage level in each substation and connected loads + generators to the lowest and highest voltage buses

- Substations >= 201 kV: both were above the mean

Ukraine's model is at 110, 220, 330, 500, 750kV
Ghana's model is at 30, 35, 69, 161, 225, 330kV 

- Substations with loads: Ghana was below the mean while Ukraine recorded above the mean
- Generation capacity / load ratio: both were above the mean

They mentioned that it is not accounting for electricity exports, which can reduce this ratio.

- Generators 25-200 MW: both were below the mean
- Generators > 200 MW: both were above the mean

Ukraine has a higher proportion of generators with large capacities - more nuclear & large coal generators & fewer small solar installations

# Ukraine Specific Fails
- Lines on MST: above the mean
- Delaunary separation 1: above the mean
- Linesp.u., per-distance reactance: Frequency for Ukraine's grid is 50 Hz so for identifcal conductor types, the reactance will be smaller compared to North American with 60 Hz

# Topological Validation Metrics - graph connectivity
Using  J. A. Kersulis, I. A. Hiskens, C. Coffrin, and D. K. Molzahn, “Topo
logical graph metrics for detecting grid anomalies and improving
algorithms,” 20th Power Syst. Comput. Conf. (PSCC), June 2018.

| Validation Metric | Criteria | Ukraine |
|---|---|---:|
| Mean node degree distribution | 2–3 | 2.73 |
| Maximum node degree distribution | 9–16 | 9 |
| Degree assortativity | -0.3–0.15 | 0.11 |
| Size of largest maximal clique | 3–4 | 4 |


