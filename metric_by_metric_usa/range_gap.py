"""
How far is each metric's expected range from the range the grids actually recorded?

Input : metric_values_long.csv (written by metric_by_metric_usa.py)
Output: range_gap.md and range_gap.csv, next to this script

For every metric with a numeric value, this compares
  expected range  [exp_low, exp_high]  - the band the validation scripts use
  recorded range  [rec_min, rec_max]   - lowest and highest value measured
across the included grids (for criteria 11-18, across every grid x kV check).

Columns:
  low_gap   = rec_min - exp_low    (< 0: the grids go below the band by that much)
  high_gap  = rec_max - exp_high   (> 0: the grids go above the band by that much)
  shift     = recorded midpoint - expected midpoint (which way the grids sit)
  below_band_pct / above_band_pct = how far the recorded min / max lies outside
               the band, as (edge - value) / edge * 100, the same formula as the
               reports' "Off by" lines (0 = inside the band)
  min_vs_low_edge_pct / max_vs_high_edge_pct = the same, signed, so it also
               shows how far inside the band each end stops
  overlap_pct_of_expected = share of the expected band that the recorded range covers
  outside_pct_of_recorded = share of the recorded range that falls outside the band

One-sided targets ("≥ x%") get 100% as their upper edge, since they are percentages.

International grids (last section of range_gap.md, and range_gap_international.csv):
Ghana (V3 and automated), South Korea (KPG 193) and Ukraine values are read from
  analysis_tools/outputs/ghana_birchfield_results_README.md
  analysis_tools/outputs/south_korea_kpg_birchfield_results_README.md
  validation/compare_internation_grids.md
(those files are not changed). Each value gets the same % away from the band,
is checked against the range the US grids recorded, and is added to the
recorded range to show how far the combined range reaches past the band.
Topology (15-18) is compared per voltage tier (< 200 kV, >= 200 kV), as
analysis_tools measures it. Load per bus for Ghana and Korea is recomputed as
total load / all buses, the way the US scripts calculate it.
Criterion 12 has no numeric value in the reports, so it is not included.

Usage:  python range_gap.py                 (excludes Hawaii, the default)
        python range_gap.py --exclude Hawaii Florida
        python range_gap.py --exclude        (no exclusions)
"""

import argparse
import math
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent

# ---------------------------------------------------------------------------
# International grids. Values are read from their results files, which are
# not changed.
# ---------------------------------------------------------------------------
TOOL_READMES = {  # analysis_tools results READMEs; column label -> name used here
    REPO / "analysis_tools/outputs/ghana_birchfield_results_README.md":
        {"Validated V3": "Ghana V3", "Automated": "Ghana Auto"},
    REPO / "analysis_tools/outputs/south_korea_kpg_birchfield_results_README.md":
        {"KPG 193 (2025)": "South Korea"},
}
UKRAINE_MD = REPO / "validation/compare_internation_grids.md"
INTL_ORDER = ["Ghana V3", "Ghana Auto", "South Korea", "Ukraine"]

TOOL_CHECKS = {  # analysis_tools check name -> metric id
    "Buses per substation": "1", "Substations below 200 kV": "2a", "Substations above 200 kV": "2b",
    "Substations with load": "3", "Load per bus": "4", "Generation capacity / load": "5",
    "Substations with a generator": "6", "Generators of 25-200 MW": "7a", "Generators above 200 MW": "7b",
    "Generators switched on": "8", "Generators running above 80%": "9",
    "Generator reactive-power limits": "10", "Transformer reactance": "11",
    "Lines per substation": "15", "Lines on the shortest possible network": "16",
    "Lines between next-door neighbours": "17a", "Lines skipping one neighbour": "17b",
    "Lines skipping two or more neighbours": "17c", "Total line length / shortest possible length": "18",
}
UKRAINE_ROWS = {  # compare_internation_grids.md row label -> metric id
    "Mean buses per substation": "1", "Substations < 200 kV (%)": "2a", "Substations ≥ 201 kV (%)": "2b",
    "Substations with load (%)": "3", "Mean load per bus (MW)": "4", "Generation capacity / load ratio": "5",
    "Substations with generation (%)": "6", "Generators 25–200 MW (%)": "7a", "Generators >200 MW (%)": "7b",
    "Generators committed (%)": "8", "Generators dispatched >80% (%)": "9",
    "Generator Q/P ratio in range (%)": "10",
    "Transformers with X in 0.05–0.2 range (%)": "11", "Lines per substation": "15",
    "Lines on MST (%)": "16", "Delaunay separation 1 (%)": "17a", "Delaunay separation 2 (%)": "17b",
    "Delaunay separation 3+ (%)": "17c", "Length / MST ratio": "18",
}
TIERED = {"15", "16", "17a", "17b", "17c", "18"}   # compared per voltage tier
TIER_NAMES = {"all": "whole grid", "lt200": "< 200 kV", "ge200": "≥ 200 kV"}


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _num(cell: str):
    if "Not available" in cell or "N/A" in cell:
        return None
    m = re.match(r"\s*\**\s*(-?[\d,]+(?:\.\d+)?)", cell)
    return float(m.group(1).replace(",", "")) if m else None


