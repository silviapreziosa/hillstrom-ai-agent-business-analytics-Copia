"""Reusable checks for probability differences and percentage points."""

import math


def check_percentage_points(probability_difference, reported_pp, tolerance=1e-4):
    """Reject a percentage-point value inconsistent with its probability scale."""
    expected = 100 * probability_difference

    if not math.isfinite(probability_difference):
        raise ValueError("Probability difference is not finite")

    if not math.isfinite(reported_pp):
        raise ValueError("Reported percentage points are not finite")

    if abs(probability_difference) > 1:
        raise ValueError("Probability difference is outside [-1, 1]")

    if not math.isclose(expected, reported_pp, abs_tol=tolerance):
        raise AssertionError(
            f"Unit mismatch: {probability_difference} probability difference "
            f"must be reported as {expected} percentage points, "
            f"not {reported_pp}"
        )


def check_probability(value, name="value"):
    """Reject a probability outside [0, 1] or non-finite."""
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} is not a valid probability: {value}")


def check_risk_difference(value, name="risk difference"):
    """Reject a risk difference outside [-1, 1] or non-finite."""
    if not math.isfinite(value) or abs(value) > 1:
        raise ValueError(f"{name} is outside [-1, 1]: {value}")


import re

_NUMBER_UNIT = re.compile(r"(-?\d+(?:\.\d+)?)\s*(pp|USD)\b")


def parse_value_with_unit(text):
    """Parse a displayed value such as '4.000 pp' or '0.123 USD'."""
    match = _NUMBER_UNIT.search(text)
    if not match:
        raise ValueError(f"No numeric value with pp/USD unit found in: {text!r}")
    return float(match.group(1)), match.group(2)


def check_reported_pp(probability_difference, reported_text, tolerance=1e-4):
    """Check a displayed report value labelled pp against an unscaled RD."""
    check_risk_difference(probability_difference)
    value, unit = parse_value_with_unit(reported_text)
    if unit != "pp":
        raise AssertionError(f"Expected unit pp, found {unit} in {reported_text!r}")
    check_percentage_points(probability_difference, value, tolerance=tolerance)


if __name__ == "__main__":
    check_percentage_points(0.04, 4.0)
    print("PASS: correct unit conversion accepted")

    # Negative control: deliberately incorrect unit
    try:
        check_percentage_points(0.04, 0.04)
    except AssertionError:
        print("PASS: incorrect unit conversion detected")
    else:
        raise AssertionError("FAIL: negative control was not detected")

    # Report-level parsing: a probability-scale number labelled pp must fail.
    check_reported_pp(0.04, "4.000 pp")
    print("PASS: correct report label accepted")
    try:
        check_reported_pp(0.04, "0.040 pp")
    except AssertionError:
        print("PASS: mislabeled report value detected")
    else:
        raise AssertionError("FAIL: mislabeled report value not detected")
    try:
        check_reported_pp(0.04, "4.000 USD")
    except AssertionError:
        print("PASS: wrong report unit detected")
    else:
        raise AssertionError("FAIL: wrong report unit not detected")
