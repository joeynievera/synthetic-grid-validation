# Level 2: electrical parameters

**Question:** do the lines, transformers and generators that Level 1 matched also have similar electrical data: impedances, ratings and reactive-power limits? Nothing is solved yet (that is Level 3).

Run from the `analysis_tools` folder:

    python levels/level_2/level_2.py configs/<country>.json

It needs a config with both a baseline and a generated grid, and bus coordinates for both (line lengths come from them). Otherwise it stops with a clear message, and the scorecard shows it as skipped.

## What it does

1. **Uses Level 1's matching and voltages.** Substations are matched with `levels/common/sites.py`. Lines are compared at or above the lowest line voltage both grids model (161 kV for Ghana); transformers only when their low side is at that voltage or above.
2. **Puts values on a common footing.** Per-km line values are in physical units (R and X in ohms per km, B in microsiemens per km), so different voltages compare fairly. Corridor and transformer values are in per unit on a 100 MVA base. Lines under 1 km are left out of the per-km figures.
3. **Compares four things:**
   * lines by voltage: median R, X, B per km, X/R and rating;
   * corridors in both grids: parallel reactance, total charging and total rating;
   * transformers at matched substations: count, MVA and reactance on their own rating;
   * generators at matched substations: Pmax, and Qmax and Qmin per MW, overall and by fuel.
   "Similar" means the generated value is within 30% of the baseline value.
4. **Checks each grid's own data.** The frequency implied by X and B per km (near 50-60 Hz for overhead lines), lines with under a quarter of their voltage's median reactance per km, higher voltages with much more reactance per km than lower ones, and transformers sharing one reactance value.

## Outputs

Written to `<output_dir>/<prefix>_levels/level_2/`:

| File | Contents |
|---|---|
| `level_2_report.md` | Scorecard, data checks and every result in plain words; ends with "Summary in plain words" (start here) |
| `line_parameters_by_kv.csv` | Per voltage, both grids: median R, X, B per km, X/R, rating, implied frequency, unrated lines |
| `corridor_parameters.csv` | Each corridor in both grids: voltages, circuits, combined X, B and rating, and their ratios |
| `transformers_by_site.csv` | Each matched substation with transformers: count, MVA, median reactance, both grids |
| `generators_by_site.csv` | Each matched substation with generation: units, fuels, Pmax, Qmax, Qmin, both grids |
| `summary.json` | Scorecard numbers, read by `levels/run_levels.py` |

## Settings (optional, in the config)

    "levels": {"level_2": {"min_kv": "auto"}}

* `min_kv` is the lowest voltage compared; `auto` picks it as Level 1 does.
* The substation matching settings under `"matching"` (see Level 1) apply here too.

## Caveat

The baseline is a validated model, not the real grid, and its own data can fail the checks. For Ghana V3, line charging (B) is close to zero on every line and the 330 kV lines have about four times the reactance per km of the 161 kV lines. Read Section 2 of the report before reading a low score as a fault of the generated grid.
