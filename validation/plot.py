import math
from collections import Counter, defaultdict
import sys

import folium
from folium.plugins import DualMap
from branca.element import Element

from main import parse_case, group_substations

# NOTES FOR REFERENCE:
#overall idea is that folium is a python library that builds a sort of map structure,
#translates it into HTML, and then we can run that HTML file to view the result of that compiled map structure

#for parsing the raw .m file data is used


# can either plot both prevalidated and generated
# or just the generated one
if len(sys.argv) != 2 and len(sys.argv) != 3:
    print("PLOTTING SYNTAX ERROR")
    print("syntax: python plot.py [validated_matpower_file1] [OPTIONAL automated_matpower_file2]")
    print("note: input files should live in the data/ subdirectory")
    print(f"got: {sys.argv}")
    sys.exit(1)




#inputs

V3_PATH = f"data/{sys.argv[1]}"
AUTO_PATH = f"data/{sys.argv[2] if len(sys.argv) == 3 else sys.argv[1]}"

#outputs
OUT_SIDE_BY_SIDE = "output/ghana_grid_side_by_side.html"
OUT_OVERLAY = "output/ghana_grid_overlay.html"

MAP_CENTER = (7.9, -2.4)   # middle of Ghana, nudged west so the grid clears the legend
MAP_ZOOM = 7

# Light grey basemap similar to the lab's example plots. Esri library used
GREY_TILES = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
              "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
GREY_LABELS = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
               "World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}")
ESRI_ATTR = "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ"

# styles
VOLTAGE_COLORS = {
    330.0: "#d62728",  # red
    225.0: "#ff7f0e",  # orange
    161.0: "#1f77b4",  # blue
    69.0: "#2ca02c",   # green
    35.0: "#7f7f7f",   # grey
    30.0: "#7f7f7f",
}
FUEL_COLORS = {
    "hydro": "#1f9bd1",
    "gas": "#e8541e",
    "oil": "#7b3f00",
    "coal": "#333333",
    "solar": "#f2c200",
    "biogas": "#4caf50",
    "waste": "#9c6ade",
    "unknown": "#9e9e9e",
}
FUEL_SYNONYMS = {"ng": "gas", "natural gas": "gas", "https:": "unknown"}
LOAD_COLOR = "#2b5797"
NO_LOAD_COLOR = "#9e9e9e"


# data parsing for fuel 
def normalize_fuel(raw):
    f = raw.strip().lower()
    f = FUEL_SYNONYMS.get(f, f)
    return f if f in FUEL_COLORS else "unknown"

#repairs that one fuel discrepancy
def repair_v3_fuel(fuel, gens, gentype, surplus_label="ng"):
    """
    GhanaGrid_V3.m lists 25 fuel labels for 24 generators: one 'ng' too many.
    Pairing them by position would shift every label after the gas run by one
    and mark Bui Solar as gas, etc. Checked by hand against the plant names,
    the file holds 3 hydro, 14 gas, 6 solar, and 1 biogas plant, so dropping a
    single 'ng' restores the correct pairing. This prints the result so the
    repair can be audited rather than trusted.
    """
    if len(fuel) == len(gens):
        return fuel
    if len(fuel) == len(gens) + 1 and surplus_label in fuel:
        repaired = list(fuel)
        repaired.remove(surplus_label)
        print(f"[V3] fuel list had {len(fuel)} entries for {len(gens)} generators; "
              f"dropped one '{surplus_label}'. Resulting pairing:")
        for name, f in zip(gentype or [], repaired):
            print(f"       {f:7s} {name}")
        return repaired
    print(f"[warning] fuel/generator count mismatch ({len(fuel)} vs {len(gens)}); "
          f"all generators will be shown as 'unknown' fuel")
    return ["unknown"] * len(gens)

# takes the parsed case from the birchfield validation file's parsing helpers and constructs
# a structure that will then be parsed into the folium map construct format that I was talking about before

