import numpy as np
import pandas as pd

from maxlot import protocols as P
from maxlot.experiment import nested_world, worst_group_contrast


def toy(n=600, K=4, m=5, seed=0):
    rng = np.random.default_rng(seed)
    sess = np.repeat(np.arange(n // 2), 2)[:n]
    rng.shuffle(sess)
    a = rng.integers(0, m, n); b = (a + rng.integers(1, m, n)) % m
    t = np.sort(rng.integers(0, 10**15, n))
    return {"group": rng.integers(0, K, n), "a": a, "b": b, "outcome": rng.integers(0, 3, n), "session": sess,
            "n_sessions": int(sess.max()) + 1, "order": rng.integers(1, 3, n), "time": t,
            "day": t // (86_400 * 10**9), "K": K, "m": m}


def authors_reference(df, languages, seed, train_frac=0.8):
    """The held-out split as described in the paper's appendix and released pipeline, written with pandas."""
    rng = np.random.default_rng(seed)
    boot = df.iloc[rng.integers(0, len(df), size=len(df))].reset_index(drop=True)
    tr, te = [], []
    for lang in languages:
        part = boot[boot["language"] == lang]
        idx = np.arange(len(part)); rng.shuffle(idx)
        n_train = int(train_frac * len(part))
        tr.append(part.iloc[idx[:n_train]]); te.append(part.iloc[idx[n_train:]])
    return pd.concat(tr)["row"].value_counts(), pd.concat(te)["row"].value_counts()


def test_paper_split_replays_reference_stream():
    enc = toy()
    df = pd.DataFrame({"row": np.arange(len(enc["group"])), "language": enc["group"]})
    for seed in (42, 100042):
        tr, te = P.paper_split(enc, seed)
        rtr, rte = authors_reference(df, [0, 1, 2, 3], seed)
        assert np.array_equal(tr, rtr.reindex(range(len(tr)), fill_value=0).to_numpy(float))
        assert np.array_equal(te, rte.reindex(range(len(te)), fill_value=0).to_numpy(float))


def test_paper_split_overlap_near_one_minus_exp():
    enc = toy(n=20000)
    dup, _ = P.paper_split_overlap(enc, 7)
    assert abs(dup - (1 - np.exp(-0.8))) < 0.02


def test_grouped_rules_never_cross():
    enc = toy(); strata = P.session_strata(enc)
    rng = np.random.default_rng(3)
    for mult in (P.world_votes(enc, rng), P.world_sessions(enc, rng, strata)):
        tr, te = P.inner_votes(enc, mult, rng)
        assert not np.any((tr > 0) & (te > 0)) and np.array_equal(tr + te, mult)
        tr, te = P.inner_sessions(enc, mult, rng, strata)
        s_tr = set(enc["session"][tr > 0]); s_te = set(enc["session"][te > 0])
        assert not (s_tr & s_te) and np.array_equal(tr + te, mult)
        tr, te = P.inner_rows(enc, mult, rng)
        assert np.array_equal(tr + te, mult)


def test_time_split_trains_on_the_past():
    enc = toy()
    tr, te = P.time_split(enc, 0)
    for k in range(enc["K"]):
        g = enc["group"] == k
        assert enc["time"][g & (tr > 0)].max() <= enc["time"][g & (te > 0)].min()


def test_nested_world_shapes():
    enc = toy(); strata = P.session_strata(enc)
    for world, rules in (("sessions", {"session", "rows"}), ("votes", {"rows", "vote"}), ("time", {"time"})):
        rec = nested_world(enc, world, 11, 2, [0.0, 0.4], strata, pure=(0,))
        assert set(rec) == rules
        for rule in rules:
            assert set(rec[rule]) == {"rho=0.0", "rho=0.4", "model=0"}
            assert np.isfinite(worst_group_contrast(rec, rule))
