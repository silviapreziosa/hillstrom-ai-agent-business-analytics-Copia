# Model and Execution Disclosure

- Agent model: DeepSeek V4.1 Flash Free
- Provider: opencode
- Model ID: `deepseek-v4.1-flash-free`
- Run ID: `build02_20261124`
- Disclosure timestamp: 2026-11-24T10:10:00Z (UTC)
- Environment snapshot: `logs/run_build02_20261124/environment.json`
- Seeds: `logs/run_build02_20261124/seeds.json`

## Scope of model use

The statistical analysis is deterministic Python code in `scripts/` and `checks/`. No LLM was called by the pipeline to compute estimates, intervals, p-values, or decompositions. The agent authored the report prose, report section templates, claim-review verdicts, and this documentation from the generated machine-readable results.

No separate AI or human reviewer was used. The claim review is agent self-review and is not independent verification.

## Prompt provenance

The analysis request and approved plan decisions were supplied by the user in the Build conversation. The model did not receive results from a previous project run. The pre-populated claim verdicts were treated as unverified and replaced after the actual results were generated.

## Reproducibility

- Raw input SHA-256: `b44152ecec2107e4d92ca333219d8a6c80045f981b876ba42b12d515b2ba10ca`
- Frozen plan SHA-256: recorded in `logs/run_build02_20261124/plan_hash.txt`
- Frozen config: `logs/run_build02_20261124/analysis_config_frozen.yaml`
- Pipeline command: `python3 scripts/run_pipeline.py --run-id build02_20261124`
- Final gate: `results/final_gate.json`.
