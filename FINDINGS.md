# Findings

Paper: Khalaf, Wang, Halpern, Shapira, Calmon and Procaccia, "Robust AI Evaluation through Maximal Lotteries", ICML 2026 (PMLR 306:56796 to 56827; arXiv:2602.21297). Data: lmarena-ai/arena-human-preference-140k at revision 6322995, filtered as in the released code to 37,109 votes in 34,530 evaluation sessions (English 26,172, Polish 4,842, Russian 3,530, Chinese 2,565). All numbers are win-rate points on held-out votes unless stated otherwise. Every interval is a 95 percent percentile interval over bootstrap worlds.

Where the numbers come from. The primary run's numbers are in `results/extension/endpoints.json` (actual local execution under the locally hash-sealed PROTOCOL.md, exit code 0). A second implementation recomputed its endpoints from the stored per-world results (42 of 42 checks, 9 of 9 planted corruptions rejected); it did not re-split votes or recompute held-out win rates from votes for that run. A clean rerun in a fresh environment reproduced the six per-world result files byte for byte and all 791 fields of endpoints.json exactly. AMENDMENT-1 numbers are in `results/amendment-1/endpoints.json`, with their own second implementation and clean rerun. AMENDMENT-2 numbers are in `results/amendment-2/endpoints.json`, with a second implementation (`results/amendment-2-validation.json`), an experiment-level check of 100 worlds against the raw votes (`results/amendment-2-experiment-validation.json`) and a clean rerun of 50 of its 1,000 worlds (`results/amendment-2-rerun.json` and its addendum). Numbers marked post-hoc come from `results/posthoc-1/endpoints.json`, a re-analysis of the stored per-world data with no lottery fitted; a second implementation matched 84 of 84 of its numeric fields and rejected 10 of 10 planted corruptions, and a clean rerun in a fresh environment reproduced its endpoints.json byte for byte.

## Primary result: the worst-language gain holds for unseen sessions

The paper's held-out split resamples votes with replacement and then splits them 80/20, so copies of one vote, and votes from one session, can sit in both train and test. Under that protocol on the full cohort, 55.06 percent of test rows copy a training vote and 58.60 percent share a session with a training vote (means over 200 replications).

We held out whole sessions instead. Across 10,000 session-resampled worlds, each averaged over 16 inner 80/20 splits in which no session and no vote crosses the split, the robust lottery at rho 0.4 raises the worst-language held-out win rate over the maximal lottery (rho 0) by G = 7.328 points (2.186 to 12.309). The gain is positive in 9,982 of 10,000 worlds (99.82 percent). The locally hash-sealed rule was "the gain survives for unseen sessions if the lower end is above 0", so the label is: survives.

Post-hoc, what that interval is made of. On the first 2,000 primary worlds, which AMENDMENT-1 reran with 192 inner splits, the covariance of the 16-split and 192-split gains puts 66.1 percent of G's world-level variance in session resampling (outer SD 2.127 points) and 33.9 percent in inner-split noise; the two 96-split halves give 65.4 percent. A normal-approximation interval with the inner noise removed would be about 8.339 points wide, against 10.123 for the sealed interval. The label does not depend on this: the sealed lower end, 2.186, already includes the noise.

The secondary arms, each with its own interval:

- Votes resampled as in the paper but with no copy of a vote crossing the split (2,000 worlds): 7.317 (2.321 to 12.308).
- The 29,722 votes in sessions no lottery was fitted on before the seal (2,000 worlds): 8.029 (3.261 to 12.497). This cohort is smaller than the full 37,109 votes, so its test sides are smaller, and the held-out metric depends on test size; read the level beside 7.328 with that in mind.
- Train on each language's earliest 80 percent of votes by timestamp, test on the latest 20 percent, resampling calendar days (10,000 worlds): 8.246 (-3.405 to 21.650), positive in 90.37 percent of worlds. This interval crosses 0, so the future-weeks arm is inconclusive.

## Control beside it

The control is the paper's own split rule (copies shuffled and split 80/20) applied to the same 10,000 worlds, with the same lotteries, metric and 16 inner splits. Its gain is 6.581 (1.199 to 11.754), positive in 99.52 percent of worlds.

The control reproduction of the paper's exact protocol with the authors' resampling streams matches the published numbers:

