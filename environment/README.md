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
4. The historical `../.venv/bin/python ../scripts/prepare_data.py` writes the column-pruned cache and an exclusive cohort summary. The summary is already included in this public source, so that writer will refuse to overwrite it. Do not delete or replace the saved summary to force a fresh run. Rebuilding the raw-vote cache requires a separate clean execution copy with fresh output paths; the saved-result replay and the toy-input tests below do not need it.
5. From the repository root, run the full suite after preparing the vote cache:

   ```
   PYTHONPATH=vendor .venv/bin/python -B -m pytest -q -p no:cacheprovider tests
   ```

   `vendor` supplies the bundled `prt.integrity` helper. The tests use six development-slice fixtures from `slim.parquet`; a missing cache is a setup error, not a passing full test run. The raw shards and generated cache are not bundled with this public source. See `tests/README.md` for checks that use generated toy inputs.

Files: `pyproject.toml` (pins), `uv.lock` (full lock, 25 packages).
