"""
level_1.py -- Level 1 of the validation ladder: geometry and topology.

Question answered: does the generated grid put its substations, lines, load and
generation in the same places, and connect them in the same way, as the baseline?
Nothing electrical is used here (that starts at Level 2).

Run (from the analysis_tools folder):
    python levels/level_1/level_1.py configs/<country>.json

Needs a config with both a baseline and a generated grid, and bus coordinates
for both. Writes to <output_dir>/<prefix>_levels/level_1/:
    level_1_report.md      the results in plain words (start here)
    site_matches.csv       every generated site and the baseline site it was matched to
    baseline_sites.csv     every baseline site: matched or not, load and generation on both sides
    corridors.csv          every corridor: in both grids, baseline only, or generated only
    line_lengths_by_kv.csv line counts and lengths per voltage
    graph_metrics.csv      network-shape numbers for both grids
    corridor_map.html      map of shared, missing and extra corridors (needs folium)
    summary.json           the scorecard numbers (read by levels/run_levels.py)

Comparisons are made at "comparable voltages": lines at or above the lowest line
voltage that BOTH grids model (Ghana: 161 kV, because the generated grid has no
69 kV or lower lines). This keeps the baseline's sub-transmission network from
counting against the generated grid. Set "levels": {"level_1": {"min_kv": ...}}
to choose another voltage.
"""
import argparse
import math
import os
import sys
from collections import Counter, defaultdict

import networkx as nx
from scipy.stats import ks_2samp, spearmanr

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import grid_io                                            # noqa: E402
from levels.common import sites as S                      # noqa: E402
from levels.common.report import (band, fmt, md_table, write_csv, write_summary, level_dir,  # noqa: E402
                                  summary_section, pct_word, ratio_words)

LEVEL, TITLE = 1, "Geometry and topology"
DEFAULTS = {"min_kv": "auto", "region_cell_deg": 1.0}
# Map colours: slots 1-2 of the validated palette used by the other tools, plus ink for shared items.
COLOR = {"baseline": "#2a78d6", "generated": "#eb6834", "shared": "#0b0b0b"}


# ----------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------
# Percentage.
# In:
#   n - the part
#   d - the whole
# Out:
#   100 * n / d, or None if d is 0
def pct(n, d):
    return 100.0 * n / d if d else None


# Median of a list.
# In:
#   xs - a list of numbers
# Out:
#   the median, or None for an empty list
def median(xs):
    xs = sorted(xs)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


# How much two distributions overlap: the sum over places of the smaller of the two shares.
# 100% means both grids put exactly the same share at every place; 0% means no place in common.
# In:
#   a - {place: amount} for the baseline
#   b - {place: amount} for the generated grid
# Out:
#   the overlap in percent, or None if either side totals 0
def share_overlap(a, b):
    ta, tb = sum(max(v, 0) for v in a.values()), sum(max(v, 0) for v in b.values())
    if ta <= 0 or tb <= 0:
        return None
    return 100.0 * sum(min(max(a.get(k, 0), 0) / ta, max(b.get(k, 0), 0) / tb) for k in set(a) | set(b))


# Weighted average position.
# In:
#   sites - sites (from build_sites)
#   weight - function giving each site's weight, e.g. its load
# Out:
#   (latitude, longitude), or None if no located site has weight
def weighted_centre(sites, weight):
    pts = [(weight(s), s["lat"], s["lon"]) for s in sites.values() if s["lat"] is not None and weight(s) > 0]
    tot = sum(w for w, _, _ in pts)
    if not tot:
        return None
    return sum(w * la for w, la, _ in pts) / tot, sum(w * lo for w, _, lo in pts) / tot


# Region cell of a site: a square of cell_deg x cell_deg degrees.
# In:
#   site - a site (from build_sites)
#   cell_deg - cell size in degrees
# Out:
#   the cell as text, e.g. '6.0N,-1.0E', or None if the site has no position
def cell_of(site, cell_deg):
    if site["lat"] is None:
        return None
    return f"{math.floor(site['lat'] / cell_deg) * cell_deg:g}N,{math.floor(site['lon'] / cell_deg) * cell_deg:g}E"


# Length of a line as the straight distance between its two end buses.
# In:
#   grid - a grid from grid_io.load_grid
#   br - one branch of that grid
# Out:
#   the length in km, or None if an end has no position
def line_km(grid, br):
    la, lo = grid["bus_lat"], grid["bus_lon"]
    f, t = br["f_bus"], br["t_bus"]
    if f not in la or t not in la:
        return None
    return grid_io.haversine_km(la[f], lo[f], la[t], lo[t])


# Builds the network of sites joined by corridors.
# In:
#   site_names - all site names to include as points
#   corridors - corridors (from sites.line_corridors)
# Out:
#   a networkx Graph
def site_graph(site_names, corridors):
    G = nx.Graph()
    G.add_nodes_from(site_names)
    G.add_edges_from(corridors)
    return G


# Network-shape numbers for one grid.
# In:
#   G - a site network (from site_graph); sites without lines are left out
# Out:
#   a dictionary of numbers (see the report for what each one means)
def graph_stats(G):
    G = G.subgraph([n for n in G if G.degree(n) > 0]).copy()
    if G.number_of_nodes() == 0:
        return {"sites": 0}
    deg = dict(G.degree())
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    big = G.subgraph(comps[0])
    hub = max(deg, key=deg.get)
    bridges = list(nx.bridges(G))
    return {"sites": G.number_of_nodes(), "corridors": G.number_of_edges(),
            "mean_degree": 2 * G.number_of_edges() / G.number_of_nodes(),
            "max_degree": deg[hub], "max_degree_site": hub,
            "pct_degree_1": pct(sum(1 for d in deg.values() if d == 1), len(deg)),
            "clustering": nx.average_clustering(G),
            "islands": len(comps), "largest_island_pct": pct(len(comps[0]), G.number_of_nodes()),
            "diameter_hops": nx.diameter(big), "mean_path_hops": nx.average_shortest_path_length(big),
            "bridges": len(bridges), "pct_bridges": pct(len(bridges), G.number_of_edges()),
            "cut_sites": len(list(nx.articulation_points(G))),
            "degree_counts": dict(sorted(Counter(deg.values()).items())),
            "betweenness": nx.betweenness_centrality(G)}