- Overall gap, test minus train (Figure B.4, 200 replications): -5.972 at rho 0, -3.236 at rho 0.4, -1.818 at rho 1.0, against reported -5.97, -3.24 and -1.82. These match the displayed two-decimal values within rounding.
- Gemini 2.5 Pro lottery weight (Figure 4, 200 per-language resamples): 72.966 percent at rho 0, 51.859 at rho 0.4, 34.601 at rho 1.0, against reported 72.97, 51.86 and 34.60, again within rounding.
- Table 1 at rho 0.4, whose protocol has no released code and was inferred: English 42.028, Polish 38.084, Chinese 37.674, Russian 35.679, overall 44.477, against reported 41.89, 38.01, 37.09, 35.71 and 44.24. All ten Table 1 entries are within the 1.5-point tolerance set before any full-cohort lottery fit; the largest difference is 0.584 (Chinese at rho 0.4).
- Post-hoc fidelity row, with no tolerance set in advance and none added now: the control's worst-language gain at rho 0.4 (Russian at both rho) is 35.679 minus 29.406 = 6.273 points, against the paper's 35.71 minus 28.99 = 6.72, a difference of -0.447. This is the quantity the extension builds on (BASELINE_FIDELITY.md, row R4-gain).

The solver differs from the authors' (scipy HiGHS against cvxpy with GUROBI or MOSEK first). On 66 development-slice problems our LP value matched the authors' LP, run with the free ECOS solver, within 5.3e-12.

## New result: duplicate leakage and session leakage at matched test size (AMENDMENT-2)

The sealed leakage contrast D (session rule minus copy rule, under What failed below) compares two split rules that also differ in test size, so it cannot say which kind of leakage, if any, moves the gain. AMENDMENT-2.md was locally hash-sealed on 15 Dec before any of its worlds ran (`results/freeze-amendment-2.json`). On the first 1,000 primary worlds (seeds 20,000,000 to 20,000,999) it runs three arms on each of 384 inner splits per world: the paper's row-copy split; a vote-ID split that sends whole votes, with all their copies, to one side; and a session-ID split that sends whole sessions. All three test sides hold the same number of distinct votes per language (English 4,744.3 per split). The vote-ID arm matches exactly; the session-ID arm missed by at most 18 votes. The amendment names two contrasts as its lead results whatever they show, each judged against the sealed plus or minus 2.0-point margin.

- Session leakage, C_sess = session-ID gain minus vote-ID gain: -0.006 points (-0.979 to 1.050, 1,000 worlds), positive in 49.1 percent of worlds. The interval lies inside plus or minus 2.0, so the sealed label is a tie. At this data size, holding out whole sessions changes the worst-language gain by nothing measurable beyond holding out whole votes. This fits the cohort: only 12.5 percent of votes sit in sessions with more than one vote.
- Duplicate leakage, C_dup = vote-ID gain minus row-copy gain: 0.648 points (-1.689 to 2.787, 1,000 worlds), positive in 71.6 percent of worlds. The interval crosses +2.0, so the sealed label is inconclusive.

Why C_dup stays inconclusive. The two 192-split halves of each world give its variance parts: inner-split noise is 16.6 percent of C_dup's world-level variance (1.300), and the session-resampling part alone (covariance 1.085) gives a normal-approximation half-width of 2.041 points. That is wider than the 2.0-point margin, so on this projection no number of inner splits could bring C_dup inside plus or minus 2.0 at this data size; a tie would need more sessions. This is a projection from the measured variance parts, not a run. For C_sess the inner share is 97.1 percent and the session part is near 0 (covariance 0.007, half-width floor 0.167).

Descriptive, no decision rule: the worst-language gain is 6.615 (1.797 to 10.848) in the row-copy arm, 7.263 (3.551 to 10.677) in the vote-ID arm and 7.257 (3.631 to 10.525) in the session-ID arm, positive in 999, 1,000 and 1,000 of 1,000 worlds. Session-ID minus row-copy is 0.642 (-1.705 to 2.805), close to AMENDMENT-1's D_amended of 0.743 (-1.205 to 2.453) on overlapping worlds. The sealed G, D and D_amended keep their values and labels.

One difference in setup the matching does not remove. Matching the test sides on distinct votes leaves the row-copy split training on 1.22 times as many distinct votes as the other two arms in every language (English 14,410.8 against 11,798.5 per split), because it spreads copies over both sides. So C_dup mixes copies crossing the split with a smaller training side in the vote-ID arm, and its sign is not read causally. The vote-ID and session-ID training sides agree within 2 votes per language, so C_sess compares like with like on both sides.

