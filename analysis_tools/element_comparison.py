"""
Element-by-element comparison of a generated grid against a baseline grid,
for any country. The baseline is treated as the "correct answer"; no external
acceptance ranges are used (that is birchfield_metrics.py's job).

Run:    python3 element_comparison.py configs/ghana.json
Output: <output_dir>/<output_prefix>_element_comparison.md
"""
import argparse
import math
import os
from collections import Counter, defaultdict

from grid_io import load_comparison, group_substations


# Counts and totals everything worth comparing in one grid.
# In:
#   grid - a grid from grid_io.load_grid
# Out:
#   a dictionary of counts and totals: buses, substations, lines by voltage, generators by fuel,
#     load, areas, and the map extent (latitude/longitude range)
def summarize(grid):
    """Count and total everything worth comparing in one grid."""
    base_kv = grid["base_kv"]
    Pd = {b["bus_i"]: b["Pd"] for b in grid["buses"]}
    subs = group_substations(grid)
    branches = [b for b in grid["branches"] if b["status"] == 1]
    lines = [b for b in branches if not b["is_xfmr"]]
    gens = grid["gens"]

    subs_by_kv = defaultdict(set)
    for key, members in subs.items():
        for bi in members:
            subs_by_kv[base_kv[bi]].add(key)
    fuel_count, fuel_cap = Counter(), defaultdict(float)
    for g in gens:
        fuel_count[g["fuel"]] += 1
        fuel_cap[g["fuel"]] += g["Pmax"]
    extra_cap = defaultdict(float)
    for e in grid["extra_capacity"]:
        if not math.isnan(e["Pmax"]):
            extra_cap[e["fuel"]] += e["Pmax"]
    area_buses, area_load = Counter(), defaultdict(float)
    for b in grid["buses"]:
        a = grid.get("bus_area", {}).get(b["bus_i"])
        if a:
            area_buses[a] += 1
            area_load[a] += b["Pd"]
    lats, lons = list(grid["bus_lat"].values()), list(grid["bus_lon"].values())
    n_loaded = sum(1 for p in Pd.values() if p > 0)
    return {
        "n_buses": len(grid["buses"]), "n_substations": len(subs),
        "n_loaded": n_loaded, "n_zero": sum(1 for p in Pd.values() if p == 0),
        "n_negative": sum(1 for p in Pd.values() if p < 0),
        "buses_by_kv": Counter(base_kv.values()),
        "subs_by_kv": {k: len(v) for k, v in subs_by_kv.items()},
        "n_branches_total": len(grid["branches"]), "n_inservice": len(branches),
        "n_lines": len(lines), "n_xfmr": len(branches) - len(lines),
        "n_cables": sum(1 for b in lines if b["kind"] == "cable"),
        "n_lines_mixed_kv": sum(1 for b in lines if base_kv[b["f_bus"]] != base_kv[b["t_bus"]]),
        "n_dclines": len(grid["dclines"]),
        "dc_capacity": sum(d["Pmax"] for d in grid["dclines"] if not math.isnan(d["Pmax"])),
        "lines_by_kv": Counter(b["kv"] for b in lines),
        "n_gens": len(gens), "n_committed": sum(1 for g in gens if g["status"] == 1),
        "cap": sum(g["Pmax"] for g in gens), "dispatch": sum(g["Pg"] for g in gens),
        "fuel_count": fuel_count, "fuel_cap": fuel_cap, "extra_cap": extra_cap,
        "load": sum(Pd.values()),
        "area_buses": area_buses, "area_load": area_load,
        "lat": (min(lats), max(lats)) if lats else None,
        "lon": (min(lons), max(lons)) if lons else None,
    }


# Writes the difference between two values as text, e.g. '+5 (+12.0%)'.
# In:
#   base - the baseline grid's value
#   gen - the generated grid's value
# Out:
#   the difference as text
#   '' (empty) if the values are not numbers
def delta_str(base, gen):
    """(generated - baseline) as an absolute and a percent difference."""
    if not isinstance(base, (int, float)) or not isinstance(gen, (int, float)):
        return ""
    diff = gen - base
    pct = "n/a (baseline is 0)" if base == 0 else f"{100 * diff / base:+.1f}%"
    if isinstance(base, int) and isinstance(gen, int):
        return f"{'+' if diff >= 0 else ''}{diff} ({pct})"
    return f"{'+' if diff >= 0 else ''}{diff:.2f} ({pct})"