# ----------------------------------------------------------------------
# The comparison
# ----------------------------------------------------------------------
# Runs every Level 1 comparison.
# In:
#   cfg - the config
#   base - the baseline grid
#   gen - the generated grid
# Out:
#   r - a dictionary with every table and number the report and CSV files need
def compare(cfg, base, gen):
    opts = S.matching_options(cfg)
    l1 = dict(DEFAULTS)
    l1.update((cfg.get("levels") or {}).get("level_1") or {})
    bs, b_sob = S.build_sites(base)
    gs, g_sob = S.build_sites(gen)
    match = S.match_sites(bs, gs, opts)
    rename = {g: m["match"] for g, m in match.items()}
    key_of = {g: (m["match"] or f"[unmatched] {g}") for g, m in match.items()}   # generated site -> baseline name

    lows = [k for k in (S.lowest_line_kv(base), S.lowest_line_kv(gen)) if k is not None]
    min_kv = max(lows) if l1["min_kv"] == "auto" else float(l1["min_kv"])
    r = {"opts": opts, "l1": l1, "min_kv": min_kv, "bs": bs, "gs": gs, "match": match, "key_of": key_of}

    # --- A. sites and matching
    # Baseline sites outside the generated grid's area (e.g. a neighbouring country it does not model)
    # are listed separately and left out of the headline coverage numbers.
    in_area = S.inside_generated_area(bs, gs, opts["max_km"])
    comparable_all = {n for n, s in bs.items() if max(s["kvs"]) >= min_kv}
    comparable = comparable_all & in_area
    by_base = defaultdict(list)
    for g, m in match.items():
        if m["match"]:
            by_base[m["match"]].append(g)
    matched = [g for g, m in match.items() if m["match"]]
    kms = [match[g]["km"] for g in matched if match[g]["km"] is not None]
    covered = comparable & set(by_base)
    tot_load = sum(max(s["load"], 0) for s in bs.values())
    r["A"] = {"n_gen": len(gs), "n_matched": len(matched), "pct_matched": pct(len(matched), len(gs)),
              "n_base": len(bs), "n_comparable": len(comparable), "n_covered": len(covered),
              "pct_covered": pct(len(covered), len(comparable)),
              "pct_load_covered": pct(sum(max(bs[n]["load"], 0) for n in by_base), tot_load),
              "pct_covered_all": pct(len(covered), len(comparable_all)), "n_comparable_all": len(comparable_all),
              "outside": sorted(comparable_all - in_area),
              "pct_load_outside": pct(sum(max(bs[n]["load"], 0) for n in bs if n not in in_area), tot_load),
              "median_km": median(kms), "pct_within_1km": pct(sum(k <= 1 for k in kms), len(kms)),
              "pct_within_5km": pct(sum(k <= 5 for k in kms), len(kms)),
              "pct_name_agrees": pct(sum(match[g]["name_agrees"] for g in matched), len(matched)),
              "merged": {b: gl for b, gl in by_base.items() if len(gl) > 1},
              "uncovered": sorted(comparable - covered), "unmatched": sorted(g for g in gs if not match[g]["match"]),
              "by_base": by_base, "comparable": comparable}

    # --- B. voltage at matched sites (highest voltage of each site)
    same_top = [max(gs[g]["kvs"]) == max(bs[match[g]["match"]]["kvs"]) for g in matched]
    pairs = Counter((max(bs[match[g]["match"]]["kvs"]), max(gs[g]["kvs"])) for g in matched)
    r["B"] = {"pct_same_top_kv": pct(sum(same_top), len(same_top)), "pairs": pairs}

    # --- C. corridors at comparable voltages
    bc_full, _ = S.line_corridors(base, b_sob, min_kv=min_kv)
    bc = {k: v for k, v in bc_full.items() if k[0] in in_area and k[1] in in_area}   # inside the area only
    gc, g_internal = S.line_corridors(gen, g_sob, rename=rename, min_kv=min_kv)
    shared = set(bc) & set(gc)
    G2 = site_graph(set(key_of.values()), gc)          # generated network in baseline names
    detour = set()
    for a, b in set(bc) - shared:
        if a in G2 and b in G2 and nx.has_path(G2, a, b) and nx.shortest_path_length(G2, a, b) <= 2:
            detour.add((a, b))
    bc_all, _ = S.line_corridors(base, b_sob)
    gc_all, _ = S.line_corridors(gen, g_sob, rename=rename)
    r["C"] = {"bc": bc, "gc": gc, "shared": shared, "detour": detour, "gen_internal": g_internal,
              "recall": pct(len(shared), len(bc)), "precision": pct(len(shared), len(gc)),
              "recall_2hop": pct(len(shared) + len(detour), len(bc)),
              "pct_same_kv": pct(sum(bool(bc[k]["kvs"] & gc[k]["kvs"]) for k in shared), len(shared)),
              "pct_same_circuits": pct(sum(bc[k]["circuits"] == gc[k]["circuits"] for k in shared), len(shared)),
              "gen_unmatched_end": sum(1 for k in gc if any(x.startswith("[unmatched]") for x in k)),
              "n_outside": len(bc_full) - len(bc),
              "all_kv": {"base": len(bc_all), "gen": len(gc_all), "shared": len(set(bc_all) & set(gc_all))}}

    # --- D. line lengths at comparable voltages
    lengths = {}
    for side, grid in (("base", base), ("gen", gen)):
        per_kv = defaultdict(list)
        for br in grid["branches"]:
            if br["status"] == 1 and not br["is_xfmr"] and br["kv"] >= min_kv:
                km = line_km(grid, br)
                if km is not None:
                    per_kv[br["kv"]].append(km)
        lengths[side] = per_kv
    allb = [x for v in lengths["base"].values() for x in v]
    allg = [x for v in lengths["gen"].values() for x in v]
    r["D"] = {"lengths": lengths, "total_base": sum(allb), "total_gen": sum(allg),
              "ratio_total": sum(allg) / sum(allb) if allb else None,
              "median_base": median(allb), "median_gen": median(allg),
              "ks": ks_2samp(allb, allg).statistic if allb and allg else None}

    # --- E. where the load and the generation are
    load_b = {n: s["load"] for n, s in bs.items()}
    load_g = defaultdict(float)
    cap_b = {n: sum(s["cap"].values()) for n, s in bs.items()}
    cap_g = defaultdict(float)
    for g, s in gs.items():
        load_g[key_of[g]] += s["load"]
        cap_g[key_of[g]] += sum(s["cap"].values())
    cell = l1["region_cell_deg"]
    cl_b, cl_g, cc_b, cc_g = defaultdict(float), defaultdict(float), defaultdict(float), defaultdict(float)
    for s in bs.values():
        c = cell_of(s, cell)
        cl_b[c] += s["load"]
        cc_b[c] += sum(s["cap"].values())
    for s in gs.values():
        c = cell_of(s, cell)
        cl_g[c] += s["load"]
        cc_g[c] += sum(s["cap"].values())
    cb, cg = weighted_centre(bs, lambda s: s["load"]), weighted_centre(gs, lambda s: s["load"])
    kb, kg = weighted_centre(bs, lambda s: sum(s["cap"].values())), weighted_centre(gs, lambda s: sum(s["cap"].values()))

    fuels = sorted({f for s in bs.values() for f in s["cap"]} | {f for s in gs.values() for f in s["cap"]})
    by_fuel = []
    for f in fuels:
        fb = {n: s["cap"].get(f, 0) for n, s in bs.items()}
        fg, rb, rg = defaultdict(float), defaultdict(float), defaultdict(float)
        for g, s in gs.items():
            fg[key_of[g]] += s["cap"].get(f, 0)
            rg[cell_of(s, cell)] += s["cap"].get(f, 0)
        for s in bs.values():
            rb[cell_of(s, cell)] += s["cap"].get(f, 0)
        if sum(fb.values()) + sum(fg.values()) >= 0.05:          # leave out fuels with no capacity on either side
            by_fuel.append((f, sum(fb.values()), sum(fg.values()), share_overlap(fb, fg), share_overlap(rb, rg)))

    # same-fuel plant nearby, in both directions (capacity-weighted)
    def near_same_fuel(src, dst):
        ok = tot = 0.0
        for s in src.values():
            for f, mw in s["cap"].items():
                if mw <= 0 or s["lat"] is None:
                    continue
                tot += mw
                d = [S.site_km(s, t) for t in dst.values() if t["cap"].get(f, 0) > 0 and t["lat"] is not None]
                if d and min(d) <= opts["max_km"]:
                    ok += mw
        return pct(ok, tot)

    r["E"] = {"load_site": share_overlap(load_b, load_g), "load_cell": share_overlap(cl_b, cl_g),
              "cap_site": share_overlap(cap_b, cap_g), "cap_cell": share_overlap(cc_b, cc_g),
              "load_centre_km": grid_io.haversine_km(*cb, *cg) if cb and cg else None,
              "cap_centre_km": grid_io.haversine_km(*kb, *kg) if kb and kg else None,
              "gen_near_base": near_same_fuel(gs, bs), "base_near_gen": near_same_fuel(bs, gs),
              "by_fuel": by_fuel, "load_b": load_b, "load_g": load_g, "cap_b": cap_b, "cap_g": cap_g,
              "tot_load": (sum(load_b.values()), sum(load_g.values())),
              "tot_cap": (sum(cap_b.values()), sum(cap_g.values())), "cell": cell}

    # --- F. network shape at comparable voltages
    Gb = site_graph(bs, bc_full)                       # the whole baseline network, as it is
    Gg = site_graph(gs, S.line_corridors(gen, g_sob, min_kv=min_kv)[0])
    sb, sg = graph_stats(Gb), graph_stats(Gg)
    top = 5
    hubs_b = sorted(sb.get("betweenness", {}), key=lambda n: -sb["betweenness"][n])[:top]
    hubs_g = sorted(sg.get("betweenness", {}), key=lambda n: -sg["betweenness"][n])[:top]
    xs, ys = [], []
    for n in sorted(covered):
        if n in Gb and n in G2:
            xs.append(Gb.degree(n))
            ys.append(G2.degree(n))
    rho = spearmanr(xs, ys).statistic if len(xs) >= 3 else None
    r["F"] = {"base": sb, "gen": sg, "hubs_b": hubs_b, "hubs_g": hubs_g,
              "hub_overlap": len(set(hubs_b) & {key_of[h] for h in hubs_g}), "top": top,
              "degree_rho": rho, "degree_n": len(xs)}
    return r


