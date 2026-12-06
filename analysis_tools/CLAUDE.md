# analysis_tools: project instructions for Claude

Validation toolkit for the ORS synthetic-grid project (Georgia Tech, GOAL lab). It compares an automatically
generated grid with a trusted baseline model of the same country. Main case: Ghana, with `inputs/GhanaGrid_V3.m`
(validated V3, the baseline) against `inputs/ghana_ac_feasible.m` (automated). Second case: South Korea KPG 193,
baseline only. Full documentation is in `README.md`; read only the section you need, not the whole file.

## Environment
- Windows. Run everything from this `analysis_tools` folder.
- Python is in `venv/`; use `venv/Scripts/python.exe` (or `python` if the venv is active). Packages: numpy, scipy,
  networkx, folium (see `requirements.txt`).
- The Cascades blackout simulation (MATLAB) is in a separate folder, `C:/Users/gbona/Documents/ORS/Code/ghana_blackout_simulation`.
  Its own guide is `CASCADES_GHANA_RUN_GUIDE.md` there.

## Commands
```
python check_config.py configs/ghana.json             # check a config; writes nothing
python levels/run_levels.py configs/ghana.json        # all validation levels, then outputs/ghana_levels/SCORECARD.md
python levels/run_levels.py configs/ghana.json --levels 1 --no-check
python levels/level_1/level_1.py configs/ghana.json   # one level
python run_all.py configs/ghana.json                  # the three original tools only
```
Test configs: `configs/ghana.json` (two grids) and `configs/south_korea_kpg_only.json` (baseline only).

## Layout (short)
- `grid_io.py`: the shared loader. `load_comparison(config)` returns `(cfg, baseline, generated or None)`.
- `birchfield_metrics.py`, `element_comparison.py`, `plot_grid_comparison.py`: the original three tools. Their
  outputs go to `outputs/<prefix>_*`. Level 0 reuses them.
- `levels/`: the validation ladder.
  - `common/sites.py` (substation matching, corridors).
  - `common/report.py` (output folders, bands, summary helpers).
  - `level_0/`, `level_1/` and `level_2/` (built); `level_3/` to `level_7/` (planned; each has a README with its plan).
  - Outputs go to `outputs/<prefix>_levels/level_<n>/`.
- `make_cascades_inputs.py` and `compare_cascades_results.py`: Ghana-only Cascades scripts, not part of the runners.
- `configs/`, `reference/birchfield_2017_us.json` (expected ranges), `inputs/` (source data).

## Rules
- **Never modify anything in `inputs/`.** Those are the source models.
- **Keep country-specific values in configs, not in code.** The Cascades scripts are the one Ghana-only exception.
  - A new config key needs three changes: support in `grid_io.load_config` / `load_grid`, a check in
    `check_config.py` (`TOP_KEYS`, `GRID_KEYS`, `NESTED_KEYS`, `LEVEL_KEYS`), and a line in README.md under "Configuration".
- **Every level follows the same pattern.**
  - Compare matched elements, using `levels/common/sites.py`; never write new matching code.
  - Write `level_<n>_report.md` plus `summary.json` (via `report.write_summary`).
  - The report must END with `report.summary_section(...)`: one plain-language paragraph built from the run's
    numbers, closing with a "Bottom line" sentence. Use `pct_word` / `ratio_words` for wording.
  - A level must skip cleanly, with a clear message and a "skipped" summary.json, when it cannot run (e.g. no generated grid).
- **Maps** use `plot_grid_comparison.add_basemaps` (Esri grey; OpenStreetMap is blocked on some networks). Colours:
  baseline `#2a78d6`, generated `#eb6834`, shared/ink `#0b0b0b`.
- **Docs:** README.md is the single main document; update it whenever behaviour, commands or outputs change. Each
  `levels/level_*/README.md` stays short and specific to its level.

## Code style (match the existing files)
Plain, brief comments. Every function has a comment block directly above it, in this form, with each argument and
each return value on its own line:
```python
# Matches every generated site to a baseline site.
# In:
#   base_sites - baseline sites (from build_sites)
#   gen_sites - generated sites (from build_sites)
# Out:
#   {generated site name: {"match", "km", "how", "name_agrees"}}
def match_sites(base_sites, gen_sites, opts):
```
Inner helper functions get the same block. Prefer clear names over clever code.

## Verifying changes
- After a code change, run `check_config.py` and `levels/run_levels.py` on BOTH test configs. The baseline-only
  config must still work.
- When refactoring code that writes an output, confirm the output is unchanged: compare the file before and after
  (e.g. `certutil -hashfile <file> MD5` or a Python hash).
- Take every number you report from the outputs; never estimate it.

## Saving context
- **Do not read `venv/`, `__pycache__/` or the `outputs/**/*.html` maps.** The maps are large. To check one, search
  it for a string instead.
- **For results, read the summary first.** Start with `summary.json` or the "Summary in plain words" at the end of
  a report. Read CSVs only for the rows you need.

## Domain notes (Ghana)
- **V3 also models 69 kV and lower lines; Auto has only 161 kV and above.** Level 1 therefore compares at 161 kV
  and above.
- **V3 includes substations outside Ghana** (Côte d'Ivoire, Togo, Burkina Faso). Level 1 lists them separately.
- **Auto's substation names are unreliable.** "Akropong Substation" sits at Akosombo, "Volta River Authority" at
  Sunyani, and Auto has no Ho. Matching is by location first.
- **The two grids label some plants differently.** Auto labels about 1,500 MW as oil that V3 labels gas. V3's fuel
  list has one surplus `ng` entry (`fuel_fix` in the config handles it).
- **Cascades:** V3 reproduces Koomson et al. (2025). Four light-load hours of Auto (1201, 5727, 5743, 8022) do
  not converge and are excluded.
- **KPG 193:** each bus is a whole region; it has no transformers; loads are net of renewables.
