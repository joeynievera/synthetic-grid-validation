#### Validation Criteria 1: Buses per substation
Average number of buses per substation: 1.1935483870967742
Expected range: 1.7 - 3.5
Off by: 29.79%
Validation Criteria 1: **Not Met**

#### Validation Criteria 2: Buses Nom KV
Percentage of substations with at least one bus below 200 kV: 100.00%
Percentage of substations with at least one bus at or above 201 kV: 0.00%
Expected range: below 200 kV 85% - 100%, at or above 201 kV 7% - 25%
Off by: 100.00%
Validation Criteria 2: **Not Met**

#### Validation Criteria 3: Substations with load
Percentage of substations with load greater than 0 MW: 87.10%
Expected range: 75% - 90%
Validation Criteria 3: **Met**

#### Validation Criteria 4: Load per bus
Average load per bus: 30.71 MW
Expected range: 6 MW - 18 MW
Off by: 70.61%
Validation Criteria 4: **Not Met**

#### Validation Criteria 5: Generator capacity vs load
Ratio of total generation capacity to total load: 1.782
Expected range: 1.2 - 1.6
Off by: 11.38%
Validation Criteria 5: **Not Met**

#### Validation Criteria 6: Substations with generators
Percentage of substations with at least one generator: 32.26%
Expected range: 5% - 25%
Off by: 29.03%
Validation Criteria 6: **Not Met**

#### Validation Criteria 7: Generator capacities
Percentage of generators with maximum capacity between 25 and 200 MW: 60.00%
Percentage of generators with maximum capacity greater than 200 MW: 0.00%
Expected range: 25-200 MW >= 40%, > 200 MW between 5% and 20%
Off by (25-200 MW): 0.00%
Off by (> 200 MW): 100.00%
Validation Criteria 7: **Not Met**

#### Validation Criteria 8: Committed generators
Percentage of committed generators: 86.67%
Expected range: 60% - 80%
Off by: 8.33%
Validation Criteria 8: **Not Met**

#### Validation Criteria 9: Dispatched generators
Percentage of dispatched generators: 71.79%
Expected range: >= 50%
Validation Criteria 9: **Met**

#### Validation Criteria 10: Generator PQ
Percentage of generators with PQ ratio between 0.4 and 0.55: 0.00%
Expected range: >= 70%
Off by: 100.00%
Validation Criteria 10: **Not Met**

#### Validation Criteria 11: Transformer X
No transformers found at 69 kV
Validation Criteria 11 at 69 kV: **Not Met**

Percentage of transformers at 138 kV with per unit X between 0.05 and 0.2: 91.67%
Expected range: >= 80%
Validation Criteria 11 at 138 kV: **Met**

#### Validation Criteria 12: Transformer MVA and X/R
Validation Criteria 12 at 69 kV: **Not Met**

Validation Criteria 12 at 138 kV: **Not Met**

#### Validation Criteria 13: Line reactance per km
Validation Criteria 13 at 69 kV: **Not Applicable** (no [7] Table 3 reference or no lines at this level)

Percentage of lines at 138 kV with p.u. reactance per km between the [7] Table 3 10th and 90th percentile: 100.00%
Expected range: >= 70%
Validation Criteria 13 at 138 kV: **Met**

#### Validation Criteria 14: Line X/R and MVA
69 kV not in the Eastern Interconnection table
Percentage of lines at 138 kV with X/R ratio between the 10th and 90th percentile: 100.00%
Percentage of lines at 138 kV with MVA limit between the 10th and 90th percentile: 100.00%
Expected range: >= 70%
Validation Criteria 14: **Met**

#### Validation Criteria 15: Lines per substation by kV
Grid has 8 substations at 115 kV or higher; criteria only applies to grids with at least 50
Validation Criteria 15: **Not Applicable**

#### Validation Criteria 16: Lines on MST
Expected range: 45% - 55%
Percentage of lines at 69 kV on the minimum spanning tree: 48.33%
Validation Criteria 16 at 69 kV: **Met**

Percentage of lines at 138 kV on the minimum spanning tree: 58.82%
Off by: 6.95%
Validation Criteria 16 at 138 kV: **Not Met**

#### Validation Criteria 17: Delaunay neighbors
Percentage of lines at 69 kV connecting 1st Delaunay neighbors: 78.33%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 69 kV: **Met**

Percentage of lines at 69 kV connecting 2nd Delaunay neighbors: 21.67%
Expected range: 15% - 25%
Validation Criteria 17 (2nd neighbor) at 69 kV: **Met**

Percentage of lines at 69 kV connecting 3rd Delaunay neighbors: 0.00%
Expected range: 3% - 10%
Off by: 100.00%
Validation Criteria 17 (3rd neighbor) at 69 kV: **Not Met**

Percentage of lines at 138 kV connecting 1st Delaunay neighbors: 100.00%
Expected range: 65% - 80%
Off by: 25.00%
Validation Criteria 17 (1st neighbor) at 138 kV: **Not Met**

Percentage of lines at 138 kV connecting 2nd Delaunay neighbors: 0.00%
Expected range: 15% - 25%
Off by: 100.00%
Validation Criteria 17 (2nd neighbor) at 138 kV: **Not Met**

Percentage of lines at 138 kV connecting 3rd Delaunay neighbors: 0.00%
Expected range: 3% - 10%
Off by: 100.00%
Validation Criteria 17 (3rd neighbor) at 138 kV: **Not Met**

#### Validation Criteria 18: Line length vs MST
Grid has 8 substations at 115 kV or higher; criteria does not apply to grids with fewer than 50
Validation Criteria 18: **Not Applicable**

## Summary
| Validation Criteria | Result |
| --- | --- |
| 1. Buses per substation | **Not Met** |
| 2. Buses Nom kV | **Not Met** |
| 3. Substations with load | **Met** |
| 4. Load per bus | **Not Met** |
| 5. Generator capacity vs load | **Not Met** |
| 6. Substations with generators | **Not Met** |
| 7. Generator capacities | **Not Met** |
| 8. Committed generators | **Not Met** |
| 9. Dispatched generators | **Met** |
| 10. Generator PQ | **Not Met** |
| 11. Transformer X (69 kV) | **Not Met** |
| 11. Transformer X (138 kV) | **Met** |
| 12. Transformer MVA and X/R (69 kV) | **Not Met** |
| 12. Transformer MVA and X/R (138 kV) | **Not Met** |
| 13. Line reactance per km (138 kV) | **Met** |
| 14. Line X/R and MVA (138 kV) | **Met** |
| 16. Lines on MST (69 kV) | **Met** |
| 16. Lines on MST (138 kV) | **Not Met** |
| 17. Delaunay neighbors (69 kV) | **Not Met** |
| 17. Delaunay neighbors (138 kV) | **Not Met** |

| | Count | Percentage |
| --- | --- | --- |
| Criteria Met | 6 | 30.00% |
| Criteria Not Met | 14 | 70.00% |