# ----------------------------------------------------------------------
# Scorecard
# ----------------------------------------------------------------------
# The headline numbers, each with a reading-aid band and a one-line meaning.
# In:
#   r - results from compare
# Out:
#   list of {"name", "value", "band", "meaning"}
def scorecard(r):
    A, C, D, E, F = r["A"], r["C"], r["D"], r["E"], r["F"]

    def row(name, value, kind, text, meaning):
        return {"name": name, "value": text, "band": band(value, kind), "meaning": meaning}

    return [
        row("Generated substations matched", A["pct_matched"], "pct", fmt(A["pct_matched"], 0, "%"),
            f"generated sites within {r['opts']['max_km']:g} km of a baseline site"),
        row("Baseline substations covered", A["pct_covered"], "pct", fmt(A["pct_covered"], 0, "%"),
            f"baseline sites at >= {r['min_kv']:g} kV inside the generated grid's area that some generated site "
            f"was matched to ({len(A['outside'])} more lie outside that area)"),
        row("Matches at the same spot", A["pct_within_1km"], "pct", fmt(A["pct_within_1km"], 0, "%"),
            f"matched sites within 1 km (median distance {fmt(A['median_km'], 1, ' km')})"),
        row("Baseline corridors reproduced", C["recall"], "pct", fmt(C["recall"], 0, "%"),
            f"{len(C['shared'])} of {len(C['bc'])} baseline corridors (>= {r['min_kv']:g} kV, inside the generated "
            "grid's area) also in the generated grid"),
        row("Generated corridors that exist in baseline", C["precision"], "pct", fmt(C["precision"], 0, "%"),
            f"{len(C['shared'])} of {len(C['gc'])} generated corridors"),
        row("Baseline corridors reproduced or bypassed", C["recall_2hop"], "pct", fmt(C["recall_2hop"], 0, "%"),
            "as above, also counting missing corridors whose two ends are 2 corridors apart in the generated grid"),
        row("Total line length (generated / baseline)", D["ratio_total"], "ratio", fmt(D["ratio_total"], 2),
            f"{fmt(D['total_gen'], 0, ' km')} vs {fmt(D['total_base'], 0, ' km')}, straight-line"),
        row("Load in the same substations", E["load_site"], "pct", fmt(E["load_site"], 0, "%"),
            "overlap of each grid's load shares, substation by substation"),
        row("Load in the same regions", E["load_cell"], "pct", fmt(E["load_cell"], 0, "%"),
            f"same, using {E['cell']:g}-degree squares instead of substations"),
        row("Generation in the same substations", E["cap_site"], "pct", fmt(E["cap_site"], 0, "%"),
            "overlap of each grid's capacity shares, substation by substation"),
        row("Generated capacity near a same-fuel baseline plant", E["gen_near_base"], "pct",
            fmt(E["gen_near_base"], 0, "%"), f"MW within {r['opts']['max_km']:g} km of a baseline site with that fuel"),
        row("Connection counts agree (rank correlation)", F["degree_rho"], "rho", fmt(F["degree_rho"], 2),
            f"Spearman rho of corridors per site, over {F['degree_n']} matched sites"),
        row(f"Top-{F['top']} hubs in common", pct(F["hub_overlap"], F["top"]), "pct", f"{F['hub_overlap']} of {F['top']}",
            "sites that the most paths pass through (betweenness), after matching"),
    ]


