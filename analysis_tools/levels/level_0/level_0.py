"""
level_0.py -- Level 0 of the validation ladder: inventory and statistics.

Question answered: does the generated grid have about the right amount of
everything (buses, substations, lines, load, generation), and does it look like
a real grid on the Birchfield (2017) statistics, as the baseline does?

This level reuses the three original tools, which stay in the analysis_tools
folder and keep writing their usual files to <output_dir>:
    birchfield_metrics.py     -> <prefix>_birchfield_results.json and _README.md
    element_comparison.py     -> <prefix>_element_comparison.md   (only with a generated grid)
    plot_grid_comparison.py   -> <prefix>_grid_*.html
It then copies those files into <output_dir>/<prefix>_levels/level_0/, so every
Level 0 result is in one folder, and adds:
    level_0_report.md   scorecard, full element-by-element table, and the checks where
                        the two grids disagree (start here)
    summary.json        the scorecard numbers (read by levels/run_levels.py)

Run (from the analysis_tools folder):
    python levels/level_0/level_0.py configs/<country>.json
    python levels/level_0/level_0.py configs/<country>.json --no-tools   (scorecard only, faster)
"""
import argparse
import glob
import math
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import grid_io                                            # noqa: E402
import birchfield_metrics as bm                           # noqa: E402
import element_comparison as ec                           # noqa: E402
from levels.common.report import (ROOT, band, fmt, md_table, write_summary, level_dir,  # noqa: E402
                                  summary_section, ratio_words)

LEVEL, TITLE = 0, "Inventory and statistics"
TOOLS = [("birchfield_metrics.py", "Birchfield metrics"), ("element_comparison.py", "element-by-element table"),
         ("plot_grid_comparison.py", "maps")]


# Runs one of the original tools on the config.
# In:
#   script - the tool's file name
#   config - path to the config file
# Out:
#   True if it finished without an error
def run_tool(script, config):
    sys.stdout.flush()
    return subprocess.run([sys.executable, os.path.join(ROOT, script), config]).returncode == 0


# Copies the original tools' output files into the Level 0 folder.
# In:
#   cfg - the config
#   folder - the Level 0 output folder
# Out:
#   names of the files copied (only files that exist; a tool that did not run has nothing to copy)
def copy_tool_outputs(cfg, folder):
    prefix = os.path.join(cfg["output_dir"], cfg["output_prefix"])
    patterns = [prefix + "_birchfield_results.json", prefix + "_birchfield_results_README.md",
                prefix + "_element_comparison.md", prefix + "_grid_*.html"]
    copied = []
    for pat in patterns:
        for src in sorted(glob.glob(pat)):
            shutil.copy2(src, folder)                  # copy2 keeps the file's date, so its age stays visible
            copied.append(os.path.basename(src))
    return copied


# Gives every Birchfield check a verdict for each grid (same rules as the Birchfield README).
# In:
#   results - the metrics of each grid (from birchfield_metrics.compute_metrics), baseline first
#   tiers - the voltage tiers for the network-shape checks
#   ref - the expected ranges (from birchfield_metrics.load_reference)
# Out:
#   rows - list of (check name, expected range, [(value text, verdict) per grid])
def verdicts(results, tiers, ref):
    split = f"{ref['substation_voltage_split_kv']:g}"
    rows = []
    for key, name, _ in bm.CHECKED_METRICS:
        expected = ref["ranges"].get(key)
        if expected is None or not any(key in m for m in results):
            continue
        cells = [(bm.show(key, m.get(key)), bm.verdict(m.get(key), expected, "n/a") if key in m else "Not available")
                 for m in results]
        rows.append((name.format(split=split), expected, cells))
    for tier in tiers:
        for key, name, _ in bm.CHECKED_TOPOLOGY:
            expected = ref["topology_ranges"].get(key)
            if expected is None:
                continue
            cells = []
            for m in results:
                t = m["topology_by_tier"].get(tier) or {}
                cells.append((bm.show(key, t.get(key)), bm.verdict(t.get(key), expected, "n/a")))
            rows.append((f"{name} ({tier})", expected, cells))
    return rows


