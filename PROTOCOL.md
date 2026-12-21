# Protocol: does the robust lottery's held-out gain survive when whole sessions are held out?

## Status at registration

UNRUN; locally frozen on 2026-12-09 by `results/freeze.json` (hashes of this file, the runner and analysis scripts, the library, the tests and the lockfiles). This is a local freeze, not a public pre-registration. Development work before the freeze used only the development slice; see `results/exposure-ledger.md`.

## Question

Khalaf et al. (ICML 2026) report that on held-out LMArena votes the robust lottery at rho 0.4 beats the maximal lottery in the worst language (Table 1: Russian 35.71 against 28.99) and that the train minus test gap shrinks as rho grows (Figure B.4). Their held-out split resamples votes before splitting, so copies of one vote, and votes from one session, appear on both sides. Does the worst-language gain hold when no vote and no session crosses the split? This is Harsh's question 1 in concrete form: is the held-out evidence reliable enough to act on for users the evaluation never saw?

## Hypothesis

If the gain comes from train and test overlap, then holding out whole sessions lowers the gain by more than 2.0 win-rate points relative to the paper's copy-level split on the same resampled data. If the gain reflects heterogeneity across languages that the robust lottery hedges, the session-holdout gain stays above 0 and within 2.0 points of the copy-level gain. Development-slice results (recorded in the ledger) point to the second outcome; the freeze tests it at full scale.

## Data

- lmarena-ai/arena-human-preference-140k, revision 6322995ab34d7c2693e3f47dd13fa5caa0789a74, seven parquet shards with the sha256 values in FEASIBILITY.md, read in shard order; column-pruned copy sha256 166828cddd1d583b634785ca4575b8caa05493b807fec0a1ba39fdce0049a68d.
- The paper's filter (`src/maxlot/data.py`): the 23 models of the released pipeline and the four most common prompt languages after dropping "und" (en, pl, ru, zh). 37,109 votes in 34,530 evaluation sessions; 4,624 votes (12.5 percent) are in the 2,045 sessions with more than one vote; 56 sessions have votes in two languages.
- Wins count only "model_a" and "model_b" outcomes; ties and both-bad votes count toward group weights, as in the released pipeline. Margins use Laplace smoothing eta = 1 in the denominator.

## Evaluation cohort

- Rule, fixed now: all 37,109 filtered votes (the paper's own cohort). Secondary replicate: the "untouched" cohort, the 29,722 votes in sessions whose sha256(evaluation_session_id) is not 0 mod 5, which no lottery has been fitted on before the freeze.
- Development slice used before the freeze: sessions whose sha256(evaluation_session_id) is 0 mod 5 (7,387 votes, 6,879 sessions), plus its half (hash 0 mod 10) for a scaling check. The development slice is part of the full cohort, which is why the untouched replicate exists.

## Methods

All lotteries come from the Theorem 6 linear program, solved with scipy HiGHS (`src/maxlot/lottery.py`), at rho in {0.0, 0.4, 1.0}. The held-out metric is the paper's: for language k, 0.5 (1 + min_j (p' M_test^(k))_j); overall uses the test side's own language weights.

Each outer resample ("world") is followed by inner 80/20 splits of that world; the lottery is fitted on the train side and scored on the test side; per world, win rates are averaged over the inner splits (`src/maxlot/experiment.py::nested_world`).

