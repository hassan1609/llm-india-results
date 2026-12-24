"""Parse an Indian exchange (BSE/NSE) financial-results XBRL instance into facts.

The exchanges' results taxonomy changes over time, so this parser is generic: it reads every
fact (local element name, context, unit, decimals, value) and every context's period. Which
element names map to which field is set in config.yaml (fields:), and `scripts/inspect_xbrl.py`
lists what a real file contains so the mapping can be checked on the first download.

XBRL stores amounts in absolute units (rupees); the PDF usually shows lakhs or crores.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date


@dataclass
class Fact:
    name: str
    context: str
    value: float
    unit: str
    decimals: str
    start: date | None
    end: date | None
    instant: date | None


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1]


def _d(s: str | None) -> date | None:
    return date.fromisoformat(s.strip()[:10]) if s else None


def parse_xbrl(path) -> tuple[list[Fact], dict]:
    root = ET.parse(path).getroot()
    contexts = {}
    for c in root.iter():
        if _local(c.tag) != "context":
            continue
        cid = c.get("id")
        start = end = inst = None
        dims = {}
        for e in c.iter():
            ln = _local(e.tag)
            if ln == "startDate":
                start = _d(e.text)
            elif ln == "endDate":
                end = _d(e.text)
            elif ln == "instant":
                inst = _d(e.text)
            elif ln == "explicitMember":
                dims[e.get("dimension", "")] = (e.text or "").strip()
        contexts[cid] = {"start": start, "end": end, "instant": inst, "dims": dims}
    facts, text_facts = [], {}
    for e in root:
        cref = e.get("contextRef")
        if not cref:
            continue
        raw = (e.text or "").strip()
        name = _local(e.tag)
        try:
            v = float(raw.replace(",", ""))
        except ValueError:
            text_facts.setdefault(name, raw)
            continue
        ctx = contexts.get(cref, {})
        facts.append(Fact(name, cref, v, e.get("unitRef", ""), e.get("decimals", ""),
                          ctx.get("start"), ctx.get("end"), ctx.get("instant")))
    return facts, text_facts


def months_between(a: date, b: date) -> float:
    return ((b - a).days + 1) / 30.44


def pick(facts: list[Fact], names: list[str], period_end: date, months: int = 3) -> tuple[float | None, list[float]]:
    """The value for the reporting quarter, plus values of the same element for OTHER periods
    (previous quarter, year-ago quarter, year-to-date), used to detect wrong-column answers."""
    lower = {n.lower() for n in names}
    cands = [f for f in facts if f.name.lower() in lower]
    hit, other = None, []
    for f in cands:
        if f.end == period_end and f.start and abs(months_between(f.start, f.end) - months) < 0.6:
            hit = f.value if hit is None else hit
        else:
            other.append(f.value)
    return hit, other
