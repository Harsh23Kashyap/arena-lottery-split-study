# Data and licences

## Data used

| Item | Source and revision | Licence | Where it lives |
|---|---|---|---|
| LMArena human preference votes, seven parquet shards (135,634 rows, 1,613,803,705 bytes) | huggingface.co/datasets/lmarena-ai/arena-human-preference-140k at revision 6322995ab34d7c2693e3f47dd13fa5caa0789a74 | CC-BY-4.0 for user prompts; model outputs under each provider's terms | Shared cache outside the package; `environment/fetch_data.py` downloads and checks each shard's sha256 (values in FEASIBILITY.md) |
| Column-pruned copy (8 columns: id, model_a, model_b, winner, language, timestamp, evaluation_session_id, evaluation_order) | Written by `scripts/prepare_data.py` from the shards | Same as the source | Shared cache; its sha256 is in PROTOCOL.md |
| Paper: Khalaf, Wang, Halpern, Shapira, Calmon and Procaccia, "Robust AI Evaluation through Maximal Lotteries", ICML 2026, PMLR 306:56796 to 56827, arXiv:2602.21297 | proceedings.mlr.press/v306/khalaf26a.html; arxiv.org/abs/2602.21297 | Publisher and arXiv terms | Cited only; no copy in the public files |

No conversation text is stored in the package or shown on the site. Results files hold model names, vote counts, lottery weights and win rates.

## Code

- Our code and text: MIT (LICENSE).
- Python dependencies, pinned in `environment/uv.lock`: numpy 2.2.6 (BSD-3-Clause), pandas 2.2.3 (BSD-3-Clause), scipy 1.15.3 (BSD-3-Clause, HiGHS solver under MIT), pyarrow 20.0.0 (Apache-2.0), pytest 8.3.5 (MIT). Optional cross-check group: cvxpy 1.6.5 (Apache-2.0), ecos 2.0.14 (GPL-3.0), used only in a private cross-check and not shipped.
- Website: see THIRD_PARTY_NOTICES.md (tasteskill kit MIT, Geist fonts OFL-1.1, Lucide icons ISC, Vite MIT, TypeScript Apache-2.0).
- The authors' repository (github.com/hskhalaf/Robust-AI-Evaluation-through-Maximal-Lotteries, commit 451dbd5) has no licence. It was read and its LP cell was run privately for the solver cross-check. Nothing from it is copied here; `src/maxlot/lottery.py` implements the paper's Theorem 6 from the paper's text.
