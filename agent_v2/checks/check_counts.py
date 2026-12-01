"""Reusable count-conservation and duplicate-accounting checks."""

from __future__ import annotations

import math


def check_count_conservation(parts, total, name="counts"):
    """Require nonnegative integer parts summing exactly to the total."""
    if not isinstance(total, int) or total < 0:
        raise ValueError(f"{name}: total must be a nonnegative integer")
    for label, value in parts.items():
        if not isinstance(value, int) or value < 0:
            raise ValueError(f"{name}: {label} must be a nonnegative integer")
    observed = sum(parts.values())
    if observed != total:
        raise AssertionError(f"{name}: parts sum to {observed}, expected {total}")
    return True


def check_duplicate_accounting(n_rows, excess_duplicates, unique_rows):
    """Require n_rows = unique_rows + excess_duplicates."""
    if n_rows != unique_rows + excess_duplicates:
        raise AssertionError(
            f"duplicate accounting: {n_rows} != {unique_rows} + {excess_duplicates}"
        )
    return True


def check_nonnegative(value, name="value"):
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and nonnegative: {value}")
    return True


def check_probability_range(value, name="probability"):
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"{name} must lie in [0, 1]: {value}")
    return True


if __name__ == "__main__":
    check_count_conservation({"a": 2, "b": 3}, 5)
    print("PASS: conserved counts accepted")
    try:
        check_count_conservation({"a": 2, "b": 3}, 6)
    except AssertionError:
        print("PASS: non-conserved counts detected")
    else:
        raise AssertionError("FAIL: non-conserved counts not detected")

    check_duplicate_accounting(10, 2, 8)
    print("PASS: duplicate accounting accepted")
    try:
        check_duplicate_accounting(10, 2, 9)
    except AssertionError:
        print("PASS: bad duplicate accounting detected")
    else:
        raise AssertionError("FAIL: bad duplicate accounting not detected")
