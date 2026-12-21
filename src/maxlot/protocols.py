"""Train and test weightings for one replication of each held-out protocol.

Each function returns (train_weight, test_weight): one non-negative multiplicity per vote row.

  paper_split    the released protocol: resample all rows with replacement, then split each language 80/20.
                 It reproduces the authors' random stream for a given seed, so seeds 42 + 100000 b give their splits.
  vote_split     the same row resample, then split the distinct sampled votes of each language 80/20 (no copies cross).
  session_split  resample sessions with replacement, then split the distinct sampled sessions 80/20 (stratified by
                 the language of the session's first vote); no vote and no session crosses.
  session_plain_split  one 80/20 session split with no resampling.
  time_split     earliest 80% of each language's votes train, latest 20% test, with a day-cluster resample per side.
"""
import numpy as np


def paper_split(enc, seed, train_frac=0.8):
    rng = np.random.default_rng(seed)
    n = len(enc["group"])
    boot = rng.integers(0, n, size=n)
    g_boot = enc["group"][boot]
    train = np.zeros(n); test = np.zeros(n)
    for k in range(enc["K"]):
        pos = np.flatnonzero(g_boot == k)
        if len(pos) == 0:
            continue
        n_train = int(train_frac * len(pos))
        order = np.arange(len(pos))
        rng.shuffle(order)
        np.add.at(train, boot[pos[order[:n_train]]], 1.0)
        np.add.at(test, boot[pos[order[n_train:]]], 1.0)
    return train, test


def paper_split_overlap(enc, seed, train_frac=0.8):
    """Share of test rows whose source vote also appears in train, and share whose session appears in train."""
    tr, te = paper_split(enc, seed, train_frac)
    return _overlap(enc, tr, te)


def _overlap(enc, tr, te):
    dup = float(te[tr > 0].sum() / te.sum())
    s_train = np.zeros(enc["n_sessions"], bool)
    s_train[enc["session"][tr > 0]] = True
    sess = float(te[s_train[enc["session"]]].sum() / te.sum())
    return dup, sess


def vote_split(enc, seed, train_frac=0.8):
    """The paper's resample, but the split assigns whole source votes: all copies of a vote land on one side."""
    rng = np.random.default_rng(seed)
    n = len(enc["group"])
    mult = np.bincount(rng.integers(0, n, size=n), minlength=n).astype(float)
    train = np.zeros(n); test = np.zeros(n)
    for k in range(enc["K"]):
        pos = np.flatnonzero((enc["group"] == k) & (mult > 0))
        rng.shuffle(pos)
        n_train = int(train_frac * len(pos))
        train[pos[:n_train]] = mult[pos[:n_train]]
        test[pos[n_train:]] = mult[pos[n_train:]]
    return train, test


def session_strata(enc):
    """Stratum of each session: the language group of its lowest evaluation_order vote among the kept rows."""
    order = np.lexsort((enc["order"], enc["session"]))
    first = np.ones(len(order), bool)
    first[1:] = enc["session"][order][1:] != enc["session"][order][:-1]
    strata = np.empty(enc["n_sessions"], np.int64)
    strata[enc["session"][order][first]] = enc["group"][order][first]
    return strata


def session_split(enc, seed, train_frac=0.8, strata=None):
    """Resample sessions with replacement inside each stratum, then split the sampled sessions 80/20 per stratum,
    so all copies of a session, and every vote in it, land on one side."""
    rng = np.random.default_rng(seed)
    if strata is None:
        strata = session_strata(enc)
    s_train = np.zeros(enc["n_sessions"]); s_test = np.zeros(enc["n_sessions"])
    for k in range(enc["K"]):
        sess = np.flatnonzero(strata == k)
        if len(sess) == 0:
            continue
        mult = np.bincount(rng.integers(0, len(sess), size=len(sess)), minlength=len(sess)).astype(float)
        drawn = np.flatnonzero(mult > 0)
        rng.shuffle(drawn)
        n_train = int(train_frac * len(drawn))
        s_train[sess[drawn[:n_train]]] = mult[drawn[:n_train]]
        s_test[sess[drawn[n_train:]]] = mult[drawn[n_train:]]
    return s_train[enc["session"]], s_test[enc["session"]]


