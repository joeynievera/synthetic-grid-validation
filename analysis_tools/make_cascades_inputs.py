"""
make_cascades_inputs.py
=======================
Convert the grids named in a country config (e.g. configs/ghana.json) into
input folders for the Cascades platform (ETH Zurich), one folder per grid:

    <out>/<FolderName>/System.m            the grid, in the IEEE118 layout Cascades expects
    <out>/<FolderName>/hourlyDemandBus.mat [Nbus x 8760] hourly demand per bus (MW)
    <out>/<FolderName>/coordinates.mat     [Nbus x 3] bus number, X (longitude), Y (latitude)
    <out>/<FolderName>/conversion_log.txt  every change made to the source case, and why

Usage (from the analysis_tools folder):

    python make_cascades_inputs.py configs/ghana.json ^
        --out ../../../ghana_blackout_simulation/cascades/10_Power_system ^
        --demand-mat ../../../ghana_blackout_simulation/zenodo_demand/hourlyDemandBus_GhanaGrid.mat

Then, in Cascades' configStandAlone.m, set  lfName = 'Ghana_V3';  (or 'Ghana_Auto').

What the converter changes in each case, and why (all of it is also written
to conversion_log.txt):

1. mpc.gen is padded from 10 to 21 columns with zeros. Columns 17-18 (ramp
   rates) are therefore 0, which tells Cascades to use its typical ramp rate
   for each technology (typicalValues.rampRateValues).
2. Generators that are out of service AND have Pmax <= 0 are removed, together
   with their gencost and fuel rows (the Cascades manual asks for this). A bus
   left with no generator is changed from PV (type 2) to PQ (type 1).
3. Branches identified as transformers (grid_io.classify_transformers) get a
   tap ratio of 1.0 instead of 0. In MATPOWER both mean "nominal ratio", so the
   power flow is unchanged, but Cascades only recognises a branch as a
   transformer when its ratio is non-zero (setBranchProbabilityList.m), and it
   gives transformers their own failure probability (cp.bfp(3)).
4. mpc.branch is extended to 23 columns: column 22 (expansion cost per km) is 0,
   column 23 is the line length in km (great-circle distance between the two
   end buses) or 1 for a transformer (Cascades counts transformers, not km).
5. Every bus is put in zone 1 (column 11), because Ghana has a single TSO and
   Koomson et al. ran a single-zone study.
6. mpc.genType (two columns: category, technology) and mpc.busName are added
   so Cascades can assign technology-specific ramp rates and label results.

Demand (hourlyDemandBus.mat):
  --demand-mat    the Koomson et al. nodal profile (Zenodo 10.5281/zenodo.20579370),
                  107 buses x 8760 h, built on GhanaGrid_V3. For a grid with the same
                  bus count it is used as is (after a check that its spatial shares
                  match the case's bus loads). For any other grid, the national hourly
                  total is redistributed over that grid's buses in proportion to
                  their load (Pd) in the case file.
  --demand-mode   national (default): every grid sees the same national MW each hour.
                  snapshot: the national curve is rescaled by (this grid's total Pd /
                  baseline grid's total Pd), so each grid keeps its own load level.
  --synthetic-demand
                  no file needed; builds a PLACEHOLDER profile from the paper's
                  two-peak daily shape with no seasonal variation. Use only to check
                  that Cascades runs, never for results.
"""
import argparse
import datetime
import math
import os
import re

import numpy as np
import scipy.io

import grid_io

# ----------------------------------------------------------------------
# Fuel (as normalised by grid_io.normalize_fuel) -> Cascades genType row.
# Column 2 must be one of the strings in typicalValues.codifyPowerPlantType;
# anything else is coded 600 ("Other").
# ----------------------------------------------------------------------
GENTYPE = {
    "gas":            ("Conv", "Thermal"),     # CC vs OC is unknown, so the generic thermal code (100)
    "oil":            ("Conv", "Oil"),
    "coal":           ("Conv", "Coal"),
    "nuclear":        ("Conv", "Nuclear"),
    "hydro":          ("Conv", "Hydro Dam"),
    "pumped storage": ("Conv", "Pumped Storage"),
    "biogas":         ("Conv", "Biomass"),
    "biomass":        ("Conv", "Biomass"),
    "waste":          ("Conv", "Waste"),
    "geothermal":     ("Conv", "Geothermal"),
    "solar":          ("RES",  "PV"),
    "wind":           ("RES",  "Wind"),
    "battery":        ("Conv", "Battery"),
}
OTHER = ("Conv", "Other")