# # "Substations. Buses are grouped into physical substations using the same name-based grouping as the earlier scripts. 
# Each substation gets the average position of its buses, the voltages present, and its total load.
# Lines. The function walks every in-service branch. A branch whose two ends have different voltages is a 
# transformer inside one substation, so it's counted but not drawn. Every other branch is filed under a key made 
# of its two substations plus its voltage. That key is what merges parallel circuits into a single drawn line, and 
# putting the two names in a fixed order means a line from A to B and one from B to A count as the same corridor.
# Generator sites. Each substation that hosts generation gets a list of its units, so a site with several plants, 
# like Aboadze's five units, becomes one map marker instead of five stacked on top of each other."
def build_grid(path, label, repair_fuel=False):
    """Collapse a parsed case into map-ready substations, lines, and generator sites."""
    d = parse_case(path)
    base_kv = {b["bus_i"]: b["baseKV"] for b in d["buses"]}
    pd = {b["bus_i"]: b["Pd"] for b in d["buses"]}
    subs = group_substations(d)
    bus_to_sub = {bi: key for key, members in subs.items() for bi in members}

    # substations: mean coordinate of member buses, voltages present, total load
    substations = {}
    for key, members in subs.items():
        lats = [d["bus_lat"][b] for b in members if b in d["bus_lat"]]
        lons = [d["bus_lon"][b] for b in members if b in d["bus_lon"]]
        if not lats:
            continue
        substations[key] = {
            "lat": sum(lats) / len(lats),
            "lon": sum(lons) / len(lons),
            "kv": sorted({base_kv[b] for b in members}, reverse=True),
            "load": sum(pd[b] for b in members),
            "n_buses": len(members),
        }

    # lines: same-voltage branches between different substations, parallel circuits merged
    lines = defaultdict(lambda: {"circuits": 0, "x": [], "rateA": []})
    n_transformers = 0
    for br in d["branches"]:
        if br["status"] != 1:
            continue
        fkv, tkv = base_kv.get(br["f_bus"]), base_kv.get(br["t_bus"])
        if fkv != tkv:
            n_transformers += 1
            continue
        s1, s2 = bus_to_sub.get(br["f_bus"]), bus_to_sub.get(br["t_bus"])
        if s1 is None or s2 is None or s1 == s2 or s1 not in substations or s2 not in substations:
            continue
        key = (min(s1, s2), max(s1, s2), fkv)
        lines[key]["circuits"] += 1
        lines[key]["x"].append(br["x"])
        lines[key]["rateA"].append(br["rateA"])

    # generators: grouped per substation
    fuel = [normalize_fuel(f) for f in (d["fuel"] or [])]
    if repair_fuel:
        fuel = repair_v3_fuel(fuel, d["gens"], d["gentype"], surplus_label="gas")
    elif len(fuel) != len(d["gens"]):
        fuel = ["unknown"] * len(d["gens"])
    names = d["gentype"] or [f"gen {i + 1}" for i in range(len(d["gens"]))]
    gen_sites = defaultdict(list)
    for g, f, name in zip(d["gens"], fuel, names):
        sub = bus_to_sub.get(g["bus"])
        if sub in substations:
            gen_sites[sub].append({"name": name, "fuel": f, "pmax": g["Pmax"],
                                   "pg": g["Pg"], "status": g["status"]})

    return {
        "label": label,
        "substations": substations,
        "lines": dict(lines),
        "gen_sites": dict(gen_sites),
        "n_transformers": n_transformers,
        "summary": {
            "Buses": len(d["buses"]),
            "Substations": len(substations),
            "Substations with load": sum(1 for s in substations.values() if s["load"] > 0),
            "Line corridors drawn": len(lines),
            "Line circuits": sum(v["circuits"] for v in lines.values()),
            "Generators": len(d["gens"]),
            "Gen. capacity (MW)": round(sum(g["Pmax"] for g in d["gens"])),
            "Total load (MW)": round(sum(pd.values())),
        },
    }


# takes that structure from build_grid and builds the folium construct to then graw it

