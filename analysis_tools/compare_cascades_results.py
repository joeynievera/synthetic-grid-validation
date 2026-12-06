"""
compare_cascades_results.py
===========================
Compare the Cascades results of a baseline grid (e.g. Ghana_V3) and a generated
grid (e.g. Ghana_Auto): step 5 of the Ghana blackout study.

Usage (from the analysis_tools folder):

    python compare_cascades_results.py ^
        --cascades C:\\...\\ghana_blackout_simulation\\cascades ^
        --baseline Ghana_V3 --generated Ghana_Auto ^
        --reference inputs\\koomson2025_critical_components.csv

By default the newest Cascades_CFS_*.mat in Results\\<grid>\\ is used for each grid;
pass --baseline-result / --generated-result to pick another file.

What it does
------------
1. Splits every event's demand not served (DNS) into two parts:
   - the pre-contingency cut: load Cascades shed BEFORE any outage because the
     starting AC OPF could not be solved at that hour ("WARNING: Load shedding is
     performed at hour ..."). It is the same for every event in that hour, so it
     is taken as the smallest DNS of the hour's events.
   - the outage-caused DNS: everything above that cut.
2. Flags hours where most events "collapse" (lose the hour's entire demand).
   In practice these are AC power-flow non-convergence ("CORRECTIVE MEASURES
   UNSUCCESSFUL"), not physical blackouts, so they are left out of the rankings
   and risk curves (and reported separately). Threshold: --flag-collapse.
3. Ranks branches by Cascades' branch impact on DNS (lineDNSOccur, which already
   excludes the pre-contingency cut), summed over the kept hours. This is the
   metric in Koomson et al., Table II.
4. Puts both grids on common ground: every generated-grid bus is matched to the
   nearest baseline substation (names break ties between substations at the same
   site), so a branch becomes a corridor "Substation A - Substation B" or
   "Substation (transformer)". Corridor impacts are compared as a share of each
   grid's total, because the two grids carry different demand.
5. Writes a report (report.md), CSV tables and risk-curve plots to --out.

Inputs read from each Cascades case folder (10_Power_system\\<grid>\\):
System.m, coordinates.mat, hourlyDemandBus.mat, and refHC.mat (the hours that
were simulated; saved by full runs with cp.saveRef.HC = 1). refHC.mat is
overwritten by every full run, so the script checks that it is consistent with
the result file and warns if it is not.
"""
import argparse
import csv
import glob
import math
import os
import re

import numpy as np
import scipy.io
from scipy.stats import spearmanr

# Colours: categorical slots 1-2 of the validated reference palette (light mode).
COLOR = {"baseline": "#2a78d6", "generated": "#eb6834"}
INK, INK2, GRID, SURFACE = "#0b0b0b", "#5f5e5a", "#e4e3df", "#fcfcfb"

NAME_STOPWORDS = {"substation", "substaion", "sub", "station", "gridco", "power", "plant", "generating",
                  "hydro", "site", "the", "of", "and", "ii", "i", "iii", "bsp", "gs"}


# ----------------------------------------------------------------------
# Reading one Cascades case + result
# ----------------------------------------------------------------------
# Reads one table or one list of names from a System.m file.
# In:
#   text - the whole System.m as text
#   field - which one to read, e.g. 'bus' or 'busName'
#   kind - 'matrix' for a table of numbers, anything else for a list of names
# Out:
#   the table as a number array, or the names as a list of strings
def _matlab_block(text, field, kind="matrix"):
    if kind == "matrix":
        m = re.search(r"mpc\." + field + r"\s*=\s*\[(.*?)\];", text, re.S)
        rows = []
        for line in m.group(1).splitlines():
            data = line.split("%")[0].replace(";", " ").split()
            if data:
                rows.append([float(x) for x in data])
        return np.array(rows)
    m = re.search(r"mpc\." + field + r"\s*=\s*\{(.*?)\};", text, re.S)
    return [re.search(r"'((?:[^']|'')*)'", l).group(1).replace("''", "'")
            for l in m.group(1).splitlines() if "'" in l.split("%")[0]]


