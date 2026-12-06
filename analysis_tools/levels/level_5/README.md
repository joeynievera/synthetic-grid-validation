# Level 5: N-1 contingency screening

**Question:** Do the same single outages cause problems in both grids?

Not built yet. Planned contents:

* Remove each line/transformer in turn; count overloads, voltage violations, islanding
* Compare the most critical elements on matched corridors

When it is built, this folder will hold `level_5.py` (run as `python levels/level_5/level_5.py configs/<country>.json`), and `run_levels.py` will pick it up automatically. Like Levels 0 and 1, it should compare matched elements (using `levels/common/sites.py`) and write `level_5_report.md` (ending with a one-paragraph "Summary in plain words", see `levels/README.md`) and `summary.json` to `<output_dir>/<prefix>_levels/level_5/`.
