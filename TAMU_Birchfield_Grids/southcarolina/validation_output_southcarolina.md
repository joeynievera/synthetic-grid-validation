#### Validation Criteria 1: Buses per substation
Average number of buses per substation: 2.4038461538461537
Expected range: 1.7 - 3.5
Validation Criteria 1: **Met**

#### Validation Criteria 2: Buses Nom KV
Percentage of substations with at least one bus below 200 kV: 100.00%
Percentage of substations with at least one bus at or above 201 kV: 14.90%
Expected range: below 200 kV 85% - 100%, at or above 201 kV 7% - 25%
Validation Criteria 2: **Met**

#### Validation Criteria 3: Substations with load
Percentage of substations with load greater than 0 MW: 89.90%
Expected range: 75% - 90%
Validation Criteria 3: **Met**

#### Validation Criteria 4: Load per bus
Average load per bus: 10.00 MW
Expected range: 6 MW - 18 MW
Validation Criteria 4: **Met**

#### Validation Criteria 5: Generator capacity vs load
Ratio of total generation capacity to total load: 1.705
Expected range: 1.2 - 1.6
Off by: 6.59%
Validation Criteria 5: **Not Met**

#### Validation Criteria 6: Substations with generators
Percentage of substations with at least one generator: 14.90%
Expected range: 5% - 25%
Validation Criteria 6: **Met**

#### Validation Criteria 7: Generator capacities
Percentage of generators with maximum capacity between 25 and 200 MW: 36.67%
Percentage of generators with maximum capacity greater than 200 MW: 11.11%
Expected range: 25-200 MW >= 40%, > 200 MW between 5% and 20%
Off by (25-200 MW): 8.33%
Off by (> 200 MW): 0.00%
Validation Criteria 7: **Not Met**

#### Validation Criteria 8: Committed generators
Percentage of committed generators: 66.67%
Expected range: 60% - 80%
Validation Criteria 8: **Met**

#### Validation Criteria 9: Dispatched generators
Percentage of dispatched generators: 81.67%
Expected range: >= 50%
Validation Criteria 9: **Met**

#### Validation Criteria 10: Generator PQ
Percentage of generators with PQ ratio between 0.4 and 0.55: 50.00%
Expected range: >= 70%
Off by: 28.57%
Validation Criteria 10: **Not Met**

#### Validation Criteria 11: Transformer X
Percentage of transformers at 138 kV with per unit X between 0.05 and 0.2: 87.18%
Expected range: >= 80%
Validation Criteria 11 at 138 kV: **Met**

Percentage of transformers at 345 kV with per unit X between 0.05 and 0.2: 98.91%
Expected range: >= 80%
Validation Criteria 11 at 345 kV: **Met**

#### Validation Criteria 12: Transformer MVA and X/R
Validation Criteria 12 at 138 kV: **Met**

Validation Criteria 12 at 345 kV: **Met**

#### Validation Criteria 13: Line reactance per km
Percentage of lines at 138 kV with p.u. reactance per km between the [7] Table 3 10th and 90th percentile: 100.00%
Expected range: >= 70%
Validation Criteria 13 at 138 kV: **Met**

Percentage of lines at 345 kV with p.u. reactance per km between the [7] Table 3 10th and 90th percentile: 100.00%
Expected range: >= 70%
Validation Criteria 13 at 345 kV: **Met**

#### Validation Criteria 14: Line X/R and MVA
Percentage of lines at 138 kV with X/R ratio between the 10th and 90th percentile: 0.00%
Percentage of lines at 138 kV with MVA limit between the 10th and 90th percentile: 96.51%
Expected range: >= 70%
Validation Criteria 14: **Not Met**

Percentage of lines at 345 kV with X/R ratio between the 10th and 90th percentile: 100.00%
Percentage of lines at 345 kV with MVA limit between the 10th and 90th percentile: 100.00%
Expected range: >= 70%
Validation Criteria 14: **Met**

#### Validation Criteria 15: Lines per substation by kV
Lines per substation at 138 kV: 1.24
Expected range: 1.1 - 1.4
Validation Criteria 15 at 138 kV: **Met**

Lines per substation at 345 kV: 1.26
Expected range: 1.1 - 1.4
Validation Criteria 15 at 345 kV: **Met**


#### Validation Criteria 16: Lines on MST
Expected range: 45% - 55%

Percentage of lines at 138 kV on the minimum spanning tree: 48.45%
Validation Criteria 16 at 138 kV: **Met**

Percentage of lines at 345 kV on the minimum spanning tree: 48.72%
Validation Criteria 16 at 345 kV: **Met**

#### Validation Criteria 17: Delaunay neighbors
Percentage of lines at 138 kV connecting 1st Delaunay neighbors: 70.54%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 138 kV: **Met**

Percentage of lines at 138 kV connecting 2nd Delaunay neighbors: 24.42%
Expected range: 15% - 25%
Validation Criteria 17 (2nd neighbor) at 138 kV: **Met**

Percentage of lines at 138 kV connecting 3rd Delaunay neighbors: 5.04%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 138 kV: **Met**

Percentage of lines at 345 kV connecting 1st Delaunay neighbors: 69.23%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 345 kV: **Met**

Percentage of lines at 345 kV connecting 2nd Delaunay neighbors: 25.64%
Expected range: 15% - 25%
Off by: 2.56%
Validation Criteria 17 (2nd neighbor) at 345 kV: **Not Met**

Percentage of lines at 345 kV connecting 3rd Delaunay neighbors: 5.13%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 345 kV: **Met**

#### Validation Criteria 18: Line length vs MST
Line length to MST length ratio at 138 kV: 1.87
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 138 kV: **Met**

Line length to MST length ratio at 345 kV: 1.76
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 345 kV: **Met**

## Summary
| Validation Criteria | Result |
| --- | --- |
| 1. Buses per substation | **Met** |
| 2. Buses Nom kV | **Met** |
| 3. Substations with load | **Met** |
| 4. Load per bus | **Met** |
| 5. Generator capacity vs load | **Not Met** |
| 6. Substations with generators | **Met** |
| 7. Generator capacities | **Not Met** |
| 8. Committed generators | **Met** |
| 9. Dispatched generators | **Met** |
| 10. Generator PQ | **Not Met** |
| 11. Transformer X (138 kV) | **Met** |
| 11. Transformer X (345 kV) | **Met** |
| 12. Transformer MVA and X/R (138 kV) | **Met** |
| 12. Transformer MVA and X/R (345 kV) | **Met** |
| 13. Line reactance per km (138 kV) | **Met** |
| 13. Line reactance per km (345 kV) | **Met** |
| 14. Line X/R and MVA (138 kV) | **Not Met** |
| 14. Line X/R and MVA (345 kV) | **Met** |
| 15. Lines per substation by kV (138 kV) | **Met** |
| 15. Lines per substation by kV (345 kV) | **Met** |
| 16. Lines on MST (138 kV) | **Met** |
| 16. Lines on MST (345 kV) | **Met** |
| 17. Delaunay neighbors (138 kV) | **Met** |
| 17. Delaunay neighbors (345 kV) | **Not Met** |
| 18. Line length vs MST (138 kV) | **Met** |
| 18. Line length vs MST (345 kV) | **Met** |

| | Count | Percentage |
| --- | --- | --- |
| Criteria Met | 21 | 80.77% |
| Criteria Not Met | 5 | 19.23% |
