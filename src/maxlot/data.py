"""Load the LMArena 140k release and apply the paper's filter (23 models, four most common prompt languages)."""
import glob
import os

import numpy as np
import pandas as pd

MODELS = [
    "chatgpt-4o-latest-20250326", "claude-3-5-haiku-20241022", "claude-3-5-sonnet-20241022",
    "claude-3-7-sonnet-20250219", "claude-3-7-sonnet-20250219-thinking-32k", "claude-opus-4-20250514",
    "claude-opus-4-20250514-thinking-16k", "claude-sonnet-4-20250514", "claude-sonnet-4-20250514-thinking-32k",
    "deepseek-r1-0528", "deepseek-v3-0324", "gemini-2.0-flash-001", "gemini-2.5-flash", "gemini-2.5-pro",
    "gemma-3-27b-it", "gpt-4.1-mini-2025-04-14", "llama-4-maverick-03-26-experimental",
    "llama-4-maverick-17b-128e-instruct", "mistral-medium-2505", "o3-2025-04-16", "o4-mini-2025-04-16",
    "qwen3-235b-a22b-no-thinking", "qwen3-30b-a3b",
]
COLUMNS = ["id", "model_a", "model_b", "winner", "language", "timestamp", "evaluation_session_id", "evaluation_order"]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
RAW_DIR = os.path.join(ROOT, "cache", "datasets", "hf-lmarena-arena-human-preference-140k-6322995", "raw")
SLIM = os.path.join(ROOT, "cache", "datasets", "hf-lmarena-arena-human-preference-140k-6322995", "slim.parquet")


def load_raw(raw_dir=RAW_DIR):
    files = sorted(glob.glob(os.path.join(raw_dir, "train-*-of-00007.parquet")))
    if len(files) != 7:
        raise FileNotFoundError(f"expected 7 parquet shards in {raw_dir}, found {len(files)}")
    return pd.concat([pd.read_parquet(f, columns=COLUMNS) for f in files], ignore_index=True)


def top_languages(df, k=4):
    vc = df["language"].value_counts(dropna=False)
    return vc[vc.index != "und"].head(k).index.tolist()


def filtered(df, models=MODELS):
    """Rows the paper uses, in release order (the order matters for reproducing the authors' seeded resamples)."""
    langs = top_languages(df)
    keep = df["language"].isin(langs) & df["model_a"].isin(models) & df["model_b"].isin(models)
    return df[keep].reset_index(drop=True), langs


def encode(df, langs, models=MODELS):
    """Integer arrays for fast resampling: group, a, b, outcome (0 a wins, 1 b wins, 2 tie or both bad), session."""
    idx = {m: i for i, m in enumerate(models)}
    gidx = {g: i for i, g in enumerate(langs)}
    outcome = np.where(df["winner"].to_numpy() == "model_a", 0, np.where(df["winner"].to_numpy() == "model_b", 1, 2))
    sess_codes, sess_uniques = pd.factorize(df["evaluation_session_id"])
    return {
        "group": df["language"].map(gidx).to_numpy(np.int64),
        "a": df["model_a"].map(idx).to_numpy(np.int64),
        "b": df["model_b"].map(idx).to_numpy(np.int64),
        "outcome": outcome.astype(np.int64),
        "session": sess_codes.astype(np.int64),
        "n_sessions": len(sess_uniques),
        "order": df["evaluation_order"].to_numpy(np.int64),
        "time": pd.to_datetime(df["timestamp"]).astype("int64").to_numpy(),
        "day": pd.to_datetime(df["timestamp"]).dt.floor("D").astype("int64").to_numpy() // 86_400_000_000_000,
        "K": len(langs), "m": len(models),
    }


def win_counts(enc, weight):
    """Weighted win tensor (K, m, m) and weighted vote counts per group (ties included, as in the paper's w0)."""
    K, m = enc["K"], enc["m"]
    g, a, b, o = enc["group"], enc["a"], enc["b"], enc["outcome"]
    weight = np.asarray(weight, float)
    wins = np.zeros(K * m * m)
    sel = o == 0
    np.add.at(wins, g[sel] * m * m + a[sel] * m + b[sel], weight[sel])
    sel = o == 1
    np.add.at(wins, g[sel] * m * m + b[sel] * m + a[sel], weight[sel])
    counts = np.bincount(g, weights=weight, minlength=K)
    return wins.reshape(K, m, m), counts
