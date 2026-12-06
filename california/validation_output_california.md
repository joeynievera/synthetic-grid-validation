#### Validation Criteria 1: Buses per substation
Average number of buses per substation: 1.1026852312282447
Expected range: 1.7 - 3.5
Validation Criteria 1: **Not Met**

#### Validation Criteria 2: Buses Nom KV
Percentage of buses with nominal voltage below 200 kV: 87.37%
Percentage of buses with nominal voltage above 201 kV: 12.63%
Expected range: below 200 kV > 85%, above 201 kV between 7% and 25%
Validation Criteria 2: **Met**

#### Validation Criteria 3: Substations with load
Percentage of substations with load greater than 0 MW: 30.35%
Expected range: 75% - 90%
Validation Criteria 3: **Not Met**
Off by: 59.54%

#### Validation Criteria 4: Load per bus
Average load per bus: 4.96 MW
Expected range: 6 MW - 18 MW
Validation Criteria 4: **Not Met**

#### Validation Criteria 5: Generator capacity vs load
Ratio of sum of maximum generator capacity to sum of actual generator capacity: 1.66
Expected range: 1.2 - 1.6
Validation Criteria 5: **Not Met**

#### Validation Criteria 6: Substations with generators
Percentage of substations with at least one generator: 24.96%
Expected range: 5% - 25%
Validation Criteria 6: **Met**

#### Validation Criteria 7: Generator capacities
Percentage of generators with maximum capacity greater than 25 MW: 18.53%
Percentage of generators with maximum capacity greater than 200 MW: 1.23%
Expected range: > 25 MW >= 40%, > 200 MW between 5% and 20%
Validation Criteria 7: **Not Met**

#### Validation Criteria 8: Committed generators
Percentage of committed generators: 100.00%
Expected range: 60% - 80%
Off by: 25.00%
Validation Criteria 8: **Not Met**

#### Validation Criteria 9: Dispatched generators
Percentage of dispatched generators: 12.98%
Expected range: >= 50%
Validation Criteria 9: **Not Met**
Off by: 74.05%

#### Validation Criteria 10: Generator PQ
Percentage of generators with PQ ratio between 0.4 and 0.55: 8.98%
Expected range: >= 70%
Validation Criteria 10: **Not Met**
Off by: 87.17%

#### Validation Criteria 11: Transformer X
Validation Criteria 11 at 66 kV: **Not Applicable** (no transformers)

Percentage of transformers at 115 kV with per unit X between 0.05 and 0.2: 97.68%
Expected range: >= 80%
Validation Criteria 11 at 115 kV: **Met**

Percentage of transformers at 230 kV with per unit X between 0.05 and 0.2: 97.00%
Expected range: >= 80%
Validation Criteria 11 at 230 kV: **Met**

Percentage of transformers at 500 kV with per unit X between 0.05 and 0.2: 93.88%
Expected range: >= 80%
Validation Criteria 11 at 500 kV: **Met**

#### Validation Criteria 12: Transformer MVA and X/R
Validation Criteria 12 at 66 kV: **Not Applicable** (no Birchfield reference data for 66 kV)

Validation Criteria 12 at 115 kV: **Not Met**

Validation Criteria 12 at 230 kV: **Not Met**

Validation Criteria 12 at 500 kV: **Not Met**

#### Validation Criteria 13: Line reactance per km
Percentage of lines at 66 kV with p.u. reactance per km between the 10th and 90th percentile: 80.01%
Expected range: >= 80%
Validation Criteria 13 at 66 kV: **Met**

Percentage of lines at 115 kV with p.u. reactance per km between the 10th and 90th percentile: 80.00%
Expected range: >= 80%
Validation Criteria 13 at 115 kV: **Met**

Percentage of lines at 230 kV with p.u. reactance per km between the 10th and 90th percentile: 79.97%
Expected range: >= 80%
Off by: 0.04%
Validation Criteria 13 at 230 kV: **Not Met**

Percentage of lines at 500 kV with p.u. reactance per km between the 10th and 90th percentile: 80.33%
Expected range: >= 80%
Validation Criteria 13 at 500 kV: **Met**

#### Validation Criteria 14: Line X/R and MVA
Validation Criteria 14 at 66 kV: **Not Applicable** (no Birchfield reference data for 66 kV)

