# Validation pass rates: TAMU / Birchfield synthetic grids

Generated from the summary table in each grid's `validation_output_<grid>.md`, after the criterion fixes from the debug guide (items 1–8) were applied to every `validation_automation_<grid>.py`.

**How scores work** (same as `USA Grid Criteria Passing - Sheet1.csv`):

- Criteria 11–18 are checked at each line kV level, so a criterion's score for a grid is the share of its kV levels that are Met (1.00 = all Met, 0.00 = none). Criteria 1–10 are 1 or 0.
- **N/A** means the criterion produced no Met/Not Met rows for that grid (for example, fewer than 50 substations at ≥ 115 kV for criteria 15 and 18, a kV level with no [7] Table 3 reference for criterion 13, or no R/X data for criteria 11–14 in EastWest).
- **Total (/18)** = sum of scores ÷ 18, with N/A counted as 0. **Total (applicable)** divides by the number of criteria that were evaluated instead.
- **Before fixes** is Total (/18) computed the same way from the outputs at commit `4d5d6c9^`.

## Pass rate per grid

| Grid | Criteria fully met | Total (/18) | Total (applicable) | Before fixes (/18) | Change |
| --- | --- | --- | --- | --- | --- |
| Eastern | 11 / 18 | **72.0%** | 72.0% | 69.4% | +2.5 pts |
| EastWest | 10 / 14 | **61.7%** | 79.4% | 67.3% | -5.6 pts |
| Florida | 6 / 18 | **42.6%** | 42.6% | 41.2% | +1.4 pts |
| Hawaii | 4 / 16 | **27.8%** | 31.2% | 27.8% | +0.0 pts |
| Illinois | 16 / 18 | **88.9%** | 88.9% | 91.7% | -2.8 pts |
| Memphis | 9 / 18 | **55.6%** | 55.6% | 51.9% | +3.7 pts |
| Midwest | 7 / 18 | **50.5%** | 50.5% | 47.2% | +3.4 pts |
| Northeastern | 11 / 18 | **78.6%** | 78.6% | 77.0% | +1.6 pts |
| South Carolina | 13 / 18 | **77.8%** | 77.8% | 72.2% | +5.6 pts |
| USA | 12 / 18 | **76.9%** | 76.9% | 80.6% | -3.7 pts |
| Texas | 9 / 18 | **61.1%** | 61.1% | 62.0% | -0.9 pts |
| Western | 13 / 18 | **86.8%** | 86.8% | 86.0% | +0.8 pts |

## Pass rate per criterion

Average score across the grids where the criterion was evaluated, and how many of those grids met it at every kV level.

| # | Criterion | Grids evaluated | Grids fully met | Average score | Before fixes (avg) |
| --- | --- | --- | --- | --- | --- |
| 1 | Buses per substation | 12 | 7 | **58%** | 58% |
| 2 | Substation kV mix | 12 | 8 | **67%** | 58% |
| 3 | Substations with load | 12 | 9 | **75%** | 75% |
| 4 | Load per bus | 12 | 10 | **83%** | 83% |
| 5 | Gen capacity / load | 12 | 7 | **58%** | 67% |
| 6 | Substations with gens | 12 | 10 | **83%** | 83% |
| 7 | Gen capacity bands | 12 | 4 | **33%** | 58% |
| 8 | Committed gens | 12 | 6 | **50%** | 50% |
| 9 | Dispatched gens | 12 | 9 | **75%** | 75% |
| 10 | Gen Q/P | 12 | 4 | **33%** | 33% |
| 11 | Transformer X | 11 | 4 | **69%** | 70% |
| 12 | Transformer MVA & X/R | 11 | 2 | **37%** | 37% |
| 13 | Line X per km | 11 | 11 | **100%** | 59% |
| 14 | Line X/R & MVA | 11 | 9 | **92%** | 92% |
| 15 | Lines per substation | 11 | 7 | **90%** | 91% |
| 16 | Lines on MST | 12 | 4 | **74%** | 74% |
| 17 | Delaunay neighbors | 12 | 1 | **37%** | 37% |
| 18 | Line length / MST | 11 | 9 | **94%** | 96% |