# ----------------------------------------------------------------------
# Output files
# ----------------------------------------------------------------------
# Writes the CSV tables.
# In:
#   r - results from compare
#   folder - the output folder
# Out:
#   list of file names written
def write_tables(r, folder):
    bs, gs, match, key_of = r["bs"], r["gs"], r["match"], r["key_of"]
    A, C, D, E, F = r["A"], r["C"], r["D"], r["E"], r["F"]
    files = []
    write_csv(os.path.join(folder, "site_matches.csv"),
              ["generated_site", "lat", "lon", "highest_kV", "load_MW", "capacity_MW", "baseline_site", "km",
               "how", "name_agrees"],
              [[g, fmt(s["lat"], 5), fmt(s["lon"], 5), f"{max(s['kvs']):g}", fmt(s["load"], 1),
                fmt(sum(s["cap"].values()), 1), match[g]["match"] or "", fmt(match[g]["km"], 2), match[g]["how"],
                match[g]["name_agrees"]] for g, s in gs.items()])
    files.append("site_matches.csv")
    write_csv(os.path.join(folder, "baseline_sites.csv"),
              ["baseline_site", "lat", "lon", "highest_kV", "comparable_voltage", "generated_sites_matched",
               "load_MW_baseline", "load_MW_generated", "capacity_MW_baseline", "capacity_MW_generated",
               "corridors_baseline", "corridors_generated"],
              [[n, fmt(s["lat"], 5), fmt(s["lon"], 5), f"{max(s['kvs']):g}", n in A["comparable"],
                "; ".join(A["by_base"].get(n, [])), fmt(s["load"], 1), fmt(E["load_g"].get(n, 0), 1),
                fmt(E["cap_b"][n], 1), fmt(E["cap_g"].get(n, 0), 1),
                sum(1 for k in C["bc"] if n in k), sum(1 for k in C["gc"] if n in k)] for n, s in bs.items()])
    files.append("baseline_sites.csv")
    rows = []
    for k in sorted(set(C["bc"]) | set(C["gc"])):
        b, g = C["bc"].get(k), C["gc"].get(k)
        status = ("in both" if b and g else
                  "baseline only (bypassed within 2 corridors)" if k in C["detour"] else
                  "baseline only" if b else "generated only")
        rows.append([k[0], k[1], status, b["circuits"] if b else 0,
                     "/".join(f"{v:g}" for v in sorted(b["kvs"])) if b else "",
                     g["circuits"] if g else 0, "/".join(f"{v:g}" for v in sorted(g["kvs"])) if g else ""])
    write_csv(os.path.join(folder, "corridors.csv"),
              ["site_a", "site_b", "status", "baseline_circuits", "baseline_kV", "generated_circuits", "generated_kV"],
              rows)
    files.append("corridors.csv")
    kvs = sorted(set(D["lengths"]["base"]) | set(D["lengths"]["gen"]), reverse=True)
    write_csv(os.path.join(folder, "line_lengths_by_kv.csv"),
              ["kV", "lines_baseline", "km_baseline", "median_km_baseline", "lines_generated", "km_generated",
               "median_km_generated"],
              [[f"{kv:g}", len(D["lengths"]["base"].get(kv, [])), fmt(sum(D["lengths"]["base"].get(kv, [])), 1),
                fmt(median(D["lengths"]["base"].get(kv, [])), 1), len(D["lengths"]["gen"].get(kv, [])),
                fmt(sum(D["lengths"]["gen"].get(kv, [])), 1), fmt(median(D["lengths"]["gen"].get(kv, [])), 1)]
               for kv in kvs])
    files.append("line_lengths_by_kv.csv")
    keys = ["sites", "corridors", "mean_degree", "max_degree", "max_degree_site", "pct_degree_1", "clustering",
            "islands", "largest_island_pct", "diameter_hops", "mean_path_hops", "bridges", "pct_bridges", "cut_sites"]
    write_csv(os.path.join(folder, "graph_metrics.csv"), ["metric", "baseline", "generated"],
              [[k, F["base"].get(k, ""), F["gen"].get(k, "")] for k in keys])
    files.append("graph_metrics.csv")
    return files


