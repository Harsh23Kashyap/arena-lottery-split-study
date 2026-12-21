"""Robust maximal lotteries: the TV-ball linear program of Theorem 6 in Khalaf et al. (ICML 2026), solved with HiGHS.

Written from the paper's statement of the LP, not from the authors' code.
"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix


def margins_from_counts(wins, alpha=1.0):
    """wins[k, i, j] = (weighted) votes in group k where i beat j. Returns M[k] with
    M_ij = (w_ij - w_ji) / (w_ij + w_ji + 2 alpha), the smoothing used in the released LMArena pipeline."""
    diff = wins - np.swapaxes(wins, 1, 2)
    tot = wins + np.swapaxes(wins, 1, 2)
    M = np.where(tot > 0, diff / (tot + 2.0 * alpha), 0.0)
    idx = np.arange(wins.shape[1])
    M[:, idx, idx] = 0.0
    return M


def solve_robust_lottery(M, w0, rho):
    """M: (K, m, m) skew-symmetric group margin matrices; w0: (K,) group weights; rho: TV radius.

    Variables x = [p (m), t, mu (m), lam (m), gamma (m*K, row a then k)]. Maximise t subject to
      t <= mu_a - 2 rho lam_a + sum_k w0_k gamma_ak,   mu_a + gamma_ak <= (p^T M_k)_a,   |gamma_ak| <= lam_a.
    Returns (p, t)."""
    M = np.asarray(M, float)
    w0 = np.asarray(w0, float)
    K, m, _ = M.shape
    n_var = 3 * m + 1 + m * K
    P, T, MU, LAM, G = 0, m, m + 1, 2 * m + 1, 3 * m + 1
    rows, cols, vals = [], [], []
    r = 0
    for a in range(m):
        rows += [r, r, r]; cols += [T, MU + a, LAM + a]; vals += [1.0, -1.0, 2.0 * rho]
        for k in range(K):
            rows.append(r); cols.append(G + a * K + k); vals.append(-w0[k])
        r += 1
    for a in range(m):
        for k in range(K):
            g = G + a * K + k
            rows += [r, r]; cols += [MU + a, g]; vals += [1.0, 1.0]
            for i in range(m):
                if M[k, i, a] != 0.0:
                    rows.append(r); cols.append(P + i); vals.append(-M[k, i, a])
            r += 1
            rows += [r, r]; cols += [g, LAM + a]; vals += [1.0, -1.0]; r += 1
            rows += [r, r]; cols += [g, LAM + a]; vals += [-1.0, -1.0]; r += 1
    A_ub = coo_matrix((vals, (rows, cols)), shape=(r, n_var)).tocsr()
    b_ub = np.zeros(r)
    A_eq = np.zeros((1, n_var)); A_eq[0, :m] = 1.0
    c = np.zeros(n_var); c[T] = -1.0
    bounds = [(0, None)] * m + [(None, None)] * (m + 1) + [(0, None)] * m + [(None, None)] * (m * K)
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=[1.0], bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(f"LP failed: status {res.status}, {res.message}")
    p = np.clip(res.x[:m], 0.0, None)
    p /= p.sum()
    return p, float(res.x[T])


def group_win_rates(p, M):
    """Per-group guaranteed win rate 0.5 (1 + min_j (p^T M_k)_j), the metric of the paper's held-out evaluation."""
    return 0.5 * (1.0 + np.einsum("i,kij->kj", p, M).min(axis=1))


def pooled_win_rate(p, M, w):
    pooled = np.einsum("k,kij->ij", np.asarray(w, float), M)
    return 0.5 * (1.0 + float((p @ pooled).min()))
