# scripts

Entry points. Run from the package folder with `.venv/bin/python scripts/<name>.py`.

- `prepare_data.py`: writes the column-pruned copy of the release (8 columns) into the shared cache and `results/baseline/cohort-structure.json`.
- `dev_run.py`, `dev_nested.py`: development runs on the development slice only, before the seal (outputs in `results/dev/`).
- `run_extension.py`: the sealed runner (control reproduction and the session-holdout extension). Checks `results/freeze.json` and refuses an existing `results/extension/`. About 33 minutes here.
- `analyze_extension.py`: endpoints from the sealed run's JSONL outputs; writes `results/extension/endpoints.json` (exclusive).
- `run_amendment.py`, `analyze_amendment.py`: AMENDMENT-1 (2,000 worlds, 192 inner splits per rule), checked against `results/freeze-amendment-1.json`. About 37 minutes here.
- `posthoc_ruling1.py`: post-hoc re-analysis of the stored per-world records (paired intervals on the Figure B.4 sides, the G variance split, split sizes); fits no lottery; writes `results/posthoc-1/endpoints.json` (exclusive). Under a minute.
- `run_amendment2.py`, `analyze_amendment2.py`: AMENDMENT-2, the size-matched three-arm ablation (row-copy, vote-ID, session-ID; 1,000 worlds, 384 inner splits per arm), checked against `results/freeze-amendment-2.json`. Writes 25-world chunks and takes `--resume` to continue from the finished ones.

Every writer opens its output exclusively, so a second run needs a fresh output folder or a copy of the package.
