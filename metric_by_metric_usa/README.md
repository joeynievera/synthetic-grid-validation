# Metric by metric: USA (TAMU / Birchfield grids)

Compares the 12 TAMU synthetic grids one validation metric at a time to show what they have in common and where they differ. It then checks how far the recorded values are from each metric's expected band.

```shell
cd metric_by_metric_usa
python metric_by_metric_usa.py   # 1. parse the reports -> metric_values_long.csv + report
python range_gap.py              # 2. expected band vs recorded range
```

Step 2 reads `metric_values_long.csv`, so run step 1 first.

| File | What it is |
| --- | --- |
| `metric_by_metric_usa.py` → `metric_by_metric_usa.md` | Main comparison: grid profiles, big-picture groups, grid similarity, and one section per metric. |
| `metric_values_long.csv` | Every parsed value: one row per grid × metric × kV level, with the expected range, where the value falls and the report's status. |
| `range_gap.py` → `range_gap.md` / `range_gap.csv` | How far each expected band is from the recorded min–max range, in the metric's units and as a % away from the band edge (the reports' "Off by" formula). Excludes Hawaii by default. Its last section does the same for the international grids. |
| `range_gap_international.csv` | Also written by `range_gap.py`: each Ghana, South Korea and Ukraine value, its % away from the band, and whether it is outside the range the US grids recorded. |

**International grids.** `range_gap.py` also reads the Ghana (validated V3 and automated), South Korea (KPG 193) and Ukraine results from `analysis_tools/outputs/ghana_birchfield_results_README.md`, `analysis_tools/outputs/south_korea_kpg_birchfield_results_README.md` and `validation/compare_internation_grids.md`, without changing those files.
- Each value gets the same % away from the band and is checked against the range the US grids recorded. The section also shows how far the recorded range reaches past the band once these grids are added.
- Topology (criteria 15–18) is compared within the same voltage group, below 200 kV or 200 kV and above, because that's how `analysis_tools` measures it.
- Load per bus for Ghana and Korea is recalculated as total load ÷ all buses, which is how the US scripts calculate it.
- Ukraine's values come from a hand-entered table, and how they were calculated isn't recorded.

**Data used.** Only files already in the repo:
- `TAMU_Birchfield_Grids/<grid>/validation_output_<grid>.md` for the measured values, expected ranges and Met/Not Met results;
- the `<Region>_Buses/Substations/Generators.csv` exports for the grid size profile;
- the `voltageLevels` line of each `validation_automation_<grid>.py`.

The validation scripts are not run again, so after changing a validation script, rerun it first and then rerun these scripts.