Run, validation and rerun. The run went through the heavy queue in two attempts (`results/amendment-2-run.json`): the first was stopped after 275 of 1,000 worlds when the work was paused; the resume ran the other 725 worlds (2,512 s) after about 13 hours in the queue waiting for memory admission, with all 15 kept files unchanged, and ended with exit code 0. The runner logged the resume as "attempt 1" again, because it numbers attempts by counting receipts and the first attempt left none; the run record says so. A second implementation that imports nothing from the producer recomputed both contrasts, their intervals and labels and 122 descriptive values from the 40 world chunks, found 0 problems and rejected 9 of 9 planted corruptions (`results/amendment-2-validation.json`). On the 100 audited worlds it also rebuilt the cohort from the raw votes and found every world a resample of whole sessions, 0 shared sessions and 0 shared votes between train and test in the session-ID arm, 0 shared votes in the vote-ID arm (in the first world the row-copy split shared 3,843 sessions and 3,677 votes, the vote-ID split 621 sessions), 600 digests of the session IDs on each side recomputed (3 arms, both sides, 100 worlds), and 600 held-out win-rate vectors of the stored lotteries recomputed from the raw votes within 1e-9; it rejected 8 of 8 planted corruptions there (`results/amendment-2-experiment-validation.json`). A clean rerun from a fresh venv, outside environment/ and deleted after, rebuilt slim.parquet from the raw shards (same sha256), passed 26 tests, reran the first 50 of 1,000 worlds with byte-identical world chunks and audit payloads (the two gzip containers differ only in the write time stored in their headers), and reproduced endpoints.json byte for byte from the original chunks. Worlds 50 to 999 were not rerun, to fit the time box.

## The Figure B.4 gap, split into its train and held-out sides (post-hoc, the second headline)

The paper's Figure B.4 caption reads the shrinking train-test gap as robustness that "regularizes the learned mixture". We split the gap's change from rho 0 to rho 1 into its two sides, paired within each of the 10,000 primary worlds.

| Split rule | Gap change | Train overall change | Held-out overall change |
|---|---|---|---|
| Paper's split (copies) | 4.474 (1.091 to 7.817) | -5.028 (-7.005 to -3.317) | -0.554 (-4.589 to 2.969) |
| Sessions held out | 6.756 (3.241 to 10.482) | -5.275 (-7.019 to -3.792) | +1.481 (-2.435 to 5.288) |

- The gap shrinks under both rules, and both intervals exclude 0 (positive in 99.47 and 99.99 percent of worlds).
- The held-out side's change includes 0 under both rules: positive in 40.52 percent of worlds under the paper's split and 78.75 percent with sessions held out. These data do not show the robust lottery winning more held-out votes overall at rho 1 than at rho 0.
- The train side falls under both rules, and part of that is mechanical. At rho 0 the maximal lottery's train overall win rate is 50 in every world (largest deviation 7e-15), an identity of the paper's Definition 2, and no lottery has a higher worst-case win rate on the train votes. So the train side cannot rise as rho grows, and the size of its fall is not evidence of reduced overfitting on its own.
- In 98.92 percent of worlds under the paper's split, and 95.38 percent with sessions held out, the train side moves more than the held-out side.

Read with the intervals, the shrinking gap in this setup is a train score falling toward a held-out score that does not move by a detectable amount. The paper's figure is reproduced; the difference is in reading the gap's two sides separately, with intervals.

Also post-hoc: at rho 0 the held-out gap is 3.826 points more negative with sessions held out than under the paper's split on the same worlds (-7.747 to -0.096, session minus copy, positive in 2.19 percent of worlds); at rho 1 the held-out overall difference is -1.791 (-3.884 to 0.251). This is a protocol difference, not a leakage estimate. Replaying the primary's own split streams on its first 500 worlds (actual local execution; not covered by the second implementation) shows that at the same number of test rows, the paper's split puts 1.43 times as many distinct votes on the test side as the session rule in every language (English 4,743.7 against 3,309.3 per split) and 1.49 to 1.51 times as many sessions. The held-out metric takes a smoothed minimum over 23 opponents, so it moves with test size. AMENDMENT-2 above removes this test-size difference.

## What failed

