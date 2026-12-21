# Feasibility

Checked 2026-12-09 on an Apple M4 Pro (arm64, 14 cores, 48 GB), macOS, with 125 GiB free on / after the download.

## Tools

| Tool | Version | Source |
|---|---|---|
| Python | 3.12.13 | uv-managed CPython |
| uv | 0.11.31 | Homebrew |
| numpy, pandas, scipy, pyarrow, pytest | 2.2.6, 2.2.3, 1.15.3, 20.0.0, 8.3.5 | PyPI wheels, pinned in `environment/pyproject.toml`, locked in `environment/uv.lock` |
| cvxpy, ecos (group `crosscheck`, private LP check only) | 1.6.5, 2.0.14 | PyPI wheels |
| LP solver used for every result | HiGHS inside scipy 1.15.3 | free |

No GPU, no model, no paid solver, no network access during runs.

## Install commands actually used

```
cd environment
UV_PROJECT_ENVIRONMENT=../.venv uv lock
UV_PROJECT_ENVIRONMENT=../.venv uv sync --frozen --all-groups
```

The sync took a few seconds from the shared wheel cache and was run directly rather than through `prt heavy`; it built no binaries.

## Pinned inputs

| Input | Revision | sha256 |
|---|---|---|
| lmarena-ai/arena-human-preference-140k, data/train-00000-of-00007.parquet | 6322995ab34d7c2693e3f47dd13fa5caa0789a74 | 7b871a964dc9b238fe0d59f817dbe1a7a56934e23ec4d989f86e6891e5a891cf |
| train-00001-of-00007.parquet | same | 0cd29a6e3261159f41a69b28cd7f08c0bbbc1ef08ba18438d386a1b0c144af8a |
| train-00002-of-00007.parquet | same | c633264fe8f0fa26cc9aa49961a75dc428791f70c7a476cbed766963b88bee24 |
| train-00003-of-00007.parquet | same | 5bcf04c9f4488006a4a7ee944d886ee123e118b7f7d2db04b4ff6dbd8125e6b0 |
| train-00004-of-00007.parquet | same | 2c50b4b3f6a5c02d660f5a70d5006332ddc00f5eb21f8e4d92bde3856647969b |
| train-00005-of-00007.parquet | same | de59f74dce7477beaec55936b31a88537b93c5cbb4b483cfc6879a6862ce5e3b |
| train-00006-of-00007.parquet | same | 1a32a1c6934ebcaa3019643a08fb57563ee0a9be282d3222def3c572a49e9f4c |
| Column-pruned copy (8 columns, release order), `cache/datasets/hf-lmarena-arena-human-preference-140k-6322995/slim.parquet` | built by `scripts/prepare_data.py` | 166828cddd1d583b634785ca4575b8caa05493b807fec0a1ba39fdce0049a68d |
| Authors' code (private use only, no LICENSE) | hskhalaf/Robust-AI-Evaluation-through-Maximal-Lotteries @ 451dbd5cb54a370585dc64ceff75ec03b068e06b | not copied |

All seven shard hashes equal the Hugging Face LFS object ids for that revision. The shards (1,613,803,705 bytes) live in the shared cache, not in the package.

## Preflight

- Filter and counts: 37,109 votes, exactly the paper's Table B.8 (`results/baseline/cohort-structure.json`).
- LP: 66 problems, our HiGHS LP against the authors' cvxpy LP with ECOS, largest value difference 5.3e-12, largest lottery L1 difference 3.6e-8 (`results/baseline/lp-crosscheck.json`).
- Tests: `.venv/bin/python -m pytest -q tests` passes 15 tests (LP identities, seed replay of the authors' split against a pandas reference, no-crossing of grouped splits, runner guards).
- Speed: one 80/20 split, three LPs and scoring takes about 6 ms on the 7,387-vote development slice. The sealed run is about 470,000 splits; at an estimated 20 ms each on the full cohort over 8 worker processes that is roughly 20 to 30 minutes, with under 4 GB of memory. This is an estimate from the development slice, not a measurement on the full cohort.