HOURS = 8760


# ----------------------------------------------------------------------
# Reading the raw matrices (all columns, unlike grid_io.parse_matpower)
# ----------------------------------------------------------------------
# Reads the bus, generator, branch and cost tables from a MATPOWER .m file, keeping every column
# (grid_io keeps only the columns the other scripts need).
# In:
#   case_path - path to the .m file
# Out:
#   out - a dictionary with the tables 'bus', 'gen', 'branch', 'gencost' (as number arrays) and 'baseMVA'
def raw_matrices(case_path):
    with open(case_path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    out = {}
    for field in ("bus", "gen", "branch", "gencost"):
        rows = grid_io._matrix_block(text, field)
        if rows is None:
            raise ValueError(f"{case_path}: mpc.{field} not found")
        widths = {len(r) for r, _ in rows}
        if len(widths) != 1:
            raise ValueError(f"{case_path}: mpc.{field} rows have different lengths {sorted(widths)}")
        out[field] = np.array([r for r, _ in rows], dtype=float)
    m = re.search(r"mpc\.baseMVA\s*=\s*([\d.]+)", text)
    out["baseMVA"] = float(m.group(1)) if m else 100.0
    return out


# ----------------------------------------------------------------------
# Building the Cascades version of one grid
# ----------------------------------------------------------------------
# Converts one grid into the form Cascades needs (steps 1-6 in the notes at the top).
# In:
#   gcfg - this grid's section of the config
# Out:
#   a dictionary with:
#     bus, gen, branch, gencost - the converted tables
#     gentype, names, coords - generator types, bus names, bus coordinates
#     G, gmeta, is_x, baseMVA - the loaded grid, kept-generator info, transformer flags, power base
#     log - a list describing every change made
def convert_grid(gcfg):
    G = grid_io.load_grid(gcfg)          # names, coordinates, fuels, transformer flags
    M = raw_matrices(gcfg["case"])
    log = [f"source case: {os.path.abspath(gcfg['case'])}"] + [f"grid_io: {n}" for n in G["notes"]]

    bus, gen, branch, gencost = M["bus"].copy(), M["gen"].copy(), M["branch"].copy(), M["gencost"].copy()
    if bus.shape[1] < 13 or branch.shape[1] < 13 or gen.shape[1] < 10:
        raise ValueError("bus/branch need >= 13 columns and gen >= 10 columns")
    bus, branch = bus[:, :13], branch[:, :13]

    # Bus order: grid_io sorts by bus_i; keep the file in that order too so that
    # names, coordinates and demand rows all line up with mpc.bus.
    order = np.argsort(bus[:, 0], kind="stable")
    if not np.all(order == np.arange(len(bus))):
        bus = bus[order]
        log.append("mpc.bus rows re-sorted by bus number")
    bus_ids = bus[:, 0].astype(int)

    # ---- 1-2. generators
    if len(G["gens"]) != len(gen) or len(gencost) != len(gen):
        raise ValueError("generator, gencost and metadata counts differ")
    keep = ~((gen[:, 7] == 0) & (gen[:, 8] <= 0))
    for i in np.where(~keep)[0]:
        g = G["gens"][i]
        log.append(f"removed generator row {i + 1} (bus {g['bus']}, '{g['name']}', fuel {g['fuel']}): "
                   f"status 0 and Pmax {gen[i, 8]:g}")
    gen, gencost = gen[keep], gencost[keep]
    gmeta = [g for g, k in zip(G["gens"], keep) if k]
    if gen.shape[1] < 21:
        gen = np.hstack([gen, np.zeros((len(gen), 21 - gen.shape[1]))])
        log.append(f"mpc.gen padded to 21 columns (ramp-rate columns 0 -> Cascades typical values)")
    gen = gen[:, :21]

    online_gen_buses = set(gen[gen[:, 7] > 0, 0].astype(int))
    for k in range(len(bus)):
        if bus[k, 1] == 2 and bus_ids[k] not in online_gen_buses:
            bus[k, 1] = 1
            log.append(f"bus {bus_ids[k]} changed PV -> PQ (no in-service generator left)")
    # A bus with no in-service branch makes the power-flow Jacobian singular
    # (MATLAB's MATPOWER then fails even the base-case power flow). MATPOWER's
    # convention for such a bus is type 4 (isolated), which removes it from the
    # calculation. If it carries load or a generator, stop instead: that needs a
    # decision about the missing connection.
    connected = set(branch[branch[:, 10] > 0, 0].astype(int)) | set(branch[branch[:, 10] > 0, 1].astype(int))
    for k in range(len(bus)):
        b = int(bus_ids[k])
        if b not in connected and bus[k, 1] != 4:
            if bus[k, 2] != 0 or bus[k, 3] != 0 or b in online_gen_buses:
                raise ValueError(f"bus {b} has no in-service branch but has load or a generator")
            name = G["bus_name"].get(b, f"Bus {b}")
            bus[k, 1] = 4
            log.append(f"bus {b} ({name}) has no connected branch, load or generator -> type 4 (isolated); "
                       f"without this the power flow is singular")

    ref = [int(b) for b, t in zip(bus_ids, bus[:, 1]) if t == 3]
    if len(ref) != 1 or ref[0] not in online_gen_buses:
        raise ValueError(f"need exactly one reference bus with an in-service generator; found {ref}")

    # ---- 3-4. branches
    is_x = np.array([b["is_xfmr"] for b in G["branches"]])
    fixed_tap = int(np.sum(is_x & (branch[:, 8] == 0)))
    branch[is_x & (branch[:, 8] == 0), 8] = 1.0
    log.append(f"{int(is_x.sum())} transformers (rule: {G['transformer_rule']}); "
               f"{fixed_tap} had tap 0 -> set to 1.0 (electrically identical, lets Cascades see them)")
    length = np.zeros(len(branch))
    no_coord = 0
    for k, (f, t) in enumerate(branch[:, :2].astype(int)):
        if is_x[k]:
            length[k] = 1.0
        elif f in G["bus_lat"] and t in G["bus_lat"]:
            length[k] = grid_io.haversine_km(G["bus_lat"][f], G["bus_lon"][f], G["bus_lat"][t], G["bus_lon"][t])
        else:
            no_coord += 1
    branch = np.hstack([branch, np.zeros((len(branch), 10))])     # columns 14-23
    branch[:, 22] = length                                          # column 23 = LENGTH
    log.append(f"mpc.branch extended to 23 columns; line lengths from coordinates "
               f"(total {length[~is_x].sum():,.0f} km{f', {no_coord} lines without coordinates set to 0' if no_coord else ''})")

    # ---- 5. single zone
    if not np.all(bus[:, 10] == 1):
        log.append("all buses set to zone 1 (single-zone study)")
    bus[:, 10] = 1

    # ---- 6. genType and busName
    gentype = [GENTYPE.get(g["fuel"], OTHER) for g in gmeta]
    unknown = sorted({g["fuel"] for g in gmeta if g["fuel"] not in GENTYPE})
    if unknown:
        log.append(f"fuels {unknown} have no Cascades technology -> 'Other' (code 600)")
    names = [G["bus_name"].get(int(b), f"Bus {int(b)}") for b in bus_ids]

    coords = np.array([[b, G["bus_lon"].get(int(b), np.nan), G["bus_lat"].get(int(b), np.nan)] for b in bus_ids])

    return {"G": G, "baseMVA": M["baseMVA"], "bus": bus, "gen": gen, "branch": branch, "gencost": gencost,
            "gentype": gentype, "gmeta": gmeta, "names": names, "coords": coords, "is_x": is_x, "log": log}


# ----------------------------------------------------------------------
# Demand
# ----------------------------------------------------------------------
# Opens a demand .mat file.
# In:
#   path - path to the .mat file
# Out:
#   D - the demand table, [buses x 8760 hours] in MW
#   name - the name of the variable it was stored under
def load_demand_mat(path):
    """Return the [Nbus x 8760] matrix stored in a .mat file (any variable name)."""
    d = scipy.io.loadmat(path)
    arrays = {k: v for k, v in d.items() if not k.startswith("__") and isinstance(v, np.ndarray)
              and v.ndim == 2 and HOURS in v.shape}
    if not arrays:
        raise ValueError(f"{path}: no 2-D variable with {HOURS} hours found (variables: "
                         f"{[k for k in d if not k.startswith('__')]})")
    name = "hourlyDemandBus" if "hourlyDemandBus" in arrays else next(iter(arrays))
    D = np.asarray(arrays[name], dtype=float)
    if D.shape[0] == HOURS and D.shape[1] != HOURS:
        D = D.T
    return D, name


# Makes a stand-in national demand curve for testing only (two daily peaks, no seasons).
# In:
#   annual_gwh - total energy for the year (GWh)
#   sigma1_sq - width of the morning peak
#   sigma2_sq - width of the evening peak
#   A1 - height of the morning peak
#   A2 - height of the evening peak
#   seed - random seed, so the curve is the same every run
# Out:
#   the hourly national demand for one year (8760 values, MW)
def synthetic_curve(annual_gwh=23322.50, sigma1_sq=6.0, sigma2_sq=15.0, A1=0.12, A2=0.40, seed=0):
    """PLACEHOLDER national curve: the paper's two-peak daily shape, B = 1, no
    seasonal or monthly calibration, small random day-to-day noise, scaled to the
    paper's estimated annual energy. For smoke tests only."""
    rng = np.random.default_rng(seed)
    t = np.arange(24)
    day = 1 + A1 * np.exp(-(t - 8) ** 2 / (2 * sigma1_sq)) + A2 * np.exp(-(t - 20) ** 2 / (2 * sigma2_sq))
    curve = np.concatenate([day * (1 + 0.03 * rng.standard_normal()) for _ in range(365)])
    return curve * (annual_gwh * 1e3 / curve.sum())


# Builds the hourly demand of every bus: uses the source table as is if it fits this grid,
# otherwise spreads the national hourly total over this grid's buses by their share of load.
# In:
#   conv - the converted grid (from convert_grid)
#   national - the national hourly total (MW)
#   source_matrix - the original [buses x hours] table, or None
#   mode - 'national' or 'snapshot' (see notes at top)
#   baseline_total_pd - total load of the baseline grid (MW), used by 'snapshot'
#   log - the change log, to which notes are added
# Out:
#   D - the demand table for this grid, [buses x 8760 hours] in MW
def build_demand(conv, national, source_matrix, mode, baseline_total_pd, log):
    pd = conv["bus"][:, 2]
    total = pd.sum()
    if source_matrix is not None and source_matrix.shape[0] == len(pd):
        # Same bus count: assume the matrix is in this case's bus order, but check it.
        share_src = source_matrix.sum(axis=1) / source_matrix.sum()
        share_case = pd / total
        corr = float(np.corrcoef(share_src, share_case)[0, 1])
        maxdiff = float(np.max(np.abs(share_src - share_case)))
        log.append(f"demand: source matrix used as is ({source_matrix.shape[0]} buses); spatial-share check vs "
                   f"case Pd: correlation {corr:.4f}, largest share difference {maxdiff:.4%}")
        if corr < 0.95:
            log.append("WARNING: the demand matrix's bus shares do not match this case's Pd; "
                       "it may be in a different bus order")
        D = source_matrix.copy()
    else:
        curve = national.copy()
        if mode == "snapshot":
            curve *= total / baseline_total_pd
            log.append(f"demand: national curve scaled by {total / baseline_total_pd:.4f} "
                       f"(this grid's Pd {total:,.1f} MW / baseline Pd {baseline_total_pd:,.1f} MW)")
        D = np.outer(pd / total, curve)
        log.append(f"demand: national hourly total distributed over {len(pd)} buses in proportion to case Pd")
    s = D.sum(axis=0)
    log.append(f"demand: annual energy {s.sum() / 1e3:,.1f} GWh; hourly total min {s.min():,.1f} / "
               f"mean {s.mean():,.1f} / max {s.max():,.1f} MW; case snapshot Pd {total:,.1f} MW; "
               f"in-service Pmax {conv['gen'][conv['gen'][:, 7] > 0, 8].sum():,.1f} MW")
    return D


# ----------------------------------------------------------------------
# Writing
# ----------------------------------------------------------------------
# Writes a number compactly for System.m.
# In:
#   x - the number
# Out:
#   the number as text, e.g. '0' instead of '0.000000'
def _fmt(x):
    if x == 0:
        return "0"
    return f"{x:.10g}"


# Writes one MATLAB table, e.g. 'mpc.bus = [ ... ];'.
# In:
#   name - the table name, e.g. 'bus'
#   A - the table (rows of numbers)
#   header - the column-names line
#   comments - optional comment for each row (e.g. bus names)
# Out:
#   the table as MATLAB text
def _matrix(name, A, header, comments=None):
    lines = [f"%% {name}", f"%\t{header}", f"mpc.{name} = ["]
    for k, row in enumerate(A):
        c = f"\t% {comments[k]}" if comments else ""
        lines.append("\t" + "\t".join(_fmt(v) for v in row) + ";" + c)
    lines.append("];")
    return "\n".join(lines)


# Wraps a name in MATLAB single quotes (and escapes any quote inside it).
# In:
#   s - the name
# Out:
#   the quoted name, e.g. 'Tafo_161kV'
def _q(s):
    return "'" + str(s).replace("'", "''") + "'"


# Writes System.m, the grid file Cascades reads, in the same layout as its IEEE118 example.
# In:
#   path - where to save System.m
#   conv - the converted grid (from convert_grid)
#   folder_name - the Cascades case name, e.g. 'Ghana_V3'
#   demand_note - where the demand data came from
# Out:
#   nothing (writes the file)
def write_system_m(path, conv, folder_name, demand_note=""):
    G = conv["G"]
    bus_comments = [n for n in conv["names"]]
    gen_comments = [f"{g['name']} ({g['fuel']})" for g in conv["gmeta"]]
    br_comments = []
    nm = dict(zip(conv["bus"][:, 0].astype(int), conv["names"]))
    for k, (f, t) in enumerate(conv["branch"][:, :2].astype(int)):
        kind = "transformer" if conv["is_x"][k] else "line"
        br_comments.append(f"{kind}: {nm.get(f, f)} - {nm.get(t, t)}")

    parts = [
        "function mpc = System",
        f"% Cascades input for {folder_name}: {G['label']}",
        f"% Generated {datetime.date.today().isoformat()} by make_cascades_inputs.py from",
        f"%   {os.path.basename(G['case'])}",
        "% See conversion_log.txt in this folder for every change made to the source case.",
        f"% hourlyDemandBus.mat: {demand_note}",
        "",
        "%% MATPOWER Case Format : Version 2",
        "mpc.version = '2';",
        "",
        "%% system MVA base",
        f"mpc.baseMVA = {_fmt(conv['baseMVA'])};",
        "",
        _matrix("bus", conv["bus"], "bus_i\ttype\tPd\tQd\tGs\tBs\tarea\tVm\tVa\tbaseKV\tzone\tVmax\tVmin",
                bus_comments),
        "",
        _matrix("gen", conv["gen"], "bus\tPg\tQg\tQmax\tQmin\tVg\tmBase\tstatus\tPmax\tPmin\tPc1\tPc2\tQc1min"
                "\tQc1max\tQc2min\tQc2max\tramp_agc\tramp_10\tramp_30\tramp_q\tapf", gen_comments),
        "",
        _matrix("branch", conv["branch"], "fbus\ttbus\tr\tx\tb\trateA\trateB\trateC\tratio\tangle\tstatus"
                "\tangmin\tangmax\tPf\tQf\tPt\tQt\tmu_Sf\tmu_St\tmu_angmin\tmu_angmax\tcost/km\tlength(km)",
                br_comments),
        "",
        "%%-----  OPF Data  -----%%",
        "%% generator cost data",
        "%\t1\tstartup\tshutdown\tn\tx1\ty1\t...\txn\tyn",
        "%\t2\tstartup\tshutdown\tn\tc(n-1)\t...\tc0",
        _matrix("gencost", conv["gencost"], "(rows in the same order as mpc.gen)", gen_comments)
        .replace("%% gencost\n", ""),
        "",
        "%% generator type {category, technology}; technology strings from typicalValues.codifyPowerPlantType",
        "mpc.genType = {",
        "\n".join(f"\t{_q(a)}\t{_q(b)};\t% {g['name']}" for (a, b), g in zip(conv["gentype"], conv["gmeta"])),
        "};",
        "",
        "%% bus names (same order as mpc.bus)",
        "mpc.busName = {",
        "\n".join(f"\t{_q(n)};" for n in conv["names"]),
        "};",
        "",
    ]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(parts))


