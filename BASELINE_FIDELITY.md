# Baseline fidelity

Sections Reported, Ours and Tolerance were written on 2026-12-09 before any lottery was fitted on this data. Verdict was filled in after the development runs.

## Reported

Targets come from the ICML 2026 camera-ready (PMLR 306:56796 to 56827) and from the saved outputs of the released notebook `lmarena/lmarena.ipynb` at commit 451dbd5.

| ID | Quantity | Reported value | Where |
|---|---|---|---|
| R1 | Filtered LMArena votes per language | English 26,172, Polish 4,842, Russian 3,530, Chinese 2,565; 37,109 total | Table B.8; notebook cell 6 output |
| R2 | Optimal LP value and lottery for a given set of group matrices | the released LP (cvxpy, solver order GUROBI, MOSEK, GLPK, ECOS) | Theorem 6; notebook cell 3 |
| R3 | Held-out overall gap, test minus train, mean plus or minus std/sqrt(200) | rho 0: -5.97 (0.33) points; rho 0.4: -3.24 (0.23); rho 1.0: -1.82 (0.20) | Figure B.4; notebook cell 14 output |
| R4 | Held-out win rate per group and overall at rho 0 (maximal lottery) and rho 0.4 | maximal lottery EN 40.78, PL 32.69, ZH 32.06, RU 28.99, overall 44.06; robust rho 0.4 EN 41.89, PL 38.01, ZH 37.09, RU 35.71, overall 44.24 | Table 1 (camera-ready only; no released code) |
| R5 | Lottery weight of Gemini 2.5 Pro, per-language bootstrap of all votes, 200 resamples | 72.97 (2.56) percent at rho 0; 51.86 (1.33) at rho 0.4; 34.60 (0.96) at rho 1.0 | Figure 4; notebook cell 15 output |
| R6 | Qualitative ordering on held-out votes | the worst-group held-out win rate rises with rho (Russian 28.99 at rho 0 to 35.71 at rho 0.4), and the train minus test gap falls with rho | Figure 3, Table 1, Figure B.4 |

## Ours

- Data: the same release (lmarena-ai/arena-human-preference-140k, revision 6322995, seven parquet shards whose sha256 match the Hugging Face LFS object ids), read in shard order, which is the order `datasets.load_dataset` returns. Same filter: 23 models, the four most common languages after dropping "und".
- Solver: scipy 1.15.3 `linprog` with HiGHS, from our own implementation of the Theorem 6 LP (`src/maxlot/lottery.py`). The authors list GUROBI and MOSEK first; neither is free. When several lotteries are optimal, HiGHS may return a different one, which can move weights while leaving the LP value unchanged.
- Resampling: our `paper_split` and `per_language_bootstrap` replay the authors' random streams (numpy default_rng, the same draw order), so seeds 42 + 100000 b and 1 + 100000 b reproduce their resamples if the row order matches.
- Development slice: sessions whose sha256(evaluation_session_id) is 0 mod 5 (7,387 votes, 6,879 sessions). Before the seal, lotteries are fitted only on this slice. R3, R4 and R5 need the full cohort, so they are computed inside the sealed run as the control arm, against the tolerances below, which are fixed now.
- R4 has no released code. Its protocol is inferred as the R3 protocol (200 replications, seed 42) read at rho 0 and 0.4.

## Tolerance

