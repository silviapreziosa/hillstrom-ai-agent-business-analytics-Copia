# Error Analysis: From Initial Failures to a Codified AI Agent

## 1. Purpose and evidence

This document examines how errors were identified, corrected, and converted into reusable safeguards during an AI-assisted analysis of the Hillstrom email-marketing experiment.

The complete evidence is preserved in:
- `mistakes.md` and `docs/error_taxonomy.md`: original 64,000-row analysis.
- `evaluation/v1_baseline/mistakes.md`: fresh-session baseline.
- `evaluation/v2_holdout/mistakes.md`: codified-agent evaluation.
- `evaluation/independent_review/v1_vs_v2_evaluation.md`: comparative assessment.

The original error taxonomy records 22 confirmed error items and two methodological ambiguities. The later V1 and V2 logs describe separate evaluation runs; their counts should not be added to the original total as though every item were an independent statistical failure.

## Evidence map: where the errors occurred and how they were examined

| Error or weakness | Location and evidence | Detection and response |
|---|---|---|
| Original probability/percentage-point labeling (M6) | `mistakes.md`; `docs/error_taxonomy.md` | Independent review identified a unit-label discrepancy; the reported interpretation was corrected without changing the underlying estimate. |
| Original causal interpretation of spending decomposition (M8) | `mistakes.md`; `docs/error_taxonomy.md` | Review distinguished an arithmetic identity from causal mediation; unsupported causal language was corrected. |
| V1 incorrect control group (M1) | `evaluation/v1_baseline/scripts/common.py`; `evaluation/v1_baseline/scripts/03_itt_main.py`; `evaluation/v1_baseline/mistakes.md` | A large discrepancy between adjusted and unadjusted estimates triggered investigation. Two-arm subsetting and control-size assertions corrected the error. |
| V1 verification regression tests | `evaluation/v1_baseline/scripts/verify.py`; `evaluation/v1_baseline/mistakes.md` | Checks A3/A4 verify that each comparison uses the No E-Mail control group only. |
| V2 verification exit-code weakness (M-004, M-006) | `agent_v2/checks/run_all_checks.py`; `agent_v2/scripts/run_pipeline.py`; `evaluation/v2_holdout/mistakes.md` | Code inspection found that success exit codes could coexist with failed checks; actual verification CSV and final-gate JSON were inspected. Frozen code was not changed. |
| V2 tautological duplicate check (M-005) | `agent_v2/checks/run_all_checks.py`; `evaluation/v2_holdout/mistakes.md` | An independent raw-CSV recount confirmed duplicate counts; the frozen automated check remained limited. |
| V2 misleading reviewer-disclosure text (M-009) | `agent_v2/scripts/09_claim_review.py`; `evaluation/v2_holdout/mistakes.md` | Generated summary text was compared with the actual review process and corrected in the run-specific output. The frozen generator was not modified. |

Historical errors and fixes are documented in the original logs and taxonomy. Current source files may contain the corrected implementation rather than the original faulty code; the mistake records preserve the earlier behavior.

---

## 2. Original analysis: what went wrong

The original analysis revealed five principal error categories: statistical reasoning, verification design, coding/execution, tooling/reproducibility, and reporting/interpretation.

Two failures were especially consequential.

First, a probability-versus-percentage-point labeling error (M6) made a treatment effect appear 100 times smaller in the narrative. The statistical estimate itself was unchanged, but its presentation was misleading.

Second, an interpretation error (M8) treated an arithmetic spending decomposition as evidence of a causal mechanism. Such a decomposition is an identity, not proof of mediation. This distinction matters because business recommendations can become unjustified even when calculations are numerically correct.

Neither problem was detected by the original agent-written checks. Separate AI computational reviews identified them, and the explanations were corrected.

The original verification system also included tests that were incapable of detecting certain failures, including a tautological funnel check. This demonstrated that a passing test is useful only when the test can actually distinguish correct from incorrect behavior.

The full classification, supporting evidence, and historical commits remain in `docs/error_taxonomy.md`.

## 3. Fresh-session V1: a new major analytical error

The baseline agent received the original instructions and developed its implementation from scratch on the 12,799-row evaluation subset.

