"""
Metric-by-metric comparison of the TAMU / Birchfield synthetic grids.

What this script does
---------------------
Every grid folder in ``TAMU_Birchfield_Grids/`` already has a
``validation_output_<grid>.md`` report, written by that grid's
``validation_automation_<grid>.py``. Each report holds the measured value of
the 18 validation criteria from Birchfield et al. (2017), "A Metric-Based
Validation Process to Assess the Realism of Synthetic Power Grids". Criteria
11-18 are measured at each line kV level.

The validation scripts take a long time to run on the big cases (the Eastern
.aux file alone is ~100 MB). Their numbers are already saved in the reports,
so this script does not run them again. It only reads data that is already in
the repository:

1. ``validation_output_<grid>.md``: the measured value, the expected range and
   the Met / Not Met / Not Applicable result for every metric (and, for
   criteria 11-18, every kV level).
2. ``<Region>_Buses.csv``, ``<Region>_Substations.csv`` and
   ``<Region>_Generators.csv``: used only for a short size profile of each
   grid (counts, total load, generator capacity, highest bus kV).
3. ``validation_automation_<grid>.py``: only the ``voltageLevels = [...]``
   line is read, to list which kV levels each grid was checked at.

With the values loaded, it goes through one metric at a time and works out
what the grids have in common and where they differ:

* how many grids (or grid x kV checks) are below, inside or above the expected
  range;
* whether every miss goes the same way (all too low or all too high), which
  points to a shared bias in how the grids were made;
* how spread out the values are compared with the width of the target band;
* which grids are at the extremes;
* for criteria checked by kV, how each kV level does across the grids;
* for criteria 1-10, whether the value tends to rise or fall with grid size
  (Spearman rank correlation with bus count; descriptive only, n = 12).

Outputs (written next to this script)
-------------------------------------
* ``metric_by_metric_usa.md``: the report.
* ``metric_values_long.csv``: one row per (grid, metric, kV) with value,
  range, where the value falls and the report's status.

Run it from anywhere:

    python "metric by metric usa/metric_by_metric_usa.py"

California is not included: it is not in ``TAMU_Birchfield_Grids/`` and comes
from a different research group.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
GRIDS_DIR = REPO / "TAMU_Birchfield_Grids"

# folder name -> (display name, CSV file prefix)
GRIDS = {
    "eastern": ("Eastern", "Eastern"),
    "eastwest": ("EastWest", "EastWest"),
    "florida": ("Florida", "Florida"),
    "hawaii": ("Hawaii", "Hawaii"),
    "illinois": ("Illinois", "Illinois"),
    "memphis": ("Memphis", "Memphis"),
    "midwest": ("Midwest", "Midwest"),
    "northeastern": ("Northeastern", "Northeastern"),
    "southcarolina": ("South Carolina", "SouthCarolina"),
    "syntheticUSA": ("Synthetic USA", "SyntheticUSA"),
    "texas": ("Texas", "Texas"),
    "western": ("Western", "Western"),
}

NUM = r"(-?\d+(?:\.\d+)?(?:[eE]-?\d+)?)"
KV = r"(\d+(?:\.\d+)?) kV"

# One entry per measured quantity in the reports.
#   id         : short metric id (criteria with two or three values get a, b, c)
#   crit       : criterion number (1-18)
#   label      : what the number is
#   unit       : "%" or "" or " MW"
#   regex      : how the value line looks in the report (group "kv" if by kV)
#   neighbor   : for criterion 17, which Delaunay neighbor the status line names
METRICS = [
    dict(id="1", crit=1, label="Buses per substation", unit="",
         regex=rf"Average number of buses per substation: {NUM}"),
    dict(id="2a", crit=2, label="Substations with a bus below 200 kV", unit="%",
         regex=rf"Percentage of substations with at least one bus below 200 kV: {NUM}%"),
    dict(id="2b", crit=2, label="Substations with a bus at or above 201 kV", unit="%",
         regex=rf"Percentage of substations with at least one bus at or above 201 kV: {NUM}%"),
    dict(id="3", crit=3, label="Substations with load", unit="%",
         regex=rf"Percentage of substations with load greater than 0 MW: {NUM}%"),
    dict(id="4", crit=4, label="Load per bus", unit=" MW",
         regex=rf"Average load per bus: {NUM} MW"),
    dict(id="5", crit=5, label="Generator capacity / load", unit="",
         regex=rf"Ratio of total generation capacity to total load: {NUM}"),
    dict(id="6", crit=6, label="Substations with generators", unit="%",
         regex=rf"Percentage of substations with at least one generator: {NUM}%"),
    dict(id="7a", crit=7, label="Generators 25-200 MW", unit="%",
         regex=rf"Percentage of generators with maximum capacity between 25 and 200 MW: {NUM}%"),
    dict(id="7b", crit=7, label="Generators > 200 MW", unit="%",
         regex=rf"Percentage of generators with maximum capacity greater than 200 MW: {NUM}%"),
    dict(id="8", crit=8, label="Committed generators", unit="%",
         regex=rf"Percentage of committed generators: {NUM}%"),
    dict(id="9", crit=9, label="Dispatched generators", unit="%",
         regex=rf"Percentage of dispatched generators: {NUM}%"),
    dict(id="10", crit=10, label="Generators with Q/P in range", unit="%",
         regex=rf"Percentage of generators with PQ ratio between .*: {NUM}%"),
    dict(id="11", crit=11, label="Transformers with X in range", unit="%",
         regex=rf"Percentage of transformers at {KV} with per unit X between .*: {NUM}%"),
    dict(id="12", crit=12, label="Transformer MVA and X/R (status only)", unit="",
         regex=None),
    dict(id="13", crit=13, label="Lines with X per km in range", unit="%",
         regex=rf"Percentage of lines at {KV} with p\.u\. reactance per km .*: {NUM}%"),
    dict(id="14a", crit=14, label="Lines with X/R in range", unit="%",
         regex=rf"Percentage of lines at {KV} with X/R ratio .*: {NUM}%"),
    dict(id="14b", crit=14, label="Lines with MVA limit in range", unit="%",
         regex=rf"Percentage of lines at {KV} with MVA limit .*: {NUM}%"),
    dict(id="15", crit=15, label="Lines per substation", unit="",
         regex=rf"Lines per substation at {KV}: {NUM}"),
    dict(id="16", crit=16, label="Lines on the MST", unit="%",
         regex=rf"Percentage of lines at {KV} on the minimum spanning tree: {NUM}%"),
    dict(id="17a", crit=17, label="Lines to 1st Delaunay neighbors", unit="%", neighbor="1st",
         regex=rf"Percentage of lines at {KV} connecting 1st Delaunay neighbors: {NUM}%"),
    dict(id="17b", crit=17, label="Lines to 2nd Delaunay neighbors", unit="%", neighbor="2nd",
         regex=rf"Percentage of lines at {KV} connecting 2nd Delaunay neighbors: {NUM}%"),
    dict(id="17c", crit=17, label="Lines to 3rd+ Delaunay neighbors", unit="%", neighbor="3rd",
         regex=rf"Percentage of lines at {KV} connecting 3rd Delaunay neighbors: {NUM}%"),
    dict(id="18", crit=18, label="Line length / MST length", unit="",
         regex=rf"Line length to MST length ratio at {KV}: {NUM}"),
]
METRIC_BY_ID = {m["id"]: m for m in METRICS}
for m in METRICS:
    m["pattern"] = re.compile(m["regex"]) if m["regex"] else None

CRITERION_NAMES = {
    1: "Buses per substation", 2: "Bus nominal kV mix", 3: "Substations with load",
    4: "Load per bus", 5: "Generator capacity vs load", 6: "Substations with generators",
    7: "Generator capacities", 8: "Committed generators", 9: "Dispatched generators",
    10: "Generator Q/P ratio", 11: "Transformer X", 12: "Transformer MVA and X/R",
    13: "Line reactance per km", 14: "Line X/R and MVA", 15: "Lines per substation",
    16: "Lines on the minimum spanning tree", 17: "Delaunay neighbors",
    18: "Line length vs MST length",
}

HEADER_RE = re.compile(r"^#### Validation Criteria (\d+):")
STATUS_RE = re.compile(
    r"^Validation Criteria (\d+)"
    r"(?: \((1st|2nd|3rd) neighbor\))?"
    r"(?: at (\d+(?:\.\d+)?) kV)?"
    r": \*\*(Met|Not Met|Not Applicable)\*\*(.*)$"
)
# Lines that carry no information beyond what is parsed elsewhere.
SKIP_RE = re.compile(r"^(Off by|Expected range|\[7\] text range|$)")


# ---------------------------------------------------------------------------
# 1. Parse the validation reports
# ---------------------------------------------------------------------------

def parse_ranges(text: str) -> list[tuple[float, float]]:
    """Pull the target ranges out of an 'Expected range:' line, in order.

    Handles 'a - b', 'a% - b%', 'a MW - b MW', '>= a%' and
    'between a% and b%'. Labels such as '25-200 MW' (criterion 7) name a
    generator size band, not a target, so they are removed first.
    """
    body = text.split(":", 1)[1]
    body = re.sub(r"\b\d+-\d+ MW\b", "", body)       # '25-200 MW' is a label
    body = re.sub(r"\(\[7\] Table \d+\)", "", body)  # source note
    found = []
    for m in re.finditer(rf">=\s*{NUM}", body):
        found.append((m.start(), float(m.group(1)), math.inf))
    for m in re.finditer(rf"between {NUM}%? and {NUM}%?", body):
        found.append((m.start(), float(m.group(1)), float(m.group(2))))
    for m in re.finditer(rf"{NUM}\s*(?:%|MW)?\s+-\s+{NUM}", body):
        found.append((m.start(), float(m.group(1)), float(m.group(2))))
    return [(lo, hi) for _, lo, hi in sorted(found)]


def parse_report(path: Path, grid: str) -> tuple[list[dict], dict[int, list[str]]]:
    """Return (records, notes) for one validation_output_<grid>.md."""
    records: list[dict] = []
    notes: dict[int, list[str]] = {}
    pending: list[dict] = []     # value records still waiting for range/status
    crit = None
    range_first: tuple[float, float] | None = None  # criterion 16 prints its range before its values

    def new_record(metric_id, kv, value):
        rec = dict(grid=grid, metric=metric_id, criterion=METRIC_BY_ID[metric_id]["crit"],
                   kv=kv, value=value, low=None, high=None, status=None)
        records.append(rec)
        return rec

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("## Summary"):
            break

        m = HEADER_RE.match(line)
        if m:
            crit, pending, range_first = int(m.group(1)), [], None
            continue
        if crit is None:
            continue

        # Value line?
        matched = False
        for met in METRICS:
            if met["crit"] != crit or met["pattern"] is None:
                continue
            vm = met["pattern"].match(line)
            if vm:
                groups = vm.groups()
                kv = float(groups[0]) if len(groups) == 2 else None
                rec = new_record(met["id"], kv, float(groups[-1]))
                if range_first:
                    rec["low"], rec["high"] = range_first
                pending.append(rec)
                matched = True
                break
        if matched:
            continue

        # Expected range line?
        if line.startswith("Expected range:"):
            ranges = parse_ranges(line)
            targets = [r for r in pending if r["low"] is None]
            if not ranges:
                continue
            if not targets:
                range_first = ranges[0]
            elif len(ranges) == len(targets):
                for rec, (lo, hi) in zip(targets, ranges):
                    rec["low"], rec["high"] = lo, hi
            else:
                for rec in targets:
                    rec["low"], rec["high"] = ranges[0]
            continue

        # Status line?
        sm = STATUS_RE.match(line)
        if sm:
            c = int(sm.group(1))
            neighbor = sm.group(2)
            kv = float(sm.group(3)) if sm.group(3) else None
            status = sm.group(4)
            hits = [r for r in pending
                    if r["criterion"] == c
                    and (kv is None or r["kv"] == kv)
                    and (neighbor is None or METRIC_BY_ID[r["metric"]].get("neighbor") == neighbor)]
            if not hits:
                # A status with no value: criterion 12 always, or Not Applicable.
                ids = [m_["id"] for m_ in METRICS if m_["crit"] == c
                       and (neighbor is None or m_.get("neighbor") == neighbor)]
                hits = [new_record(i, kv, None) for i in ids]
            for r in hits:
                r["status"] = status
                if r in pending:
                    pending.remove(r)
            if status == "Not Applicable" and sm.group(5).strip():
                notes.setdefault(c, []).append(
                    f"{f'{kv:g} kV: ' if kv else ''}{sm.group(5).strip().strip('()')}")
            continue

        if SKIP_RE.match(line):
            continue
        # Anything else is an explanatory note from the validation script.
        notes.setdefault(crit, []).append(line)

    return records, notes


# ---------------------------------------------------------------------------
# 2. Grid size profile from the PowerWorld CSV exports
# ---------------------------------------------------------------------------

def _pick(df: pd.DataFrame, names: list[str]) -> pd.Series | None:
    for n in names:
        if n in df.columns:
            return pd.to_numeric(df[n], errors="coerce")
    return None


def grid_profile(folder: str, prefix: str) -> dict:
    d = GRIDS_DIR / folder
    read = lambda p: pd.read_csv(p, skiprows=1, low_memory=False)  # PowerWorld title row
    buses = read(d / f"{prefix}_Buses.csv")
    subs = read(d / f"{prefix}_Substations.csv")
    gens = read(d / f"{prefix}_Generators.csv")

    nomkv = _pick(buses, ["NomkV", "Nom kV"])
    load = _pick(buses, ["LoadMW", "FNB_LoadMW", "Load MW"])
    mwmax = _pick(gens, ["MWMax"])

    script = d / f"validation_automation_{folder}.py"
    levels = ""
    m = re.search(r"voltageLevels\s*=\s*\[([^\]]*)\]", script.read_text(encoding="utf-8"))
    if m:
        levels = ", ".join(x.strip() for x in m.group(1).split(","))

    return {
        "Buses": len(buses),
        "Substations": len(subs),
        "Generators": len(gens),
        "Total load (MW)": float(load.sum()) if load is not None else math.nan,
        "Gen capacity (MW)": float(mwmax.sum()) if mwmax is not None else math.nan,
        "Highest bus kV": float(nomkv.max()) if nomkv is not None else math.nan,
        "Line kV levels checked": levels,
    }


# ---------------------------------------------------------------------------
# 3. Metric-by-metric analysis
# ---------------------------------------------------------------------------

def position(value, low, high) -> str | None:
    if value is None or low is None or (isinstance(value, float) and math.isnan(value)):
        return None
    if value < low:
        return "below"
    if value > high:
        return "above"
    return "in range"


def fmt_val(v, unit) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    if unit == "%":
        return f"{v:.1f}%"
    if unit == " MW":
        return f"{v:.1f} MW"
    return f"{v:.2f}"


def fmt_range(lo, hi, unit) -> str:
    if lo is None:
        return "—"
    u = unit.strip()
    sep = "" if u == "%" else " "
    if hi == math.inf:
        return f"≥ {lo:g}{sep}{u}".strip()
    return f"{lo:g}–{hi:g}{sep}{u}".strip()


MARK = {"in range": "✓", "below": "↓", "above": "↑", None: ""}


def where(row) -> str:
    return f"{row.grid} @ {row.kv:g} kV" if pd.notna(row.kv) else row.grid


def describe_metric(df: pd.DataFrame, met: dict, by_kv: bool, size_rank: pd.Series) -> tuple[list, list]:
    """Return ('in common' bullets, 'differs' bullets) for one metric."""
    common, differ = [], []
    unit = met["unit"]
    v = df.dropna(subset=["value"])
    obs = "grid × kV checks" if by_kv else "grids"

    if met["id"] == "12":  # status-only criterion
        s = df[df.status.isin(["Met", "Not Met"])]
        n, n_met = len(s), int((s.status == "Met").sum())
        if n == 0:
            return common, differ
        if n_met == 0:
            common.append(f"No grid × kV check passes ({n} checks).")
        elif n_met == n:
            common.append(f"All {n} grid × kV checks pass.")
        else:
            differ.append(f"{n_met} of {n} grid × kV checks pass.")
        full = s.groupby("grid").status.apply(lambda x: (x == "Met").all())
        none = s.groupby("grid").status.apply(lambda x: (x == "Not Met").all())
        if full.any():
            differ.append("Pass at every kV level: " + ", ".join(full[full].index) + ".")
        if none.any():
            common.append("Fail at every kV level: " + ", ".join(none[none].index) + ".")
        return common, differ

    if v.empty:
        return common, differ

    n = len(v)
    n_in = int((v.pos == "in range").sum())
    n_lo = int((v.pos == "below").sum())
    n_hi = int((v.pos == "above").sum())
    lo, hi = v.low.mode().iloc[0], v.high.mode().iloc[0]
    rng = fmt_range(lo, hi, unit)

    # --- Pass/miss pattern
    if n_in == n:
        common.append(f"All {n} {obs} are inside the expected range ({rng}).")
    elif n_in == 0:
        common.append(f"None of the {n} {obs} is inside the expected range ({rng}).")
    else:
        differ.append(f"{n_in} of {n} {obs} are inside the expected range ({rng}); {n - n_in} are not.")

    misses = n - n_in
    if misses:
        if n_lo == misses:
            common.append(f"Every miss is **too low**: all {misses} out-of-range values are below {lo:g}{unit.strip()}.")
        elif n_hi == misses:
            common.append(f"Every miss is **too high**: all {misses} out-of-range values are above {hi:g}{unit.strip()}.")
        else:
            differ.append(f"Misses go both ways: {n_lo} below the range, {n_hi} above it.")

    # --- Spread
    vmin, vmax = v.value.min(), v.value.max()
    rmin, rmax = v.loc[v.value.idxmin()], v.loc[v.value.idxmax()]
    spread = vmax - vmin
    med = v.value.median()
    spread_txt = (f"Values run from {fmt_val(vmin, unit)} ({where(rmin)}) to "
                  f"{fmt_val(vmax, unit)} ({where(rmax)}), median {fmt_val(med, unit)}.")
    if hi != math.inf and hi > lo:
        band = hi - lo
        if spread <= 0.5 * band:
            common.append(spread_txt + f" That spread is less than half the width of the target band, so the grids are tightly clustered.")
        elif spread > 2 * band:
            differ.append(spread_txt + f" That spread is more than twice the width of the target band ({band:g}), so the grids are very different here.")
        else:
            differ.append(spread_txt)
    else:
        mean = v.value.mean()
        cv = v.value.std(ddof=0) / mean if mean else math.nan
        if cv < 0.15:
            common.append(spread_txt + f" Variation is small (CV {cv:.2f}).")
        else:
            differ.append(spread_txt + f" Variation is {'large' if cv > 0.5 else 'moderate'} (CV {cv:.2f}).")

    # --- Grid lists
    if not by_kv:
        for lab, key in (("Inside the range", "in range"), ("Below", "below"), ("Above", "above")):
            g = v[v.pos == key].grid.tolist()
            if g and len(g) < n:
                (common if key == "in range" else differ).append(f"{lab}: {', '.join(g)}.")
        # Relationship with grid size (descriptive)
        s = v.set_index("grid").value
        r = s.rank().corr(size_rank.reindex(s.index).rank()) if len(s) >= 5 else math.nan
        if pd.notna(r) and abs(r) >= 0.6:
            trend = "rises" if r > 0 else "falls"
            differ.append(f"The value {trend} with grid size (Spearman ρ = {r:.2f} against bus count).")
    else:
        # Per-grid consistency across kV levels
        g = v.groupby("grid").pos
        all_in = [k for k, x in g if (x == "in range").all()]
        all_out = [k for k, x in g if (x != "in range").all()]
        if all_in and len(all_in) < v.grid.nunique():
            differ.append("In range at every kV level: " + ", ".join(all_in) + ".")
        if all_out and len(all_out) < v.grid.nunique():
            differ.append("Out of range at every kV level: " + ", ".join(all_out) + ".")
        # Per-kV level across grids (levels seen in >= 3 grids)
        good, bad = [], []
        for kv, x in v.groupby("kv"):
            if x.grid.nunique() < 3:
                continue
            share = (x.pos == "in range").mean()
            txt = f"{kv:g} kV ({int((x.pos == 'in range').sum())}/{len(x)})"
            if share == 1:
                good.append(txt)
            elif share == 0:
                bad.append(txt)
        if good:
            common.append("kV levels where every grid is in range: " + ", ".join(good) + ".")
        if bad:
            common.append("kV levels where no grid is in range: " + ", ".join(bad) + ".")
    return common, differ


# ---------------------------------------------------------------------------
# 4. Report writing
# ---------------------------------------------------------------------------

def md_table(header: list[str], rows: list[list[str]]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def main() -> None:
    # Load everything
    all_records, all_notes, profiles = [], {}, {}
    for folder, (name, prefix) in GRIDS.items():
        report = GRIDS_DIR / folder / f"validation_output_{folder}.md"
        recs, notes = parse_report(report, name)
        all_records += recs
        all_notes[name] = notes
        profiles[name] = grid_profile(folder, prefix)
        print(f"{name:15s} {len(recs):4d} measurements parsed")

    df = pd.DataFrame(all_records)
    df["pos"] = [position(v, lo, hi) for v, lo, hi in zip(df.value, df.low, df.high)]
    # Some validation scripts round before comparing (criterion 3 uses
    # round(share, 2) <= 0.90, so 90.28% counts as Met). For metrics where the
    # report's Met/Not Met is about this one number, follow the report.
    single = df.metric.map(lambda i: sum(m["crit"] == METRIC_BY_ID[i]["crit"] for m in METRICS) == 1
                           or i.startswith("17"))
    flip = single & df.value.notna() & (df.status == "Met") & (df.pos != "in range")
    borderline = [f"{r.grid} {METRIC_BY_ID[r.metric]['label'].lower()} = {fmt_val(r.value, METRIC_BY_ID[r.metric]['unit'])}"
                  + (f" at {r.kv:g} kV" if pd.notna(r.kv) else "")
                  for r in df[flip].itertuples()]
    df.loc[flip, "pos"] = "in range"
    grid_order = [n for n, _ in GRIDS.values()]
    prof = pd.DataFrame(profiles).T.loc[grid_order]
    size_rank = prof["Buses"].astype(float)

    # Long CSV
    out_csv = df.rename(columns={"pos": "position_vs_range"}).copy()
    out_csv.insert(2, "metric_label", out_csv.metric.map(lambda i: METRIC_BY_ID[i]["label"]))
    out_csv.to_csv(HERE / "metric_values_long.csv", index=False)

    L: list[str] = []
    L += ["# Metric-by-metric comparison of the TAMU / Birchfield synthetic grids", ""]
    L += ["*Generated by `metric_by_metric_usa.py`. Do not edit by hand; rerun the script instead.*", ""]
    L += ["## How this was built", "",
          "- **Measured values** come from each grid's existing `TAMU_Birchfield_Grids/<grid>/validation_output_<grid>.md`. "
          "The validation scripts are not run again, so these are the numbers already in the repository.",
          "- **Expected ranges** are read from the same reports (not from the README), so each value is compared "
          "against the range the validation script actually used.",
          "- **Grid profile** numbers come from the `<Region>_Buses/Substations/Generators.csv` PowerWorld exports. "
          "Load is the sum of the bus LoadMW column; capacity is the sum of generator MWMax.",
          "- Each value is labelled **✓ in range**, **↓ below** or **↑ above** the expected range. For criteria 2, 7, 14 "
          "and 17 the report gives one Met/Not Met for several numbers, so each number is checked against its own sub-range here.",
          "- Criteria 11–18 are measured per line kV level, so they are compared both across grids and across kV levels.",
          "- \"Tightly clustered\" means the spread between the lowest and highest grid is less than half the target band. "
          "For one-sided targets (≥ x%) the coefficient of variation (CV) is used instead.",
          "- Size trends use Spearman rank correlation against bus count (only shown when |ρ| ≥ 0.6). "
          "With 12 grids these are descriptive, not statistically strong.",
          "- California is left out: it is not a TAMU grid and is not in `TAMU_Birchfield_Grids/`."]
    if borderline:
        L += ["- Borderline values that the validation scripts round into the range, so they are counted "
              "as in range here as well: " + "; ".join(borderline) + "."]
    L += [""]

    # Grid profile
    L += ["## The grids", ""]
    rows = []
    for g, r in prof.iterrows():
        rows.append([g, f"{int(r['Buses']):,}", f"{int(r['Substations']):,}", f"{int(r['Generators']):,}",
                     f"{r['Total load (MW)']:,.0f}", f"{r['Gen capacity (MW)']:,.0f}",
                     f"{r['Highest bus kV']:g}", r["Line kV levels checked"]])
    L += md_table(["Grid", "Buses", "Substations", "Generators", "Load (MW)", "Gen capacity (MW)",
                   "Highest bus kV", "Line kV levels checked"], rows)
    L += [""]

    # Analysis per metric
    overview, sections = [], []
    big = {"all": [], "low": [], "high": [], "both": []}
    for crit in range(1, 19):
        sec = [f"## Criterion {crit}: {CRITERION_NAMES[crit]}", ""]
        for met in [m for m in METRICS if m["crit"] == crit]:
            d = df[df.metric == met["id"]]
            by_kv = d.kv.notna().any()
            common, differ = describe_metric(d, met, by_kv, size_rank)
            unit = met["unit"]
            if len([m for m in METRICS if m["crit"] == crit]) > 1:
                sec += [f"### {met['id']}. {met['label']}", ""]

            if met["id"] == "12":
                kvs = sorted(d.kv.dropna().unique())
                rows = []
                for g in grid_order:
                    gd = d[d.grid == g]
                    if gd.empty:
                        rows.append([g] + ["—"] * len(kvs))
                        continue
                    cells = []
                    for kv in kvs:
                        x = gd[gd.kv == kv]
                        cells.append("" if x.empty else {"Met": "Met", "Not Met": "Not Met",
                                                          "Not Applicable": "N/A"}.get(x.status.iloc[0], ""))
                    rows.append([g] + cells)
                sec += md_table(["Grid"] + [f"{k:g} kV" for k in kvs], rows)
            elif not by_kv:
                rows = []
                for g in grid_order:
                    x = d[d.grid == g]
                    if x.empty or x.value.isna().all():
                        rows.append([g, "—", "", x.status.iloc[0] if not x.empty and x.status.iloc[0] else "not evaluated"])
                        continue
                    r = x.iloc[0]
                    rows.append([g, fmt_val(r.value, unit), f"{MARK[r.pos]} {r.pos}", r.status or ""])
                rng = d.dropna(subset=["low"])
                rtxt = fmt_range(rng.low.mode().iloc[0], rng.high.mode().iloc[0], unit) if not rng.empty else "—"
                sec += [f"Expected range: **{rtxt}**", ""]
                sec += md_table(["Grid", "Value", "vs range", "Report status"], rows)
            else:
                kvs = sorted(d.kv.dropna().unique())
                rows = []
                for g in grid_order:
                    gd = d[d.grid == g]
                    if gd.empty:
                        rows.append([g] + ["not evaluated"] + [""] * (len(kvs) - 1))
                        continue
                    cells = []
                    for kv in kvs:
                        x = gd[gd.kv == kv]
                        if x.empty:
                            cells.append("")
                        elif x.value.isna().all():
                            cells.append("N/A" if x.status.iloc[0] == "Not Applicable" else "—")
                        else:
                            r = x.iloc[0]
                            cells.append(f"{fmt_val(r.value, unit)} {MARK[r.pos]}")
                    if gd.kv.isna().all():  # e.g. Hawaii criterion 15/18 N/A for whole grid
                        cells = ["N/A (whole grid)"] + [""] * (len(kvs) - 1)
                    rows.append([g] + cells)
                rng = d.dropna(subset=["low"])
                rtxt = fmt_range(rng.low.mode().iloc[0], rng.high.mode().iloc[0], unit) if not rng.empty else "—"
                sec += [f"Expected range: **{rtxt}** (✓ in range, ↓ below, ↑ above, blank = kV level not in that grid)", ""]
                sec += md_table(["Grid"] + [f"{k:g} kV" for k in kvs], rows)
            sec += [""]
            sec += ["**What the grids have in common**", ""]
            sec += [f"- {c}" for c in common] or ["- Nothing stands out as shared."]
            sec += ["", "**Where they differ**", ""]
            sec += [f"- {c}" for c in differ] or ["- Nothing stands out as different."]
            sec += [""]

            # Overview row + big-picture lists
            v = d.dropna(subset=["value"])
            if met["id"] == "12":
                s = d[d.status.isin(["Met", "Not Met"])]
                overview.append([met["id"], met["label"], s.grid.nunique(), len(s),
                                 f"{int((s.status == 'Met').sum())} Met", "", "", "—", "—", "—"])
                continue
            if v.empty:
                continue
            n, n_in = len(v), int((v.pos == "in range").sum())
            n_lo, n_hi = int((v.pos == "below").sum()), int((v.pos == "above").sum())
            overview.append([met["id"], met["label"], v.grid.nunique(), n, n_in, n_lo, n_hi,
                             fmt_val(v.value.min(), unit), fmt_val(v.value.median(), unit),
                             fmt_val(v.value.max(), unit)])
            tag = f"**{met['id']} {met['label']}** ({n_in}/{n} {'checks' if by_kv else 'grids'} in range)"
            if n_in == n:
                big["all"].append(tag)
            elif n_lo and n_hi:
                big["both"].append(f"{tag}: {n_lo} too low, {n_hi} too high")
            else:
                big["low" if n_lo else "high"].append(tag)

        # Notes from the validation scripts (why something was N/A, skipped, etc.)
        crit_notes = [(g, nt) for g in grid_order for nt in all_notes[g].get(crit, [])]
        if crit_notes:
            sec += ["<details><summary>Notes printed in the reports</summary>", ""]
            sec += [f"- {g}: {nt}" for g, nt in crit_notes]
            sec += ["", "</details>", ""]
        sections += sec

    L += ["## Big picture", "",
          "Each metric is placed in one group by how the grids miss it. When every miss goes the same way, "
          "the grids share a bias even if only some of them fail.", ""]
    for key, title in (("all", "Every grid is in range (fully shared)"),
                       ("low", "Grids that miss are all too low (shared bias)"),
                       ("high", "Grids that miss are all too high (shared bias)"),
                       ("both", "Grids miss in both directions (they differ)")):
        L += [f"### {title}", ""]
        L += [f"- {x}" for x in big[key]] or ["- None."]
        L += [""]

    # Which grids look alike on the system-wide metrics (criteria 1-10)
    sys_ids = [m["id"] for m in METRICS if m["crit"] <= 10]
    wide = (df[df.metric.isin(sys_ids)].pivot_table(index="grid", columns="metric", values="value")
            .reindex(index=grid_order, columns=sys_ids))
    z = (wide - wide.mean()) / wide.std(ddof=0)
    dist = pd.DataFrame({a: {b: float(((z.loc[a] - z.loc[b]) ** 2).mean() ** 0.5) for b in grid_order}
                         for a in grid_order})
    L += ["## Which grids look alike (criteria 1–10)", "",
          f"Each of the {len(sys_ids)} system-wide values is turned into a z-score across the 12 grids, then grids are "
          "compared by root-mean-square difference (0 = identical; about 1.4 = as different as two random grids).", ""]
    rows = []
    for g in grid_order:
        others = dist[g].drop(g).sort_values()
        rows.append([g, f"{others.index[0]} ({others.iloc[0]:.2f})", f"{others.index[1]} ({others.iloc[1]:.2f})",
                     f"{others.index[-1]} ({others.iloc[-1]:.2f})"])
    L += md_table(["Grid", "Most similar", "Second most similar", "Least similar"], rows)
    L += [""]

    L += ["## Overview of every metric", "",
          "\"Checks\" counts one per grid for criteria 1–10 and one per grid × kV level for criteria 11–18.", ""]
    L += md_table(["#", "Metric", "Grids", "Checks", "In range", "Below", "Above", "Min", "Median", "Max"], overview)
    L += [""] + sections

    (HERE / "metric_by_metric_usa.md").write_text("\n".join(L), encoding="utf-8")
    print(f"\nWrote {HERE / 'metric_by_metric_usa.md'}")
    print(f"Wrote {HERE / 'metric_values_long.csv'} ({len(df)} rows)")


if __name__ == "__main__":
    main()
