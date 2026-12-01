"""Reusable numerical checks for a two-part spending decomposition."""

import math


def verify_decomposition(p0, p1, m0, m1, conversion_part, basket_part):
    """
    p0, p1: conversion probabilities
    m0, m1: mean spending among converters
    Parts are expressed in currency per randomized customer.
    """
    for p in (p0, p1):
        if not math.isfinite(p) or not 0 <= p <= 1:
            raise ValueError("Invalid conversion probability")

    for m in (m0, m1):
        if not math.isfinite(m) or m < 0:
            raise ValueError("Invalid conditional spending")

    expected_total = p1 * m1 - p0 * m0

    # Ordering A: conversion change valued at treated basket size
    expected_conversion = (p1 - p0) * m1
    expected_basket = p0 * (m1 - m0)

    for actual, expected, label in (
        (conversion_part, expected_conversion, "conversion"),
        (basket_part, expected_basket, "basket"),
        (conversion_part + basket_part, expected_total, "total"),
    ):
        if not math.isfinite(actual) or not math.isclose(
            actual, expected, rel_tol=1e-9, abs_tol=1e-9
        ):
            raise AssertionError(
                f"{label} mismatch: expected {expected}, got {actual}"
            )

    return expected_total


def expected_parts(p0, p1, m0, m1, ordering):
    """Return (conversion_part, basket_part) for an explicit ordering.

    Ordering A values the conversion change at the treated basket;
    Ordering B values it at the control basket. Both sum to
    p1*m1 - p0*m0.
    """
    if ordering not in {"A", "B"}:
        raise ValueError("ordering must be 'A' or 'B'")
    if ordering == "A":
        return (p1 - p0) * m1, p0 * (m1 - m0)
    return (p1 - p0) * m0, p1 * (m1 - m0)


def verify_decomposition_ordering(
    p0, p1, m0, m1, conversion_part, basket_part, ordering, total=None
):
    """Verify either ordering against the same independently computed total."""
    for p in (p0, p1):
        if not math.isfinite(p) or not 0 <= p <= 1:
            raise ValueError("Invalid conversion probability")
    for m in (m0, m1):
        if not math.isfinite(m) or m < 0:
            raise ValueError("Invalid conditional spending")

    expected_conversion, expected_basket = expected_parts(
        p0, p1, m0, m1, ordering
    )
    expected_total = p1 * m1 - p0 * m0

    checks = [
        (conversion_part, expected_conversion, "conversion"),
        (basket_part, expected_basket, "basket"),
        (conversion_part + basket_part, expected_total, "total"),
    ]
    if total is not None:
        checks.append((total, expected_total, "reported total"))

    for actual, expected, label in checks:
        if not math.isfinite(actual) or not math.isclose(
            actual, expected, rel_tol=1e-9, abs_tol=1e-9
        ):
            raise AssertionError(
                f"{label} mismatch for ordering {ordering}: "
                f"expected {expected}, got {actual}"
            )

    return expected_total


if __name__ == "__main__":
    # Synthetic example, NOT Hillstrom results
    p0, p1 = 0.01, 0.02
    m0, m1 = 100.0, 120.0

    conversion = (p1 - p0) * m1
    basket = p0 * (m1 - m0)

    total = verify_decomposition(
        p0, p1, m0, m1, conversion, basket
    )
    print(f"PASS: correct decomposition accepted (total={total:.2f})")

    # Negative control: deliberately incorrect component
    try:
        verify_decomposition(
            p0, p1, m0, m1, conversion, basket + 0.5
        )
    except AssertionError:
        print("PASS: incorrect decomposition detected")
    else:
        raise AssertionError("FAIL: negative control was not detected")

    # Both orderings and their negative controls.
    for ordering in ("A", "B"):
        c_part, b_part = expected_parts(p0, p1, m0, m1, ordering)
        verify_decomposition_ordering(
            p0, p1, m0, m1, c_part, b_part, ordering, total=total
        )
        print(f"PASS: ordering {ordering} accepted (total={total:.2f})")
        for bad_c, bad_b, label in (
            (c_part + 0.5, b_part, "conversion"),
            (c_part, b_part + 0.5, "basket"),
        ):
            try:
                verify_decomposition_ordering(
                    p0, p1, m0, m1, bad_c, bad_b, ordering, total=total
                )
            except AssertionError:
                print(
                    f"PASS: ordering {ordering} {label} corruption detected"
                )
            else:
                raise AssertionError(
                    f"FAIL: ordering {ordering} {label} corruption not detected"
                )

    print("NOTE: numerical identity does not establish causal mediation")
