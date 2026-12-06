"""
sites.py -- shared building blocks for the validation levels.

Every level that compares a generated grid with its baseline needs the same
first step: decide which generated substation corresponds to which baseline
substation. This file does that once, so all levels use the same matching.

  build_sites       one grid -> its substations (sites): position, voltages, load, generation
  match_sites       generated sites -> baseline sites (by location, with names breaking ties)
  line_corridors    one grid's lines grouped into corridors (site A - site B)
  matching_options  the matching settings from the config ("levels": {"matching": {...}})

Matching rule (same as the Cascades comparison):
  1. Find the nearest baseline site to the generated site.
  2. Every baseline site within tie_km (1 km) of that nearest distance is a
     candidate; a candidate whose name agrees with the generated site's name wins,
     otherwise the nearest one is used.
  3. If the nearest site is not at the same spot (more than tie_km away), a
     baseline site with an agreeing name up to name_slack_km (5 km) farther than
     the nearest one is preferred (e.g. 'Bibiani Substation' -> Bibiani at 20.7 km
     rather than Asawinso at 17.3 km). Sites at the same spot are never re-matched
     by name, because generated names are not always reliable.
  4. Generated sites farther than max_km (25 km) from every baseline site stay unmatched.
  5. A config can force or forbid a match with "site_matches".
Several generated sites may match the same baseline site (for example a
generating station and the substation next to it).
"""
import math
import re
from collections import defaultdict

import grid_io

# Defaults; a config can change them under "levels": {"matching": {...}}.
DEFAULT_MATCHING = {"max_km": 25.0, "tie_km": 1.0, "name_slack_km": 5.0, "name_stopwords": [], "site_matches": {}}

# Words that say nothing about which place a name refers to.
NAME_STOPWORDS = {"substation", "substaion", "sub", "station", "gridco", "power", "plant", "generating",
                  "hydro", "site", "the", "of", "and", "ii", "iii", "bsp", "gs", "ss", "kv"}


# Reads the matching settings from the config, filling in defaults.
# In:
#   cfg - the config (from grid_io.load_config)
# Out:
#   {"max_km", "tie_km", "name_slack_km", "name_stopwords", "site_matches"}
def matching_options(cfg):
    opts = dict(DEFAULT_MATCHING)
    opts.update((cfg.get("levels") or {}).get("matching") or {})
    return opts


# Builds the list of substations (sites) of one grid.
# In:
#   grid - a grid from grid_io.load_grid
# Out:
#   sites - {site name: {"name", "buses", "lat", "lon", "kvs", "load", "cap", "gen_names"}}
#           lat/lon is the average position of the site's buses (None if it has none);
#           kvs is the set of bus voltages; load is the total Pd (MW);
#           cap is {fuel: MW} of generation at the site (mpc.gen plus any extra capacity)
#   site_of_bus - {bus number: site name}
def build_sites(grid):
    groups = grid_io.group_substations(grid)
    pd = {b["bus_i"]: b["Pd"] for b in grid["buses"]}
    site_of_bus, sites = {}, {}
    for name, buses in groups.items():
        located = [b for b in buses if b in grid["bus_lat"]]
        sites[name] = {
            "name": name, "buses": buses,
            "lat": sum(grid["bus_lat"][b] for b in located) / len(located) if located else None,
            "lon": sum(grid["bus_lon"][b] for b in located) / len(located) if located else None,
            "kvs": {grid["base_kv"][b] for b in buses},
            "load": sum(pd.get(b, 0.0) for b in buses),
            "cap": defaultdict(float), "gen_names": [],
        }
        for b in buses:
            site_of_bus[b] = name
    for g in grid["gens"]:
        s = site_of_bus.get(g["bus"])
        if s and not math.isnan(g["Pmax"]):
            sites[s]["cap"][g["fuel"]] += g["Pmax"]
            if g.get("name"):
                sites[s]["gen_names"].append(g["name"])
    for e in grid["extra_capacity"]:
        s = site_of_bus.get(e["bus"])
        if s and not math.isnan(e["Pmax"]):
            sites[s]["cap"][e["fuel"]] += e["Pmax"]
    return sites, site_of_bus


