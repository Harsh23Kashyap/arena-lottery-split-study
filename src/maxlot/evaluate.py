"""Fit lotteries on a train weighting and score them on a test weighting."""
import numpy as np

from .data import win_counts
from .lottery import group_win_rates, margins_from_counts, pooled_win_rate, solve_robust_lottery


def matrices(enc, weight, alpha=1.0):
    wins, counts = win_counts(enc, weight)
    return margins_from_counts(wins, alpha), counts / counts.sum()


def score_replication(enc, train_w, test_w, rhos, pure=(), alpha=1.0):
    """Rows: one per lottery (each rho, then each pure model index in `pure`), with train and test win rates per
    group and overall (pooled with that side's own group weights, as in the released code)."""
    M_tr, w_tr = matrices(enc, train_w, alpha)
    M_te, w_te = matrices(enc, test_w, alpha)
    out = []
    lotteries = []
    for rho in rhos:
        p, _ = solve_robust_lottery(M_tr, w_tr, rho)
        lotteries.append((f"rho={rho:.1f}", p))
    for i in pure:
        p = np.zeros(enc["m"]); p[i] = 1.0
        lotteries.append((f"model={i}", p))
    for name, p in lotteries:
        out.append({
            "lottery": name,
            "train": group_win_rates(p, M_tr).tolist() + [pooled_win_rate(p, M_tr, w_tr)],
            "test": group_win_rates(p, M_te).tolist() + [pooled_win_rate(p, M_te, w_te)],
            "p": p.tolist() if name.startswith("rho") else None,
        })
    return out
