"""
level_2.py -- Level 2 of the validation ladder: electrical parameters.

Question answered: are the electrical data of matched elements comparable?
Level 1 asked whether the same places are connected; this level asks whether
those connections, transformers and generators have similar impedances,
ratings and limits. Nothing is solved yet (power flow starts at Level 3).

Run (from the analysis_tools folder):
    python levels/level_2/level_2.py configs/<country>.json

Needs a config with both a baseline and a generated grid, and bus coordinates
for both (line lengths come from them). Writes to <output_dir>/<prefix>_levels/level_2/:
    level_2_report.md          the results in plain words (start here)
    line_parameters_by_kv.csv  per voltage: median R, X, B per km, X/R and rating, for both grids
    corridor_parameters.csv    every corridor in both grids: combined reactance, charging and rating
    transformers_by_site.csv   transformer count, MVA and reactance at each matched substation
    generators_by_site.csv     generator Pmax, Qmax and Qmin at each matched substation
    summary.json               the scorecard numbers (read by levels/run_levels.py)

Units. Case files store impedances in per unit (pu) on the system base. To compare
lines of different voltages fairly, line values per km are turned into physical
units: ohms per km for R and X, microsiemens per km for B. Corridor and
transformer values stay in per unit on a 100 MVA base, because that is what a
power flow sees.

Comparisons are made at the same "comparable voltages" as Level 1: lines at or
above the lowest line voltage that BOTH grids model (Ghana: 161 kV), and
transformers whose low side is at or above it. Set "levels": {"level_2": {"min_kv": ...}}
to choose another voltage.
"""
import argparse
import math
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import grid_io                                            # noqa: E402
from levels.common import sites as S                      # noqa: E402
from levels.common.report import (band, fmt, md_table, write_csv, write_summary, level_dir,  # noqa: E402
                                  summary_section, pct_word, ratio_words)
from levels.level_1.level_1 import pct, median, line_km   # same small helpers as Level 1  # noqa: E402

LEVEL, TITLE = 2, "Electrical parameters"
DEFAULTS = {"min_kv": "auto"}
# Two values count as "similar" when the generated one is within 30% of the baseline one
# (the edge of the 'moderate' ratio band in report.band).
TOLERANCE = 0.30
# Lines shorter than this are left out of the per-km figures: dividing by a tiny length blows them up.
SHORT_KM = 1.0
# A line is flagged in the data checks when its reactance per km is below this share of the
# median for its voltage in the same grid (a line with almost no reactance carries far more flow).
LOW_X_SHARE = 0.25
# Speed of light in km/s, for the line-data check in section 2.
LIGHT_KM_S = 299792.458


# ----------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------
# Generated value divided by baseline value.
# In:
#   g - the generated grid's value
#   b - the baseline's value
# Out:
#   g / b, or None if either is missing or b is 0
def ratio(g, b):
    if g is None or b is None or b == 0:
        return None
    return g / b


# Whether a generated / baseline ratio counts as "similar".
# In:
#   r - the ratio (from ratio)
# Out:
#   True if it is within TOLERANCE of 1
def similar(r):
    return r is not None and abs(r - 1) <= TOLERANCE


# A line's rating in MVA. MATPOWER uses rateA = 0 for "no limit", which is treated as unknown.
# In:
#   br - one branch
# Out:
#   the rating in MVA, or None
def rating(br):
    return br["rateA"] if br["rateA"] > 0 else None


# The base impedance of a voltage level: the number of ohms that equals 1 per unit.
# In:
#   kv - the voltage in kV
#   base_mva - the grid's system base in MVA
# Out:
#   the base impedance in ohms
def z_base(kv, base_mva):
    return kv * kv / base_mva


# The line frequency that a line's X and B per km imply, if signals travel at the speed of light.
# For overhead lines X x B per km is fixed by physics, so this comes out close to the
# grid's real frequency (50 or 60 Hz). A value far from that means R/X/B data that do
# not fit together (for example B left near zero).
# In:
#   x_ohm_km - reactance in ohms per km
#   b_us_km - charging in microsiemens per km
# Out:
#   the implied frequency in Hz, or None if either value is missing or not positive
def implied_hz(x_ohm_km, b_us_km):
    if x_ohm_km is None or b_us_km is None or x_ohm_km <= 0 or b_us_km <= 0:
        return None
    return LIGHT_KM_S * math.sqrt(x_ohm_km * b_us_km * 1e-6) / (2 * math.pi)


# The most common value in a list, and how often it occurs.
# In:
#   xs - a list of numbers
#   nd - digits to round to before counting (so 0.016 and 0.0160000001 count as one value)
# Out:
#   (value, count), or (None, 0) for an empty list
def most_common(xs, nd=6):
    if not xs:
        return None, 0
    return Counter(round(x, nd) for x in xs).most_common(1)[0]


