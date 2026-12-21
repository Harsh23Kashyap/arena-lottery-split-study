"""Write the column-pruned copy of the release and the cohort structure summary (no vote outcomes are read here).

Outputs: cache slim.parquet (8 columns, release order) and results/baseline/cohort-structure.json.
"""
import hashlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from maxlot.data import RAW_DIR, SLIM, filtered, load_raw  # noqa: E402

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def dev_bucket(session_ids):
    """Development slice: sessions whose sha256(session id) read as an integer is 0 mod 5."""
    return np.array([int(hashlib.sha256(s.encode()).hexdigest(), 16) % 5 == 0 for s in session_ids])


def main():
    raw = load_raw(RAW_DIR)
    if not os.path.exists(SLIM):
        raw.to_parquet(SLIM, index=False)
    df, langs = filtered(raw)
    sizes = df.groupby("evaluation_session_id").size()
    multi = sizes[sizes > 1]
    langs_per_session = df.groupby("evaluation_session_id")["language"].nunique()
    dev = dev_bucket(df["evaluation_session_id"].astype(str).tolist())
    out = {
        "rows_release": int(len(raw)),
        "ids_unique_release": bool(raw["id"].is_unique),
        "languages": langs,
        "rows_filtered": int(len(df)),
        "rows_per_language": {g: int((df["language"] == g).sum()) for g in langs},
        "sessions": int(len(sizes)),
        "sessions_with_more_than_one_vote": int(len(multi)),
        "votes_in_multi_vote_sessions": int(multi.sum()),
        "share_votes_in_multi_vote_sessions": float(multi.sum() / len(df)),
        "max_votes_per_session": int(sizes.max()),
        "session_size_counts": {int(k): int(v) for k, v in sizes.value_counts().sort_index().items()},
        "sessions_with_more_than_one_language": int((langs_per_session > 1).sum()),
        "timestamp_min": str(df["timestamp"].min()),
        "timestamp_max": str(df["timestamp"].max()),
        "dev_slice_rule": "sha256(evaluation_session_id) as integer mod 5 == 0",
        "dev_rows": int(dev.sum()),
        "dev_sessions": int(df.loc[dev, "evaluation_session_id"].nunique()),
        "slim_sha256": hashlib.sha256(open(SLIM, "rb").read()).hexdigest(),
    }
    path = os.path.join(PKG, "results", "baseline", "cohort-structure.json")
    with open(path, "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