Percentage of lines at 115 kV with X/R ratio between the 10th and 90th percentile: 84.25%
Percentage of lines at 115 kV with MVA limit between the 10th and 90th percentile: 80.41%
Expected range: >= 70%
Validation Criteria 14: **Met**

Percentage of lines at 230 kV with X/R ratio between the 10th and 90th percentile: 81.17%
Percentage of lines at 230 kV with MVA limit between the 10th and 90th percentile: 78.53%
Expected range: >= 70%
Validation Criteria 14: **Met**

Percentage of lines at 500 kV with X/R ratio between the 10th and 90th percentile: 95.90%
Percentage of lines at 500 kV with MVA limit between the 10th and 90th percentile: 42.62%
Expected range: >= 70%
Validation Criteria 14: **Not Met**

#### Validation Criteria 15: Lines per substation by kV
Validation Criteria 15 at 66 kV: **Not Applicable** (only applies above 115 kV)

Validation Criteria 15 at 115 kV: **Not Applicable** (only applies above 115 kV)

Lines per substation at 230 kV: 1.23
Expected range: 1.1 - 1.4
Validation Criteria 15 at 230 kV: **Met**

Lines per substation at 500 kV: 1.36
Expected range: 1.1 - 1.4
Validation Criteria 15 at 500 kV: **Met**

#### Validation Criteria 16: Lines on MST
Expected range: 45% - 55%

Percentage of lines at 66 kV on the minimum spanning tree: 57.68%
Off by: 4.88%
Validation Criteria 16 at 66 kV: **Not Met**

Percentage of lines at 115 kV on the minimum spanning tree: 53.79%
Validation Criteria 16 at 115 kV: **Met**

Percentage of lines at 230 kV on the minimum spanning tree: 53.29%
Validation Criteria 16 at 230 kV: **Met**

Percentage of lines at 500 kV on the minimum spanning tree: 50.00%
Validation Criteria 16 at 500 kV: **Met**

#### Validation Criteria 17: Delaunay neighbors
Percentage of lines at 66 kV connecting 1st Delaunay neighbors: 84.89%
Expected range: 65% - 80%
Off by: 6.12%
Validation Criteria 17 (1st neighbor) at 66 kV: **Not Met**

Percentage of lines at 66 kV connecting 2nd Delaunay neighbors: 11.87%
Expected range: 15% - 25%
Off by: 20.85%
Validation Criteria 17 (2nd neighbor) at 66 kV: **Not Met**

Percentage of lines at 66 kV connecting 3rd Delaunay neighbors: 3.23%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 66 kV: **Met**

Percentage of lines at 115 kV connecting 1st Delaunay neighbors: 80.64%
Expected range: 65% - 80%
Off by: 0.80%
Validation Criteria 17 (1st neighbor) at 115 kV: **Not Met**

Percentage of lines at 115 kV connecting 2nd Delaunay neighbors: 14.61%
Expected range: 15% - 25%
Off by: 2.59%
Validation Criteria 17 (2nd neighbor) at 115 kV: **Not Met**

Percentage of lines at 115 kV connecting 3rd Delaunay neighbors: 4.75%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 115 kV: **Met**

Percentage of lines at 230 kV connecting 1st Delaunay neighbors: 77.56%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 230 kV: **Met**

Percentage of lines at 230 kV connecting 2nd Delaunay neighbors: 15.30%
Expected range: 15% - 25%
Validation Criteria 17 (2nd neighbor) at 230 kV: **Met**

Percentage of lines at 230 kV connecting 3rd Delaunay neighbors: 7.13%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 230 kV: **Met**

Percentage of lines at 500 kV connecting 1st Delaunay neighbors: 73.77%
Expected range: 65% - 80%
Validation Criteria 17 (1st neighbor) at 500 kV: **Met**

Percentage of lines at 500 kV connecting 2nd Delaunay neighbors: 17.21%
Expected range: 15% - 25%
Validation Criteria 17 (2nd neighbor) at 500 kV: **Met**

Percentage of lines at 500 kV connecting 3rd Delaunay neighbors: 9.02%
Expected range: 3% - 10%
Validation Criteria 17 (3rd neighbor) at 500 kV: **Met**

