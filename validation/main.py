"""
Applies the Birchfield et al. (2017) synthetic-grid validation metrics to two
MATPOWER case files and prints a side-by-side comparison:
  - GhanaGrid_V3.m          : hand-built, twice-validated reference grid
  - ghana_ac_feasible.m     : automatically generated grid (framework tool)

Run: python main.py
"""
import re
import math
import json
from collections import defaultdict, Counter
import numpy as np
import networkx as nx
from scipy.spatial import Delaunay

# logic for parsing through .m file data
# this stuff I trust Claude with because it's just simple parsing
def extract_block(text, field, open_ch, close_pat):
    m = re.search(r"mpc\." + re.escape(field) + r"\s*=\s*" + re.escape(open_ch), text)
    if not m:
        return None
    start = m.end()
    end = text.index(close_pat, start)
    return text[start:end]

def strip_comment(line):
    idx = line.find("%")
    return line[:idx] if idx != -1 else line

def parse_case(path):
    with open(path, "r") as f:
        text = f.read()

    # bus: bus_i type Pd Qd Gs Bs area Vm Va baseKV zone Vmax Vmin
    bus_raw = extract_block(text, "bus", "[", "];")
    buses = []
    for line in bus_raw.splitlines():
        core = strip_comment(line).strip()
        if not core:
            continue
        parts = core.split()
        if len(parts) < 10:
            continue
        vals = [float(p.rstrip(';')) for p in parts]
        buses.append({"bus_i": int(vals[0]), "Pd": vals[2], "Qd": vals[3], "baseKV": vals[9]})
    buses.sort(key=lambda b: b["bus_i"])

    # branch: fbus tbus r x b rateA rateB rateC ratio angle status angmin angmax
    branch_raw = extract_block(text, "branch", "[", "];")
    branches = []
    for line in branch_raw.splitlines():
        raw = line.strip()
        if not raw or raw.startswith("%"):
            continue
        core = strip_comment(line).strip()
        if not core:
            continue
        parts = core.split()
        if len(parts) < 11:
            continue
        vals = parts
        branches.append({
            "f_bus": int(float(vals[0])), "t_bus": int(float(vals[1])),
            "r": float(vals[2]), "x": float(vals[3]), "b": float(vals[4]),
            "rateA": float(vals[5]), "status": int(float(vals[10])),
        })

    # gen: bus Pg Qg Qmax Qmin Vg mBase status Pmax Pmin
    gen_raw = extract_block(text, "gen", "[", "];")
    gens = []
    for line in gen_raw.splitlines():
        core = strip_comment(line).strip()
        if not core:
            continue
        parts = core.split()
        if len(parts) < 9:
            continue
        vals = [float(p.rstrip(';')) for p in parts]
        gens.append({"bus": int(vals[0]), "Pg": vals[1], "Qg": vals[2], "Qmax": vals[3],
                     "Qmin": vals[4], "status": int(vals[7]), "Pmax": vals[8]})

    def parse_cellarray(field):
        raw = extract_block(text, field, "{", "};")
        if raw is None:
            return None
        out = []
        for line in raw.splitlines():
            core = strip_comment(line).strip()
            m = re.search(r"'([^']*)'", core)
            if m:
                out.append(m.group(1))
        return out

    bus_names = parse_cellarray("bus_name")
    coords_raw = parse_cellarray("coordinates")
    fuel = parse_cellarray("fuel")
    gentype = parse_cellarray("gentype")

    bus_name = {}
    bus_lat, bus_lon = {}, {}
    if bus_names:
        for i, name in enumerate(bus_names):
            bus_name[i + 1] = name
    if coords_raw:
        for i, entry in enumerate(coords_raw):
            lat_s, lon_s = entry.split(",")
            bus_lat[i + 1] = float(lat_s.strip())
            bus_lon[i + 1] = float(lon_s.strip())

    return {
        "buses": buses, "branches": branches, "gens": gens,
        "bus_name": bus_name, "bus_lat": bus_lat, "bus_lon": bus_lon,
        "fuel": fuel, "gentype": gentype,
    }

#this regex is a matter of efficiency for looking at substation names 
SUB_SUFFIX = re.compile(r"_\d+(\.\d+)?kV$")

# takes parsed data and groups each substation name to its corresponding buses
def group_substations(data):
    bus_ids = [b["bus_i"] for b in data["buses"]]
    if not data["bus_name"]:
        return {b: [b] for b in bus_ids}
    groups = defaultdict(list)
    for b in bus_ids:
        name = data["bus_name"].get(b, f"bus_{b}")
        key = SUB_SUFFIX.sub("", name)
        groups[key].append(b)
    return groups

