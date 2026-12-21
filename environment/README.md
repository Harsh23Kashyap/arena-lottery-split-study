# Environment

Fresh machine (macOS or Linux, no GPU needed):

1. Install uv (https://docs.astral.sh/uv/).
2. From this folder:

   ```
   UV_PROJECT_ENVIRONMENT=../.venv uv sync --frozen
   ```

   Add `--all-groups` to also install cvxpy and ecos, which only the private cross-check against the authors' LP uses.
3. Download the seven parquet shards of `lmarena-ai/arena-human-preference-140k` at revision 6322995ab34d7c2693e3f47dd13fa5caa0789a74 into `<root>/cache/datasets/hf-lmarena-arena-human-preference-140k-6322995/raw/`, where `<root>` is two levels above the package folder, from
   `https://huggingface.co/datasets/lmarena-ai/arena-human-preference-140k/resolve/<revision>/data/train-0000N-of-00007.parquet` (N = 0 to 6), and check the sha256 values in `../FEASIBILITY.md`.
4. `../.venv/bin/python ../scripts/prepare_data.py` writes the column-pruned copy and the cohort summary.
5. `../.venv/bin/python -m pytest -q ../tests`

Files: `pyproject.toml` (pins), `uv.lock` (full lock, 25 packages).
