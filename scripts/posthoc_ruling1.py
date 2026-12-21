"""Post-hoc re-analysis (panel ruling 1) from stored per-world data. No lottery is fitted.

Reads results/extension/primary_sessions.jsonl (10,000 worlds, 16 inner splits per rule) and
results/amendment-1/amended_sessions.jsonl (the first 2,000 of those worlds, 192 fresh inner splits per rule), and
replays the primary's split streams on its first 500 worlds to count test rows, unique votes and sessions per language.
Writes results/posthoc-1/endpoints.json (exclusive)."""
import json
import os
import sys

import numpy as np

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
OUT = os.path.join(PKG, "results", "posthoc-1")
LANGS = ["en", "pl", "ru", "zh"]
REPLAY_WORLDS = 500


def iv(x):
    x = np.asarray(x, float)
    lo, hi = np.percentile(x, [2.5, 97.5])
    return {"mean": round(float(x.mean()), 3), "p2.5": round(float(lo), 3), "p97.5": round(float(hi), 3),
            "sd": round(float(x.std(ddof=1)), 3), "n": int(len(x)), "share_positive": round(float((x > 0).mean()), 4)}


def gain(test):
    return min(test["rho=0.4"][:-1]) - min(test["rho=0.0"][:-1])


def load(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def figure_b4(prim):
    out = {}
    for rule in ("session", "rows"):
        tr = {r: np.array([w["rules"][rule][r]["train"][-1] for w in prim]) for r in ("rho=0.0", "rho=1.0")}
        te = {r: np.array([w["rules"][rule][r]["test"][-1] for w in prim]) for r in ("rho=0.0", "rho=1.0")}
        train_change = tr["rho=1.0"] - tr["rho=0.0"]
        test_change = te["rho=1.0"] - te["rho=0.0"]
        gap_change = test_change - train_change
        out[rule] = {
            "train_overall_rho0_max_abs_dev_from_50": float(np.abs(tr["rho=0.0"] - 50.0).max()),
            "train_change_rho1_minus_rho0": iv(train_change),
            "heldout_change_rho1_minus_rho0": iv(test_change),
            "gap_change_rho1_minus_rho0": iv(gap_change),
            "train_share_of_gap_shrinkage_ratio_of_means": round(float(-train_change.mean() / gap_change.mean()), 4),
            "share_worlds_train_drop_exceeds_heldout_move": round(float((np.abs(train_change) > np.abs(test_change)).mean()), 4),
        }
    gap0 = {rule: np.array([w["rules"][rule]["rho=0.0"]["test"][-1] - w["rules"][rule]["rho=0.0"]["train"][-1] for w in prim])
            for rule in ("session", "rows")}
    out["rho0_gap_session_minus_rows"] = iv(gap0["session"] - gap0["rows"])
    test_diff = {r: np.array([w["rules"]["session"][r]["test"][-1] - w["rules"]["rows"][r]["test"][-1] for w in prim])
                 for r in ("rho=0.0", "rho=1.0")}
    out["heldout_overall_session_minus_rows"] = {r: iv(v) for r, v in test_diff.items()}
    return out


def g_decomposition(prim, amd):
    by_seed = {w["seed"]: w for w in prim}
    seeds = [r["seed"] for r in amd]
    g16 = np.array([gain({k: v["test"] for k, v in by_seed[s]["rules"]["session"].items()}) for s in seeds])
    g192 = np.array([gain({k: v["test"] for k, v in r["rules"]["session"].items()}) for r in amd])
    ga = np.array([gain(r["halves"]["session"]["a"]) for r in amd])
    gb = np.array([gain(r["halves"]["session"]["b"]) for r in amd])
    cov = float(np.cov(g16, g192, ddof=1)[0, 1])
    cov_h = float(np.cov(ga, gb, ddof=1)[0, 1])
    v16 = float(g16.var(ddof=1))
    g_all = np.array([gain({k: v["test"] for k, v in w["rules"]["session"].items()}) for w in prim])
    lo, hi = np.percentile(g_all, [2.5, 97.5])
    return {
        "worlds": len(seeds), "seeds": [seeds[0], seeds[-1]],
        "G16_same_worlds": iv(g16), "G192_same_worlds": iv(g192),
        "cov_G16_G192": round(cov, 4), "cov_half_a_half_b": round(cov_h, 4), "var_G16": round(v16, 4),
        "outer_share_of_var_G16": round(cov / v16, 4),
        "outer_share_of_var_G16_from_halves": round(cov_h / v16, 4),
        "split_variance_per_split": round((v16 - cov) * 16, 3),
        "outer_sd": round(float(np.sqrt(max(cov, 0.0))), 3),
        "sealed_interval_width_10000_worlds": round(float(hi - lo), 3),
        "outer_only_width_normal": round(float(2 * 1.96 * np.sqrt(max(cov, 0.0))), 3),
    }


def split_sizes(n_worlds=REPLAY_WORLDS):
    """Replays the primary's streams exactly (default_rng(seed) for the world, default_rng([seed, i + 1]) for rule i);
    scoring never draws from these streams, so skipping it leaves every split unchanged."""
    from maxlot.experiment import load_cohort
    from maxlot.protocols import inner_rows, inner_sessions, session_strata, world_sessions
    enc, _ = load_cohort("full")
    strata = session_strata(enc)
    g, sess = enc["group"], enc["session"]
    acc = {rule: {f"{side}_{q}": np.zeros((n_worlds, 4)) for side in ("test", "train") for q in ("rows", "votes", "sessions")}
           for rule in ("session", "rows")}
    for rule in acc:
        acc[rule]["test_rows_copying_a_train_vote_share"] = np.zeros(n_worlds)
        acc[rule]["test_rows_sharing_a_train_session_share"] = np.zeros(n_worlds)
    for w in range(n_worlds):
        seed = 20_000_000 + w
        rng = np.random.default_rng(seed)
        mult = world_sessions(enc, rng, strata)
        fns = {"session": lambda r: inner_sessions(enc, mult, r, strata), "rows": lambda r: inner_rows(enc, mult, r)}
        for i, (rule, fn) in enumerate(fns.items()):
            r_rng = np.random.default_rng([seed, i + 1])
            for _ in range(16):
                tr, te = fn(r_rng)
                for side, wt in (("test", te), ("train", tr)):
                    for k in range(4):
                        m = (g == k) & (wt > 0)
                        acc[rule][f"{side}_rows"][w, k] += wt[g == k].sum() / 16
                        acc[rule][f"{side}_votes"][w, k] += m.sum() / 16
                        acc[rule][f"{side}_sessions"][w, k] += len(np.unique(sess[m])) / 16
                s_train = np.zeros(enc["n_sessions"], bool)
                s_train[sess[tr > 0]] = True
                acc[rule]["test_rows_copying_a_train_vote_share"][w] += te[tr > 0].sum() / te.sum() / 16
                acc[rule]["test_rows_sharing_a_train_session_share"][w] += te[s_train[sess]].sum() / te.sum() / 16
    out = {"worlds_replayed": n_worlds, "seeds": [20_000_000, 20_000_000 + n_worlds - 1], "inner_splits_per_rule": 16,
           "cohort_votes_per_language": dict(zip(LANGS, np.bincount(g, minlength=4).tolist()))}
    for rule, d in acc.items():
        out[rule] = {}
        for key, arr in d.items():
            if arr.ndim == 1:
                out[rule][key] = iv(arr)
            else:
                out[rule][key] = {lang: {"mean": round(float(arr[:, k].mean()), 1),
                                         "p2.5": round(float(np.percentile(arr[:, k], 2.5)), 1),
                                         "p97.5": round(float(np.percentile(arr[:, k], 97.5)), 1)} for k, lang in enumerate(LANGS)}
    out["ratio_rows_over_session"] = {
        key: {lang: round(out["rows"][key][lang]["mean"] / out["session"][key][lang]["mean"], 4) for lang in LANGS}
        for key in ("test_rows", "test_votes", "test_sessions", "train_rows", "train_votes")}
    return out


def main():
    prim = load(os.path.join(PKG, "results", "extension", "primary_sessions.jsonl"))
    amd = load(os.path.join(PKG, "results", "amendment-1", "amended_sessions.jsonl"))
    res = {"label": "post-hoc re-analysis", "lottery_fits": 0,
           "figure_b4_paired": figure_b4(prim), "G_decomposition": g_decomposition(prim, amd),
           "split_sizes": split_sizes()}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "endpoints.json"), "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: res["figure_b4_paired"][k] for k in ("rho0_gap_session_minus_rows",)}))


if __name__ == "__main__":
    main()
