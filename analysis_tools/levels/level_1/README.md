# Level 1: geometry and topology

**Question:** does the generated grid put its substations, lines, load and generation in the same places as the baseline, and connect them in the same way? No electrical data are used (that is Level 2).

Run from the `analysis_tools` folder:

    python levels/level_1/level_1.py configs/<country>.json

It needs a config with both a baseline and a generated grid, and bus coordinates for both. Otherwise it stops with a clear message, and the scorecard shows it as skipped.

## What it does

1. **Matches substations.** Each generated substation is matched to the nearest baseline substation (code in `levels/common/sites.py`):
   * If two baseline substations are equally close (within 1 km of each other's distance), the one with the same name wins.
   * If the generated substation is not at the same spot as any baseline one, a same-named baseline substation up to 5 km farther than the nearest is preferred.
   * Nothing farther than 25 km is matched.
   * Every match and how it was made is listed in `site_matches.csv`.
2. **Sets comparable voltages.** Lines are compared at or above the lowest line voltage that both grids model. For Ghana that is 161 kV, because the automated grid has no 69 kV or lower lines.
3. **Sets the generated grid's area.** Baseline substations outside that area (for example in a neighbouring country the generated grid does not model) are listed separately rather than counted as missing.
4. **Compares five things:**
   * substation positions and voltages;
   * corridors (which substations are directly connected);
   * line lengths by voltage;
   * where the load and the generation are (by substation, by region, and by fuel);
   * network shape: connections per substation, hubs, bridges, islands.

## Outputs

Written to `<output_dir>/<prefix>_levels/level_1/`:

| File | Contents |
|---|---|
| `level_1_report.md` | Scorecard and every result in plain words; ends with a one-paragraph "Summary in plain words" for skimming (start here) |
| `site_matches.csv` | Each generated substation, its matched baseline substation, the distance, and how it was matched |
| `baseline_sites.csv` | Each baseline substation: matched or not, load and generation in both grids, corridor counts |
| `corridors.csv` | Each corridor: in both grids, baseline only (with or without a 2-step bypass), or generated only |
| `line_lengths_by_kv.csv` | Line counts and lengths per voltage |
| `graph_metrics.csv` | Network-shape numbers for both grids |
| `corridor_map.html` | Map: black = corridor in both grids, blue = baseline only (dashed if bypassed), orange = generated only |
| `summary.json` | Scorecard numbers, read by `levels/run_levels.py` |

## Settings (optional, in the config)

    "levels": {
      "matching": {"max_km": 25, "tie_km": 1, "name_slack_km": 5,
                   "name_stopwords": ["gridco"],
                   "site_matches": {"<generated substation>": "<baseline substation>", "<another>": null}},
      "level_1": {"min_kv": "auto", "region_cell_deg": 1.0}
    }

* `site_matches` forces a match, or forbids one with `null`. Use it after checking a doubtful match on the map.
* `region_cell_deg` is the size of the squares used for the "same region" comparisons (1 degree is about 110 km).

## Caveat

Generated substation names come from public data and are not always right. In the Ghana Auto grid, for example, "Akropong Substation" sits at Akosombo, and "Volta River Authority" sits at Sunyani. Matching therefore relies on location first, and only uses names to break near-ties.
