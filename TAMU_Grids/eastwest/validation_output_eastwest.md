#### Validation Criteria 1: Buses per substation
Average number of buses per substation: 2.011971228811428
Expected range: 1.7 - 3.5
Validation Criteria 1: **Met**

#### Validation Criteria 2: Buses Nom KV
Percentage of substations with at least one bus below 200 kV: 98.90%
Percentage of substations with at least one bus at or above 201 kV: 9.59%
Expected range: below 200 kV 85% - 100%, at or above 201 kV 7% - 25%
Validation Criteria 2: **Met**

#### Validation Criteria 3: Substations with load
Percentage of substations with load greater than 0 MW: 90.28%
Expected range: 75% - 90%
Validation Criteria 3: **Met**

#### Validation Criteria 4: Load per bus
Average load per bus: 9.32 MW
Expected range: 6 MW - 18 MW
Validation Criteria 4: **Met**

#### Validation Criteria 5: Generator capacity vs load
Ratio of total generation capacity to total load: 1.374
Expected range: 1.2 - 1.6
Validation Criteria 5: **Met**

#### Validation Criteria 6: Substations with generators
Percentage of substations with at least one generator: 11.07%
Expected range: 5% - 25%
Validation Criteria 6: **Met**

#### Validation Criteria 7: Generator capacities
Percentage of generators with maximum capacity between 25 and 200 MW: 33.52%
Percentage of generators with maximum capacity greater than 200 MW: 11.67%
Expected range: 25-200 MW >= 40%, > 200 MW between 5% and 20%
Off by (25-200 MW): 16.19%
Off by (> 200 MW): 0.00%
Validation Criteria 7: **Not Met**

#### Validation Criteria 8: Committed generators
Percentage of committed generators: 77.97%
Expected range: 60% - 80%
Validation Criteria 8: **Met**

#### Validation Criteria 9: Dispatched generators
Percentage of dispatched generators: 91.32%
Expected range: >= 50%
Validation Criteria 9: **Met**

#### Validation Criteria 10: Generator PQ
Percentage of generators with PQ ratio between 0.4 and 0.55: 62.17%
Expected range: >= 70%
Off by: 11.18%
Validation Criteria 10: **Not Met**

#### Validation Criteria 11-14: Not evaluated
The Branch table in Synthetic_East_West_US.aux has no R and X columns, which criteria 11-14 need.

#### Validation Criteria 15: Lines per substation by kV
Validation Criteria 15 at 69 kV: **Not Applicable** (only applies at 115 kV and above)
Validation Criteria 15 at 100 kV: **Not Applicable** (only applies at 115 kV and above)
Lines per substation at 115 kV: 1.24
Expected range: 1.1 - 1.4
Validation Criteria 15 at 115 kV: **Met**

Lines per substation at 138 kV: 1.27
Expected range: 1.1 - 1.4
Validation Criteria 15 at 138 kV: **Met**

Lines per substation at 161 kV: 1.19
Expected range: 1.1 - 1.4
Validation Criteria 15 at 161 kV: **Met**

Lines per substation at 230 kV: 1.21
Expected range: 1.1 - 1.4
Validation Criteria 15 at 230 kV: **Met**

Lines per substation at 345 kV: 1.28
Expected range: 1.1 - 1.4
Validation Criteria 15 at 345 kV: **Met**

Lines per substation at 500 kV: 1.17
Expected range: 1.1 - 1.4
Validation Criteria 15 at 500 kV: **Met**

Lines per substation at 765 kV: 1.21
Expected range: 1.1 - 1.4
Validation Criteria 15 at 765 kV: **Met**


#### Validation Criteria 16: Lines on MST
Expected range: 45% - 55%

Percentage of lines at 69 kV on the minimum spanning tree: 54.82%
Validation Criteria 16 at 69 kV: **Met**

Percentage of lines at 100 kV on the minimum spanning tree: 55.58%
Off by: 1.06%
Validation Criteria 16 at 100 kV: **Not Met**

Percentage of lines at 115 kV on the minimum spanning tree: 50.40%
Validation Criteria 16 at 115 kV: **Met**

Percentage of lines at 138 kV on the minimum spanning tree: 47.85%
Validation Criteria 16 at 138 kV: **Met**

Percentage of lines at 161 kV on the minimum spanning tree: 52.42%
Validation Criteria 16 at 161 kV: **Met**

Percentage of lines at 230 kV on the minimum spanning tree: 51.81%
Validation Criteria 16 at 230 kV: **Met**

