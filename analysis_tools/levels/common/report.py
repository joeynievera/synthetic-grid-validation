"""
report.py -- small helpers shared by the level scripts: where outputs go,
how a score is labelled, and how tables and summaries are written.
"""
import csv
import json
import os
import sys

# The analysis_tools folder (two levels up from this file), so the level scripts can import grid_io.
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


# The folder a level writes into: <output_dir>/<prefix>_levels/level_<n>/
# In:
#   cfg - the config (from grid_io.load_config)
#   level - the level number, e.g. 1
# Out:
#   the folder path (created if needed)
def level_dir(cfg, level):
    path = os.path.join(cfg["output_dir"], f"{cfg['output_prefix']}_levels", f"level_{level}")
    os.makedirs(path, exist_ok=True)
    return path


# Turns a score into a rough reading aid: 'high', 'moderate' or 'low' agreement.
# These bands are not a published standard; they only help a reader scan the scorecard.
# In:
#   value - the score
#   kind - 'pct' (a percentage, 100 = identical), 'ratio' (generated / baseline, 1 = identical),
#          or 'rho' (a rank correlation, 1 = identical order)
# Out:
#   'high', 'moderate', 'low', or 'n/a'
def band(value, kind):
    if value is None or value != value:              # None or NaN
        return "n/a"
    if kind == "pct":
        return "high" if value >= 80 else "moderate" if value >= 50 else "low"
    if kind == "ratio":
        off = abs(value - 1)
        return "high" if off <= 0.10 else "moderate" if off <= 0.30 else "low"
    if kind == "rho":
        return "high" if value >= 0.7 else "moderate" if value >= 0.4 else "low"
    raise ValueError(kind)


# Formats a number for a table.
# In:
#   v - the number (or None)
#   nd - digits after the decimal point
#   unit - text to put after the number, e.g. '%' or ' km'
# Out:
#   the number as text, or 'n/a'
def fmt(v, nd=1, unit=""):
    if v is None or v != v:
        return "n/a"
    return f"{v:,.{nd}f}{unit}"


# Builds a markdown table.
# In:
#   header - list of column titles
#   rows - list of rows (each a list of cell values)
#   align - optional text like 'lrr' (left/right per column)
# Out:
#   the table as a list of text lines
def md_table(header, rows, align=None):
    align = align or "l" * len(header)
    out = ["| " + " | ".join(header) + " |",
           "|" + "|".join("---:" if a == "r" else "---" for a in align) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


# Writes a CSV file.
# In:
#   path - where to write
#   header - list of column titles
#   rows - list of rows
# Out:
#   nothing (writes the file)
def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# Writes a level's summary.json, which run_levels.py reads to build the combined scorecard.
# In:
#   folder - the level's output folder
#   level - the level number
#   title - the level's name, e.g. 'Geometry and topology'
#   status - 'done' or 'skipped'
#   scores - list of {"name", "value" (text), "band", "meaning"} for the scorecard
#   note - optional sentence (e.g. why it was skipped)
#   extra - optional dictionary of more numbers to keep
# Out:
#   the path written
def write_summary(folder, level, title, status, scores, note="", extra=None):
    path = os.path.join(folder, "summary.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"level": level, "title": title, "status": status, "note": note,
                   "scores": scores, "details": extra or {}}, f, indent=2, default=str)
    return path


# ----------------------------------------------------------------------
# Plain-language summary (the last section of every level's report)
# ----------------------------------------------------------------------
# Every level ends its report with this section: one paragraph, in everyday words,
# with the few results that matter most, so a reader can skim it and know the outcome.
SUMMARY_HEADING = "## Summary in plain words"


# The closing section of a level report.
# In:
#   paragraph - the summary, one paragraph of plain text
# Out:
#   the section as a list of markdown lines
def summary_section(paragraph):
    return ["", SUMMARY_HEADING, "", paragraph]


# An everyday word for an agreement band.
# In:
#   b - 'high', 'moderate', 'low' or 'n/a' (from band)
# Out:
#   'closely', 'partly', 'poorly', or 'cannot be judged'
def agree_word(b):
    return {"high": "closely", "moderate": "partly", "low": "poorly"}.get(b, "cannot be judged")


# An everyday word for how much two grids agree, from an agreement percentage.
# In:
#   v - the agreement in percent (100 = identical)
# Out:
#   'closely' (80+), 'mostly' (65-80), 'partly' (50-65), 'poorly' (under 50), or 'cannot be judged'
def pct_word(v):
    if v is None or v != v:
        return "cannot be judged"
    return "closely" if v >= 80 else "mostly" if v >= 65 else "partly" if v >= 50 else "poorly"


# Describes a generated / baseline ratio in words.
# In:
#   ratio - generated value divided by baseline value
#   more - word for 'bigger', e.g. 'more' or 'longer'
#   less - word for 'smaller', e.g. 'fewer' or 'shorter'
# Out:
#   e.g. 'about the same', '21% fewer', '1.9 times more'
def ratio_words(ratio, more="more", less="less"):
    if ratio is None or ratio != ratio:
        return "not comparable"
    if abs(ratio - 1) <= 0.05:
        return "about the same"
    if ratio >= 1.5:
        return f"{ratio:.1f} times {more}"
    if ratio > 1:
        return f"{100 * (ratio - 1):.0f}% {more}"
    return f"{100 * (1 - ratio):.0f}% {less}"