# ----------------------------------------------------------------------
# Reading the electrical data out of one grid
# ----------------------------------------------------------------------
# Every in-service line at or above min_kv, in physical units per km.
# In:
#   grid - a grid from grid_io.load_grid
#   min_kv - the lowest voltage to include
# Out:
#   list of {"kv", "ends", "km", "r_km", "x_km", "b_km", "xr", "rate"}
#   ends is the line's (from bus, to bus).
#   r_km and x_km are in ohms per km, b_km in microsiemens per km; all three are None for lines
#   shorter than SHORT_KM or without coordinates. rate is the rating in MVA (None if unrated).
def line_values(grid, min_kv):
    out = []
    for br in grid["branches"]:
        if br["status"] != 1 or br["is_xfmr"] or br["kv"] < min_kv:
            continue
        zb = z_base(br["kv"], grid["baseMVA"])
        km = line_km(grid, br)
        long_enough = km is not None and km >= SHORT_KM
        out.append({"kv": br["kv"], "ends": (br["f_bus"], br["t_bus"]), "km": km,
                    "r_km": br["r"] * zb / km if long_enough else None,
                    "x_km": br["x"] * zb / km if long_enough else None,
                    "b_km": br["b"] / zb * 1e6 / km if long_enough else None,
                    "xr": br["x"] / br["r"] if br["r"] > 0 else None,
                    "rate": rating(br)})
    return out


# Medians of the per-km values, one row per voltage.
# In:
#   lines - from line_values
# Out:
#   {kV: {"n", "n_short", "n_unrated", "r_km", "x_km", "b_km", "xr", "rate", "hz"}}
#   (each value is the median over that voltage's lines; hz is implied_hz of the medians)
def by_voltage(lines):
    groups = defaultdict(list)
    for ln in lines:
        groups[ln["kv"]].append(ln)
    out = {}
    for kv, ls in groups.items():
        row = {"n": len(ls), "n_short": sum(1 for ln in ls if ln["x_km"] is None),
               "n_unrated": sum(1 for ln in ls if ln["rate"] is None)}
        for k in ("r_km", "x_km", "b_km", "xr", "rate"):
            row[k] = median([ln[k] for ln in ls if ln[k] is not None])
        row["hz"] = implied_hz(row["x_km"], row["b_km"])
        out[kv] = row
    return out


# The combined electrical values of one corridor (its parallel circuits taken together),
# in per unit on a 100 MVA base so that both grids are on the same footing.
# In:
#   grid - a grid from grid_io.load_grid
#   branch_ids - the corridor's branches (positions in grid["branches"], from sites.line_corridors)
# Out:
#   {"circuits", "x", "b", "rate"}: x is the parallel reactance (None if a circuit has x = 0),
#   b the total charging, rate the total rating in MVA (None if any circuit is unrated)
def corridor_values(grid, branch_ids):
    brs = [grid["branches"][k] for k in branch_ids]
    to100 = 100.0 / grid["baseMVA"]                     # converts pu on the grid's base to pu on 100 MVA
    xs = [br["x"] * to100 for br in brs]
    rates = [rating(br) for br in brs]
    return {"circuits": len(brs),
            "x": 1.0 / sum(1.0 / x for x in xs) if all(x > 0 for x in xs) else None,
            "b": sum(br["b"] / to100 for br in brs),
            "rate": sum(rates) if None not in rates else None}


# The in-service transformers of one grid, grouped by substation.
# Only transformers whose LOW side is at or above min_kv are kept, so that, for example,
# the baseline's 161/69 kV units are not compared with a generated grid that has no 69 kV.
# In:
#   grid - a grid from grid_io.load_grid
#   site_of_bus - {bus number: site name} (from sites.build_sites)
#   min_kv - the lowest voltage to include
#   key_of - optional {site name: name to file it under}; used to file generated
#            transformers under their matched baseline site
# Out:
#   {site: [{"kvs", "rate", "x", "x_own"}]}: x in pu on 100 MVA, x_own in pu on the
#   transformer's own rating (None if unrated), rate in MVA (None if unrated)
def transformers_by_site(grid, site_of_bus, min_kv, key_of=None):
    out = defaultdict(list)
    for br in grid["branches"]:
        if br["status"] != 1 or not br["is_xfmr"]:
            continue
        kvs = (grid["base_kv"][br["f_bus"]], grid["base_kv"][br["t_bus"]])
        if min(kvs) < min_kv:
            continue
        site = site_of_bus[br["f_bus"]]
        if key_of is not None:
            site = key_of[site]
        x100 = br["x"] * 100.0 / grid["baseMVA"]
        rate = rating(br)
        out[site].append({"kvs": tuple(sorted(kvs, reverse=True)), "rate": rate, "x": x100,
                          "x_own": br["x"] * rate / grid["baseMVA"] if rate else None})
    return out


# The generators of one grid, grouped by substation, with their real and reactive limits.
# All generators with a known Pmax are kept, in or out of service, so the capacity
# totals are the same as Level 1's.
# In:
#   grid - a grid from grid_io.load_grid
#   site_of_bus - {bus number: site name} (from sites.build_sites)
#   key_of - optional {site name: name to file it under} (see transformers_by_site)
# Out:
#   {site: [{"fuel", "name", "pmax", "qmax", "qmin"}]} (all in MW / Mvar)
def generators_by_site(grid, site_of_bus, key_of=None):
    out = defaultdict(list)
    for g in grid["gens"]:
        if math.isnan(g["Pmax"]) or g["bus"] not in site_of_bus:
            continue
        site = site_of_bus[g["bus"]]
        if key_of is not None:
            site = key_of[site]
        out[site].append({"fuel": g["fuel"], "name": g.get("name", ""), "pmax": g["Pmax"],
                          "qmax": g["Qmax"], "qmin": g["Qmin"]})
    return out


