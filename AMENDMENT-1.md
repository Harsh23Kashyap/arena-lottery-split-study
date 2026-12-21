# AMENDMENT-1: can more inner splits make the leakage contrast D conclusive?

Written 2026-12-14 after the sealed run, the second implementation and the clean rerun. PROTOCOL.md is unchanged and its seal still holds; this file and the code it names get their own seal in `results/freeze-amendment-1.json`. The amendment writes only to `results/amendment-1/`; `results/extension/` is read, never written.

## Why

The sealed run labelled D "inconclusive": mean 0.746, 95 percent percentile interval -3.631 to 4.860 over 10,000 worlds, against the plus or minus 2.0 point margin. PROTOCOL.md projected a world SD for D near 0.7; the observed SD was 2.168. Each world averages 16 inner splits, so the world SD mixes two parts: sampling of sessions (the outer part, which more splits cannot shrink) and the residual split noise (which falls as 1 over the number of splits). The sealed outputs store split means only, so they cannot tell the two parts apart. This amendment measures them and gives D its best chance of a decision.

## Design

- Worlds: the first 2,000 primary worlds, seeds 20,000,000 to 20,001,999. The outer draw is the primary's (numpy default_rng(seed), then `world_sessions`), so world s here is world s of the primary. Two tests check this (`tests/test_amendment.py`).
- Inner splits: 192 per rule per world (12 times the primary's 16), under the session rule and the copy rule, as in the primary. Inner stream of rule i: default_rng([seed, i + 1, 101]), new streams that the primary never used.
- Lotteries, metric, cohort, smoothing and the worst-language definition: unchanged (`src/maxlot/amendment.py` reuses `world_sessions`, `inner_sessions`, `inner_rows` and `score_replication`).
- Stored per world: the 192-split means of train and test win rates for each lottery and rule, and the test means of the first 96 and the last 96 splits for rho 0 and rho 0.4.

## Amended endpoint and decision

D_amended = mean over the 2,000 worlds of (session-rule gain minus copy-rule gain), gain = worst-language held-out win rate at rho 0.4 minus that at rho 0, each from the 192-split means. Interval: 2.5 and 97.5 percentiles over worlds. Decision: the PROTOCOL.md rule with the same 2.0 point margin (tie, leakage inflates the gain, leakage hides part of the gain, otherwise inconclusive).

Variance parts (descriptive): on the same worlds, the covariance of the primary's 16-split D and the amended 192-split D estimates the outer variance, because the two inner streams are independent given the world. The split part is the rest of each variance. The covariance of the two 96-split halves gives a second estimate. The half-width floor is 1.96 times the outer SD, a normal approximation. If D_amended stays inconclusive and its mean plus the floor exceeds 2.0, the record says that more inner splits cannot resolve D at this data size; that statement is a projection from the measured parts, not a run.

## Not changed

G (the primary endpoint, "survives") keeps its sealed value; the amended run reports G on 2,000 worlds as descriptive only. No claim already made is re-labelled by this file. If D_amended is a tie or a direction, FINDINGS.md, CLAIMS.md and claims.json say so beside the sealed value, never in place of it.

## Costs

768,000 inner splits, three LPs of 162 variables each plus scoring, about 15 ms per split on one core (smoke test, 5 worlds), so about 20 to 30 minutes over 10 worker processes, under 4 GB. Through `prt heavy` with PRT_HEAVY_GB=4.

## Failure handling

An LP failure or a nonzero exit stops the run with its receipt kept; a repair needs AMENDMENT-2 and a new output directory.

## Validation and rerun

A second implementation (`validate/validate_amendment.py`, written from this file and imports nothing from src/ or scripts/) recomputes D_amended, its interval, the label and the variance parts from the JSONL files, checks the 2,000 seeds, record counts and bounds, and must reject planted corruptions. A clean rerun from a fresh venv (uv.lock, no cache) must reproduce `amended_sessions.jsonl` byte for byte.

## Command

    cd <workspace>/toolkit && PRT_HEAVY_GB=4 python3 -m prt heavy -- ./.venv/bin/python ./scripts/run_amendment.py
