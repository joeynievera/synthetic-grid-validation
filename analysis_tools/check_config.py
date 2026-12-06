"""
check_config.py -- check a country's config before running the tools.

Run:    python check_config.py configs/<country>.json

It reads the config and every file it names, then reports in plain words:
  * problems that stop the tools from running (ERRORS), e.g. a missing file;
  * things that look wrong or are missing (WARNINGS), e.g. a misspelled config
    key, unrecognized fuel labels, or a grid with no bus coordinates;
  * what each grid contains, and which tools and checks will run or be skipped.

Nothing is written; it only reads. It exits with code 1 if there are errors
(run_all.py uses this to stop early), otherwise 0.
"""
import argparse
import difflib
import json
import os
import re
import importlib.util
import sys

# The packages every tool needs; checked before anything else so a missing one gives a clear message.
_missing = [p for p in ("numpy", "scipy", "networkx") if importlib.util.find_spec(p) is None]
if _missing:
    sys.exit(f"Missing Python package(s): {', '.join(_missing)}. Activate your virtual environment and run:\n"
             f"    pip install -r requirements.txt")

import networkx as nx  # noqa: E402  (imported after the check above on purpose)

import grid_io  # noqa: E402
from birchfield_metrics import load_reference  # noqa: E402

# Every config key the tools understand. Keys starting with "_" are treated as comments.
TOP_KEYS = {"country", "output_prefix", "output_dir", "grids", "topology_tiers_kv", "expected_ranges",
            "fuel_synonyms", "levels"}
# Settings for the validation levels (levels/ folder); see levels/level_1/README.md.
LEVEL_KEYS = {"matching": {"max_km", "tie_km", "name_slack_km", "name_stopwords", "site_matches"},
              "level_1": {"min_kv", "region_cell_deg"},
              "level_2": {"min_kv"}}
GRID_KEYS = {"label", "case", "bus_csv", "generator_csv", "extra_capacity_csvs", "fuel_fix", "transformer_rule",
             "substation_grouping", "substation_name_pattern", "substation_radius_km", "embedded_coordinate_order",
             "cascades_name"}
NESTED_KEYS = {
    "bus_csv": {"path", "bus", "lat", "lon", "name", "area", "kv", "area_names"},
    "area_names": {"path", "code", "name"},
    "generator_csv": {"path", "bus", "fuel", "name"},
    "extra_capacity_csvs": {"path", "bus", "capacity", "fuel", "fuel_column"},
    "fuel_fix": {"drop_one"},
}
ALLOWED_VALUES = {
    "transformer_rule": {"auto", "tap_ratio", "comment", "voltage_mismatch"},
    "substation_grouping": {"auto", "name_suffix", "transformer", "coordinates", "none"},
    "embedded_coordinate_order": {"lat,lon", "lon,lat"},
}
# Fuel labels the tools treat as standard (anything else is kept, but flagged so it can be checked).
KNOWN_FUELS = {"gas", "oil", "coal", "nuclear", "hydro", "pumped storage", "solar", "wind", "biogas", "biomass",
               "waste", "geothermal", "battery", "unknown"}


# Collects the findings of the check, sorted by how serious they are.
class Report:
    # Starts an empty report.
    # In:
    #   (nothing)
    # Out:
    #   a Report with empty lists of errors, warnings and info lines
    def __init__(self):
        self.errors, self.warnings, self.info = [], [], []

    # Adds a problem that stops the tools from running.
    # In:
    #   msg - the message
    # Out:
    #   nothing
    def error(self, msg):
        self.errors.append(msg)

    # Adds something that looks wrong or is missing, but does not stop the tools.
    # In:
    #   msg - the message
    # Out:
    #   nothing
    def warn(self, msg):
        self.warnings.append(msg)

    # Adds a plain fact for the summary.
    # In:
    #   msg - the message
    # Out:
    #   nothing
    def note(self, msg):
        self.info.append(msg)


