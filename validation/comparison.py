"""
Element-by-element comparison of the automatically generated Ghana grid
against the validated V3 grid, treated as the baseline ("correct answer").

Run: python comparison.py
Output: comparison.md
"""

# reason we need this:
# parse_case reads a .m file and gives a dict with keys that contain elements of the .m file like "buses" or "branches"
# group_substations takes this parsed data and returns a dict mapping each substation's name to the corresponding list of bus numbers that belong to it
from main import parse_case, group_substations
from collections import defaultdict, Counter

V3_PATH = "data/GhanaGrid_V3.m"
AUTO_PATH = "data/ghana_ac_feasible.m"

# list of tuples that will contain all final data
rows = []  # each: (section, label, baseline_value, generated_value, is_numeric)

# ease of use function to add to rows
def add(section, label, base, gen):
    rows.append((section, label, base, gen))

# converts to readable difference string in final .md result
def delta_str(base, gen):
    if not isinstance(base, (int, float)) or not isinstance(gen, (int, float)):
        return ""
    diff = gen - base
    if base == 0:
        pct = "n/a (baseline is 0)"
    else:
        pct = f"{100 * diff / base:+.1f}%"
    sign = "+" if diff >= 0 else ""
    if isinstance(base, int) and isinstance(gen, int):
        return f"{sign}{diff} ({pct})"
    return f"{sign}{diff:.2f} ({pct})"

# get data from each of the cases from main.py as described above
v3 = parse_case(V3_PATH)
auto = parse_case(AUTO_PATH)


# convert parsed data into organized format to be added to rows list
# some python-specific logic used here like Counter and defaultdict but
# in general this is just a whole lot of dict/list comprehension
def summarize(data):
    baseKV = {b["bus_i"]: b["baseKV"] for b in data["buses"]}
    Pd = {b["bus_i"]: b["Pd"] for b in data["buses"]}
    subs = group_substations(data)
    branches = [b for b in data["branches"] if b["status"] == 1]
    lines = [b for b in branches if baseKV.get(b["f_bus"]) == baseKV.get(b["t_bus"])]
    xfmrs = [b for b in branches if baseKV.get(b["f_bus"]) != baseKV.get(b["t_bus"])]
    gens = data["gens"]
    fuel = data.get("fuel") or []
    # Normalize known synonyms across the two files' vocabularies so the same
    # underlying fuel type is counted as one category, not two.
    FUEL_SYNONYMS = {"ng": "gas", "natural gas": "gas"}
    fuel = [FUEL_SYNONYMS.get(f.strip().lower(), f.strip().lower()) for f in fuel]
    fuel_length_mismatch = (len(fuel) != len(gens))
    gen_fuel = [] if fuel_length_mismatch else list(zip(gens, fuel))

    kv_levels = sorted(set(baseKV.values()))
    buses_by_kv = Counter(baseKV.values())
    subs_by_kv = defaultdict(set)
    for key, members in subs.items():
        for bi in members:
            subs_by_kv[baseKV[bi]].add(key)
    lines_by_kv = Counter(baseKV[b["f_bus"]] for b in lines)

    fuel_count = Counter(f for _, f in gen_fuel)
    fuel_capacity = defaultdict(float)
    for g, f in gen_fuel:
        fuel_capacity[f] += g["Pmax"]

    lats = list(data["bus_lat"].values())
    lons = list(data["bus_lon"].values())

    return {
        "n_buses": len(data["buses"]),
        "n_substations": len(subs),
        "n_branches_total": len(data["branches"]),
        "n_branches_inservice": len(branches),
        "n_lines": len(lines),
        "n_transformers": len(xfmrs),
        "n_generators": len(gens),
        "n_gen_committed": sum(1 for g in gens if g["status"] == 1),
        "total_gen_capacity_MW": sum(g["Pmax"] for g in gens),
        "total_gen_dispatched_MW": sum(g["Pg"] for g in gens),
        "total_load_MW": sum(Pd.values()),
        "n_buses_with_load": sum(1 for p in Pd.values() if p > 0),
        "n_buses_zero_load": sum(1 for p in Pd.values() if p == 0),
        "kv_levels": kv_levels,
        "buses_by_kv": buses_by_kv,
        "subs_by_kv": {k: len(v) for k, v in subs_by_kv.items()},
        "lines_by_kv": lines_by_kv,
        "fuel_count": fuel_count,
        "fuel_capacity": fuel_capacity,
        "fuel_length_mismatch": fuel_length_mismatch,
        "n_fuel_entries_raw": len(data.get("fuel") or []),
        "lat_range": (min(lats), max(lats)) if lats else (None, None),
        "lon_range": (min(lons), max(lons)) if lons else (None, None),
    }

sv3 = summarize(v3)
sauto = summarize(auto)

# simply just builds up the rows tuples list
add("Buses & substations", "Total buses", sv3["n_buses"], sauto["n_buses"])
add("Buses & substations", "Total substations (grouped)", sv3["n_substations"], sauto["n_substations"])
add("Buses & substations", "Buses with nonzero load", sv3["n_buses_with_load"], sauto["n_buses_with_load"])
add("Buses & substations", "Buses with zero load", sv3["n_buses_zero_load"], sauto["n_buses_zero_load"])

all_kv = sorted(set(sv3["kv_levels"]) | set(sauto["kv_levels"]))
for kv in all_kv:
    add("Buses by voltage level", f"Buses at {kv:g} kV",
        sv3["buses_by_kv"].get(kv, 0), sauto["buses_by_kv"].get(kv, 0))
