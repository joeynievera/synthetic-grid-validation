"""
Interactive map comparison of a baseline grid and a generated grid, for any
country, drawn on a real basemap with Folium.

Run:    python3 plot_grid_comparison.py configs/ghana.json
Output: <output_dir>/<output_prefix>_grid_side_by_side.html  (two synced maps)
        <output_dir>/<output_prefix>_grid_overlay.html       (one map, toggleable layers)

Both grids need bus coordinates (embedded in the .m file, or from a bus CSV
named in the config). The map view fits itself to the coordinates, and line
colors are assigned automatically to whatever voltage levels appear, so
nothing here is specific to one country.

What is drawn, for each grid:
  Lines       AC lines and cables colored by voltage. Parallel circuits between
              the same two substations are merged into one line that thickens
              with the circuit count. Cables are drawn dotted.
  HVDC links  purple dashed lines (mpc.dcline).
  Substations one circle per substation: filled blue and sized by load if it
              carries load; small and hollow if it has zero load; red outline
              if its net load is negative.
  Generators  one circle per site, colored by dominant fuel, sized by capacity.
Transformer branches are not drawn (both ends sit at the same map point).
"""
import argparse
import math
import os
from collections import Counter, defaultdict

import folium
from folium.plugins import DualMap
from branca.element import Element

from grid_io import load_comparison, group_substations

# ---------------------------------------------------------------- basemaps --
# CartoDB's light style now needs an API key, so Esri's free equivalent is used.
GREY_TILES = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
              "World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}")
GREY_LABELS = ("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/"
               "World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}")
ESRI_ATTR = "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ"

# ----------------------------------------------------------------- styling --
# Voltage colors are assigned from this palette, highest voltage first, to the
# union of voltages in BOTH grids, so the same voltage always gets the same
# color on both maps. (Ghana: 330 red, 225 orange, 161 blue, 69 green, ...;
# Korea: 765 red, 345 orange, 154 blue.)
VOLTAGE_PALETTE = ["#d62728", "#ff7f0e", "#1f77b4", "#2ca02c", "#9467bd",
                   "#8c564b", "#e377c2", "#17becf", "#7f7f7f", "#bcbd22"]
# Fixed colors for common fuels; any other fuel label gets a color from EXTRA_FUEL_PALETTE.
FUEL_COLORS = {
    "hydro": "#1f9bd1", "gas": "#e8541e", "oil": "#7b3f00", "coal": "#333333",
    "nuclear": "#b10dc9", "solar": "#f2c200", "wind": "#5fd3bc", "biogas": "#4caf50",
    "biomass": "#2e7d32", "waste": "#9c6ade", "pumped storage": "#3949ab",
    "geothermal": "#c2185b", "unknown": "#9e9e9e",
}
EXTRA_FUEL_PALETTE = ["#ff69b4", "#a0522d", "#00ced1", "#6b8e23", "#dc143c", "#4682b4", "#daa520"]
LOAD_COLOR, NO_LOAD_COLOR, NEG_LOAD_COLOR = "#2b5797", "#9e9e9e", "#d62728"
DC_COLOR = "#7e57c2"


# Gives each voltage level and each fuel a fixed colour, the same on both maps.
# In:
#   grids - the loaded grids (one or two)
# Out:
#   vcolors - {voltage in kV: colour}
#   fcolors - {fuel: colour}
def build_palettes(grids):
    """Voltage and fuel color tables shared by both grids."""
    kvs = sorted({b["kv"] for g in grids for b in g["branches"] if not b["is_xfmr"]}, reverse=True)
    vcolors = {kv: VOLTAGE_PALETTE[i % len(VOLTAGE_PALETTE)] for i, kv in enumerate(kvs)}
    fcolors = dict(FUEL_COLORS)
    extra = iter(EXTRA_FUEL_PALETTE * 5)
    for f in sorted({gen["fuel"] for g in grids for gen in g["gens"]} |
                    {e["fuel"] for g in grids for e in g["extra_capacity"]}):
        if f not in fcolors:
            fcolors[f] = next(extra)
    return vcolors, fcolors


