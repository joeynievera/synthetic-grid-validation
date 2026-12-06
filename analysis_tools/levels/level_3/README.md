# Level 3: Power flow

**Question:** With the same demand and the same solver, do the grids carry power the same way?

Not built yet. Planned contents:

* AC power flow on both grids under the same demand profile and settings
* Flows on matched corridors, bus voltages at matched substations, total losses
* Which corridors are most loaded in each grid

When it is built, this folder will hold `level_3.py` (run as `python levels/level_3/level_3.py configs/<country>.json`), and `run_levels.py` will pick it up automatically. Like Levels 0 and 1, it should compare matched elements (using `levels/common/sites.py`) and write `level_3_report.md` (ending with a one-paragraph "Summary in plain words", see `levels/README.md`) and `summary.json` to `<output_dir>/<prefix>_levels/level_3/`.
