"""Semantic warning scan and report-numeral traceability check.

Keyword scanning is a warning system, not proof of sound reasoning.
The hard check is that every numeric token in the report is either
produced by the traceability context or explicitly allowed as a
structural constant.
"""

from __future__ import annotations

import re

WARNING_PATTERNS = [
    (r"\bproves?\s+randomi[sz]ation\b", "claims proof of randomization"),
    (r"\bproof\s+of\s+randomi[sz]ation\b", "claims proof of randomization"),
    (r"\bentirely\s+due\s+to\b", "causal attribution"),
    (r"\bdriven\s+by\b", "causal attribution"),
    (r"\bmediated\s+by\b", "causal mediation language"),
    (r"\bguarantee[sd]?\b", "guarantee language"),
    (r"\bprofit\b", "revenue/profit conflation risk"),
    (r"\bmargin\b", "revenue/margin conflation risk"),
    (r"\bbreak[-\s]?even\b", "break-even claim without costs"),
    (r"\bno\s+effect\b", "insignificance-as-zero risk"),
    (r"\bnot\s+significant,?\s+therefore\b", "insignificance-as-zero risk"),
    (r"\ball\s+checks\s+passed\b", "completion claim requiring gate evidence"),
    (r"\bconfirmed\s+causal\b", "unsupported causal claim"),
]

NUMBER_RE = re.compile(r"(?<![\w.])-?\d+(?:,\d{3})*(?:\.\d+)?(?![\w])")


def scan_warnings(text):
    """Return a list of (line_number, pattern, reason, line_text)."""
    hits = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for pattern, reason in WARNING_PATTERNS:
            if re.search(pattern, line, flags=re.IGNORECASE):
                hits.append((lineno, pattern, reason, line.strip()))
    return hits


def extract_numbers(text):
    values = []
    for match in NUMBER_RE.finditer(text):
        raw = match.group(0).replace(",", "")
        try:
            values.append(float(raw))
        except ValueError:
            continue
    return values


def allowed_numbers_from_context(context_values):
    allowed = set()
    for value in context_values:
        for number in extract_numbers(str(value)):
            allowed.add(round(number, 10))
    return allowed


def check_report_numerals(text, context_values, structural_allowlist=()):
    """Raise if the report contains a number not produced by results.

    Structural constants (alpha, CI level, test count, permutation count)
    must be passed explicitly.
    """
    allowed = allowed_numbers_from_context(context_values)
    for number in structural_allowlist:
        allowed.add(round(float(number), 10))
    unknown = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for match in NUMBER_RE.finditer(line):
            raw = match.group(0).replace(",", "")
            try:
                value = round(float(raw), 10)
            except ValueError:
                continue
            if value not in allowed:
                unknown.append((lineno, raw, line.strip()))
    if unknown:
        detail = "; ".join(f"line {ln}: {raw} in {text!r}" for ln, raw, text in unknown[:20])
        raise AssertionError(f"Untraceable report numerals: {detail}")
    return True


if __name__ == "__main__":
    sample = (
        "Assignment proves randomization. The lift was entirely due to conversion, "
        "so revenue equals profit. All checks passed."
    )
    hits = scan_warnings(sample)
    print(f"PASS: warning scan returned {len(hits)} hits")
    if len(hits) < 3:
        raise AssertionError("FAIL: warning scan missed known bad phrases")

    try:
        check_report_numerals("The effect was 99.9 pp.", ["4.0 pp"])
    except AssertionError:
        print("PASS: untraceable numeral detected")
    else:
        raise AssertionError("FAIL: untraceable numeral not detected")

    check_report_numerals("The effect was 4.0 pp.", ["4.0 pp"])
    print("PASS: traceable numeral accepted")
