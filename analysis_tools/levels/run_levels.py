"""
run_levels.py -- run the validation levels on one config and collect their scorecards.

Run (from the analysis_tools folder):
    python levels/run_levels.py configs/<country>.json              (every level that exists)
    python levels/run_levels.py configs/<country>.json --levels 1   (only Level 1)
    python levels/run_levels.py configs/<country>.json --no-tools   (Level 0 without rerunning the three original tools)

Steps:
  1. check_config.py checks the config (stops here if it finds errors)
  2. each levels/level_<n>/level_<n>.py that exists, in order
  3. <output_dir>/<prefix>_levels/SCORECARD.md: every level's scorecard on one page
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import grid_io                                            # noqa: E402

# The whole ladder; a level runs only once its level_<n>.py exists.
LADDER = [
    (0, "Inventory and statistics", "Right amount of everything? Realistic general statistics?"),
    (1, "Geometry and topology", "Substations, lines, load and generation in the same places, connected the same way?"),
    (2, "Electrical parameters", "Line impedances, ratings and transformer data comparable on matched elements?"),
    (3, "Power flow", "Same demand, same solver: similar flows, voltages and losses?"),
    (4, "Optimal power flow", "Similar dispatch, costs, congestion and loadability?"),
    (5, "N-1 contingency screening", "Do the same outages cause overloads or voltage problems?"),
    (6, "Cascading failures", "Same vulnerable corridors and demand-not-served risk (Cascades)?"),
    (7, "Transient stability", "Similar dynamic response to faults?"),
]


# Path of a level's script.
# In:
#   n - the level number
# Out:
#   the path of levels/level_<n>/level_<n>.py
def script_of(n):
    return os.path.join(HERE, f"level_{n}", f"level_{n}.py")


# Runs one script on the config, showing its output.
# In:
#   args - the command after 'python', as a list
# Out:
#   True if it finished without an error
def run(args):
    sys.stdout.flush()
    return subprocess.run([sys.executable] + args).returncode == 0


# Writes the combined scorecard of all levels.
# In:
#   cfg - the config
#   folder - <output_dir>/<prefix>_levels
#   ran - {level number: 'done' / 'FAILED'} for the levels run now
# Out:
#   the path written
def write_scorecard(cfg, folder, ran):
    labels = [cfg["grids"]["baseline"].get("label", "baseline")]
    if cfg["grids"].get("generated"):
        labels.append(cfg["grids"]["generated"].get("label", "generated"))
    out = [f"# Validation scorecard: {cfg.get('country', '')}", "",
           f"Baseline: **{labels[0]}**" + (f". Generated: **{labels[1]}**." if len(labels) > 1 else
                                           ". No generated grid in this config."), "",
           "Each level compares the two grids in one more demanding way. Bands (high / moderate / low) are a "
           "reading aid only, not a published standard; each level's report explains its numbers.", "",
           "| Level | Topic | Status |", "|---:|---|---|"]
    summaries = {}
    for n, title, question in LADDER:
        p = os.path.join(folder, f"level_{n}", "summary.json")
        if not os.path.exists(script_of(n)):
            status = "not built yet"
        elif os.path.exists(p):
            summaries[n] = json.load(open(p, encoding="utf-8"))
            status = summaries[n]["status"] + (" (run failed this time; older results)" if ran.get(n) == "FAILED" else "")
            if summaries[n].get("note"):
                status += f": {summaries[n]['note']}"
        else:
            status = "not run yet" if ran.get(n) != "FAILED" else "FAILED"
        out.append(f"| {n} | {title}: {question} | {status} |")
    for n, s in summaries.items():
        if not s["scores"]:
            continue
        out += ["", f"## Level {n}: {s['title']}", "",
                f"Details: `level_{n}/level_{n}_report.md`", "",
                "| Check | Result | Agreement | What it means |", "|---|---:|---|---|"]
        out += [f"| {x['name']} | {x['value']} | {x['band']} | {x['meaning']} |" for x in s["scores"]]
    path = os.path.join(folder, "SCORECARD.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    return path


# Runs the script.
# In:
#   (nothing; reads the config path and options from the command line)
# Out:
#   nothing (exit code 1 if a level failed)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", help="path to a config JSON (e.g. configs/ghana.json)")
    ap.add_argument("--levels", nargs="*", type=int, help="level numbers to run (default: all that exist)")
    ap.add_argument("--no-tools", action="store_true", help="Level 0: do not rerun the three original tools")
    ap.add_argument("--no-check", action="store_true", help="skip the config check (not recommended)")
    args = ap.parse_args()
    start = time.time()

    if not args.no_check:
        print("=" * 70 + "\nChecking the config\n" + "=" * 70)
        if not run([os.path.join(ROOT, "check_config.py"), args.config]):
            sys.exit("\nStopped: the config check found errors (listed above). Fix them and run again.")

    cfg = grid_io.load_config(args.config)
    wanted = args.levels if args.levels is not None else [n for n, _, _ in LADDER]
    ran = {}
    for n, title, _ in LADDER:
        if n not in wanted:
            continue
        if not os.path.exists(script_of(n)):
            if args.levels is not None:
                print(f"\nLevel {n} ({title}) is not built yet; skipped.")
            continue
        print("\n" + "=" * 70 + f"\nLevel {n}: {title}\n" + "=" * 70)
        extra = ["--no-tools"] if (n == 0 and args.no_tools) else []
        ran[n] = "done" if run([script_of(n), args.config] + extra) else "FAILED"

    folder = os.path.join(cfg["output_dir"], f"{cfg['output_prefix']}_levels")
    for n in ran:                                       # a level can finish but report itself as skipped
        p = os.path.join(folder, f"level_{n}", "summary.json")
        if ran[n] == "done" and os.path.exists(p):
            ran[n] = json.load(open(p, encoding="utf-8"))["status"]
    os.makedirs(folder, exist_ok=True)
    path = write_scorecard(cfg, folder, ran)
    print("\n" + "=" * 70 + f"\nSummary ({time.time() - start:.0f} s)\n" + "=" * 70)
    for n, status in ran.items():
        print(f"  Level {n}: {status}")
    print(f"\nCombined scorecard: {path}")
    sys.exit(1 if "FAILED" in ran.values() else 0)


if __name__ == "__main__":
    main()