# Flags config keys the tools do not know (usually a typo, which would otherwise be silently ignored).
# In:
#   d - a dictionary from the config
#   known - the keys allowed there
#   where - where in the config this is, for the message (e.g. 'grids.baseline')
#   rep - the Report to add warnings to
# Out:
#   nothing
def check_keys(d, known, where, rep):
    for k in d:
        if k.startswith("_"):
            continue
        if k not in known:
            close = difflib.get_close_matches(k, sorted(known), n=1, cutoff=0.7)
            hint = f" Did you mean '{close[0]}'?" if close else ""
            rep.warn(f"{where}: unknown key '{k}' (it will be ignored).{hint}")


# Checks one grid's section of the config: keys, allowed values, and that every named file exists.
# In:
#   role - 'baseline' or 'generated'
#   g - that grid's section of the config (paths already made complete by grid_io.load_config)
#   rep - the Report to add findings to
# Out:
#   True if the grid can be loaded (no missing required file), otherwise False
def check_grid_section(role, g, rep):
    where = f"grids.{role}"
    check_keys(g, GRID_KEYS, where, rep)
    for key, allowed in ALLOWED_VALUES.items():
        if key in g and g[key] not in allowed:
            rep.error(f"{where}.{key} is '{g[key]}'; it must be one of: {', '.join(sorted(allowed))}.")
    if g.get("substation_name_pattern"):
        try:
            re.compile(g["substation_name_pattern"])
        except re.error as e:
            rep.error(f"{where}.substation_name_pattern is not a valid pattern: {e}")
    if "substation_radius_km" in g and not (isinstance(g["substation_radius_km"], (int, float))
                                            and g["substation_radius_km"] > 0):
        rep.error(f"{where}.substation_radius_km must be a positive number of km.")

    ok = True
    if not g.get("case"):
        rep.error(f"{where}: 'case' (the MATPOWER .m file) is required.")
        return False
    if not os.path.exists(g["case"]):
        rep.error(f"{where}: case file not found: {g['case']}")
        ok = False
    elif not g["case"].lower().endswith(".m"):
        rep.warn(f"{where}: case file does not end in .m; the tools only read MATPOWER .m files.")

    for key in ("bus_csv", "generator_csv"):
        if g.get(key):
            check_keys(g[key], NESTED_KEYS[key], f"{where}.{key}", rep)
            if not os.path.exists(g[key].get("path", "")):
                rep.error(f"{where}.{key}: file not found: {g[key].get('path')}")
                ok = False
    if g.get("bus_csv", {}).get("area_names"):
        an = g["bus_csv"]["area_names"]
        check_keys(an, NESTED_KEYS["area_names"], f"{where}.bus_csv.area_names", rep)
        if not os.path.exists(an.get("path", "")):
            rep.error(f"{where}.bus_csv.area_names: file not found: {an.get('path')}")
            ok = False
    for i, extra in enumerate(g.get("extra_capacity_csvs", [])):
        check_keys(extra, NESTED_KEYS["extra_capacity_csvs"], f"{where}.extra_capacity_csvs[{i}]", rep)
        if not os.path.exists(extra.get("path", "")):
            rep.error(f"{where}.extra_capacity_csvs[{i}]: file not found: {extra.get('path')}")
            ok = False
    if g.get("fuel_fix"):
        check_keys(g["fuel_fix"], NESTED_KEYS["fuel_fix"], f"{where}.fuel_fix", rep)
    return ok


# Counts the separate pieces of a grid (parts with no line connecting them to the rest).
# In:
#   grid - a grid from grid_io.load_grid
# Out:
#   the sizes of the pieces, largest first (one number = fully connected)
def island_sizes(grid):
    G = nx.Graph()
    G.add_nodes_from(b["bus_i"] for b in grid["buses"])
    G.add_edges_from((b["f_bus"], b["t_bus"]) for b in grid["branches"] if b["status"] == 1)
    G.add_edges_from((d["f_bus"], d["t_bus"]) for d in grid["dclines"] if d["status"] == 1)
    return sorted((len(c) for c in nx.connected_components(G)), reverse=True)