# ----------------------------------------------------------------------
# The comparison
# ----------------------------------------------------------------------
# Runs every Level 2 comparison.
# In:
#   cfg - the config
#   base - the baseline grid
#   gen - the generated grid
# Out:
#   r - a dictionary with every table and number the report and CSV files need
def compare(cfg, base, gen):
    opts = S.matching_options(cfg)
    l2 = dict(DEFAULTS)
    l2.update((cfg.get("levels") or {}).get("level_2") or {})
    bs, b_sob = S.build_sites(base)
    gs, g_sob = S.build_sites(gen)
    match = S.match_sites(bs, gs, opts)
    rename = {g: m["match"] for g, m in match.items()}
    key_of = {g: (m["match"] or f"[unmatched] {g}") for g, m in match.items()}   # generated site -> baseline name
    lows = [k for k in (S.lowest_line_kv(base), S.lowest_line_kv(gen)) if k is not None]
    min_kv = max(lows) if l2["min_kv"] == "auto" else float(l2["min_kv"])
    r = {"opts": opts, "min_kv": min_kv, "bs": bs, "gs": gs, "match": match}

    # --- A. lines, voltage by voltage (every line, matched or not)
    lb, lg = line_values(base, min_kv), line_values(gen, min_kv)
    vb, vg = by_voltage(lb), by_voltage(lg)
    both_kv = sorted(set(vb) & set(vg), reverse=True)
    r["A"] = {"base": vb, "gen": vg, "both_kv": both_kv,
              "x_ratio": {kv: ratio(vg[kv]["x_km"], vb[kv]["x_km"]) for kv in both_kv},
              "rate_ratio": {kv: ratio(vg[kv]["rate"], vb[kv]["rate"]) for kv in both_kv}}

    # --- B. corridors that exist in both grids (the matched lines)
    bc, _ = S.line_corridors(base, b_sob, min_kv=min_kv)
    gc, _ = S.line_corridors(gen, g_sob, rename=rename, min_kv=min_kv)
    rows = []
    for k in sorted(set(bc) & set(gc)):
        cb, cg = corridor_values(base, bc[k]["branches"]), corridor_values(gen, gc[k]["branches"])
        rows.append({"key": k, "base": cb, "gen": cg, "kv_b": bc[k]["kvs"], "kv_g": gc[k]["kvs"],
                     "x": ratio(cg["x"], cb["x"]), "b": ratio(cg["b"], cb["b"]), "rate": ratio(cg["rate"], cb["rate"])})
    r["B"] = {"rows": rows}
    for k in ("x", "b", "rate"):
        vals = [row[k] for row in rows if row[k] is not None]
        r["B"][f"n_{k}"] = len(vals)
        r["B"][f"similar_{k}"] = pct(sum(similar(v) for v in vals), len(vals))
        r["B"][f"median_{k}"] = median(vals)

    # --- C. transformers at matched substations
    tb = transformers_by_site(base, b_sob, min_kv)
    tg = transformers_by_site(gen, g_sob, min_kv, key_of)
    matched_base = {m["match"] for m in match.values() if m["match"]}
    t_rows = []
    for site in sorted((set(tb) | set(tg)) & matched_base):
        mb = sum(t["rate"] or 0 for t in tb.get(site, []))
        mg = sum(t["rate"] or 0 for t in tg.get(site, []))
        t_rows.append({"site": site, "n_b": len(tb.get(site, [])), "n_g": len(tg.get(site, [])),
                       "mva_b": mb, "mva_g": mg, "ratio": ratio(mg, mb) if mb and mg else None,
                       "x_b": median([t["x_own"] for t in tb.get(site, []) if t["x_own"] is not None]),
                       "x_g": median([t["x_own"] for t in tg.get(site, []) if t["x_own"] is not None])})
    in_both = [t for t in t_rows if t["n_b"] and t["n_g"]]
    xo_b = [t["x_own"] for ts in tb.values() for t in ts if t["x_own"] is not None]
    xo_g = [t["x_own"] for ts in tg.values() for t in ts if t["x_own"] is not None]
    x_all_b = [t["x"] for ts in tb.values() for t in ts]
    x_all_g = [t["x"] for ts in tg.values() for t in ts]
    r["C"] = {"rows": t_rows, "n_both": len(in_both),
              "similar": pct(sum(similar(t["ratio"]) for t in in_both), len(in_both)),
              "base_only": [t["site"] for t in t_rows if t["n_b"] and not t["n_g"]],
              "gen_only": [t["site"] for t in t_rows if t["n_g"] and not t["n_b"]],
              "n_b": sum(len(v) for v in tb.values()), "n_g": sum(len(v) for v in tg.values()),
              "unmatched_g": sum(len(v) for s, v in tg.items() if s.startswith("[unmatched]")),
              "mva_b": sum(t["rate"] or 0 for ts in tb.values() for t in ts),
              "mva_g": sum(t["rate"] or 0 for ts in tg.values() for t in ts),
              "x_own_b": median(xo_b), "x_own_g": median(xo_g),
              "x_own_ratio": ratio(median(xo_g), median(xo_b)),
              "common_b": most_common(x_all_b), "common_g": most_common(x_all_g)}

    # --- D. generators at matched substations
    gb = generators_by_site(base, b_sob)
    gg = generators_by_site(gen, g_sob, key_of)
    g_rows = []
    for site in sorted((set(gb) | set(gg)) & matched_base):
        pb = sum(u["pmax"] for u in gb.get(site, []))
        pg = sum(u["pmax"] for u in gg.get(site, []))
        g_rows.append({"site": site, "n_b": len(gb.get(site, [])), "n_g": len(gg.get(site, [])),
                       "pmax_b": pb, "pmax_g": pg, "ratio": ratio(pg, pb) if pb > 0 and pg > 0 else None,
                       "qmax_b": sum(u["qmax"] for u in gb.get(site, [])),
                       "qmax_g": sum(u["qmax"] for u in gg.get(site, [])),
                       "qmin_b": sum(u["qmin"] for u in gb.get(site, [])),
                       "qmin_g": sum(u["qmin"] for u in gg.get(site, [])),
                       "fuels_b": sorted({u["fuel"] for u in gb.get(site, [])}),
                       "fuels_g": sorted({u["fuel"] for u in gg.get(site, [])})})
    in_both = [g for g in g_rows if g["ratio"] is not None]

    # Reactive limits per MW of capacity, as medians over a set of generator units.
    # In:
    #   units - generator units (from generators_by_site)
    # Out:
    #   {"n" units, "mw" total Pmax, "qmax" median Qmax/Pmax, "qmin" median Qmin/Pmax}
    def q_shares(units):
        qmax = [u["qmax"] / u["pmax"] for u in units if u["pmax"] > 0]
        qmin = [u["qmin"] / u["pmax"] for u in units if u["pmax"] > 0]
        return {"n": len(units), "mw": sum(u["pmax"] for u in units), "qmax": median(qmax), "qmin": median(qmin)}

    units_b = [u for us in gb.values() for u in us]
    units_g = [u for us in gg.values() for u in us]
    fuels = sorted({u["fuel"] for u in units_b} | {u["fuel"] for u in units_g})
    qb, qg = q_shares(units_b), q_shares(units_g)
    r["D"] = {"rows": g_rows, "n_both": len(in_both),
              "similar": pct(sum(similar(g["ratio"]) for g in in_both), len(in_both)),
              "all_b": qb, "all_g": qg,
              "qmax_ratio": ratio(qg["qmax"], qb["qmax"]), "qmin_ratio": ratio(qg["qmin"], qb["qmin"]),
              "by_fuel": [(f, q_shares([u for u in units_b if u["fuel"] == f]),
                           q_shares([u for u in units_g if u["fuel"] == f])) for f in fuels]}

    # --- E. data checks on each grid by itself (not agreement; these flag data that look wrong)
    checks = []                                         # list of {"grid": label, "text": what looks wrong}
    sides = ((base["label"], vb, lb, b_sob, r["C"]["common_b"]), (gen["label"], vg, lg, g_sob, r["C"]["common_g"]))
    for label, v, lines, sob, C_ in sides:
        for kv, row in sorted(v.items(), reverse=True):
            if row["hz"] is not None and not 30 <= row["hz"] <= 80:
                checks.append({"grid": label, "text": f"{label}, {kv:g} kV lines: X and B per km imply {fmt(row['hz'], 0)} Hz, far from "
                              f"50-60 Hz (median X {fmt(row['x_km'], 3)} ohm/km, B {fmt(row['b_km'], 3)} uS/km); "
                              "one of the two is probably not realistic."})
            low = sorted((ln for ln in lines if ln["kv"] == kv and ln["x_km"] is not None
                          and ln["x_km"] < LOW_X_SHARE * row["x_km"]), key=lambda ln: ln["x_km"])
            if low:
                eg = "; ".join(f"{sob[ln['ends'][0]]} - {sob[ln['ends'][1]]}, {fmt(ln['x_km'], 4)} ohm/km over "
                               f"{fmt(ln['km'], 0)} km" for ln in low[:3])
                checks.append({"grid": label, "text": f"{label}: {len(low)} of its {row['n']} lines at {kv:g} kV "
                               f"{'has' if len(low) == 1 else 'have'} less than a quarter of the median reactance per km ({fmt(row['x_km'], 3)} ohm/km), "
                               f"for example {eg}. Such lines draw much more flow than a real line would."})
        kvs = sorted(kv for kv in v if v[kv]["x_km"] is not None)
        for lo, hi in zip(kvs, kvs[1:]):
            if v[hi]["x_km"] > 1.5 * v[lo]["x_km"]:
                checks.append({"grid": label, "text": f"{label}: {hi:g} kV lines have {fmt(v[hi]['x_km'] / v[lo]['x_km'], 1)} times the "
                              f"reactance per km of {lo:g} kV lines ({fmt(v[hi]['x_km'], 2)} vs "
                              f"{fmt(v[lo]['x_km'], 2)} ohm/km); higher-voltage lines normally have about the "
                              "same or lower reactance per km."})
        value, count = C_
        n = r["C"]["n_b"] if label == base["label"] else r["C"]["n_g"]
        if n >= 5 and count >= 0.8 * n:
            checks.append({"grid": label, "text": f"{label}: {count} of its {n} transformers (at {min_kv:g} kV and above) have exactly the same "
                          f"reactance ({value:.4g} pu on 100 MVA), which suggests a default value rather than "
                          "transformer-by-transformer data."})
    r["E"] = {"checks": checks}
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
    A, B, C, D = r["A"], r["B"], r["C"], r["D"]
    tol = f"{100 * TOLERANCE:.0f}%"

    # one scorecard row
    # In:
    #   name - the check's name
    #   value - the number the band is based on
    #   kind - 'pct' or 'ratio' (see report.band)
    #   text - the number as shown
    #   meaning - one line saying what the number is
    # Out:
    #   {"name", "value", "band", "meaning"}
    def row(name, value, kind, text, meaning):
        return {"name": name, "value": text, "band": band(value, kind), "meaning": meaning}

    out = []
    for kv in A["both_kv"]:
        b, g = A["base"][kv], A["gen"][kv]
        out.append(row(f"Line reactance per km, {kv:g} kV (generated / baseline)", A["x_ratio"][kv], "ratio",
                       fmt(A["x_ratio"][kv], 2), f"median {fmt(g['x_km'], 3)} vs {fmt(b['x_km'], 3)} ohm/km"))
        out.append(row(f"Line rating, {kv:g} kV (generated / baseline)", A["rate_ratio"][kv], "ratio",
                       fmt(A["rate_ratio"][kv], 2), f"median {fmt(g['rate'], 0)} vs {fmt(b['rate'], 0)} MVA"))
    out += [
        row("Shared corridors with similar reactance", B["similar_x"], "pct", fmt(B["similar_x"], 0, "%"),
            f"of {B['n_x']} corridors in both grids, combined reactance within {tol} of the baseline's"),
        row("Shared corridors with similar rating", B["similar_rate"], "pct", fmt(B["similar_rate"], 0, "%"),
            f"of {B['n_rate']} corridors in both grids, total rating within {tol}"),
        row("Shared corridors with similar charging (B)", B["similar_b"], "pct", fmt(B["similar_b"], 0, "%"),
            f"of {B['n_b']} corridors in both grids, total line charging within {tol}"),
        row("Matched substations with similar transformer capacity", C["similar"], "pct", fmt(C["similar"], 0, "%"),
            f"of {C['n_both']} substations with transformers in both grids, total MVA within {tol}"),
        row("Transformer reactance on own rating (generated / baseline)", C["x_own_ratio"], "ratio",
            fmt(C["x_own_ratio"], 2), f"median {fmt(C['x_own_g'], 3)} vs {fmt(C['x_own_b'], 3)} pu"),
        row("Matched generation sites with similar capacity", D["similar"], "pct", fmt(D["similar"], 0, "%"),
            f"of {D['n_both']} substations with generation in both grids, total Pmax within {tol}"),
        row("Generator Qmax / Pmax (generated / baseline)", D["qmax_ratio"], "ratio", fmt(D["qmax_ratio"], 2),
            f"median {fmt(D['all_g']['qmax'], 2)} vs {fmt(D['all_b']['qmax'], 2)} Mvar per MW"),
        row("Generator Qmin / Pmax (generated / baseline)", D["qmin_ratio"], "ratio", fmt(D["qmin_ratio"], 2),
            f"median {fmt(D['all_g']['qmin'], 2)} vs {fmt(D['all_b']['qmin'], 2)} Mvar per MW"),
    ]
    return out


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
    A, B, C, D = r["A"], r["B"], r["C"], r["D"]
    files = []
    rows = []
    for kv in sorted(set(A["base"]) | set(A["gen"]), reverse=True):
        row = [f"{kv:g}"]
        for side in ("base", "gen"):
            v = A[side].get(kv)
            row += ([v["n"], v["n_short"], fmt(v["r_km"], 4), fmt(v["x_km"], 4), fmt(v["b_km"], 4),
                     fmt(v["xr"], 2), fmt(v["rate"], 1), fmt(v["hz"], 1), v["n_unrated"]]
                    if v else [0, "", "", "", "", "", "", "", ""])
        rows.append(row)
    cols = ["lines", "lines_under_1km", "median_R_ohm_per_km", "median_X_ohm_per_km", "median_B_uS_per_km",
            "median_X_over_R", "median_rating_MVA", "implied_Hz", "unrated_lines"]
    write_csv(os.path.join(folder, "line_parameters_by_kv.csv"),
              ["kV"] + [f"{c}_baseline" for c in cols] + [f"{c}_generated" for c in cols], rows)
    files.append("line_parameters_by_kv.csv")

    write_csv(os.path.join(folder, "corridor_parameters.csv"),
              ["site_a", "site_b", "baseline_kV", "generated_kV", "baseline_circuits", "generated_circuits",
               "baseline_X_pu", "generated_X_pu", "X_ratio", "baseline_B_pu", "generated_B_pu", "B_ratio",
               "baseline_rating_MVA", "generated_rating_MVA", "rating_ratio"],
              [[c["key"][0], c["key"][1], "/".join(f"{v:g}" for v in sorted(c["kv_b"])),
                "/".join(f"{v:g}" for v in sorted(c["kv_g"])), c["base"]["circuits"], c["gen"]["circuits"],
                fmt(c["base"]["x"], 5), fmt(c["gen"]["x"], 5), fmt(c["x"], 2),
                fmt(c["base"]["b"], 6), fmt(c["gen"]["b"], 6), fmt(c["b"], 2),
                fmt(c["base"]["rate"], 1), fmt(c["gen"]["rate"], 1), fmt(c["rate"], 2)] for c in B["rows"]])
    files.append("corridor_parameters.csv")

    write_csv(os.path.join(folder, "transformers_by_site.csv"),
              ["baseline_site", "transformers_baseline", "transformers_generated", "MVA_baseline", "MVA_generated",
               "MVA_ratio", "median_X_own_rating_pu_baseline", "median_X_own_rating_pu_generated"],
              [[t["site"], t["n_b"], t["n_g"], fmt(t["mva_b"], 1), fmt(t["mva_g"], 1), fmt(t["ratio"], 2),
                fmt(t["x_b"], 4), fmt(t["x_g"], 4)] for t in C["rows"]])
    files.append("transformers_by_site.csv")

    write_csv(os.path.join(folder, "generators_by_site.csv"),
              ["baseline_site", "units_baseline", "units_generated", "fuels_baseline", "fuels_generated",
               "Pmax_MW_baseline", "Pmax_MW_generated", "Pmax_ratio", "Qmax_Mvar_baseline", "Qmax_Mvar_generated",
               "Qmin_Mvar_baseline", "Qmin_Mvar_generated"],
              [[g["site"], g["n_b"], g["n_g"], "/".join(g["fuels_b"]), "/".join(g["fuels_g"]),
                fmt(g["pmax_b"], 1), fmt(g["pmax_g"], 1), fmt(g["ratio"], 2), fmt(g["qmax_b"], 1),
                fmt(g["qmax_g"], 1), fmt(g["qmin_b"], 1), fmt(g["qmin_g"], 1)] for g in D["rows"]])
    files.append("generators_by_site.csv")
    return files


