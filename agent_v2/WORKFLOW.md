# Reusable V2 Workflow

This project implements the procedures in `AGENTS.md` as an executable pipeline rather than a checklist. A new dataset should require a new `config/analysis.yaml` and a new report section set, not a rewrite of the verification logic.

## Design principles

1. **Frozen inputs and plan.** Stage 00 records SHA-256 for the raw file, `plan.md`, and the config, plus environment and seeds. Any later hash mismatch aborts.
2. **All results are machine-readable.** Every number in `report.md` is a placeholder resolved from `results/`. The report builder fails on a missing key, and the gate rejects unresolved placeholders.
3. **Required checks cannot be skipped.** `checks/registry.py` declares the mandatory checks and an expected count. The runner fails if any required check did not execute. Optional analyses are separate rows in `results/optional_analyses.csv` and are never counted as checks.
4. **Negative controls must fail.** Important invariants have corrupted copies or fixtures under `results/negative_controls/`. A control that unexpectedly passes is itself a failure.
5. **Independent recomputation.** The gate recomputes arm counts, estimates, intervals, Holm adjustments, and decomposition totals with a separate pure-Python path that does not read the pipeline's estimates.
6. **Units are checked at the report surface.** Binary effects are recomputed as unscaled risk differences from raw arm counts, converted to percentage points, and compared with the CSV and the rendered report, including CI endpoints and unit labels.
7. **Claims are reviewed separately.** `results/claim_review.csv` records type, assumptions, verdict, and correction. A separate read-only reviewer agent may add an AI review; it is not human verification.
8. **Logs are append-only.** Each run writes `logs/run_<UTC>_<id>/`. Failures, tracebacks, and nonzero exit codes are preserved.

## Files

| Path | Role |
|---|---|
| `config/analysis.yaml` | Dataset hash, arms, outcomes, confirmatory family, covariates, alpha, seed, optional analyses |
| `plan.md` | Approved estimands, methods, multiplicity policy, verification gate |
| `decisions.md` | PRE decisions and POST implementation decisions/deviations |
| `mistakes.md` | Observed failures, evidence, root cause, change, retest |
| `scripts/00_freeze.py` … `10_final_gate.py` | Staged pipeline |
| `scripts/run_pipeline.py` | Fail-fast orchestration with a unique run ID |
| `checks/` | Reusable checks, registry, negative controls, full gate |
| `results/` | Machine-readable outputs, traceability, verification, claim review |
| `report/sections/*.md` | Prose templates with `{{result.key}}` placeholders and claim tags |
| `report.md` | Rendered report |

## Pipeline stages

| Stage | Output |
|---|---|
| `00_freeze` | Hashes, environment, seeds, frozen plan/config |
| `01_audit` | Schema, missingness, duplicates, invariants |
| `02_descriptives` | Arm descriptives and balance table |
| `03_primary` | Six primary estimates, CIs, raw and Holm p-values |
| `04_decomposition` | Both spending-decomposition orderings |
| `05_sensitivity` | Head-to-head, dedup, tail, adjusted, permutation, optional-analysis status |
| `06_traceability` | Key → value → source → report location |
| `07_verify` | Analysis-only preliminary verification (report checks PENDING) |
| `08_build_report` | `report.md`, used keys, extracted claims |
| `09_claim_review` | `claim_review.csv` and summary |
| `10_final_gate` | Full 38-check gate, `results/final_gate.json` |

## Adding a new dataset

1. Put the file under `data/raw/` and compute its SHA-256.
2. Update `config/analysis.yaml`: path/hash, arm column and levels, control, outcomes and units, confirmatory family, covariates, seed.
3. Update `scripts/01_audit.py` invariants only if the schema differs; record the reason in `decisions.md`.
4. Write `report/sections/*.md` using placeholders that exist in `results/report_context.json`.
5. Freeze `plan.md`, then run `python3 scripts/run_pipeline.py --run-id <id>`.
6. If the gate fails, preserve the log, fix the cause, rerun the affected stage and the full gate. Do not change expected values to force a pass.

## Acceptance rule

A run is complete only when `scripts/10_final_gate.py` exits 0, `results/verification_results.csv` has no FAIL and no PENDING, every required check actually executed, the claim review has no unresolved FAIL, and the report's numbers and units trace to `results/`. Passing the synthetic self-tests alone is not sufficient.