1. Primary (`primary_sessions`): 10,000 worlds (seeds 20,000,000 to 20,009,999). World: sessions resampled with replacement within strata (stratum = language of the session's lowest evaluation_order vote). On each world, 16 inner splits under each of two rules:
   - session rule: the distinct sampled sessions of each stratum are split 80/20; no session and no vote crosses;
   - copy rule: the copies of each language are shuffled and split 80/20, as in the paper; copies of one vote and votes of one session may cross.
2. Secondary, vote resample (`secondary_votes`): 2,000 worlds (seeds 30,000,000 to 30,001,999) resampling votes as the paper does, 16 inner splits under the copy rule and under a vote rule (no copy of a vote crosses).
3. Secondary, future weeks (`secondary_time`): 10,000 worlds (seeds 40,000,000 to 40,009,999). The earliest 80 percent of each language's votes (by timestamp) train and the latest 20 percent test; each world resamples calendar days with replacement inside each side.
4. Secondary, untouched cohort (`secondary_untouched`): as the primary, on the untouched cohort, 2,000 worlds (seeds 50,000,000 to 50,001,999).
5. Control reproduction (`control`): the paper's protocol with the authors' seeds: 200 held-out replications (seed 42 + 100000 b) at 11 values of rho plus Gemini 2.5 Pro, DeepSeek R1 and Llama 4 Maverick (experimental) as single models; 200 per-language resamples (seed 1 + 100000 b) for Figure 4 weights. Judged against BASELINE_FIDELITY.md.

Run command (heavy queue, about 2 to 4 GB):
`cd <workspace>/toolkit && PRT_HEAVY_GB=4 python3 -m prt heavy -- ./.venv/bin/python ./scripts/run_extension.py`

## Control

The strongest equally informed control is the paper's own split rule applied to the same resampled data: the copy rule on the same session-resampled worlds, with the same lotteries, metric and number of inner splits. The paper's exact protocol with the authors' seeds is run as well (part `control`) to anchor the levels to the published numbers.

## Primary endpoint

G = mean over the 10,000 primary worlds of [worst-language held-out win rate at rho 0.4] minus [worst-language held-out win rate at rho 0], session rule, where "worst language" is the minimum over the four per-language win rates after averaging over the 16 inner splits. Reported with the 2.5 and 97.5 percentiles over worlds as its 95 percent interval. Numerical target: the gain survives for unseen sessions if the interval's lower end is above 0.

Paired with it, D = mean over worlds of (session-rule gain minus copy-rule gain), with its 95 percent percentile interval. Decision (coded in `scripts/analyze_extension.py`): tie if the interval lies within plus or minus 2.0 points; leakage inflates the gain if the upper end is below -2.0; leakage hides part of the gain if the lower end is above +2.0; otherwise inconclusive.

## Analysis plan

- Independent unit: the evaluation session (primary, untouched replicate); the calendar day (future-weeks secondary); the vote for the paper's protocol, as the authors define it.
- Clustering: sessions are the resampling cluster in the primary; days in the time secondary. The 56 two-language sessions follow their first vote's stratum.
- Interval method: percentile interval over outer worlds. Each world mean already averages 16 inner splits, so the interval reflects sampling of sessions plus the residual split noise. The paper's std/sqrt(200) is reported for the control only, for comparison with the published values.
- Minimum detectable effect and sample size (projection from the development slice, not a measurement): on the development slice the single-split SD of the gain was about 4.5 points and the 8-split world-mean SD about 1.8, which splits into an outer variance near 1.0 and a split variance near 19 points squared. Scaling both by the cohort ratio 7,387 / 37,109 and using 16 inner splits gives a world-mean SD near 0.7, so an interval half-width near 1.3 points: the primary can exclude 0 for a gain of about 1.3 points or more, and the paired difference D (SD near 0.7) can be declared a tie at the 2.0 margin if its mean is within about 0.6 points of 0. The development-slice gains were 2.5 to 2.8 points and the paper's full-scale gain is 6.7 points.
- Discordant-pair floor: the endpoints are continuous paired contrasts, so no discordant-pair count applies. Instead, the primary needs all 10,000 worlds; any LP failure stops the run (Failure handling).
- Equivalence margin for a tie: 2.0 win-rate points on D (about 30 percent of the paper's 6.7-point gain).
- Seeds: listed under Methods; the inner-split stream of rule i in world s is numpy default_rng([s, i + 1]).
- Inconclusive: an interval that crosses the decision boundary is reported as inconclusive, never as favourable.

## Secondary measures

Descriptive, no multiplicity adjustment, no decision attached:

- Share of test rows that copy a training vote, and share that share a session with train, under the paper's protocol (control).
- Per-language and overall held-out win rates of rho 0.0, 0.4, 1.0 and Gemini 2.5 Pro under each rule; the robust lottery minus Gemini 2.5 Pro per language and overall with intervals (the "highest win rate in every subgroup" claim).
- Overall gap (test minus train) at rho 0, 0.4, 1.0 under each rule, with the train and test sides reported separately, to show how much of the gap's shrinkage comes from the train side.
- The worst-language gain under the vote resample (copy rule and vote rule), under future weeks, and on the untouched cohort.
- Control fidelity R3, R4, R5 against BASELINE_FIDELITY.md.

## Costs

Estimated about 470,000 inner splits, each three LPs of 162 variables plus scoring; about 20 to 30 minutes over 8 worker processes and under 4 GB of memory (estimate from the development slice). No model inference, no GPU, no paid service. Wall time and return codes are recorded per part in `results/extension/receipts/` and `progress.jsonl`.

## Rerun tolerance

The computation is deterministic given the seeds, the data order and the pinned scipy/HiGHS build. A clean rerun in a fresh environment must reproduce `endpoints.json` exactly; if HiGHS returns a different optimal lottery on some problem (ties between optimal lotteries), every reported mean must agree within 0.05 points and every decision label must be identical.

## Failure handling

- The runner refuses to start if any sealed file changed or if `results/extension/` exists; each part runs as a subprocess with a gzip receipt; a failing part stops the run and its receipt and partial output are kept.
- An LP failure raises; the run is then repaired only through `AMENDMENT-1.md` and a new output directory, with the failed directory kept.
- If the control misses its tolerances, the discrepancy is reported next to the extension, which is then read only relative to our own control arm.

## Validation scope

- Covered by tests: LP identities (rock-paper-scissors, Condorcet winner, rho 0 pooled value 0, rho 1 equals a direct max-min LP, monotone value in rho), the authors' split stream replayed against a pandas reference, no crossing under the grouped rules, conservation of copies, time ordering, runner guards.
- Covered by the private check: our LP against the authors' cvxpy LP on 66 development-slice problems.
- Not covered: the separately implemented validation of the endpoints, which a later stage writes blind to the results.

## Unrun

- The whole sealed run (all five parts and the analysis): the command under Methods.
- The separately implemented validation and the clean rerun (later stages).
- Table 1's exact protocol, which has no released code; R4 is checked against an inferred protocol.
- Group labels other than language, and the tie-handling issue in `cost.ipynb`, are out of scope.