# Writes the plain-language report.
# In:
#   cfg - the config
#   base - the baseline grid
#   gen - the generated grid
#   r - results from compare
#   scores - the scorecard (from scorecard)
#   path - where to write
# Out:
#   nothing (writes the file)
def write_report(cfg, base, gen, r, scores, path):
    A, B, C, D, E = r["A"], r["B"], r["C"], r["D"], r["E"]
    bl, gl = base["label"], gen["label"]
    kv = f"{r['min_kv']:g} kV"
    tol = f"{100 * TOLERANCE:.0f}%"
    out = [f"# Level 2: electrical parameters ({cfg.get('country', '')}): {bl} vs. {gl}", "",
           "This level asks whether the lines, transformers and generators that Level 1 matched also have similar "
           "electrical data: impedances, ratings and reactive-power limits. Nothing is solved yet; that starts at "
           "Level 3 (power flow).", "",
           f"* **Baseline:** {bl} (`{os.path.basename(base['case'])}`). **Generated:** {gl} "
           f"(`{os.path.basename(gen['case'])}`).",
           f"* **Comparable voltages:** lines at {kv} and above (the lowest line voltage both grids model), and "
           f"transformers whose low side is at {kv} or above.",
           "* **Units:** per-km line values are in physical units (R and X in ohms per km, B in microsiemens per "
           "km), so different voltages can be compared. Corridor and transformer values are in per unit (pu) on "
           "a 100 MVA base, which is what a power flow uses.",
           f"* **Matching:** the same substation matching as Level 1 (`levels/common/sites.py`). \"Similar\" means "
           f"the generated value is within {tol} of the baseline value.",
           "* The baseline is a validated synthetic model, not the real grid. Section 2 checks each grid's data "
           "on its own; where the baseline's data look wrong, disagreeing with it is not necessarily a fault of "
           "the generated grid.", "",
           "## Scorecard", "",
           "The bands (high / moderate / low) are only a reading aid, not a published standard: for percentages "
           "high is 80% or more and low is under 50%; for ratios high is within 10% of 1 and low is more than 30% "
           "away.", ""]
    out += md_table(["Check", "Result", "Agreement", "What it means"],
                    [[s["name"], s["value"], s["band"], s["meaning"]] for s in scores], "lrll")

    # A. lines by voltage
    out += ["", f"## 1. Lines, voltage by voltage ({kv}+)", "",
            "Median values over every in-service line at each voltage, matched or not. Lengths are straight-line "
            f"distances between the two ends (as in Level 1); lines under {SHORT_KM:g} km are left out of the "
            "per-km figures. X/R is reactance divided by resistance; rating is rateA.", ""]
    rows = []
    for k in sorted(set(A["base"]) | set(A["gen"]), reverse=True):
        for lab, side in ((bl, "base"), (gl, "gen")):
            v = A[side].get(k)
            if v:
                rows.append([f"{k:g} kV", lab, v["n"], fmt(v["r_km"], 3), fmt(v["x_km"], 3), fmt(v["b_km"], 3),
                             fmt(v["xr"], 1), fmt(v["rate"], 0)])
    out += md_table(["Voltage", "Grid", "Lines", "R (ohm/km)", "X (ohm/km)", "B (uS/km)", "X/R", "Rating (MVA)"],
                    rows, "llrrrrrr")
    unrated = [(lab, k, v["n_unrated"]) for lab, side in ((bl, "base"), (gl, "gen"))
               for k, v in A[side].items() if v["n_unrated"]]
    if unrated:
        out += ["", "Lines with no rating (rateA = 0, which MATPOWER reads as \"no limit\"): "
                + ", ".join(f"{lab} {k:g} kV: {n}" for lab, k, n in unrated) + "."]
    out += ["", "All values are in `line_parameters_by_kv.csv`.", ""]

    # E. data checks (placed here, right after the line values they are about)
    out += ["## 2. Data checks on each grid by itself", "",
            "These checks look at each grid alone, not at agreement. For an overhead line, reactance and charging "
            "per km are tied together by physics: from them one can work out the grid frequency, which should "
            "come out near 50 or 60 Hz. Other warning signs are lines with far less reactance per km than the "
            "rest at their voltage, higher-voltage lines with much more reactance per km than lower-voltage ones, "
            "and many transformers sharing exactly the same reactance.", ""]
    out += [f"* {c['text']}" for c in E["checks"]] if E["checks"] else ["* No problems found."]
    hz = [f"{lab} {k:g} kV: {fmt(v['hz'], 0)} Hz" for lab, side in ((bl, "base"), (gl, "gen"))
          for k, v in sorted(A[side].items(), reverse=True) if v["hz"] is not None]
    if hz:
        out += ["", "Implied frequency from the median X and B per km: " + "; ".join(hz) + "."]

    # B. corridors
    out += ["", f"## 3. Corridors in both grids ({kv}+)", "",
            "A corridor is the connection between two substations (from Level 1). For each corridor that both grids "
            "have, its parallel circuits are combined: reactance in parallel, charging and rating added up. The "
            "two grids' corridors may differ in length, voltage and number of circuits; this compares what a power "
            "flow would see.", "",
            f"* {len(B['rows'])} corridors are in both grids.",
            f"* Combined reactance is similar (within {tol}) on {fmt(B['similar_x'], 0, '%')} of them; the median "
            f"generated / baseline ratio is {fmt(B['median_x'], 2)}.",
            f"* Total rating is similar on {fmt(B['similar_rate'], 0, '%')}; median ratio {fmt(B['median_rate'], 2)}.",
            f"* Total charging (B) is similar on {fmt(B['similar_b'], 0, '%')}; median ratio {fmt(B['median_b'], 2)}.",
            ""]
    worst = sorted((c for c in B["rows"] if c["x"]), key=lambda c: -abs(math.log(c["x"])))[:10]
    if worst:
        out += ["The corridors whose reactance differs most:", ""]
        out += md_table(["Corridor", f"{bl} kV x circuits", f"{gl} kV x circuits", f"{bl} X (pu)", f"{gl} X (pu)",
                         "Ratio"],
                        [[f"{c['key'][0]} - {c['key'][1]}",
                          f"{'/'.join(f'{v:g}' for v in sorted(c['kv_b']))} x {c['base']['circuits']}",
                          f"{'/'.join(f'{v:g}' for v in sorted(c['kv_g']))} x {c['gen']['circuits']}",
                          fmt(c["base"]["x"], 4), fmt(c["gen"]["x"], 4), fmt(c["x"], 2)] for c in worst], "lllrrr")
        out.append("")
    out += ["Every shared corridor is in `corridor_parameters.csv`.", ""]

    # C. transformers
    out += [f"## 4. Transformers at matched substations ({kv}+ on both sides)", "",
            f"* {bl} has {C['n_b']} such transformers ({fmt(C['mva_b'], 0)} MVA); {gl} has {C['n_g']} "
            f"({fmt(C['mva_g'], 0)} MVA), of which {C['unmatched_g']} are at substations with no baseline match.",
            f"* {C['n_both']} matched substations have transformers in both grids; their total MVA is similar "
            f"(within {tol}) at {fmt(C['similar'], 0, '%')} of them.",
            f"* Substations with transformers in {bl} only: {', '.join(C['base_only']) or 'none'}.",
            f"* Substations with transformers in {gl} only: {', '.join(C['gen_only']) or 'none'}.",
            f"* Median reactance on the transformer's own rating: {fmt(C['x_own_b'], 3)} pu ({bl}) and "
            f"{fmt(C['x_own_g'], 3)} pu ({gl}). Real power transformers usually lie between about 0.05 and "
            "0.20 pu on their own rating.", "",
            "Per-substation values are in `transformers_by_site.csv`.", ""]

    # D. generators
    out += ["## 5. Generators at matched substations", "",
            f"* {D['n_both']} matched substations have generation in both grids; their total Pmax is similar "
            f"(within {tol}) at {fmt(D['similar'], 0, '%')} of them.",
            f"* Reactive limits per MW of capacity, median over units: Qmax/Pmax {fmt(D['all_b']['qmax'], 2)} "
            f"({bl}) vs {fmt(D['all_g']['qmax'], 2)} ({gl}); Qmin/Pmax {fmt(D['all_b']['qmin'], 2)} vs "
            f"{fmt(D['all_g']['qmin'], 2)}.", ""]
    out += md_table(["Fuel", f"{bl} units", f"{bl} MW", "Qmax/Pmax", "Qmin/Pmax",
                     f"{gl} units", f"{gl} MW", "Qmax/Pmax", "Qmin/Pmax"],
                    [[f, b["n"], fmt(b["mw"], 0), fmt(b["qmax"], 2), fmt(b["qmin"], 2),
                      g["n"], fmt(g["mw"], 0), fmt(g["qmax"], 2), fmt(g["qmin"], 2)] for f, b, g in D["by_fuel"]],
                    "lrrrrrrrr")
    top = sorted((g for g in D["rows"] if g["pmax_b"] > 0), key=lambda g: -g["pmax_b"])[:10]
    if top:
        out += ["", "Largest baseline generation sites:", ""]
        out += md_table(["Baseline site", f"{bl} MW", f"{gl} MW", f"{bl} Qmax", f"{gl} Qmax", "Fuels"],
                        [[g["site"], fmt(g["pmax_b"], 0), fmt(g["pmax_g"], 0), fmt(g["qmax_b"], 0),
                          fmt(g["qmax_g"], 0), f"{'/'.join(g['fuels_b'])} vs {'/'.join(g['fuels_g']) or '-'}"]
                         for g in top], "lrrrrl")
    out += ["", "Per-substation values are in `generators_by_site.csv`.", "",
            "## How to read this", "",
            "* Ratios near 1 mean the generated grid's data are like the baseline's. A ratio far from 1 is worth "
            "checking against Section 2 first: if the baseline's own values fail the data checks, the generated "
            "grid may be the more realistic one.",
            "* Corridor values combine circuit count, length and per-km values, so a corridor can disagree because "
            "one grid has an extra circuit (see Level 1's circuit counts) rather than different line data.",
            "* Agreement here is necessary but not sufficient: Level 3 checks whether the same data also give "
            "similar flows and voltages."]
    out += summary_section(plain_summary(r, bl, gl))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")


