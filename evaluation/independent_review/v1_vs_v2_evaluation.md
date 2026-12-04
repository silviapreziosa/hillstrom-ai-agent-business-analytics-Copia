# Holdout Evaluation: Original Agent (V1) vs Codified Agent (V2)

## 1. Evaluation objective

Evaluate whether codifying lessons from previous AI-agent errors into reusable instructions, scripts, and verification procedures improves analytical reliability on a held-out subset of the Hillstrom email-marketing dataset.

The comparison examines numerical reproducibility, observed mistakes, error detection, correction, verification, and methodological transparency.

## 2. Experimental design

- Dataset: Hillstrom email-marketing experiment.
- Development sample: 51,201 rows.
- Evaluation sample: 12,799 rows.
- Split: stratified by experimental arm, with a fixed random seed.
- V1: original AGENTS.md instructions; fresh session; analysis implemented from scratch.
- V2: codified instructions and previously developed, frozen analytical pipeline; fresh session.
- Both agents analyzed the same evaluation sample.
- No previous results were provided in either evaluation prompt.

The holdout was created retrospectively from a dataset already analyzed in full. Therefore, it provides a useful test of fresh-session and pipeline repeatability, but is not a fully independent prospective holdout.

The comparison evaluates the complete codified V2 system, not the isolated causal effect of revised instructions.

## 3. Primary numerical comparison

| Contrast | Outcome | V1 estimate | V2 estimate | Agreement |
|---|---|---:|---:|---|
| Men's vs No E-Mail | Visit | +8.21 pp | +8.214 pp | Yes, rounding |
| Men's vs No E-Mail | Conversion | +0.66 pp | +0.657 pp | Yes, rounding |
| Men's vs No E-Mail | Spend | +$0.53 | +$0.534 | Yes, rounding |
| Women's vs No E-Mail | Visit | +5.06 pp | +5.058 pp | Yes, rounding |
| Women's vs No E-Mail | Conversion | +0.47 pp | +0.465 pp | Yes, rounding |
| Women's vs No E-Mail | Spend | +$0.77 | +$0.772 | Yes, rounding |

Both final runs classify all six primary contrasts as statistically significant after Holm correction at the 5% family-wise error rate.

Independent, read-only recomputation directly from the raw evaluation CSV confirmed all six mean differences and the raw and Holm-adjusted p-values. This verification was performed outside either agent's scripts.

The binary-outcome p-values were independently recomputed using pooled two-proportion z-tests; spend p-values used Welch's t-test. All six V2 per-comparison 95% confidence intervals were also independently recomputed from the raw evaluation CSV using Newcombe intervals for binary risk differences and Welch intervals for spend. All six matched the V2 report within rounding. V1's alternative interval procedures were not separately audited.

## 4. Error comparison

### 4.1 Major error observed in V1, not reported in V2

V1 initially constructed a two-arm comparison incorrectly, treating the other email arm as part of the control group. Its initial Women's visit effect was approximately +0.95 percentage points, compared with the corrected +5.06 percentage points.

V1 detected the discrepancy by comparing adjusted and unadjusted estimates, corrected the code, regenerated affected outputs, and introduced explicit control-group checks.

No equivalent control-group contamination is recorded in V2's holdout run. This is an observed difference, not proof that V2 would never make the error.

### 4.2 Problems observed in both versions

Both versions identified the pooled 99th-percentile spend winsorization as degenerate because the cutoff equals zero.

V1 preserved the planned analysis and documented an additional, non-pre-specified exploratory positive-spend diagnostic.

V2 retained the frozen sensitivity procedure, reported that it was non-informative, and made no post-holdout change to the analysis method.

### 4.3 V1-specific implementation errors

V1 additionally documented a patsy formula-name collision, incorrect categorical reference specification, invalid Wald-test constraint syntax, a NaN-related sensitivity flag, and unused placeholder code.

These were corrected and retested. No directly corresponding failures are reported in the V2 holdout log.

