"""List every numeric fact in an XBRL file with its period, to check the field mapping.

    python -m scripts.inspect_xbrl data/raw/INFY_Q2FY27_consolidated.xml
"""
import sys

from finres.xbrl import months_between, parse_xbrl

facts, text = parse_xbrl(sys.argv[1])
print("Text facts:", {k: v for k, v in list(text.items())[:15]})
for f in sorted(facts, key=lambda f: (f.name, str(f.end))):
    per = f"{f.start}..{f.end} ({months_between(f.start, f.end):.0f}m)" if f.start else f"@{f.instant}"
    print(f"{f.name:70s} {per:32s} {f.value:>20,.2f} {f.unit} dec={f.decimals}")
