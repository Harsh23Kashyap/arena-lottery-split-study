# Gap

Paper: Khalaf, Wang, Halpern, Shapira, Calmon, Procaccia, "Robust AI Evaluation through Maximal Lotteries", ICML 2026 (PMLR 306:56796 to 56827).

## Demonstrated

- Method. Votes become per-group majority-margin matrices. A maximal lottery is the maximin mixed strategy of the pooled matrix; a robust lottery maximises the worst case over group mixtures inside a total-variation ball of radius rho around the observed group weights (Definition 11). Theorem 6 turns this into one linear program; rho = 0 is the maximal lottery and rho = 1 is max-min over groups.
- Theory (Theorems 1 to 8): robust Condorcet consistency, robust dominance, weak-clone invariance, a sparse near-optimal lottery, and a regret bound when rho is set from the sample size. Theorem 8 assumes the group labels of the n votes are drawn i.i.d.; it says nothing about dependence between votes.
- Evidence on LMArena (lmarena-ai/arena-human-preference-140k, 37,109 votes on 23 models in English, Polish, Russian and Chinese, prompt language as the only group label):
  - Table 1 (camera-ready): on held-out votes the robust lottery at rho 0.4 has the highest win rate in every language and overall (overall 44.24 against 44.22 for Gemini 2.5 Pro and 44.06 for the maximal lottery). The worst language, Russian, goes from 28.99 under the maximal lottery to 35.71.
  - Figure B.4: the train minus test gap of the overall win rate falls from about 6 points at rho 0 to about 2 points at rho 1.
  - Figure 4: lottery weights over 200 bootstrap resamples; Gemini 2.5 Pro holds 72.97 percent of the maximal lottery.
- The held-out protocol (released `lmarena.ipynb`): each of 200 replications resamples all 37,109 votes with replacement, then splits each language 80/20. Reported plus-or-minus values are the standard deviation over the 200 replications divided by the square root of 200.

## Reproducible here

- Data, filter and counts: the release is public under CC-BY-4.0 and the filter reproduces the paper's counts exactly (26,172, 4,842, 3,530, 2,565; 37,109 total; `results/baseline/cohort-structure.json`).
- The LP: our HiGHS implementation of Theorem 6 matches the authors' LP (run privately with ECOS) to 5.3e-12 in value across 66 problems (`results/baseline/lp-crosscheck.json`).
- The resampling: our `paper_split` replays the authors' random stream, so with their seeds and the release's row order the 200 held-out replications and the 200 Figure 4 resamples can be rebuilt exactly. Every experiment is a few thousand linear programs of 162 variables, which run in seconds on a laptop CPU; nothing needs to be scaled down.
- Not reproducible as released: Table 1 has no code in the repository (latest commit 29 Jan 2026, camera-ready 29 Sep 2026), so its protocol is inferred.

## Weakness

- The held-out split is not held out at the level of votes. Resampling before splitting puts copies of one vote on both sides: on the development slice, 55.1 percent of test rows are copies of a vote that is also in train (200 replications), which matches 1 - exp(-0.8) = 0.551. 58.5 percent of test rows share an evaluation session with a training row.
- Users are not held out either. The release has `evaluation_session_id`; 4,624 of the 37,109 votes (12.5 percent) sit in the 2,045 sessions with two to nine votes. A vote-level split places votes from one session on both sides.
- Future votes are not held out. The split ignores time, while the language mix moves week to week (the paper's Figure B.1).
- The reported uncertainty is Monte Carlo error. The plus-or-minus values are std/sqrt(200), which shrinks with more replications and is not a sampling interval for a held-out claim. On the development slice the paired worst-group gain of rho 0.4 over rho 0 has a replication standard deviation of 4.2 points under the paper's protocol. The overall margin over Gemini 2.5 Pro in Table 1 (0.02 points) is far inside that.
- So the paper's evidence that robust lotteries generalise (the worst-group gain and the shrinking gap) has not been tested against votes, users or weeks the lottery never saw.

## Prior work

- The paper itself reports bootstrap standard errors and one held-out protocol; it does not hold out sessions or time and does not report sampling intervals for paired contrasts.
- The four works that cite it in OpenAlex (checked 2026-12-09) and the closest related papers (IDEAS.md, Novelty check) do not re-test its held-out claims at the session or time level. Grouped holdout for dependent data is standard practice in other fields, so the contribution here is the measurement on this paper's evaluation, not a new method.

## Outcomes

- Useful: a full-scale, sealed estimate, with a 95 percent interval, of the robust lottery's worst-group held-out gain when whole sessions are held out, next to the same quantity under the paper's protocol, plus the same for future weeks. Either direction is useful: a gain that survives strengthens the paper's claim for unseen users; a gain that shrinks shows how much of it was in-sample.
- Tie: the session-holdout gain and the paper-protocol gain differ by less than the equivalence margin (2.0 points) with the whole interval inside it. That supports the paper's claim and means the leakage does not matter for this conclusion.
- Failure: the control does not reproduce the released numbers within the stated tolerances, or the interval is too wide to tell a tie from a difference. Both are reported as such, not as findings.
