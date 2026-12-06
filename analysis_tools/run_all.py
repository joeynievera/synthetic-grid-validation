"""
run_all.py -- run every validation tool on one country's config, in order.

Run:    python run_all.py configs/<country>.json
        python run_all.py configs/<country>.json --skip maps     (leave out a tool)

Steps:
  1. check_config.py           checks the config and its files; stops here if there are errors
  2. birchfield_metrics.py     validation checks  -> <prefix>_birchfield_results.json and _README.md
  3. element_comparison.py     baseline vs. generated table -> <prefix>_element_comparison.md
                               (skipped automatically if the config has no generated grid)
  4. plot_grid_comparison.py   interactive maps -> <prefix>_grid_*.html

Each tool's own output is shown as it runs; a summary at the end lists what
succeeded and which files were written. The Cascades scripts (Ghana only) are
not part of this run.
"""
import argparse
import os
import subprocess
import sys
import time

import grid_io

HERE = os.path.dirname(os.path.abspath(__file__))
# (short name used with --skip, script, what it does)
TOOLS = [
    ("metrics", "birchfield_metrics.py", "validation checks (Birchfield metrics)"),
    ("elements", "element_comparison.py", "element-by-element comparison"),
    ("maps", "plot_grid_comparison.py", "interactive maps"),
]


# Runs one script on the config and shows its output as it goes.
# In:
#   script - the script's file name, e.g. 'birchfield_metrics.py'
#   config - path to the config file
# Out:
#   True if the script finished without an error, otherwise False
def run_tool(script, config):
    sys.stdout.flush()                       # so our headings print before the tool's own output
    result = subprocess.run([sys.executable, os.path.join(HERE, script), config])
    return result.returncode == 0


# Lists the output files a run created or updated.
# In:
#   out_dir - the config's output folder
#   prefix - the config's output_prefix
#   since - time the run started (seconds since 1970, from time.time())
# Out:
#   the names of files in out_dir that start with prefix and changed during this run
def new_outputs(out_dir, prefix, since):
    if not os.path.isdir(out_dir):
        return []
    return sorted(f for f in os.listdir(out_dir)
                  if f.startswith(prefix) and os.path.getmtime(os.path.join(out_dir, f)) >= since - 1)


# Runs the script.
# In:
#   (nothing; reads the config path and options from the command line)
# Out:
#   nothing (runs the tools, prints a summary; exit code 1 if any step failed)
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", help="path to a config JSON (e.g. configs/ghana.json)")
    ap.add_argument("--skip", nargs="*", default=[], choices=[t[0] for t in TOOLS],
                    help="tools to leave out: metrics, elements, maps")
    ap.add_argument("--no-check", action="store_true", help="skip the config check (not recommended)")
    args = ap.parse_args()
    start = time.time()
    status = []

    # 1. check the config first, so problems show up before anything runs
    if not args.no_check:
        print("=" * 70 + "\nStep 1: checking the config\n" + "=" * 70)
        if not run_tool("check_config.py", args.config):
            print("\nStopped: the config check found errors (listed above). Fix them and run again.")
            sys.exit(1)
        status.append(("config check", "passed"))

    cfg = grid_io.load_config(args.config)
    has_generated = bool(cfg["grids"].get("generated"))

    # 2-4. the tools
    for step, (name, script, what) in enumerate(TOOLS, start=2):
        if name in args.skip:
            status.append((what, "skipped (--skip)"))
            continue
        if name == "elements" and not has_generated:
            status.append((what, "skipped (no generated grid in the config)"))
            continue
        print("\n" + "=" * 70 + f"\nStep {step}: {what}  ({script})\n" + "=" * 70)
        status.append((what, "done" if run_tool(script, args.config) else "FAILED (see the messages above)"))

    # summary
    print("\n" + "=" * 70 + f"\nSummary for {cfg.get('country', args.config)}\n" + "=" * 70)
    for what, result in status:
        print(f"  {what:45s} {result}")
    files = new_outputs(cfg["output_dir"], cfg["output_prefix"], start)
    print(f"\nFiles written to {cfg['output_dir']}:")
    for f in files:
        print(f"  {f}")
    if any(f.endswith("_README.md") for f in files):
        print("\nStart with the _README.md file: it explains the validation results in plain words.")
    sys.exit(1 if any(r.startswith("FAILED") for _, r in status) else 0)


if __name__ == "__main__":
    main()