# Draws the corridor map: shared corridors in black, baseline-only in blue, generated-only in orange.
# In:
#   r - results from compare
#   path - where to save the HTML file
#   labels - (baseline label, generated label)
# Out:
#   True if the map was written, False if folium is not installed
def write_map(r, path, labels):
    try:
        import folium
        from plot_grid_comparison import add_basemaps   # same background maps as the original tool (Esri grey)
    except ImportError:
        return False
    bs, gs, C, match = r["bs"], r["gs"], r["C"], r["match"]
    pos = {n: (s["lat"], s["lon"]) for n, s in bs.items() if s["lat"] is not None}
    gpos = {n: (s["lat"], s["lon"]) for n, s in gs.items() if s["lat"] is not None}
    lat = [p[0] for p in pos.values()]
    lon = [p[1] for p in pos.values()]
    m = folium.Map(location=[sum(lat) / len(lat), sum(lon) / len(lon)], zoom_start=7, tiles=None)
    add_basemaps(m)                                     # Esri light grey (default), OpenStreetMap, place labels
    groups = {k: folium.FeatureGroup(name=v) for k, v in (
        ("shared", "Corridors in both grids"), ("base", f"Only in {labels[0]}"),
        ("gen", f"Only in {labels[1]}"), ("bsite", f"{labels[0]} substations"),
        ("gsite", f"{labels[1]} substations"), ("offset", "Generated site -> matched baseline site"))}

    # generated-only corridors are drawn between the generated sites' own positions
    rep = {}
    for g, mm in match.items():
        rep.setdefault(mm["match"] or f"[unmatched] {g}", g)
    for k in set(C["bc"]) | set(C["gc"]):
        if k in C["shared"]:
            pts, col, w, grp, dash = [pos.get(k[0]), pos.get(k[1])], COLOR["shared"], 3, "shared", None
        elif k in C["bc"]:
            pts, col, w, grp = [pos.get(k[0]), pos.get(k[1])], COLOR["baseline"], 3, "base"
            dash = "6,6" if k in C["detour"] else None
        else:
            pts, col, w, grp, dash = [gpos.get(rep.get(k[0])), gpos.get(rep.get(k[1]))], COLOR["generated"], 3, "gen", None
        if None in pts:
            continue
        tip = f"{k[0]} - {k[1]}" + (" (bypassed within 2 corridors)" if k in C["detour"] else "")
        folium.PolyLine(pts, color=col, weight=w, opacity=0.85, dash_array=dash, tooltip=tip).add_to(groups[grp])
    for n, p in pos.items():
        folium.CircleMarker(p, radius=4, color=COLOR["baseline"], fill=True, fill_opacity=0.9,
                            tooltip=f"{labels[0]}: {n}").add_to(groups["bsite"])
    for g, p in gpos.items():
        mm = match[g]
        folium.CircleMarker(p, radius=3, color=COLOR["generated"], fill=True, fill_opacity=0.9,
                            tooltip=f"{labels[1]}: {g} -> {mm['match'] or 'unmatched'}"
                                    + (f" ({mm['km']:.1f} km)" if mm["km"] is not None else "")).add_to(groups["gsite"])
        if mm["match"] and mm["km"] and mm["km"] > 1 and mm["match"] in pos:
            folium.PolyLine([p, pos[mm["match"]]], color=COLOR["generated"], weight=1, dash_array="2,4",
                            opacity=0.8).add_to(groups["offset"])
    for grp in groups.values():
        grp.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    m.save(path)
    return True


