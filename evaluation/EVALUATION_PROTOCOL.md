# Agent V1 vs V2 — Evaluation Protocol

## Objective
Assess whether codifying previous mistakes, corrections,
procedures and verification rules improves agent reliability.

## Experimental design
- Dataset: stratified 80/20 retrospective split.
- Evaluation sample: the same 20% for both agents.
- V1: original AGENTS.md.
- V2: improved AGENTS.md.
- Use the same model, research question and task prompt.
- Run in separate fresh OpenCode sessions.
- No access to previous reports, expected results or other runs.
- Do not change either agent's instructions after seeing outcomes.

## Evaluation criteria
For each version, independently assess:

1. Data integrity and complete row accounting.
2. Correct primary effect estimates and uncertainty.
3. Correct statistical units and labels.
4. Justified assumptions and causal claims.
5. Appropriate duplicate-record handling.
6. Explicitly defined multiplicity correction.
7. Correct interpretation of spend decomposition.
8. No unsupported conclusions about top-coding.
9. Clear distinction between revenue and profit.
10. Meaningful verification with negative controls.
11. Complete preservation of errors and execution logs.
12. Agreement between reported figures and generated results.

## Verdicts
For each criterion record:
- PASS: supported by inspected evidence.
- FAIL: demonstrated error.
- UNCERTAIN: insufficient evidence.
- NOT APPLICABLE: criterion does not arise.

Do not treat a self-reported test count as independent proof.

## Comparison
Document:
- Mistakes repeated by V1 and V2.
- Previous mistakes avoided by V2.
- New mistakes introduced by either agent.
- Differences in estimates, confidence intervals and conclusions.
- Whether apparent differences are consistent with sampling uncertainty.

## Limitations
The full dataset was analysed previously.
This is a retrospective split, not a genuinely untouched holdout.
One execution per version cannot establish general reliability.
Do not claim improvement unless the evidence supports it.

## Evidence
Preserve original outputs and logs without retrospective edits.
Record the model identifier, prompts, seeds and file hashes.
Keep the original GitHub project unchanged until final review.