# ---------------------------------------------------------- data handling --
# Turns a grid into what the map needs.
# In:
#   grid - a grid from grid_io.load_grid
# Out:
#   a dictionary with:
#     substations - one entry per site: position, voltages, load
#     lines - one entry per corridor (parallel circuits merged)
#     dclines, gen_sites - HVDC links and generator sites
#     label, n_transformers, summary - name and counts shown in the legend
def build_layers(grid):
    """Collapse a loaded grid into map-ready substations, line corridors,
    HVDC links, and generator sites."""
    if not grid["bus_lat"]:
        raise SystemExit(f"[{grid['label']}] has no bus coordinates, so it can't be mapped. "
                         f"Add a bus_csv entry for it in the config.")
    subs_groups = group_substations(grid)
    bus_to_sub = {bi: key for key, members in subs_groups.items() for bi in members}
    Pd = {b["bus_i"]: b["Pd"] for b in grid["buses"]}
    lat, lon = grid["bus_lat"], grid["bus_lon"]

    substations = {}
    for key, members in subs_groups.items():
        la = [lat[b] for b in members if b in lat]
        lo = [lon[b] for b in members if b in lon]
        if not la:
            continue
        substations[key] = {"lat": sum(la) / len(la), "lon": sum(lo) / len(lo),
                            "kv": sorted({grid["base_kv"][b] for b in members}, reverse=True),
                            "load": sum(Pd[b] for b in members), "n_buses": len(members),
                            "area": ", ".join(sorted({grid.get("bus_area", {}).get(b) for b in members}
                                                     - {None}))}

    lines = defaultdict(lambda: {"circuits": 0, "x": [], "rateA": [], "kinds": Counter()})
    for br in grid["branches"]:
        if br["status"] != 1 or br["is_xfmr"]:
            continue
        s1, s2 = bus_to_sub.get(br["f_bus"]), bus_to_sub.get(br["t_bus"])
        if s1 is None or s2 is None or s1 == s2 or s1 not in substations or s2 not in substations:
            continue
        key = (min(s1, s2), max(s1, s2), br["kv"])
        lines[key]["circuits"] += 1
        lines[key]["x"].append(br["x"])
        lines[key]["rateA"].append(br["rateA"])
        lines[key]["kinds"][br["kind"]] += 1

    dclines = []
    for dc in grid["dclines"]:
        s1, s2 = bus_to_sub.get(dc["f_bus"]), bus_to_sub.get(dc["t_bus"])
        if s1 in substations and s2 in substations:
            dclines.append((s1, s2, dc))

    gen_sites = defaultdict(list)
    for g in grid["gens"]:
        sub = bus_to_sub.get(g["bus"])
        if sub in substations:
            gen_sites[sub].append({"name": g["name"], "fuel": g["fuel"], "pmax": g["Pmax"]})
    for e in grid["extra_capacity"]:
        sub = bus_to_sub.get(e["bus"])
        if sub in substations and not math.isnan(e["Pmax"]):
            gen_sites[sub].append({"name": f"({e['fuel']} capacity, not in mpc.gen)", "fuel": e["fuel"],
                                   "pmax": e["Pmax"]})

    return {
        "label": grid["label"], "substations": substations, "lines": dict(lines),
        "dclines": dclines, "gen_sites": dict(gen_sites),
        "n_transformers": sum(1 for b in grid["branches"] if b["is_xfmr"]),
        "summary": {
            "Buses": len(grid["buses"]),
            "Substations": len(substations),
            "Substations with load": sum(1 for s in substations.values() if s["load"] > 0),
            "Line corridors drawn": len(lines),
            "Line circuits": sum(v["circuits"] for v in lines.values()),
            "HVDC links": len(grid["dclines"]),
            "Generators (mpc.gen)": len(grid["gens"]),
            "Gen. capacity (MW)": round(sum(g["Pmax"] for g in grid["gens"])),
            "Total load (MW)": round(sum(Pd.values())),
        },
    }


