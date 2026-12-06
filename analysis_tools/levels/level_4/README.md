# Level 4: Optimal power flow

**Question:** Do the grids dispatch, congest and reach their limits the same way?

Not built yet. Planned contents:

* AC/DC OPF with the same costs and limits: dispatch by plant and fuel, total cost
* Binding line limits (congestion) on matched corridors
* Loadability: how far demand can rise before the OPF fails (Ghana so far: V3 about 2,700 MW, Auto about 2,490 MW)

When it is built, this folder will hold `level_4.py` (run as `python levels/level_4/level_4.py configs/<country>.json`), and `run_levels.py` will pick it up automatically. Like Levels 0 and 1, it should compare matched elements (using `levels/common/sites.py`) and write `level_4_report.md` (ending with a one-paragraph "Summary in plain words", see `levels/README.md`) and `summary.json` to `<output_dir>/<prefix>_levels/level_4/`.