# Substation name from a bus name, by dropping the voltage.
# In:
#   bus_name - e.g. 'Tafo_161kV'
# Out:
#   e.g. 'Tafo'
def substation_of(bus_name):
    """'Tafo_161kV' -> 'Tafo' (the naming used in the converted cases)."""
    return re.sub(r"_\d+(\.\d+)?kV$", "", bus_name).strip()


# Voltage from a bus name.
# In:
#   bus_name - e.g. 'Tafo_161kV'
# Out:
#   e.g. '161' (as text), or '?' if the name has no voltage
def kv_of(bus_name):
    m = re.search(r"_(\d+(?:\.\d+)?)kV$", bus_name)
    return m.group(1) if m else "?"


# Finds the most recent Cascades results file for a grid.
# In:
#   cascades - the cascades folder
#   grid - the case name, e.g. 'Ghana_V3'
# Out:
#   the path of the newest Results/<grid>/Cascades_CFS_*.mat file
def newest_result(cascades, grid):
    files = glob.glob(os.path.join(cascades, "Results", grid, "Cascades_CFS_*.mat"))
    if not files:
        raise FileNotFoundError(f"no Cascades_CFS_*.mat in Results/{grid}")
    return max(files, key=os.path.getmtime)


# Loads everything about one grid's Cascades run, and checks that the files belong to the same run.
# In:
#   cascades - the cascades folder
#   grid - the case name, e.g. 'Ghana_V3'
#   result_path - a specific results file (default: the newest one)
# Out:
#   a dictionary with:
#     bus, branch, names, lon, lat - the grid as Cascades ran it
#     demand, hours - national hourly demand, and which hours were simulated
#     dns - demand lost in every event, [hour, contingency] in MW
#     impact, overload - damage and overload count per branch, [branch, hour]
#     grid, result, warnings - names, file used, and any consistency problems found
def load_case(cascades, grid, result_path=None):
    folder = os.path.join(cascades, "10_Power_system", grid)
    text = open(os.path.join(folder, "System.m"), encoding="utf-8").read()
    bus = _matlab_block(text, "bus")
    branch = _matlab_block(text, "branch")
    names = _matlab_block(text, "busName", "cell")
    coords = scipy.io.loadmat(os.path.join(folder, "coordinates.mat"))["coordinates"]   # bus, lon, lat
    demand = scipy.io.loadmat(os.path.join(folder, "hourlyDemandBus.mat"))["hourlyDemandBus"].sum(axis=0)
    hours = np.atleast_1d(scipy.io.loadmat(os.path.join(folder, "refHC.mat"), squeeze_me=True)["simHours"]).astype(int)

    result_path = result_path or newest_result(cascades, grid)
    r = scipy.io.loadmat(result_path, squeeze_me=True, struct_as_record=False)["cascadesResults"].cfsResults
    nH = len(hours)
    dns = np.asarray(r.dnsMw, dtype=float)
    if dns.size % nH:
        raise ValueError(f"{grid}: {dns.size} events cannot be split over {nH} hours from refHC.mat")
    dns = dns.reshape(nH, -1)                                   # [hour, contingency]
    impact = np.asarray(r.lineDNSOccur, dtype=float)            # [branch, hour]
    overload = np.asarray(r.lineFreOccur, dtype=float)

    # Consistency check between refHC.mat (hours) and the result file
    dem_h = demand[hours - 1]
    warnings = []
    if np.any(dns.max(axis=1) > dem_h * 1.001 + 1e-6) or impact.shape != (len(branch), nH):
        warnings.append("refHC.mat does not seem to belong to this result file (DNS exceeds the hour's demand "
                        "or the shapes differ). Rerun the full simulation or pass the matching files.")
    return {"grid": grid, "result": result_path, "bus": bus, "branch": branch, "names": names,
            "lon": coords[:, 1], "lat": coords[:, 2], "demand": demand, "hours": hours,
            "dns": dns, "impact": impact, "overload": overload, "warnings": warnings}