#### Validation Criteria 18: Line length vs MST
Line length to MST length ratio at 66 kV: 1.45
Expected range: 1.4 - 2.6
Validation Criteria 18 at 66 kV: **Met**

Line length to MST length ratio at 115 kV: 1.57
Expected range: 1.4 - 2.6
Validation Criteria 18 at 115 kV: **Met**

Line length to MST length ratio at 230 kV: 2.10
Expected range: 1.4 - 2.6
Validation Criteria 18 at 230 kV: **Met**

Line length to MST length ratio at 500 kV: 2.47
Expected range: 1.4 - 2.6
Validation Criteria 18 at 500 kV: **Met**

## Summary
| Validation Criteria | Result |
| --- | --- |
| 1. Buses per substation | **Not Met** |
| 2. Buses Nom kV | **Met** |
| 3. Substations with load | **Not Met** |
| 4. Load per bus | **Not Met** |
| 5. Generator capacity vs load | **Not Met** |
| 6. Substations with generators | **Met** |
| 7. Generator capacities | **Not Met** |
| 8. Committed generators | **Not Met** |
| 9. Dispatched generators | **Not Met** |
| 10. Generator PQ | **Not Met** |
| 11. Transformer X (115 kV) | **Met** |
| 11. Transformer X (230 kV) | **Met** |
| 11. Transformer X (500 kV) | **Met** |
| 12. Transformer MVA and X/R (115 kV) | **Not Met** |
| 12. Transformer MVA and X/R (230 kV) | **Not Met** |
| 12. Transformer MVA and X/R (500 kV) | **Not Met** |
| 13. Line reactance per km (66 kV) | **Met** |
| 13. Line reactance per km (115 kV) | **Met** |
| 13. Line reactance per km (230 kV) | **Not Met** |
| 13. Line reactance per km (500 kV) | **Met** |
| 14. Line X/R and MVA (115 kV) | **Met** |
| 14. Line X/R and MVA (230 kV) | **Met** |
| 14. Line X/R and MVA (500 kV) | **Not Met** |
| 15. Lines per substation by kV (230 kV) | **Met** |
| 15. Lines per substation by kV (500 kV) | **Met** |
| 16. Lines on MST (66 kV) | **Not Met** |
| 16. Lines on MST (115 kV) | **Met** |
| 16. Lines on MST (230 kV) | **Met** |
| 16. Lines on MST (500 kV) | **Met** |
| 17. Delaunay neighbors (66 kV) | **Not Met** |
| 17. Delaunay neighbors (115 kV) | **Not Met** |
| 17. Delaunay neighbors (230 kV) | **Met** |
| 17. Delaunay neighbors (500 kV) | **Met** |
| 18. Line length vs MST (66 kV) | **Met** |
| 18. Line length vs MST (115 kV) | **Met** |
| 18. Line length vs MST (230 kV) | **Met** |
| 18. Line length vs MST (500 kV) | **Met** |

| | Count | Percentage |
| --- | --- | --- |
| Criteria Met | 21 | 56.76% |
| Criteria Not Met | 16 | 43.24% |

## Notes on how these numbers were produced
- `CaliforniaTestSystem.aux` in the upload is a Git LFS pointer (132 bytes), not the real file, so the load and generator-status data the script reads from the aux tables were taken from `CaliforniaTestSystem.m` instead (bus `Pd` for load, gen `status` column for committed). Criterion 8 (100% committed) is the most sensitive to this; re-run against the real `.aux` to confirm criteria 3, 4, 8 and 9.
- Substations are built the same way as the script: transformer-connected buses plus buses within 15 m are merged into one substation.
- Bugs in the original script that were corrected here: criteria 11 and 13 printed "met" on failure (and 13 decremented the met counter), criterion 14 tested X/R twice instead of X/R and MVA, and criterion 18 used 1.2-2.2 instead of the 1.4-2.6 used in the Illinois output.
- Transformers are grouped by high-side voltage for criteria 11 and 12. 66 kV has no transformers with a 66 kV high side, and the Birchfield tables have no 66 kV entry, so criteria 11, 12 and 14 are Not Applicable at 66 kV and not counted.
- "Off by" is the distance to the nearest bound as a percentage of that bound, matching the Illinois output.
