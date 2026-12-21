# Ideas

## Candidates

1. Session holdout (chosen). Redo the held-out evaluation with whole evaluation sessions held out and a session-level resample, and compare the robust lottery's worst-group gain with the same gain under the paper's copy-level split on the same resampled data. Mechanism: copies of a vote and votes from one user on both sides make the test set partly in-sample. Data in the release: `evaluation_session_id`. Cost: minutes of CPU.
2. Future-week holdout. Train on the earliest 80 percent of each language's votes and test on the latest 20 percent, with calendar days as the resampling cluster. Mechanism: the robust lottery is designed for shifts in group weights, and the language mix moves over the 14 weeks. Kept as a secondary of idea 1 because it has one split and a smaller effective sample.
3. Tie handling in the cost and reversal analysis. `cost.ipynb` counts tie and both-bad votes as wins for model_b, which affects Figure 1, Figure B.2, Figure B.3 and the Table B.2 reversal rates. A correct recount is a fix, not a research result, and it touches a figure rather than the paper's main claim; kept for the private briefing.
4. Choosing rho from data. Theorem 8 gives rho = sqrt(K/n) + sqrt(2 log(2/delta)/n); with K = 4 and n = 37,109 that is about 0.02, far below the 0.4 the paper reports. Test whether the theory's rho or a cross-validated rho does better on held-out sessions. Depends on idea 1 for a valid held-out split, so it is a follow-up.
5. Sampling intervals for the paired contrasts. Replace std/sqrt(200) with an interval that covers sampling and split noise for the contrasts the paper states in words ("highest win rate in every subgroup"). Folded into idea 1 as its analysis method.
6. Group definition stress test. Language is the only group label; regroup by time block or by prompt category (`category_tag`) and check whether the robust lottery's support is stable. Interesting, but it changes the paper's question rather than testing its evidence.
7. Smoothing and test size. The guaranteed win rate uses min over opponents of smoothed margins, so groups with few test votes are pulled toward 50 percent; on the development slice the worst language is English, not Russian as at full scale. Measure how the metric depends on test size. Kept as a reading note: it limits comparisons of levels across protocols with different test sizes, which is why the primary endpoint is a paired contrast.

## Novelty check

Searched 2026-12-09 in about 10 minutes: arXiv API queries `all:"maximal lotteries"`, `abs:"Chatbot Arena" AND abs:bootstrap`, `abs:"Bradley-Terry" AND abs:"social choice"`, `abs:"LMArena"`, `abs:arena AND abs:leaderboard AND abs:heterogeneous AND abs:preferences`; OpenAlex works citing the paper (`cites:W7131647136`, 4 results). Abstracts were read; none of these papers holds out sessions or time when testing a lottery or leaderboard on LMArena votes.

| Paper | What it does | Overlap with idea 1 |
|---|---|---|
| Haghtalab, Procaccia, Shao, Wang, Yang. Pluralistic Leaderboards. arXiv:2606.02547 | Locally stable top-k leaderboards for heterogeneous users | Same group of authors and data family; no held-out session test in the abstract |
| Ma et al. Context-dependent agent evaluation with orthogonal equilibrium learning. arXiv:2609.31897 (cites the paper) | Context-specific Nash equilibria from offline logs, correcting plug-in bias | Addresses estimation bias of equilibria, not leakage in the evaluation split |
| Maura-Rivero, Lanctot, Visin, Larson. Jackpot! Alignment as a Maximal Lottery. arXiv:2501.19266 | Maximal lotteries as an alignment target | No held-out evaluation of leaderboards |
| Lanctot, Larson, Bachrach, Marris. Evaluating Agents using Social Choice Theory. arXiv:2312.03121 | Voting-as-Evaluation across tasks | Robustness of aggregation, not held-out users |
| Oyarhoseini, Lin, Karimi. A Unified Perturbation Framework for Analyzing Leaderboard Stability and Manipulation. arXiv:2605.15761 | Drop, add and flip perturbations of Bradley-Terry leaderboards | Stability of rankings to data edits; Bradley-Terry only |
| Li, Simchi-Levi, Sun. Low Rank for Rank. arXiv:2605.29395 | Uncertainty for task-specific rankings under sparse comparisons | Uncertainty quantification, Bradley-Terry scores |
| Frick et al. Prompt-to-Leaderboard. arXiv:2502.14855 | Prompt-specific Bradley-Terry coefficients | Heterogeneity by prompt, not lotteries |
| Kargi, Salinas. Conformal Elo Estimation for LLM Evaluation. arXiv:2606.13221 | Calibrated rankings from LLM judges | Calibration of Elo, not held-out users |
| AI Alignment From Social Choice Perspectives. arXiv:2606.21550 (cites the paper) | Survey | None |
| Efficient Ensemble Selection from Binary and Pairwise Feedback. arXiv:2605.09588 (cites the paper) | Multiwinner selection of expert ensembles | None |

The fourth citing work, "Soft Condorcet Optimization for Ranking of General Agents (Extended Abstract)", IJCAI 2026, doi:10.24963/ijcai.2026/925, was checked by title only.

## Chosen hypothesis

Idea 1, with ideas 2 and 5 as a secondary and the analysis method.

- Mechanism. Under the paper's protocol, 55 percent of test rows are copies of training votes and 58.5 percent share a session with a training row. If the robust lottery's held-out worst-group gain over the maximal lottery comes from this overlap, the gain should shrink when no vote and no session crosses the split. If the gain comes from real heterogeneity across languages, it should stay.
- Design. Outer resample of whole sessions (stratified by the language of each session's first vote), then, on the same resampled data, 16 inner 80/20 splits under two rules: the paper's copy-level split, and a session split where no session crosses. Endpoint per outer resample: the inner-split mean of the worst-language held-out win rate at rho 0.4 minus that at rho 0.
- Outcomes that can be told apart:
  - Leakage explains the gain: the session-rule gain is below the copy-rule gain by more than 2.0 points (the whole 95 percent interval of the paired difference below -2.0), or its interval includes 0 while the copy-rule interval does not.
  - Gain survives for unseen sessions: the session-rule interval is above 0, and the paired difference sits inside plus or minus 2.0 points (tie) or above +2.0.
  - Anything else is inconclusive and reported as such.
- Development slice (one fifth of sessions, 150 outer resamples by 8 inner splits) gave a gain of 2.80 points under the session rule and 2.47 under the copy rule (vote resample), each with an interval from about -0.4 to about 6.5. These numbers informed the design and are recorded in `results/exposure-ledger.md`; they are not results.
