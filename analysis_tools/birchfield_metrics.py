"""
Applies the Birchfield et al. (2017) synthetic-grid validation metrics to the
two grids named in a config file (a baseline and a generated grid) and prints
a side-by-side comparison. Works for any country; everything country-specific
is in the config (see configs/ghana.json and configs/south_korea.json).

Run:    python3 birchfield_metrics.py configs/ghana.json
Output: <output_dir>/<output_prefix>_birchfield_results.json

Notes on the method (unchanged from the Ghana version):
  * Topology metrics (lines per substation, MST overlap, length/MST ratio,
    Delaunay separation) are computed separately for each voltage tier and
    only on that tier's largest connected network, following the paper.
  * Transformer reactance is rescaled to each transformer's own MVA base,
    using rateA as the transformer base (Birchfield Eq. 1).
  * Geographic metrics need bus coordinates; if a grid has none, they are
    reported as unavailable rather than guessed.
"""
import argparse
import json
import math
import os
from collections import Counter, defaultdict

import networkx as nx
import numpy as np
from scipy.spatial import Delaunay

from grid_io import load_comparison, group_substations, haversine_km

# The expected ranges, the voltage split used by the substation-share checks, and the
# default voltage tiers for the network-shape checks all live in a reference file, not
# in this code. The default file describes real US grids (Birchfield et al., 2017).
# A country config can replace any of these values with "expected_ranges" (see
# README.md, "Expected ranges"); "topology_tiers_kv" in a config still overrides the tiers.
DEFAULT_REFERENCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reference", "birchfield_2017_us.json")


# Loads the expected ranges: the default reference file, then any changes from the config.
# In:
#   cfg - the config (its optional "expected_ranges" is a file path or a dictionary of changes)
# Out:
#   ref - a dictionary with:
#     name - where the ranges come from
#     substation_voltage_split_kv - the kV that separates 'low' and 'high' voltage substations
#     topology_tiers_kv - the voltage tiers for the network-shape checks
#     ranges, topology_ranges - {metric key: expected range as text}
#     changed - the keys whose values came from the config instead of the default file
def load_reference(cfg):
    with open(DEFAULT_REFERENCE, encoding="utf-8") as f:
        ref = json.load(f)
    ref["changed"] = []
    override = cfg.get("expected_ranges")
    if isinstance(override, str):                     # a path to a ranges file
        with open(override, encoding="utf-8") as f:
            override = json.load(f)
    for key in ("name", "substation_voltage_split_kv", "topology_tiers_kv"):
        if override and key in override:
            ref[key] = override[key]
            ref["changed"].append(key)
    for section in ("ranges", "topology_ranges"):
        for key, value in ((override or {}).get(section) or {}).items():
            ref[section][key] = value
            ref["changed"].append(key)
    for section in ("ranges", "topology_ranges"):      # catch typos in a range early, with a clear message
        for key, value in ref[section].items():
            try:
                parse_range(value)
            except ValueError:
                raise SystemExit(f"Expected range for '{key}' is '{value}'; write it like '1.2-1.6', "
                                 f"'85-100%', '6-18 MW' or '>=40%'.")
    return ref


# Turns a count into a percentage.
# In:
#   n - how many
#   d - out of how many
# Out:
#   the percentage, or 'not a number' (nan) when d is 0
def pct(n, d):
    return 100.0 * n / d if d else float("nan")