Its most serious error was incorrectly defining the control group. Instead of comparing each email campaign exclusively with No E-Mail, the first implementation pooled the other treatment campaign into the comparison group.

This changed the initial Women's visit estimate to approximately +0.95 percentage points rather than the corrected +5.06 percentage points.

The agent detected the error because the unadjusted estimates disagreed substantially with covariate-adjusted estimates. It then enforced two-arm subsets, added checks for control-group sample sizes, regenerated the outputs, and documented the superseded figures.

V1 also corrected formula-name collisions, a categorical reference-level mistake, invalid Wald-test syntax, a NaN comparison problem, and unused placeholder code.

Its final verification report recorded 75 PASS and zero FAIL. However, the fact that an important error was initially produced demonstrates why final correctness must be distinguished from first-pass reliability.

## 4. Codified V2: old safeguards and new weaknesses

The second-generation agent incorporated previous lessons into `AGENTS.md`, `agent_v2/WORKFLOW.md`, frozen scripts, and automated checks.

In the observed holdout run, V2 did not document the control-group contamination encountered by V1. Its final six effects matched those of the corrected V1 and separate computations directly from the raw evaluation CSV.

Nevertheless, V2 identified weaknesses in its own verification infrastructure:

- Some scripts returned a successful process exit code despite possible verification failures. The agent inspected result files directly instead.
- The duplicate-accounting check was partly tautological. A separate recount of raw CSV records was performed.
- Pre-populated claim-review verdicts from an earlier run were discovered and replaced rather than accepted as evidence. Their presence also means the V2 workspace was not fully isolated from earlier results.
- A generated claim-review summary could imply that a separate reviewer had participated, although none had.
- An early report draft reversed the interpretation of a spending decomposition; the prose was corrected against the numerical results.

These findings are not evidence that the frozen code was repaired. The code remained unchanged for the evaluation. Several weaknesses were handled through manual inspection or documentation and therefore remain limitations of the reusable agent.

## 5. Recurring methodological limitation: spending tails

Both V1 and V2 encountered a pooled 99th-percentile spending threshold of zero because approximately 99% of observations had zero spending.

Applying that winsorization literally eliminated all positive spending, making the resulting sensitivity analysis uninformative.

V1 documented a separate exploratory positive-spend diagnostic without replacing the approved analysis. V2 retained the frozen procedure and explicitly reported that its planned tail sensitivities could not assess robustness on this subset.

The lesson is not that every unsuitable robustness check should be replaced after observing the data. Rather, the agent must recognize and disclose when a pre-specified check provides no useful evidence.

## 6. What the comparison establishes

The corrected V1 and frozen V2 produced the same six primary estimates within rounding. Separate calculations confirmed the effects and Holm-adjusted p-values; the V2 confidence intervals were also independently recomputed.

The main observed difference concerns process reliability: V1 introduced and repaired a major control-definition error, while V2 did not document an equivalent failure and gave more explicit attention to verification and reporting limitations.

However, this is not a controlled estimate of the effect of improved instructions alone. V1 wrote code from scratch, while V2 reused a previously developed pipeline. The split was also retrospective, and the full dataset had already been analyzed. The split itself is reproducible (`evaluation/split/`, seed 20261123), and the run logs and the V2 freeze manifest are in `evaluation/*/logs/` and `evaluation/v2_holdout/frozen_v2_sha256.txt`.

Therefore, the strongest supported conclusion is that the codified workflow reproduced the intended primary results on the evaluation subset, not that it is universally more reliable.

## 7. Lessons converted into operational rules

The project motivated several reusable safeguards:

1. Verify treatment and control membership explicitly before calculating effects.
2. Keep probability units, percentage points, and monetary units distinct.
3. Test whether verification checks can detect deliberately corrupted inputs.
4. Inspect substantive PASS/FAIL results rather than trusting process exit codes.
5. Check every causal interpretation against the identification strategy.
6. Treat previous claim-review verdicts as invalid for a new run.
7. Preserve errors, corrections, unresolved limitations, and the evidence supporting each conclusion.

The central lesson is that reliable AI-assisted analytics requires more than producing plausible final numbers. It requires a workflow in which errors are observable, corrections are traceable, and claims can be checked without relying solely on the agent's confidence.
