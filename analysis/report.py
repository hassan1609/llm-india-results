"""Accuracy and error anatomy -> results/report.md

    python -m analysis.report
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ["correct", "scale_error", "wrong_period", "wrong_nature", "sign_error", "missing", "other"]


def wilson(k: int, n: int, z: float = 1.96) -> str:
    if n == 0:
        return "-"
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{k}/{n} ({p:.0%}, CI {max(0, c - h):.0%}-{min(1, c + h):.0%})"


def main() -> None:
    rows = [json.loads(l) for l in (ROOT / "results" / "extractions.jsonl").read_text().splitlines()]
    long = []
    for r in rows:
        if r["repeat"] != 1:
            continue
        for f, c in r["class"].items():
            if c != "no_truth":
                long.append({"model": r["model"], "mode": r["mode"], "nature": r["nature"], "field": f, "class": c,
                             "unit": r.get("unit_in_document")})
    df = pd.DataFrame(long)
    md = ["# Results", "", f"{len(rows)} extractions, {len(df)} scored figures.", "",
          "## Accuracy and error classes (all six fields)", "",
          "| Model | Mode | Correct | " + " | ".join(c.replace("_", " ") for c in CLASSES[1:]) + " |",
          "|" + " --- |" * (len(CLASSES) + 2)]
    for (m, mode), x in df.groupby(["model", "mode"]):
        n = len(x)
        md.append(f"| {m} | {mode} | {wilson(int((x['class'] == 'correct').sum()), n)} | " +
                  " | ".join(str(int((x["class"] == c).sum())) for c in CLASSES[1:]) + " |")
    md += ["", "## Open-book accuracy by field", "", "| Model | " + " | ".join(sorted(df["field"].unique())) + " |",
           "|" + " --- |" * (1 + df["field"].nunique())]
    ob = df[df["mode"] == "open_book"]
    for m, x in ob.groupby("model"):
        md.append(f"| {m} | " + " | ".join(wilson(int((y['class'] == 'correct').sum()), len(y)) for _, y in x.groupby("field")) + " |")
    md += ["", "## Open-book accuracy: standalone vs consolidated", "", "| Model | Nature | Correct |", "| --- | --- | --- |"]
    for (m, nat), x in ob.groupby(["model", "nature"]):
        md.append(f"| {m} | {nat} | {wilson(int((x['class'] == 'correct').sum()), len(x))} |")
    md += ["", "## Memorisation check", "",
           "Closed-book correct answers mean the model recalled the figure without the document. A high rate for "
           "filings published before a model's training cutoff, and a near-zero rate after it, is the expected pattern.", ""]
    (ROOT / "results" / "report.md").write_text("\n".join(md) + "\n")
    print("wrote results/report.md")


if __name__ == "__main__":
    main()