# Writes the plain-language report.
# In:
#   cfg - the config
#   base - the baseline grid
#   gen - the generated grid
#   r - results from compare
#   scores - the scorecard (from scorecard)
#   path - where to write
#   map_written - whether corridor_map.html was written
# Out:
#   nothing (writes the file)
def write_report(cfg, base, gen, r, scores, path, map_written):
    A, B, C, D, E, F = r["A"], r["B"], r["C"], r["D"], r["E"], r["F"]
    bl, gl = base["label"], gen["label"]
    kv = f"{r['min_kv']:g} kV"
    out = [f"# Level 1: geometry and topology ({cfg.get('country', '')}): {bl} vs. {gl}", "",
           "This level asks whether the generated grid puts its substations, lines, load and generation in the "
           "same places as the baseline, and connects them the same way. No electrical data (impedances, ratings) "
           "is used yet; that is Level 2.", "",
           f"* **Baseline:** {bl} (`{os.path.basename(base['case'])}`). **Generated:** {gl} "
           f"(`{os.path.basename(gen['case'])}`).",
           f"* **Comparable voltages:** lines at {kv} and above, the lowest line voltage both grids model. "
           f"(All-voltage figures are given where they differ.)",
           f"* **Matching:** each generated substation is matched to the nearest baseline substation; a "
           f"same-named one wins a near tie. Matches farther than {r['opts']['max_km']:g} km are not made. "
           "The full list is in `site_matches.csv`.",
           "* The baseline is a validated synthetic model, not the real grid; agreement with it means "
           "\"as realistic as the validated model\", not \"identical to reality\".", "",
           "## Scorecard", "",
           "The bands (high / moderate / low) are only a reading aid, not a published standard: for percentages "
           "high is 80% or more and low is under 50%; for ratios high is within 10% of 1 and low is more than 30% "
           "away; for correlations high is 0.7 or more and low is under 0.4.", ""]
    out += md_table(["Check", "Result", "Agreement", "What it means"],
                    [[s["name"], s["value"], s["band"], s["meaning"]] for s in scores], "lrll")

    # A
    out += ["", "## 1. Substations: are they in the same places?", "",
            f"The generated grid has {A['n_gen']} substations (sites); {A['n_matched']} of them "
            f"({fmt(A['pct_matched'], 0, '%')}) lie within {r['opts']['max_km']:g} km of a baseline site and were "
            f"matched. The median distance to the matched site is {fmt(A['median_km'], 1, ' km')}; "
            f"{fmt(A['pct_within_1km'], 0, '%')} are within 1 km and {fmt(A['pct_within_5km'], 0, '%')} within 5 km. "
            f"The names agree for {fmt(A['pct_name_agrees'], 0, '%')} of the matches.", "",
            f"The baseline has {A['n_base']} sites, of which {A['n_comparable_all']} have equipment at {kv} or above. "
            f"{len(A['outside'])} of these lie outside the generated grid's area (the outline around its "
            f"substations, widened by {r['opts']['max_km']:g} km), for example in a neighbouring country it does not "
            f"model: {', '.join(A['outside']) or 'none'}. Sites outside the area hold "
            f"{fmt(A['pct_load_outside'], 0, '%')} of the baseline load.", "",
            f"Of the {A['n_comparable']} sites inside the area, {A['n_covered']} ({fmt(A['pct_covered'], 0, '%')}) "
            f"have at least one generated site matched to them ({fmt(A['pct_covered_all'], 0, '%')} if the sites "
            f"outside the area are counted too). The covered sites hold {fmt(A['pct_load_covered'], 0, '%')} of the "
            "baseline load.", ""]
    if A["uncovered"]:
        out += [f"**Baseline sites at {kv}+ inside the area with no generated counterpart ({len(A['uncovered'])}):** "
                + ", ".join(A["uncovered"]) + ".", ""]
    if A["unmatched"]:
        out += [f"**Generated sites with no baseline site within {r['opts']['max_km']:g} km:** "
                + ", ".join(f"{g} ({r['match'][g]['how']})" for g in A["unmatched"]) + ".", ""]
    if A["merged"]:
        out += ["**Baseline sites that several generated sites were matched to** (the generated grid splits "
                "one baseline site, or places two sites close together):", ""]
        out += md_table(["Baseline site", "Generated sites (distance)"],
                        [[b, "; ".join(f"{g} ({fmt(r['match'][g]['km'], 1)} km)" for g in gl_)]
                         for b, gl_ in sorted(A["merged"].items())], "ll")
        out.append("")
    far = sorted((g for g in r["match"] if r["match"][g]["match"] and (r["match"][g]["km"] or 0) > 5),
                 key=lambda g: -r["match"][g]["km"])
    if far:
        out += ["**Matches more than 5 km apart** (check these first; the generated site may be misplaced or "
                "may be a site the baseline does not have):", ""]
        out += md_table(["Generated site", "Matched baseline site", "km", "How matched"],
                        [[g, r["match"][g]["match"], fmt(r["match"][g]["km"], 1), r["match"][g]["how"]] for g in far],
                        "llrl")
        out.append("")
    out += [f"**Highest voltage at matched sites:** the same in {fmt(B['pct_same_top_kv'], 0, '%')} of matches.", ""]
    out += md_table(["Baseline highest kV", "Generated highest kV", "Matched sites"],
                    [[f"{a:g}", f"{b:g}", n] for (a, b), n in sorted(B["pairs"].items(), reverse=True)], "rrr")

    # C
    out += ["", f"## 2. Corridors: are the same places connected? ({kv}+)", "",
            "A corridor is the connection between two substations; parallel circuits count once. Generated "
            "corridors are written in baseline names using the matches above.", "",
            f"* Inside the generated grid's area the baseline has {len(C['bc'])} corridors ({C['n_outside']} more "
            f"reach sites outside it), and the generated grid has {len(C['gc'])}. "
            f"**{len(C['shared'])} are in both**: {fmt(C['recall'], 0, '%')} of the baseline's and "
            f"{fmt(C['precision'], 0, '%')} of the generated grid's.",
            f"* Of the {len(C['bc']) - len(C['shared'])} baseline corridors the generated grid lacks, "
            f"{len(C['detour'])} are bypassed: their two ends are joined through one intermediate substation. "
            f"Counting those, {fmt(C['recall_2hop'], 0, '%')} of baseline corridors are reproduced or bypassed.",
            f"* Where a corridor is in both grids, it has the same voltage in {fmt(C['pct_same_kv'], 0, '%')} of "
            f"cases and the same number of circuits in {fmt(C['pct_same_circuits'], 0, '%')}.",
            f"* {C['gen_unmatched_end']} generated corridors touch an unmatched site, and {C['gen_internal']} "
            "generated lines join two generated sites that matched the same baseline site (not counted as corridors).",
            f"* At all voltages and with no area limit: {C['all_kv']['shared']} of the baseline's "
            f"{C['all_kv']['base']} corridors are among the generated grid's {C['all_kv']['gen']}.", "",
            "Every corridor and its status is in `corridors.csv`"
            + ("; `corridor_map.html` draws them (black = in both, blue = baseline only, dashed blue = bypassed, "
               "orange = generated only)." if map_written else "."), ""]

    # D
    out += [f"## 3. Line lengths ({kv}+)", "",
            "Lengths are straight-line distances between the two ends (real routes are longer, but both grids are "
            "measured the same way).", ""]
    kvs = sorted(set(D["lengths"]["base"]) | set(D["lengths"]["gen"]), reverse=True)
    out += md_table(["Voltage", f"{bl} lines", f"{bl} km", "median km", f"{gl} lines", f"{gl} km", "median km"],
                    [[f"{k:g} kV", len(D["lengths"]["base"].get(k, [])), fmt(sum(D["lengths"]["base"].get(k, [])), 0),
                      fmt(median(D["lengths"]["base"].get(k, [])), 1), len(D["lengths"]["gen"].get(k, [])),
                      fmt(sum(D["lengths"]["gen"].get(k, [])), 0), fmt(median(D["lengths"]["gen"].get(k, [])), 1)]
                     for k in kvs] +
                    [["**All**", sum(len(v) for v in D["lengths"]["base"].values()), fmt(D["total_base"], 0),
                      fmt(D["median_base"], 1), sum(len(v) for v in D["lengths"]["gen"].values()),
                      fmt(D["total_gen"], 0), fmt(D["median_gen"], 1)]], "lrrrrrr")
    out += ["", f"The largest gap between the two length distributions (Kolmogorov-Smirnov statistic) is "
            f"{fmt(D['ks'], 2)} (0 = identical, 1 = no overlap).", ""]

    # E
    out += ["## 4. Load and generation: are they in the same places?", "",
            "Each grid's load is turned into shares (percent of its own total), so a different national total does "
            "not count against it. The overlap is the share both grids put in the same place: 100% means the same "
            "spatial pattern.", "",
            f"* Total load: {fmt(E['tot_load'][0], 0)} MW ({bl}) vs {fmt(E['tot_load'][1], 0)} MW ({gl}). "
            f"Total generating capacity: {fmt(E['tot_cap'][0], 0)} MW vs {fmt(E['tot_cap'][1], 0)} MW.",
            f"* Load overlap: {fmt(E['load_site'], 0, '%')} substation by substation, "
            f"{fmt(E['load_cell'], 0, '%')} by {E['cell']:g}-degree region. The load-weighted centres are "
            f"{fmt(E['load_centre_km'], 0, ' km')} apart.",
            f"* Generation overlap: {fmt(E['cap_site'], 0, '%')} substation by substation, "
            f"{fmt(E['cap_cell'], 0, '%')} by region; the capacity-weighted centres are "
            f"{fmt(E['cap_centre_km'], 0, ' km')} apart.",
            f"* {fmt(E['gen_near_base'], 0, '%')} of the generated grid's capacity is within "
            f"{r['opts']['max_km']:g} km of a baseline site with the same fuel; {fmt(E['base_near_gen'], 0, '%')} of "
            "the baseline's capacity has a same-fuel generated plant that close.", ""]
    out += md_table(["Fuel", f"{bl} MW", f"{gl} MW", "Same-substation overlap", "Same-region overlap"],
                    [[f, fmt(b, 0 if b >= 1 or b == 0 else 1), fmt(g, 0 if g >= 1 or g == 0 else 1),
                      fmt(o, 0, "%"), fmt(o2, 0, "%")] for f, b, g, o, o2 in E["by_fuel"]], "lrrrr")
    one_sided = [(f, b, g) for f, b, g, _, _ in E["by_fuel"] if (b < 1) != (g < 1)]
    if one_sided:
        out += ["", "Fuels with 1 MW or more in only one grid: "
                + ", ".join(f"{f} ({fmt(max(b, g), 0)} MW, {bl if b >= 1 else gl} only)" for f, b, g in one_sided)
                + ". This often means the two files label the same plants differently (e.g. a gas plant that can "
                "also burn oil); compare the plant names in the two case files before reading it as a real difference."]
    top = sorted(E["cap_b"], key=lambda n: -E["cap_b"][n])[:10]
    out += ["", "Largest baseline generation sites and what the generated grid has there:", ""]
    out += md_table(["Baseline site", f"{bl} MW", f"{gl} MW", "Generated sites matched here"],
                    [[n, fmt(E["cap_b"][n], 0), fmt(E["cap_g"].get(n, 0), 0), "; ".join(A["by_base"].get(n, [])) or "none"]
                     for n in top if E["cap_b"][n] > 0], "lrrl")
    out += ["", "Per-site load and generation for both grids are in `baseline_sites.csv`.", ""]

    # F
    sb, sg = F["base"], F["gen"]
    out += [f"## 5. Network shape ({kv}+)", "",
            "Each substation is a point and each corridor a link. These numbers describe how the network is "
            "wired, independent of where it is. Each grid is measured whole, in its own substations (the "
            "baseline including any sites outside the generated grid's area).", ""]
    rows = [("Substations with lines", "sites", 0), ("Corridors", "corridors", 0),
            ("Average corridors per substation", "mean_degree", 2), ("Most corridors at one substation", "max_degree", 0),
            ("Substations at the end of a single corridor (%)", "pct_degree_1", 0),
            ("Clustering (how often two neighbours are also linked)", "clustering", 2),
            ("Separate islands", "islands", 0), ("Largest island (% of substations)", "largest_island_pct", 0),
            ("Longest shortest route (corridors)", "diameter_hops", 0),
            ("Average route length (corridors)", "mean_path_hops", 1),
            ("Corridors whose loss splits the network", "bridges", 0),
            ("... as % of corridors", "pct_bridges", 0),
            ("Substations whose loss splits the network", "cut_sites", 0)]
    out += md_table(["Measure", bl, gl],
                    [[lab, fmt(sb.get(k), nd) if isinstance(sb.get(k), (int, float)) else sb.get(k, "n/a"),
                      fmt(sg.get(k), nd) if isinstance(sg.get(k), (int, float)) else sg.get(k, "n/a")]
                     for lab, k, nd in rows] +
                    [["Busiest substation", sb.get("max_degree_site", "n/a"),
                      f"{sg.get('max_degree_site', 'n/a')} (= {r['key_of'].get(sg.get('max_degree_site'), '?')})"]],
                    "lrr")
    degs = sorted(set(sb.get("degree_counts", {})) | set(sg.get("degree_counts", {})))
    out += ["", "How many substations have 1, 2, 3, ... corridors:", ""]
    out += md_table(["Corridors"] + [str(d) for d in degs],
                    [[bl] + [sb["degree_counts"].get(d, 0) for d in degs],
                     [gl] + [sg["degree_counts"].get(d, 0) for d in degs]], "l" + "r" * len(degs))
    out += ["", f"**Hubs** (the {F['top']} substations most routes pass through):", ""]
    out += md_table(["Rank", bl, gl + " (matched baseline site)"],
                    [[i + 1, F["hubs_b"][i] if i < len(F["hubs_b"]) else "",
                      (f"{F['hubs_g'][i]} ({r['key_of'][F['hubs_g'][i]]})" if i < len(F["hubs_g"]) else "")]
                     for i in range(F["top"])], "rll")
    out += ["", f"{F['hub_overlap']} of the {F['top']} hubs are the same site in both grids. Over the "
            f"{F['degree_n']} matched substations, the number of corridors per substation has a rank correlation "
            f"of {fmt(F['degree_rho'], 2)} between the grids (1 = the same order).", "",
            "## How to read this", "",
            "* Low corridor agreement with high substation agreement means the generated grid has the right "
            "places but wires them differently; the bypass figure shows whether it at least connects the same "
            "neighbourhoods.",
            "* A matched pair far apart, or a baseline site with no counterpart, is worth checking by name and "
            "map before drawing conclusions: the generated grid's names and positions come from public data and "
            "are not always right.",
            "* Agreement here is necessary but not sufficient for realism: Levels 2 to 7 check whether the same "
            "places also behave the same electrically."]
    out += summary_section(plain_summary(r, scores, bl, gl))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