## Score matrix (grid × criterion)

| Grid | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | Total (/18) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Eastern | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | 0.44 | 0.29 | 1.00 | 1.00 | 1.00 | 0.78 | 0.44 | 1.00 | 72.0% |
| EastWest | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | N/A | N/A | N/A | N/A | 1.00 | 0.89 | 0.22 | 1.00 | 61.7% |
| Florida | 0.00 | 0.00 | 0.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.75 | 0.00 | 1.00 | 0.67 | 1.00 | 0.25 | 0.00 | 1.00 | 42.6% |
| Hawaii | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1.00 | 0.00 | 0.50 | 0.00 | 1.00 | 1.00 | N/A | 0.50 | 0.00 | N/A | 27.8% |
| Illinois | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 88.9% |
| Memphis | 0.00 | 0.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | 0.00 | 1.00 | 0.33 | 0.00 | 1.00 | 1.00 | 1.00 | 0.67 | 0.00 | 1.00 | 55.6% |
| Midwest | 0.00 | 1.00 | 1.00 | 0.00 | 0.00 | 1.00 | 0.00 | 0.00 | 0.00 | 1.00 | 1.00 | 0.43 | 1.00 | 1.00 | 0.83 | 0.00 | 0.00 | 0.83 | 50.5% |
| Northeastern | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | 0.56 | 0.43 | 1.00 | 1.00 | 0.71 | 0.89 | 0.56 | 1.00 | 78.6% |
| South Carolina | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.50 | 1.00 | 1.00 | 0.50 | 1.00 | 77.8% |
| USA | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 1.00 | 1.00 | 0.00 | 0.44 | 0.29 | 1.00 | 1.00 | 1.00 | 0.89 | 0.22 | 1.00 | 76.9% |
| Texas | 0.00 | 0.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.00 | 1.00 | 1.00 | 1.00 | 0.33 | 1.00 | 1.00 | 0.50 | 1.00 | 0.67 | 0.50 | 61.1% |
| Western | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | 0.57 | 0.33 | 1.00 | 1.00 | 0.86 | 1.00 | 0.86 | 1.00 | 86.8% |

## Scores changed by the fixes

| Grid | Criterion | Before | After |
| --- | --- | --- | --- |
| Eastern | 11. Transformer X | 0.33 | 0.44 |
| Eastern | 13. Line X per km | 0.78 | 1.00 |
| Eastern | 18. Line length / MST | 0.88 | 1.00 |
| EastWest | 7. Gen capacity bands | 1.00 | 0.00 |
| Florida | 11. Transformer X | 1.00 | 0.75 |
| Florida | 13. Line X per km | 0.50 | 1.00 |
| Illinois | 5. Gen capacity / load | 1.00 | 0.00 |
| Illinois | 13. Line X per km | 0.50 | 1.00 |
| Memphis | 13. Line X per km | 0.33 | 1.00 |
| Midwest | 13. Line X per km | 0.43 | 1.00 |
| Midwest | 15. Lines per substation | 0.80 | 0.83 |
| Northeastern | 11. Transformer X | 0.67 | 0.56 |
| Northeastern | 13. Line X per km | 0.78 | 1.00 |
| Northeastern | 15. Lines per substation | 0.67 | 0.71 |
| Northeastern | 18. Line length / MST | 0.88 | 1.00 |
| South Carolina | 2. Substation kV mix | 0.00 | 1.00 |
| South Carolina | 7. Gen capacity bands | 1.00 | 0.00 |
| South Carolina | 13. Line X per km | 0.00 | 1.00 |
| USA | 7. Gen capacity bands | 1.00 | 0.00 |
| USA | 11. Transformer X | 0.33 | 0.44 |
| USA | 13. Line X per km | 0.78 | 1.00 |
| Texas | 13. Line X per km | 0.67 | 1.00 |
| Texas | 18. Line length / MST | 1.00 | 0.50 |
| Western | 13. Line X per km | 0.71 | 1.00 |
| Western | 15. Lines per substation | 1.00 | 0.86 |
