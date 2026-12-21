# Maximal lotteries on Arena votes with whole sessions held out

An independent reproduction and extension of "Robust AI Evaluation through Maximal Lotteries" (Khalaf, Wang, Halpern, Shapira, Calmon and Procaccia, ICML 2026, PMLR 306:56796 to 56827, arXiv:2602.21297), run on the released LMArena votes, with a small website that lets a reader compare the two split rules world by world.

## Question

The paper tests robust lotteries on held-out votes by resampling votes with replacement and then splitting them 80/20. Copies of one vote, and votes from one session, can then sit in both train and test. Does the robust lottery's gain in the worst-off language survive when whole sessions are held out instead?

## Finding

- Under the paper's split, 55.06 percent of test rows copy a training vote and 58.60 percent share a session with one (200 replications, 37,109 votes).
- With whole sessions held out, the robust lottery at rho 0.4 raises the worst-language held-out win rate over the maximal lottery (rho 0) by 7.328 points, 95 percent interval 2.186 to 12.309, positive in 9,982 of 10,000 session-resampled worlds. The locally hash-sealed decision rule labels this "survives".
- Control: the paper's own split on the same 10,000 worlds gives 6.581 (1.199 to 11.754).
- The paired difference between the two rules was inconclusive, which is the result that failed its target, 0.746 (-3.631 to 4.860), against a locally hash-sealed 2.0-point margin, because its spread was about three times the projection. A sealed amendment with 192 inner splits on 2,000 of the same worlds narrowed it to 0.743 (-1.205 to 2.453): the paper's split does not inflate the gain by 2.0 points, but the upper end crosses the margin, so the label stays inconclusive.
- A size-matched three-arm ablation, locally hash-sealed as AMENDMENT-2 before it ran (1,000 worlds, 384 inner splits per arm, test sides targeting the same distinct-vote counts; the vote-ID arm matches exactly and the session-ID arm misses by at most 18 votes): holding out whole sessions instead of whole votes changes the worst-language gain by -0.006 points (-0.979 to 1.050), inside the 2.0-point margin. That is a tie: splitting by session changes nothing measurable beyond splitting by vote. Holding out whole votes instead of the paper's row copies changes it by 0.648 (-1.689 to 2.787), inconclusive; with inner-split noise removed the projected half-width would still be 2.041, above the margin. The gain is 6.615, 7.263 and 7.257 points in the row-copy, vote-ID and session-ID arms. The row-copy arm trains on 1.22 times as many distinct votes, so the duplicate contrast is not read causally.
- Post-hoc re-analysis of the stored worlds, no lottery fitted: from rho 0 to rho 1 the train minus test gap shrinks 4.474 points (1.091 to 7.817) under the paper's split and 6.756 (3.241 to 10.482) with sessions held out, while the held-out overall change includes 0 under both rules, -0.554 (-4.589 to 2.969) and +1.481 (-2.435 to 5.288). Part of the train side's fall is mechanical: at rho 0 the train overall win rate is 50 in every world, an identity of the paper's Definition 2.

FINDINGS.md has every number with its source; CLAIMS.md and claims.json map each display value to a JSON pointer.

## What was reproduced, extended and built

- Reproduced (control arm, actual local execution): the filtered vote counts exactly (37,109 votes; English 26,172, Polish 4,842, Russian 3,530, Chinese 2,565, in 34,530 sessions); the Figure B.4 gaps (-5.972, -3.236, -1.818 against -5.97, -3.24, -1.82) and Gemini 2.5 Pro's lottery weight (72.966 against 72.97 percent at rho 0), both matching the displayed two-decimal values within rounding; Table 1 at rho 0.4 within 0.584 points, with its protocol inferred because its code is not released.
- Extended and measured: a session holdout, a vote rule with no copy crossing, a future-weeks split by timestamp, and a cohort of sessions never fitted on before the seal, each with percentile intervals over bootstrap worlds; a post-hoc paired split of the Figure B.4 gap into its train and held-out sides.
- Built: the lottery LP from the paper's Theorem 6 (scipy HiGHS), written fresh; second implementations that recompute the endpoints from the stored per-world results and, for 100 audited AMENDMENT-2 worlds, the splits and held-out win rates from the raw votes, and for all 1,000 AMENDMENT-2 worlds its two contrasts from the world chunks; a website with an explorer of saved worlds, an export of each world record and a checker for that export.

