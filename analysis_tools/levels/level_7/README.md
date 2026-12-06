# Level 7: Transient stability

**Question:** Do the grids respond similarly to faults over seconds?

Not built yet. Planned contents:

* Needs dynamic data (machine, exciter, governor models) for both grids
* Critical clearing times and frequency response for matched faults

When it is built, this folder will hold `level_7.py` (run as `python levels/level_7/level_7.py configs/<country>.json`), and `run_levels.py` will pick it up automatically. Like Levels 0 and 1, it should compare matched elements (using `levels/common/sites.py`) and write `level_7_report.md` (ending with a one-paragraph "Summary in plain words", see `levels/README.md`) and `summary.json` to `<output_dir>/<prefix>_levels/level_7/`.