# The main calculation: every Birchfield metric for one grid.
# In:
#   grid - a grid from grid_io.load_grid
#   tiers - the voltage ranges to check, e.g. {'<200kV tier': [60, 200], ...}
#   split_kv - substations with a bus below this voltage count as 'low voltage', above it as 'high voltage'
# Out:
#   m - a dictionary of metrics: counts, percentages, ratios, and topology numbers per voltage tier
def compute_metrics(grid, tiers, split_kv=200):
    buses = grid["buses"]
    branches = [b for b in grid["branches"] if b["status"] == 1]
    gens = grid["gens"]
    base_kv = grid["base_kv"]
    Pd = {b["bus_i"]: b["Pd"] for b in buses}
    lat, lon = grid["bus_lat"], grid["bus_lon"]

    subs = group_substations(grid)
    n_sub = len(subs)

    m = {
        "label": grid["label"],
        "transformer_rule": grid["transformer_rule"],
        "substation_grouping": grid["grouping_used"],
        "data_notes": grid["notes"],
        "n_buses": len(buses),
        "n_substations": n_sub,
        "buses_per_substation_mean": float(np.mean([len(v) for v in subs.values()])),
    }

    # Helper: counts the substations where at least one bus passes a test.
    # In:
    #   pred - the test, a function that takes a bus number and returns True/False
    # Out:
    #   the number of substations that pass
    def sub_has(pred):
        return sum(1 for members in subs.values() if any(pred(bi) for bi in members))

    # Substation shares: how many are low-voltage, high-voltage, or carry load.
    # (The key names keep '200kV'/'201kV' from the paper; the split itself comes from the reference file.)
    m["pct_sub_lt200kV"] = pct(sub_has(lambda bi: base_kv[bi] < split_kv), n_sub)
    m["pct_sub_ge201kV"] = pct(sub_has(lambda bi: base_kv[bi] > split_kv), n_sub)
    m["pct_sub_with_load"] = pct(sub_has(lambda bi: Pd[bi] > 0), n_sub)

    # Load: average load per loaded bus, total load, and buses with negative load.
    load_vals = [p for p in Pd.values() if p > 0]
    m["load_per_bus_mean_MW"] = float(np.mean(load_vals)) if load_vals else float("nan")
    m["total_load_MW"] = sum(Pd.values())
    m["n_negative_load_buses"] = sum(1 for p in Pd.values() if p < 0)

    # Generators: where they are, total capacity vs. load, unit sizes, and how hard they run.
    gen_bus_set = set(g["bus"] for g in gens)
    m["pct_sub_with_gen"] = pct(sub_has(lambda bi: bi in gen_bus_set), n_sub)

    total_cap = sum(g["Pmax"] for g in gens)
    m["n_generators"] = len(gens)
    m["gen_cap_to_load_ratio"] = total_cap / m["total_load_MW"] if m["total_load_MW"] else float("nan")
    if grid["extra_capacity"]:
        extra = sum(e["Pmax"] for e in grid["extra_capacity"] if not math.isnan(e["Pmax"]))
        m["extra_capacity_MW"] = extra
        m["gen_cap_to_load_ratio_incl_extra"] = (total_cap + extra) / m["total_load_MW"]
    caps = [g["Pmax"] for g in gens if g["Pmax"] > 0]
    m["pct_gen_25_200MW"] = pct(sum(1 for c in caps if 25 <= c <= 200), len(caps))
    m["pct_gen_gt200MW"] = pct(sum(1 for c in caps if c > 200), len(caps))
    m["pct_gen_committed"] = pct(sum(1 for g in gens if g["status"] == 1), len(gens))
    committed = [g for g in gens if g["status"] == 1 and g["Pmax"] > 0]
    m["pct_gen_dispatched_gt80pct"] = pct(sum(1 for g in committed if g["Pg"] / g["Pmax"] > 0.8), len(committed))
    qp = [g["Qmax"] / g["Pmax"] for g in gens if g["Pmax"] > 0]
    m["pct_gen_QP_ratio_in_range"] = pct(sum(1 for r in qp if 0.40 <= r <= 0.55), len(qp))

    # Split branches into transformers and lines, and count each kind.
    xfmr = [b for b in branches if b["is_xfmr"]]
    lines = [b for b in branches if not b["is_xfmr"]]
    m["n_transformer_branches"] = len(xfmr)
    m["n_line_branches"] = len(lines)
    m["n_cable_branches"] = sum(1 for b in lines if b["kind"] == "cable")
    m["n_lines_joining_different_bus_kV"] = sum(1 for b in lines if base_kv[b["f_bus"]] != base_kv[b["t_bus"]])
    m["n_dclines"] = len(grid["dclines"])

    # Area structure (only when the grid's bus data names an area per bus, e.g. KPG).
    # Not a Birchfield metric: Kunkolienkar et al. (2026) report that real grids are
    # modular, with few lines between areas, and that synthetic grids over-mesh them.
    areas = grid.get("bus_area") or {}
    if areas:
        lined = [b for b in lines if b["f_bus"] in areas and b["t_bus"] in areas]
        inter = [b for b in lined if areas[b["f_bus"]] != areas[b["t_bus"]]]
        m["n_areas"] = len(set(areas.values()))
        m["pct_lines_inter_area"] = pct(len(inter), len(lined))

    # Birchfield Eq. 1: X on transformer base = X on system base * (S_xfmr / S_system), rateA as S_xfmr.
    sb = grid["baseMVA"]
    xr = [b["x"] * (b["rateA"] / sb) for b in xfmr if b["rateA"] > 0]
    m["n_xfmr_rateA_missing_or_zero"] = len(xfmr) - len(xr)
    m["pct_xfmr_x_in_0.05_0.2_TRANSFORMER_BASE"] = pct(sum(1 for x in xr if 0.05 <= x <= 0.2), len(xr))
    m["xfmr_rateA_distinct_values"] = sorted(set(round(b["rateA"], 1) for b in xfmr))

    # Per-km reactance by line voltage (descriptive only; needs coordinates).
    per_km = defaultdict(list)
    for b in lines:
        f, t = b["f_bus"], b["t_bus"]
        if f in lat and t in lat:
            d_km = haversine_km(lat[f], lon[f], lat[t], lon[t])
            if d_km > 0.01:
                per_km[b["kv"]].append(b["x"] / d_km)
    m["per_km_reactance_by_kv_median"] = {kv: float(np.median(v)) for kv, v in per_km.items()}

    # Supplementary per-exact-voltage lines/substation (not the paper's tiered definition).
    subs_by_kv = defaultdict(set)
    for key, members in subs.items():
        for bi in members:
            subs_by_kv[base_kv[bi]].add(key)
    lines_by_kv = Counter(b["kv"] for b in lines)
    m["lines_per_substation_by_kv"] = {kv: lines_by_kv[kv] / len(s) for kv, s in subs_by_kv.items() if s}

    # ---- tiered topology, largest connected network per tier (needs coordinates for MST/Delaunay)
    m["topology_by_tier"] = {}
    sub_coord = {}
    for key, members in subs.items():
        la = [lat[b] for b in members if b in lat]
        lo = [lon[b] for b in members if b in lon]
        if la:
            sub_coord[key] = (float(np.mean(la)), float(np.mean(lo)))
    bus_to_sub = {bi: key for key, members in subs.items() for bi in members}

    for tier_name, (lo_kv, hi_kv) in tiers.items():
        # Build a network of substations from this tier's lines only, then keep its largest connected piece.
        tier_lines = [b for b in lines if lo_kv <= b["kv"] < hi_kv]
        G = nx.Graph()
        edge_len = {}
        for b in tier_lines:
            s1, s2 = bus_to_sub.get(b["f_bus"]), bus_to_sub.get(b["t_bus"])
            if s1 is None or s2 is None or s1 == s2:
                continue
            G.add_edge(s1, s2)
            if s1 in sub_coord and s2 in sub_coord:
                edge_len[tuple(sorted((s1, s2)))] = haversine_km(*sub_coord[s1], *sub_coord[s2])
        if G.number_of_nodes() == 0:
            continue
        comps = sorted(nx.connected_components(G), key=len, reverse=True)
        largest = comps[0]
        real_edges = set(tuple(sorted(e)) for e in G.edges() if e[0] in largest and e[1] in largest)
        n_lines_largest = sum(1 for b in tier_lines
                              if bus_to_sub.get(b["f_bus"]) in largest and bus_to_sub.get(b["t_bus"]) in largest)
        tm = {
            "kv_range": [lo_kv, hi_kv],
            "line_voltages_present": sorted(set(b["kv"] for b in tier_lines)),
            "n_substations_this_voltage_total": G.number_of_nodes(),
            "n_connected_components": len(comps),
            "component_sizes": [len(c) for c in comps],
            "n_substations_largest_network": len(largest),
            "n_lines_largest_network": n_lines_largest,
            "lines_per_substation": n_lines_largest / len(largest),
        }
        # Minimum spanning tree (MST) = the shortest set of lines that still connects every substation.
        # Compare the real lines against it (how many are on it, and how much longer the real network is).
        sub_G = nx.Graph()
        for e in real_edges:
            if e in edge_len:
                sub_G.add_edge(e[0], e[1], weight=edge_len[e])
        if sub_G.number_of_edges() > 0:
            mst = nx.minimum_spanning_tree(sub_G, weight="weight")
            mst_edges = set(tuple(sorted(e)) for e in mst.edges())
            total_len = sum(edge_len[e] for e in real_edges if e in edge_len)
            mst_len = sum(d["weight"] for _, _, d in mst.edges(data=True))
            tm["pct_lines_on_mst"] = pct(len(real_edges & mst_edges), len(real_edges))
            tm["total_length_km"] = total_len
            tm["mst_length_km"] = mst_len
            tm["length_to_mst_ratio"] = total_len / mst_len if mst_len else float("nan")
        # Delaunay triangulation links each substation to its natural map neighbours. For each real line,
        # count how many triangulation steps apart its two ends are (1 = next-door neighbours).
        keys = [k for k in largest if k in sub_coord]
        if len(keys) >= 4:
            pts = np.array([[sub_coord[k][1], sub_coord[k][0]] for k in keys])
            tri = Delaunay(pts)
            DG = nx.Graph()
            for simplex in tri.simplices:
                for i in range(3):
                    DG.add_edge(keys[simplex[i]], keys[simplex[(i + 1) % 3]])
            seps = [nx.shortest_path_length(DG, s1, s2) for (s1, s2) in real_edges
                    if s1 in DG and s2 in DG and nx.has_path(DG, s1, s2)]
            if seps:
                c = Counter(seps)
                tm["delaunay_sep_1_pct"] = pct(c.get(1, 0), len(seps))
                tm["delaunay_sep_2_pct"] = pct(c.get(2, 0), len(seps))
                tm["delaunay_sep_3plus_pct"] = pct(sum(v for k, v in c.items() if k >= 3), len(seps))
        m["topology_by_tier"][tier_name] = tm
    return m


