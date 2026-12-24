"""Classify one extracted number against the XBRL truth.

classes, checked in order:
  correct        within tolerance (default 0.5%) of the truth
  missing        no number given
  sign_error     right magnitude, wrong sign (loss reported as profit or vice versa)
  scale_error    off by a power of ten typical of unit mix-ups: 10^2 (crore vs lakh), 10^3, 10^5
                 (lakh vs rupees), 10^6 (million), 10^7 (crore vs rupees)
  wrong_period   matches the same line item for another period (previous quarter, year-ago, YTD)
  wrong_nature   matches the other statement (standalone vs consolidated)
  other          anything else
"""
from __future__ import annotations

SCALES = [1e2, 1e3, 1e5, 1e6, 1e7]


def close(a: float, b: float, tol: float) -> bool:
    if b == 0:
        return abs(a) < 1e-9
    return abs(a - b) / abs(b) <= tol


def classify(pred, truth: float, other_periods: list[float], other_nature: float | None, tol: float = 0.005) -> str:
    if pred is None or pred == "":
        return "missing"
    try:
        p = float(pred)
    except (TypeError, ValueError):
        return "missing"
    if close(p, truth, tol):
        return "correct"
    if truth != 0 and close(-p, truth, tol):
        return "sign_error"
    for s in SCALES:
        if close(p * s, truth, tol) or close(p / s, truth, tol) or close(-p * s, truth, tol):
            return "scale_error"
    if any(close(p, o, tol) for o in other_periods if o):
        return "wrong_period"
    if other_nature is not None and close(p, other_nature, tol):
        return "wrong_nature"
    return "other"
