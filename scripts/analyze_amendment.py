"""AMENDMENT-1 endpoints from results/amendment-1/amended_sessions.jsonl and the primary JSONL (same worlds).

Writes results/amendment-1/endpoints.json (exclusive)."""
import json
import os

import numpy as np

MARGIN = 2.0


def interval(x):
    x = np.asarray(x, float)
    lo, hi = np.percentile(x, [2.5, 97.5])
    return {"mean": round(float(x.mean()), 3), "p2.5": round(float(lo), 3), "p97.5": round(float(hi), 3),
            "sd": round(float(x.std(ddof=1)), 3), "n": int(len(x)), "share_positive": round(float((x > 0).mean()), 4)}


def gain(test_by_lottery):
    return min(test_by_lottery["rho=0.4"][:-1]) - min(test_by_lottery["rho=0.0"][:-1])


def contrast(rules):
    return gain({k: v["test"] for k, v in rules["session"].items()}) - gain({k: v["test"] for k, v in rules["rows"].items()})


def half_contrast(halves, side):
    return gain(halves["session"][side]) - gain(halves["rows"][side])


def label(iv):
    if iv["p2.5"] >= -MARGIN and iv["p97.5"] <= MARGIN:
        return "tie"
    if iv["p97.5"] < -MARGIN:
        return "leakage inflates the gain"
    if iv["p2.5"] > MARGIN:
        return "leakage hides part of the gain"
    return "inconclusive"


def analyze(out_dir, primary_path):
    with open(os.path.join(out_dir, "amended_sessions.jsonl")) as f:
        amd = [json.loads(line) for line in f]
    seeds = [r["seed"] for r in amd]
    wanted, prim = set(seeds), {}
    with open(primary_path) as f:
        for line in f:
            r = json.loads(line)
            if r["seed"] in wanted:
                prim[r["seed"]] = r
    missing = wanted - set(prim)
    if missing:
        raise SystemExit(f"primary JSONL lacks {len(missing)} amended worlds")
    d192 = np.array([contrast(r["rules"]) for r in amd])
    d16 = np.array([contrast(prim[s]["rules"]) for s in seeds])
    g192 = np.array([gain({k: v["test"] for k, v in r["rules"]["session"].items()}) for r in amd])
    g_rows192 = np.array([gain({k: v["test"] for k, v in r["rules"]["rows"].items()}) for r in amd])
    da = np.array([half_contrast(r["halves"], "a") for r in amd])
    db = np.array([half_contrast(r["halves"], "b") for r in amd])
    cov = float(np.cov(d16, d192, ddof=1)[0, 1])
    cov_h = float(np.cov(da, db, ddof=1)[0, 1])
    k16, k192 = 16, amd[0]["n_inner"]
    d_iv = interval(d192)
    outer_sd = float(np.sqrt(max(cov, 0.0)))
    res = {
        "worlds": len(amd), "n_inner": k192, "seeds": [seeds[0], seeds[-1]],
        "D_amended": d_iv,
        "decision": {"leakage_contrast_amended": label(d_iv), "margin_points": MARGIN},
        "G_session_amended": interval(g192),
        "G_rows_amended": interval(g_rows192),
        "D_primary_same_worlds": interval(d16),
        "variance_decomposition": {
            "cov_D16_D192": round(cov, 4),
            "cov_half_a_half_b": round(cov_h, 4),
            "var_D16": round(float(d16.var(ddof=1)), 4),
            "var_D192": round(float(d192.var(ddof=1)), 4),
            "split_variance_per_split_from_D16": round((float(d16.var(ddof=1)) - cov) * k16, 3),
            "split_variance_per_split_from_D192": round((float(d192.var(ddof=1)) - cov) * k192, 3),
            "outer_sd": round(outer_sd, 3),
            "outer_share_of_var_D16": round(cov / float(d16.var(ddof=1)), 4),
            "outer_share_of_var_D192": round(cov / float(d192.var(ddof=1)), 4),
            "half_width_floor_normal": round(1.96 * outer_sd, 3),
        },
        "corr_D16_D192": round(float(np.corrcoef(d16, d192)[0, 1]), 4),
    }
    floor = res["variance_decomposition"]["half_width_floor_normal"]
    res["decision"]["resolvable_by_more_splits"] = bool(abs(d_iv["mean"]) + floor <= MARGIN)
    with open(os.path.join(out_dir, "endpoints.json"), "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res["decision"]))