# draw_grid turns one grid's three collections into map objects, sorted into three toggleable layers.
#  Lines get their color from the voltage, and their thickness grows with the number of parallel circuits.
#  Substations become circles: blue and sized by load if they carry load, small and hollow if they don't. 
# Generator sites become black-outlined circles colored by the fuel with the most capacity at that site.
#  One design choice worth knowing: circle sizes grow with the square root of the load or capacity, not the raw value.
#  A circle's area grows with the square of its radius, so square-root sizing makes area roughly proportional to megawatts
#  and keeps a 400 MW site from drawing 100 times larger than a 4 MW one.
def draw_grid(target, grid, line_dash=None, layer_prefix=""):
    """Add one grid's lines, substations, and generators to a map as three layers."""
    p = f"{layer_prefix}{grid['label']}"
    fg_lines = folium.FeatureGroup(name=f"{p}: transmission lines")
    fg_subs = folium.FeatureGroup(name=f"{p}: substations / load")
    fg_gens = folium.FeatureGroup(name=f"{p}: generators")
    subs = grid["substations"]

    for (s1, s2, kv), info in grid["lines"].items():
        a, b = subs[s1], subs[s2]
        popup = (f"<b>{s1} &ndash; {s2}</b><br>{kv:g} kV, {info['circuits']} circuit(s)<br>"
                 f"x (p.u.): {', '.join(f'{x:.4f}' for x in info['x'])}<br>"
                 f"rateA (MVA): {', '.join(f'{r:g}' for r in info['rateA'])}")
        folium.PolyLine(
            [(a["lat"], a["lon"]), (b["lat"], b["lon"])],
            color=VOLTAGE_COLORS.get(kv, "#555555"),
            weight=2 + 1.5 * (info["circuits"] - 1),
            opacity=0.85,
            dash_array=line_dash,
            popup=folium.Popup(popup, max_width=320),
            tooltip=f"{kv:g} kV",
        ).add_to(fg_lines)

    for name, s in subs.items():
        has_load = s["load"] > 0
        radius = 3 + 1.2 * math.sqrt(s["load"]) if has_load else 3
        popup = (f"<b>{name}</b><br>Voltages: {', '.join(f'{v:g}' for v in s['kv'])} kV<br>"
                 f"Buses: {s['n_buses']}<br>Load: {s['load']:.1f} MW")
        folium.CircleMarker(
            (s["lat"], s["lon"]),
            radius=min(radius, 22),
            color=LOAD_COLOR if has_load else NO_LOAD_COLOR,
            weight=1.5,
            fill=True,
            fill_color=LOAD_COLOR if has_load else "#ffffff",
            fill_opacity=0.55 if has_load else 0.9,
            popup=folium.Popup(popup, max_width=280),
            tooltip=name,
        ).add_to(fg_subs)

    for name, units in grid["gen_sites"].items():
        s = subs[name]
        cap_by_fuel = Counter()
        for u in units:
            cap_by_fuel[u["fuel"]] += u["pmax"]
        dominant = max(cap_by_fuel, key=cap_by_fuel.get)
        total = sum(cap_by_fuel.values())
        rows = "".join(
            f"<tr><td>{u['name']}</td><td>{u['fuel']}</td><td align='right'>{u['pmax']:g}</td></tr>"
            for u in sorted(units, key=lambda u: -u["pmax"]))
        popup = (f"<b>{name}</b><br>Total capacity: {total:.1f} MW<br>"
                 f"<table style='font-size:11px'><tr><th align='left'>Unit</th><th>Fuel</th>"
                 f"<th>Pmax (MW)</th></tr>{rows}</table>")
        folium.CircleMarker(
            (s["lat"], s["lon"]),
            radius=min(5 + 0.45 * math.sqrt(total), 20) if total > 0 else 5,
            color="#000000",
            weight=1.5,
            fill=True,
            fill_color=FUEL_COLORS[dominant],
            fill_opacity=0.95 if total > 0 else 0.3,
            popup=folium.Popup(popup, max_width=380),
            tooltip=f"{name}: {total:.0f} MW ({dominant})",
        ).add_to(fg_gens)

    fg_lines.add_to(target)
    fg_subs.add_to(target)
    fg_gens.add_to(target)