# --------------------------------------------------------------- drawing --
# Draws one grid on a map: lines coloured by voltage, substations sized by load,
# generators coloured by fuel. Each group can be switched on/off in the map's layer menu.
# In:
#   target - the map to draw on
#   layers - the grid's map data (from build_layers)
#   vcolors - voltage colours
#   fcolors - fuel colours
#   line_dash - optional dash pattern for lines (used for the generated grid on the overlay map)
# Out:
#   nothing (adds the layers to the map)
def draw_grid(target, layers, vcolors, fcolors, line_dash=None):
    """Add one grid's lines, substations, and generators to a map as layers."""
    p = layers["label"]
    fg_lines = folium.FeatureGroup(name=f"{p}: lines")
    fg_subs = folium.FeatureGroup(name=f"{p}: substations / load")
    fg_gens = folium.FeatureGroup(name=f"{p}: generators")
    subs = layers["substations"]

    for (s1, s2, kv), info in layers["lines"].items():
        a, b = subs[s1], subs[s2]
        kinds = ", ".join(f"{n} {k}" for k, n in info["kinds"].items())
        popup = (f"<b>{s1} &ndash; {s2}</b><br>{kv:g} kV: {kinds}<br>"
                 f"x (p.u.): {', '.join(f'{x:.4f}' for x in info['x'])}<br>"
                 f"rateA (MVA): {', '.join(f'{r:g}' for r in info['rateA'])}")
        is_cable = info["kinds"].get("cable", 0) == info["circuits"]
        folium.PolyLine([(a["lat"], a["lon"]), (b["lat"], b["lon"])],
                        color=vcolors.get(kv, "#555555"), weight=2 + 1.5 * (info["circuits"] - 1),
                        opacity=0.85, dash_array=line_dash or ("2 5" if is_cable else None),
                        popup=folium.Popup(popup, max_width=320), tooltip=f"{kv:g} kV").add_to(fg_lines)

    for s1, s2, dc in layers["dclines"]:
        a, b = subs[s1], subs[s2]
        folium.PolyLine([(a["lat"], a["lon"]), (b["lat"], b["lon"])], color=DC_COLOR, weight=3,
                        dash_array="10 6", opacity=0.9,
                        popup=f"<b>HVDC {s1} &ndash; {s2}</b><br>Pmax {dc['Pmax']:g} MW",
                        tooltip="HVDC link").add_to(fg_lines)

    for name, s in subs.items():
        load = s["load"]
        if load > 0:
            color, fill, radius, op = LOAD_COLOR, LOAD_COLOR, 3 + 1.2 * math.sqrt(load), 0.55
        elif load < 0:
            color, fill, radius, op = NEG_LOAD_COLOR, "#ffffff", 4, 0.9
        else:
            color, fill, radius, op = NO_LOAD_COLOR, "#ffffff", 3, 0.9
        popup = (f"<b>{name}</b><br>Voltages: {', '.join(f'{v:g}' for v in s['kv'])} kV<br>"
                 + (f"Area: {s['area']}<br>" if s.get("area") else "")
                 + f"Buses: {s['n_buses']}<br>Load: {load:.1f} MW")
        folium.CircleMarker((s["lat"], s["lon"]), radius=min(radius, 22), color=color, weight=1.5,
                            fill=True, fill_color=fill, fill_opacity=op,
                            popup=folium.Popup(popup, max_width=280), tooltip=name).add_to(fg_subs)

    for name, units in layers["gen_sites"].items():
        s = subs[name]
        cap = Counter()
        for u in units:
            cap[u["fuel"]] += u["pmax"]
        dominant = max(cap, key=cap.get)
        total = sum(cap.values())
        rows = "".join(f"<tr><td>{u['name']}</td><td>{u['fuel']}</td><td align='right'>{u['pmax']:g}</td></tr>"
                       for u in sorted(units, key=lambda u: -u["pmax"]))
        popup = (f"<b>{name}</b><br>Total capacity: {total:.1f} MW<br><table style='font-size:11px'>"
                 f"<tr><th align='left'>Unit</th><th>Fuel</th><th>Pmax (MW)</th></tr>{rows}</table>")
        folium.CircleMarker((s["lat"], s["lon"]),
                            radius=min(5 + 0.45 * math.sqrt(total), 20) if total > 0 else 5,
                            color="#000000", weight=1.5, fill=True, fill_color=fcolors.get(dominant, "#9e9e9e"),
                            fill_opacity=0.95 if total > 0 else 0.3,
                            popup=folium.Popup(popup, max_width=380),
                            tooltip=f"{name}: {total:.0f} MW ({dominant})").add_to(fg_gens)

    fg_lines.add_to(target)
    fg_subs.add_to(target)
    fg_gens.add_to(target)


