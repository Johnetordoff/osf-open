#!/usr/bin/env python3
"""Compare printed SEM values with printed individual 95% MDC values, allowing for decimal rounding.

Input: JSON list on stdin, 1-100 items, e.g. [{"sem":"2.1","mdc":"5.8","label":"Table 2 row 1"}]. Offline.
A discrepancy is a prompt to recheck the table. It is not proof of an error.
"""
import json, sys
from decimal import Decimal, InvalidOperation

LOW, EXACT = Decimal("1.96") * Decimal("1.41"), Decimal("1.96") * Decimal(2).sqrt()

def span(text):
    if not isinstance(text, str) or len(text) > 20: raise ValueError("give each number as text")
    try: value = Decimal(text.strip())
    except InvalidOperation: raise ValueError(f"not a number: {text!r}")
    if not value.is_finite() or value <= 0: raise ValueError("numbers must be above zero")
    half = Decimal(1).scaleb(value.as_tuple().exponent) / 2
    return max(value - half, Decimal(0)), value + half

def check(row):
    (a, b), (c, d) = span(row["sem"]), span(row["mdc"])
    if a * EXACT <= d and c <= b * EXACT: return "compatible with rounding"
    if a * LOW <= d and c <= b * EXACT: return "compatible only with a rounded multiplier"
    return "discrepancy to recheck"

def main():
    try:
        rows = json.loads(sys.stdin.read(200_000))
        if not isinstance(rows, list) or not 1 <= len(rows) <= 100: raise ValueError("give a list of 1 to 100 pairs")
        out = [{"pair": i, "label": r.get("label"), "sem": r["sem"], "mdc": r["mdc"], "result": check(r)} for i, r in enumerate(rows, 1)]
    except (ValueError, KeyError, AttributeError, TypeError) as e:
        print(json.dumps({"error": f"Invalid input: {e}"})); return 2
    print(json.dumps({"formula": "MDC95 = 1.96 * sqrt(2) * SEM", "pairs": out}, indent=2, ensure_ascii=False)); return 0

if __name__ == "__main__": sys.exit(main())
