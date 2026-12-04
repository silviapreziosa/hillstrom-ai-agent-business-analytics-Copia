# Development / evaluation split

`split_dataset.py` is the script that created the split on 2026-11-23, copied
unchanged from the local working folder `~/hillstrom-agent-v2/evaluation/`.
It reads `~/my-analysis/data/raw/hillstorm_no_indices.csv` and writes the two
subsets under `~/hillstrom-agent-v2/{development,holdout}/data/raw/`.

- Method: within each `segment` (arm), shuffle with `random.Random(20261123)`,
  put `round(0.20 × n_arm)` rows in the evaluation (holdout) subset, the rest in
  development; then shuffle each subset.
- Seed: `20261123`.

| File | Rows | SHA-256 |
|---|---:|---|
| Full dataset (input) | 64,000 | `00a6a868e05a9ffe7382da51629f6d6dce88c5acfc945e79d314ebc78fd3a2c0` |
| Development subset | 51,201 | `c3464b8cb6802a8e9924af796af3cb99f3296ae478b1b63c1d4a6fe7d794b9dd` |
| Evaluation (holdout) subset | 12,799 | `b44152ecec2107e4d92ca333219d8a6c80045f981b876ba42b12d515b2ba10ca` |

The evaluation subset has 4,261 Mens, 4,261 No E-Mail and 4,277 Womens rows.
The development hash is the one in the frozen V2 configuration
(`agent_v2/config/analysis.yaml`), because V2 was built on the development
subset. The holdout hash is the one recorded by both evaluation runs
(`evaluation/v1_baseline/logs/raw_sha256.txt`,
`evaluation/v2_holdout/logs/run_build02_20261124/input_sha256.txt`).

**Reproduction check (2026-12-04).** Re-running the script on the full dataset
(with `HOME` pointed at a scratch directory containing the same folder layout)
reproduced both subsets byte for byte: identical SHA-256 digests for
development and holdout. The check was run with Claude, an AI assistant, in a
separate environment; it is not a human audit.