# Splits a name into its meaningful words: 'CapeCoast' -> {'cape', 'coast'},
# 'Bui Hydro Substation' -> {'bui'}.
# In:
#   name - a site name
#   extra_stopwords - more words to ignore (from the config)
# Out:
#   the set of meaningful words, lowercase
def name_tokens(name, extra_stopwords=()):
    stop = NAME_STOPWORDS | {w.lower() for w in extra_stopwords}
    words = re.findall(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+", name)
    return {w.lower() for w in words if w.lower() not in stop}


# Checks whether two site names look like the same place.
# In:
#   a - one site name
#   b - another site name
#   extra_stopwords - more words to ignore (from the config)
# Out:
#   True if they share a word (or one word starts with the other, for words of 4+ letters)
def names_agree(a, b, extra_stopwords=()):
    ta, tb = name_tokens(a, extra_stopwords), name_tokens(b, extra_stopwords)
    joined_b = re.sub(r"[^a-z]", "", b.lower())
    for x in ta:
        if x in tb or (len(x) >= 4 and len(joined_b) >= 4 and joined_b.startswith(x)):
            return True
        if any(len(x) >= 4 and len(y) >= 4 and (x.startswith(y) or y.startswith(x)) for y in tb):
            return True
    return False


# Distance between two sites, or None if either has no position.
# In:
#   s1 - a site (from build_sites)
#   s2 - another site
# Out:
#   the distance in km, or None
def site_km(s1, s2):
    if s1["lat"] is None or s2["lat"] is None:
        return None
    return grid_io.haversine_km(s1["lat"], s1["lon"], s2["lat"], s2["lon"])


# Matches every generated site to a baseline site.
# In:
#   base_sites - baseline sites (from build_sites)
#   gen_sites - generated sites (from build_sites)
#   opts - matching settings (from matching_options)
# Out:
#   {generated site name: {"match": baseline site name or None, "km": distance or None,
#                          "how": how it was matched, in words, "name_agrees": True/False}}
def match_sites(base_sites, gen_sites, opts):
    stop = opts["name_stopwords"]
    forced = opts["site_matches"]
    out = {}
    for gname, gs in gen_sites.items():
        if gname in forced:
            m = forced[gname]
            if m is not None and m not in base_sites:
                raise ValueError(f'levels.matching.site_matches: "{m}" is not a baseline site name')
            out[gname] = {"match": m, "km": site_km(gs, base_sites[m]) if m else None,
                          "how": "set in the config" if m else "set to unmatched in the config",
                          "name_agrees": bool(m) and names_agree(gname, m, stop)}
            continue
        if gs["lat"] is None:
            # no position: match by name alone, only if exactly one baseline site agrees
            named = [b for b in base_sites if names_agree(gname, b, stop)]
            out[gname] = ({"match": named[0], "km": None, "how": "name only (no coordinates)", "name_agrees": True}
                          if len(named) == 1 else
                          {"match": None, "km": None, "how": "no coordinates and no unique name match",
                           "name_agrees": False})
            continue
        dists = sorted((site_km(gs, bs), b) for b, bs in base_sites.items() if bs["lat"] is not None)
        if not dists:
            out[gname] = {"match": None, "km": None, "how": "baseline has no coordinates", "name_agrees": False}
            continue
        dmin, nearest = dists[0]
        if dmin > opts["max_km"]:
            out[gname] = {"match": None, "km": dmin, "name_agrees": False,
                          "how": f"nearest baseline site is {nearest} at {dmin:.1f} km"}
            continue
        near = [(km, b) for km, b in dists if km <= dmin + opts["tie_km"]]
        named = [(km, b) for km, b in near if names_agree(gname, b, stop)]
        if not named and dmin > opts["tie_km"]:
            # not at the same spot as any baseline site: accept a same-name site a little farther away
            named = [(km, b) for km, b in dists
                     if km <= min(dmin + opts["name_slack_km"], opts["max_km"]) and names_agree(gname, b, stop)]
        km, b = (named or near)[0]
        if named and b != nearest and km > dmin + opts["tie_km"]:
            how = f"name, {km - dmin:.1f} km farther than the nearest site ({nearest})"
        elif named:
            how = "location + name"
        elif len(near) == 1:
            how = "location only"
        else:
            how = "location; tied with " + ", ".join(x for _, x in near[1:])
        out[gname] = {"match": b, "km": km, "how": how, "name_agrees": bool(named)}
    return out


# Finds the baseline sites that lie inside the area the generated grid covers: inside the
# outline drawn around all generated sites, or within buffer_km of a generated site.
# Used so that baseline sites in, say, a neighbouring country the generated grid does not
# model are reported separately instead of counting as "missing".
# In:
#   base_sites - baseline sites (from build_sites)
#   gen_sites - generated sites (from build_sites)
#   buffer_km - how far beyond the generated sites the area extends
# Out:
#   the set of baseline site names inside the area (all of them if positions are missing)
def inside_generated_area(base_sites, gen_sites, buffer_km):
    from scipy.spatial import Delaunay
    gpts = [(s["lon"], s["lat"]) for s in gen_sites.values() if s["lat"] is not None]
    if len(gpts) < 3:
        return set(base_sites)
    try:
        hull = Delaunay(gpts)
    except Exception:                                   # all points on a line, etc.
        hull = None
    inside = set()
    for n, s in base_sites.items():
        if s["lat"] is None:
            inside.add(n)
        elif hull is not None and hull.find_simplex((s["lon"], s["lat"])) >= 0:
            inside.add(n)
        elif min(grid_io.haversine_km(s["lat"], s["lon"], la, lo) for lo, la in gpts) <= buffer_km:
            inside.add(n)
    return inside


# Groups a grid's in-service lines (not transformers) into corridors between sites.
# In:
#   grid - a grid from grid_io.load_grid
#   site_of_bus - {bus number: site name} (from build_sites)
#   rename - optional {site name: new name or None}; used to express generated sites
#            in baseline names. A site mapped to None keeps its own name, marked '[unmatched] ...'
#   min_kv - only lines at or above this voltage (None = all lines)
# Out:
#   corridors - {(site A, site B) sorted: {"circuits", "kvs", "branches"}} between two different sites
#   internal - number of lines whose two ends fall in the same site
def line_corridors(grid, site_of_bus, rename=None, min_kv=None):
    corridors, internal = {}, 0
    for k, br in enumerate(grid["branches"]):
        if br["status"] != 1 or br["is_xfmr"]:
            continue
        if min_kv is not None and br["kv"] < min_kv:
            continue
        ends = []
        for bus in (br["f_bus"], br["t_bus"]):
            s = site_of_bus[bus]
            if rename is not None:
                s = rename.get(s) or f"[unmatched] {s}"
            ends.append(s)
        if ends[0] == ends[1]:
            internal += 1
            continue
        key = tuple(sorted(ends))
        c = corridors.setdefault(key, {"circuits": 0, "kvs": set(), "branches": []})
        c["circuits"] += 1
        c["kvs"].add(br["kv"])
        c["branches"].append(k)
    return corridors, internal


# Lowest line voltage in a grid (lines only, in service).
# In:
#   grid - a grid from grid_io.load_grid
# Out:
#   the voltage in kV, or None if the grid has no lines
def lowest_line_kv(grid):
    kvs = [br["kv"] for br in grid["branches"] if br["status"] == 1 and not br["is_xfmr"]]
    return min(kvs) if kvs else None
