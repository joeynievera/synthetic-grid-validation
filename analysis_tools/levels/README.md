# Validation levels

This folder compares a generated grid with its baseline (for Ghana: the automated grid against the validated V3) in a series of levels. Each level is harder to pass than the one before. Together they answer the question "how realistic is the generated grid?".

| Level | Topic | Question | Status |
|---:|---|---|---|
| 0 | Inventory and statistics | Does it have about the right amount of everything, and realistic general statistics? | built |
| 1 | Geometry and topology | Are substations, lines, load and generation in the same places, and connected the same way? | built |
| 2 | Electrical parameters | Are impedances, ratings and transformer data comparable on matched elements? | built |
| 3 | Power flow | With the same demand and solver, are flows, voltages and losses similar? | planned |
| 4 | Optimal power flow | Similar dispatch, cost, congestion and loadability? | planned |
| 5 | N-1 contingency screening | Do the same outages cause problems? | planned |
| 6 | Cascading failures | Are the same corridors critical (Cascades)? | planned (Ghana scripts exist at the top level) |
| 7 | Transient stability | Similar response to faults? | planned |

Three rules hold at every level:

* Compare matched elements, under the same demand, solver and assumptions.
* Every level writes a scorecard (`summary.json`) and a plain-language report. The report always ends with **"Summary in plain words"**: one paragraph, generated from that run's numbers, giving the most important results in everyday language. Skim that section to get each level's outcome.
* The baseline is a validated synthetic model, not the real grid. "Agrees with the baseline" means "as realistic as the validated model".

## Running

From the `analysis_tools` folder:

    python levels/run_levels.py configs/ghana.json              # every level that exists, then SCORECARD.md
    python levels/run_levels.py configs/ghana.json --levels 1   # one level only
    python levels/level_1/level_1.py configs/ghana.json         # a level on its own

The same configs as the other tools are used (see the main [`README.md`](../README.md), section "Validation-level settings"). Outputs go to `<output_dir>/<prefix>_levels/`:

    SCORECARD.md      every level's headline numbers on one page (start here)
    level_0/          level_0_report.md, summary.json, plus copies of the Birchfield results,
                      element comparison and maps
    level_1/          level_1_report.md, CSV tables, corridor_map.html, summary.json
    level_2/          level_2_report.md, CSV tables, summary.json

## Layout

    levels/
      run_levels.py     runs the levels and writes SCORECARD.md
      common/
        sites.py        substations of each grid and the matching between them (used by every level)
        report.py       output folders, score bands, tables
      level_0/          inventory and statistics (reuses the original three tools)
      level_1/          geometry and topology
      level_2/          electrical parameters (impedances, ratings, transformer and generator limits)
      level_3/ ... level_7/   planned; each holds a README with its plan

## Adding a level

Create `level_<n>/level_<n>.py`. It should take the config path as its only argument, compare matched elements using `common/sites.py`, and write `level_<n>_report.md` and `summary.json` (with `common/report.write_summary`) to `common/report.level_dir(cfg, n)`. The report must end with `common/report.summary_section(...)`: one paragraph, built from the results (not fixed text), with the level's most important findings in everyday words and a closing "Bottom line" sentence. `pct_word` and `ratio_words` in `common/report.py` help phrase numbers consistently across levels. `run_levels.py` picks it up automatically.