The paired leakage contrast is inconclusive. D, the session-rule gain minus the copy-rule gain in the same world, is 0.746 points (-3.631 to 4.860, 10,000 worlds). The locally hash-sealed tie margin was plus or minus 2.0 points; the interval crosses it on both sides, so the data neither show that the split rule leaves the gain unchanged nor that it changes it. The protocol projected a world-level SD near 0.7 for D from the development slice; the observed SD is 2.168, about three times larger, and the sample size was planned from that projection.

Post-hoc, D is also a protocol difference rather than a pure leakage contrast: its two arms differ in distinct test votes by a factor of 1.43 at equal test rows (see above). AMENDMENT-2 above was sealed to separate the two kinds of leakage at matched test size. Its session part is a tie; its duplicate part is inconclusive too, for the reason given there.

The AMENDMENT-2 duplicate-leakage contrast C_dup is the second inconclusive result: 0.648 (-1.689 to 2.787) against the same 2.0-point margin.

## Amendment 1: the leakage contrast with 192 inner splits

AMENDMENT-1.md was locally hash-sealed on 14 Dec (`results/freeze-amendment-1.json`) after the run above, its second implementation and its clean rerun. It reruns the first 2,000 primary worlds (the same outer draws, seeds 20,000,000 to 20,001,999) with 192 inner splits per rule on new inner streams, 12 times the primary's 16. It ran once through the heavy queue, exit 0 (2,230 s). Its second implementation (`validate/validate_amendment.py`, no producer imports) recomputed every AMENDMENT-1 endpoint from the stored per-world results and rejected 9 of 9 planted corruptions (`results/amendment-1-validation.json`). A clean rerun from a fresh venv, with slim.parquet rebuilt from the raw shards, reproduced `amended_sessions.jsonl` byte for byte and `endpoints.json` exactly (`results/amendment-1-rerun.json`, matched).

- D_amended is 0.743 points (-1.205 to 2.453, 2,000 worlds). The lower end is above -2.0, so the paper's copy-level split does not inflate the worst-language gain by the 2.0-point margin; the upper end is above 2.0, so the sealed rule still labels D inconclusive.
- Variance parts, from the covariance of the 16-split and 192-split D on the same worlds: the outer variance is 0.423 (SD 0.651), 9.1 percent of the sealed run's world variance for D (4.650); the other 91 percent was inner-split noise. The covariance of the two 96-split halves gives 0.462, close to it. The interval narrowed from 8.5 points wide (sealed run, 10,000 worlds) to 3.7.
- At that outer SD a normal-approximation floor of 1.275 on the half-width remains; with the mean at 0.743 the upper end would sit near 2.018, just past the margin, so on that projection more inner splits alone would not bring the interval inside plus or minus 2.0 at this data size. This is a projection from the measured parts, not a run.
- The gain itself in the amended worlds is 7.304 (2.803 to 11.022), positive in 2,000 of 2,000 worlds; the copy rule gives 6.561 (1.694 to 11.112). Descriptive only: the sealed primary G stands as reported.

The PROTOCOL.md projection of an SD near 0.7 for D was close for the outer part (0.651); it missed how much split noise 16 inner splits leave.

## The Table 1 caption, descriptive

On the claim that the robust lottery "attains the highest win rate in every subgroup and the best overall performance on held-out votes" (Table 1 caption), the session rule gives rho 0.4 minus Gemini 2.5 Pro of 9.626 (4.421 to 15.063) in Polish, 11.700 (6.353 to 16.849) in Russian and 11.316 (6.010 to 16.605) in Chinese, all above 0. English, 3.853 (-0.814 to 8.846), and overall, 1.591 (-1.886 to 5.425), cross 0. Under the copy rule the overall difference is 0.032 (-2.965 to 3.688). The paper's own Table 1 overall margin is 0.02 points. The data support the per-language advantage in three of four languages and leave English and overall unresolved. No decision rule is attached to these comparisons.

## Errata for sealed and earlier sentences

Sealed files are not edited; these lines correct them.

