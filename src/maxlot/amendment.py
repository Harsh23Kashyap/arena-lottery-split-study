"""AMENDMENT-1: the primary's worlds again, with many more inner splits per world on fresh inner streams.

The outer world for seed s is drawn exactly as in `experiment.nested_world` (numpy default_rng(s), then
`world_sessions`), so world s here is world s of the primary. The inner stream of rule i is default_rng([s, i + 1, TAG]),
which never coincides with the primary's default_rng([s, i + 1]).
"""
import numpy as np

from .evaluate import score_replication
from .protocols import inner_rows, inner_sessions, world_sessions

TAG = 101
HALF_LOTTERIES = ("rho=0.0", "rho=0.4")


def amended_world(enc, seed, n_inner, rhos, strata, pure, tag=TAG):
    """Returns {"rules": {rule: {lottery: {"train", "test"}}}, "halves": {rule: {"a"|"b": {lottery: test}}}}, percent.

    "a" averages inner splits 1 to n_inner/2 and "b" the rest, for the rho 0 and rho 0.4 lotteries only."""
    rng = np.random.default_rng(seed)
    mult = world_sessions(enc, rng, strata)
    rules = {"session": lambda r: inner_sessions(enc, mult, r, strata), "rows": lambda r: inner_rows(enc, mult, r)}
    half = n_inner // 2
    out, halves = {}, {}
    for i, (rule, fn) in enumerate(rules.items()):
        r_rng = np.random.default_rng([seed, i + 1, tag]) if tag is not None else np.random.default_rng([seed, i + 1])
        acc, acc_h = {}, {"a": {}, "b": {}}
        for j in range(n_inner):
            tr, te = fn(r_rng)
            for r in score_replication(enc, tr, te, rhos, pure=pure):
                a = acc.setdefault(r["lottery"], {"train": np.zeros(len(r["train"])), "test": np.zeros(len(r["test"]))})
                a["train"] += r["train"]; a["test"] += r["test"]
                if r["lottery"] in HALF_LOTTERIES:
                    h = acc_h["a" if j < half else "b"]
                    h.setdefault(r["lottery"], np.zeros(len(r["test"])))
                    h[r["lottery"]] += r["test"]
        out[rule] = {k: {"train": (100 * v["train"] / n_inner).tolist(), "test": (100 * v["test"] / n_inner).tolist()}
                     for k, v in acc.items()}
        halves[rule] = {s: {k: (100 * v / (half if s == "a" else n_inner - half)).tolist() for k, v in d.items()}
                        for s, d in acc_h.items()}
    return {"rules": out, "halves": halves}