# Runs the script: for each grid in the config, converts it and writes System.m,
# hourlyDemandBus.mat, coordinates.mat and conversion_log.txt into its Cascades folder.
# In:
#   (nothing; reads the options from the command line)
# Out:
#   nothing (writes the files and prints the change log)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    ap.add_argument("--out", required=True, help="Cascades 10_Power_system folder (or any folder)")
    ap.add_argument("--grids", nargs="*", default=None, help="config grid keys to convert (default: all)")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--demand-mat", help="nodal demand .mat (e.g. hourlyDemandBus_GhanaGrid.mat from Zenodo)")
    src.add_argument("--synthetic-demand", action="store_true", help="placeholder demand, smoke tests only")
    ap.add_argument("--demand-mode", choices=["national", "snapshot"], default="national")
    args = ap.parse_args()

    cfg = grid_io.load_config(args.config)
    keys = args.grids or list(cfg["grids"])
    baseline_key = "baseline" if "baseline" in cfg["grids"] else keys[0]

    source_matrix = None
    if args.demand_mat:
        source_matrix, var = load_demand_mat(args.demand_mat)
        national = source_matrix.sum(axis=0)
        demand_note = (f"demand source: {os.path.abspath(args.demand_mat)} (variable '{var}', "
                       f"{source_matrix.shape[0]} buses x {source_matrix.shape[1]} h)")
    else:
        national = synthetic_curve()
        demand_note = "demand source: SYNTHETIC PLACEHOLDER (not the paper's profile; smoke tests only)"
    baseline_total_pd = raw_matrices(cfg["grids"][baseline_key]["case"])["bus"][:, 2].sum()

    for key in keys:
        gcfg = cfg["grids"][key]
        folder = gcfg.get("cascades_name") or f"{cfg.get('country', 'Grid').replace(' ', '_')}_{key}"
        out_dir = os.path.join(args.out, folder)
        os.makedirs(out_dir, exist_ok=True)

        conv = convert_grid(gcfg)
        log = conv["log"]
        log.append(demand_note)
        D = build_demand(conv, national, source_matrix, args.demand_mode, baseline_total_pd, log)

        write_system_m(os.path.join(out_dir, "System.m"), conv, folder, demand_note)
        scipy.io.savemat(os.path.join(out_dir, "hourlyDemandBus.mat"), {"hourlyDemandBus": D})
        scipy.io.savemat(os.path.join(out_dir, "coordinates.mat"), {"coordinates": conv["coords"]})
        log.append("coordinates.mat columns: bus, longitude (plot X), latitude (plot Y) - "
                   "Cascades' map plot (plotElGrid.m) uses column 2 as X and column 3 as Y")
        with open(os.path.join(out_dir, "conversion_log.txt"), "w", encoding="utf-8") as f:
            f.write(f"{folder} ({gcfg.get('label', key)}), generated {datetime.datetime.now():%Y-%m-%d %H:%M}\n\n")
            f.write("\n".join(f"- {line}" for line in log) + "\n")
        print(f"\n== {folder}: {len(conv['bus'])} buses, {len(conv['gen'])} generators, "
              f"{len(conv['branch'])} branches -> {out_dir}")
        for line in log:
            print("  -", line)


if __name__ == "__main__":
    main()
