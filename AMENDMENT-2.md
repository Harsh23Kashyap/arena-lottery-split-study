# AMENDMENT-2: which part of the split rule moves the gain, at matched test size?

Written 2026-12-15, before any AMENDMENT-2 world was run. PROTOCOL.md and AMENDMENT-1.md are unchanged and their seals still hold; this file and the code it names get their own local hash seal in `results/freeze-amendment-2.json`. The run writes only to `results/amendment-2/`; `results/extension/` and `results/amendment-1/` are read, never written.

## Why

The sealed contrast D (session rule minus copy rule) compares two split rules that also differ in test size. A post-hoc replay of the primary's own split streams on its first 500 worlds (`results/posthoc-1/endpoints.json#/split_sizes`, no lottery fitted) shows that the copy rule's test side holds 1.43 times as many distinct votes as the session rule's in every language (English 4,743.7 against 3,309.3 per split) and 1.49 to 1.51 times as many sessions, at the same number of test rows. The held-out metric takes a minimum over 23 columns of a test matrix, so it depends on test size. D therefore mixes three things: copies of a vote on both sides, votes of one session on both sides, and test size. This amendment separates the first two with test size held fixed.

## Design

- Worlds: the first 1,000 primary worlds, seeds 20,000,000 to 20,000,999, drawn exactly as in the primary (numpy default_rng(seed), then `world_sessions`), so world s here is world s of the primary and of AMENDMENT-1.
- Three arms on every inner split of a world (`src/maxlot/amendment2.py`):
  - row-copy: the paper's split (`inner_rows`), copies of each language shuffled and split 80/20; copies of one vote and votes of one session may cross;
  - vote-ID: per language, the distinct sampled votes are shuffled and as many go to test, with all their copies, as the row-copy split of the same index put in its test side; no copy of a vote crosses, votes of one session may;
  - session-ID: per stratum (language of the session's first vote), sampled sessions are shuffled and go to test while their votes fit under the same target; the shortfall left by a multi-vote session is filled with the next one-vote sessions; no session and no vote crosses.
- Size matching: the target is the row-copy split's count of distinct test votes per language, so all three test sides hold the same number of distinct votes per language. The vote-ID arm matches exactly. The session-ID arm can miss by the off-language votes of the 56 two-language sessions; the run records the largest miss. Test rows (copies) cannot match as well, because the row-copy split spreads copies over both sides; the run records test and train rows, distinct votes and sessions per language for every arm.
- Inner splits: 384 per arm per world. AMENDMENT-1 measured a split variance of 67.6 to 85.0 points squared per split for a contrast of two independently split arms and an outer variance of 0.42 for D. At 384 splits the split part is 85.0 / 384 = 0.22, about a third of the total if the new contrasts have D's outer variance; this count is chosen so that inner noise is the minor share. Each arm has its own stream: default_rng([seed, a, 202]) with a = 1 (row-copy), 2 (vote-ID), 3 (session-ID), streams no earlier run used.
- Lotteries: rho 0 and rho 0.4 from the same Theorem 6 LP (`solve_robust_lottery`), plus Gemini 2.5 Pro as a single model. Rho 1.0 is dropped because no AMENDMENT-2 endpoint uses it. Metric, cohort, smoothing and the worst-language definition are the primary's.
- Stored per world (`results/amendment-2/worlds/`): the 384-split means of train and test win rates per arm and lottery, the test means of the first and last 192 splits for rho 0 and rho 0.4, the size statistics and the largest distinct-vote miss.
- Stored for the experiment-level check (`results/amendment-2/audit/`), worlds 20,000,000 to 20,000,099: the world's row multiplicities; for the first inner split of each arm the test rows and their copy counts (train is the world minus test), sha256 digests of the sorted evaluation_session_id strings on each side, the counts of shared sessions and shared votes, the fitted lottery weights and the per-split test win rates.

## Endpoints and decision

For each arm, gain = worst-language held-out win rate at rho 0.4 minus that at rho 0, each from the 384-split means.

- Duplicate leakage: C_dup = mean over the 1,000 worlds of (vote-ID gain minus row-copy gain).
- Session leakage: C_sess = mean over the 1,000 worlds of (session-ID gain minus vote-ID gain).

Each comes with the 2.5 and 97.5 percentiles over worlds as its 95 percent percentile interval over bootstrap worlds, and the PROTOCOL.md rule with the same 2.0 point margin: tie if the interval lies within plus or minus 2.0; leakage inflates the gain if the upper end is below -2.0; leakage hides part of the gain if the lower end is above +2.0; otherwise inconclusive. Both contrasts are reported whatever they show.

Descriptive only: the gain in each arm with its interval, the session-ID minus row-copy contrast, the size statistics, and the inner-noise share of each contrast (one minus the covariance of the two 192-split halves over the contrast's variance), with the normal-approximation half-width floor 1.96 times the square root of that covariance.

## Not changed

G (the primary endpoint, "survives"), D and D_amended keep their sealed values and labels. No claim already made is re-labelled by this file. The AMENDMENT-2 contrasts are new quantities: if one is a tie or a direction, FINDINGS.md, CLAIMS.md and claims.json report it beside the sealed D, never in place of it.

## Costs

1,000 worlds times 3 arms times 384 splits is 1,152,000 arm-splits, each two LPs of 162 variables plus scoring. A smoke run on the development slice (one world, 8 splits per arm) took 17 ms per arm-split on one core with a peak of 0.33 GB per process; on the full cohort this is about 25,000 to 35,000 core-seconds, about 35 to 50 minutes over 12 worker processes on an idle machine and longer under load. Peak memory about 6 GB (12 workers and the parent). No model inference, no GPU. Through `prt heavy` with PRT_HEAVY_GB=6.

## Failure handling

Worlds are written in 25-world chunks, each created exclusively and never replaced. An LP failure or a nonzero exit stops the run with its receipt kept; `--resume` skips finished chunks and writes a new receipt per attempt (`receipts/amended-attempt<n>.json.gz`). A change to the design needs AMENDMENT-3 and a new output directory.

## Validation and rerun

A later stage writes a second implementation from this file that imports nothing from src/ or scripts/. It recomputes the two contrasts, their intervals and labels from the chunk files, checks seeds, record counts, the size matching and bounds, recomputes for the 100 audited worlds the held-out win rates of the stored lotteries from the raw votes and the stored test rows, checks the session digests and train-test disjointness, and must reject planted corruptions. A clean rerun from a fresh venv (uv.lock, no cache), kept outside environment/ and deleted afterwards, must reproduce the chunk files byte for byte; if HiGHS returns a different optimal lottery on some problem, every reported mean must agree within 0.05 points and every label must be identical.

## Command

    cd <workspace>/toolkit && PRT_HEAVY_GB=6 python3 -m prt heavy -- ./.venv/bin/python ./scripts/run_amendment2.py

Resume after an interruption: the same command with `--resume` appended.
