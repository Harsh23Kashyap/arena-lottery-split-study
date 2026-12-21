# Paper selection: Ariel D. Procaccia (Harvard)

Checked 2026-12-09. Candidates come from the official publication list (https://procaccia.info/publications/), filtered to 2023 or later and to papers with an empirical component or a public artifact. Authorship and affiliation were read from the first page of each paper's arXiv PDF. Code licenses were read from LICENSE files through raw.githubusercontent.com (the two common default branch names; LICENSE, LICENSE.md, LICENSE.txt).

This study starts from one named target paper, so that paper is considered first and is chosen unless it fails the feasibility gate. The gate is: CPU-only Apple laptop, free tools, public data, and a scale at which the paper's effect still shows.

Substance scores: scientific value (30), centrality to the group's current work (25), headroom for a new result (20), scale invariance, meaning the laptop runs the paper's own scale (15), application and fit to the three study questions (10). Total out of 100.

## 1. Robust AI Evaluation through Maximal Lotteries (chosen)

- Venue and year: ICML 2026, PMLR 306:56796 to 56827 (camera-ready published 29 September 2026); preprint arXiv:2602.21297 v1 (24 Feb 2026).
- Authors: Hadi Khalaf, Serena L. Wang, Daniel Halpern, Itai Shapira, Flavio du Pin Calmon, Ariel D. Procaccia. All six list Harvard University. Procaccia and Calmon are marked co-senior authors.
- Open access: https://proceedings.mlr.press/v306/khalaf26a.html and https://arxiv.org/abs/2602.21297
- Code: https://github.com/hskhalaf/Robust-AI-Evaluation-through-Maximal-Lotteries, commit 451dbd5cb54a370585dc64ceff75ec03b068e06b (29 Jan 2026). No LICENSE file at that commit. The code is used only privately; any public code in this package reimplements the linear program from the paper's Theorem 6.
- Data: lmarena-ai/arena-human-preference-140k on Hugging Face (CC-BY-4.0 for user prompts; model outputs under provider terms), 135,634 rows, revision 6322995ab34d7c2693e3f47dd13fa5caa0789a74, about 1.6 GB of parquet. Columns include evaluation_session_id, evaluation_order and timestamp.
- Feasibility gate: PASS.
  - Authorship: verified (Harvard, co-senior author).
  - Access: paper and appendix open.
  - Artifact: Jupyter notebooks with saved outputs, including the vote counts and lottery weights the paper reports.
  - Data: public, no login, no gating.
  - Compute fit: the primary experiment is 23 models by 4 language groups, 200 bootstrap resamples by 11 values of rho, each a linear program with 162 variables (23 lottery weights, 1 value, 23 plus 23 dual multipliers, 92 group terms). That runs on a CPU with free solvers (HiGHS through scipy, or GLPK and ECOS through cvxpy), well under an hour. The authors' solver list puts GUROBI and MOSEK first; ties between optimal lotteries may move decimals.
  - Scale: the paper's own scale (37,109 votes, 23 models) fits; no reduction needed.
- Substance: value 26, centrality 23, headroom 17, scale 15, fit 9. Total 90.
- Why chosen: it is the named target paper. It passes the gate at full scale. Its headline evaluation (held-out win rates and the train-test gap) rests on resampling individual votes, and the data carries session identifiers, so a held-out-user check is possible. That bears directly on the study's question of when an estimate is reliable enough to act on.

## 2. Pluralistic Leaderboards

- Venue and year: ICML 2026 (official list says forthcoming); arXiv:2606.02547 v1 (1 Jun 2026).
- Authors: Nika Haghtalab (UC Berkeley), Ariel D. Procaccia (Harvard), Han Shao (University of Maryland), Serena Lutong Wang (Harvard), Kunhe Yang (UC Berkeley); alphabetical order.
- Open access: https://arxiv.org/abs/2606.02547
- Code: no repository link in the arXiv v1 text.
- Data: the same LMArena 140k release (CC-BY-4.0).
- Feasibility gate: PASS on compute and data, WEAK on artifact (reimplementation from the paper only).
- Substance: value 25, centrality 22, headroom 15, scale 13, fit 8. Total 83.
- Not chosen: not the named target paper, and no released code to check a reproduction against.

## 3. Pairwise Calibrated Rewards for Pluralistic Alignment

- Venue and year: NeurIPS 2025; arXiv:2506.06298 v1 (17 May 2025).
- Authors: Daniel Halpern (Harvard), Evi Micha (University of Southern California), Ariel D. Procaccia (Harvard), Itai Shapira (Harvard).
- Open access: https://arxiv.org/abs/2506.06298
- Code: no repository for the paper in the arXiv text (the only GitHub link points to the Llama 3 repository).
- Data: HelpSteer2 and PRISM preference data.
- Feasibility gate: FAIL on compute at paper scale. The arXiv text names Llama 3 8B as the reward-model base; training reward models of that size at the paper's scale is not practical on a CPU laptop.
- Substance: value 24, centrality 20, headroom 14, scale 5, fit 7. Total 70.

## 4. How RLHF Amplifies Sycophancy

- Venue and year: ICML 2026; arXiv:2602.01002 v2 (15 Oct 2026).
- Authors: Itai Shapira (Harvard), Gerdus Benadè (Boston University), Ariel D. Procaccia (Harvard).
- Open access: https://arxiv.org/abs/2602.01002
- Code: no repository link in the arXiv text.
- Data: the arXiv text names Llama 3 based models and GPT-4o in its experiments.
- Feasibility gate: FAIL on free tools (GPT-4o is a paid API) and WEAK on artifact.
- Substance: value 24, centrality 20, headroom 12, scale 6, fit 6. Total 68.

## 5. Generative Social Choice

- Venue and year: Journal of the ACM 73(2), 2026 (supersedes EC 2024); arXiv:2309.01291 v3 (5 Mar 2025).
- Authors: Sara Fish, Paul Gölz (Cornell), David C. Parkes, Ariel D. Procaccia, Gili Rusak, Itai Shapira, Manuel Wüthrich; all others Harvard.
- Open access: https://arxiv.org/abs/2309.01291
- Code and data: https://github.com/generative-social-choice/survey_data; no LICENSE file found on either common default branch.
- Feasibility gate: FAIL on free tools. The arXiv v3 text names GPT-4o 11 times as the model used in its experiments, a paid API.
- Substance: value 27, centrality 21, headroom 12, scale 4, fit 6. Total 70.

## 6. Embeddings for Preferences, Not Semantics

- Venue and year: NeurIPS 2026; arXiv:2605.08360 v2 (6 Nov 2026).
- Authors: Carter Blair, Ariel D. Procaccia, Milind Tambe; all Harvard.
- Open access: https://arxiv.org/abs/2605.08360
- Code: https://github.com/cartgr/Embeddings-for-Preferences, MIT License ("Copyright (c) 2026 Carter Blair, Ariel D. Procaccia, and Milind Tambe"). Model: https://huggingface.co/cartgr/embeddings-for-preferences-st5-xl.
- Data: Polis open data and Kialo, among others; synthetic labels in the paper use GPT-4o and GPT-4o-mini.
- Feasibility gate: PARTIAL. Inference with the released model fits the laptop; regenerating the training labels needs a paid API.
- Substance: value 23, centrality 19, headroom 15, scale 10, fit 6. Total 73.

## 7. Axioms for AI Alignment from Human Feedback

- Venue and year: NeurIPS 2024; arXiv:2405.14758 v2 (7 Nov 2024).
- Authors: Luise Ge (Washington University in St. Louis), Daniel Halpern (Harvard), Evi Micha (Harvard), Ariel D. Procaccia (Harvard), Itai Shapira (Harvard), Yevgeniy Vorobeychik (WashU), Junlin Wu (WashU).
- Open access: https://arxiv.org/abs/2405.14758
- Code: none found; the paper is theoretical.
- Feasibility gate: FAIL on artifact (no experiment to reproduce).
- Substance: value 25, centrality 18, headroom 8, scale 0, fit 5. Total 56.

## Decision

Chosen paper: Robust AI Evaluation through Maximal Lotteries (ICML 2026). It is the named target paper and it passes the feasibility gate at the paper's own scale, so the backup named for this study (the same code on Search Arena 24k, https://huggingface.co/datasets/lmarena-ai/search-arena-24k, revision fac8dcf86146c8773ef020095c5694c9b2bc98d7) is not needed at this stage. Pluralistic Leaderboards is the strongest alternative of similar value; it lost because it has no released code and is not the named target paper.
