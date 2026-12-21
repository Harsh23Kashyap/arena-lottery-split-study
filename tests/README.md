# tests

Unit tests for `src/maxlot` and the runners: the LP on known cases (rock paper scissors gives the uniform lottery, a Condorcet winner gets all the weight, the rho 0 and rho 1 limits, the value falls with rho); the split rules (the paper's split replays its reference stream, grouped rules never cross, the time split trains on the past); the runner guards (no seal, a changed file, an existing output); the amendment's streams and label rule; and AMENDMENT-2's arms (same worlds as the primary, the vote-ID arm hits its distinct-vote target and keeps copies together, no session crosses in the session-ID arm, the row-copy arm leaks copies, its label rule, and the guard that needs all three seals and refuses an existing output). Some tests read the development slice, so the data step in `environment/README.md` comes first.

Run the full suite from the repository root after preparing the pinned dataset:

```
PYTHONPATH=vendor .venv/bin/python -B -m pytest -q -p no:cacheprovider tests
```

There are 26 tests. Six amendment tests load the development slice from the locally prepared `slim.parquet`; the raw shards and cache are not included in the public repository. A missing cache makes those fixtures fail during setup. `vendor` provides the bundled run-receipt and integrity helper.

For a quick check without the dataset, these 15 tests use generated toy inputs or temporary files:

```
PYTHONPATH=vendor .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_lottery.py tests/test_protocols.py tests/test_runner.py
```

This checks solver examples, split rules and the main runner guards. It does not establish dataset provenance, full amendment behavior or a fresh reproduction of the study.