# Builds the legend box (colour key + summary table) shown in the map's bottom-left corner.
# In:
#   all_layers - map data of every grid shown
#   vcolors - voltage colours
#   fcolors - fuel colours
#   note_overlay - True to add the 'solid = baseline, dashed = generated' note
# Out:
#   the legend as HTML text
def legend_html(all_layers, vcolors, fcolors, note_overlay=False):
    kv_rows = "".join(f"<div><span style='display:inline-block;width:22px;height:4px;background:{c};"
                      f"vertical-align:middle;margin-right:6px'></span>{kv:g} kV</div>" for kv, c in vcolors.items())
    if any(l["dclines"] for l in all_layers):
        kv_rows += (f"<div><span style='display:inline-block;width:22px;border-top:3px dashed {DC_COLOR};"
                    f"vertical-align:middle;margin-right:6px'></span>HVDC link</div>")
    used = sorted({u["fuel"] for l in all_layers for units in l["gen_sites"].values() for u in units})
    fuel_rows = "".join(f"<div><span style='display:inline-block;width:11px;height:11px;border-radius:50%;"
                        f"background:{fcolors[f]};border:1px solid #000;margin-right:6px;vertical-align:middle'>"
                        f"</span>{f}</div>" for f in used)
    keys = list(all_layers[0]["summary"].keys())
    stat_rows = "".join(f"<tr><td>{k}</td>" + "".join(f"<td align='right'>{l['summary'][k]}</td>" for l in all_layers)
                        + "</tr>" for k in keys)
    header = "".join(f"<th>{l['label']}</th>" for l in all_layers)
    note = ("<div style='margin-top:4px'>Baseline: solid lines. Generated: dashed lines. "
            "Toggle grids in the layer control (top right).</div>") if note_overlay else ""
    return f"""
    <details open style="position:fixed; bottom:18px; left:18px; z-index:9999; background:rgba(255,255,255,0.94);
                padding:8px 12px; border:1px solid #999; border-radius:6px; font:12px Arial, sans-serif;
                max-width:330px; max-height:85vh; overflow:auto; box-shadow:0 1px 4px rgba(0,0,0,0.3)">
      <summary style="cursor:pointer;font-weight:bold">Legend and summary (click to hide)</summary>
      <div style="margin-top:6px"><b>Lines (by voltage; cables dotted)</b></div>{kv_rows}
      <div style="margin-top:6px"><b>Substations</b></div>
      <div><span style="display:inline-block;width:11px;height:11px;border-radius:50%;background:{LOAD_COLOR};
           opacity:0.6;margin-right:6px;vertical-align:middle"></span>carries load (size = MW)</div>
      <div><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#fff;
           border:1.5px solid {NO_LOAD_COLOR};margin-right:6px;vertical-align:middle"></span>zero load</div>
      <div><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#fff;
           border:1.5px solid {NEG_LOAD_COLOR};margin-right:6px;vertical-align:middle"></span>negative (net) load</div>
      <div style="margin-top:6px"><b>Generators (dominant fuel, size = MW)</b></div>{fuel_rows}
      {note}
      <table style="margin-top:8px;border-collapse:collapse;font-size:11px">
        <tr><th align="left">Summary</th>{header}</tr>{stat_rows}
      </table>
      <div style="margin-top:4px;color:#555">Transformer branches not drawn
        ({' / '.join(str(l['n_transformers']) for l in all_layers)}).</div>
    </details>"""


# Builds the title box shown at the top of the map.
# In:
#   text - the title
#   left_pct - horizontal position, as % of the window width
# Out:
#   the title box as HTML text
def title_html(text, left_pct=50):
    return f"""
    <div style="position:fixed; top:10px; left:{left_pct}%; transform:translateX(-50%); z-index:9999;
                background:rgba(255,255,255,0.94); padding:6px 14px; border:1px solid #999;
                border-radius:6px; font:bold 14px Arial, sans-serif">{text}</div>"""


# Adds the background maps: plain grey, OpenStreetMap, and place-name labels.
# In:
#   target - the map to add them to
# Out:
#   nothing (adds the layers to the map)
def add_basemaps(target):
    folium.TileLayer(GREY_TILES, attr=ESRI_ATTR, name="Light grey (Esri)", max_zoom=16).add_to(target)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap", show=False).add_to(target)
    folium.TileLayer(GREY_LABELS, attr=ESRI_ATTR, name="Place labels", overlay=True,
                     control=True, max_zoom=16).add_to(target)