# ----------------------------------------------------------------------
# Per-hour decomposition
# ----------------------------------------------------------------------
# One row per simulated hour, splitting losses into 'cut before any outage' and 'caused by the outage'.
# In:
#   case - a run from load_case
#   flag_collapse - leave an hour out if more than this share of its events collapse
# Out:
#   rows - one dictionary per hour: demand, pre-contingency cut, events with outage losses, collapses, flagged
def hourly_table(case, flag_collapse):
    rows = []
    for i, hr in enumerate(case["hours"]):
        d = case["dns"][i]
        dem = case["demand"][hr - 1]
        pre = d.min()                                   # pre-contingency cut (same for every event)
        extra = np.clip(d - pre, 0, None)               # outage-caused DNS
        coll = d >= 0.999 * dem
        rows.append({"hour": int(hr), "demand_mw": dem, "load_vs_case": dem / case["bus"][:, 2].sum(),
                     "precut_mw": pre, "precut_pct": 100 * pre / dem,
                     "events": len(d), "events_any_dns": int((d > 0.01).sum()),
                     "events_outage_dns": int((extra > 0.01).sum()), "collapses": int(coll.sum()),
                     "outage_dns_sum_mw": extra.sum(), "flagged": coll.mean() > flag_collapse})
    return rows


# Adds up a grid's totals over the chosen hours.
# In:
#   case - a run from load_case
#   rows - its hourly table (from hourly_table)
#   keep - True/False per hour: which hours to include
# Out:
#   a dictionary of totals: events, events with losses, collapses, demand lost (all and outage-caused), ...
def summary(case, rows, keep):
    d = case["dns"][keep]
    pre = np.array([r["precut_mw"] for r in rows])[keep]
    extra = np.clip(d - pre[:, None], 0, None)
    n = d.size
    return {"events": n,
            "events_any_dns": int((d > 0.01).sum()),
            "events_outage_dns": int((extra > 0.01).sum()),
            "collapses": int(sum(r["collapses"] for r, k in zip(rows, keep) if k)),
            "hours": int(keep.sum()), "hours_precut": int((pre > 0.01).sum()),
            "total_dns_gw": d.sum() / 1e3, "precut_share": (pre[:, None] * np.ones_like(d)).sum() / max(d.sum(), 1e-9),
            "outage_dns_gw": extra.sum() / 1e3, "mean_outage_dns": extra.sum() / n,
            "max_outage_dns": extra.max(), "max_dns": d.max()}


# ----------------------------------------------------------------------
# Substations, matching and corridors
# ----------------------------------------------------------------------
# Distance between two points on Earth.
# In:
#   lat1 - latitude of the first point
#   lon1 - longitude of the first point
#   lat2 - latitude of the second point
#   lon2 - longitude of the second point
# Out:
#   the distance in km
def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(a))


# Splits a name into its meaningful words (drops words like 'substation' and very short words).
# In:
#   name - a bus name
# Out:
#   the set of meaningful words, lowercase
def name_tokens(name):
    toks = re.findall(r"[a-z]+", substation_of(name).lower())
    return {t for t in toks if t not in NAME_STOPWORDS and len(t) >= 4}


# Checks whether two names look like the same place.
# In:
#   gen_name - a bus name from the generated grid
#   base_sub - a substation name from the baseline grid
# Out:
#   True if they share a meaningful word, otherwise False
def names_agree(gen_name, base_sub):
    b = re.sub(r"[^a-z]", "", base_sub.lower())
    return any(b.startswith(t) or t.startswith(b) for t in name_tokens(gen_name) if len(b) >= 4)


# Lists the baseline grid's substations with the average position of their buses.
# In:
#   base - the baseline run (from load_case)
# Out:
#   {substation name: (latitude, longitude)}
def baseline_substations(base):
    subs = {}
    for i, n in enumerate(base["names"]):
        subs.setdefault(substation_of(n), []).append(i)
    return {s: (float(np.mean(base["lat"][ix])), float(np.mean(base["lon"][ix]))) for s, ix in subs.items()}


