import json
import subprocess
import sys
from datetime import date
from pathlib import Path

from finres.score import classify
from finres.xbrl import parse_xbrl, pick

ROOT = Path(__file__).resolve().parents[1]
FX = ROOT / "tests" / "fixtures"


def test_pick_current_quarter_not_ytd_or_previous():
    facts, text = parse_xbrl(FX / "DEMO_consolidated.xml")
    v, other = pick(facts, ["RevenueFromOperations"], date(2026, 9, 30))
    assert v == 1234560000 and 1100000000 in other and 2334560000 in other
    assert text["NatureOfReportStandaloneConsolidated"] == "Consolidated"


def test_classify_each_error_class():
    t, other = 1234560000.0, [1100000000.0, 2334560000.0]
    assert classify(1234560000, t, other, 987000000) == "correct"
    assert classify(12345.60, t, other, None) == "scale_error"        # lakhs not converted
    assert classify(123.4560, t, other, None) == "scale_error"        # crores not converted
    assert classify(1100000000, t, other, None) == "wrong_period"
    assert classify(987000000, t, other, 987000000) == "wrong_nature"
    assert classify(-1234560000, t, other, None) == "sign_error"
    assert classify(None, t, other, None) == "missing"
    assert classify(5, t, other, None) == "other"


def test_pipeline_end_to_end(tmp_path):
    out = ROOT / "results" / "extractions.jsonl"
    out.unlink(missing_ok=True)
    subprocess.run([sys.executable, "-m", "scripts.run_eval", "--provider", "mock", "--models", "claude",
                    "--modes", "open_book", "--pairs", "tests/fixtures/pairs.csv"], check=True, cwd=ROOT, capture_output=True)
    rows = [json.loads(l) for l in out.read_text().splitlines()]
    cons = next(r for r in rows if r["nature"] == "consolidated")
    assert cons["class"]["net_profit"] == "wrong_nature" and cons["class"]["revenue_from_operations"] == "scale_error"
    out.unlink()
