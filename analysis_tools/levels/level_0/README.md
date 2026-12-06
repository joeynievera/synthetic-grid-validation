# Level 0: inventory and statistics

**Question:** does the generated grid have about the right amount of everything (substations, lines, load, generation), and does it look like a real grid on general statistics, as the baseline does?

Run from the `analysis_tools` folder:

    python levels/level_0/level_0.py configs/<country>.json
    python levels/level_0/level_0.py configs/<country>.json --no-tools   # scorecard only, without rerunning the tools

This level reuses the three original tools. They stay at the top of `analysis_tools` (so `run_all.py` and `check_config.py` work as before) and write their usual files to the outputs folder:

* `birchfield_metrics.py`: Birchfield et al. (2017) checks for each grid
* `element_comparison.py`: element-by-element counts (needs a generated grid)
* `plot_grid_comparison.py`: interactive maps

`level_0.py` runs them, copies their files (Birchfield results, element comparison, maps) into `<output_dir>/<prefix>_levels/level_0/` so every Level 0 result is in one place, and adds `level_0_report.md` and `summary.json` there. The originals also stay in the outputs folder, so `run_all.py` works as before. With `--no-tools`, the files from the last run are copied. The report contains:

* how many Birchfield checks each grid passes, and on how many checks the two grids get the same verdict;
* the full element-by-element comparison, exactly as in `<prefix>_element_comparison.md` (both are written by the same code);
* the checks where the two grids disagree;
* at the end, **Summary in plain words**: one paragraph with the most important results, for skimming.

With a baseline-only config (for example Korea's KPG 193), only the baseline's Birchfield count is reported.