# Matches every generated-grid bus to the nearest baseline substation (names break ties).
# In:
#   gen - the generated run (from load_case)
#   subs - baseline substations (from baseline_substations)
#   max_km - buses farther than this from every substation stay unmatched
# Out:
#   out - one dictionary per bus: bus, name, matched substation, distance (km), and how it was matched
def match_buses(gen, subs, max_km):
    """Each generated-grid bus -> a baseline substation: nearest by distance; among
    substations within 1 km of the nearest, one whose name agrees wins."""
    out = []
    for i, n in enumerate(gen["names"]):
        d = sorted((haversine_km(gen["lat"][i], gen["lon"][i], la, lo), s) for s, (la, lo) in subs.items())
        dmin = d[0][0]
        if dmin > max_km:
            out.append({"bus": i + 1, "name": n, "match": f"[unmatched] {substation_of(n)}", "km": dmin,
                        "how": f"nearest baseline substation is {d[0][1]} at {dmin:.1f} km"})
            continue
        near = [(km, s) for km, s in d if km <= dmin + 1.0]
        named = [(km, s) for km, s in near if names_agree(n, s)]
        km, s = (named or near)[0]
        how = "name + location" if named else ("location only" if len(near) == 1 else
                                               f"location; tie with {', '.join(x for _, x in near[1:])}")
        out.append({"bus": i + 1, "name": n, "match": s, "km": km, "how": how})
    return out


# Groups branches into corridors. A corridor = the connection between two substations;
# parallel lines share one corridor.
# In:
#   case - a run from load_case
#   sub_of_bus - the substation of each bus, in bus order
# Out:
#   labels - the corridor name of each branch
#   groups - {corridor name: [branch indexes]}
def corridors(case, sub_of_bus):
    """Branch -> corridor label, and corridor -> list of branch indices."""
    labels, groups = [], {}
    for k, row in enumerate(case["branch"]):
        f, t = int(row[0]), int(row[1])
        a, b = sub_of_bus[f - 1], sub_of_bus[t - 1]
        is_x = row[8] != 0
        if a == b:
            lab = f"{a} (transformer)" if is_x else f"{a} (internal line)"
        else:
            lab = " - ".join(sorted((a, b)))
        labels.append(lab)
        groups.setdefault(lab, []).append(k)
    return labels, groups


# Adds up each branch's damage over the kept hours and ranks the branches.
# In:
#   case - a run from load_case
#   keep - True/False per hour: which hours to include
# Out:
#   s - each branch's total damage (MW)
#   a dictionary {branch index: rank}, for branches with any damage
def branch_ranking(case, keep):
    s = case["impact"][:, keep].sum(axis=1)
    order = np.argsort(-s, kind="stable")
    return s, {int(k): r + 1 for r, k in enumerate(order) if s[k] > 0}


