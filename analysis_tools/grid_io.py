"""
grid_io.py -- shared, country-agnostic loading of MATPOWER grids for the
validation scripts (birchfield_metrics.py, element_comparison.py,
plot_grid_comparison.py).

Everything country-specific lives in a JSON config file (see configs/), not
in the code. A config names two grids, a "baseline" (the trusted reference)
and a "generated" grid, and tells the loader where any extra information
lives for each one: bus coordinates and names, generator fuel types, extra
generation capacity, and so on. Anything a grid doesn't provide is simply
reported as unavailable, and metrics that need it are skipped.

What this module handles, so the three scripts don't have to:
  * MATPOWER formatting differences between files (e.g. semicolons attached
    to the last number on a row, CRLF line endings, trailing comments).
  * Optional extra data embedded in the .m file (mpc.bus_name, mpc.coordinates,
    mpc.fuel, mpc.gentype), or supplied as separate CSV files, or written as
    per-row comments (KPG writes each generator's fuel and each branch's
    voltage and type as a comment at the end of its row).
  * Telling transformers apart from lines, which different files encode
    differently (see classify_transformers).
  * Grouping buses into physical substations (see group_substations).
"""
import csv
import json
import math
import os
import re
from collections import defaultdict

# ======================================================================
# Fuel labels
# ======================================================================
# Different sources spell the same fuel differently. Everything is lowercased
# first, then mapped through this table. Unrecognized labels are kept as-is
# (not forced to "unknown"), so a new country's fuel types still show up as
# their own categories instead of disappearing.
FUEL_SYNONYMS = {
    "ng": "gas", "natural gas": "gas", "lng": "gas", "gas turbine": "gas",
    "combined cycle": "gas", "ccgt": "gas",
    "nuclear power": "nuclear",
    "bituminous": "coal", "anthracite": "coal", "lignite": "coal",
    "diesel": "oil", "hfo": "oil", "fuel oil": "oil", "petroleum": "oil",
    "pv": "solar", "photovoltaic": "solar",
    "psh": "pumped storage", "pumped hydro": "pumped storage", "pumped-storage": "pumped storage",
    "https:": "unknown", "": "unknown", "nan": "unknown", "none": "unknown",
}


# Cleans up a fuel label so different spellings match, e.g. 'NG' or 'LNG' -> 'gas'.
# In:
#   raw - the fuel label as written in the data file
# Out:
#   the cleaned-up fuel name (lowercase), e.g. 'gas'
def normalize_fuel(raw):
    f = str(raw).strip().lower()
    return FUEL_SYNONYMS.get(f, f)


# ======================================================================
# Config
# ======================================================================
# Reads a config JSON and makes every file path in it complete.
# In:
#   path - path to the config file, e.g. configs/ghana.json
# Out:
#   cfg - the config as a dictionary, with full file paths
def load_config(path):
    """Read a JSON config. Relative file paths inside it are resolved
    relative to the config file's own folder, so a config works no matter
    which folder you run the scripts from."""
    with open(path) as f:
        cfg = json.load(f)
    base = os.path.dirname(os.path.abspath(path))

    # Helper: turns a path written relative to the config file into a full path.
    # In:
    #   p - a file path from the config (or None)
    # Out:
    #   the full path (or None if p was None)
    def resolve(p):
        return p if (p is None or os.path.isabs(p)) else os.path.normpath(os.path.join(base, p))

    for role in ("baseline", "generated"):
        g = cfg["grids"].get(role)
        if not g:
            continue
        g["case"] = resolve(g["case"])
        for key in ("bus_csv", "generator_csv"):
            if g.get(key):
                g[key]["path"] = resolve(g[key]["path"])
        if g.get("bus_csv", {}).get("area_names"):
            g["bus_csv"]["area_names"]["path"] = resolve(g["bus_csv"]["area_names"]["path"])
        for extra in g.get("extra_capacity_csvs", []):
            extra["path"] = resolve(extra["path"])
    cfg.setdefault("output_prefix", cfg.get("country", "grid").lower().replace(" ", "_"))
    cfg["output_dir"] = resolve(cfg.get("output_dir", "."))
    if isinstance(cfg.get("expected_ranges"), str):              # a ranges file, for birchfield_metrics.py
        cfg["expected_ranges"] = resolve(cfg["expected_ranges"])
    # Extra fuel spellings for this country, e.g. {"gas turbine (ocgt)": "gas"}, added to FUEL_SYNONYMS.
    for raw, clean in (cfg.get("fuel_synonyms") or {}).items():
        FUEL_SYNONYMS[str(raw).strip().lower()] = str(clean).strip().lower()
    return cfg