# ----------------------------------------------------------------------
# Plain-language summary
# ----------------------------------------------------------------------
# Writes the one-paragraph summary at the end of the report, from the results.
# In:
#   r - results from compare
#   bl - the baseline grid's label
#   gl - the generated grid's label
# Out:
#   the paragraph, as text
def plain_summary(r, bl, gl):
    A, B, C, D, E = r["A"], r["B"], r["C"], r["D"], r["E"]
    parts = []
    if A["both_kv"]:
        per_kv = [f"{ratio_words(A['x_ratio'][kv], 'higher', 'lower')} at {kv:g} kV" for kv in A["both_kv"]]
        parts.append(f"Compared with {bl}, {gl}'s lines have a reactance per km that is " + ", ".join(per_kv) + ".")
        rate_kv = [f"{ratio_words(A['rate_ratio'][kv], 'higher', 'lower')} at {kv:g} kV" for kv in A["both_kv"]]
        parts.append("Their typical ratings are " + ", ".join(rate_kv) + ".")
    parts.append(f"On the {len(B['rows'])} corridors both grids share, the combined reactance agrees "
                 f"{pct_word(B['similar_x'])} ({fmt(B['similar_x'], 0, '%')} within {100 * TOLERANCE:.0f}%) and the "
                 f"ratings {pct_word(B['similar_rate'])} ({fmt(B['similar_rate'], 0, '%')}).")
    parts.append(f"Transformer capacity agrees {pct_word(C['similar'])} at the {C['n_both']} substations that have "
                 f"transformers in both grids, and generator capacity {pct_word(D['similar'])} at the {D['n_both']} "
                 f"shared generation sites; generators' reactive limits per MW are "
                 f"{ratio_words(D['qmax_ratio'], 'larger', 'smaller')} in {gl}.")
    if E["checks"]:
        n_b = sum(c["grid"] == bl for c in E["checks"])
        n_g = len(E["checks"]) - n_b
        parts.append(f"The data checks (Section 2) flag {n_b} problem{'s' if n_b != 1 else ''} in {bl}'s own data and "
                     f"{n_g} in {gl}'s, so some disagreements reflect doubtful data on one side rather than a "
                     "fault of the generated grid.")
    # bottom line: strongest and weakest of the main themes
    themes = [("corridor reactance", B["similar_x"]), ("corridor ratings", B["similar_rate"]),
              ("transformer capacity", C["similar"]), ("generator capacity", D["similar"])]
    themes = [(n, v) for n, v in themes if v is not None]
    if themes:
        strong = max(themes, key=lambda t: t[1])[0]
        weak = min(themes, key=lambda t: t[1])[0]
        parts.append(f"Bottom line: electrically, {gl} is most like {bl} in {strong} and least like it in {weak}; "
                     "power-flow differences at Level 3 may partly trace back to that.")
    return " ".join(parts)


