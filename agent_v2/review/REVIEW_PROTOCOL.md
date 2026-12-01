# Analytical Claim Review Protocol

## Purpose
Review every important conclusion before publishing a report.
Correct calculations do not guarantee correct interpretations.

## Required procedure

For each substantive claim in the report:

1. Quote the exact sentence being reviewed.
2. Identify the result file and script supporting it.
3. State the statistical quantity, its units and uncertainty.
4. Identify the assumptions required by the claim.
5. Determine whether the claim is:
   - Descriptive
   - Associational
   - Causal
   - Speculative
6. Decide whether the evidence supports that level of claim.
7. Record PASS, FAIL or UNCERTAIN with a justification.
8. Rewrite unsupported claims and review the revised wording.

## Mandatory checks

- Probability differences must not be mislabeled as percentage points.
- Statistical insignificance must not be described as proof of zero effect.
- Arithmetic decompositions must not be presented as causal mediation.
- Conditioning on post-treatment outcomes must be disclosed.
- Observed maximum values must not automatically be treated as data caps.
- Revenue must not be confused with profit.
- Confidence intervals must not be described as containing one another
  unless their numerical endpoints establish containment.
- Correlation or covariate balance must not be called proof of randomization.
- Sensitivity analyses must be distinguished from primary estimates.
- Exploratory findings must not be described as confirmatory.

## Required output

Create results/claim_review.csv containing:

claim_id, original_claim, supporting_file, claim_type,
assumptions, verdict, explanation, corrected_claim

Create results/claim_review_summary.md summarizing:
- Total claims reviewed.
- Number of PASS, FAIL and UNCERTAIN verdicts.
- Corrections made.
- Remaining limitations.

## Completion rule

The agent must not claim that a report has passed analytical review
until the review has been executed and its findings inspected.

A self-review is not an independent human or external audit.
The agent must never describe it as one.