# ----------------------------------------------------------------------
# Plot
# ----------------------------------------------------------------------
# Draws the risk curves: for each grid, the share of events that lost at least x MW.
# In:
#   path - where to save the PNG
#   series - {'outage': [...], 'raw': [...]}, each a list of (role, label, DNS of every event)
#   title - the chart title
# Out:
#   nothing (saves the chart)
def plot_ccdf(path, series, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), facecolor=SURFACE)
    panels = [("outage", "Outage-caused DNS (pre-contingency cut removed)"), ("raw", "DNS as reported by Cascades")]
    for ax, (key, sub) in zip(axes, panels):
        ax.set_facecolor(SURFACE)
        for role, label, values in series[key]:
            v = np.sort(values[values > 0.01])
            if v.size == 0:
                continue
            n_all = values.size
            p = (v.size - np.arange(v.size)) / n_all           # P(DNS >= x) over ALL events
            ax.step(v, p, where="post", color=COLOR[role], lw=2, label=label)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(left=1)                               # losses below 1 MW are negligible
        ax.set_xlabel("Demand not served, MW", color=INK2, fontsize=9)
        ax.set_ylabel("Share of events with DNS at least x", color=INK2, fontsize=9)
        ax.set_title(sub, color=INK, fontsize=10, loc="left")
        ax.grid(True, which="major", color=GRID, lw=0.8); ax.set_axisbelow(True)
        for s in ax.spines.values():
            s.set_color(GRID)
        ax.tick_params(colors=INK2, labelsize=8)
        ax.legend(frameon=False, fontsize=8.5, labelcolor=INK, loc="lower left")
    fig.suptitle(title, color=INK, fontsize=11, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(path, dpi=160, facecolor=SURFACE)
    plt.close(fig)


# ----------------------------------------------------------------------
# Report helpers
# ----------------------------------------------------------------------
# Saves a list of rows as a CSV file.
# In:
#   path - where to save it
#   rows - a list of dictionaries, one per row
# Out:
#   nothing (writes the file; does nothing if rows is empty)
def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


# Builds a Markdown table for report.md.
# In:
#   header - the column names
#   rows - the rows, each a list of values
# Out:
#   the table as Markdown text
def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


# Formats a number with thousands separators.
# In:
#   x - the number
#   nd - decimals to show
# Out:
#   e.g. 12345.6 -> '12,346'
def fmt(x, nd=0):
    return f"{x:,.{nd}f}"


# Runs the whole comparison.
# In:
#   (nothing; reads the options from the command line)
# Out:
#   nothing (writes report.md, the CSV tables and risk_curves.png to the output folder)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cascades", required=True, help="the cascades folder (contains 10_Power_system and Results)")
    ap.add_argument("--baseline", default="Ghana_V3")
    ap.add_argument("--generated", default="Ghana_Auto")
    ap.add_argument("--baseline-result")
    ap.add_argument("--generated-result")
    ap.add_argument("--reference", help="CSV of published critical components for the baseline grid (optional)")
    ap.add_argument("--flag-collapse", type=float, default=0.5,
                    help="leave out hours where more than this share of events collapse (default 0.5)")
    ap.add_argument("--match-km", type=float, default=25.0, help="max distance for substation matching (km)")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs",
                                   f"{args.baseline}_vs_{args.generated}_cascades")
    os.makedirs(out, exist_ok=True)

    B = load_case(args.cascades, args.baseline, args.baseline_result)
    G = load_case(args.cascades, args.generated, args.generated_result)
    cases = {"baseline": B, "generated": G}

    # ---- 1-2. per-hour decomposition and flagged hours
    hourly, keep, summ_all, summ_keep = {}, {}, {}, {}
    for role, c in cases.items():
        hourly[role] = hourly_table(c, args.flag_collapse)
        keep[role] = np.array([not r["flagged"] for r in hourly[role]])
        summ_all[role] = summary(c, hourly[role], np.ones(len(c["hours"]), bool))
        summ_keep[role] = summary(c, hourly[role], keep[role])
        write_csv(os.path.join(out, f"hourly_{c['grid']}.csv"),
                  [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()} for r in hourly[role]])

    # ---- 4. substations and corridors
    subs = baseline_substations(B)
    base_sub_of_bus = [substation_of(n) for n in B["names"]]
    matching = match_buses(G, subs, args.match_km)
    gen_sub_of_bus = [m["match"] for m in matching]
    write_csv(os.path.join(out, "substation_matching.csv"),
              [{"generated_bus": m["bus"], "generated_name": m["name"], "baseline_substation": m["match"],
                "distance_km": round(m["km"], 2), "how": m["how"]} for m in matching])

    labels = {"baseline": corridors(B, base_sub_of_bus), "generated": corridors(G, gen_sub_of_bus)}

    # ---- 3. branch rankings
    br_rows = {}
    for role, c in cases.items():
        s, rank = branch_ranking(c, keep[role])
        tot = s.sum()
        rows = []
        for k in sorted(rank, key=rank.get):
            f, t = int(c["branch"][k, 0]), int(c["branch"][k, 1])
            rows.append({"rank": rank[k], "branch": k + 1, "type": "transformer" if c["branch"][k, 8] else "line",
                         "from": c["names"][f - 1], "to": c["names"][t - 1], "corridor": labels[role][0][k],
                         "impact_mw": round(s[k], 1), "share_pct": round(100 * s[k] / tot, 2),
                         "overloads": int(c["overload"][k, keep[role]].sum()),
                         "impact_all_hours_mw": round(c["impact"][k].sum(), 1)})
        br_rows[role] = rows
        write_csv(os.path.join(out, f"branch_ranking_{c['grid']}.csv"), rows)

    # corridor-level impact (sum of parallel circuits), shares, ranks
    cor = {}
    for role, c in cases.items():
        s = c["impact"][:, keep[role]].sum(axis=1)
        tot = s.sum()
        vals = {lab: s[ix].sum() for lab, ix in labels[role][1].items()}
        order = sorted((v for v in vals.items() if v[1] > 0), key=lambda kv: -kv[1])
        cor[role] = {lab: {"impact": v, "share": 100 * v / tot, "rank": r + 1, "circuits": len(labels[role][1][lab])}
                     for r, (lab, v) in enumerate(order)}
        for lab, ix in labels[role][1].items():
            cor[role].setdefault(lab, {"impact": 0.0, "share": 0.0, "rank": None, "circuits": len(ix)})
    all_cor = sorted(set(cor["baseline"]) | set(cor["generated"]))
    cor_rows = []
    for lab in all_cor:
        b, g = cor["baseline"].get(lab), cor["generated"].get(lab)
        cor_rows.append({"corridor": lab,
                         "baseline_circuits": b["circuits"] if b else 0, "baseline_rank": b["rank"] if b else "",
                         "baseline_share_pct": round(b["share"], 2) if b else "",
                         "generated_circuits": g["circuits"] if g else 0, "generated_rank": g["rank"] if g else "",
                         "generated_share_pct": round(g["share"], 2) if g else ""})
    cor_rows.sort(key=lambda r: (r["baseline_rank"] or 10**6, r["generated_rank"] or 10**6))
    write_csv(os.path.join(out, "corridor_comparison.csv"), cor_rows)

    # agreement metrics
    # Helper: rank correlation of the two grids' corridor shares (+1 = same order, 0 = unrelated).
    # In:
    #   ls - the corridors to include
    # Out:
    #   the correlation, or 'not a number' (nan) if there are fewer than 3 corridors
    def _rho(ls):
        return spearmanr([cor["baseline"][l]["share"] for l in ls], [cor["generated"][l]["share"] for l in ls])[0] \
            if len(ls) > 2 else float("nan")
    # corridors that exist in both grids (damage may be zero in one of them)
    both = [l for l in all_cor if l in cor["baseline"] and l in cor["generated"]]
    rho = _rho(both)
    # corridors that caused damage in both grids
    both_dmg = [l for l in both if cor["baseline"][l]["share"] > 0 and cor["generated"][l]["share"] > 0]
    rho_dmg = _rho(both_dmg)
    topN = 10
    topB = [l for l, v in sorted(cor["baseline"].items(), key=lambda kv: kv[1]["rank"] or 10**6)[:topN] if v["rank"]]
    topG = [l for l, v in sorted(cor["generated"].items(), key=lambda kv: kv[1]["rank"] or 10**6)[:topN] if v["rank"]]
    present_in_gen = sum(1 for l in topB if cor["generated"].get(l))
    overlap = len(set(topB) & set(topG))
    base_lines = {l for l in labels["baseline"][1] if " - " in l}
    shared_lines = {l for l in labels["generated"][1] if " - " in l} & base_lines

    # ---- 5. risk curves
    series = {"outage": [], "raw": []}
    for role, c in cases.items():
        d = c["dns"][keep[role]]
        pre = np.array([r["precut_mw"] for r in hourly[role]])[keep[role]]
        lab = f"{c['grid']} ({keep[role].sum()} of {len(keep[role])} hours)"
        series["outage"].append((role, lab, np.clip(d - pre[:, None], 0, None).ravel()))
        series["raw"].append((role, lab, d.ravel()))
    plot_ccdf(os.path.join(out, "risk_curves.png"), series,
              f"Risk curves: {B['grid']} vs {G['grid']} (flagged hours excluded)")

    # ---- reference (published) ranking for the baseline
    ref_lines = []
    if args.reference:
        with open(args.reference, encoding="utf-8") as f:
            ref = list(csv.DictReader(f))
        ref_rows = []
        for r in ref:
            if r["type"].strip().lower().startswith("trans"):
                lab = f"{r['from_substation'].strip()} (transformer)"
            else:
                lab = " - ".join(sorted((r["from_substation"].strip(), r["to_substation"].strip())))
            b, g = cor["baseline"].get(lab), cor["generated"].get(lab)
            ref_rows.append([r["rank"], f"{r['type']}: {r['name']}", r["dns_mw"],
                             (b["rank"] if b and b["rank"] else ("no impact" if b else "not found")),
                             (g["rank"] if g and g["rank"] else ("exists, no impact" if g else "no such corridor"))])
        ref_lines = ["## Published critical components (Koomson et al., Table II) in both runs", "",
                     "Ranks below are corridor ranks (parallel circuits combined), so the paper's two "
                     "Akosombo-Tafo circuits share one corridor rank.", "",
                     md_table(["Paper rank", "Component", "Paper DNS (MW)", f"{B['grid']} corridor rank",
                               f"{G['grid']} corridor rank"], ref_rows), ""]

    # ---- report
    # Helper: the hour-by-hour table for the report.
    # In:
    #   role - 'baseline' or 'generated'
    # Out:
    #   the table as Markdown text
    def hour_md(role):
        rows = []
        for r in hourly[role]:
            rows.append([r["hour"], fmt(r["demand_mw"]), f"{r['load_vs_case']:.2f}",
                         f"{fmt(r['precut_mw'])} ({r['precut_pct']:.0f}%)", r["events_outage_dns"], r["collapses"],
                         "**excluded**" if r["flagged"] else ""])
        return md_table(["Hour", "Demand (MW)", "x case load", "Pre-contingency cut", "Events with outage DNS",
                         "Collapses", "Flag"], rows)

    # Helper: the summary table for the report (both grids, all hours and kept hours).
    # In:
    #   (nothing)
    # Out:
    #   the table as Markdown text
    def summ_md():
        keys = [("events", "Events", 0), ("events_any_dns", "Events with any DNS", 0),
                ("events_outage_dns", "Events with outage-caused DNS", 0), ("collapses", "Collapses", 0),
                ("hours_precut", "Hours with a pre-contingency cut", 0), ("total_dns_gw", "Sum of DNS over all events (GW)", 0),
                ("precut_share", "Share of total DNS that is pre-contingency cut", 2),
                ("outage_dns_gw", "Sum of outage-caused DNS (GW)", 0), ("mean_outage_dns", "Mean outage-caused DNS per event (MW)", 2),
                ("max_outage_dns", "Largest outage-caused DNS (MW)", 0)]
        rows = []
        for k, lab, nd in keys:
            vals = []
            for role in ("baseline", "generated"):
                for S in (summ_all[role], summ_keep[role]):
                    v = S[k]
                    vals.append(f"{100 * v:.0f}%" if k == "precut_share" else (fmt(v, nd) if isinstance(v, float) else f"{v:,}"))
            rows.append([lab] + vals)
        return md_table(["", f"{B['grid']} all hours", f"{B['grid']} kept", f"{G['grid']} all hours", f"{G['grid']} kept"], rows)

    # Helper: the branch-ranking table for the report.
    # In:
    #   role - 'baseline' or 'generated'
    # Out:
    #   the table as Markdown text
    def top_md(role):
        rows = [[r["rank"], r["type"], f"{r['from']} - {r['to']}", fmt(r["impact_mw"]), f"{r['share_pct']:.1f}%",
                 r["overloads"]] for r in br_rows[role][:args.top]]
        return md_table(["Rank", "Type", "Branch", "Impact (MW)", "Share", "Overloads"], rows)

    # Helper: the corridor table for the report, with each corridor's rank in the other grid.
    # In:
    #   primary - 'baseline' or 'generated': whose ranking to list
    # Out:
    #   the table as Markdown text
    def cor_md(primary):
        other = "generated" if primary == "baseline" else "baseline"
        rows = []
        for lab, v in sorted(cor[primary].items(), key=lambda kv: kv[1]["rank"] or 10**6)[:args.top]:
            if not v["rank"]:
                break
            o = cor[other].get(lab)
            rows.append([v["rank"], lab, v["circuits"], f"{v['share']:.1f}%",
                         (o["rank"] if o and o["rank"] else ("0 impact" if o else "absent")),
                         (f"{o['share']:.1f}%" if o else "-"), (o["circuits"] if o else 0)])
        return md_table(["Rank", "Corridor (baseline substation names)", "Circuits", "Share",
                         "Rank in other grid", "Share in other grid", "Circuits in other grid"], rows)

    flaggedB = [r["hour"] for r in hourly["baseline"] if r["flagged"]]
    flaggedG = [r["hour"] for r in hourly["generated"] if r["flagged"]]
    unmatched = [m for m in matching if m["match"].startswith("[unmatched]")]
    lines = [f"# Cascades comparison: {B['grid']} vs {G['grid']}", "",
             f"- Baseline result: `{os.path.basename(B['result'])}`",
             f"- Generated result: `{os.path.basename(G['result'])}`",
             f"- Hours are left out when more than {args.flag_collapse:.0%} of their events collapse "
             f"(lose the hour's entire demand); these are AC non-convergence, not physical blackouts.",
             f"- Excluded hours: {B['grid']}: {flaggedB or 'none'}; {G['grid']}: {flaggedG or 'none'}.", ""]
    for c in cases.values():
        lines += [f"> WARNING ({c['grid']}): {w}" for w in c["warnings"]]
    lines += ["## Summary", "", summ_md(), "",
              "*Pre-contingency cut*: load shed before any outage because the starting AC OPF could not be solved "
              "at that hour's demand. Cascades adds it to every event of that hour. *Outage-caused DNS*: the rest.", "",
              "![Risk curves](risk_curves.png)", "",
              "## Agreement between the two grids (kept hours)", "",
              f"- Spearman rank correlation of corridor impact shares (+1 = same order, 0 = unrelated):",
              f"  - over the {len(both)} corridors that exist in both grids (zero damage counts as lowest): **{rho:.2f}**",
              f"  - over the {len(both_dmg)} corridors that caused damage in both grids: **{rho_dmg:.2f}**",
              f"- Of the baseline's top {len(topB)} corridors, **{present_in_gen}** exist in the generated grid and "
              f"**{overlap}** are also in the generated grid's top {topN}.",
              f"- Topology overlap: {len(shared_lines)} of {len(base_lines)} baseline line corridors also exist in the "
              f"generated grid (after substation matching).",
              f"- Substation matching: {len(matching) - len(unmatched)} of {len(matching)} generated buses matched "
              f"within {args.match_km:g} km; see `substation_matching.csv` to check them.", ""]
    lines += ref_lines
    lines += [f"## Most critical corridors in {B['grid']}", "", cor_md("baseline"), "",
              f"## Most critical corridors in {G['grid']}", "", cor_md("generated"), "",
              f"## Branch ranking, {B['grid']} (kept hours)", "", top_md("baseline"), "",
              f"## Branch ranking, {G['grid']} (kept hours)", "", top_md("generated"), "",
              f"## Hour by hour, {B['grid']}", "", hour_md("baseline"), "",
              f"## Hour by hour, {G['grid']}", "", hour_md("generated"), "",
              "## Files", "",
              "- `corridor_comparison.csv`: every corridor in either grid with its rank and share in both",
              "- `branch_ranking_<grid>.csv`: every branch with impact > 0",
              "- `hourly_<grid>.csv`: the hour-by-hour decomposition",
              "- `substation_matching.csv`: how each generated bus was matched to a baseline substation",
              "- `risk_curves.png`: complementary cumulative distribution of DNS, as in the paper's Fig. 4", ""]
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Report written to {os.path.join(out, 'report.md')}")
    for c in cases.values():
        for w in c["warnings"]:
            print(f"WARNING ({c['grid']}): {w}")


if __name__ == "__main__":
    main()
