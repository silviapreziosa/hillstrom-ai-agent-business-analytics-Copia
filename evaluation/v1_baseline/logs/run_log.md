# Run log

- Date (UTC): 2026-11-24T08:33:33.694453+00:00
- Project: `/Users/silviapreziosa/hillstrom-agent-v2/evaluation/baseline_run`
- Raw data: `/Users/silviapreziosa/hillstrom-agent-v2/evaluation/baseline_run/data/raw/hillstorm_no_indices.csv`
- Raw SHA-256: `b44152ecec2107e4d92ca333219d8a6c80045f981b876ba42b12d515b2ba10ca`
- Seed: 20261124
- Bootstrap replicates: 10000 (spend CIs)
- Permutations: 10000 (balance max-SMD, randomization inference)

## Environment

| Component | Version |
|---|---|
| python | 3.13.9 |
| platform | macOS-26.2-arm64-arm-64bit-Mach-O |
| numpy | 2.3.5 |
| pandas | 2.3.3 |
| scipy | 1.16.3 |
| statsmodels | 0.14.5 |
| matplotlib | 3.10.6 |
| seed | 20261124 |
| n_boot | 10000 |
| n_perm | 10000 |

## Script timings

| Script | Seconds | Exit |
|---|---|---|
| 01_data_quality.py | 1.1 | 0 |
| 02_balance.py | 9.9 | 0 |
| 03_itt_main.py | 1.0 | 0 |
| 04_adjusted.py | 1.4 | 0 |
| 05_sensitivity.py | 2.1 | 0 |
| 06_secondary.py | 1.4 | 0 |
| 07_randomization.py | 12.2 | 0 |
| 08_power.py | 1.0 | 0 |
| verify.py | 1.5 | 0 |
| 09_report.py | 1.0 | 0 |

## Command

```
python3 scripts/run_all.py
```

## Notes

- No model (LLM) calls were used to compute any number; all estimates are from the scripts above.
- The only stochastic components are the bootstrap and permutation tests, both seeded.
- Full stdout/stderr: `logs/execution_log.txt`.

## Post-run documentation update (2026-11-24)

- Reviewer decision recorded for D1: the pre-specified pooled-99th-percentile winsorization is
  retained unchanged and reported as degenerate/non-informative; the positive-spend cap is a
  non-pre-specified exploratory diagnostic only.
- No estimation, balance, sensitivity, randomization or verification script was rerun.
- `results/*.csv` and `data/processed/*.csv` were byte-identical before and after this
  documentation update (SHA-256 comparison).
- `report.md` was regenerated from the unchanged results files by `scripts/09_report.py`.
  The original execution log above is preserved as the record of the analysis run.