# Formats a value for the printed table.
# In:
#   v - the value
#   nd - decimals to show
# Out:
#   the value as text, or 'n/a' when it is missing
def fmt(v, nd=1):
    if isinstance(v, float):
        return "n/a" if math.isnan(v) else f"{v:.{nd}f}"
    return "n/a" if v is None else str(v)


# Rows of the printed table: (metric key, decimals shown). The expected range shown
# next to each comes from the reference file (blank if it has none).
SCALAR_ROWS = [
    ("n_buses", 0), ("n_substations", 0), ("buses_per_substation_mean", 2),
    ("pct_sub_lt200kV", 1), ("pct_sub_ge201kV", 1), ("pct_sub_with_load", 1),
    ("load_per_bus_mean_MW", 1), ("total_load_MW", 1), ("n_negative_load_buses", 0),
    ("pct_sub_with_gen", 1), ("n_generators", 0), ("gen_cap_to_load_ratio", 2),
    ("gen_cap_to_load_ratio_incl_extra", 2),
    ("pct_gen_25_200MW", 1), ("pct_gen_gt200MW", 1),
    ("pct_gen_committed", 1), ("pct_gen_dispatched_gt80pct", 1),
    ("pct_gen_QP_ratio_in_range", 1),
    ("n_areas", 0), ("pct_lines_inter_area", 1),
    ("n_transformer_branches", 0), ("n_line_branches", 0), ("n_cable_branches", 0),
    ("n_lines_joining_different_bus_kV", 0), ("n_dclines", 0),
    ("pct_xfmr_x_in_0.05_0.2_TRANSFORMER_BASE", 1),
]