Percentage of lines at 345 kV on the minimum spanning tree: 52.10%
Validation Criteria 16 at 345 kV: **Met**

Percentage of lines at 500 kV on the minimum spanning tree: 54.73%
Validation Criteria 16 at 500 kV: **Met**

Percentage of lines at 765 kV on the minimum spanning tree: 53.65%
Validation Criteria 16 at 765 kV: **Met**

#### Validation Criteria 17: Delaunay neighbors
Percentage of lines at 69 kV connecting 1st Delaunay neighbors: 81.73%
Expected range: 65% - 80%
Off by: 2.16%
Validation Criteria 17 (1st neighbor) at 69 kV: **Not Met**

Percentage of lines at 69 kV connecting 2nd Delaunay neighbors: 15.03%
Expected range: 15% - 25%
Validation Criteria 17 (2nd neighbor) at 69 kV: **Met**

Percentage of lines at 69 kV connecting 3rd Delaunay neighbors: 3.24%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 69 kV: **Met**

Percentage of lines at 100 kV connecting 1st Delaunay neighbors: 82.10%
Expected range: 65% - 80%
Off by: 2.63%
Validation Criteria 17 (1st neighbor) at 100 kV: **Not Met**

Percentage of lines at 100 kV connecting 2nd Delaunay neighbors: 14.79%
Expected range: 15% - 25%
Off by: 1.38%
Validation Criteria 17 (2nd neighbor) at 100 kV: **Not Met**

Percentage of lines at 100 kV connecting 3rd Delaunay neighbors: 3.10%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 100 kV: **Met**

Percentage of lines at 115 kV connecting 1st Delaunay neighbors: 69.85%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 115 kV: **Met**

Percentage of lines at 115 kV connecting 2nd Delaunay neighbors: 13.38%
Expected range: 15% - 25%
Off by: 10.77%
Validation Criteria 17 (2nd neighbor) at 115 kV: **Not Met**

Percentage of lines at 115 kV connecting 3rd Delaunay neighbors: 16.77%
Expected range: 3% - 10%
Off by: 67.66%
Validation Criteria 17 (3rd neighbor) at 115 kV: **Not Met**

Percentage of lines at 138 kV connecting 1st Delaunay neighbors: 64.59%
Expected range: 65% - 80%
Off by: 0.63%
Validation Criteria 17 (1st neighbor) at 138 kV: **Not Met**

Percentage of lines at 138 kV connecting 2nd Delaunay neighbors: 13.01%
Expected range: 15% - 25%
Off by: 13.25%
Validation Criteria 17 (2nd neighbor) at 138 kV: **Not Met**

Percentage of lines at 138 kV connecting 3rd Delaunay neighbors: 22.40%
Expected range: 3% - 10%
Off by: 123.96%
Validation Criteria 17 (3rd neighbor) at 138 kV: **Not Met**

Percentage of lines at 161 kV connecting 1st Delaunay neighbors: 75.28%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 161 kV: **Met**

Percentage of lines at 161 kV connecting 2nd Delaunay neighbors: 14.52%
Expected range: 15% - 25%
Off by: 3.18%
Validation Criteria 17 (2nd neighbor) at 161 kV: **Not Met**

Percentage of lines at 161 kV connecting 3rd Delaunay neighbors: 10.20%
Expected range: 3% - 10%
Off by: 2.00%
Validation Criteria 17 (3rd neighbor) at 161 kV: **Not Met**

Percentage of lines at 230 kV connecting 1st Delaunay neighbors: 79.52%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 230 kV: **Met**

Percentage of lines at 230 kV connecting 2nd Delaunay neighbors: 16.30%
Expected range: 15% - 25%
Validation Criteria 17 (2nd neighbor) at 230 kV: **Met**

Percentage of lines at 230 kV connecting 3rd Delaunay neighbors: 4.17%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 230 kV: **Met**

Percentage of lines at 345 kV connecting 1st Delaunay neighbors: 78.38%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 345 kV: **Met**

Percentage of lines at 345 kV connecting 2nd Delaunay neighbors: 14.83%
Expected range: 15% - 25%
Off by: 1.14%
Validation Criteria 17 (2nd neighbor) at 345 kV: **Not Met**

Percentage of lines at 345 kV connecting 3rd Delaunay neighbors: 6.79%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 345 kV: **Met**

Percentage of lines at 500 kV connecting 1st Delaunay neighbors: 80.91%
Expected range: 65% - 80%
Off by: 1.14%
Validation Criteria 17 (1st neighbor) at 500 kV: **Not Met**