- PROTOCOL.md line 19 says "Margins use Laplace smoothing eta = 1 in the denominator." The computation, as in the released pipeline, adds 2 to the denominator, w_ij + w_ji + 2 (add-one smoothing, alpha = 1); the experiment-level check matched the stored win rates only with that denominator. The wording was loose; the computation is unchanged.
- GAP.md (Outcomes) says a surviving gain "strengthens the paper's claim for unseen users". The study holds out sessions, not users; read "unseen sessions".
- AMENDMENT-2.md says its 384 inner splits were "chosen so that inner noise is the minor share", on the assumption that the new contrasts have D's outer variance. That held for C_dup (16.6 percent) but not for C_sess (97.1 percent), whose session-resampling part is near 0; the C_sess interval (-0.979 to 1.050) is inside the margin regardless, so its label does not depend on this.
- AMENDMENT-2.md says the clean rerun "must reproduce the chunk files byte for byte". The world chunks did; the audit chunks are gzip files whose headers store the write time, so their containers differ in bytes 4 to 6 while their payloads are byte for byte identical (`results/amendment-2-rerun-addendum.json`). The first rerun record, which compared the containers and reads matched false, is kept unedited. The rerun covered 50 of the 1,000 worlds.
- The 15 Dec fix-round version of this file said AMENDMENT-2 had no result and the post-hoc re-analysis had no clean rerun. Both now exist; the numbers above replace that section.
- The 14 Dec version of this file and of CLAIMS.md said "pre-registered" (read: locally hash-sealed; PROTOCOL.md itself says it is a local freeze, not a public pre-registration), said every number "was recomputed by a separately implemented validator" (that second implementation recomputed endpoints from stored per-world results, not splits or win rates from votes), said the rerun reproduced "all six result files byte for byte" (the six per-world JSONL files matched by sha256; endpoints.json matched field by field), said the paper's split "may understate the gain by up to about 2.5 points" (an interval endpoint read as an estimate; withdrawn), and said the gap "mostly measures how far the train score drops" (replaced by the intervals above). It also gave the copy-rule held-out change as -0.553 and the gap change as 4.475, differences of rounded means; the paired values are -0.554 and 4.474.

## Limits

- One dataset, one grouping (prompt language), three values of rho in the extension (0, 0.4, 1.0) and two in AMENDMENT-2 (0, 0.4). The paper's other datasets (HUMAINE, Search Arena, Open LLM) were not run.
- Sessions are a weak unit for unseen users: 4,624 of 37,109 votes (12.5 percent) sit in the 2,045 sessions with more than one vote, and the release has no user identifier. Holding out sessions removes within-session overlap but cannot hold out a returning user. The C_sess tie is a statement about sessions in this release, not about users.
- Held-out levels depend on test-set size, because margins are Laplace-smoothed and the metric takes a minimum over 23 opponents. Comparisons across rules are paired contrasts on the same worlds. D and the rho 0 session-minus-copy gap compare rules with different distinct test votes and are protocol differences; AMENDMENT-2 matches test sides but not the row-copy training side (1.22 times as many distinct votes).
- AMENDMENT-2 covers the first 1,000 of the 10,000 primary worlds, and its clean rerun covered 50 of those 1,000.
- Table 1's protocol was inferred, since the camera-ready code for it is not in the released repository at commit 451dbd5.
- For the primary run, split membership inside each world is not stored, so its no-crossing property rests on the producer's unit tests and on the split-size replay; the experiment-level check of train-test disjointness and of held-out win rates from raw votes covers the 100 audited AMENDMENT-2 worlds, not the primary run's splits.
- The post-hoc re-analysis was chosen after the panel review, so it carries no sealed decision rule.
- The released code has no licence. It was read and its LP was run privately for the cross-check; nothing from it is copied into this package.

## Unrun

- AMENDMENT-2 worlds 50 to 999 in a clean rerun (about 70 minutes at 6 workers): restage the fresh copy as in `results/amendment-2-rerun/run_clean.sh` with `subset_driver.py 1000`, then from the toolkit folder `PRT_HEAVY_GB=3 python3 -m prt heavy -- <package>/results/amendment-2-rerun/run_clean.sh`, writing to a new record name because `results/amendment-2-rerun.json` exists.
- The Search Arena runner-up (lmarena-ai/search-arena-24k, which lists a judge hash column that could allow a user-level holdout): not attempted; whether it downloads with no login or token was not checked.
- A tie for duplicate leakage would need more sessions than this release has, not more inner splits (the C_dup projection above); narrowing D past the 2.0-point margin likewise (AMENDMENT-1).
- Other groupings and the other three datasets in the paper.
- The tie-handling question in the released `cost.ipynb` (ties and both-bad votes counted as wins for model_b), noted while reading and out of scope here.