# Builds the comparison table one row at a time.
# In:
#   sb - summary of the baseline grid (from summarize)
#   sg - summary of the generated grid
# Out:
#   rows - a list of (section, what is counted, baseline value, generated value)
def build_rows(sb, sg):
    rows = []

    # Helper: adds one row to the table.
    # In:
    #   section - table section, e.g. 'Branches'
    #   label - what the row counts
    #   b - baseline value
    #   g - generated value
    # Out:
    #   nothing (appends to rows)
    def add(section, label, b, g):
        rows.append((section, label, b, g))

    add("Buses & substations", "Total buses", sb["n_buses"], sg["n_buses"])
    add("Buses & substations", "Total substations (grouped)", sb["n_substations"], sg["n_substations"])
    add("Buses & substations", "Buses with positive load", sb["n_loaded"], sg["n_loaded"])
    add("Buses & substations", "Buses with zero load", sb["n_zero"], sg["n_zero"])
    add("Buses & substations", "Buses with negative (net) load", sb["n_negative"], sg["n_negative"])

    all_kv = sorted(set(sb["buses_by_kv"]) | set(sg["buses_by_kv"]))
    for kv in all_kv:
        add("Buses by voltage level", f"Buses at {kv:g} kV", sb["buses_by_kv"].get(kv, 0), sg["buses_by_kv"].get(kv, 0))
    for kv in all_kv:
        add("Substations by voltage level", f"Substations with a {kv:g} kV bus",
            sb["subs_by_kv"].get(kv, 0), sg["subs_by_kv"].get(kv, 0))

    add("Branches", "Total AC branches (all statuses)", sb["n_branches_total"], sg["n_branches_total"])
    add("Branches", "In-service AC branches", sb["n_inservice"], sg["n_inservice"])
    add("Branches", "Lines and cables (non-transformer)", sb["n_lines"], sg["n_lines"])
    add("Branches", "  of which cables", sb["n_cables"], sg["n_cables"])
    add("Branches", "  of which join buses at different kV", sb["n_lines_mixed_kv"], sg["n_lines_mixed_kv"])
    add("Branches", "Transformer branches", sb["n_xfmr"], sg["n_xfmr"])
    add("Branches", "HVDC links (mpc.dcline)", sb["n_dclines"], sg["n_dclines"])
    add("Branches", "HVDC link capacity (MW)", round(sb["dc_capacity"], 1), round(sg["dc_capacity"], 1))
    line_kv = sorted(set(sb["lines_by_kv"]) | set(sg["lines_by_kv"]))
    for kv in line_kv:
        add("Lines by voltage level", f"Lines at {kv:g} kV", sb["lines_by_kv"].get(kv, 0), sg["lines_by_kv"].get(kv, 0))

    add("Generators (mpc.gen)", "Total generators", sb["n_gens"], sg["n_gens"])
    add("Generators (mpc.gen)", "Committed generators (status=1)", sb["n_committed"], sg["n_committed"])
    add("Generators (mpc.gen)", "Total capacity (MW, Pmax sum)", round(sb["cap"], 1), round(sg["cap"], 1))
    add("Generators (mpc.gen)", "Total dispatched generation (MW, Pg sum)", round(sb["dispatch"], 1), round(sg["dispatch"], 1))
    fuels = sorted(set(sb["fuel_count"]) | set(sg["fuel_count"]))
    for f in fuels:
        add("Generator count by fuel type", f'"{f}"', sb["fuel_count"].get(f, 0), sg["fuel_count"].get(f, 0))
    for f in fuels:
        add("Generator capacity by fuel type (MW)", f'"{f}"',
            round(sb["fuel_cap"].get(f, 0.0), 1), round(sg["fuel_cap"].get(f, 0.0), 1))
    extra_f = sorted(set(sb["extra_cap"]) | set(sg["extra_cap"]))
    for f in extra_f:
        add("Extra capacity outside mpc.gen (MW)", f'"{f}"',
            round(sb["extra_cap"].get(f, 0.0), 1), round(sg["extra_cap"].get(f, 0.0), 1))

    add("Load", "Total system load (MW, Pd sum)", round(sb["load"], 1), round(sg["load"], 1))
    add("Load", "Average load per loaded bus (MW)",
        round(sb["load"] / sb["n_loaded"], 2) if sb["n_loaded"] else 0,
        round(sg["load"] / sg["n_loaded"], 2) if sg["n_loaded"] else 0)
    add("Overall balance", "Generation capacity / load ratio (mpc.gen only)",
        round(sb["cap"] / sb["load"], 2) if sb["load"] else 0, round(sg["cap"] / sg["load"], 2) if sg["load"] else 0)

    # Per-area rows appear only if at least one grid's bus data names areas.
    # A grid without area data shows "n/a"; giving the generated grid areas
    # requires assigning its buses to the baseline's areas (not done here).
    areas = sorted(set(sb["area_buses"]) | set(sg["area_buses"]))
    for a in areas:
        add("Buses by area", a, sb["area_buses"].get(a, "n/a") if sb["area_buses"] else "n/a",
            sg["area_buses"].get(a, "n/a") if sg["area_buses"] else "n/a")
    for a in areas:
        add("Net load by area (MW)", a,
            round(sb["area_load"][a], 1) if sb["area_buses"] else "n/a",
            round(sg["area_load"][a], 1) if sg["area_buses"] else "n/a")

    # Helper: shows a coordinate range as text.
    # In:
    #   r - (smallest, largest) value, or None
    # Out:
    #   e.g. '4.700 to 11.100', or 'n/a (no coordinates)'
    def rng(r):
        return f"{r[0]:.3f} to {r[1]:.3f}" if r else "n/a (no coordinates)"
    add("Geographic footprint", "Latitude range", rng(sb["lat"]), rng(sg["lat"]))
    add("Geographic footprint", "Longitude range", rng(sb["lon"]), rng(sg["lon"]))
    return rows