## Historical full-run commands

The commands below describe the original study. A strict original freeze check needs the original sealed protocol texts. This public copy redacts three command paths and therefore does not satisfy those original text hashes; see SEALED_TEXT_PROVENANCE.json. The public saved-output check and website build below run without those original texts.

## How the original study ran

Paths are relative to this folder.

1. Environment: `cd environment && UV_PROJECT_ENVIRONMENT=../.venv uv sync --frozen` (Python 3.12). environment/README.md lists the dataset download and its sha256 values.
2. Data: `.venv/bin/python scripts/prepare_data.py`.
3. Tests, after preparing the pinned vote cache: `PYTHONPATH=vendor .venv/bin/python -B -m pytest -q -p no:cacheprovider tests` (26 tests). Without `slim.parquet`, six development-slice fixtures cannot run. For the 15 toy-input solver, split-rule and runner checks, use `PYTHONPATH=vendor .venv/bin/python -B -m pytest -q -p no:cacheprovider tests/test_lottery.py tests/test_protocols.py tests/test_runner.py`. This smaller check does not validate the raw-vote cohort or replace the full suite.
4. Main run (about 35 minutes on 14 cores): `.venv/bin/python scripts/run_extension.py`. It checks the seal in `results/freeze.json` and refuses to overwrite `results/extension/`.
5. Amendment runs: `.venv/bin/python scripts/run_amendment.py` (AMENDMENT-1, about 37 minutes); `.venv/bin/python scripts/run_amendment2.py` (AMENDMENT-2, resumable with `--resume`); post-hoc re-analysis: `.venv/bin/python scripts/posthoc_ruling1.py` (under a minute, no lottery fitted).
6. Validators: `.venv/bin/python validate/validate_extension.py`, `validate/validate_amendment.py`, `validate/validate_posthoc1.py` and `validate/validate_amendment2.py experiment` and `validate/validate_amendment2.py contrasts`; rerun comparisons: `.venv/bin/python validate/compare_rerun.py` and `validate/compare_rerun_amendment2.py`.
7. Site: `cd website && npm ci && npm run build && npm run check`, then `npm run preview` (serves on 127.0.0.1).
8. Export check: `python3 website/tools/check_export.py <world-record.json>`.

## Evidence labels

Each claim in CLAIMS.md carries one of: `actual local execution`, `separately implemented local validation`, `clean rerun`, `locally frozen`, `locally QA checked`, `awaiting deployment`. Nothing here is labelled fresh reproduced by the authors.

## Limits

- One dataset, one grouping (prompt language) and three values of rho (0, 0.4, 1.0); the paper's other datasets were not run.
- Sessions are a weak stand-in for users: 4,624 of 37,109 votes (12.5 percent) sit in the 2,045 sessions with more than one vote, and the release has no user identifier.
- The future-weeks arm crosses 0: 8.246 (-3.405 to 21.650).
- Held-out levels depend on test-set size (smoothed margins, minimum over 23 opponents), so compare rules as paired contrasts on the same worlds.
- The AMENDMENT-2 clean rerun in a fresh venv covered the first 50 of 1,000 worlds (byte for byte) and the analysis of the original chunks; worlds 50 to 999 were not rerun.
- Split membership inside each primary world is not stored, so there the session rule's no-crossing property rests on unit tests; the 100 audited AMENDMENT-2 worlds store session digests and were checked directly.

## Licenses and credits

- Our code and text: MIT (LICENSE).
- Votes: lmarena-ai/arena-human-preference-140k at revision 6322995, CC-BY-4.0 (DATA_AND_LICENSES.md).
- The authors' released code has no licence; it was read and its LP was run privately for a solver cross-check, and nothing from it is in this package.
- Site kit, fonts and icons: THIRD_PARTY_NOTICES.md.

Built by Harsh Kashyap.
An independent study of Robust AI Evaluation through Maximal Lotteries; not affiliated with or endorsed by its authors.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.

## Check the saved public results

`python3 validate/check_public_replay.py` checks the10,000 saved primary worlds, primary endpoints and419 displayed world projections. It does not fit a new lottery or recompute raw-vote split membership. `python3 website/tools/check_export.py <world-record.json>` checks an exported world against the shipped data. The public website build also checks every recorded in-package validation input hash, including seven exact output copies restored from the historical rerun; see PUBLICATION_NOTES.md.
