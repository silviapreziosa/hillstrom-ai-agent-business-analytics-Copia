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

