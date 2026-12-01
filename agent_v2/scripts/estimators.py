"""Estimators shared by the pipeline stages (not used by the independent verifier)."""

from __future__ import annotations

import numpy as np
from scipy import stats
from statsmodels.stats.proportion import confint_proportions_2indep, proportions_ztest


def binary_diff(count_treat: int, n_treat: int, count_control: int, n_control: int, alpha: float = 0.05) -> dict:
    p1 = count_treat / n_treat
    p0 = count_control / n_control
    rd = p1 - p0
    se = np.sqrt(p1 * (1 - p1) / n_treat + p0 * (1 - p0) / n_control)
    _, p_value = proportions_ztest([count_treat, count_control], [n_treat, n_control])
    ci_lo, ci_hi = confint_proportions_2indep(
        count_treat, n_treat, count_control, n_control, method="newcomb", compare="diff", alpha=alpha
    )
    zcrit = stats.norm.ppf(1 - alpha / 2)
    wald_lo, wald_hi = rd - zcrit * se, rd + zcrit * se
    return {
        "p_treat": p1,
        "p_control": p0,
        "diff_natural": rd,
        "se_natural": se,
        "p_value": float(p_value),
        "ci_lo_natural": float(ci_lo),
        "ci_hi_natural": float(ci_hi),
        "wald_lo_natural": float(wald_lo),
        "wald_hi_natural": float(wald_hi),
        "n_treat": n_treat,
        "n_control": n_control,
        "count_treat": count_treat,
        "count_control": count_control,
    }


def welch_diff(y_treat: np.ndarray, y_control: np.ndarray, alpha: float = 0.05) -> dict:
    y1 = np.asarray(y_treat, dtype=float)
    y0 = np.asarray(y_control, dtype=float)
    n1, n0 = len(y1), len(y0)
    m1, m0 = y1.mean(), y0.mean()
    v1, v0 = y1.var(ddof=1), y0.var(ddof=1)
    diff = m1 - m0
    se = np.sqrt(v1 / n1 + v0 / n0)
    df = (v1 / n1 + v0 / n0) ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v0 / n0) ** 2 / (n0 - 1))
    tcrit = stats.t.ppf(1 - alpha / 2, df)
    t_stat = diff / se
    p_value = 2 * stats.t.sf(abs(t_stat), df)
    return {
        "mean_treat": float(m1),
        "mean_control": float(m0),
        "diff_natural": float(diff),
        "se_natural": float(se),
        "df": float(df),
        "t_stat": float(t_stat),
        "p_value": float(p_value),
        "ci_lo_natural": float(diff - tcrit * se),
        "ci_hi_natural": float(diff + tcrit * se),
        "n_treat": n1,
        "n_control": n0,
    }


def holm_adjust(p_values):
    """Independent Holm implementation used by the pipeline."""
    p = np.asarray(p_values, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adjusted = np.empty(m, dtype=float)
    running = 0.0
    for rank, idx in enumerate(order):
        value = (m - rank) * p[idx]
        running = max(running, value)
        adjusted[idx] = min(1.0, running)
    return adjusted
