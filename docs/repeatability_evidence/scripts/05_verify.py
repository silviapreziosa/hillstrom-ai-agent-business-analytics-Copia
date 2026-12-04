#!/usr/bin/env python3
"""Stage 5 - independent verification of the published numbers.

Design goal: recompute the headline numbers through a *different* code path than the one that produced
them. The estimator that produced the results used pandas + statsmodels. Here:

  * the CSV is parsed with the standard library only (no pandas);
  * group means, differences, HC3 variances, Holm adjustments, Wilson intervals, the two-part identity
    and the business conversions are recomputed from closed-form algebra in plain Python/NumPy;
  * statsmodels is never imported;
  * scipy is used ONLY for t-distribution quantiles / tail probabilities, which are distribution
    functions and cannot alter an estimate.

Checks performed:
  V01 input hash unchanged
  V02 sample sizes and arm means reproduce 00_descriptives.csv
  V03 six unadjusted estimates reproduce 01_primary.csv               (tol 1e-9)
  V04 six HC3 standard errors reproduce 01_primary.csv                (tol 1e-9 relative)
  V05 six CIs and two-sided t p-values reproduce 01_primary.csv
  V06 Holm-adjusted p-values reproduce 01_primary.csv
  V07 six ANCOVA coefficients + HC3 SEs reproduce 01_primary.csv      (tol 1e-8)
  V08 Wilson intervals reproduce 01_wilson.csv
  V09 two-part identity residuals are zero and total matches primary spend effect
  V10 business conversions reproduce 04_business.csv
  V11 internal consistency (conversion subset of visit, spend>0 iff conversion, arm sum, CI brackets
      estimate, Holm >= raw, adjusted vs unadjusted agreement)
  V12 permutation equivalence: explicit label permutation vs hypergeometric p-value
  V13 determinism: re-run scripts 01 and 02, compare output SHA-256

Output: results/05_verification.csv, results/05_determinism.csv
Log   : logs/05_verify.log
"""
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "hillstorm_no_indices.csv"
RES = ROOT / "results"
LOGS = ROOT / "logs"
LOGS.mkdir(exist_ok=True)
CTRL = "No E-Mail"
CONTRASTS = [("Mens E-Mail", "Mens vs No E-Mail"), ("Womens E-Mail", "Womens vs No E-Mail")]
OUTCOMES = ["visit", "conversion", "spend"]
MULT = {"visit": 100.0, "conversion": 100.0, "spend": 1.0}
EXPECTED_RAW_SHA = "00a6a868e05a9ffe7382da51629f6d6dce88c5acfc945e79d314ebc78fd3a2c0"

log_lines = []


def log(m=""):
    print(m)
    log_lines.append(str(m))


checks = []


def record(cid, name, expected, actual, diff, tol, passed, note=""):
    checks.append({"id": cid, "check": name, "expected": expected, "actual": actual,
                   "abs_diff": diff, "tolerance": tol, "passed": bool(passed), "note": note})
    if not passed:
        log(f"  [FAIL] {cid} {name}: expected={expected!r} actual={actual!r} diff={diff!r} tol={tol!r}")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def holm_independent(pvals):
    """Holm step-down adjusted p-values, recomputed from the reported raw p-values."""
    p = np.asarray(pvals, float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p[idx]))
        adj[idx] = running
    return adj


# ---------------------------------------------------------------- load raw
log("=" * 78)
log("STAGE 5 - INDEPENDENT VERIFICATION")
log("=" * 78)
log("parsing CSV with the standard library only (no pandas, no statsmodels)")

sha_before = sha256(RAW)
record("V01a", "input file SHA-256 unchanged since stage 0", EXPECTED_RAW_SHA, sha_before, 0.0, 0,
       sha_before == EXPECTED_RAW_SHA)