Percentage of lines at 500 kV connecting 2nd Delaunay neighbors: 15.46%
Expected range: 15% - 25%
Validation Criteria 17 (2nd neighbor) at 500 kV: **Met**

Percentage of lines at 500 kV connecting 3rd Delaunay neighbors: 3.63%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 500 kV: **Met**

Percentage of lines at 765 kV connecting 1st Delaunay neighbors: 78.54%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 765 kV: **Met**

Percentage of lines at 765 kV connecting 2nd Delaunay neighbors: 15.88%
Expected range: 15% - 25%
Validation Criteria 17 (2nd neighbor) at 765 kV: **Met**

Percentage of lines at 765 kV connecting 3rd Delaunay neighbors: 5.58%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 765 kV: **Met**

#### Validation Criteria 18: Line length vs MST
Validation Criteria 18 at 69 kV: **Not Applicable** (does not apply below 100 kV)

Line length to MST length ratio at 100 kV: 1.88
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 100 kV: **Met**

Line length to MST length ratio at 115 kV: 1.79
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 115 kV: **Met**

Line length to MST length ratio at 138 kV: 2.05
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 138 kV: **Met**

Line length to MST length ratio at 161 kV: 1.64
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 161 kV: **Met**

Line length to MST length ratio at 230 kV: 1.54
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 230 kV: **Met**

Line length to MST length ratio at 345 kV: 1.77
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 345 kV: **Met**

Line length to MST length ratio at 500 kV: 1.53
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 500 kV: **Met**

Line length to MST length ratio at 765 kV: 1.51
Expected range: 1.2 - 2.2 ([7] Table 6)
[7] text range 1.4 - 2.6 (not scored): Met
Validation Criteria 18 at 765 kV: **Met**

## Summary
| Validation Criteria | Result |
| --- | --- |
| 1. Buses per substation | **Met** |
| 2. Buses Nom kV | **Met** |
| 3. Substations with load | **Met** |
| 4. Load per bus | **Met** |
| 5. Generator capacity vs load | **Met** |
| 6. Substations with generators | **Met** |
| 7. Generator capacities | **Not Met** |
| 8. Committed generators | **Met** |
| 9. Dispatched generators | **Met** |
| 10. Generator PQ | **Not Met** |
| 15. Lines per substation by kV (115 kV) | **Met** |
| 15. Lines per substation by kV (138 kV) | **Met** |
| 15. Lines per substation by kV (161 kV) | **Met** |
| 15. Lines per substation by kV (230 kV) | **Met** |
| 15. Lines per substation by kV (345 kV) | **Met** |
| 15. Lines per substation by kV (500 kV) | **Met** |
| 15. Lines per substation by kV (765 kV) | **Met** |
| 16. Lines on MST (69 kV) | **Met** |
| 16. Lines on MST (100 kV) | **Not Met** |
| 16. Lines on MST (115 kV) | **Met** |
| 16. Lines on MST (138 kV) | **Met** |
| 16. Lines on MST (161 kV) | **Met** |
| 16. Lines on MST (230 kV) | **Met** |
| 16. Lines on MST (345 kV) | **Met** |
| 16. Lines on MST (500 kV) | **Met** |
| 16. Lines on MST (765 kV) | **Met** |
| 17. Delaunay neighbors (69 kV) | **Not Met** |
| 17. Delaunay neighbors (100 kV) | **Not Met** |
| 17. Delaunay neighbors (115 kV) | **Not Met** |
| 17. Delaunay neighbors (138 kV) | **Not Met** |
| 17. Delaunay neighbors (161 kV) | **Not Met** |
| 17. Delaunay neighbors (230 kV) | **Met** |
| 17. Delaunay neighbors (345 kV) | **Not Met** |
| 17. Delaunay neighbors (500 kV) | **Not Met** |
| 17. Delaunay neighbors (765 kV) | **Met** |
| 18. Line length vs MST (100 kV) | **Met** |
| 18. Line length vs MST (115 kV) | **Met** |
| 18. Line length vs MST (138 kV) | **Met** |
| 18. Line length vs MST (161 kV) | **Met** |
| 18. Line length vs MST (230 kV) | **Met** |
| 18. Line length vs MST (345 kV) | **Met** |
| 18. Line length vs MST (500 kV) | **Met** |
| 18. Line length vs MST (765 kV) | **Met** |

| | Count | Percentage |
| --- | --- | --- |
| Criteria Met | 33 | 76.74% |
| Criteria Not Met | 10 | 23.26% |