- R1: exact.
- R2: on development-slice matrices at 11 values of rho, our LP value equals the authors' LP (run privately with the free ECOS solver) within 1e-6, and the per-group win rates of the two returned lotteries agree within 1e-4 when the lotteries agree; a disagreement in weights with equal values is recorded as a tie between optimal lotteries, not as a failure.
- R3: each overall gap mean within 0.10 points of the released output.
- R4: each entry within 1.5 points (protocol inferred).
- R5: each weight mean within 1.0 point.
- R6 on the development slice (one fifth of the votes, 200 replications of the paper's protocol with seeds 9,000,000 + b): the worst-group held-out win rate at rho 0.4 is above the rho 0 value, and the overall gap at rho 1 is smaller in magnitude than at rho 0. At one fifth of the data the sizes need not match.
- If R1 or R2 fail, the extension does not proceed until the cause is found. If R3 to R5 fail in the sealed run, the discrepancy is reported next to the extension result and the extension is read only relative to our own control arm.

## Verdict

Filled 2026-12-09 after the development runs.

| ID | Result | Within tolerance | Evidence |
|---|---|---|---|
| R1 | English 26,172, Polish 4,842, Russian 3,530, Chinese 2,565; 37,109 total | yes, exact | `results/baseline/cohort-structure.json` (actual local execution) |
| R2 | 66 problems (development-slice matrices and 5 resamples, 11 values of rho each): largest value difference 5.3e-12, largest lottery L1 difference 3.6e-8, largest per-group win-rate difference 9.9e-10 | yes | `results/baseline/lp-crosscheck.json`; authors' LP run privately from the unlicensed clone |
| R6 | Development slice, paper's protocol, 200 replications (seeds 9,000,000 + b): worst-group held-out win rate 34.40 at rho 0 and 37.37 at rho 0.4; overall gap (test minus train) -9.83 at rho 0 and -2.80 at rho 1 | yes, both orderings hold | `results/dev/design-v1/summary.json`, arm `paper` |
| R3, R4, R5 | not run: they need the full cohort and are computed by the sealed runner as the control arm | pending | `scripts/run_extension.py`, part `control` |

Two observations from the development runs bear on how the full-scale numbers can be compared:

- At one fifth of the data, per-language held-out win rates are higher than the paper's (the worst language is English at 34.4, not Russian at 29.0), because the smoothed margins of small test sets sit closer to 0 and the guaranteed win rate is a minimum over opponents. Levels therefore depend on test-set size, and the extension's primary endpoint is a paired contrast computed on the same test sets.
- Under the paper's protocol 55.1 percent of test rows are copies of a training vote (development slice, 200 replications), as predicted from 1 - exp(-0.8).

Decision: R1 and R2 pass, so the extension proceeds. R3 to R5 are judged against the tolerances above when the sealed run finishes.

## Sealed-run results (appended 2026-12-09, after the run)

Source: `results/extension/endpoints.json` (`fidelity` and `control`), part `control` of the sealed run started 2026-12-09T13:33:22+0530 (actual local execution, exit code 0). The pending row above is kept as written; this section replaces it as the verdict for R3 to R5.

| ID | Ours | Reported | Within tolerance |
|---|---|---|---|
| R3 | overall gap -5.972 at rho 0, -3.236 at rho 0.4, -1.818 at rho 1.0 (200 replications, seed 42 + 100000 b) | -5.97, -3.24, -1.82 | yes, all three within 0.10 (largest difference 0.004) |
| R4 | rho 0: EN 40.563, PL 32.954, ZH 32.027, RU 29.406, overall 44.028; rho 0.4: EN 42.028, PL 38.084, ZH 37.674, RU 35.679, overall 44.477 | rho 0: 40.78, 32.69, 32.06, 28.99, 44.06; rho 0.4: 41.89, 38.01, 37.09, 35.71, 44.24 | yes, all ten within 1.5 (largest difference 0.584, ZH at rho 0.4); protocol inferred |
| R5 | Gemini 2.5 Pro weight 72.966 at rho 0, 51.859 at rho 0.4, 34.601 at rho 1.0 (200 per-language resamples, seed 1 + 100000 b) | 72.97, 51.86, 34.60 | yes, all three within 1.0 (largest difference 0.004) |

Under the paper's protocol on the full cohort, 55.06 percent of test rows copy a training vote and 58.60 percent share a session with a training vote (means over 200 replications).

Decision: R1 to R6 all pass. The extension is read against both the paper's numbers and our own control arm.

## Post-hoc row (appended 2026-12-15, panel ruling 1)

Post-hoc re-analysis, no tolerance set in advance and none retrofitted. Source: the R4 values above (`results/extension/endpoints.json#/fidelity/R4`).

| ID | Ours | Reported | Difference |
|---|---|---|---|
| R4-gain | worst-language gain, rho 0.4 minus rho 0: 35.679 - 29.406 = 6.273 (Russian is the worst language at both rho) | 35.71 - 28.99 = 6.72 (Russian at both) | -0.447 |

This is the contrast the extension builds on. The tolerances above cover levels only, so this row carries no verdict; it is read beside the extension, whose gains are paired contrasts on our own control and session arms.
