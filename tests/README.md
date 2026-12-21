# tests

Unit tests for `src/maxlot` and the runners: the LP on known cases (rock paper scissors gives the uniform lottery, a Condorcet winner gets all the weight, the rho 0 and rho 1 limits, the value falls with rho); the split rules (the paper's split replays its reference stream, grouped rules never cross, the time split trains on the past); the runner guards (no seal, a changed file, an existing output); the amendment's streams and label rule; and AMENDMENT-2's arms (same worlds as the primary, the vote-ID arm hits its distinct-vote target and keeps copies together, no session crosses in the session-ID arm, the row-copy arm leaks copies, its label rule, and the guard that needs all three seals and refuses an existing output). Some tests read the development slice, so the data step in `environment/README.md` comes first.

Run from the package folder: `.venv/bin/python -m pytest -q -p no:cacheprovider tests` (26 tests, about 2 seconds).