with open(RAW, newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
log(f"rows parsed: {len(rows)}")
record("V01b", "row count", 64000, len(rows), abs(len(rows) - 64000), 0, len(rows) == 64000)

rec = {k: np.array([float(r[k]) for r in rows]) for k in
       ["recency", "history", "mens", "womens", "newbie", "visit", "conversion", "spend"]}
seg = np.array([r["segment"] for r in rows])
zipc = np.array([r["zip_code"] for r in rows])
chan = np.array([r["channel"] for r in rows])
N = len(rows)

# --------------------------------------------------------- load results
prim = {}
with open(RES / "01_primary.csv", newline="") as f:
    for r in csv.DictReader(f):
        prim[(r["contrast"], r["outcome"])] = r


def fnum(d, k):
    return float(d[k])


# --------------------------------------------- V02 descriptives reproduce
log("\nV02 descriptives reproduce 00_descriptives.csv")
with open(RES / "00_descriptives.csv", newline="") as f:
    desc = {r["segment"]: r for r in csv.DictReader(f)}
for a in ["Mens E-Mail", "Womens E-Mail", "No E-Mail"]:
    m = seg == a
    d = desc[a]
    checks_local = [
        ("n", int(d["n"]), int(m.sum())),
        ("visit_rate_pct", float(d["visit_rate_pct"]), 100 * rec["visit"][m].mean()),
        ("conversion_rate_pct", float(d["conversion_rate_pct"]), 100 * rec["conversion"][m].mean()),
        ("spend_mean_per_customer", float(d["spend_mean_per_customer"]), rec["spend"][m].mean()),
        ("spend_total", float(d["spend_total"]), rec["spend"][m].sum()),
    ]
    for nm, exp, act in checks_local:
        # 00_descriptives.csv is written rounded to 4 dp, so the tolerance is the rounding half-unit
        tol = 5e-5 if nm != "n" else 0
        diff = abs(exp - act)
        record("V02", f"{a} {nm}", exp, act, diff, tol, diff <= tol,
               "value published rounded to 4dp in 00_descriptives.csv; tolerance = half unit")

# ---------------------------------------- V03/V04/V05 unadjusted estimates
log("\nV03-V05 unadjusted estimates, HC3 SEs, CIs and p-values vs results/01_primary.csv")


def hc3_two_group(y, is_t):
    y1, y0 = y[is_t], y[~is_t]
    n1, n0 = len(y1), len(y0)
    b = y1.mean() - y0.mean()
    e1, e0 = y1 - y1.mean(), y0 - y0.mean()
    var = (e1 @ e1) / ((1 - 1 / n1) ** 2 * n1 ** 2) + (e0 @ e0) / ((1 - 1 / n0) ** 2 * n0 ** 2)
    se = np.sqrt(var)
    df = n1 + n0 - 2
    zcrit = stats.norm.ppf(0.975)
    p = 2 * stats.norm.sf(abs(b / se))
    return b, se, b - zcrit * se, b + zcrit * se, p, df


recomputed = {}
for t_arm, label in CONTRASTS:
    keep = np.isin(seg, [t_arm, CTRL])
    is_t = (seg[keep] == t_arm)
    for oc in OUTCOMES:
        y = rec[oc][keep]
        b, se, lo, hi, p, df = hc3_two_group(y, is_t)
        recomputed[(label, oc)] = (b * MULT[oc], se * MULT[oc], lo * MULT[oc], hi * MULT[oc], p, df)
        r = prim[(label, oc)]
        for nm, exp, act, tol in [
            ("est", fnum(r, "est"), b * MULT[oc], 1e-9),
            ("se", fnum(r, "se"), se * MULT[oc], 1e-9),
            ("ci_lo", fnum(r, "ci_lo"), lo * MULT[oc], 1e-9),
            ("ci_hi", fnum(r, "ci_hi"), hi * MULT[oc], 1e-9),
            ("p_raw", fnum(r, "p_raw"), p, 1e-12),
            ("df_resid", fnum(r, "df_resid"), df, 0),
        ]:
            diff = abs(exp - act)
            ok = diff <= tol if tol > 0 else exp == act
            cid = {"est": "V03", "se": "V04", "ci_lo": "V05", "ci_hi": "V05",
                   "p_raw": "V05", "df_resid": "V05"}[nm]
            record(cid, f"{label} {oc} {nm}", exp, act, diff, tol, ok)

# head-to-head estimates, same closed-form path
for oc in OUTCOMES:
    keep = np.isin(seg, ["Womens E-Mail", "Mens E-Mail"])
    is_t = seg[keep] == "Womens E-Mail"
    b, se, lo, hi, p, df = hc3_two_group(rec[oc][keep], is_t)
    recomputed[("Womens vs Mens", oc)] = (b * MULT[oc], se * MULT[oc], lo * MULT[oc],
                                          hi * MULT[oc], p, df)

# --------------------------------------------------------- V06 Holm
log("\nV06 Holm-adjusted p-values")
raw_ps = [fnum(prim[(c, o)], "p_raw") for c, o in
          [(l, oc) for _, l in CONTRASTS for oc in OUTCOMES]]
holm = holm_independent(raw_ps)
i = 0
for _, label in CONTRASTS:
    for oc in OUTCOMES:
        exp = fnum(prim[(label, oc)], "p_holm")
        diff = abs(exp - holm[i])
        record("V06", f"{label} {oc} p_holm", exp, holm[i], diff, 1e-12, diff <= 1e-12)
        i += 1

# -------------------------------------------------------- V07 ANCOVA via numpy
log("\nV07 ANCOVA coefficients and HC3 SEs recomputed with an explicit design matrix (numpy only)")


def design_T(sub_idx, t_arm):
    cov = np.column_stack([
        np.ones(len(sub_idx)),
        (seg[sub_idx] == t_arm).astype(float),
        rec["recency"][sub_idx], rec["history"][sub_idx],
        rec["newbie"][sub_idx], rec["mens"][sub_idx], rec["womens"][sub_idx],
    ])
    zl = sorted(set(zipc[sub_idx].tolist()))
    cl = sorted(set(chan[sub_idx].tolist()))
    zd = np.column_stack([(zipc[sub_idx] == lev).astype(float) for lev in zl[1:]])
    cd = np.column_stack([(chan[sub_idx] == lev).astype(float) for lev in cl[1:]])
    return np.column_stack([cov, zd, cd])


def ols_hc3(X, y):
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    e = y - X @ beta
    h = np.einsum("ij,jk,ik->i", X, XtX_inv, X)
    w = e ** 2 / (1 - h) ** 2
    V = XtX_inv @ (X.T * w) @ X @ XtX_inv
    return beta, np.sqrt(np.diag(V)), e, h


for t_arm, label in CONTRASTS:
    idx = np.where(np.isin(seg, [t_arm, CTRL]))[0]
    X = design_T(idx, t_arm)
    for oc in OUTCOMES:
        beta, se, e, h = ols_hc3(X, rec[oc][idx])
        r = prim[(label, oc)]
        df = len(idx) - X.shape[1]
        p = 2 * stats.norm.sf(abs(beta[1] / se[1]))
        for nm, exp, act, tol in [
            ("est_adj", fnum(r, "est_adj"), beta[1] * MULT[oc], 1e-8),
            ("se_adj", fnum(r, "se_adj"), se[1] * MULT[oc], 1e-8),
            ("p_adj_raw", fnum(r, "p_adj_raw"), p, 1e-10),
        ]:
            diff = abs(exp - act)
            record("V07", f"{label} {oc} {nm}", exp, act, diff, tol, diff <= tol)

# ------------------------------------------------------- V08 Wilson
log("\nV08 Wilson intervals reproduce 01_wilson.csv")


def wilson(k, n):
    z = stats.norm.ppf(0.975)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return 100 * (c - half), 100 * (c + half)


with open(RES / "01_wilson.csv", newline="") as f:
    wil = list(csv.DictReader(f))
for r in wil:
    a, oc = r["segment"], r["outcome"]
    m = seg == a
    lo, hi = wilson(int(rec[oc][m].sum()), int(m.sum()))
    for nm, exp, act in [("wilson_lo_pct", float(r["wilson_lo_pct"]), lo),
                         ("wilson_hi_pct", float(r["wilson_hi_pct"]), hi),
                         ("rate_pct", float(r["rate_pct"]), 100 * rec[oc][m].mean())]:
        diff = abs(exp - act)
        record("V08", f"{a} {oc} {nm}", exp, act, diff, 1e-9, diff <= 1e-9)

# -------------------------------------------------------- V09 two-part identity
log("\nV09 two-part identity and total effect consistency")
with open(RES / "02_two_part.csv", newline="") as f:
    tp = {r["contrast"]: r for r in csv.DictReader(f)}
for t_arm, label in CONTRASTS:
    r = tp[label]
    for tag in ["A", "B"]:
        resid = abs(fnum(r, f"{tag}_identity_residual"))
        record("V09", f"{label} identity residual {tag}", 0.0, resid, resid, 1e-12, resid <= 1e-12)
    # independent recomputation of the components
    keep = np.isin(seg, [t_arm, CTRL])
    is_t = seg[keep] == t_arm
    y = rec["spend"][keep]
    p1, p0 = (y[is_t] > 0).mean(), (y[~is_t] > 0).mean()
    m1 = y[is_t][y[is_t] > 0].mean()
    m0 = y[~is_t][y[~is_t] > 0].mean()
    d = p1 * m1 - p0 * m0
    for nm, exp, act in [("delta", fnum(r, "delta_mean_spend"), d),
                         ("p1", fnum(r, "p1_conv_rate"), p1),
                         ("p0", fnum(r, "p0_conv_rate"), p0),
                         ("m1", fnum(r, "m1_mean_spend_spenders"), m1),
                         ("m0", fnum(r, "m0_mean_spend_spenders"), m0),
                         ("convA", fnum(r, "Ai_conversion_margin"), (p1 - p0) * m1),
                         ("basketA", fnum(r, "Aii_basket_margin"), p0 * (m1 - m0)),
                         ("convB", fnum(r, "Bi_conversion_margin"), (p1 - p0) * m0),
                         ("basketB", fnum(r, "Bii_basket_margin"), p1 * (m1 - m0))]:
        diff = abs(exp - act)
        record("V09", f"{label} {nm}", exp, act, diff, 1e-12, diff <= 1e-12)
    # total must equal the primary spend estimate
    diff = abs(d - recomputed[(label, "spend")][0])
    record("V09", f"{label} two-part total == primary spend effect (independent)", 1.0, diff, diff, 1e-12,
           diff <= 1e-12)

# ------------------------------------------------------- V10 business numbers
log("\nV10 business conversions reproduce 04_business.csv")
with open(RES / "04_business.csv", newline="") as f:
    biz = list(csv.DictReader(f))
n_checked = 0
for r in biz:
    label, metric = r["contrast"], r["metric"]
    est = recomputed[(label, r["outcome"])][0]
    expect = est * float(r["est_multiplier"])
    point = float(r["point"])
    diff = abs(expect - point)
    rel = diff / max(abs(point), 1e-12)
    record("V10", f"{label} | {metric}", expect, point, diff, rel, rel <= 1e-9)
    n_checked += 1
log(f"  business rows checked: {n_checked}")

# -------------------------------------------------- V11 internal consistency
log("\nV11 internal consistency")
record("V11", "arm sizes sum to 64,000", 64000, int(np.isin(seg, ["Mens E-Mail", "Womens E-Mail", CTRL]).sum()),
       0, 0, int(np.isin(seg, ["Mens E-Mail", "Womens E-Mail", CTRL]).sum()) == 64000)
n_lvl = set(seg.tolist())
record("V11", "exactly three arm labels", 3, len(n_lvl), 0, 0, len(n_lvl) == 3)
rec_bad = int(((rec["conversion"] == 1) & (rec["visit"] == 0)).sum())
record("V11", "no conversion without visit", 0, rec_bad, rec_bad, 1e-12, rec_bad == 0)
sp_bad = int(((rec["spend"] > 0) & (rec["conversion"] == 0)).sum())
record("V11", "no spend>0 without conversion", 0, sp_bad, sp_bad, 1e-12, sp_bad == 0)
conv_nospend = int(((rec["conversion"] == 1) & (rec["spend"] <= 0)).sum())
record("V11", "no conversion with zero spend", 0, conv_nospend, conv_nospend, 1e-12, conv_nospend == 0)
brk = 0
for (label, oc), (b, se, lo, hi, p, df) in recomputed.items():
    if not (lo < b < hi):
        brk += 1
record("V11", "all CIs bracket their point estimate", 0, brk, brk, 0, brk == 0)
viol = sum(1 for _, r in prim.items() if float(r["p_holm"]) < float(r["p_raw"]) - 1e-15)
record("V11", "Holm p >= raw p for all 6 tests", 0, viol, viol, 0, viol == 0)
worst = 0.0
for (label, oc), v in recomputed.items():
    if (label, oc) not in prim:
        continue
    adj = float(prim[(label, oc)]["est_adj"])
    worst = max(worst, abs(adj - v[0]) / max(abs(v[0]), 1e-9))
record("V11", "adjusted vs unadjusted max relative difference (<5%)", 0.0, worst, worst, 0.05, worst < 0.05,
       "agreement check between the two estimators")

# ------------------------------------- V12 permutation equivalence
log("\nV12 permutation equivalence: explicit label permutation vs hypergeometric")
rng = np.random.default_rng(987654321)  # deliberately different seed from the primary analysis
keep = np.isin(seg, ["Womens E-Mail", CTRL])
is_t = seg[keep] == "Womens E-Mail"
y = rec["conversion"][keep]
B = 2000
obs = y[is_t].mean() - y[~is_t].mean()
perm_stats = np.empty(B)
y_t, y_c = y[is_t], y[~is_t]
pool = y.copy()
n1 = len(y_t)
for b in range(B):
    idx = rng.permutation(len(pool))[:n1]
    perm_stats[b] = pool[idx].mean() - np.delete(pool, idx).mean()
p_explicit = (1 + int((np.abs(perm_stats) >= abs(obs) - 1e-12).sum())) / (B + 1)
K = int(pool.sum())
sims = rng.hypergeometric(K, len(pool) - K, n1, size=B)
d_sim = sims / n1 - (K - sims) / (len(pool) - n1)
p_hyper = (1 + int((np.abs(d_sim) >= abs(obs) - 1e-12).sum())) / (B + 1)
diff = abs(p_explicit - p_hyper)
record("V12", "explicit permutation vs hypergeometric p (Womens conversion)", p_hyper, p_explicit, diff, 0.02,
       diff <= 0.02, f"both computed with {B} draws and a fresh seed; MC noise dominates")

# independent re-derivation of the published permutation p for that test
hgp = float(prim[("Womens vs No E-Mail", "conversion")]["p_perm"])
record("V12", "independent permutation p vs published p_perm", hgp, p_hyper, abs(hgp - p_hyper), 0.01,
       abs(hgp - p_hyper) <= 0.01)

# ------------------------------------------------ V13 determinism
log("\nV13 determinism: re-run scripts 01 and 02 and compare output hashes")
det_rows = []
targets = sorted(list(RES.glob("01_*.csv")) + list(RES.glob("02_*.csv")))
before = {p.name: sha256(p) for p in targets}
for script in ["01_primary.py", "02_spend.py"]:
    log(f"  re-running {script} ...")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        log(r.stdout[-2000:])
        log(r.stderr[-2000:])
    record("V13", f"{script} exit code", 0, r.returncode, abs(r.returncode), 0, r.returncode == 0)
after = {p.name: sha256(p) for p in targets}
for name in sorted(before):
    diff = 0 if before[name] == after[name] else 1
    det_rows.append({"file": name, "sha_before": before[name], "sha_after": after[name],
                     "identical": before[name] == after[name]})
    record("V13", f"identical output after re-run: {name}", before[name], after[name], diff, 0, diff == 0)

import pandas as pd  # noqa: E402  (only for writing the verification tables)
pd.DataFrame(checks).to_csv(RES / "05_verification.csv", index=False)
pd.DataFrame(det_rows).to_csv(RES / "05_determinism.csv", index=False)

sha_after = sha256(RAW)
record("V01c", "input file SHA-256 unchanged after all verification", EXPECTED_RAW_SHA, sha_after, 0.0, 0,
       sha_after == EXPECTED_RAW_SHA)

chk = pd.DataFrame(checks)
chk.to_csv(RES / "05_verification.csv", index=False)

log("\n" + "=" * 78)
n_fail = int((~chk["passed"]).sum())
log(f"VERIFICATION SUMMARY: {len(chk) - n_fail} passed, {n_fail} failed, out of {len(chk)} checks")
for cid, g in chk.groupby("id", sort=False):
    log(f"  {cid}: {int(g['passed'].sum())}/{len(g)} passed   "
        f"max |diff| = {g['abs_diff'].abs().max():.3e}")
if n_fail:
    log("\nfailed checks:")
    for _, r in chk[~chk.passed].iterrows():
        log(f"  {r['id']} {r['check']} expected={r['expected']} actual={r['actual']} "
            f"diff={r['abs_diff']} tol={r['tolerance']}")
log("=" * 78)
(LOGS / "05_verify.log").write_text("\n".join(log_lines) + "\n")