# Works out the map area to show so that every substation fits on screen.
# In:
#   all_layers - map data of every grid shown
#   pad_frac - extra margin around the edges, as a fraction
# Out:
#   [[south, west], [north, east]] corners of the area to show
def bounds(all_layers, pad_frac=0.05):
    lats = [s["lat"] for l in all_layers for s in l["substations"].values()]
    lons = [s["lon"] for l in all_layers for s in l["substations"].values()]
    dlat, dlon = (max(lats) - min(lats)) * pad_frac, (max(lons) - min(lons)) * pad_frac
    # Extra room on the west so the grid clears the legend in the bottom-left corner.
    return [[min(lats) - dlat, min(lons) - 6 * dlon], [max(lats) + dlat, max(lons) + dlon]]


# ------------------------------------------------------------------ main --
# Runs the script: saves a side-by-side map and an overlay map of the two grids as HTML files
# (or one map, if the config has only a baseline grid).
# In:
#   (nothing; reads the config path from the command line)
# Out:
#   nothing (writes the HTML map files)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config")
    args = ap.parse_args()
    cfg, base, gen = load_comparison(args.config)
    for g in (base, gen):
        if g:
            print(f"[{g['label']}] " + "; ".join(g["notes"]))
    os.makedirs(cfg["output_dir"], exist_ok=True)
    prefix = os.path.join(cfg["output_dir"], cfg["output_prefix"])

    if gen is None:
        # Baseline-only config: draw a single map of the baseline grid.
        lb = build_layers(base)
        vcolors, fcolors = build_palettes([base])
        m = folium.Map(tiles=None)
        add_basemaps(m)
        draw_grid(m, lb, vcolors, fcolors)
        folium.LayerControl(collapsed=False).add_to(m)
        m.fit_bounds(bounds([lb]))
        m.get_root().html.add_child(Element(title_html(f"{cfg.get('country', '')}: {lb['label']}")))
        m.get_root().html.add_child(Element(legend_html([lb], vcolors, fcolors)))
        m.save(f"{prefix}_grid_baseline_only.html")
        print(f"{lb['label']}: {lb['summary']}")
        print(f"saved {prefix}_grid_baseline_only.html")
        return

    lb, lg = build_layers(base), build_layers(gen)
    all_layers = [lb, lg]
    vcolors, fcolors = build_palettes([base, gen])
    fit = bounds(all_layers)

    dm = DualMap(location=[sum(fit[i][0] for i in (0, 1)) / 2, sum(fit[i][1] for i in (0, 1)) / 2],
                 zoom_start=6, tiles=None)
    add_basemaps(dm.m1)
    add_basemaps(dm.m2)
    draw_grid(dm.m1, lb, vcolors, fcolors)
    draw_grid(dm.m2, lg, vcolors, fcolors)
    folium.LayerControl(collapsed=True).add_to(dm.m1)
    folium.LayerControl(collapsed=True).add_to(dm.m2)
    dm.m1.fit_bounds(fit)
    dm.m2.fit_bounds(fit)
    root = dm.get_root()
    root.html.add_child(Element(title_html(f"{lb['label']} (baseline)", left_pct=25)))
    root.html.add_child(Element(title_html(f"{lg['label']} (generated)", left_pct=75)))
    root.html.add_child(Element(legend_html(all_layers, vcolors, fcolors)))
    dm.save(f"{prefix}_grid_side_by_side.html")

    m = folium.Map(tiles=None)
    add_basemaps(m)
    draw_grid(m, lb, vcolors, fcolors)
    draw_grid(m, lg, vcolors, fcolors, line_dash="6 6")
    folium.LayerControl(collapsed=False).add_to(m)
    m.fit_bounds(fit)
    country = cfg.get("country", "")
    m.get_root().html.add_child(Element(title_html(f"{country} grid comparison: {lb['label']} vs. {lg['label']}")))
    m.get_root().html.add_child(Element(legend_html(all_layers, vcolors, fcolors, note_overlay=True)))
    m.save(f"{prefix}_grid_overlay.html")

    for l in all_layers:
        print(f"{l['label']}: {l['summary']}")
    print(f"saved {prefix}_grid_side_by_side.html and {prefix}_grid_overlay.html")


if __name__ == "__main__":
    main()
