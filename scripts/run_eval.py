"""Extract the six figures from every filing with every model, in open- and closed-book modes.

    python -m scripts.run_eval --provider mock --models claude      # offline smoke test (fixtures)
    python -m scripts.run_eval --models claude --limit 3            # pilot
    python -m scripts.run_eval                                      # everything (resumable)

Appends one line per (filing, model, mode, repeat) to results/extractions.jsonl, with the
model's numbers, the XBRL truth, and the error class for each field.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from eval.llm import complete, extract_json
from finres.pdftext import extract_text
from finres.score import classify
from finres.xbrl import parse_xbrl, pick

ROOT = Path(__file__).resolve().parents[1]


def doc_text(path: Path, max_pages: int) -> str:
    return path.read_text() if path.suffix == ".txt" else extract_text(path, max_pages)


def truths(row, fields: dict) -> tuple[dict, dict]:
    facts, _ = parse_xbrl(ROOT / row["xbrl"])
    qe = date.fromisoformat(str(row["quarter_end"]))
    tv, other = {}, {}
    for f, names in fields.items():
        tv[f], other[f] = pick(facts, names, qe)
    return tv, other


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+")
    ap.add_argument("--provider")
    ap.add_argument("--modes", nargs="+")
    ap.add_argument("--pairs")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    pairs = pd.read_csv(ROOT / (a.pairs or cfg["pairs"]))
    if a.limit:
        pairs = pairs.head(a.limit)
    fields = cfg["fields"]

    # truth per filing, and the "other nature" value for wrong_nature detection
    T = {}
    for _, r in pairs.iterrows():
        T[(r["symbol"], str(r["quarter_end"]), r["nature"])] = truths(r, fields)

    out = ROOT / "results" / "extractions.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = set()
    if out.exists():
        for l in out.read_text().splitlines():
            x = json.loads(l)
            done.add((x["symbol"], x["quarter_end"], x["nature"], x["model"], x["mode"], x["repeat"]))
    for mname in a.models or list(cfg["models"]):
        m = dict(cfg["models"][mname])
        if a.provider:
            m["provider"] = a.provider
        for mode in a.modes or cfg["run"]["modes"]:
            tpl = (ROOT / "prompts" / f"{mode}.md").read_text()
            for _, r in pairs.iterrows():
                key = (r["symbol"], str(r["quarter_end"]), r["nature"])
                for rep in range(1, cfg["run"]["repeats"] + 1):
                    if (*key, mname, mode, rep) in done:
                        continue
                    system = tpl
                    for k in ("nature", "quarter_end", "company", "symbol"):
                        system = system.replace("{" + k + "}", str(r[k]))
                    user = ("Document:\n" + doc_text(ROOT / r["results_pdf"], cfg["run"]["max_pages"])) if mode == "open_book" else "Answer from memory."
                    res = complete(provider=m["provider"], model=m["model"], system=system, user=user,
                                   max_tokens=cfg["run"]["max_tokens"])
                    pred = extract_json(res.text) or {}
                    tv, other = T[key]
                    other_nat = "standalone" if r["nature"] == "consolidated" else "consolidated"
                    ot = T.get((r["symbol"], str(r["quarter_end"]), other_nat), ({}, {}))[0]
                    cls = {f: (classify(pred.get(f), tv[f], other[f], ot.get(f), cfg["tolerance"]) if tv[f] is not None else "no_truth")
                           for f in fields}
                    rec = {"company": r["company"], "symbol": r["symbol"], "quarter_end": str(r["quarter_end"]),
                           "nature": r["nature"], "model": mname, "model_id": res.model, "mode": mode, "repeat": rep,
                           "unit_in_document": pred.get("unit_in_document"), "pred": {f: pred.get(f) for f in fields},
                           "truth": tv, "class": cls, "parsed": bool(pred),
                           "tokens_in": res.input_tokens, "tokens_out": res.output_tokens, "latency_s": round(res.latency_s, 1)}
                    with open(out, "a") as fh:
                        fh.write(json.dumps(rec) + "\n")
                    print(f"{mname}/{mode} {key}: " + ", ".join(f"{f}={c}" for f, c in cls.items()))


if __name__ == "__main__":
    main()