# distance between two points on a sphere for use with topological analysis I guess?
def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))

# to avoid panicking on encountering runtime mathematical error
def pct(n, d):
    return 100.0 * n / d if d else float("nan")

# uses a bunch of inner helper functions and predicate functions (small functions that return booleans)
# in order to build up one big dict for each of the 18 Birchfield metrics
# again lots of python logic that I trust Claude with understanding
# BUT with computing topology there is a lot of pretty complex application of topology computing equations
# to get the MST and Delauney stats (might be worth verifying how accurate these really are)
def compute_metrics(data, label):
    buses = data["buses"]
    branches = [b for b in data["branches"] if b["status"] == 1]
    gens = data["gens"]
    baseKV = {b["bus_i"]: b["baseKV"] for b in buses}
    Pd = {b["bus_i"]: b["Pd"] for b in buses}

    subs = group_substations(data)
    n_sub = len(subs)

    m = {}
    m["n_buses"] = len(buses)
    m["n_substations"] = n_sub
    m["buses_per_substation_mean"] = np.mean([len(v) for v in subs.values()])

    def sub_has(pred):
        return sum(1 for members in subs.values() if any(pred(bi) for bi in members))

    m["pct_sub_lt200kV"] = pct(sub_has(lambda bi: baseKV[bi] < 200), n_sub)
    m["pct_sub_ge201kV"] = pct(sub_has(lambda bi: baseKV[bi] >= 201), n_sub)
    m["pct_sub_with_load"] = pct(sub_has(lambda bi: Pd[bi] > 0), n_sub)

    load_vals = [p for p in Pd.values() if p > 0]
    m["load_per_bus_mean_MW"] = np.mean(load_vals) if load_vals else float("nan")
    m["total_load_MW"] = sum(Pd.values())

    gen_bus_set = set(g["bus"] for g in gens)
    m["pct_sub_with_gen"] = pct(sub_has(lambda bi: bi in gen_bus_set), n_sub)

    total_cap = sum(g["Pmax"] for g in gens)
    m["gen_cap_to_load_ratio"] = total_cap / m["total_load_MW"] if m["total_load_MW"] else float("nan")
    m["n_generators"] = len(gens)
    caps = [g["Pmax"] for g in gens if g["Pmax"] > 0]
    m["pct_gen_25_200MW"] = pct(sum(1 for c in caps if 25 <= c <= 200), len(caps))
    m["pct_gen_gt200MW"] = pct(sum(1 for c in caps if c > 200), len(caps))

    m["pct_gen_committed"] = pct(sum(1 for g in gens if g["status"] == 1), len(gens))
    committed = [g for g in gens if g["status"] == 1 and g["Pmax"] > 0]
    m["pct_gen_dispatched_gt80pct"] = pct(
        sum(1 for g in committed if g["Pg"] / g["Pmax"] > 0.8), len(committed))

    qp_ratios = [g["Qmax"] / g["Pmax"] for g in gens if g["Pmax"] > 0]
    m["pct_gen_QP_ratio_in_range"] = pct(sum(1 for r in qp_ratios if 0.40 <= r <= 0.55), len(qp_ratios))

    # transformer vs line split
    xfmr = [b for b in branches if baseKV.get(b["f_bus"]) != baseKV.get(b["t_bus"])]
    lines = [b for b in branches if baseKV.get(b["f_bus"]) == baseKV.get(b["t_bus"])]
    m["n_transformer_branches"] = len(xfmr)
    m["n_line_branches"] = len(lines)

    # Birchfield Eq. 1: X_pu_on_transformer_base = X_pu_on_system_base * (S_transformer_base / S_system_base).
    # The case format has no explicit transformer-base-MVA field, so rateA (the
    # branch's MVA rating) is used as the best available proxy for each
    # transformer's own base, per common MATPOWER convention.
    SYSTEM_BASE = 100.0  # mpc.baseMVA in both files
    xfmr_x_rescaled = [b["x"] * (b["rateA"] / SYSTEM_BASE) for b in xfmr if b["rateA"] > 0]
    m["n_xfmr_rateA_missing_or_zero"] = len(xfmr) - len(xfmr_x_rescaled)
    m["pct_xfmr_x_in_0.05_0.2_TRANSFORMER_BASE"] = pct(
        sum(1 for x in xfmr_x_rescaled if 0.05 <= x <= 0.2), len(xfmr_x_rescaled))
    m["xfmr_rateA_distinct_values"] = sorted(set(round(b["rateA"], 1) for b in xfmr))

    # per-km line reactance (needs coordinates); grouped by voltage
    have_coords = bool(data["bus_lat"])
    per_km_by_kv = defaultdict(list)
    line_len_by_kv = defaultdict(list)
    if have_coords:
        for b in lines:
            f, t = b["f_bus"], b["t_bus"]
            if f not in data["bus_lat"] or t not in data["bus_lat"]:
                continue
            d_km = haversine_km(data["bus_lat"][f], data["bus_lon"][f],
                                 data["bus_lat"][t], data["bus_lon"][t])
            if d_km > 0.01:
                kv = baseKV[f]
                per_km_by_kv[kv].append(b["x"] / d_km)
                line_len_by_kv[kv].append(d_km)
    m["per_km_reactance_by_kv_median"] = {kv: float(np.median(v)) for kv, v in per_km_by_kv.items()}

    # SUPPLEMENTARY ONLY -- fine-grained per-exact-voltage breakdown (69/161/225/330
    # kept separate, all substations pooled regardless of connectivity). This does
    # NOT match Birchfield's actual two-tier, largest-network-only definition of
    # this metric -- see topology_by_tier below for the metric that does.
    subs_by_kv = defaultdict(set)
    for key, members in subs.items():
        for bi in members:
            subs_by_kv[baseKV[bi]].add(key)
    lines_by_kv = Counter(baseKV[b["f_bus"]] for b in lines)
    m["lines_per_substation_by_kv"] = {
        kv: lines_by_kv[kv] / len(subs_by_kv[kv]) for kv in subs_by_kv if subs_by_kv[kv]
    }

    # ---- topology, computed per Birchfield's actual protocol: SEPARATELY for
    # each voltage tier ("115-200kV" and "201kV+"), restricted to the SINGLE
    # LARGEST connected network at that tier (paper: "subset networks with at
    # least 50 substations" / "Largest Network 201+ kV" / "Largest Network
    # 115-200 kV" in Table 5) -- not every substation at that voltage pooled
    # together, and never combined across voltage tiers.
    have_coords = bool(data["bus_lat"])
    m["topology_by_tier"] = {}
    if have_coords:
        sub_coord = {}
        for key, members in subs.items():
            lats = [data["bus_lat"][b] for b in members if b in data["bus_lat"]]
            lons = [data["bus_lon"][b] for b in members if b in data["bus_lon"]]
            if lats:
                sub_coord[key] = (np.mean(lats), np.mean(lons))
        bus_to_sub = {bi: key for key, members in subs.items() for bi in members}

        TIERS = {"115-200kV": {69.0, 161.0}, "201kV+": {225.0, 330.0}}
        for tier_name, kv_set in TIERS.items():
            tier_lines = [b for b in lines if baseKV.get(b["f_bus"]) in kv_set]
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
            n_lines_in_largest = sum(1 for b in tier_lines
                                      if bus_to_sub.get(b["f_bus"]) in largest and bus_to_sub.get(b["t_bus"]) in largest)
            tm = {
                "n_substations_this_voltage_total": G.number_of_nodes(),
                "n_connected_components": len(comps),
                "component_sizes": [len(c) for c in comps],
                "n_substations_largest_network": len(largest),
                "n_lines_largest_network": n_lines_in_largest,
                "lines_per_substation": n_lines_in_largest / len(largest) if largest else float("nan"),
            }
            sub_G = nx.Graph()
            for e in real_edges:
                if e in edge_len:
                    sub_G.add_edge(e[0], e[1], weight=edge_len[e])
            if sub_G.number_of_edges() > 0:
                mst = nx.minimum_spanning_tree(sub_G, weight="weight")
                mst_edges = set(tuple(sorted(e)) for e in mst.edges())
                overlap = len(real_edges & mst_edges)
                total_len = sum(edge_len[e] for e in real_edges if e in edge_len)
                mst_len = sum(d["weight"] for _, _, d in mst.edges(data=True))
                tm["pct_lines_on_mst"] = pct(overlap, len(real_edges))
                tm["total_length_km"] = total_len
                tm["mst_length_km"] = mst_len
                tm["length_to_mst_ratio"] = total_len / mst_len if mst_len else float("nan")
            keys = [k for k in largest if k in sub_coord]
            if len(keys) >= 4:
                pts = np.array([[sub_coord[k][1], sub_coord[k][0]] for k in keys])
                tri = Delaunay(pts)
                DG = nx.Graph()
                for simplex in tri.simplices:
                    for i in range(3):
                        a, b_ = simplex[i], simplex[(i + 1) % 3]
                        DG.add_edge(keys[a], keys[b_])
                seps = [nx.shortest_path_length(DG, s1, s2) for (s1, s2) in real_edges
                        if s1 in DG and s2 in DG and nx.has_path(DG, s1, s2)]
                if seps:
                    c = Counter(seps)
                    tm["delaunay_sep_1_pct"] = pct(c.get(1, 0), len(seps))
                    tm["delaunay_sep_2_pct"] = pct(c.get(2, 0), len(seps))
                    tm["delaunay_sep_3plus_pct"] = pct(sum(v for k, v in c.items() if k >= 3), len(seps))
            m["topology_by_tier"][tier_name] = tm

    return m