# ======================================================================
# Plain-language report (<output_prefix>_birchfield_results_README.md)
# ======================================================================
# Every metric that has an expected range, in report order:
# (key in the results, short name, what it checks in plain words).
# '{split}' is replaced by the voltage split from the reference file.
CHECKED_METRICS = [
    ("buses_per_substation_mean", "Buses per substation",
     "Average number of buses (connection points) inside one substation."),
    ("pct_sub_lt200kV", "Substations below {split} kV",
     "Share of substations that have a bus below {split} kV."),
    ("pct_sub_ge201kV", "Substations above {split} kV",
     "Share of substations that have a bus above {split} kV."),
    ("pct_sub_with_load", "Substations with load",
     "Share of substations that supply customers."),
    ("load_per_bus_mean_MW", "Load per bus",
     "Average load at the buses that have any load."),
    ("pct_sub_with_gen", "Substations with a generator",
     "Share of substations with a power plant connected."),
    ("gen_cap_to_load_ratio", "Generation capacity / load",
     "Total power plant capacity divided by total load (how much spare capacity there is)."),
    ("gen_cap_to_load_ratio_incl_extra", "Generation capacity / load, incl. extra capacity",
     "Same, also counting capacity listed outside the main generator table (e.g. separate solar/wind files)."),
    ("pct_gen_25_200MW", "Generators of 25-200 MW",
     "Share of generators that are mid-sized (25 to 200 MW)."),
    ("pct_gen_gt200MW", "Generators above 200 MW",
     "Share of generators that are large (over 200 MW)."),
    ("pct_gen_committed", "Generators switched on",
     "Share of generators that are running in this snapshot."),
    ("pct_gen_dispatched_gt80pct", "Generators running above 80%",
     "Share of running generators producing more than 80% of their maximum."),
    ("pct_gen_QP_ratio_in_range", "Generator reactive-power limits",
     "Share of generators whose reactive-power limit is 40-55% of their real-power limit."),
    ("pct_xfmr_x_in_0.05_0.2_TRANSFORMER_BASE", "Transformer reactance",
     "Share of transformers whose reactance (on their own rating) is between 0.05 and 0.2 per unit."),
]
# The same for the network-shape checks, which are done separately for each voltage tier.
CHECKED_TOPOLOGY = [
    ("lines_per_substation", "Lines per substation",
     "How meshed the network is: number of lines divided by number of substations."),
    ("pct_lines_on_mst", "Lines on the shortest possible network",
     "Share of lines that are part of the minimum spanning tree (the shortest set of lines that "
     "still connects every substation)."),
    ("length_to_mst_ratio", "Total line length / shortest possible length",
     "How much longer the real network is than the minimum spanning tree."),
    ("delaunay_sep_1_pct", "Lines between next-door neighbours",
     "Share of lines joining substations that are direct map neighbours (Delaunay separation 1)."),
    ("delaunay_sep_2_pct", "Lines skipping one neighbour",
     "Share of lines joining substations one neighbour apart (Delaunay separation 2)."),
    ("delaunay_sep_3plus_pct", "Lines skipping two or more neighbours",
     "Share of lines joining substations farther apart (Delaunay separation 3 or more)."),
]
# Basic facts shown for context only (no expected range).
FACT_ROWS = [
    ("n_buses", "Buses"), ("n_substations", "Substations"), ("total_load_MW", "Total load"),
    ("n_generators", "Generators"), ("n_line_branches", "Lines and cables"),
    ("n_transformer_branches", "Transformers"), ("n_dclines", "HVDC links"),
    ("n_negative_load_buses", "Buses with negative load"), ("n_areas", "Areas"),
    ("pct_lines_inter_area", "Lines between areas"),
]