### 4.4 V2-specific errors and verification weaknesses

V2 identified pre-populated claim verdicts that could not be treated as evidence, a no-op spend threshold, misleading success exit codes, and a partly tautological duplicate check.

It also corrected an untraceable report expression, a reversal in decomposition prose, and a claim-review summary that implied an independent reviewer had been used.

V2 compensated for several weaknesses through explicit result-file inspection and separate checks. The underlying frozen script weaknesses remain unresolved and must not be described as permanently fixed.

## 5. Verification evidence

### V1

- Agent-reported verification: 75/75 PASS.
- A deliberate numerical perturbation was detected by a negative-control check.
- The final primary results were independently reproduced from the evaluation CSV.

### V2

- Agent-reported frozen final gate: 38/38 PASS, zero FAIL, zero PENDING.
- Claim self-review: 12 PASS, 1 UNCERTAIN, zero FAIL.
- A staged run and subsequent clean end-to-end run yielded identical primary estimates.
- The frozen source scripts and checks were compared with the archived V2 run, excluding automatically generated Python bytecode, and found identical.
- The sole difference in the frozen analysis configuration was the expected dataset SHA-256 update.
- The final primary results and p-values were independently reproduced from the evaluation CSV.

The numbers of checks in V1 and V2 are not directly comparable because the test suites differ in content and granularity.

Agent self-review is not equivalent to independent human verification. The separate read-only recomputation establishes numerical agreement for the audited estimates and tests, not complete correctness of every output.

## 6. Interpretation

The final V1 and V2 results are numerically consistent. The most important difference concerns the analytical process.

V1 introduced and subsequently repaired a consequential control-group-definition error. V2 did not document an equivalent failure and demonstrated stronger attention to evidence provenance, verification semantics, and reporting limitations.

However, V2 was equipped with a previously developed pipeline, while V1 implemented its analysis from scratch. Consequently, observed differences cannot be attributed solely to improved textual instructions.

The strongest supported conclusion is that the codified V2 workflow produced reproducible results on this evaluation subset, while retaining several known verification limitations and introducing some new reporting mistakes.

## 7. Remaining limitations

- Retrospective holdout: the original complete dataset had already been analyzed.
- Same data source: no demonstration of generalization to an unrelated dataset.
- Single V1 and single V2 agent evaluation: no repeated-run error-rate estimate.
- Different implementation conditions: V1 built code from scratch; V2 reused frozen code.
- Both agents conducted self-verification.
- V2 confidence intervals were independently recomputed (§3); V1's alternative interval procedures were not audited, and no exhaustive review of all report claims has been done.
- The V2 workspace contained the development run's claim verdicts (qualitative conclusions, no numerical estimates; V2 `mistakes.md`, M-001); the agent replaced them, but V2's isolation from earlier results was not complete.
- The split is reproducible (`evaluation/split/`, seed 20261123; regenerated byte for byte on 2026-12-04), but it was made after the full dataset had been analyzed.
- The original analysis and V2 use different binary-outcome procedures (unpooled z with Wald CIs vs pooled z with Newcombe CIs).
- The freeze of V2 is supported by a hash manifest (`evaluation/v2_holdout/frozen_v2_sha256.txt`) that matches `agent_v2/`, and by file timestamps earlier than both runs; Git history alone does not establish the order.
- Exact duplicates cannot be identified definitively as repeated customers without unique identifiers.
- The experiment's assignment mechanism and measurement window are not independently verified.

## 8. Overall conclusion

Codifying previous errors into reusable procedures appears promising as an approach to improving analytical discipline and reproducibility.

The holdout evaluation supports a narrower, evidence-based conclusion: both agents eventually produced the same verified primary results, while the codified V2 avoided a documented V1 control-group construction failure during the observed run and identified different weaknesses in verification and reporting.

These findings motivate additional independent reviews and evaluation on genuinely new datasets before claiming general improvements in agent reliability.
