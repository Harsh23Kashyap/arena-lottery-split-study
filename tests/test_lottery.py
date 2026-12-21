import numpy as np
from scipy.optimize import linprog

from maxlot.lottery import group_win_rates, margins_from_counts, pooled_win_rate, solve_robust_lottery


def skew(m, rng):
    a = rng.uniform(-1, 1, (m, m))
    return np.triu(a, 1) - np.triu(a, 1).T


def maxmin_over_groups(M):
    """Direct LP for max_p min_k min_j (p^T M_k)_j, the rho = 1 limit."""
    K, m, _ = M.shape
    c = np.zeros(m + 1); c[-1] = -1
    A = [np.r_[-M[k][:, j], 1.0] for k in range(K) for j in range(m)]
    res = linprog(c, A_ub=np.array(A), b_ub=np.zeros(len(A)), A_eq=[np.r_[np.ones(m), 0]], b_eq=[1],
                  bounds=[(0, None)] * m + [(None, None)], method="highs")
    return res.x[-1]


def test_rock_paper_scissors_is_uniform():
    M = np.array([[[0, 1, -1], [-1, 0, 1], [1, -1, 0]]], float)
    p, v = solve_robust_lottery(M, [1.0], 0.0)
    assert np.allclose(p, 1 / 3, atol=1e-7) and abs(v) < 1e-9


def test_condorcet_winner_is_pure():
    M = np.array([[[0, .2, .3], [-.2, 0, .1], [-.3, -.1, 0]]])
    p, v = solve_robust_lottery(M, [1.0], 0.0)
    assert np.allclose(p, [1, 0, 0], atol=1e-8)
    assert group_win_rates(p, M)[0] == 0.5


def test_rho_zero_is_pooled_maximal_lottery_and_rho_one_is_maxmin():
    rng = np.random.default_rng(0)
    M = np.stack([skew(6, rng) for _ in range(3)])
    w = np.array([0.5, 0.3, 0.2])
    p0, v0 = solve_robust_lottery(M, w, 0.0)
    assert abs(v0) < 1e-8  # symmetric zero-sum game on the pooled matrix has value 0
    assert abs(pooled_win_rate(p0, M, w) - 0.5) < 1e-8
    _, v1 = solve_robust_lottery(M, w, 1.0)
    assert abs(v1 - maxmin_over_groups(M)) < 1e-7


def test_value_falls_with_rho():
    rng = np.random.default_rng(1)
    M = np.stack([skew(5, rng) for _ in range(4)])
    w = np.array([0.4, 0.3, 0.2, 0.1])
    vals = [solve_robust_lottery(M, w, r)[1] for r in np.linspace(0, 1, 6)]
    assert all(a >= b - 1e-9 for a, b in zip(vals, vals[1:]))


def test_margins_smoothing():
    wins = np.zeros((1, 2, 2)); wins[0, 0, 1] = 3; wins[0, 1, 0] = 1
    M = margins_from_counts(wins, alpha=1.0)
    assert np.isclose(M[0, 0, 1], (3 - 1) / (4 + 2)) and np.isclose(M[0, 1, 0], -M[0, 0, 1])
