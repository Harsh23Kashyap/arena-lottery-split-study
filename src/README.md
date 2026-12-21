# src/maxlot

The study's library, written from the paper's statements, not from the authors' unlicensed code.

- `lottery.py`: robust maximal lotteries, the TV-ball linear program of Theorem 6, solved with scipy HiGHS.
- `data.py`: loads the LMArena 140k release and applies the paper's filter (23 models, four prompt languages).
- `protocols.py`: train and test weightings for one replication of each held-out rule (the paper's copy split, sessions, votes, future weeks).
- `evaluate.py`: fits lotteries on a train weighting and scores them on a test weighting with the paper's metric.
- `experiment.py`: the replication loops shared by the development runs and the sealed runner.
- `amendment.py`: AMENDMENT-1, the primary's worlds again with 192 inner splits each.
- `amendment2.py`: AMENDMENT-2, the row-copy, vote-ID and session-ID splits at matched distinct test votes per language.

Used through `scripts/`; tests in `tests/`. Run from the package folder with `.venv/bin/python` after `environment/` is synced.
