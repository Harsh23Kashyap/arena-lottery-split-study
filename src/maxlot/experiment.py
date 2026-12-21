"""Replication loops shared by the development runs and the sealed runner."""
import hashlib
import json

import numpy as np
import pandas as pd

from .data import SLIM, filtered, encode
from .evaluate import score_replication
from .protocols import PROTOCOLS, _overlap, per_language_bootstrap, session_strata
from .evaluate import matrices
from .lottery import solve_robust_lottery

RHOS = [round(x, 1) for x in np.linspace(0.0, 1.0, 11)]
PURE = {"gemini-2.5-pro": 13, "deepseek-r1-0528": 9, "llama-4-maverick-03-26-experimental": 16}


def load_cohort(slice_name):
    """slice_name: 'full' (the evaluation cohort), 'dev' (development slice), 'dev-half' (dev sessions whose hash is
    0 mod 10, used only for the pre-seal scaling check) or 'untouched' (full minus dev)."""
    df, langs = filtered(pd.read_parquet(SLIM))
    if slice_name != "full":
        h = np.array([int(hashlib.sha256(s.encode()).hexdigest(), 16) for s in df["evaluation_session_id"].astype(str)], dtype=object)
        mask = {"dev": h % 5 == 0, "dev-half": h % 10 == 0, "untouched": h % 5 != 0}[slice_name].astype(bool)
        df = df[mask].reset_index(drop=True)
    return encode(df, langs), langs


def run_heldout(enc, arm, seeds, rhos, progress, pure=tuple(PURE.values())):
    """One JSON line per replication: seed, overlap shares, train and test win rates for every lottery."""
    split = PROTOCOLS[arm]
    strata = session_strata(enc) if arm.startswith("session") else None
    for seed in seeds:
        tr, te = split(enc, seed, strata=strata) if strata is not None else split(enc, seed)
        dup, sess = _overlap(enc, tr, te)
        rows = score_replication(enc, tr, te, rhos, pure=pure)
        progress.write(json.dumps({"arm": arm, "seed": int(seed), "dup_share": dup, "session_share": sess, "rows": rows}) + "\n")


def run_weights(enc, seeds, rhos, progress):
    """Figure 4: per-language bootstrap of all votes, lottery weights per rho."""
    for seed in seeds:
        M, w0 = matrices(enc, per_language_bootstrap(enc, seed))
        ps = {f"rho={r:.1f}": solve_robust_lottery(M, w0, r)[0].tolist() for r in rhos}
        progress.write(json.dumps({"seed": int(seed), "p": ps}) + "\n")


def summarise_heldout(lines, langs):
    """Per lottery: mean and sd of train and test win rates (groups then overall, percent); per replication paired
    contrasts of the worst-group test win rate."""
    recs = [json.loads(l) for l in lines]
    names = [r["lottery"] for r in recs[0]["rows"]]
    labels = langs + ["overall"]
    out = {"replications": len(recs),
           "dup_share_mean": None if recs[0]["dup_share"] is None else float(np.mean([r["dup_share"] for r in recs])),
           "session_share_mean": None if recs[0]["session_share"] is None else float(np.mean([r["session_share"] for r in recs])),
           "lotteries": {}}
    test = {n: np.array([[row["test"] for row in r["rows"] if row["lottery"] == n][0] for r in recs]) * 100 for n in names}
    train = {n: np.array([[row["train"] for row in r["rows"] if row["lottery"] == n][0] for r in recs]) * 100 for n in names}
    for n in names:
        out["lotteries"][n] = {
            "test_mean": dict(zip(labels, test[n].mean(0).round(3).tolist())),
            "test_sd": dict(zip(labels, test[n].std(0).round(3).tolist())),
            "train_mean": dict(zip(labels, train[n].mean(0).round(3).tolist())),
            "gap_overall_mean": float((test[n][:, -1] - train[n][:, -1]).mean().round(3)),
            "worst_group_test_mean": float(test[n][:, :-1].min(1).mean().round(3)),
        }
    out["contrasts"] = {}
    for n in names:
        if n == "rho=0.0":
            continue
        d = test[n][:, :-1].min(1) - test["rho=0.0"][:, :-1].min(1)
        out["contrasts"][f"worst_group[{n}] - worst_group[rho=0.0]"] = _describe(d)
        do = test[n][:, -1] - test["rho=0.0"][:, -1]
        out["contrasts"][f"overall[{n}] - overall[rho=0.0]"] = _describe(do)
    return out