# Writes the one-paragraph summary at the end of the report, from the results.
# In:
#   labels - grid labels, baseline first
#   n_in - per grid: (checks within range, checks with data)
#   rows - every Birchfield check with its verdicts (from verdicts)
#   sizes - (element, baseline value, generated value) rows; empty without a generated grid
#   disagree - the checks where the two grids get different verdicts
#   same_pct - share of checks with the same verdict
# Out:
#   the paragraph, as text
def plain_summary(labels, n_in, rows, sizes, disagree, same_pct):
    bl = labels[0]
    if len(labels) == 1:
        outside = [n for n, _, c in rows if c[0][1] in ("Too low", "Too high")]
        return (f"There is no generated grid in this config, so only {bl} itself was measured. On the Birchfield "
                f"statistics, which compare a grid with typical real (US) grids, {bl} is within the expected range "
                f"on {n_in[0][0]} of {n_in[0][1]} checks. It is outside the range on, for example: "
                f"{', '.join(o[:1].lower() + o[1:] for o in outside[:5]) or 'none'}. Being outside a US range is not automatically a fault; "
                "it can reflect a different country or a simplified model.")
    gl = labels[1]
    size = {n: (b, g) for n, b, g in sizes}

    # e.g. '77 substations against 90 (14% fewer)'
    def said(name, unit, more="more", less="fewer"):
        b, g = size[name]
        return f"{fmt(g, 0)} {unit} against {fmt(b, 0)} ({ratio_words(g / b if b else None, more, less)})"

    # first letter in lower case, keeping units such as 'kV' as written
    def low(text):
        return text[:1].lower() + text[1:]

    def listing(items):
        return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

    parts = [f"In size, {gl} has {said('Substations', 'substations')} and {said('Lines (in service)', 'lines')} "
             f"in service. Its total load is {said('Total load (MW)', 'MW', 'more', 'less')} and its generating "
             f"capacity {said('Generating capacity (MW)', 'MW', 'more', 'less')}."]
    ratios = [(n, g / b) for n, b, g in sizes if b and g]
    if ratios:
        name, rt = max(ratios, key=lambda x: abs(math.log(x[1])))
        parts.append(f"The biggest difference in amount is the number of {name.split(' (')[0].lower()} "
                     f"({ratio_words(rt, 'more', 'fewer')} in {gl}).")
    (kb, nb), (kg, ng) = n_in
    parts.append(f"On the Birchfield statistics, which compare a grid with typical real (US) grids, {bl} is within "
                 f"the expected range on {kb} of {nb} checks and {gl} on {kg} of {ng}, and the two get the same "
                 f"verdict on {fmt(same_pct, 0, '%')} of the checks.")
    gained = [n for n, _, c in disagree if c[1][1] == "Within range"]
    lost = [n for n, _, c in disagree if c[0][1] == "Within range"]
    if gained or lost:
        parts.append(f"Where they differ, {gl} is in range and {bl} is not on {len(gained)} checks"
                     + (f" (e.g. {listing([low(x) for x in gained[:2]])})" if gained else "")
                     + f", and the reverse on {len(lost)}"
                     + (f" (e.g. {listing([low(x) for x in lost[:2]])})" if lost else "") + ".")
    close = [n.split(" (")[0].lower() for n, rt in ratios if abs(rt - 1) <= 0.15]
    verdict = ("about as realistic as" if kg == kb else "somewhat more realistic than" if kg > kb
               else "somewhat less realistic than")
    parts.append(f"Bottom line: {gl} has roughly the right amount of "
                 + (listing(close) if close else "nothing (no element is within 15% of the baseline)")
                 + f", and on general statistics it looks {verdict} {bl}; whether the same equipment is in the same "
                 "places is Level 1's question.")
    return " ".join(parts)