def session_plain_split(enc, seed, train_frac=0.8, strata=None):
    """No resampling: split the sessions of each stratum 80/20 once."""
    rng = np.random.default_rng(seed)
    if strata is None:
        strata = session_strata(enc)
    s_train = np.zeros(enc["n_sessions"])
    for k in range(enc["K"]):
        sess = np.flatnonzero(strata == k)
        rng.shuffle(sess)
        s_train[sess[:int(train_frac * len(sess))]] = 1.0
    train = s_train[enc["session"]]
    return train, 1.0 - train


def per_language_bootstrap(enc, seed):
    """The released Figure 4 resample: rows with replacement inside each language, in language order."""
    rng = np.random.default_rng(seed)
    n = len(enc["group"])
    w = np.zeros(n)
    for k in range(enc["K"]):
        pos = np.flatnonzero(enc["group"] == k)
        if len(pos):
            np.add.at(w, pos[rng.integers(0, len(pos), size=len(pos))], 1.0)
    return w


PROTOCOLS = {"paper": paper_split, "vote": vote_split, "session": session_split, "session_plain": session_plain_split}


def time_split(enc, seed, train_frac=0.8):
    """Earliest 80% of each language's votes train, latest 20% test; then resample calendar days with replacement
    inside each side (days are the cluster, so within-day dependence is kept)."""
    rng = np.random.default_rng(seed)
    n = len(enc["group"])
    train = np.zeros(n); test = np.zeros(n)
    day = enc["day"]
    for k in range(enc["K"]):
        pos = np.flatnonzero(enc["group"] == k)
        pos = pos[np.argsort(enc["time"][pos], kind="stable")]
        n_train = int(train_frac * len(pos))
        for side, rows in ((train, pos[:n_train]), (test, pos[n_train:])):
            days = np.unique(day[rows])
            draw = np.bincount(rng.integers(0, len(days), size=len(days)), minlength=len(days))
            mult = dict(zip(days.tolist(), draw.tolist()))
            side[rows] += np.array([mult[d] for d in day[rows]], float)
    return train, test


PROTOCOLS["time"] = time_split


# Nested design: an outer resample (the "world") and several inner 80/20 splits of that world.

def world_votes(enc, rng):
    n = len(enc["group"])
    return np.bincount(rng.integers(0, n, size=n), minlength=n).astype(float)


def world_sessions(enc, rng, strata):
    mult = np.zeros(enc["n_sessions"])
    for k in range(enc["K"]):
        sess = np.flatnonzero(strata == k)
        if len(sess):
            np.add.at(mult, sess[rng.integers(0, len(sess), size=len(sess))], 1.0)
    return mult[enc["session"]]


def inner_rows(enc, mult, rng, train_frac=0.8):
    """Split the copies of each language at random (the paper's split: copies of one vote may land on both sides)."""
    n = len(mult)
    train = np.zeros(n); test = np.zeros(n)
    for k in range(enc["K"]):
        pos = np.flatnonzero((enc["group"] == k) & (mult > 0))
        copies = np.repeat(pos, mult[pos].astype(np.int64))
        rng.shuffle(copies)
        n_train = int(train_frac * len(copies))
        np.add.at(train, copies[:n_train], 1.0)
        np.add.at(test, copies[n_train:], 1.0)
    return train, test


def inner_votes(enc, mult, rng, train_frac=0.8):
    n = len(mult)
    train = np.zeros(n); test = np.zeros(n)
    for k in range(enc["K"]):
        pos = np.flatnonzero((enc["group"] == k) & (mult > 0))
        rng.shuffle(pos)
        n_train = int(train_frac * len(pos))
        train[pos[:n_train]] = mult[pos[:n_train]]
        test[pos[n_train:]] = mult[pos[n_train:]]
    return train, test


def inner_sessions(enc, mult, rng, strata, train_frac=0.8):
    s_mult = np.zeros(enc["n_sessions"])
    s_mult[enc["session"]] = mult
    side = np.zeros(enc["n_sessions"])
    for k in range(enc["K"]):
        sess = np.flatnonzero((strata == k) & (s_mult > 0))
        rng.shuffle(sess)
        side[sess[:int(train_frac * len(sess))]] = 1.0
    on_train = side[enc["session"]]
    return mult * on_train, mult * (1.0 - on_train)


NESTED = {
    "paper_nested": ("votes", inner_rows),
    "vote_nested": ("votes", inner_votes),
    "session_nested": ("sessions", inner_sessions),
}
