"""AMENDMENT-2: three split rules on the primary's session-resampled worlds, with test sets matched on unique votes.

World s is drawn as in the primary (numpy default_rng(s), then `world_sessions`). In every inner split the row-copy arm
is the paper's split (`inner_rows`); its count of distinct test votes per language is the target that the vote-ID arm
and the session-ID arm then match. Arm streams: default_rng([s, a, TAG]) for a = 1 (rows), 2 (vote), 3 (session).
"""
import hashlib

import numpy as np

from .evaluate import score_replication
from .protocols import inner_rows, world_sessions

TAG = 202
ARMS = ("rows", "vote", "session")
HALF_LOTTERIES = ("rho=0.0", "rho=0.4")


def distinct_test_votes(enc, te):
    return np.bincount(enc["group"][te > 0], minlength=enc["K"])


def matched_votes(enc, mult, rng, target):
    """Per language, target[k] distinct sampled votes (all their copies) test; the other sampled votes train."""
    n = len(mult)
    train = np.zeros(n); test = np.zeros(n)
    for k in range(enc["K"]):
        pos = np.flatnonzero((enc["group"] == k) & (mult > 0))
        rng.shuffle(pos)
        t = int(min(target[k], len(pos)))
        test[pos[:t]] = mult[pos[:t]]
        train[pos[t:]] = mult[pos[t:]]
    return train, test


def matched_sessions(enc, mult, rng, strata, target, sess_rows):
    """Per stratum, shuffled sampled sessions go to test while their kept rows fit under target[k]; the shortfall left
    by a multi-vote session is filled with the next one-vote sessions in the shuffled order. All else trains."""
    s_mult = np.zeros(enc["n_sessions"])
    s_mult[enc["session"]] = mult
    side = np.zeros(enc["n_sessions"])
    for k in range(enc["K"]):
        sess = np.flatnonzero((strata == k) & (s_mult > 0))
        rng.shuffle(sess)
        size = sess_rows[sess]
        cum = np.cumsum(size)
        t = int(target[k])
        take = cum <= t
        stop = int(np.argmin(take)) if not take.all() else len(sess)
        chosen = sess[:stop]
        short = t - (int(cum[stop - 1]) if stop > 0 else 0)
        if short > 0 and stop < len(sess):
            rest = sess[stop:]
            chosen = np.concatenate([chosen, rest[size[stop:] == 1][:short]])
        side[chosen] = 1.0
    on_test = side[enc["session"]]
    return mult * (1.0 - on_test), mult * on_test


def size_stats(enc, tr, te):
    g, K = enc["group"], enc["K"]
    out = {}
    for name, w in (("test", te), ("train", tr)):
        m = w > 0
        out[f"{name}_rows"] = np.bincount(g, weights=w, minlength=K)
        out[f"{name}_votes"] = np.bincount(g[m], minlength=K).astype(float)
        sessions = np.zeros(K)
        for k in range(K):
            sessions[k] = len(np.unique(enc["session"][m & (g == k)]))
        out[f"{name}_sessions"] = sessions
    return out


def digest(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


def audit_record(enc, session_ids, mult, tr, te, rows):
    s_tr = np.unique(enc["session"][tr > 0]); s_te = np.unique(enc["session"][te > 0])
    idx = np.flatnonzero(te > 0)
    return {
        "test_rows": idx.tolist(), "test_counts": te[idx].astype(int).tolist(),
        "train_session_sha256": digest(session_ids[s_tr]), "test_session_sha256": digest(session_ids[s_te]),
        "n_train_sessions": int(len(s_tr)), "n_test_sessions": int(len(s_te)),
        "shared_sessions": int(len(np.intersect1d(s_tr, s_te))),
        "shared_votes": int(((tr > 0) & (te > 0)).sum()),
        "lotteries": {r["lottery"]: {"p": r["p"], "test": [100 * x for x in r["test"]]} for r in rows if r["p"] is not None},
    }


def amended2_world(enc, seed, n_inner, rhos, strata, pure, sess_rows, session_ids=None, tag=TAG):
    """Returns {"arms": {arm: {lottery: {"train", "test"}}}, "halves": {arm: {"a"|"b": {lottery: test}}},
    "sizes": {arm: {stat: per-language mean}}, "max_vote_mismatch": {arm: int}, "audit": {...} or None}, percent.

    With session_ids given, the first inner split of each arm is kept for the experiment-level check."""
    rng = np.random.default_rng(seed)
    mult = world_sessions(enc, rng, strata)
    rngs = {arm: np.random.default_rng([seed, a + 1, tag]) for a, arm in enumerate(ARMS)}
    half = n_inner // 2
    acc = {arm: {} for arm in ARMS}
    acc_h = {arm: {"a": {}, "b": {}} for arm in ARMS}
    sizes = {arm: {} for arm in ARMS}
    mismatch = {arm: 0 for arm in ARMS}
    audit = None
    if session_ids is not None:
        idx = np.flatnonzero(mult > 0)
        audit = {"world_rows": idx.tolist(), "world_counts": mult[idx].astype(int).tolist(), "arms": {}}
    for j in range(n_inner):
        tr_r, te_r = inner_rows(enc, mult, rngs["rows"])
        target = distinct_test_votes(enc, te_r)
        splits = {"rows": (tr_r, te_r),
                  "vote": matched_votes(enc, mult, rngs["vote"], target),
                  "session": matched_sessions(enc, mult, rngs["session"], strata, target, sess_rows)}
        for arm, (tr, te) in splits.items():
            rows = score_replication(enc, tr, te, rhos, pure=pure)
            for r in rows:
                a = acc[arm].setdefault(r["lottery"], {"train": np.zeros(len(r["train"])), "test": np.zeros(len(r["test"]))})
                a["train"] += r["train"]; a["test"] += r["test"]
                if r["lottery"] in HALF_LOTTERIES:
                    h = acc_h[arm]["a" if j < half else "b"]
                    h.setdefault(r["lottery"], np.zeros(len(r["test"])))
                    h[r["lottery"]] += r["test"]
            st = size_stats(enc, tr, te)
            for key, v in st.items():
                sizes[arm][key] = sizes[arm].get(key, 0) + v / n_inner
            mismatch[arm] = max(mismatch[arm], int(np.abs(distinct_test_votes(enc, te) - target).max()))
            if audit is not None and j == 0:
                audit["arms"][arm] = audit_record(enc, session_ids, mult, tr, te, rows)
    out = {arm: {k: {"train": (100 * v["train"] / n_inner).tolist(), "test": (100 * v["test"] / n_inner).tolist()}
                 for k, v in acc[arm].items()} for arm in ARMS}
    halves = {arm: {s: {k: (100 * v / (half if s == "a" else n_inner - half)).tolist() for k, v in d.items()}
                    for s, d in acc_h[arm].items()} for arm in ARMS}
    sizes = {arm: {k: np.round(v, 3).tolist() for k, v in d.items()} for arm, d in sizes.items()}
    return {"arms": out, "halves": halves, "sizes": sizes, "max_vote_mismatch": mismatch, "audit": audit}