# adds the legend thing as html since folium does not have legend support
def legend_html(grids, note_overlay=False):
    kv_rows = "".join(
        f"<div><span style='display:inline-block;width:22px;height:4px;background:{c};"
        f"vertical-align:middle;margin-right:6px'></span>{kv:g} kV</div>"
        for kv, c in VOLTAGE_COLORS.items() if kv != 30.0)
    fuel_rows = "".join(
        f"<div><span style='display:inline-block;width:11px;height:11px;border-radius:50%;"
        f"background:{c};border:1px solid #000;margin-right:6px;vertical-align:middle'></span>{f}</div>"
        for f, c in FUEL_COLORS.items())
    keys = list(grids[0]["summary"].keys())
    stat_rows = "".join(
        f"<tr><td>{k}</td>" + "".join(f"<td align='right'>{g['summary'][k]}</td>" for g in grids) + "</tr>"
        for k in keys)
    header = "".join(f"<th>{g['label']}</th>" for g in grids)
    overlay_note = ("<div style='margin-top:4px'>Validated: solid lines. Automated: dashed lines. "
                    "Toggle grids in the layer control (top right).</div>") if note_overlay else ""
    return f"""
    <details open style="position:fixed; bottom:18px; left:18px; z-index:9999; background:rgba(255,255,255,0.94);
                padding:8px 12px; border:1px solid #999; border-radius:6px; font:12px Arial, sans-serif;
                max-width:330px; box-shadow:0 1px 4px rgba(0,0,0,0.3)">
      <summary style="cursor:pointer;font-weight:bold">Legend and summary (click to hide)</summary>
      <div style="margin-top:6px"><b>Lines (by voltage)</b></div>{kv_rows}
      <div style="margin-top:6px"><b>Substations</b></div>
      <div><span style="display:inline-block;width:11px;height:11px;border-radius:50%;background:{LOAD_COLOR};
           opacity:0.6;margin-right:6px;vertical-align:middle"></span>carries load (size = MW)</div>
      <div><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#fff;
           border:1.5px solid {NO_LOAD_COLOR};margin-right:6px;vertical-align:middle"></span>zero load</div>
      <div style="margin-top:6px"><b>Generators (dominant fuel, size = MW)</b></div>{fuel_rows}
      {overlay_note}
      <table style="margin-top:8px;border-collapse:collapse;font-size:11px">
        <tr><th align="left">Summary</th>{header}</tr>{stat_rows}
      </table>
      <div style="margin-top:4px;color:#555">Transformer branches not drawn
        ({' / '.join(str(g['n_transformers']) for g in grids)}).</div>
    </details>"""

# adds the title thing as html since folium does not have title support
def title_html(text, left_pct=50):
    return f"""
    <div style="position:fixed; top:10px; left:{left_pct}%; transform:translateX(-50%); z-index:9999;
                background:rgba(255,255,255,0.94); padding:6px 14px; border:1px solid #999;
                border-radius:6px; font:bold 14px Arial, sans-serif">{text}</div>"""

#adds the map overlay (currently the openstreetmap version doesn't really work)
def add_basemaps(target):
    """Light grey base + place-name labels (default), with OpenStreetMap as an alternative."""
    folium.TileLayer(GREY_TILES, attr=ESRI_ATTR, name="Light grey (Esri)", max_zoom=16).add_to(target)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap", show=False).add_to(target)
    folium.TileLayer(GREY_LABELS, attr=ESRI_ATTR, name="Place labels", overlay=True,
                     control=True, max_zoom=16).add_to(target)


# where all the fun stuff happens


#main runs build_grid once per file, then builds the two pages from the same pieces.
#  The side-by-side page uses Folium's DualMap, which creates two maps already linked for panning and zooming, 
# and draws V3 on the left and the automated grid on the right. The overlay page draws both grids on one map, 
# with the automated grid's lines dashed so the two can be told apart. On each page, the layer menu is added after 
# all the layers, because it can only list layers that already exist.
def main():
    v3 = build_grid(V3_PATH, "Validated V3", repair_fuel=True)
    auto = build_grid(AUTO_PATH, "Automated", repair_fuel=False)
    grids = [v3, auto]

    # 1) side by side, synced
    dm = DualMap(location=MAP_CENTER, zoom_start=MAP_ZOOM, tiles=None)
    add_basemaps(dm.m1)
    add_basemaps(dm.m2)
    draw_grid(dm.m1, v3)
    draw_grid(dm.m2, auto)
    folium.LayerControl(collapsed=True).add_to(dm.m1)
    folium.LayerControl(collapsed=True).add_to(dm.m2)
    root = dm.get_root()
    root.html.add_child(Element(title_html("Validated V3 grid (baseline)", left_pct=25)))
    root.html.add_child(Element(title_html("Automatically generated grid", left_pct=75)))
    root.html.add_child(Element(legend_html(grids)))
    dm.save(OUT_SIDE_BY_SIDE)

    # 2) overlay, toggleable
    m = folium.Map(location=MAP_CENTER, zoom_start=MAP_ZOOM, tiles=None)
    add_basemaps(m)
    draw_grid(m, v3)
    draw_grid(m, auto, line_dash="6 6")
    folium.LayerControl(collapsed=False).add_to(m)
    m.get_root().html.add_child(Element(title_html("Ghana grid comparison: Validated V3 vs. Automated")))
    m.get_root().html.add_child(Element(legend_html(grids, note_overlay=True)))
    m.save(OUT_OVERLAY)

    for g in grids:
        print(f"{g['label']}: {g['summary']}")
    print(f"saved {OUT_SIDE_BY_SIDE} and {OUT_OVERLAY}")


if __name__ == "__main__":
    main()