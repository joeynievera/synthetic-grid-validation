# Validated vs. Generated Grid Comparison

| Parameter | Criteria | Validated | Generated |
|------------|----------|-----------:|-----------:|
| Mean buses per substation | Mean 1.7–3.5 | 1.189 | 1.221 |
| Substations < 200 kV (%) | <200 kV, 85–100% | 85.56% | 97.40% |
| Substations ≥ 201 kV (%) | >201 kV, 7–25% | 27.78% | 22.08% |
| Substations with load (%) | 75–90% | 70.00% | 100.00% |
| Mean load per bus (MW) | Mean 6–18 MW | 42.04 | 26.92 |
| Generation capacity / load ratio | 1.2–1.6 | 2.111 | 2.535 |
| Substations with generation (%) | 5–25% | 13.33% | 32.47% |
| Generators 25–200 MW (%) | 25–200 MW, 40+% | 33.33% | 35.48% |
| Generators >200 MW (%) | 200+ MW, 5–20% | 41.67% | 29.03% |
| Generators committed (%) | 60–80% | 100.00% | 79.49% |
| Generators dispatched >80% (%) | 50+% | 41.67% | 74.19% |
| Generator Q/P ratio in range (%) | 0.40–0.55, >70% | 25.00% | 41.94% |
| Transformers with X in 0.05–0.2 range (%) | 80% within [0.05, 0.2] | 85.71% | 0.00% |
| Per-km reactance distribution | 40% below median | — | — |
| Per-km reactance distribution | 40% above median | — | — |
| Reactance within 10–90 percentile range | 80% within 10–90 range | — | — |
| Lines per substation, lower voltage tier | 70% within 10–90 range | 1.915* | 2.653* |
| Lines per substation, higher voltage tier | 70% within 10–90 range | 0.875–1.000* | 0.333–1.267* |
| Lines per substation | 1.1–1.4 | — | — |
| Lines on MST (%) | 45–55% | 72.92–100.00% | 77.89–100.00% |
| Delaunay separation 1 (%) | 1, 65–80% | 72.92% | 82.11% |
| Delaunay separation 2 (%) | 2, 15–25% | 23.96% | 15.79% |
| Delaunay separation 3+ (%) | 3+, 3–10% | 3.13% | 2.11% |
| Length / MST ratio | 1.2–2.2 | 1.745 | 1.459 |

# Validated vs. Generated Grid Data Comparison

## Network Structure and Load Parameters

| Parameter | Validated | Generated |
|------------|-----------:|-----------:|
| Number of buses | 107 | 94 |
| Number of substations | 90 | 77 |
| Mean buses per substation | 1.189 | 1.221 |
| Substations < 200 kV (%) | 85.56 | 97.40 |
| Substations ≥ 201 kV (%) | 27.78 | 22.08 |
| Substations with load (%) | 70.00 | 100.00 |
| Mean load per bus (MW) | 42.04 | 26.92 |
| Total load (MW) | 2648.43 | 2100.00 |

## Generation Parameters

| Parameter | Validated | Generated |
|------------|-----------:|-----------:|
| Substations with generation (%) | 13.33 | 32.47 |
| Generation capacity / load ratio | 2.111 | 2.535 |
| Number of generators | 24 | 39 |
| Generators 25–200 MW (%) | 33.33 | 35.48 |
| Generators > 200 MW (%) | 41.67 | 29.03 |
| Generators committed (%) | 100.00 | 79.49 |
| Generators dispatched >80% (%) | 41.67 | 74.19 |
| Generator Q/P ratio in range (%) | 25.00 | 41.94 |

## Transmission and Transformer Parameters

| Parameter | Validated | Generated |
|------------|-----------:|-----------:|
| Transformer branches | 21 | 17 |
| Line branches | 167 | 219 |
| Transformers with missing/zero Rate A | 0 | 0 |
| Transformers with X in 0.05–0.2 range (%) | 85.71 | 0.00 |
| Transformer Rate A values (MVA) | 740, 875, 1000 | 1000 |

## Median Reactance per Kilometer

| Voltage (kV) | Validated | Generated |
|-------------:|-----------:|-----------:|
| 30 | 0.000924 | — |
| 35 | 0.003022 | — |
| 69 | 0.000876 | — |
| 161 | 0.001605 | 0.001254 |
| 225 | 0.001575 | 0.000846 |
| 330 | 0.001562 | 0.000232 |

## Lines per Substation by Voltage

| Voltage (kV) | Validated | Generated |
|-------------:|-----------:|-----------:|
| 30 | 0.500 | — |
| 35 | 0.500 | — |
| 69 | 0.800 | — |
| 161 | 1.915 | 2.653 |
| 225 | 0.875 | 0.333 |
| 330 | 1.000 | 1.267 |

## Topology Metrics: 115–200 kV Tier

| Parameter | Validated | Generated |
|------------|-----------:|-----------:|
| Substations in voltage tier | 73 | 75 |
| Connected components | 2 | 1 |
| Largest component size | 71 | 75 |
| Lines in largest network | 139 | 199 |
| Lines per substation | 1.958 | 2.653 |
| Lines on MST (%) | 72.92 | 77.89 |
| Total network length (km) | 5118.96 | 3638.31 |
| MST length (km) | 2934.01 | 2493.23 |
| Length / MST ratio | 1.745 | 1.459 |
| Delaunay separation 1 (%) | 72.92 | 82.11 |
| Delaunay separation 2 (%) | 23.96 | 15.79 |
| Delaunay separation 3+ (%) | 3.13 | 2.11 |

## Topology Metrics: 201 kV+ Tier

| Parameter | Validated | Generated |
|------------|-----------:|-----------:|
| Substations in voltage tier | 23 | 17 |
| Connected components | 3 | 2 |
| Largest component size | 10 | 15 |
| Lines in largest network | 10 | 19 |
| Lines per substation | 1.000 | 1.267 |
| Lines on MST (%) | 100.00 | 100.00 |
| Total network length (km) | 1765.65 | 1129.97 |
| MST length (km) | 1765.65 | 1129.97 |
| Length / MST ratio | 1.000 | 1.000 |
| Delaunay separation 1 (%) | 100.00 | 85.71 |
| Delaunay separation 2 (%) | 0.00 | 14.29 |
| Delaunay separation 3+ (%) | 0.00 | 0.00 |

> **Note:** A dash (—) indicates that the corresponding voltage level does not exist in the generated dataset, preventing direct comparison.