# Runs Level 0 on a config.
# In:
#   config_path - path to the config file
#   run_tools - whether to run the three original tools first
# Out:
#   the output folder
def run(config_path, run_tools=True):
    cfg, base, gen = grid_io.load_comparison(config_path)
    folder = level_dir(cfg, LEVEL)
    tool_status = []
    if run_tools:
        for script, what in TOOLS:
            if script == "element_comparison.py" and gen is None:
                tool_status.append((what, "skipped (no generated grid)"))
                continue
            print(f"--- Level 0: {what} ({script})")
            tool_status.append((what, "done" if run_tool(script, config_path) else "FAILED"))

    grids = [base] + ([gen] if gen else [])
    ref = bm.load_reference(cfg)
    tiers = cfg.get("topology_tiers_kv", ref["topology_tiers_kv"])
    results = [bm.compute_metrics(g, tiers, ref["substation_voltage_split_kv"]) for g in grids]
    rows = verdicts(results, tiers, ref)
    copied = copy_tool_outputs(cfg, folder)
    labels = [g["label"] for g in grids]

    # scorecard
    scores = []
    n_in = []
    for i, lab in enumerate(labels):
        avail = [r for r in rows if not r[2][i][1].startswith("Not available")]
        k = sum(1 for r in avail if r[2][i][1] == "Within range")
        n_in.append((k, len(avail)))
        scores.append({"name": f"Birchfield checks within range: {lab}", "value": f"{k} of {len(avail)}",
                       "band": "-",
                       "meaning": "checks with data where the grid falls in the expected range (realism against "
                                  "the reference grids, not agreement between the two grids)"})
    disagree, same_pct = [], None
    sizes = []
    if gen:
        both = [r for r in rows if not any(c[1].startswith("Not available") for c in r[2])]
        disagree = [r for r in both if r[2][0][1] != r[2][1][1]]
        same_pct = 100 * (len(both) - len(disagree)) / len(both) if both else None
        scores.append({"name": "Same Birchfield verdict as the baseline", "value": fmt(same_pct, 0, "%"),
                       "band": band(same_pct, "pct"),
                       "meaning": f"{len(both) - len(disagree)} of {len(both)} checks give both grids the same verdict"})
        sb, sg = ec.summarize(base), ec.summarize(gen)
        cap_b = sb["cap"] + sum(sb["extra_cap"].values())
        cap_g = sg["cap"] + sum(sg["extra_cap"].values())
        sizes = [("Substations", sb["n_substations"], sg["n_substations"]), ("Buses", sb["n_buses"], sg["n_buses"]),
                 ("Lines (in service)", sb["n_lines"], sg["n_lines"]), ("Transformers", sb["n_xfmr"], sg["n_xfmr"]),
                 ("Generators", sb["n_gens"], sg["n_gens"]), ("Total load (MW)", sb["load"], sg["load"]),
                 ("Generating capacity (MW)", cap_b, cap_g)]
        for name, b, g in sizes:
            if name in ("Substations", "Lines (in service)", "Total load (MW)", "Generating capacity (MW)"):
                ratio = g / b if b else None
                scores.append({"name": f"{name} (generated / baseline)", "value": fmt(ratio, 2),
                               "band": band(ratio, "ratio"), "meaning": f"{fmt(g, 0)} vs {fmt(b, 0)}"})

    # report
    out = [f"# Level 0: inventory and statistics ({cfg.get('country', '')})", "",
           "This level asks whether the generated grid has about the right amount of everything, and whether it "
           "looks like a real grid on general statistics (Birchfield et al., 2017), as the baseline does.", "",
           "The original tools' full results are copied into this folder:", "",
           f"* `{cfg['output_prefix']}_birchfield_results_README.md`: every Birchfield check, explained "
           f"(numbers in `{cfg['output_prefix']}_birchfield_results.json`)",
           f"* `{cfg['output_prefix']}_element_comparison.md`: element-by-element counts"
           + (" (also reproduced in full below)" if gen else " (not made: no generated grid)"),
           f"* `{cfg['output_prefix']}_grid_*.html`: interactive maps (open in a browser)", "",
           "## Scorecard", "",
           "Bands (high / moderate / low) are only a reading aid: for percentages high is 80% or more and low "
           "under 50%; for ratios high is within 10% of 1 and low more than 30% away.", ""]
    out += md_table(["Check", "Result", "Agreement", "What it means"],
                    [[s["name"], s["value"], s["band"], s["meaning"]] for s in scores], "lrll")
    if gen:
        # the full element-by-element table, identical to <prefix>_element_comparison.md
        ec_lines, _ = ec.render(cfg, base, gen, level=2)
        out += [""] + ec_lines
        out += ["", "## Birchfield checks where the two grids get different verdicts", ""]
        if disagree:
            out += md_table(["Check", "Expected", labels[0], labels[1]],
                            [[n, e, f"{c[0][0]} ({c[0][1]})", f"{c[1][0]} ({c[1][1]})"] for n, e, c in disagree], "llll")
        else:
            out.append("None: every check with data gives both grids the same verdict.")
        out += ["", "A different verdict is where the generated grid behaves unlike its baseline on a general "
                "statistic. Being outside the US range is not by itself a fault (see the Birchfield README)."]
    if tool_status:
        out += ["", "## Tools run", ""] + [f"* {w}: {s}" for w, s in tool_status]
    out += summary_section(plain_summary(labels, n_in, rows, sizes, disagree, same_pct))
    path = os.path.join(folder, "level_0_report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    write_summary(folder, LEVEL, TITLE, "done", scores,
                  note="" if gen else "Baseline only: the comparison rows need a generated grid.",
                  extra={"birchfield_within_range": dict(zip(labels, n_in)), "same_verdict_pct": same_pct})

    print(f"\nLevel 0 ({TITLE})")
    for s in scores:
        print(f"  {s['name'][:60]:60s} {s['value']:>10s}  {s['band']}")
    print(f"\nWrote to {folder}:\n  level_0_report.md\n  summary.json")
    for f in copied:
        print(f"  {f}  (copied from {cfg['output_dir']})")
    if not copied:
        print("  (no tool outputs to copy yet: run without --no-tools once)")
    if any(s == "FAILED" for _, s in tool_status):
        raise SystemExit("A Level 0 tool failed (see the messages above).")
    return folder


# Runs the script.
# In:
#   (nothing; reads the config path and options from the command line)
# Out:
#   nothing
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", help="path to a config JSON (e.g. configs/ghana.json)")
    ap.add_argument("--no-tools", action="store_true", help="only write the scorecard; do not rerun the three tools")
    args = ap.parse_args()
    run(args.config, run_tools=not args.no_tools)


if __name__ == "__main__":
    main()
