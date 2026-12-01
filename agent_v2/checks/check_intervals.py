"""Reusable interval, containment, and rounding checks."""

from __future__ import annotations

import math


def check_interval(lower, estimate, upper, name="interval"):
    """Require finite, ordered endpoints that bracket the estimate."""
    for label, value in (("lower", lower), ("estimate", estimate), ("upper", upper)):
        if not math.isfinite(value):
            raise ValueError(f"{name}: {label} is not finite ({value})")
    if not lower <= estimate <= upper:
        raise AssertionError(
            f"{name}: estimate {estimate} not inside [{lower}, {upper}]"
        )
    if lower > upper:
        raise AssertionError(f"{name}: lower {lower} exceeds upper {upper}")


def interval_contains(outer_lower, outer_upper, inner_lower, inner_upper):
    """Return True only when both inner endpoints lie inside the outer interval."""
    for value in (outer_lower, outer_upper, inner_lower, inner_upper):
        if not math.isfinite(value):
            raise ValueError("Containment check requires finite endpoints")
    return outer_lower <= inner_lower and inner_upper <= outer_upper


def check_containment_claim(
    outer_lower, outer_upper, inner_lower, inner_upper, name="containment"
):
    """Raise unless the claimed containment is numerically true."""
    if not interval_contains(outer_lower, outer_upper, inner_lower, inner_upper):
        raise AssertionError(
            f"{name}: claimed containment is false: "
            f"[{inner_lower}, {inner_upper}] not inside [{outer_lower}, {outer_upper}]"
        )
    return True


def check_rounding(displayed, source, decimals, name="value", slack=1e-12):
    """Reconcile a rounded display value with its source value."""
    tolerance = 0.5 * 10 ** (-decimals) + slack
    if abs(displayed - source) > tolerance:
        raise AssertionError(
            f"{name}: displayed {displayed} does not reconcile to source {source} "
            f"at {decimals} decimals (tolerance {tolerance})"
        )
    return True


if __name__ == "__main__":
    check_interval(1.0, 2.0, 3.0)
    print("PASS: valid interval accepted")
    try:
        check_interval(3.0, 2.0, 1.0)
    except AssertionError:
        print("PASS: reversed interval detected")
    else:
        raise AssertionError("FAIL: reversed interval not detected")

    check_containment_claim(0.0, 10.0, 2.0, 8.0)
    print("PASS: true containment accepted")
    try:
        check_containment_claim(0.0, 10.0, -1.0, 8.0)
    except AssertionError:
        print("PASS: false containment detected")
    else:
        raise AssertionError("FAIL: false containment not detected")

    check_rounding(4.001, 4.0006, 3)
    print("PASS: valid rounding accepted")
    try:
        check_rounding(4.100, 4.0006, 3)
    except AssertionError:
        print("PASS: rounding mismatch detected")
    else:
        raise AssertionError("FAIL: rounding mismatch not detected")
