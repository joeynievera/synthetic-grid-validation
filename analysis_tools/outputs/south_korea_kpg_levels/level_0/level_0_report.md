# Level 0: inventory and statistics (South Korea)

This level asks whether the generated grid has about the right amount of everything, and whether it looks like a real grid on general statistics (Birchfield et al., 2017), as the baseline does.

The original tools' full results are copied into this folder:

* `south_korea_kpg_birchfield_results_README.md`: every Birchfield check, explained (numbers in `south_korea_kpg_birchfield_results.json`)
* `south_korea_kpg_element_comparison.md`: element-by-element counts (not made: no generated grid)
* `south_korea_kpg_grid_*.html`: interactive maps (open in a browser)

## Scorecard

Bands (high / moderate / low) are only a reading aid: for percentages high is 80% or more and low under 50%; for ratios high is within 10% of 1 and low more than 30% away.

| Check | Result | Agreement | What it means |
|---|---:|---|---|
| Birchfield checks within range: KPG 193 (2025) | 6 of 25 | - | checks with data where the grid falls in the expected range (realism against the reference grids, not agreement between the two grids) |

## Tools run

* Birchfield metrics: done
* element-by-element table: skipped (no generated grid)
* maps: done

## Summary in plain words

There is no generated grid in this config, so only KPG 193 (2025) itself was measured. On the Birchfield statistics, which compare a grid with typical real (US) grids, KPG 193 (2025) is within the expected range on 6 of 25 checks. It is outside the range on, for example: buses per substation, substations below 200 kV, substations above 200 kV, substations with load, load per bus. Being outside a US range is not automatically a fault; it can reflect a different country or a simplified model.