# ======================================================================
# MATPOWER parsing
# ======================================================================
# Reads one numeric table (e.g. mpc.bus) from the text of a .m file, row by row.
# In:
#   text - the whole .m file as text
#   field - which table to read, e.g. 'bus' or 'gen'
# Out:
#   rows - a list of (numbers in the row, comment at the end of the row)
#   None if the file has no such table
def _matrix_block(text, field):
    """Return the rows of mpc.<field> = [ ... ]; as a list of
    (numbers, trailing_comment) tuples, or None if the field is absent."""
    m = re.search(r"mpc\." + re.escape(field) + r"\s*=\s*\[(.*?)\];", text, re.S)
    if not m:
        return None
    rows = []
    for line in m.group(1).splitlines():
        data, _, comment = line.partition("%")
        data = data.replace(";", " ").strip()   # handles both "0.9;" and "0.9 ;"
        if not data:
            continue
        rows.append(([float(x) for x in data.split()], " ".join(comment.split())))
    return rows


# Reads one list of text entries (e.g. mpc.bus_name) from the text of a .m file.
# In:
#   text - the whole .m file as text
#   field - which list to read, e.g. 'bus_name' or 'fuel'
# Out:
#   out - the entries as a list of strings
#   None if the file has no such list
def _cell_block(text, field):
    """Return the entries of mpc.<field> = { ... }; as strings, or None."""
    m = re.search(r"mpc\." + re.escape(field) + r"\s*=\s*\{(.*?)\};", text, re.S)
    if not m:
        return None
    out = []
    for line in m.group(1).splitlines():
        core = line.split("%")[0].strip()
        if not core:
            continue
        q = re.search(r"'([^']*)'", core)
        out.append(q.group(1) if q else core.rstrip(";").strip())
    return out


