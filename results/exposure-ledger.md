# Exposure ledger

What any agent saw of the evaluation cohort (all 37,109 filtered votes) before the seal. The development slice is the sessions whose sha256(evaluation_session_id) is 0 mod 5.

| When (2026-12-09) | What was computed | Rows touched | Outcomes seen |
|---|---|---|---|
| Reading stage | Released notebook outputs (authors' full-data numbers: counts, Figure 4 weights, Figure B.4 gaps) | none locally | the authors' published and saved numbers only |
| Stage 5, prepare_data.py | Row counts per language, session sizes, languages per session, timestamps, dev-slice size | all 37,109 | none (the winner column was not read) |
| Stage 6, private crosscheck | LP values and lotteries on development-slice matrices (authors' LP vs ours) | dev slice (7,387) | lottery values on dev only |
| Stage 6 and 7, dev_run.py design-v1 | Four protocols (paper, vote, session, time; first design with resampling inside each side), 200 replications, seeds 9,000,000 + b | dev slice | held-out win rates on dev; showed the double-resampling noise confound that led to design-v2 |
| Stage 7, dev_run.py design-v2 and scaling-half | Five protocols, 400 replications, on dev and on dev-half (sessions with hash 0 mod 10, 3,733 votes) | dev slice | held-out win rates on dev; single-split SD of the worst-group gain about 4.2 to 5.0 points |
| Stage 7, dev_nested.py | Nested design (150 outer by 8 inner) on dev-half and dev | dev slice | worst-group gain 2.47 (paper-style) and 2.80 (session) on dev; outer SD about 1.8 |
| Stage 7, runner smoke test | `run_extension` parts and `analyze_extension` on dev, 3 seeds per part, temporary directory, deleted | dev slice | only that the code runs |

Not seen before the seal: any lottery fit, win rate or weight on the full cohort or on the untouched four fifths of sessions. Design choices made after seeing dev outcomes: nested outer by inner design, 16 inner splits, the 2.0 point equivalence margin, and the worst-language contrast as the primary endpoint.