# Loads one grid and describes what it contains; flags missing or odd data.
# In:
#   role - 'baseline' or 'generated'
#   gcfg - that grid's section of the config
#   tiers - the voltage tiers used by the network-shape checks
#   rep - the Report to add findings to
# Out:
#   a short dictionary of what the grid has (coordinates, transformers, lines per tier),
#   or None if the grid could not be loaded
def describe_grid(role, gcfg, tiers, rep):
    try:
        grid = grid_io.load_grid(gcfg)
        subs = grid_io.group_substations(grid)
    except Exception as e:                                   # report the loader's own message
        rep.error(f"grids.{role}: could not be loaded: {e}")
        return None

    label = grid["label"]
    buses = grid["buses"]
    n = len(buses)
    lines = [b for b in grid["branches"] if b["status"] == 1 and not b["is_xfmr"]]
    n_x = sum(1 for b in grid["branches"] if b["status"] == 1 and b["is_xfmr"])
    kvs = sorted({b["baseKV"] for b in buses}, reverse=True)
    n_coord = len(grid["bus_lat"])
    load = sum(b["Pd"] for b in buses)

    rep.note(f"[{role}] {label}: {n} buses, {len(subs)} substations (grouped by '{grid['grouping_used']}'), "
             f"{len(lines)} lines, {n_x} transformers (found by '{grid['transformer_rule']}'), "
             f"{len(grid['gens'])} generators, {load:,.0f} MW of load.")
    rep.note(f"[{role}] voltage levels (kV): {', '.join(f'{k:g}' for k in kvs)}")
    for msg in grid["notes"]:
        if msg.startswith("WARNING"):
            rep.warn(f"[{role}] {msg}")

    # coordinates
    if n_coord == 0:
        rep.warn(f"[{role}] no bus coordinates: the map and the map-based network-shape checks "
                 f"(shortest network, Delaunay) will be skipped. Add a 'bus_csv' with latitude/longitude.")
    else:
        if n_coord < n:
            rep.warn(f"[{role}] only {n_coord} of {n} buses have coordinates.")
        bad = [b for b in grid["bus_lat"] if not (-90 <= grid["bus_lat"][b] <= 90 and -180 <= grid["bus_lon"][b] <= 180)]
        if bad:
            rep.error(f"[{role}] {len(bad)} buses have impossible coordinates (e.g. bus {bad[0]}); "
                      f"latitude and longitude may be swapped (see 'embedded_coordinate_order').")
        lats, lons = list(grid["bus_lat"].values()), list(grid["bus_lon"].values())
        rep.note(f"[{role}] coordinates for {n_coord} of {n} buses; latitude {min(lats):.2f} to {max(lats):.2f}, "
                 f"longitude {min(lons):.2f} to {max(lons):.2f}.")
    if not grid["bus_name"]:
        rep.warn(f"[{role}] no bus names: tables and maps will show bus numbers instead.")

    # generators and fuels
    fuels = [g["fuel"] for g in grid["gens"]]
    unknown = sum(1 for f in fuels if f == "unknown")
    if fuels and unknown == len(fuels):
        rep.warn(f"[{role}] no fuel information for any generator (add 'generator_csv' or mpc.fuel).")
    elif unknown:
        rep.warn(f"[{role}] {unknown} of {len(fuels)} generators have fuel 'unknown'.")
    odd = sorted({f for f in fuels if f not in KNOWN_FUELS} |
                 {e["fuel"] for e in grid["extra_capacity"] if e["fuel"] not in KNOWN_FUELS})
    if odd:
        rep.warn(f"[{role}] fuel labels kept as written (not a standard name): {', '.join(odd)}. If any is just "
                 f"another spelling of a standard fuel, map it with 'fuel_synonyms' in the config.")
    if grid["extra_capacity"]:
        rep.note(f"[{role}] extra capacity outside mpc.gen: {sum(e['Pmax'] for e in grid['extra_capacity']):,.0f} MW.")
    if grid["bus_area"]:
        rep.note(f"[{role}] {len(set(grid['bus_area'].values()))} areas named.")

    # structure
    pieces = island_sizes(grid)
    if len(pieces) > 1:
        rep.warn(f"[{role}] the grid is split into {len(pieces)} separate pieces (sizes {pieces[:6]}"
                 f"{' ...' if len(pieces) > 6 else ''}); network-shape checks use the largest piece of each tier.")
    if load <= 0:
        rep.warn(f"[{role}] total load is {load:,.0f} MW; load-based checks will not be meaningful.")
    tier_lines = {t: sum(1 for b in lines if lo <= b["kv"] < hi) for t, (lo, hi) in tiers.items()}
    for t, k in tier_lines.items():
        if k == 0:
            rep.note(f"[{role}] no lines in the '{t}' voltage range; its network-shape checks will be skipped.")
    return {"label": label, "coords": n_coord > 0, "transformers": n_x, "tier_lines": tier_lines}


