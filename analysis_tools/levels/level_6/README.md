# Level 6: Cascading failures

**Question:** Are the same corridors critical, with similar risk of demand not served?

Not built yet. Planned contents:

* Cascades runs (ETH; see ghana_blackout_simulation) for both grids
* Today done by make_cascades_inputs.py and compare_cascades_results.py (Ghana only); to be moved here
* Corridor impact rankings, risk curves (CCDF of demand not served)

When it is built, this folder will hold `level_6.py` (run as `python levels/level_6/level_6.py configs/<country>.json`), and `run_levels.py` will pick it up automatically. Like Levels 0 and 1, it should compare matched elements (using `levels/common/sites.py`) and write `level_6_report.md` (ending with a one-paragraph "Summary in plain words", see `levels/README.md`) and `summary.json` to `<output_dir>/<prefix>_levels/level_6/`.