# Reads a MATPOWER .m file into simple lists, plus any name / coordinate / fuel lists in it.
# In:
#   path - path to the .m file
# Out:
#   a dictionary with:
#     buses, gens, branches, dclines - one small dictionary per element
#     baseMVA - the system power base (usually 100)
#     cells - the optional text lists (bus_name, coordinates, fuel, gentype), or None for each missing one
def parse_matpower(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()

    raw_bus = _matrix_block(text, "bus")
    raw_gen = _matrix_block(text, "gen")
    raw_branch = _matrix_block(text, "branch")
    if raw_bus is None or raw_gen is None or raw_branch is None:
        raise ValueError(f"{path}: missing one of mpc.bus / mpc.gen / mpc.branch")

    # bus: bus_i type Pd Qd Gs Bs area Vm Va baseKV ...
    buses = [{"bus_i": int(r[0]), "type": int(r[1]), "Pd": r[2], "Qd": r[3], "baseKV": r[9]}
             for r, _ in raw_bus]
    buses.sort(key=lambda b: b["bus_i"])
    # gen: bus Pg Qg Qmax Qmin Vg mBase status Pmax Pmin ...
    gens = [{"bus": int(r[0]), "Pg": r[1], "Qg": r[2], "Qmax": r[3], "Qmin": r[4],
             "status": int(r[7]), "Pmax": r[8], "comment": c}
            for r, c in raw_gen]
    # branch: fbus tbus r x b rateA rateB rateC ratio angle status ...
    branches = [{"f_bus": int(r[0]), "t_bus": int(r[1]), "r": r[2], "x": r[3], "b": r[4],
                 "rateA": r[5], "ratio": r[8], "status": int(r[10]), "comment": c}
                for r, c in raw_branch]
    # dcline: fbus tbus status Pf Pt ... Pmin Pmax ...
    raw_dc = _matrix_block(text, "dcline") or []
    dclines = [{"f_bus": int(r[0]), "t_bus": int(r[1]), "status": int(r[2]),
                "Pf": r[3], "Pmax": r[10] if len(r) > 10 else float("nan")}
               for r, _ in raw_dc]

    base_mva_m = re.search(r"mpc\.baseMVA\s*=\s*([\d.]+)", text)
    return {
        "buses": buses, "gens": gens, "branches": branches, "dclines": dclines,
        "baseMVA": float(base_mva_m.group(1)) if base_mva_m else 100.0,
        "cells": {k: _cell_block(text, k) for k in ("bus_name", "coordinates", "fuel", "gentype")},
    }


# ======================================================================
# CSV helpers (for external metadata files)
# ======================================================================
# Candidate column names for each role, in priority order. Column names in the
# files are normalized before matching (see _norm_col): lowercased, any unit in
# brackets removed, and everything but letters and digits dropped. So
# "Pmax [MW]" -> "pmax", "bus_ID" -> "busid", "name_English" -> "nameenglish".
COLUMN_CANDIDATES = {
    "bus": ["busi", "busid", "bus", "busno", "busnum", "busnumber", "id", "number"],
    "lat": ["lat", "latitude", "latdeg", "y"],
    "lon": ["lon", "lng", "long", "longitude", "londeg", "x"],
    "name": ["nameenglish", "nameeng", "englishname", "name", "busname", "substation", "substationname",
             "plantname", "plantnameeng", "plantnamekor", "label"],
    "fuel": ["fuel", "fueltype", "gentype", "type", "technology", "source"],
    "capacity": ["pmax", "pmaxmw", "capacity", "capacitymw", "installedcapacity", "capmw", "mw"],
    "area": ["area", "areaid", "areacode", "zone", "region"],
    "area_name": ["areanameeng", "areanameenglish", "areaname", "name", "regionname"],
    "kv": ["basekv", "kv", "voltage", "voltagekv"],
}


# Simplifies a column name so it can be matched: 'Pmax [MW]' -> 'pmax', 'bus_ID' -> 'busid'.
# In:
#   c - a column name from a CSV header
# Out:
#   the simplified name
def _norm_col(c):
    c = re.sub(r"\[.*?\]|\(.*?\)", "", str(c))   # drop units like [MW] or (kV)
    return re.sub(r"[^a-z0-9]", "", c.lower())


# Reads a CSV file (or picks the right CSV inside a folder).
# In:
#   path - a CSV file, or a folder that contains it
#   needs - kinds of columns the file must have, e.g. ('bus', 'lat', 'lon')
# Out:
#   rows - the rows, each as a dictionary {column name: value}
#   path - the file that was actually read
def _read_csv(path, needs=()):
    """Read a CSV into a list of dicts. `path` may also be a folder (as in the
    KPG repository, where bus_metadata/ holds both the bus table and an
    area-code table). In that case the one CSV in the folder that has columns
    for every role in `needs` is used; if none or several qualify, the error
    lists the files so the config can name one directly."""
    if os.path.isdir(path):
        found = sorted(f for f in os.listdir(path) if f.lower().endswith(".csv"))
        matches = []
        for f in found:
            with open(os.path.join(path, f), newline="", encoding="utf-8-sig") as fh:
                header = next(csv.reader(fh), [])
            normed = {_norm_col(h) for h in header}
            if all(any(c in normed for c in COLUMN_CANDIDATES[r]) for r in needs):
                matches.append(f)
        if len(matches) != 1:
            raise FileNotFoundError(f"{path} is a folder with CSV files {found}, and {len(matches)} of them "
                                    f"have the needed columns {list(needs)}; point the config at one file.")
        path = os.path.join(path, matches[0])
    if not os.path.exists(path):
        raise FileNotFoundError(f"CSV not found: {path}")
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError(f"CSV is empty: {path}")
    return rows, path          # path = the file actually read (resolved if a folder was given)


# Finds which CSV column holds a given kind of information (bus number, latitude, fuel, ...).
# In:
#   rows - the CSV rows
#   path - the CSV file (used in error messages)
#   role - the kind of column wanted, e.g. 'lat'
#   requested - a column name from the config, or 'auto' to guess
# Out:
#   the name of the column to use (stops with a clear error if none fits)
def _pick_column(rows, path, role, requested):
    """Return the column name to use for `role`. `requested` is either an
    explicit column name from the config, or "auto"/None to try common names.
    Raises a clear error listing the real columns if nothing matches."""
    cols = list(rows[0].keys())
    if requested and requested != "auto":
        if requested not in cols:
            raise KeyError(f"{path}: column '{requested}' (for {role}) not found. Columns are: {cols}")
        return requested
    normed = {}
    for c in cols:
        normed.setdefault(_norm_col(c), c)
    for cand in COLUMN_CANDIDATES[role]:
        if cand in normed:
            return normed[cand]
    raise KeyError(f"{path}: could not auto-detect the {role} column. Columns are: {cols}. "
                   f"Set it explicitly in the config, e.g. \"{role}\": \"<column name>\".")


# Same as _pick_column, but for columns a CSV is allowed to not have.
# In:
#   rows - the CSV rows
#   path - the CSV file (used in error messages)
#   role - the kind of column wanted, e.g. 'name'
#   requested - a column name, 'auto' to guess, or None / 'off' to skip
# Out:
#   the name of the column to use
#   None if the column is absent or switched off
def _optional_column(rows, path, role, requested):
    """Like _pick_column, but returns None when an auto-detected column is
    absent. An explicitly named column that doesn't exist is still an error,
    and "requested": null in a config turns the column off."""
    if requested is None or requested == "off":
        return None
    try:
        return _pick_column(rows, path, role, requested)
    except KeyError:
        if requested and requested != "auto":
            raise
        return None


# Turns text into a number.
# In:
#   s - the text, e.g. '12.5'
# Out:
#   the number
#   'not a number' (nan) for blanks or text
def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return float("nan")


# ======================================================================
# Transformer / line classification
# ======================================================================
# Words that mark a branch's type in a row comment, e.g. 'xfmr' or 'trafo' mean transformer.
TYPE_WORDS = {"line": "line", "cable": "cable", "transformer": "transformer",
              "xfmr": "transformer", "trafo": "transformer", "tx": "transformer"}


# Reads a branch's type and voltage from the comment at the end of its row (KPG style).
# In:
#   comment - the row comment, e.g. '154 line'
# Out:
#   btype - 'line', 'cable', 'transformer', or None
#   kv - the voltage in kV, or None
def _comment_type_and_kv(comment):
    """Pull a branch type ("line", "cable", "transformer") and a voltage out of
    a row comment like KPG's '154 line'. Returns (type or None, kv or None)."""
    words = re.findall(r"[a-zA-Z]+|\d+(?:\.\d+)?", comment.lower())
    btype = next((TYPE_WORDS[w] for w in words if w in TYPE_WORDS), None)
    kv = None
    if btype:
        nums = [float(w) for w in words if re.fullmatch(r"\d+(?:\.\d+)?", w)]
        if nums:
            kv = nums[0]
    return btype, kv


# Marks every branch as a transformer or a line, and gives each line its operating voltage.
# The results are written into each branch (is_xfmr, kind, kv).
# In:
#   branches - the grid's branches
#   base_kv - each bus's voltage, {bus number: kV}
#   rule - how to decide: 'tap_ratio', 'comment', 'voltage_mismatch', or 'auto'
# Out:
#   rule - the rule that was actually used
def classify_transformers(branches, base_kv, rule="auto"):
    """
    Decide, for every branch, whether it is a transformer, and what voltage a
    line runs at. Files encode this differently:
      tap_ratio        MATPOWER convention: ratio != 0 means transformer.
      comment          type labels in row comments (KPG: '154 line', '345 cable').
                       KPG has NO transformers, and many of its lines join buses
                       listed at different voltages (each bus is a whole region).
      voltage_mismatch a branch whose two ends have different baseKV is a
                       transformer (the Ghana files, where every ratio is 0).
    "auto" tries them in that order and returns the rule it used.
    """
    if rule == "auto":
        parsed = [_comment_type_and_kv(b["comment"]) for b in branches]
        if any(b["ratio"] != 0 for b in branches):
            rule = "tap_ratio"
        elif branches and sum(1 for t, _ in parsed if t) >= 0.95 * len(branches):
            rule = "comment"
        else:
            rule = "voltage_mismatch"

    for b in branches:
        fkv, tkv = base_kv.get(b["f_bus"]), base_kv.get(b["t_bus"])
        ctype, ckv = _comment_type_and_kv(b["comment"])
        if rule == "tap_ratio":
            b["is_xfmr"] = b["ratio"] != 0
        elif rule == "comment":
            b["is_xfmr"] = (ctype == "transformer")
        else:
            b["is_xfmr"] = (fkv != tkv)
        b["kind"] = "transformer" if b["is_xfmr"] else (ctype if ctype in ("line", "cable") else "line")
        # Operating voltage of a line: the comment's voltage if given, otherwise
        # the shared voltage of its ends, otherwise the higher of the two.
        if b["is_xfmr"]:
            b["kv"] = max(x for x in (fkv, tkv) if x is not None)
        elif ckv is not None:
            b["kv"] = ckv
        elif fkv == tkv:
            b["kv"] = fkv
        else:
            b["kv"] = max(x for x in (fkv, tkv) if x is not None)
    return rule


# ======================================================================
# Loading one grid
# ======================================================================
# The main loader. Reads one grid (the .m file plus any extra CSV files named in the config)
# and gathers everything the other scripts need about it.
# In:
#   gcfg - this grid's section of the config (case file, CSV files, options)
# Out:
#   a dictionary with:
#     buses, branches, gens, dclines - the grid's elements (branches tagged transformer/line)
#     base_kv - each bus's voltage
#     bus_name, bus_lat, bus_lon, bus_area - names, coordinates and areas, where available
#     extra_capacity - generation listed outside mpc.gen (e.g. KPG's solar/wind files)
#     label, case, baseMVA, transformer_rule, substation_grouping - basic info and settings
#     notes - where each piece of data came from
def load_grid(gcfg):
    """Load one grid described by a config entry. Returns a dict with buses,
    branches (each tagged is_xfmr / kind / kv), gens (each with fuel and
    name), dclines, coordinates and names if available, extra capacity, and a
    list of notes describing where each piece of data came from."""
    d = parse_matpower(gcfg["case"])
    notes = []
    base_kv = {b["bus_i"]: b["baseKV"] for b in d["buses"]}
    bus_ids = [b["bus_i"] for b in d["buses"]]

    # ---- transformers vs lines
    rule = classify_transformers(d["branches"], base_kv, gcfg.get("transformer_rule", "auto"))
    notes.append(f"transformers identified by rule: {rule}")

    # ---- bus names and coordinates
    bus_name, bus_lat, bus_lon, bus_area = {}, {}, {}, {}
    # Option 1: names, coordinates and areas come from a separate bus CSV file.
    if gcfg.get("bus_csv"):
        bc = gcfg["bus_csv"]
        rows, src = _read_csv(bc["path"], needs=("bus", "lat", "lon"))
        cb = _pick_column(rows, src, "bus", bc.get("bus"))
        clat = _pick_column(rows, src, "lat", bc.get("lat"))
        clon = _pick_column(rows, src, "lon", bc.get("lon"))
        cname = _optional_column(rows, src, "name", bc.get("name", "auto"))
        carea = _optional_column(rows, src, "area", bc.get("area", "auto"))
        ckv = _optional_column(rows, src, "kv", bc.get("kv", "auto"))
        kv_mismatch = []
        for r in rows:
            bi = int(float(r[cb]))
            bus_lat[bi], bus_lon[bi] = _num(r[clat]), _num(r[clon])
            if cname:
                bus_name[bi] = str(r[cname]).strip()
            if carea and str(r[carea]).strip():
                bus_area[bi] = str(r[carea]).strip()
            if ckv and bi in base_kv and _num(r[ckv]) != base_kv[bi]:
                kv_mismatch.append(bi)
        unknown = sorted(set(bus_lat) - set(bus_ids))
        if unknown:
            notes.append(f"WARNING: {len(unknown)} buses in {os.path.basename(src)} are not in the case file "
                         f"(e.g. {unknown[:5]}); check that its ID column matches bus_i")
        missing = [b for b in bus_ids if b not in bus_lat]
        if missing:
            notes.append(f"WARNING: {len(missing)} case-file buses have no coordinates (e.g. {missing[:5]})")
        if kv_mismatch:
            notes.append(f"WARNING: {len(kv_mismatch)} buses have a different voltage in "
                         f"{os.path.basename(src)} than in the case file (e.g. {kv_mismatch[:5]})")
        notes.append(f"coordinates from {os.path.basename(src)} (columns {cb}, {clat}, {clon}"
                     f"{', name ' + cname if cname else ''}{', area ' + carea if carea else ''})")

        # Optional second table translating area codes into area names
        # (KPG: bus_area_codes_<year>.csv, keyed by "area").
        if bus_area and bc.get("area_names"):
            an = bc["area_names"]
            arows, asrc = _read_csv(an["path"], needs=("area", "area_name"))
            ccode = _pick_column(arows, asrc, "area", an.get("code"))
            cnm = _pick_column(arows, asrc, "area_name", an.get("name"))
            names_by_code = {str(r[ccode]).strip(): str(r[cnm]).strip() for r in arows}
            unmatched = sorted({a for a in bus_area.values() if a not in names_by_code})
            bus_area = {b: names_by_code.get(a, f"area {a}") for b, a in bus_area.items()}
            notes.append(f"area names from {os.path.basename(asrc)} (columns {ccode}, {cnm})"
                         + (f"; WARNING: codes {unmatched} have no name" if unmatched else ""))
    else:
        # Option 2: they are stored inside the .m file itself (mpc.bus_name, mpc.coordinates).
        cells = d["cells"]
        if cells["bus_name"]:
            # Embedded cell arrays are in bus order, matching sorted bus_i.
            bus_name = {bi: n for bi, n in zip(bus_ids, cells["bus_name"])}
        if cells["coordinates"]:
            order = gcfg.get("embedded_coordinate_order", "lat,lon")
            for bi, entry in zip(bus_ids, cells["coordinates"]):
                a, b_ = [float(v) for v in entry.split(",")]
                lat, lon = (a, b_) if order == "lat,lon" else (b_, a)
                bus_lat[bi], bus_lon[bi] = lat, lon
            notes.append(f"coordinates from embedded mpc.coordinates ({order})")
    if not bus_lat:
        notes.append("no bus coordinates available: geographic metrics and maps are skipped")
    bus_lat = {k: v for k, v in bus_lat.items() if not math.isnan(v)}
    bus_lon = {k: v for k, v in bus_lon.items() if k in bus_lat}

    # ---- generator fuel and names (priority: CSV > mpc.fuel > row comments)
    gens = d["gens"]
    fuel, names, fuel_src = None, None, None
    if gcfg.get("generator_csv"):
        gc = gcfg["generator_csv"]
        rows, src = _read_csv(gc["path"])
        if len(rows) != len(gens):
            raise ValueError(f"{src} has {len(rows)} rows but mpc.gen has {len(gens)}; "
                             f"generator metadata is matched to mpc.gen by row order.")
        # If the file also lists each generator's bus, use it to prove the row
        # order matches mpc.gen instead of assuming it.
        cbus = _optional_column(rows, src, "bus", gc.get("bus", "auto"))
        if cbus:
            bad = [i + 1 for i, (r, g) in enumerate(zip(rows, gens)) if int(float(r[cbus])) != g["bus"]]
            if bad:
                raise ValueError(f"{src}: rows {bad[:10]} list a different bus ({cbus}) than the same row of "
                                 f"mpc.gen, so the file is not in mpc.gen order.")
            notes.append(f"generator metadata row order verified against mpc.gen using column {cbus}")
        if gc.get("fuel", "auto") is not None:      # "fuel": null -> take names only
            try:
                cf = _pick_column(rows, src, "fuel", gc.get("fuel"))
                fuel = [r[cf] for r in rows]
                fuel_src = f"{os.path.basename(src)} column {cf}"
            except KeyError:
                if gc.get("fuel") not in (None, "auto"):
                    raise
        name_cols = gc.get("name", "auto")
        if isinstance(name_cols, list):          # e.g. ["plant_name_kor", "unit_name"] -> "포천복합 #1"
            for c in name_cols:
                _pick_column(rows, src, "name", c)
            names = [" ".join(str(r[c]).strip() for c in name_cols if str(r[c]).strip()) for r in rows]
            notes.append(f"generator names from {os.path.basename(src)} columns {name_cols}")
        else:
            cn = _optional_column(rows, src, "name", name_cols)
            if cn:
                names = [r[cn] for r in rows]
                notes.append(f"generator names from {os.path.basename(src)} column {cn}")
    if fuel is not None:
        pass
    elif d["cells"]["fuel"]:
        fuel, fuel_src = list(d["cells"]["fuel"]), "embedded mpc.fuel"
    elif all(g["comment"] for g in gens):
        fuel, fuel_src = [g["comment"] for g in gens], "generator row comments"
    if names is None and d["cells"]["gentype"]:
        names = list(d["cells"]["gentype"])

    if fuel is not None:
        # Fix a known data problem: one extra fuel entry (Ghana V3 lists 25 fuels for 24 generators).
        fix = gcfg.get("fuel_fix")
        if len(fuel) == len(gens) + 1 and fix and fix.get("drop_one") in fuel:
            fuel = list(fuel)
            fuel.remove(fix["drop_one"])
            notes.append(f"fuel list had one surplus '{fix['drop_one']}' entry; removed per config fuel_fix")
        if len(fuel) != len(gens):
            notes.append(f"fuel count ({len(fuel)}) != generator count ({len(gens)}); fuel set to unknown")
            fuel = ["unknown"] * len(gens)
        else:
            notes.append(f"generator fuel from {fuel_src}")
    else:
        fuel = ["unknown"] * len(gens)
        notes.append("no generator fuel information")
    if names is None or len(names) != len(gens):
        names = [f"gen {i + 1}" for i in range(len(gens))]
    for g, f, n in zip(gens, fuel, names):
        g["fuel"] = normalize_fuel(f)
        g["name"] = n

    # ---- extra capacity not in mpc.gen (e.g. KPG's solar/wind/hydro files)
    extra = []
    for ec in gcfg.get("extra_capacity_csvs", []):
        rows, src = _read_csv(ec["path"])
        cb = _pick_column(rows, src, "bus", ec.get("bus"))
        ccap = _pick_column(rows, src, "capacity", ec.get("capacity"))
        cfuel = ec.get("fuel_column")
        if cfuel:
            _pick_column(rows, src, "fuel", cfuel)
        kept, total = 0, 0.0
        for r in rows:
            cap = _num(r[ccap])
            if math.isnan(cap) or cap <= 0:
                continue        # KPG lists every bus, mostly with 0 MW; only real capacity is kept
            f = r[cfuel] if cfuel else ec.get("fuel", "unknown")
            extra.append({"bus": int(float(r[cb])), "fuel": normalize_fuel(f), "Pmax": cap})
            kept += 1
            total += cap
        notes.append(f"extra capacity from {os.path.basename(src)} (columns {cb}, {ccap}): "
                     f"{kept} buses with capacity, {total:,.0f} MW")

    return {
        "label": gcfg.get("label", os.path.basename(gcfg["case"])),
        "case": gcfg["case"],
        "baseMVA": d["baseMVA"],
        "buses": d["buses"], "branches": d["branches"], "gens": gens, "dclines": d["dclines"],
        "base_kv": base_kv,
        "bus_name": bus_name, "bus_lat": bus_lat, "bus_lon": bus_lon, "bus_area": bus_area,
        "extra_capacity": extra,
        "transformer_rule": rule,
        "substation_grouping": gcfg.get("substation_grouping", "auto"),
        "substation_name_pattern": gcfg.get("substation_name_pattern"),
        "substation_radius_km": gcfg.get("substation_radius_km", 1.0),
        "notes": notes,
    }


# ======================================================================
# Substations
# ======================================================================
# Default pattern for bus names like 'Tafo_161kV': removing '_161kV' gives the site name 'Tafo'.
# A config can give its own pattern with "substation_name_pattern" (see README.md, "How substations are grouped").
SUB_SUFFIX = re.compile(r"_\d+(\.\d+)?kV$")


# Distance between two points on Earth.
# In:
#   lat1 - latitude of the first point
#   lon1 - longitude of the first point
#   lat2 - latitude of the second point
#   lon2 - longitude of the second point
# Out:
#   the distance in km
def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dlmb = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


# Decides which buses belong to the same physical substation (site).
# In:
#   grid - a grid from load_grid
#   method - 'name_suffix', 'transformer', 'coordinates', 'none', or 'auto' (default: from the config)
#   radius_km - for 'coordinates': buses closer than this share a site
#               (default: the config's "substation_radius_km", or 1 km)
# Out:
#   {site name: [bus numbers at that site]}
def group_substations(grid, method=None, radius_km=None):
    """
    Group bus numbers into physical substations. Methods:
      name_suffix  buses named '<site>_<kV>kV' share a site (the Ghana files)
      transformer  buses joined by a transformer branch share a site
      coordinates  buses within radius_km of each other share a site
      none         every bus is its own site (e.g. KPG, whose buses are regions)
      auto         name_suffix if >= 90% of names fit the pattern; otherwise
                   transformer if the grid has transformers; otherwise none.
    Returns {site_name: [bus_i, ...]}. The method used is stored in
    grid["grouping_used"].
    """
    method = method or grid.get("substation_grouping", "auto")
    radius_km = radius_km or grid.get("substation_radius_km", 1.0)
    # The part of a bus name to remove to get its site name; default '_161kV'-style endings.
    suffix = re.compile(grid["substation_name_pattern"]) if grid.get("substation_name_pattern") else SUB_SUFFIX
    bus_ids = [b["bus_i"] for b in grid["buses"]]
    names = grid["bus_name"]
    if method == "auto":
        if names and sum(1 for b in bus_ids if suffix.search(names.get(b, ""))) >= 0.9 * len(bus_ids):
            method = "name_suffix"
        elif any(b["is_xfmr"] for b in grid["branches"]):
            method = "transformer"
        else:
            method = "none"
    grid["grouping_used"] = method

    # Helper: a bus's name.
    # In:
    #   bi - a bus number
    # Out:
    #   the bus's name, or 'bus N' if it has none
    def label(bi):
        return names.get(bi, f"bus {bi}")

    if method == "name_suffix":
        groups = defaultdict(list)
        for bi in bus_ids:
            groups[suffix.sub("", label(bi))].append(bi)
        return dict(groups)
    if method == "none":
        return {label(bi): [bi] for bi in bus_ids}

    # transformer / coordinates: union-find over pairs that belong together
    parent = {bi: bi for bi in bus_ids}

    # Helper: finds which group a bus currently belongs to.
    # In:
    #   x - a bus number
    # Out:
    #   the bus number that represents its group
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    # Helper: merges the groups of two buses into one.
    # In:
    #   a - a bus number
    #   b - another bus number
    # Out:
    #   nothing (updates the groups in place)
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    if method == "transformer":
        for br in grid["branches"]:
            if br["is_xfmr"] and br["f_bus"] in parent and br["t_bus"] in parent:
                union(br["f_bus"], br["t_bus"])
    elif method == "coordinates":
        lat, lon = grid["bus_lat"], grid["bus_lon"]
        located = [b for b in bus_ids if b in lat]
        for i, a in enumerate(located):
            for b in located[i + 1:]:
                if haversine_km(lat[a], lon[a], lat[b], lon[b]) <= radius_km:
                    union(a, b)
    else:
        raise ValueError(f"unknown substation grouping method: {method}")

    members = defaultdict(list)
    for bi in bus_ids:
        members[find(bi)].append(bi)
    groups = {}
    for root, bl in members.items():
        key = label(sorted(bl)[0]) if len(bl) == 1 else suffix.sub("", label(sorted(bl)[0]))
        while key in groups:
            key += "*"
        groups[key] = sorted(bl)
    return groups


# Loads the config and both grids in one call; this is what the other scripts call first.
# In:
#   config_path - path to the config file
# Out:
#   cfg - the config
#   base - the baseline grid
#   gen - the generated grid, or None if the config has none
def load_comparison(config_path):
    """Convenience: load the config and both grids. Returns (cfg, baseline, generated)."""
    cfg = load_config(config_path)
    base = load_grid(cfg["grids"]["baseline"])
    gen = load_grid(cfg["grids"]["generated"]) if cfg["grids"].get("generated") else None
    return cfg, base, gen
