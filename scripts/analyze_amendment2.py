"""AMENDMENT-2 endpoints from results/amendment-2/worlds/chunk-*.jsonl and audit/chunk-*.jsonl.gz.

Writes results/amendment-2/endpoints.json (exclusive)."""
import glob
import gzip
import json
import os

import numpy as np

MARGIN = 2.0
ARMS = ("rows", "vote", "session")
CONTRASTS = {"duplicate_leakage_vote_minus_rows": ("vote", "rows"),
             "session_leakage_session_minus_vote": ("session", "vote")}
LANGS = ["en", "pl", "ru", "zh"]


def interval(x):
    x = np.asarray(x, float)
    lo, hi = np.percentile(x, [2.5, 97.5])
    return {"mean": round(float(x.mean()), 3), "p2.5": round(float(lo), 3), "p97.5": round(float(hi), 3),
            "sd": round(float(x.std(ddof=1)), 3), "n": int(len(x)), "share_positive": round(float((x > 0).mean()), 4)}


def gain(test_by_lottery):
    return min(test_by_lottery["rho=0.4"][:-1]) - min(test_by_lottery["rho=0.0"][:-1])


def label(iv):
    if iv["p2.5"] >= -MARGIN and iv["p97.5"] <= MARGIN:
        return "tie"
    if iv["p97.5"] < -MARGIN:
        return "leakage inflates the gain"
    if iv["p2.5"] > MARGIN:
        return "leakage hides part of the gain"
    return "inconclusive"


def load(out_dir):
    recs = []
    for path in sorted(glob.glob(os.path.join(out_dir, "worlds", "chunk-*.jsonl"))):
        with open(path) as f:
            recs += [json.loads(line) for line in f]
    seeds = [r["seed"] for r in recs]
    if seeds != list(range(seeds[0], seeds[0] + len(seeds))):
        raise SystemExit("world seeds are not contiguous")
    audit = []
    for path in sorted(glob.glob(os.path.join(out_dir, "audit", "chunk-*.jsonl.gz"))):
        with gzip.open(path, "rt") as f:
            audit += [json.loads(line) for line in f]
    return recs, audit


def analyze(out_dir):
    recs, audit = load(out_dir)
    g = {arm: np.array([gain({k: v["test"] for k, v in r["arms"][arm].items()}) for r in recs]) for arm in ARMS}
    gh = {arm: {s: np.array([gain(r["halves"][arm][s]) for r in recs]) for s in ("a", "b")} for arm in ARMS}
    res = {"worlds": len(recs), "n_inner": recs[0]["n_inner"], "seeds": [recs[0]["seed"], recs[-1]["seed"]],
           "gain_by_arm": {arm: interval(g[arm]) for arm in ARMS}, "contrasts": {}, "decision": {"margin_points": MARGIN},
           "inner_noise": {}}
    for name, (x, y) in CONTRASTS.items():
        d = g[x] - g[y]
        iv = interval(d)
        res["contrasts"][name] = iv
        res["decision"][name] = label(iv)
        da, db = gh[x]["a"] - gh[y]["a"], gh[x]["b"] - gh[y]["b"]
        cov = float(np.cov(da, db, ddof=1)[0, 1])
        var = float(d.var(ddof=1))
        res["inner_noise"][name] = {"var_contrast": round(var, 4), "cov_half_a_half_b": round(cov, 4),
                                    "inner_share_of_var": round(1 - cov / var, 4) if var > 0 else None,
                                    "half_width_floor_normal": round(1.96 * float(np.sqrt(max(cov, 0.0))), 3)}
    d3 = g["session"] - g["rows"]
    res["contrasts"]["total_session_minus_rows_descriptive"] = interval(d3)
    for name in ("rows", "vote", "session"):
        res["gain_by_arm"][name]["halves_cov"] = round(float(np.cov(gh[name]["a"], gh[name]["b"], ddof=1)[0, 1]), 4)
    sizes = {}
    for arm in ARMS:
        sizes[arm] = {}
        for key in recs[0]["sizes"][arm]:
            arr = np.array([r["sizes"][arm][key] for r in recs])
            sizes[arm][key] = dict(zip(LANGS, np.round(arr.mean(0), 1).tolist()))
    res["sizes_mean_per_split"] = sizes
    res["max_unique_vote_mismatch_vs_rows_target"] = {arm: int(max(r["max_vote_mismatch"][arm] for r in recs)) for arm in ARMS}
    res["audit"] = {
        "worlds": len(audit),
        "shared_sessions_max": {arm: max(a["arms"][arm]["shared_sessions"] for a in audit) for arm in ARMS} if audit else None,
        "shared_votes_max": {arm: max(a["arms"][arm]["shared_votes"] for a in audit) for arm in ARMS} if audit else None,
    }
    with open(os.path.join(out_dir, "endpoints.json"), "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res["decision"]))
