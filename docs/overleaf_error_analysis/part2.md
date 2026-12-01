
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
- Pre-populated claim-review verdicts were discovered and replaced rather than accepted as evidence.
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

However, this is not a controlled estimate of the effect of improved instructions alone. V1 wrote code from scratch, while V2 reused a previously developed pipeline. The split was also retrospective, and the full dataset had already been analyzed.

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
