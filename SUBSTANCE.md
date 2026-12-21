# Substance

## What an expert learns

On LMArena the robust lottery's worst-language gain survives holding out whole sessions (7.3 points, 95 percent percentile interval over bootstrap worlds 2.2 to 12.3, 10,000 worlds), at matched test size splitting by session changes that gain by nothing measurable beyond splitting by vote (-0.006, -0.979 to 1.050, a tie under the locally hash-sealed 2.0-point margin, 1,000 worlds), and the shrinking Figure B.4 gap is not matched by a detectable held-out gain (from rho 0 to rho 1 the held-out overall win rate moves by -0.6, -4.6 to 3.0, under the paper's split; post-hoc re-analysis).

## Strongest objection

Three objections, and the package answers only part of each. First, sessions are not users: only 4,624 of 37,109 votes (12.5 percent) sit in sessions with more than one vote and the release has no user identifier, so the session-leakage tie (C30) says that grouping by session adds little in this release, not that returning users do not leak; the time-based arm, the closest proxy for new users, crosses 0 (8.2 points, -3.4 to 21.7), and the Search Arena runner-up was not attempted. Second, the duplicate-leakage contrast is inconclusive (0.648, -1.689 to 2.787), and its session-resampling part alone leaves a normal-approximation half-width of 2.041 points, wider than the 2.0 margin, so this release cannot settle it by more inner splits (a projection from measured variance parts); the size matching also leaves the paper's split training on 1.22 times as many distinct votes, so its sign is not read causally. Third, the Figure B.4 reading leans on held-out changes whose intervals include 0, which is no detectable gain rather than a measured absence of one, and the train side's fall is partly an identity of the paper's Definition 2 (the rho 0 train overall win rate is 50 in every world), so only the held-out side carries information.

## Auditor verdict

Accept, not thin. The sentence in What an expert learns traces to C1, C2, C14 and C15, and every number in it matches results/extension/endpoints.json. The expert gets two results the paper does not report: the gain survives a session-level hold-out under a hash-sealed protocol with a byte-for-byte clean rerun, and the gap the paper reads as reduced overfitting is mostly the train side falling. The objection above is real and the package does not hide it. The split-rule contrast stays inconclusive after the sealed amendment (0.7, -1.2 to 2.5, 2,000 worlds), and sessions are a weak stand-in for users, since only 12.5 percent of votes sit in multi-vote sessions. The train-side reading is an accounting of the gap, train minus test. It is not a causal claim, and at rho 0 the train score is 50.0 in every arm (train_overall_mean in endpoints.json) and 44.73 at rho 1.0 with sessions held out.

Re-check, 15 Dec 2026, after the site fix: accept stands. All 23 claims were traced again (0 broken pointers; 167 of 195 display values matched by script, the other 28 by hand), and the numbers in the sentence above did not change. The one change was a citation fix: C7 now also cites the second implementation's recount of 29,722 votes.

Final pass, 15 Dec 2026: accept stands. 23 of 23 claims traced again (0 broken pointers; 167 of 195 display values by script, the other 28 recomputed by hand from the endpoints files); the numbers in the sentence above are unchanged.

Fresh audit, 15 Dec 2026, on the site pass 3 build (sha256 5c8d6dda...): accept stands. 23 of 23 claims traced with a tracer written for this pass (0 broken pointers; 168 of 195 display values by script, the other 27 recomputed by hand), and the numbers in the sentence above are unchanged.

Fix round 1, writer, 15 Dec 2026: What an expert learns and Strongest objection were rewritten (C2, C14, C15, C24, C26, C30). The verdicts above refer to the earlier sentence; a fresh auditor verdict is pending.

Fresh audit, fix round 1, 16 Dec 2026, on build 0f09e221...: accept, not thin. The rewritten sentence above traces to C2, C14, C15 and C24, and its numbers (7.3, 2.2 to 12.3; -0.6, -4.6 to 3.0; +1.5, -2.4 to 5.3; train side -5.0 and -5.3) match results/extension/endpoints.json and results/posthoc-1/endpoints.json. 30 of 30 claims traced, 0 broken pointers. The objection above stands as written: the held-out intervals include 0, which is no detectable gain rather than a measured absence, and the size-matched ablation that would settle the split-rule question has 275 of 1,000 worlds and no contrast yet.

Fix round 1 restart, writer, 16 Dec 2026: What an expert learns and Strongest objection were rewritten to lead with the finished AMENDMENT-2 contrasts (C30, C31, C33, C34). The verdicts above refer to the earlier sentence; a fresh auditor verdict is pending.

Fresh audit, fix round 1 restart, 16 Dec 2026, on build 2a754bc0...: accept, not thin. The rewritten sentence above traces to C2, C30 and C14; its numbers (7.3, 2.2 to 12.3; -0.006, -0.979 to 1.050; -0.6, -4.6 to 3.0) match results/extension/endpoints.json, results/amendment-2/endpoints.json and results/posthoc-1/endpoints.json, and the AMENDMENT-2 contrasts were recomputed in this audit from the 1,000 stored worlds with the same values. 36 of 36 claims traced, 0 broken pointers. The objection above stands as written: sessions are not users, and duplicate leakage stays inconclusive.
