# Claim-review setup for a new run

The frozen V2 pipeline does not independently generate claim verdicts.

After Stage 08 generates `results/claims_extracted.csv`, the operator must
review each extracted claim against the actual analysis outputs and create
`review/claim_verdicts.yaml`.

The YAML file must contain a top-level `claims` list with one entry for each
extracted claim ID. Each entry must provide:

- id
- supporting_file
- claim_type (Descriptive, Associational, Causal, or Speculative)
- assumptions
- verdict (PASS, FAIL, or UNCERTAIN)
- explanation
- corrected_claim

Do not reuse verdicts from a previous dataset or analysis.

After preparing the verdicts, execute Stage 09 and the subsequent verification
stages. A passing gate does not constitute independent human verification.

Known frozen-code limitation: Stage 09 generates a static summary sentence
that may imply a separate AI reviewer was used. Check and correct the
run-specific summary when no such review occurred, and document the correction.

The actual holdout verdicts are preserved separately at
`evaluation/v2_holdout/claim_verdicts.yaml`.