# ----------------------------------------------------------------------
# Plain-language summary
# ----------------------------------------------------------------------
# Writes the one-paragraph summary at the end of the report, from the results.
# In:
#   r - results from compare
#   scores - the scorecard (from scorecard)
#   bl - the baseline grid's label
#   gl - the generated grid's label
# Out:
#   the paragraph, as text
def plain_summary(r, scores, bl, gl):
    A, C, D, E, F = r["A"], r["C"], r["D"], r["E"], r["F"]
    kv = f"{r['min_kv']:g} kV"
    place = min(A["pct_matched"] or 0, A["pct_covered"] or 0)
    parts = [
        f"{gl} places its substations {pct_word(place)} where {bl} has them: "
        f"{A['n_matched']} of its {A['n_gen']} substations sit on or near a {bl} substation (half of them within "
        f"{fmt(A['median_km'], 1)} km), and it has a counterpart for {fmt(A['pct_covered'], 0, '%')} of the {bl} "
        f"substations in the area it models.",
        f"The wiring between those places agrees {pct_word(C['recall'])}: only {fmt(C['recall'], 0, '%')} of {bl}'s "
        f"direct connections ({kv} and above) also exist in {gl} ({fmt(C['recall_2hop'], 0, '%')} if a one-stop "
        f"detour counts), and {fmt(C['precision'], 0, '%')} of {gl}'s connections exist in {bl}."]
    if D["median_base"] and D["median_gen"]:
        parts.append(f"{gl}'s lines are typically {ratio_words(D['median_gen'] / D['median_base'], 'longer', 'shorter')} "
                     f"(median {fmt(D['median_gen'], 0)} km against {fmt(D['median_base'], 0)} km), and its network has "
                     f"{ratio_words(D['ratio_total'], 'more', 'less')} line length in total.")
    parts.append(f"Load is spread {pct_word(E['load_cell'])} like {bl}'s at the regional level "
                 f"({fmt(E['load_cell'], 0, '%')} overlap) and generation {pct_word(E['cap_cell'])} "
                 f"({fmt(E['cap_cell'], 0, '%')}).")
    big = [(f, o2) for f, b, g, _, o2 in E["by_fuel"] if b >= 0.1 * E["tot_cap"][0] and o2 is not None]
    if len(big) >= 2:
        best, worst = max(big, key=lambda x: x[1]), min(big, key=lambda x: x[1])
        parts.append(f"By fuel, {best[0]} plants are in {'the same' if best[1] >= 80 else 'similar'} regions "
                     f"({fmt(best[1], 0, '%')}) but {worst[0]} plants much less so ({fmt(worst[1], 0, '%')}).")
    one_sided = [f for f, b, g, _, _ in E["by_fuel"] if (b < 1) != (g < 1) and max(b, g) >= 0.05 * E["tot_cap"][0]]
    if one_sided:
        parts.append(f"Part of the generation difference is labelling: {', '.join(one_sided)} appears in only one grid.")
    hub_b = F["hubs_b"][0] if F["hubs_b"] else None
    hub_in = hub_b in {r["key_of"][h] for h in F["hubs_g"]}
    parts.append(f"In overall shape the two networks are {'similar' if abs(F['base'].get('mean_degree', 0) - F['gen'].get('mean_degree', 0)) < 0.3 else 'different'} "
                 f"(about {fmt(F['base'].get('mean_degree'), 1)} and {fmt(F['gen'].get('mean_degree'), 1)} connections "
                 f"per substation), {F['hub_overlap']} of the {F['top']} most important hubs are the same, and "
                 f"{bl}'s main hub, {hub_b}, is {'also' if hub_in else 'not'} one of {gl}'s top {F['top']}.")
    # bottom line: strongest and weakest of the main themes
    themes = [("substation placement", min(A["pct_matched"] or 0, A["pct_covered"] or 0)),
              ("which places are connected", C["recall"] or 0),
              ("regional load", E["load_cell"] or 0), ("regional generation", E["cap_cell"] or 0)]
    strong = max(themes, key=lambda t: t[1])[0]
    weak = min(themes, key=lambda t: t[1])[0]
    parts.append(f"Bottom line: at this level {gl} is most like {bl} in {strong} and least like it in {weak}; "
                 "differences found at later levels (power flow, outages) may partly trace back to that.")
    return " ".join(parts)