# below stuff is pretty basic output stuff; I again trust Claude with understanding how too handle this stuff

def fmt(v, nd=1):
    if isinstance(v, float):
        if math.isnan(v):
            return "n/a"
        return f"{v:.{nd}f}"
    return str(v)

if __name__ == "__main__":
    v3 = parse_case("data/GhanaGrid_V3.m")
    auto = parse_case("data/ghana_ac_feasible.m")

    m_v3 = compute_metrics(v3, "Validated V3")
    m_auto = compute_metrics(auto, "Auto-generated")

    with open("output/birchfield_results.json", "w") as f:
        json.dump({"validated_v3": m_v3, "auto_generated": m_auto}, f, indent=2, default=str)

    keys_scalar = [
        "n_buses", "n_substations", "buses_per_substation_mean",
        "pct_sub_lt200kV", "pct_sub_ge201kV", "pct_sub_with_load",
        "load_per_bus_mean_MW", "total_load_MW",
        "pct_sub_with_gen", "n_generators", "gen_cap_to_load_ratio",
        "pct_gen_25_200MW", "pct_gen_gt200MW",
        "pct_gen_committed", "pct_gen_dispatched_gt80pct", "pct_gen_QP_ratio_in_range",
        "n_transformer_branches", "n_line_branches",
        "pct_xfmr_x_in_0.05_0.2_TRANSFORMER_BASE", "n_xfmr_rateA_missing_or_zero",
    ]
    print(f"{'metric':42s} {'Validated V3':>15s} {'Auto-generated':>15s}")
    for k in keys_scalar:
        v1 = m_v3.get(k, float("nan"))
        v2 = m_auto.get(k, float("nan"))
        print(f"{k:42s} {fmt(v1):>15s} {fmt(v2):>15s}")

    print("\nxfmr rateA distinct values (V3): ", m_v3.get("xfmr_rateA_distinct_values"))
    print("xfmr rateA distinct values (auto):", m_auto.get("xfmr_rateA_distinct_values"))

    print("\nper-km reactance median by kV -- DESCRIPTIVE ONLY, not checked against a Table 3 band:")
    print("  V3:  ", m_v3.get("per_km_reactance_by_kv_median"))
    print("  auto:", m_auto.get("per_km_reactance_by_kv_median"))

    print("\n--- Topology, per Birchfield's actual tiered / largest-network-only protocol ---")
    for tier in ["115-200kV", "201kV+"]:
        print(f"\n[{tier}]")
        for label, mm in [("Validated V3", m_v3), ("Auto-generated", m_auto)]:
            t = mm.get("topology_by_tier", {}).get(tier, {})
            if not t:
                print(f"  {label}: (no substations at this tier)")
                continue
            print(f"  {label}: {t.get('n_substations_largest_network')} substations in largest network "
                  f"(of {t.get('n_substations_this_voltage_total')} total, "
                  f"{t.get('n_connected_components')} component(s) sized {t.get('component_sizes')})")
            print(f"    lines/substations: {fmt(t.get('lines_per_substation'), 2)}  (criterion 1.1-1.4)")
            print(f"    % lines on MST: {fmt(t.get('pct_lines_on_mst'))}  (criterion 45-55%)")
            print(f"    length/MST ratio: {fmt(t.get('length_to_mst_ratio'), 2)}  (criterion 1.2-2.2)")
            print(f"    Delaunay sep=1: {fmt(t.get('delaunay_sep_1_pct'))}%  "
                  f"sep=2: {fmt(t.get('delaunay_sep_2_pct'))}%  "
                  f"sep>=3: {fmt(t.get('delaunay_sep_3plus_pct'))}%")