def _describe(d):
    lo, hi = np.percentile(d, [2.5, 97.5])
    return {"mean": float(d.mean().round(3)), "sd": float(d.std().round(3)), "p2.5": float(lo.round(3)),
            "p97.5": float(hi.round(3)), "share_positive": float((d > 0).mean().round(4))}


def run_nested(enc, arm, outer_seeds, n_inner, rhos, progress, pure=(PURE["gemini-2.5-pro"],)):
    """One JSON line per outer world: the inner-split mean of each lottery's train and test win rates."""
    from .protocols import NESTED, inner_sessions, world_sessions, world_votes
    kind, inner = NESTED[arm]
    strata = session_strata(enc)
    for seed in outer_seeds:
        rng = np.random.default_rng(seed)
        mult = world_votes(enc, rng) if kind == "votes" else world_sessions(enc, rng, strata)
        acc = None
        for _ in range(n_inner):
            tr, te = inner(enc, mult, rng, strata) if inner is inner_sessions else inner(enc, mult, rng)
            rows = score_replication(enc, tr, te, rhos, pure=pure)
            if acc is None:
                acc = {r["lottery"]: {"train": np.array(r["train"]), "test": np.array(r["test"])} for r in rows}
            else:
                for r in rows:
                    acc[r["lottery"]]["train"] += r["train"]; acc[r["lottery"]]["test"] += r["test"]
        out = [{"lottery": k, "train": (v["train"] / n_inner).tolist(), "test": (v["test"] / n_inner).tolist(), "p": None}
               for k, v in acc.items()]
        progress.write(json.dumps({"arm": arm, "seed": int(seed), "n_inner": n_inner, "dup_share": None,
                                   "session_share": None, "rows": out}) + "\n")


def nested_world(enc, world, seed, n_inner, rhos, strata, pure=(PURE["gemini-2.5-pro"],)):
    """One outer world and, on that same world, n_inner splits under each split rule.

    world 'sessions': rules 'session' (no session crosses) and 'rows' (the paper's copy-level split).
    world 'votes':    rules 'rows' (the paper's protocol) and 'vote' (no copy of a vote crosses).
    world 'time':     earliest 80% of each language trains, latest 20% tests; the world resamples calendar days
                      inside each side, so there is one split and n_inner is ignored.
    Returns {rule: {lottery: {"train": [...], "test": [...]}}} with inner-split means (percent)."""
    from .protocols import inner_rows, inner_sessions, inner_votes, time_split, world_sessions, world_votes
    if world == "time":
        tr, te = time_split(enc, seed)
        rows = score_replication(enc, tr, te, rhos, pure=pure)
        return {"time": {r["lottery"]: {"train": [100 * x for x in r["train"]], "test": [100 * x for x in r["test"]]} for r in rows}}
    rng = np.random.default_rng(seed)
    mult = world_sessions(enc, rng, strata) if world == "sessions" else world_votes(enc, rng)
    rules = {"sessions": {"session": lambda r: inner_sessions(enc, mult, r, strata), "rows": lambda r: inner_rows(enc, mult, r)},
             "votes": {"rows": lambda r: inner_rows(enc, mult, r), "vote": lambda r: inner_votes(enc, mult, r)}}[world]
    out = {}
    for i, (rule, fn) in enumerate(rules.items()):
        r_rng = np.random.default_rng([seed, i + 1])
        acc = {}
        for _ in range(n_inner):
            tr, te = fn(r_rng)
            for r in score_replication(enc, tr, te, rhos, pure=pure):
                a = acc.setdefault(r["lottery"], {"train": np.zeros(len(r["train"])), "test": np.zeros(len(r["test"]))})
                a["train"] += r["train"]; a["test"] += r["test"]
        out[rule] = {k: {"train": (100 * v["train"] / n_inner).tolist(), "test": (100 * v["test"] / n_inner).tolist()} for k, v in acc.items()}
    return out


def worst_group_contrast(rec, rule, a="rho=0.4", b="rho=0.0"):
    """Worst-group held-out win rate of lottery a minus that of lottery b (groups only, overall excluded)."""
    return min(rec[rule][a]["test"][:-1]) - min(rec[rule][b]["test"][:-1])