# Runs Level 1 on a config.
# In:
#   config_path - path to the config file
# Out:
#   the output folder
def run(config_path):
    cfg, base, gen = grid_io.load_comparison(config_path)
    folder = level_dir(cfg, LEVEL)
    if gen is None:
        write_summary(folder, LEVEL, TITLE, "skipped", [],
                      "Needs a generated grid; this config has a baseline only.")
        print("Level 1 skipped: this config has no 'generated' grid (Level 1 compares two grids).")
        return folder
    for g in (base, gen):
        if len(g["bus_lat"]) < 0.5 * len(g["buses"]):
            write_summary(folder, LEVEL, TITLE, "skipped", [],
                          f"{g['label']} has coordinates for only {len(g['bus_lat'])} of {len(g['buses'])} buses.")
            print(f"Level 1 skipped: {g['label']} has coordinates for only {len(g['bus_lat'])} of "
                  f"{len(g['buses'])} buses; Level 1 needs bus positions for both grids.")
            return folder
    r = compare(cfg, base, gen)
    scores = scorecard(r)
    files = write_tables(r, folder)
    map_ok = write_map(r, os.path.join(folder, "corridor_map.html"), (base["label"], gen["label"]))
    if map_ok:
        files.append("corridor_map.html")
    write_report(cfg, base, gen, r, scores, os.path.join(folder, "level_1_report.md"), map_ok)
    files.insert(0, "level_1_report.md")
    A, C = r["A"], r["C"]
    write_summary(folder, LEVEL, TITLE, "done", scores, extra={
        "comparable_kv": r["min_kv"], "matching": r["opts"],
        "sites": {k: A[k] for k in ("n_gen", "n_matched", "n_base", "n_comparable", "n_covered", "median_km")},
        "corridors": {"baseline": len(C["bc"]), "generated": len(C["gc"]), "shared": len(C["shared"]),
                      "bypassed": len(C["detour"]), "all_voltages": C["all_kv"]}})
    files.append("summary.json")
    print(f"Level 1 ({TITLE}): {base['label']} vs. {gen['label']}, comparable voltages >= {r['min_kv']:g} kV")
    for s in scores:
        print(f"  {s['name']:52s} {s['value']:>10s}  {s['band']}")
    print(f"\nWrote to {folder}:")
    for f in files:
        print(f"  {f}")
    if not map_ok:
        print("  (corridor_map.html not written: install folium to get the map)")
    return folder


# Runs the script.
# In:
#   (nothing; reads the config path from the command line)
# Out:
#   nothing
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", help="path to a config JSON (e.g. configs/ghana.json)")
    run(ap.parse_args().config)


if __name__ == "__main__":
    main()