# Builds the full element-by-element comparison as markdown text.
# Used by main() below and by levels/level_0/level_0.py, so both show exactly the same table.
# In:
#   cfg - the config
#   base - the baseline grid
#   gen - the generated grid
#   level - heading level of the title: 1 gives '# title' and '## sections' (the standalone file);
#           2 gives '## title' and '### sections' (when placed inside another report)
# Out:
#   out - the markdown, as a list of lines
#   n_rows - number of table rows
def render(cfg, base, gen, level=1):
    h = "#" * level
    sb, sg = summarize(base), summarize(gen)
    rows = build_rows(sb, sg)

    out = [f"{h} Element-by-Element Comparison ({cfg.get('country', '')}): {base['label']} vs. {gen['label']}", "",
           f"Baseline = `{os.path.basename(base['case'])}` ({base['label']}). "
           f"Comparison = `{os.path.basename(gen['case'])}` ({gen['label']}).",
           "Difference is (generated - baseline): positive means the generated grid has more.", "",
           f"{h}# How each grid was read", ""]
    for g in (base, gen):
        out.append(f"**{g['label']}**: transformers identified by `{g['transformer_rule']}`; "
                   f"substations grouped by `{g['grouping_used']}`.")
        out += [f"- {n}" for n in g["notes"]]
        out.append("")
    out.append("Fuel labels are normalized for known synonyms only (e.g. `ng`, `lng` -> `gas`); any other label "
               "appearing on one side only reflects a real difference between the files.")

    section = None
    for sec, label, b, g in rows:
        if sec != section:
            out += ["", f"{h}# {sec}", "", f"| Element | {base['label']} (baseline) | {gen['label']} | Difference |",
                    "|---|---:|---:|---:|"]
            section = sec
        out.append(f"| {label} | {b} | {g} | {delta_str(b, g)} |")
    return out, len(rows)


# Runs the script.
# In:
#   (nothing; reads the config path from the command line)
# Out:
#   nothing (writes <output_prefix>_element_comparison.md)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    args = ap.parse_args()
    cfg, base, gen = load_comparison(args.config)
    if gen is None:
        raise SystemExit("This config has no 'generated' grid; an element-by-element comparison needs two grids.")
    out, n_rows = render(cfg, base, gen)

    os.makedirs(cfg["output_dir"], exist_ok=True)
    path = os.path.join(cfg["output_dir"], f"{cfg['output_prefix']}_element_comparison.md")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
    print(f"wrote {path} ({n_rows} rows)")


if __name__ == "__main__":
    main()