# Runs every check on one config.
# In:
#   config_path - path to the config file
# Out:
#   rep - the Report with all errors, warnings and info lines
def check(config_path):
    rep = Report()
    try:
        with open(config_path, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        rep.error(f"config file not found: {config_path}")
        return rep
    except json.JSONDecodeError as e:
        rep.error(f"the config is not valid JSON (line {e.lineno}, column {e.colno}): {e.msg}. "
                  f"Common causes: a missing comma, a trailing comma, or single quotes instead of double quotes.")
        return rep

    check_keys(raw, TOP_KEYS, "config", rep)
    if "country" not in raw:
        rep.warn("config: no 'country' given; titles will be blank.")
    if not raw.get("grids", {}).get("baseline"):
        rep.error("config: 'grids' must contain a 'baseline' grid.")
        return rep
    check_keys(raw["grids"], {"baseline", "generated"}, "grids", rep)
    lv = raw.get("levels") or {}
    if lv:
        check_keys(lv, set(LEVEL_KEYS) | {f"level_{n}" for n in range(8)}, "levels", rep)
        for key, allowed in LEVEL_KEYS.items():
            if isinstance(lv.get(key), dict):
                check_keys(lv[key], allowed, f"levels.{key}", rep)
        for key in ("max_km", "tie_km", "name_slack_km"):
            v = (lv.get("matching") or {}).get(key)
            if v is not None and (not isinstance(v, (int, float)) or v < 0):
                rep.error(f"levels.matching.{key} must be a number of km (0 or more), not {v!r}.")
        for key in ("level_1", "level_2"):
            mk = (lv.get(key) or {}).get("min_kv")
            if mk is not None and mk != "auto" and not isinstance(mk, (int, float)):
                rep.error(f'levels.{key}.min_kv must be "auto" or a voltage in kV, not {mk!r}.')

    cfg = grid_io.load_config(config_path)                 # makes all paths complete
    try:
        ref = load_reference(cfg)
        rep.note(f"expected ranges: {ref['name']}" +
                 (f" (changed for this country: {', '.join(ref['changed'])})" if ref["changed"] else ""))
    except SystemExit as e:                                # a badly written range
        rep.error(f"expected_ranges: {e}")
        return rep
    except (OSError, json.JSONDecodeError) as e:
        rep.error(f"expected_ranges: could not read the ranges file: {e}")
        return rep
    tiers = cfg.get("topology_tiers_kv", ref["topology_tiers_kv"])

    out_dir = cfg["output_dir"]
    parent = out_dir if os.path.isdir(out_dir) else os.path.dirname(out_dir.rstrip(os.sep)) or "."
    if not os.access(parent, os.W_OK):
        rep.error(f"output_dir: cannot write to {out_dir}")

    found = {}
    for role in ("baseline", "generated"):
        g = cfg["grids"].get(role)
        if g and check_grid_section(role, g, rep):
            found[role] = describe_grid(role, g, tiers, rep)

    # what will run (only meaningful once every grid in the config loads)
    if any(d is None for d in found.values()) or len(found) < sum(1 for r in ("baseline", "generated")
                                                                  if cfg["grids"].get(r)):
        rep.note("The tools cannot run until the errors below are fixed.")
        return rep
    base, gen = found.get("baseline"), found.get("generated")
    if base:
        skipped = []
        for role, d in found.items():
            if d and d["transformers"] == 0:
                skipped.append(f"transformer reactance for {d['label']} (no transformers)")
            if d and not d["coords"]:
                skipped.append(f"map-based network-shape checks for {d['label']} (no coordinates)")
        rep.note("birchfield_metrics.py will run" + (f"; not available: {'; '.join(skipped)}." if skipped else "."))
        if "generated" not in cfg["grids"] or not cfg["grids"].get("generated"):
            rep.note("element_comparison.py will be skipped (the config has no 'generated' grid).")
        elif gen:
            rep.note("element_comparison.py will run.")
        if importlib.util.find_spec("folium") is None:
            rep.warn("plot_grid_comparison.py will fail: the 'folium' package is not installed "
                     "(run: pip install -r requirements.txt).")
        elif all(d and d["coords"] for d in found.values()):
            rep.note("plot_grid_comparison.py will run" + (" (two grids: side-by-side and overlay maps)." if gen
                                                             else " (one grid: a single map)."))
        else:
            rep.warn("plot_grid_comparison.py cannot run: every grid needs bus coordinates.")
        # validation levels (levels/run_levels.py)
        if not gen:
            rep.note("levels: Level 0 will run on the baseline only; Levels 1 and 2 will be skipped (need a generated grid).")
        elif all(d and d["coords"] for d in found.values()):
            rep.note("levels: Levels 0, 1 and 2 will run.")
        else:
            rep.warn("levels: Levels 1 and 2 will be skipped: they need bus coordinates for both grids.")
        if gen and cfg.get("levels", {}).get("matching", {}).get("site_matches"):
            try:
                from levels.common import sites as S
                bs, _ = S.build_sites(grid_io.load_grid(cfg["grids"]["baseline"]))
                gs, _ = S.build_sites(grid_io.load_grid(cfg["grids"]["generated"]))
                for gname, bname in cfg["levels"]["matching"]["site_matches"].items():
                    if gname not in gs:
                        rep.error(f'levels.matching.site_matches: "{gname}" is not a generated substation name '
                                  f"(see site_matches.csv from Level 1 for the names).")
                    elif bname is not None and bname not in bs:
                        rep.error(f'levels.matching.site_matches: "{bname}" is not a baseline substation name '
                                  f"(see baseline_sites.csv from Level 1 for the names).")
            except Exception as e:                       # noqa: BLE001 - reported, not fatal
                rep.warn(f"levels.matching.site_matches could not be checked: {e}")
    return rep


# Prints the report in plain words.
# In:
#   rep - the Report
#   config_path - the config that was checked (for the title)
# Out:
#   nothing (prints)
def print_report(rep, config_path):
    print(f"Checking {config_path}\n")
    print("What was found:")
    for m in rep.info:
        print(f"  - {m}")
    print(f"\nWarnings ({len(rep.warnings)}): things to look at; the tools still run.")
    for m in rep.warnings:
        print(f"  ! {m}")
    print(f"\nErrors ({len(rep.errors)}): these must be fixed before the tools can run.")
    for m in rep.errors:
        print(f"  X {m}")
    print("\nResult: " + ("NOT READY - fix the errors above." if rep.errors else
                          "READY - the tools can run on this config."))


# Runs the script.
# In:
#   (nothing; reads the config path from the command line)
# Out:
#   nothing (prints the report; exit code 1 if there are errors, otherwise 0)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", help="path to a config JSON (e.g. configs/ghana.json)")
    args = ap.parse_args()
    rep = check(args.config)
    print_report(rep, args.config)
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