# Runs Level 2 on a config.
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
        print("Level 2 skipped: this config has no 'generated' grid (Level 2 compares two grids).")
        return folder
    for g in (base, gen):
        if len(g["bus_lat"]) < 0.5 * len(g["buses"]):
            write_summary(folder, LEVEL, TITLE, "skipped", [],
                          f"{g['label']} has coordinates for only {len(g['bus_lat'])} of {len(g['buses'])} buses.")
            print(f"Level 2 skipped: {g['label']} has coordinates for only {len(g['bus_lat'])} of "
                  f"{len(g['buses'])} buses; Level 2 needs bus positions for line lengths and matching.")
            return folder
    r = compare(cfg, base, gen)
    scores = scorecard(r)
    files = write_tables(r, folder)
    write_report(cfg, base, gen, r, scores, os.path.join(folder, "level_2_report.md"))
    files.insert(0, "level_2_report.md")
    B, C, D = r["B"], r["C"], r["D"]
    write_summary(folder, LEVEL, TITLE, "done", scores, extra={
        "comparable_kv": r["min_kv"], "matching": r["opts"], "tolerance": TOLERANCE,
        "lines_by_kv": {"baseline": r["A"]["base"], "generated": r["A"]["gen"]},
        "corridors": {k: B[k] for k in ("n_x", "similar_x", "median_x", "n_rate", "similar_rate", "median_rate",
                                         "n_b", "similar_b", "median_b")},
        "transformers": {k: C[k] for k in ("n_b", "n_g", "mva_b", "mva_g", "n_both", "similar", "x_own_b", "x_own_g")},
        "generators": {"n_both": D["n_both"], "similar": D["similar"], "baseline": D["all_b"], "generated": D["all_g"]},
        "data_checks": r["E"]["checks"]})
    files.append("summary.json")
    print(f"Level 2 ({TITLE}): {base['label']} vs. {gen['label']}, comparable voltages >= {r['min_kv']:g} kV")
    for s in scores:
        print(f"  {s['name']:60s} {s['value']:>8s}  {s['band']}")
    if r["E"]["checks"]:
        print(f"\n  Data checks flagged {len(r['E']['checks'])} problem(s); see section 2 of the report.")
    print(f"\nWrote to {folder}:")
    for f in files:
        print(f"  {f}")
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
