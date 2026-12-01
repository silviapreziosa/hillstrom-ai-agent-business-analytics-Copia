"""07 — Randomization inference and Westfall-Young max-t multiplicity control.

Design-based check that does not rely on the normal approximation. Arm labels are
permuted across all three arms (preserving the observed arm sizes), and each
contrast is recomputed on its own two-arm subset after permutation.

Outputs
-------
results/07_rand_inference.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as U


def main() -> None:
    U.ensure_dirs()
    df = pd.read_csv(U.PROCESSED_DIR / "analysis.csv")
    primary = pd.read_csv(U.RESULTS_DIR / "03_itt_main.csv")
    print(f"[07] rows={len(df)}; permutations={U.N_PERM}; seed={U.SEED}")

    labels = np.where(df["arm"] == "N", 0, np.where(df["arm"] == "M", 1, 2)).astype(np.int8)
    print("[07] arm sizes:", {int(k): int(v) for k, v in zip(*np.unique(labels, return_counts=True))})

    # Pre-compute outcomes and squares
    Y = {o: df[o].to_numpy(float) for o in U.OUTCOMES}
    Y2 = {o: Y[o] ** 2 for o in U.OUTCOMES}
    contrasts = [(1, 0, "M vs N"), (2, 0, "W vs N")]
    hypotheses = [(c[2], o) for c in contrasts for o in U.OUTCOMES]

    def stats_for(lab: np.ndarray) -> np.ndarray:
        """Welch t statistics for the 6 contrasts under a label vector."""
        out = []
        for g1, g0, _ in contrasts:
            for o in U.OUTCOMES:
                n1 = int((lab == g1).sum())
                n0 = int((lab == g0).sum())
                s1 = np.bincount(lab, weights=Y[o], minlength=3)[g1]
                s0 = np.bincount(lab, weights=Y[o], minlength=3)[g0]
                q1 = np.bincount(lab, weights=Y2[o], minlength=3)[g1]
                q0 = np.bincount(lab, weights=Y2[o], minlength=3)[g0]
                m1, m0 = s1 / n1, s0 / n0
                v1 = (q1 - s1 * s1 / n1) / (n1 - 1)
                v0 = (q0 - s0 * s0 / n0) / (n0 - 1)
                se = np.sqrt(v1 / n1 + v0 / n0)
                out.append((m1 - m0) / se if se > 0 else 0.0)
        return np.asarray(out)

    obs_t = stats_for(labels)
    rng = np.random.default_rng(U.SEED)
    perm_t = np.empty((U.N_PERM, len(hypotheses)))
    for b in range(U.N_PERM):
        perm_t[b] = stats_for(rng.permutation(labels))

    print(f"[07] observed t: {np.round(obs_t, 3)}")

    order = np.argsort(-np.abs(obs_t))
    m = len(order)
    p_perm = np.empty(m)
    p_single = np.empty(m)
    p_step = np.empty(m)
    abs_obs = np.abs(obs_t)
    max_all = np.abs(perm_t).max(axis=1)
    for k, idx in enumerate(order):
        p_perm[k] = (1 + np.sum(np.abs(perm_t[:, idx]) >= abs_obs[idx])) / (U.N_PERM + 1)
        p_single[k] = (1 + np.sum(max_all >= abs_obs[idx])) / (U.N_PERM + 1)
        subset = order[k:]
        max_sub = np.abs(perm_t[:, subset]).max(axis=1)
        p_step[k] = (1 + np.sum(max_sub >= abs_obs[idx])) / (U.N_PERM + 1)
    # enforce monotonicity along the ordered sequence
    p_step = np.maximum.accumulate(p_step)

    # Map back to original hypothesis order
    p_perm_o = np.empty(m)
    p_single_o = np.empty(m)
    p_step_o = np.empty(m)
    p_perm_o[order] = p_perm
    p_single_o[order] = p_single
    p_step_o[order] = p_step

    rows = []
    for i, (contrast, outcome) in enumerate(hypotheses):
        prim = primary[(primary["contrast"] == contrast) & (primary["outcome"] == outcome)].iloc[0]
        rows.append(
            {
                "contrast": contrast,
                "outcome": outcome,
                "estimate": float(prim["estimate"]),
                "welch_t": float(obs_t[i]),
                "p_perm": float(p_perm_o[i]),
                "p_maxT_single_step": float(p_single_o[i]),
                "p_maxT_stepdown": float(p_step_o[i]),
                "p_holm_analytic": float(prim["p_holm"]),
                "n_perm": U.N_PERM,
                "seed": U.SEED,
                "note": "labels permuted across all three arms; Welch t statistic",
            }
        )
    res = pd.DataFrame(rows)
    res.to_csv(U.RESULTS_DIR / "07_rand_inference.csv", index=False)
    print(f"[07] wrote results/07_rand_inference.csv rows={len(res)}")
    print(
        res[["contrast", "outcome", "p_perm", "p_maxT_single_step", "p_maxT_stepdown", "p_holm_analytic"]]
        .round(4)
        .to_string(index=False)
    )
    print("[07] DONE")


if __name__ == "__main__":
    main()