for kv in all_kv:
    add("Substations by voltage level", f"Substations with a {kv:g} kV bus",
        sv3["subs_by_kv"].get(kv, 0), sauto["subs_by_kv"].get(kv, 0))

add("Branches", "Total branches (all statuses)", sv3["n_branches_total"], sauto["n_branches_total"])
add("Branches", "In-service branches", sv3["n_branches_inservice"], sauto["n_branches_inservice"])
add("Branches", "Transmission lines (non-transformer)", sv3["n_lines"], sauto["n_lines"])
add("Branches", "Transformer branches", sv3["n_transformers"], sauto["n_transformers"])
for kv in all_kv:
    add("Lines by voltage level", f"Lines at {kv:g} kV",
        sv3["lines_by_kv"].get(kv, 0), sauto["lines_by_kv"].get(kv, 0))

add("Generators", "Total generators", sv3["n_generators"], sauto["n_generators"])
add("Generators", "Committed generators (status=1)", sv3["n_gen_committed"], sauto["n_gen_committed"])
add("Generators", "Total generation capacity (MW, Pmax sum)",
    round(sv3["total_gen_capacity_MW"], 1), round(sauto["total_gen_capacity_MW"], 1))
add("Generators", "Total dispatched generation (MW, Pg sum)",
    round(sv3["total_gen_dispatched_MW"], 1), round(sauto["total_gen_dispatched_MW"], 1))

all_fuels = sorted(set(sv3["fuel_count"]) | set(sauto["fuel_count"]))

# STRANGE CLAUDE STUFF HERE
# below is apparent explanation:
# "if either grid's fuel data was flagged as mismatched earlier, this skips adding any fuel-count rows at all and instead builds a one-sentence explanation string to print in the report, rather than silently adding rows full of zeros"
fuel_caveat = None
if sv3["fuel_length_mismatch"] or sauto["fuel_length_mismatch"]:
    parts = []
    if sv3["fuel_length_mismatch"]:
        parts.append(f"V3 has {sv3['n_fuel_entries_raw']} fuel entries for {sv3['n_generators']} generators")
    if sauto["fuel_length_mismatch"]:
        parts.append(f"auto has {sauto['n_fuel_entries_raw']} fuel entries for {sauto['n_generators']} generators")
    fuel_caveat = ("**Fuel-type breakdown not computed for the affected grid(s): " + "; ".join(parts) +
                   ". Rather than guess an alignment between generators and fuel labels, this section is "
                   "left blank for that grid so a mismatch isn't hidden behind misleading zeros.**")
else:
    for f in all_fuels:
        add("Generator count by fuel type", f'"{f}"',
            sv3["fuel_count"].get(f, 0), sauto["fuel_count"].get(f, 0))
    for f in all_fuels:
        add("Generator capacity by fuel type (MW)", f'"{f}"',
            round(sv3["fuel_capacity"].get(f, 0.0), 1), round(sauto["fuel_capacity"].get(f, 0.0), 1))

add("Load", "Total system load (MW, Pd sum)",
    round(sv3["total_load_MW"], 1), round(sauto["total_load_MW"], 1))
add("Load", "Average load per loaded bus (MW)",
    round(sv3["total_load_MW"] / sv3["n_buses_with_load"], 2) if sv3["n_buses_with_load"] else 0,
    round(sauto["total_load_MW"] / sauto["n_buses_with_load"], 2) if sauto["n_buses_with_load"] else 0)

add("Overall balance", "Generation capacity / load ratio",
    round(sv3["total_gen_capacity_MW"] / sv3["total_load_MW"], 2),
    round(sauto["total_gen_capacity_MW"] / sauto["total_load_MW"], 2))

add("Geographic footprint", "Latitude range",
    f"{sv3['lat_range'][0]:.3f} to {sv3['lat_range'][1]:.3f}",
    f"{sauto['lat_range'][0]:.3f} to {sauto['lat_range'][1]:.3f}")
add("Geographic footprint", "Longitude range",
    f"{sv3['lon_range'][0]:.3f} to {sv3['lon_range'][1]:.3f}",
    f"{sauto['lon_range'][0]:.3f} to {sauto['lon_range'][1]:.3f}")

# just builds up the md file
lines_out = []
lines_out.append("# Element-by-Element Comparison: Validated V3 Grid vs. Automatically Generated Grid")
lines_out.append("")
lines_out.append("Baseline = `GhanaGrid_V3.m` (validated). Comparison = `ghana_ac_feasible.m` (automated).")
lines_out.append("Difference is shown as (generated - baseline), i.e. positive means the automated grid")
lines_out.append("reports a higher value than the validated grid.")
lines_out.append("")
lines_out.append("Note: fuel-type strings are taken directly from each file's own `mpc.fuel` field, then")
lines_out.append('normalized for known synonyms only (`"ng"` and `"natural gas"` -> `"gas"`); any other')
lines_out.append('mismatch such as `"unknown"` or `"https:"` appearing only on one side reflects a real')
lines_out.append("data-quality difference between the two files, not a comparison error.")
lines_out.append("")
if fuel_caveat:
    lines_out.append(fuel_caveat)
    lines_out.append("")

current_section = None
for section, label, base, gen in rows:
    if section != current_section:
        lines_out.append(f"\n## {section}\n")
        lines_out.append("| Element | Validated V3 (baseline) | Auto-generated | Difference |")
        lines_out.append("|---|---:|---:|---:|")
        current_section = section
    d = delta_str(base, gen)
    lines_out.append(f"| {label} | {base} | {gen} | {d} |")

with open("output/comparison.md", "w") as f:
    f.write("\n".join(lines_out))

print("wrote comparison.md with", len(rows), "rows")