def read_international() -> tuple[pd.DataFrame, list[str]]:
    """Ghana, South Korea and Ukraine values, one row per (grid, metric, tier[, kV])."""
    recs, notes = [], []
    for path, labels in TOOL_READMES.items():
        cols, section, facts = None, None, {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("|") or set(line) <= set("|- "):
                continue
            c = _cells(line)
            if c[0] in ("Check", "Fact"):
                section = c[0]
                cols = [labels.get(x) for x in c[(3 if section == "Check" else 1):]]
                continue
            if section == "Fact" and c[0] in ("Buses", "Total load"):
                facts[c[0]] = [_num(x) for x in c[1:]]
            if section != "Check":
                continue
            m = re.match(r"(.*) \((<200kV|>=200kV) tier\)$", c[0])
            name, tier = (m.group(1), "lt200" if m.group(2) == "<200kV" else "ge200") if m else (c[0], "all")
            mid = TOOL_CHECKS.get(name)
            if mid is None:
                continue
            for grid, cell in zip(cols, c[3:]):
                if grid:
                    recs.append(dict(grid=grid, metric=mid, tier=tier, kv=None, value=_num(cell)))
        # analysis_tools averages load over loaded buses only; the US scripts average
        # over all buses. Recompute the US way: total load / number of buses.
        for grid, nb, tl in zip(cols, facts.get("Buses", []), facts.get("Total load", [])):
            for r_ in recs:
                if r_["grid"] == grid and r_["metric"] == "4" and nb:
                    notes.append(f"{grid} load per bus: README {r_['value']:g} MW (loaded buses only) "
                                 f"→ {tl / nb:.1f} MW (total load ÷ all buses, as the US scripts do).")
                    r_["value"] = tl / nb

    # Ukraine: hand-entered tables in validation/compare_internation_grids.md
    kvs, ukr_col = None, None
    for line in UKRAINE_MD.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|") or set(line) <= set("|- "):
            continue
        c = _cells(line)
        if c[0] == "Parameter":
            ukr_col = c.index("Ukraine") if "Ukraine" in c else None
            kvs = None if ukr_col is not None else [float(x.split()[0]) for x in c[2:]]
            continue
        mid = UKRAINE_ROWS.get(c[0])
        if mid is None:
            continue
        if ukr_col is not None:
            recs.append(dict(grid="Ukraine", metric=mid, tier="all", kv=None, value=_num(c[ukr_col])))
        elif kvs:
            for kv, cell in zip(kvs, c[2:]):
                tier = "all" if mid not in TIERED else ("lt200" if kv < 200 else "ge200")
                recs.append(dict(grid="Ukraine", metric=mid, tier=tier, kv=kv, value=_num(cell)))
    return pd.DataFrame(recs).dropna(subset=["value"]), notes


def off_by(v: float, lo: float, hi: float) -> float:
    """% away from the band, the reports' 'Off by' formula; negative = below, 0 = in band."""
    if v < lo:
        return -100 * (lo - v) / lo
    if v > hi:
        return 100 * (v - hi) / hi
    return 0.0


def international_section(d: pd.DataFrame, order: list[str]) -> list[str]:
    intl, notes = read_international()
    tier_of = lambda kv: "all" if pd.isna(kv) else ("lt200" if kv < 200 else "ge200")
    rows = []
    for mid in order:
        x_us_all = d[d.metric == mid]
        lo, hi = x_us_all.low.mode().iloc[0], x_us_all.high.mode().iloc[0]
        label = x_us_all.metric_label.iloc[0]
        for tier in ("all", "lt200", "ge200"):
            xi = intl[(intl.metric == mid) & (intl.tier == tier)]
            if xi.empty:
                continue
            # US checks to compare with: all of them, or those in the same voltage tier
            xu = x_us_all if tier == "all" else x_us_all[x_us_all.kv.map(tier_of) == tier]
            for r_ in xi.itertuples():
                rows.append(dict(
                    metric=mid, label=label, tier=tier, grid=r_.grid,
                    kv=r_.kv, value=r_.value, exp_low=lo, exp_high=hi,
                    off_band_pct=off_by(r_.value, lo, hi),
                    us_min=xu.value.min(), us_max=xu.value.max(), us_checks=len(xu),
                    vs_us=("below" if r_.value < xu.value.min()
                           else "above" if r_.value > xu.value.max() else "within"),
                ))
    t = pd.DataFrame(rows)
    t.round(3).to_csv(HERE / "range_gap_international.csv", index=False)

    def cell(y: pd.DataFrame) -> str:
        if y.empty:
            return "—"
        # Ukraine can have several kV levels in one tier: show its range and its furthest-out value
        far = y.loc[y.off_band_pct.abs().idxmax()]
        val = f"{y.value.iloc[0]:.3g}" if len(y) == 1 else f"{y.value.min():.3g}–{y.value.max():.3g}"
        off = far.off_band_pct
        txt = "in band" if off == 0 else f"{abs(off):.0f}% {'below' if off < 0 else 'above'}"
        us = " †" if (y.vs_us != "within").any() else ""
        return f"{val} ({txt}){us}"

    L = ["", "## International grids", "",
         "Ghana (validated V3 and automated), South Korea (KPG 193) and Ukraine, read from "
         "`analysis_tools/outputs/ghana_birchfield_results_README.md`, "
         "`analysis_tools/outputs/south_korea_kpg_birchfield_results_README.md` and "
         "`validation/compare_internation_grids.md`.", "",
         "- Each cell is the value and how far it is from the band, using the same \"Off by\" formula as above "
         "(*in band* = inside it). **†** marks a value outside the range the US grids recorded.",
         "- `analysis_tools` measures topology (criteria 15–18) for two voltage tiers, lines below 200 kV and "
         "at 200 kV and above, so these rows are compared with the US checks in the same tier. Ukraine gives one "
         "value per kV level (110 kV is below 200 kV; 220–750 kV are above), so its cell shows the range across "
         "those levels and the % away of the furthest one.",
         "- Transformer X (11) is one value for the whole grid for Ghana, and one per kV level for Ukraine; "
         "both are compared with all US checks.",
         "- Left out: Korea's capacity / load including its separate solar, wind and hydro files (the US scripts "
         "use only the generator table), Korea's transformer X (its model has no transformers), and Ukraine's "
         "line-reactance rows (paired values like \"93%/97%\" with no explanation).",
         "- Ukraine's values come from a hand-entered table, and how they were calculated isn't recorded."]
    L += [f"- {n}" for n in notes]
    L += ["", "### Percentage away from the band", "",
          "| # | Metric | Tier | Band | US recorded | " + " | ".join(INTL_ORDER) + " |",
          "| --- | --- | --- | --- | --- | " + " | ".join("---" for _ in INTL_ORDER) + " |"]
    keys = list(dict.fromkeys(zip(t.metric, t.tier)))
    for mid, tier in keys:
        y = t[(t.metric == mid) & (t.tier == tier)]
        f0 = y.iloc[0]
        L.append(f"| {mid} | {f0.label} | {TIER_NAMES[tier]} | {f0.exp_low:.3g} – {f0.exp_high:.3g} | "
                 f"{f0.us_min:.3g} – {f0.us_max:.3g} | " + " | ".join(cell(y[y.grid == g_]) for g_ in INTL_ORDER) + " |")

    # Recorded range with and without the international grids
    L += ["", "### Recorded range with the international grids added", "",
          "How the recorded range (min → max) and its distance from the band change when the international "
          "values are added to the US checks.", "",
          "| # | Metric | Tier | Band | US only | US + international | Below band (US → with intl) | Above band (US → with intl) |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    pct_lo = lambda v, lo: max(0.0, 100 * (lo - v) / lo)
    pct_hi = lambda v, hi: max(0.0, 100 * (v - hi) / hi)
    for mid, tier in keys:
        y = t[(t.metric == mid) & (t.tier == tier)]
        f0 = y.iloc[0]
        a_lo, a_hi = min(f0.us_min, y.value.min()), max(f0.us_max, y.value.max())
        L.append(f"| {mid} | {f0.label} | {TIER_NAMES[tier]} | {f0.exp_low:.3g} – {f0.exp_high:.3g} | "
                 f"{f0.us_min:.3g} → {f0.us_max:.3g} | {a_lo:.3g} → {a_hi:.3g} | "
                 f"{pct_lo(f0.us_min, f0.exp_low):.1f}% → {pct_lo(a_lo, f0.exp_low):.1f}% | "
                 f"{pct_hi(f0.us_max, f0.exp_high):.1f}% → {pct_hi(a_hi, f0.exp_high):.1f}% |")

    # Summary
    per = t.groupby(["grid", "metric", "tier"]).agg(off=("off_band_pct", lambda s: s.abs().max()),
                                                     out_us=("vs_us", lambda s: (s != "within").any()))
    L += ["", "### Summary", ""]
    for g_ in INTL_ORDER:
        if g_ not in per.index.get_level_values(0):
            continue
        p = per.loc[g_]
        L.append(f"- **{g_}**: {int((p.off == 0).sum())} of {len(p)} inside the band; "
                 f"{int(p.out_us.sum())} of {len(p)} outside the range the US grids recorded.")
    all_out = [f"{m} {t[t.metric == m].label.iloc[0]}" + ("" if tr == "all" else f" ({TIER_NAMES[tr]})")
               for (m, tr) in keys
               if per.xs((m, tr), level=("metric", "tier")).out_us.all()]
    if all_out:
        L.append("- Every international grid is outside the US range on: " + "; ".join(all_out) + ".")
    far = t.loc[t.off_band_pct.abs().nlargest(5).index]
    L.append("- Furthest from the band: " + "; ".join(
        f"{r_.grid} {r_.metric} {r_.label}{'' if r_.tier == 'all' else ' (' + TIER_NAMES[r_.tier] + ')'} "
        f"= {r_.value:.3g}, {abs(r_.off_band_pct):.0f}% {'below' if r_.off_band_pct < 0 else 'above'}"
        for r_ in far.itertuples()) + ".")
    return L


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--exclude", nargs="*", default=["Hawaii"], help="grid names to leave out")
    args = ap.parse_args()

    d = pd.read_csv(HERE / "metric_values_long.csv")
    d = d[~d.grid.isin(args.exclude) & d.value.notna() & d.low.notna()].copy()
    d.loc[d.high == math.inf, "high"] = 100.0          # '>= x%' targets
    order = list(dict.fromkeys(d.metric))               # keep report order

    rows = []
    for mid in order:
        x = d[d.metric == mid]
        exp_lo, exp_hi = x.low.mode().iloc[0], x.high.mode().iloc[0]
        imin, imax = x.value.idxmin(), x.value.idxmax()
        rec_lo, rec_hi = x.value[imin], x.value[imax]
        where = lambda i: x.grid[i] + (f" @ {x.kv[i]:g} kV" if pd.notna(x.kv[i]) else "")
        width = exp_hi - exp_lo
        overlap = max(0.0, min(rec_hi, exp_hi) - max(rec_lo, exp_lo))
        rec_w = rec_hi - rec_lo
        low_gap, high_gap = rec_lo - exp_lo, rec_hi - exp_hi
        shift = (rec_lo + rec_hi) / 2 - (exp_lo + exp_hi) / 2
        rows.append({
            "metric": mid, "label": x.metric_label.iloc[0],
            "grids": x.grid.nunique(), "checks": len(x),
            "exp_low": exp_lo, "exp_high": exp_hi,
            "rec_min": rec_lo, "rec_min_at": where(imin),
            "rec_max": rec_hi, "rec_max_at": where(imax),
            "low_gap": low_gap, "high_gap": high_gap, "shift": shift,
            # Same convention as the reports' "Off by": distance / band edge * 100
            "min_vs_low_edge_pct": 100 * low_gap / exp_lo,
            "max_vs_high_edge_pct": 100 * high_gap / exp_hi,
            "below_band_pct": max(0.0, 100 * (exp_lo - rec_lo) / exp_lo),
            "above_band_pct": max(0.0, 100 * (rec_hi - exp_hi) / exp_hi),
            "overlap_pct_of_expected": 100 * overlap / width,
            "outside_pct_of_recorded": 100 * (rec_w - overlap) / rec_w if rec_w else 0.0,
            "n_below": int((x.value < exp_lo).sum()), "n_above": int((x.value > exp_hi).sum()),
        })
    r = pd.DataFrame(rows)
    r.round(3).to_csv(HERE / "range_gap.csv", index=False)

    f = lambda v: f"{v:+.2f}" if abs(v) < 10 else f"{v:+.1f}"
    g = lambda v: f"{v:.2f}" if abs(v) < 10 else f"{v:.1f}"
    excl = ", ".join(args.exclude) if args.exclude else "none"
    L = ["# Expected range vs recorded range", "",
         f"*Generated by `range_gap.py` from `metric_values_long.csv`. Grids excluded: **{excl}**.*", "",
         "- **Recorded range** = lowest to highest value measured across the included grids "
         "(criteria 11–18: every grid × kV check).",
         "- **Low gap** = recorded min − expected low. Negative means the grids go *below* the band by that much; "
         "positive means no grid comes near the bottom of the band.",
         "- **High gap** = recorded max − expected high. Positive means the grids go *above* the band; "
         "negative means no grid reaches the top of the band.",
         "- **Shift** = recorded midpoint − expected midpoint.",
         "- **% away from the band** uses the same formula as the reports' \"Off by\" lines: "
         "(value − band edge) / band edge × 100. Below the band it is measured from the low edge, above it from the high edge. "
         "One-sided targets (≥ x%) use 100% as the top of the band.",
         "- **Coverage** = how much of the expected band the recorded range covers. "
         "**Outside** = how much of the recorded range lies outside the band.",
         "- Criterion 12 is left out: the reports give it only Met/Not Met.", "",
         "## In the metrics' own units", "",
         "| # | Metric | Expected | Recorded (min → max) | Low gap | High gap | Shift |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for x in r.itertuples():
        L.append(f"| {x.metric} | {x.label} | {g(x.exp_low)} – {g(x.exp_high)} | "
                 f"{g(x.rec_min)} ({x.rec_min_at}) → {g(x.rec_max)} ({x.rec_max_at}) | "
                 f"{f(x.low_gap)} | {f(x.high_gap)} | {f(x.shift)} |")
    L += ["", "## Percentage away from the band", "",
          "\"Below band\" and \"Above band\" are how far the lowest and highest recorded values fall outside the band "
          "(0% = that end of the recorded range is inside the band). The two signed columns also show how far "
          "*inside* the band an end stops, as a negative or positive percentage of that edge.", "",
          "| # | Metric | Expected | Below band | Above band | Recorded min vs low edge | Recorded max vs high edge | Checks below / above |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for x in r.itertuples():
        L.append(f"| {x.metric} | {x.label} | {g(x.exp_low)} – {g(x.exp_high)} | "
                 f"{x.below_band_pct:.1f}% | {x.above_band_pct:.1f}% | "
                 f"{x.min_vs_low_edge_pct:+.1f}% | {x.max_vs_high_edge_pct:+.1f}% | "
                 f"{x.n_below} / {x.n_above} of {x.checks} |")

    # Short ranked summary
    r["worst"] = r[["below_band_pct", "above_band_pct"]].max(axis=1)
    L += ["", "## Furthest away from the band", "",
          "The single recorded value furthest outside the expected band for each metric, "
          "as a % of the band edge it crosses.", ""]
    for x in r.sort_values("worst", ascending=False).itertuples():
        if x.worst <= 0:
            continue
        if x.above_band_pct >= x.below_band_pct:
            L.append(f"- **{x.metric} {x.label}**: {x.above_band_pct:.1f}% above the upper edge "
                     f"({g(x.rec_max)} vs {g(x.exp_high)}, {x.rec_max_at}).")
        else:
            L.append(f"- **{x.metric} {x.label}**: {x.below_band_pct:.1f}% below the lower edge "
                     f"({g(x.rec_min)} vs {g(x.exp_low)}, {x.rec_min_at}).")
    inside = r[r.worst <= 0]
    if not inside.empty:
        L += ["", "Recorded range entirely inside the band: "
              + ", ".join(f"{m} {l}" for m, l in zip(inside.metric, inside.label)) + "."]

    L += international_section(d, order)

    (HERE / "range_gap.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote {HERE / 'range_gap.md'} and range_gap.csv ({len(r)} metrics, excluded: {excl})")


if __name__ == "__main__":
    main()