# Reads an expected range written as text.
# In:
#   text - e.g. '1.7-3.5', '85-100%', '6-18 MW' or '>=40%'
# Out:
#   low - the smallest acceptable value
#   high - the largest acceptable value (infinity for '>=')
def parse_range(text):
    t = text.replace("%", "").replace("MW", "").replace(" ", "")
    if t.startswith(">="):
        return float(t[2:]), float("inf")
    low, high = t.split("-")
    return float(low), float(high)


# Decides whether a value is inside its expected range, in plain words.
# In:
#   value - the calculated value (may be missing)
#   expected - the expected range as text, e.g. '1.7-3.5'
#   missing_reason - what to say if the value could not be calculated
# Out:
#   the verdict: 'Within range', 'Too low', 'Too high', or 'Not available (reason)'
def verdict(value, expected, missing_reason):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return f"Not available ({missing_reason})"
    low, high = parse_range(expected)
    if value < low:
        return "Too low"
    if value > high:
        return "Too high"
    return "Within range"


# Writes a value with a sensible number of decimals and its unit.
# In:
#   key - the metric's key (tells whether it is a percentage, MW, or a ratio)
#   value - the value
# Out:
#   the value as text, e.g. '74.0%', '307.2 MW', '1.92'
def show(key, value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "n/a"
    if "pct" in key:
        return f"{value:.1f}%"
    if key.endswith("_MW"):
        return f"{value:,.1f} MW"
    if isinstance(value, float):
        return f"{value:.2f}"
    return f"{value:,}"


# Writes the plain-language results file: one table with every checked metric, its expected
# range, and whether each grid is inside it, followed by basic facts and a short glossary.
# In:
#   cfg - the config
#   results - the metrics of each grid (baseline first), from compute_metrics
#   tiers - the voltage tiers used for the network-shape checks
#   ref - the expected ranges (from load_reference)
#   path - where to save the file
# Out:
#   nothing (writes the file)
def write_readme(cfg, results, tiers, ref, path):
    labels = [m["label"] for m in results]
    rows = []
    tally = {lab: {"in": 0, "out": 0, "na": 0} for lab in labels}

    # Helper: adds one verdict to a grid's summary count.
    # In:
    #   lab - the grid's label
    #   v - the verdict text
    # Out:
    #   nothing (updates tally)
    def count(lab, v):
        key = "in" if v == "Within range" else ("na" if v.startswith("Not available") else "out")
        tally[lab][key] += 1

    # Grid-wide checks
    split = f"{ref['substation_voltage_split_kv']:g}"
    for key, name, what in CHECKED_METRICS:
        expected = ref["ranges"].get(key)
        if expected is None or not any(key in m for m in results):
            continue                      # e.g. the 'extra capacity' row when no grid has extra capacity
        cells = []
        for m in results:
            if key not in m:
                cells.append("not applicable")
                continue
            reason = ("no transformers in this grid" if "xfmr" in key and m.get("n_transformer_branches") == 0
                      else "could not be calculated")
            v = verdict(m[key], expected, reason)
            count(m["label"], v)
            cells.append(f"{show(key, m[key])}: **{v}**" if not v.startswith("Not") else f"**{v}**")
        rows.append([name.format(split=split), what.format(split=split), expected] + cells)

    # Network-shape checks, one set per voltage tier
    for tier in tiers:
        for key, name, what in CHECKED_TOPOLOGY:
            expected = ref["topology_ranges"].get(key)
            if expected is None:
                continue
            cells = []
            for m in results:
                t = m["topology_by_tier"].get(tier)
                if t is None:
                    val, v = None, "Not available (no lines in this voltage range)"
                elif key not in t:
                    val, v = None, "Not available (needs bus coordinates)"
                else:
                    val = t[key]
                    v = verdict(val, expected, "could not be calculated")
                count(m["label"], v)
                cells.append(f"{show(key, val)}: **{v}**" if not v.startswith("Not") else f"**{v}**")
            rows.append([f"{name} ({tier})", what, expected] + cells)

    json_name = os.path.basename(path).replace("_README.md", ".json")
    out = [f"# Grid validation results: {cfg.get('country', '')}", "",
           f"This file explains the numbers in `{json_name}` in plain words.", "",
           "## What was done", "",
           "Each grid was measured with the validation checks from Birchfield et al. (2017), *A Metric-Based "
           "Validation Process to Assess the Realism of Synthetic Power Grids*. That paper measured real power "
           "grids and reported the range of values they normally fall in. A grid whose value falls inside the "
           "range looks realistic on that check; a value outside it is worth a closer look.", "",
           f"**Where the expected ranges come from:** {ref['name']}."
           + (f" This country's config changed: {', '.join(ref['changed'])}." if ref["changed"] else ""), "",
           "**Important:** unless changed for this country, the expected ranges describe grids in the United "
           "States. A value outside the range does not automatically mean a grid is wrong. It can also mean the "
           "country is genuinely different, or that the model is simplified (for example, many real substations "
           "merged into one bus).", "",
           "## Summary", "",
           f"{len(rows)} checks were applied to each grid.", "",
           "| Grid | Within range | Outside range | Not available |", "|---|---:|---:|---:|"]
    out += [f"| {lab} | {tally[lab]['in']} | {tally[lab]['out']} | {tally[lab]['na']} |" for lab in labels]
    out += ["", "## All checks", "",
            "- **Within range**: the grid looks like real grids on this check.",
            "- **Too low / Too high**: the value is outside the expected range.",
            "- **Not available**: the grid lacks the data this check needs (the reason is given).", "",
            "Network-shape checks are done separately for lower-voltage lines (`<200kV tier`) and higher-voltage "
            "lines (`>=200kV tier`), using only the largest connected part of each.", "",
            "| Check | What it measures | Expected | " + " | ".join(labels) + " |",
            "|---|---|---|" + "---|" * len(labels)]
    out += ["| " + " | ".join(r) + " |" for r in rows]

    out += ["", "## Basic facts (for context; no expected range)", "",
            "| Fact | " + " | ".join(labels) + " |", "|---|" + "---:|" * len(labels)]
    for key, name in FACT_ROWS:
        if any(key in m for m in results):
            out.append(f"| {name} | " + " | ".join(show(key, m.get(key)) for m in results) + " |")

    out += ["", "## Where each grid's data came from", ""]
    for m in results:
        out += [f"**{m['label']}**", ""] + [f"- {n}" for n in m["data_notes"]] + [""]
    out += ["## Words used here", "",
            "- **Bus**: a connection point in the grid model. A substation can contain several buses "
            "(for example, one per voltage level).",
            "- **Substation**: a physical site where lines meet and voltage is changed.",
            "- **Load**: electricity used by customers, in megawatts (MW).",
            "- **Line / branch**: a connection between two buses. Transformers are also branches.",
            "- **kV**: kilovolts, the voltage level of a line or bus.",
            "- **Minimum spanning tree**: the shortest possible set of lines that still connects every substation.",
            "- **Delaunay triangulation**: a way of linking each substation to its nearest neighbours on the map; "
            "real lines mostly connect neighbours.", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


# Runs the script: computes the metrics for each grid in the config, prints a side-by-side table,
# and saves everything to a JSON file.
# In:
#   (nothing; reads the config path from the command line)
# Out:
#   nothing (prints the table and writes two files: <output_prefix>_birchfield_results.json with all
#   the numbers, and <output_prefix>_birchfield_results_README.md explaining them in plain words)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", help="path to a comparison config JSON (e.g. configs/ghana.json)")
    args = ap.parse_args()

    cfg, base, gen = load_comparison(args.config)
    ref = load_reference(cfg)
    tiers = cfg.get("topology_tiers_kv", ref["topology_tiers_kv"])
    grids = [base] + ([gen] if gen else [])
    results = [compute_metrics(g, tiers, ref["substation_voltage_split_kv"]) for g in grids]

    print(f"Birchfield metrics: {cfg.get('country', '')}")
    print(f"Expected ranges: {ref['name']}" + (f" (changed for this country: {', '.join(ref['changed'])})"
                                               if ref["changed"] else "") + "\n")
    for m in results:
        print(f"[{m['label']}] transformers by: {m['transformer_rule']}; substations by: {m['substation_grouping']}")
        for n in m["data_notes"]:
            print(f"    - {n}")
    print()
    w = 42
    print(f"{'metric':{w}s} {'criterion':>10s}" + "".join(f" {m['label'][:15]:>15s}" for m in results))
    for key, nd in SCALAR_ROWS:
        if not any(key in m for m in results):
            continue
        crit = ref["ranges"].get(key, "")
        print(f"{key:{w}s} {crit:>10s}" + "".join(f" {fmt(m.get(key, float('nan')), nd):>15s}" for m in results))
    for m in results:
        print(f"xfmr rateA distinct values ({m['label']}): {m['xfmr_rateA_distinct_values']}")

    print("\n--- Topology per voltage tier (largest connected network only) ---")
    for tier in tiers:
        print(f"\n[{tier}, kV range {tiers[tier]}]")
        for m in results:
            t = m["topology_by_tier"].get(tier)
            if not t:
                print(f"  {m['label']}: no lines in this tier")
                continue
            print(f"  {m['label']}: {t['n_substations_largest_network']} substations in largest network "
                  f"(of {t['n_substations_this_voltage_total']}; components {t['component_sizes']}); "
                  f"line voltages {t['line_voltages_present']}")
            tr = ref["topology_ranges"]
            print(f"    lines/substations: {fmt(t['lines_per_substation'], 2)}  (criterion {tr['lines_per_substation']})")
            if "pct_lines_on_mst" not in t:
                print("    MST / Delaunay metrics: n/a (no bus coordinates)")
                continue
            print(f"    % lines on MST: {fmt(t['pct_lines_on_mst'])}  (criterion {tr['pct_lines_on_mst']})")
            print(f"    length/MST ratio: {fmt(t['length_to_mst_ratio'], 2)}  (criterion {tr['length_to_mst_ratio']})")
            print(f"    Delaunay sep=1: {fmt(t.get('delaunay_sep_1_pct'))}%  sep=2: {fmt(t.get('delaunay_sep_2_pct'))}%  "
                  f"sep>=3: {fmt(t.get('delaunay_sep_3plus_pct'))}%  (criteria {tr['delaunay_sep_1_pct']} / "
                  f"{tr['delaunay_sep_2_pct']} / {tr['delaunay_sep_3plus_pct']})")

    os.makedirs(cfg["output_dir"], exist_ok=True)
    out = os.path.join(cfg["output_dir"], f"{cfg['output_prefix']}_birchfield_results.json")
    with open(out, "w") as f:
        json.dump({"country": cfg.get("country"),
                   "expected_ranges": {"source": ref["name"], "changed_for_this_country": ref["changed"]},
                   "baseline": results[0],
                   "generated": results[1] if len(results) > 1 else None}, f, indent=2, default=str)
    readme = out.replace(".json", "_README.md")
    write_readme(cfg, results, tiers, ref, readme)
    print(f"\nsaved {out}")
    print(f"saved {readme}  (plain-language explanation of the results)")


if __name__ == "__main__":
    main()
