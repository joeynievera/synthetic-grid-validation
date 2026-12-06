<p align="center">
  <img src="../assets/ors_logo.png" alt="Georgia Tech ECE Opportunity Research Scholars' Program" width="600">
</p>

<h1 align="center">Analysis Tools: Validating Generated Grids Against Their Baselines</h1>

These tools answer one question: **how realistic is an automatically generated synthetic grid?** They compare a generated grid with a trusted *baseline* model of the same country. 

Currently, the most fleshed-out example is Ghana.

For Ghana, the baseline is the validated **GhanaGrid V3** and the generated grid is the **automated** grid (`ghana_ac_feasible.m`). The comparison runs in two ways:

1. **Against general statistics of real grids.** These are the Birchfield et al. (2017) metrics, and they say whether a grid *looks* like a real one.
2. **Against the baseline, element by element.** A series of *validation levels* asks, step by step, whether the generated grid has the same equipment, in the same places, wired the same way. Later levels will add behaviour under power flow, outages and cascading failures.

Everything is driven by one JSON config per country, so the same code runs on Ghana, South Korea (KPG 193) or any grid available as a MATPOWER case.

## Contents
- [Contents](#contents)
- [Folder Layout](#folder-layout)
- [Requirements](#requirements)
- [Quick Start](#quick-start)
- [Tools](#tools)
  - [Checking a config: `check_config.py`](#checking-a-config-check_configpy)
  - [Running everything: `run_all.py`](#running-everything-run_allpy)
  - [Birchfield metrics: `birchfield_metrics.py`](#birchfield-metrics-birchfield_metricspy)
  - [Element-by-element comparison: `element_comparison.py`](#element-by-element-comparison-element_comparisonpy)
  - [Maps: `plot_grid_comparison.py`](#maps-plot_grid_comparisonpy)
- [Validation Levels](#validation-levels)
  - [Running the levels](#running-the-levels)
  - [Level 0: inventory and statistics](#level-0-inventory-and-statistics)
  - [Level 1: geometry and topology](#level-1-geometry-and-topology)
  - [Level 2: electrical parameters](#level-2-electrical-parameters)
  - [How substations are matched between grids](#how-substations-are-matched-between-grids)
  - [Adding a level](#adding-a-level)
- [Configuration](#configuration)
  - [Top-level keys](#top-level-keys)
  - [Grid keys](#grid-keys)
  - [How transformers are identified](#how-transformers-are-identified)
  - [How substations are grouped](#how-substations-are-grouped)
  - [Expected ranges](#expected-ranges)
  - [Validation-level settings](#validation-level-settings)
- [Adding a New Country](#adding-a-new-country)
- [Ghana Only: Cascades Blackout Study](#ghana-only-cascades-blackout-study)
- [Notes and Limitations](#notes-and-limitations)

## Folder Layout
| Folder / File | Description |
| --- | --- |
| [`grid_io.py`](grid_io.py) | Shared loader used by every tool: reads MATPOWER cases and optional CSV tables, identifies transformers, groups buses into substations |
| [`check_config.py`](check_config.py) | Checks a config and its files before anything runs; writes nothing |
| [`run_all.py`](run_all.py) | Runs the config check, then the three original tools below, in order |
| [`birchfield_metrics.py`](birchfield_metrics.py) | Birchfield (2017) validation checks for each grid |
| [`element_comparison.py`](element_comparison.py) | Element-by-element counts, baseline vs. generated |
| [`plot_grid_comparison.py`](plot_grid_comparison.py) | Interactive maps of one or both grids |
| [`levels/`](levels/) | The validation levels (Levels 0 to 2, and folders for Levels 3 to 7). Each level folder also has its own short README |
| [`make_cascades_inputs.py`](make_cascades_inputs.py) | Ghana only: converts grids into inputs for the Cascades blackout simulator |
| [`compare_cascades_results.py`](compare_cascades_results.py) | Ghana only: compares the Cascades results of two grids |
| [`configs/`](configs/) | One config per country (`ghana.json`, `south_korea_kpg_only.json`, `south_korea.json`) and `TEMPLATE_new_country.json` |
| [`reference/`](reference/) | `birchfield_2017_us.json`: the expected ranges for the Birchfield checks |
| [`inputs/`](inputs/) | Case files and data tables (see below) |
| `outputs/` | Everything the tools write (created automatically) |
| [`requirements.txt`](requirements.txt) | Python packages |


## Requirements
Python 3 with numpy, scipy, networkx and folium. Set up a virtual environment once, from the `analysis_tools` folder:

```shell
python -m venv venv
venv\Scripts\activate            # Windows (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
```

The Cascades study also needs MATLAB with MATPOWER and the Statistics and Machine Learning Toolbox (see [the Cascades section](#ghana-only-cascades-blackout-study)).

## Quick Start
All commands are run from the `analysis_tools` folder.

The following example is for running the levels analysis tool (which will be described in more detail later).

```shell
python check_config.py configs/ghana.json          # 1. check the config (reads only)
python levels/run_levels.py configs/ghana.json     # 2. run every validation level
```

Then open `outputs/ghana_levels/SCORECARD.md`, and read the **Summary in plain words** at the end of each level's report.

To run only the three original tools, without the levels:

```shell
python run_all.py configs/ghana.json
```

## Tools

### Checking a config: `check_config.py`
```shell
python check_config.py configs/<country>.json
```
This reads the config and every file it names, and writes nothing. It reports:
- what each grid contains (buses, lines, transformers, generators, coordinates, fuels);
- warnings, such as a misspelled config key (with a suggested fix) or a missing optional package;
- errors that would stop the tools, such as a missing file or an invalid setting;
- which tools, checks and levels will run or be skipped.

It exits with an error code if it finds errors. Run it first whenever you set up or change a config.

### Running everything: `run_all.py`
```shell
python run_all.py configs/<country>.json
python run_all.py configs/<country>.json --skip maps     # leave out a tool: metrics, elements, maps
```
This runs the config check, then the Birchfield metrics, the element-by-element comparison (only if the config has a generated grid), and the maps. It ends with a list of every file written. It does not run the validation levels; use [`levels/run_levels.py`](#running-the-levels) for those.

### Birchfield metrics: `birchfield_metrics.py`
```shell
python birchfield_metrics.py configs/<country>.json
```
| Output | Contents |
| --- | --- |
| `outputs/<prefix>_birchfield_results.json` | Every calculated number |
| `outputs/<prefix>_birchfield_results_README.md` | Each check in plain words: what it measures, the expected range, and whether each grid is within it |

The checks are applied to each grid. The network-shape checks (lines per substation, minimum spanning tree, Delaunay) are done separately for lines below and above 200 kV, using the largest connected part of each.

| Check | Expected range |
| --- | --- |
| Buses per substation | 1.7 – 3.5 |
| Substations with a bus below 200 kV | 85 – 100% |
| Substations with a bus above 200 kV | 7 – 25% |
| Substations with load | 75 – 90% |
| Load per bus | 6 – 18 MW |
| Substations with a generator | 5 – 25% |
| Generation capacity / load | 1.2 – 1.6 |
| Generators of 25 – 200 MW | ≥ 40% |
| Generators above 200 MW | 5 – 20% |
| Generators switched on | 60 – 80% |
| Running generators above 80% of maximum | ≥ 50% |
| Generators with reactive limit 40 – 55% of real limit | ≥ 70% |
| Transformers with reactance 0.05 – 0.2 pu (own base) | ≥ 80% |
| Lines per substation (per tier) | 1.1 – 1.4 |
| Lines on the minimum spanning tree (per tier) | 45 – 55% |
| Total line length / minimum spanning tree length (per tier) | 1.2 – 2.2 |
| Lines between Delaunay neighbours: separation 1 / 2 / 3+ (per tier) | 65 – 80% / 15 – 25% / 3 – 10% |

These ranges describe **real grids in the United States**. They are stored in [`reference/birchfield_2017_us.json`](reference/birchfield_2017_us.json), not in the code, and a country can change them (see [Expected ranges](#expected-ranges)). A value outside a range is worth a look, but it is not automatically a fault: the country may simply be different, or the model simplified.

### Element-by-element comparison: `element_comparison.py`
```shell
python element_comparison.py configs/<country>.json
```
Output: `outputs/<prefix>_element_comparison.md`. This is a table of the baseline against the generated grid covering:
- buses and substations, by voltage;
- branches, lines by voltage, transformers and HVDC;
- generators, with count and capacity by fuel;
- load, the overall balance, areas, and the geographic extent.

Each row gives the difference (generated − baseline). It needs both grids.

### Maps: `plot_grid_comparison.py`
```shell
python plot_grid_comparison.py configs/<country>.json
```
| Output | Contents |
| --- | --- |
| `outputs/<prefix>_grid_side_by_side.html` | Two synchronized maps, baseline and generated |
| `outputs/<prefix>_grid_overlay.html` | Both grids on one map |
| `outputs/<prefix>_grid_baseline_only.html` | Written instead when the config has only a baseline |

On the maps:
- Lines are coloured by voltage.
- Substations are sized by load.
- Generator sites are coloured by fuel.
- Popups give the details of each item.

The background is Esri's free light-grey map, with OpenStreetMap and place labels as switchable layers. Open the files in a web browser.

## Validation Levels
The [`levels/`](levels/) folder compares the generated grid with the baseline in a series of levels, each harder to pass than the one before.

| Level | Topic | Question | Status |
| :---: | --- | --- | --- |
| 0 | Inventory and statistics | Does it have about the right amount of everything, and realistic general statistics? | built |
| 1 | Geometry and topology | Are substations, lines, load and generation in the same places, connected the same way? | built |
| 2 | Electrical parameters | Are impedances, ratings and transformer data comparable on matched elements? | built |
| 3 | Power flow | With the same demand and solver, are flows, voltages and losses similar? | planned |
| 4 | Optimal power flow | Similar dispatch, cost, congestion and loadability? | planned |
| 5 | N-1 contingency screening | Do the same single outages cause problems? | planned |
| 6 | Cascading failures | Are the same corridors critical? | planned (Ghana scripts exist; see [Cascades](#ghana-only-cascades-blackout-study)) |
| 7 | Transient stability | Similar response to faults? | planned |

Three rules hold at every level:
- **Matched elements, same assumptions.** Compare matched elements, under the same demand, solver and settings.
- **Scorecard and report.** Every level writes a scorecard (`summary.json`) and a report, `level_<n>_report.md`. The report always ends with **Summary in plain words**: one paragraph, built from that run's numbers, with the most important results and a "Bottom line" sentence.
- **The baseline is a model, not the real grid.** "Agrees with the baseline" means "as realistic as the validated model".

Scorecards label results *high*, *moderate* or *low* agreement. For percentages, high is 80% or more and low is under 50%. For generated/baseline ratios, high is within 10% of 1 and low is more than 30% away. For rank correlations, high is 0.7 or more and low is under 0.4. These bands are a reading aid only, not a published standard.

### Running the levels
```shell
python levels/run_levels.py configs/<country>.json              # every level that exists
python levels/run_levels.py configs/<country>.json --levels 1   # only Level 1
python levels/run_levels.py configs/<country>.json --no-tools   # Level 0 without rerunning the three original tools
python levels/level_1/level_1.py configs/<country>.json         # one level on its own
```
Outputs go to `outputs/<prefix>_levels/`:

| File / Folder | Contents |
| --- | --- |
| `SCORECARD.md` | Every level's headline numbers on one page (start here) |
| `level_0/` | `level_0_report.md`, `summary.json`, and copies of the Birchfield results, element comparison and maps |
| `level_1/` | `level_1_report.md`, CSV tables, `corridor_map.html`, `summary.json` |
| `level_2/` | `level_2_report.md`, CSV tables, `summary.json` |

### Level 0: inventory and statistics
Level 0 runs the three original tools and copies their files into `level_0/`, so every Level 0 result is in one folder. The originals also stay in `outputs/`. It then writes `level_0_report.md`, which contains:
- **Scorecard:**
  - how many Birchfield checks each grid passes;
  - on how many checks the two grids get the same verdict;
  - size ratios (generated / baseline) for substations, lines, load and generating capacity.
- **The full element-by-element comparison**, identical to `<prefix>_element_comparison.md`. Both are written by the same code.
- **Disagreements:** the Birchfield checks where the two grids get different verdicts.
- **Summary in plain words.**

With a baseline-only config (such as Korea's KPG 193), only the baseline's Birchfield results are reported.

### Level 1: geometry and topology
Level 1 asks whether the generated grid puts its substations, lines, load and generation in the same places as the baseline, and connects them the same way. It uses no electrical data. It needs both grids and bus coordinates for both; otherwise it is skipped with a clear message.

Two choices keep the comparison fair:
- **Comparable voltages.** Lines are compared at or above the lowest line voltage that *both* grids model. For Ghana this is 161 kV, because the automated grid has no 69 kV or lower lines.
- **The generated grid's area.** Baseline substations outside the area the generated grid covers are listed separately, not counted as missing. The area is the outline around its substations, widened by 25 km. Examples are V3's substations in Côte d'Ivoire and Burkina Faso.

Level 1 compares five things:

| Topic | What is measured |
| --- | --- |
| Substations | Share of generated substations matched to a baseline one; share of baseline substations with a counterpart; match distances; highest voltage at matched sites |
| Corridors (which substations are directly connected) | Share of baseline corridors also in the generated grid, and the reverse; corridors bypassed through one intermediate substation; same voltage and circuit count |
| Line lengths | Count, total and median length per voltage (straight-line distance) |
| Load and generation | Overlap of each grid's load and capacity shares, by substation and by 1-degree region; same-fuel plants nearby; per-fuel comparison |
| Network shape | Connections per substation, end-of-line substations, clustering, islands, route lengths, bridges, main hubs, rank correlation of connections at matched substations |

| Output | Contents |
| --- | --- |
| `level_1_report.md` | Scorecard and every result in plain words, ending with the summary (start here) |
| `site_matches.csv` | Each generated substation, its matched baseline substation, the distance, and how it was matched |
| `baseline_sites.csv` | Each baseline substation: matched or not, load and generation in both grids, corridor counts |
| `corridors.csv` | Each corridor: in both grids, baseline only (bypassed or not), or generated only |
| `line_lengths_by_kv.csv` | Line counts and lengths per voltage |
| `graph_metrics.csv` | Network-shape numbers for both grids |
| `corridor_map.html` | Map: black = in both grids, blue = baseline only (dashed if bypassed), orange = generated only |

### Level 2: electrical parameters
Level 2 asks whether the elements Level 1 matched also have similar electrical data. It uses the same matching, the same comparable voltages (161 kV and above for Ghana) and the same conditions as Level 1: both grids and bus coordinates are needed, or it is skipped. Transformers are compared only when their low side is also at a comparable voltage, so V3's 161/69 kV units do not count against a grid without 69 kV.

Line values per km are given in physical units (R and X in ohms per km, B in microsiemens per km) so different voltages compare fairly; lines under 1 km are left out of them. Corridor and transformer values are in per unit on a 100 MVA base, as a power flow sees them. "Similar" means the generated value is within 30% of the baseline value.

| Topic | What is measured |
| --- | --- |
| Lines by voltage | Median R, X and B per km, X/R and rating (rateA) for every line, matched or not |
| Data checks (each grid by itself) | Frequency implied by X and B per km (should be near 50-60 Hz for overhead lines); lines with under a quarter of their voltage's median reactance per km; higher voltages with much more reactance per km than lower ones; transformers sharing one reactance value |
| Shared corridors | Parallel reactance, total charging and total rating of each corridor in both grids, as generated / baseline ratios |
| Transformers | Count and total MVA at each matched substation; reactance on the transformer's own rating |
| Generators | Total Pmax at each matched substation; Qmax/Pmax and Qmin/Pmax per unit, overall and by fuel |

The data checks matter for reading the scores: when the baseline's own values fail them, disagreeing with the baseline is not necessarily a fault of the generated grid.

| Output | Contents |
| --- | --- |
| `level_2_report.md` | Scorecard, data checks and every result in plain words, ending with the summary (start here) |
| `line_parameters_by_kv.csv` | Per voltage, both grids: median R, X, B per km, X/R, rating, implied frequency, unrated lines |
| `corridor_parameters.csv` | Each corridor in both grids: voltages, circuits, combined X, B and rating, and their ratios |
| `transformers_by_site.csv` | Each matched substation with transformers: count, MVA and median reactance in both grids |
| `generators_by_site.csv` | Each matched substation with generation: units, fuels, Pmax, Qmax and Qmin in both grids |

### How substations are matched between grids
Every level uses the same matching ([`levels/common/sites.py`](levels/common/sites.py)):

1. Each generated substation starts from the nearest baseline substation.
2. Baseline substations within 1 km of that nearest distance count as a tie; one with an agreeing name wins.
3. If the generated substation is not at the same spot as any baseline one, a same-named baseline substation up to 5 km farther away is preferred. For example, "Bibiani Substation" matches V3's Bibiani at 20.7 km rather than Asawinso at 17.3 km.
4. Nothing farther than 25 km is matched.
5. A config can force or forbid any match (see [Validation-level settings](#validation-level-settings)).

Location comes first because generated names are not always right. In the Ghana automated grid, "Akropong Substation" sits at Akosombo and "Volta River Authority" sits at Sunyani. Several generated substations may match one baseline substation.

### Adding a level
Create `levels/level_<n>/level_<n>.py`. It should:
- take the config path as its only argument;
- compare matched elements using `levels/common/sites.py`;
- write `level_<n>_report.md` and `summary.json` (with `levels/common/report.write_summary`) to `levels/common/report.level_dir(cfg, n)`.

The report must end with `levels/common/report.summary_section(...)`: one paragraph built from the results, not fixed text, closing with a "Bottom line" sentence. The helpers `pct_word` and `ratio_words` phrase numbers consistently across levels. `run_levels.py` picks the new level up automatically. Each planned level's folder has a README with its plan.

## Configuration
Everything country-specific lives in a JSON config in `configs/`. Relative paths are resolved from the config file's own folder. Outputs go to `output_dir`, named `<output_prefix>_...`. Keys starting with `_` (e.g. `"_comment"`) are ignored, so they can hold notes. `check_config.py` warns about any other key it does not recognize.

The Ghana config, as an example:

```json
{
  "country": "Ghana",
  "output_prefix": "ghana",
  "output_dir": "../outputs",
  "grids": {
    "baseline": {
      "label": "Validated V3",
      "case": "../inputs/GhanaGrid_V3.m",
      "embedded_coordinate_order": "lat,lon",
      "fuel_fix": {"drop_one": "ng"},
      "cascades_name": "Ghana_V3"
    },
    "generated": {
      "label": "Automated",
      "case": "../inputs/ghana_ac_feasible.m",
      "embedded_coordinate_order": "lat,lon",
      "cascades_name": "Ghana_Auto"
    }
  }
}
```

### Top-level keys
| Key | Required | Meaning |
| --- | :---: | --- |
| `country` | no | Name used in titles |
| `output_prefix` | yes | Start of every output file name |
| `output_dir` | yes | Where outputs go |
| `grids` | yes | A `baseline` grid and, optionally, a `generated` grid. With only a baseline, the metrics, maps and Level 0 run on that grid alone |
| `topology_tiers_kv` | no | Voltage tiers for the network-shape checks, e.g. `{"<200kV tier": [60, 200], ">=200kV tier": [200, 10000]}` (the default, from the reference file) |
| `expected_ranges` | no | Change the expected ranges for this country (see [Expected ranges](#expected-ranges)) |
| `fuel_synonyms` | no | Extra fuel spellings, e.g. `{"ocgt": "gas", "run-of-river": "hydro"}`, added to the built-in list in `grid_io.py` |
| `levels` | no | Settings for the validation levels (see [Validation-level settings](#validation-level-settings)) |

### Grid keys
| Key | Required | Meaning |
| --- | :---: | --- |
| `label` | no | Name shown in tables and maps |
| `case` | yes | MATPOWER `.m` file |
| `bus_csv` | no | `{"path", "bus", "lat", "lon", "name", "area", "kv"}`: coordinates, names and areas from a CSV. Each role is `"auto"` or a column name; `"off"` disables an optional one (`name`, `area`, `kv`). A `kv` column is cross-checked against the case's baseKV. `path` may be a folder; the CSV in it with bus, lat and lon columns is used. Without `bus_csv`, embedded `mpc.coordinates` / `mpc.bus_name` are used if present |
| `bus_csv.area_names` | no | `{"path", "code", "name"}`: a table translating area codes into names (KPG: `bus_area_codes_<year>.csv`) |
| `embedded_coordinate_order` | no | `"lat,lon"` (default) or `"lon,lat"` for embedded `mpc.coordinates` |
| `generator_csv` | no | `{"path", "bus", "fuel", "name"}`, matched to `mpc.gen` by row order. Row counts must agree, and a bus column is checked row by row. `name` may be a list of columns joined with spaces. `"fuel": null` takes names only |
| `extra_capacity_csvs` | no | List of `{"path", "bus", "capacity", "fuel"}` or `{..., "fuel_column"}` for capacity not in `mpc.gen` (KPG: solar, wind, hydro, pumped storage). Rows with zero or blank capacity are skipped |
| `fuel_fix` | no | `{"drop_one": "<label>"}` when the fuel list has exactly one surplus entry (Ghana V3: `"ng"`) |
| `transformer_rule` | no | `auto` (default), `tap_ratio`, `comment` or `voltage_mismatch` (see below) |
| `substation_grouping` | no | `auto` (default), `name_suffix`, `transformer`, `coordinates` or `none` (see below) |
| `substation_name_pattern` | no | For `name_suffix`: the part of a bus name to remove to get its site name, as a regular expression. Default `_\d+(\.\d+)?kV$` (`Tafo_161kV` → `Tafo`). In JSON each `\` is written twice |
| `substation_radius_km` | no | For `coordinates`: buses closer than this count as one site (default 1) |
| `cascades_name` | no | Ghana Cascades scripts only: the Cascades case folder name |

**How columns are detected.** Column names are compared after normalizing: lowercase, units in brackets removed, and only letters and digits kept. So `Pmax [MW]` matches `pmax`, and `name_English` is preferred over `name_Korean`. When detection fails, the error lists the file's real columns and which key to set.

**Where fuels come from**, in priority order: the `generator_csv` fuel column, then embedded `mpc.fuel`, then per-row comments on `mpc.gen` (KPG writes `% LNG`, `% Coal`). Labels are lowercased and normalized for known synonyms (`ng`/`lng` → gas, `psh` → pumped storage); unrecognized labels are kept.

### How transformers are identified
`auto` picks one rule per file and reports its choice:
1. `tap_ratio`: if any branch has a nonzero tap ratio, ratio ≠ 0 means transformer (the MATPOWER convention).
2. `comment`: if at least 95% of branch rows carry a type label in their comment (KPG: `% 154 line`). KPG has **no** transformers; 346 of its lines join buses listed at different voltages because each KPG bus is a whole region.
3. `voltage_mismatch`: otherwise, a branch whose two ends differ in baseKV is a transformer (the Ghana files).

### How substations are grouped
`auto` chooses as follows:
- **`name_suffix`** if at least 90% of bus names look like `<site>_<kV>kV` (Ghana).
- Otherwise **`transformer`** (buses joined by a transformer share a site), if the grid has transformers.
- Otherwise **`none`**: each bus is its own site, as for KPG's regional buses.

The other method, **`coordinates`**, merges buses within 1 km of each other (change this with `substation_radius_km`). If a country names its buses differently, e.g. `Tafo-161`, set `"substation_name_pattern": "-\\d+$"`.

### Expected ranges
The ranges for the Birchfield checks live in [`reference/birchfield_2017_us.json`](reference/birchfield_2017_us.json). The same file sets the voltage that splits "low" from "high" voltage substations (`substation_voltage_split_kv`, default 200) and the default `topology_tiers_kv`. To use different values for a country, write only the changes into its config:

```json
"expected_ranges": {
  "name": "Birchfield (2017) ranges, load per bus adjusted for KPG's regional buses",
  "ranges": {"load_per_bus_mean_MW": "100-400 MW"}
}
```

Alternatively, copy the reference file, edit it (it only needs the values it changes), and point to it: `"expected_ranges": "../reference/<country>_ranges.json"`. Ranges are written like `"1.2-1.6"`, `"85-100%"`, `"6-18 MW"` or `">=40%"`. The Birchfield README states where its ranges came from and lists every value the config changed.

### Validation-level settings
All of these are optional; the defaults suit Ghana.

```json
"levels": {
  "matching": {
    "max_km": 25,
    "tie_km": 1,
    "name_slack_km": 5,
    "name_stopwords": ["gridco"],
    "site_matches": {"<generated substation>": "<baseline substation>", "<another>": null}
  },
  "level_1": {"min_kv": "auto", "region_cell_deg": 1.0},
  "level_2": {"min_kv": "auto"}
}
```
| Key | Meaning |
| --- | --- |
| `matching.max_km` | Generated substations farther than this from every baseline substation stay unmatched |
| `matching.tie_km` | Baseline substations this close to the nearest distance count as a tie; an agreeing name wins |
| `matching.name_slack_km` | If not at the same spot, prefer a same-named baseline substation up to this much farther away |
| `matching.name_stopwords` | Extra words to ignore when comparing names (e.g. a utility's name) |
| `matching.site_matches` | Force a match, or forbid one with `null`. Names are as in Level 1's `site_matches.csv` and `baseline_sites.csv`; `check_config.py` checks them |
| `level_1.min_kv` | Compare lines at or above this voltage; `auto` = the lowest line voltage both grids have |
| `level_1.region_cell_deg` | Size of the squares used for the "same region" comparisons (1 degree ≈ 110 km) |
| `level_2.min_kv` | Compare lines (and transformers whose low side is) at or above this voltage; `auto` as in Level 1 |

## Adding a New Country
1. Put the MATPOWER `.m` file (and any CSV tables) in `inputs/`.
2. Copy `configs/TEMPLATE_new_country.json` to `configs/<country>.json` and fill it in. Delete the `generated` section if there is no generated grid yet.
3. Run `python check_config.py configs/<country>.json`. Fix any errors and read the warnings.
4. Run `python levels/run_levels.py configs/<country>.json` (or `python run_all.py configs/<country>.json`).
5. Read `outputs/<prefix>_levels/SCORECARD.md`, then each level's summary.

## Ghana Only: Cascades Blackout Study

<i>This is a WIP part of the toolchain. Currently it uses a different repo in combination with this repo; it's part of a levels analysis but is currently not fully integrated into the levels toolchain. So, the tools related to Cascades are only actually used for generating files in a data format that will be accepted by Cascades, which is not (yet) hosted within this git repo. Coming soon!</i>



## Notes and Limitations
- **Only MATPOWER `.m` case files are read.** PSS/E `.raw`, pandapower, PowerModels or PyPSA grids must be converted first.
- **The Birchfield ranges are US-derived.** Values outside them can reflect a different country or a simplified model, not necessarily an error.
- **KPG 193 is built differently from a substation-level grid.**
  - Its `Pd` values are net loads at January 1, hour 1, after renewable, hydro and pumped-storage injections; three buses are negative.
  - `mpc.gen` holds conventional plants only; the other capacity is in the extra CSVs.
  - Its buses are aggregated regions, so per-substation metrics differ from a substation-level grid partly by construction.
  - `pct_lines_inter_area` (31.6%) is descriptive only, because KPG's areas are administrative regions.
- **Ghana data quirks.**
  - V3's fuel list has one surplus `ng` entry, which the config drops.
  - The automated grid's substation names are not always where their names suggest (Akropong at Akosombo), and it has no Ho substation.
  - Both grids label some plants differently (gas vs. oil).
- **The Cascades scripts are Ghana-specific** and are kept out of the general toolchain for now.
- **References**. I'll need to add references for all the work I used! For example the KPG 193 test case explicitly states that there is a citation needed to use it.

