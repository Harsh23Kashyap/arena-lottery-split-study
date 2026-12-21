"""Second implementation for the post-hoc re-analysis of panel ruling 1 (results/posthoc-1/endpoints.json).

Written from PROTOCOL.md, AMENDMENT-1.md and the paper's Figure B.4 definitions. Reads the stored per-world records
results/extension/primary_sessions.jsonl and results/amendment-1/amended_sessions.jsonl with the standard library and
numpy only (nothing from src/ or scripts/) and recomputes the figure_b4_paired and G_decomposition blocks. The
split_sizes block replays split streams on the raw data and is not recomputed here (listed under not_covered).
Planted corruptions (reorder, score change, membership change, label flip) must each be rejected.

Usage: python validate/validate_posthoc1.py [--out PATH]   (default results/posthoc-1-validation.json, exclusive)
"""
import argparse
import copy
import hashlib
import json
import os

import numpy as np

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PRIMARY = os.path.join(PKG, "results", "extension", "primary_sessions.jsonl")
AMENDED = os.path.join(PKG, "results", "amendment-1", "amended_sessions.jsonl")
ENDPOINTS = os.path.join(PKG, "results", "posthoc-1", "endpoints.json")
RUNREC = os.path.join(PKG, "results", "posthoc-1-run.json")
N_PRIMARY = 10_000
N_AMENDED = 2_000
SEED0 = 20_000_000
OVERALL = 4  # entries 0 to 3 are en, pl, ru, zh; entry 4 is overall
TOL = 0.0015  # endpoints.json rounds summaries to 3 decimals (shares to 4)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(path):
    with open(path) as fh:
        return [json.loads(x) for x in fh]


def worst(xs):
    return min(xs[0], xs[1], xs[2], xs[3])


def pct(x, q):
    """Linear-interpolation percentile written out by hand."""
    y = sorted(x)
    pos = (len(y) - 1) * q / 100.0
    lo = int(pos // 1)
    hi = min(lo + 1, len(y) - 1)
    return y[lo] + (y[hi] - y[lo]) * (pos - lo)


def summary(x):
    x = [float(v) for v in x]
    n = len(x)
    m = sum(x) / n
    sd = (sum((v - m) ** 2 for v in x) / (n - 1)) ** 0.5
    return {"mean": m, "p2.5": pct(x, 2.5), "p97.5": pct(x, 97.5), "sd": sd, "n": n,
            "share_positive": sum(1 for v in x if v > 0) / n}


def cov(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (n - 1)


def structure(primary, amended):
    problems = []
    if len(primary) != N_PRIMARY:
        problems.append(f"primary has {len(primary)} worlds, expected {N_PRIMARY}")
    if [r["seed"] for r in primary] != list(range(SEED0, SEED0 + len(primary))):
        problems.append("primary seeds are not contiguous from 20,000,000 in file order")
    if len(amended) != N_AMENDED:
        problems.append(f"amended has {len(amended)} worlds, expected {N_AMENDED}")
    if [r["seed"] for r in amended] != list(range(SEED0, SEED0 + len(amended))):
        problems.append("amended seeds are not contiguous from 20,000,000 in file order")
    for name, recs in (("primary", primary), ("amended", amended)):
        for r in recs:
            for rule in ("session", "rows"):
                for lot in ("rho=0.0", "rho=0.4", "rho=1.0", "model=13"):
                    for side in ("train", "test"):
                        v = r["rules"][rule][lot][side]
                        if len(v) != 5 or not all(0.0 <= x <= 100.0 for x in v):
                            problems.append(f"{name} seed {r['seed']} {rule} {lot} {side}: bad vector")
                            break
    return problems


def recompute(primary, amended):
    out = {"figure_b4_paired": {}, "G_decomposition": {}}
    b4 = out["figure_b4_paired"]
    for rule in ("session", "rows"):
        tr0 = [r["rules"][rule]["rho=0.0"]["train"][OVERALL] for r in primary]
        tr1 = [r["rules"][rule]["rho=1.0"]["train"][OVERALL] for r in primary]
        te0 = [r["rules"][rule]["rho=0.0"]["test"][OVERALL] for r in primary]
        te1 = [r["rules"][rule]["rho=1.0"]["test"][OVERALL] for r in primary]
        dtr = [b - a for a, b in zip(tr0, tr1)]
        dte = [b - a for a, b in zip(te0, te1)]
        # gap = test minus train (Figure B.4 sign); its change from rho 0 to rho 1
        dgap = [(d1 - t1) - (d0 - t0) for t0, t1, d0, d1 in zip(tr0, tr1, te0, te1)]
        s_tr, s_te, s_gap = summary(dtr), summary(dte), summary(dgap)
        b4[rule] = {
            "train_overall_rho0_max_abs_dev_from_50": max(abs(v - 50.0) for v in tr0),
            "train_change_rho1_minus_rho0": s_tr,
            "heldout_change_rho1_minus_rho0": s_te,
            "gap_change_rho1_minus_rho0": s_gap,
            "train_share_of_gap_shrinkage_ratio_of_means": -s_tr["mean"] / s_gap["mean"],
            "share_worlds_train_drop_exceeds_heldout_move": sum(1 for a, b in zip(dtr, dte) if -a > abs(b)) / len(dtr),
        }
    for rho in ("rho=0.0", "rho=1.0"):
        d = [r["rules"]["session"][rho]["test"][OVERALL] - r["rules"]["rows"][rho]["test"][OVERALL] for r in primary]
        b4.setdefault("heldout_overall_session_minus_rows", {})[rho] = summary(d)
    b4["rho0_gap_session_minus_rows"] = b4["heldout_overall_session_minus_rows"]["rho=0.0"]

    gd = out["G_decomposition"]

    def g(rules):
        return worst(rules["session"]["rho=0.4"]["test"]) - worst(rules["session"]["rho=0.0"]["test"])

    def g_half(h, side):
        return worst(h["session"][side]["rho=0.4"]) - worst(h["session"][side]["rho=0.0"])

    g16 = [g(r["rules"]) for r in primary[:N_AMENDED]]
    g192 = [g(r["rules"]) for r in amended]
    ga = [g_half(r["halves"], "a") for r in amended]
    gb = [g_half(r["halves"], "b") for r in amended]
    g_all = [g(r["rules"]) for r in primary]
    var16 = cov(g16, g16)
    c = cov(g16, g192)
    gd.update({
        "worlds": len(amended),
        "seeds": [amended[0]["seed"], amended[-1]["seed"]],
        "G16_same_worlds": summary(g16),
        "G192_same_worlds": summary(g192),
        "cov_G16_G192": c,
        "cov_half_a_half_b": cov(ga, gb),
        "var_G16": var16,
        "outer_share_of_var_G16": c / var16,
        "outer_share_of_var_G16_from_halves": cov(ga, gb) / var16,
        "split_variance_per_split": (var16 - c) * 16,
        "outer_sd": c ** 0.5 if c >= 0 else float("nan"),
        "sealed_interval_width_10000_worlds": pct(g_all, 97.5) - pct(g_all, 2.5),
        "outer_only_width_normal": 2 * 1.96 * c ** 0.5 if c >= 0 else float("nan"),
    })
    return out


def flatten(o, prefix=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from flatten(v, f"{prefix}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from flatten(v, f"{prefix}/{i}")
    else:
        yield prefix, o


def compare(ours, theirs):
    """Every numeric leaf in our recomputation must match the reported one within rounding."""
    reported = dict(flatten(theirs))
    checks, failures = 0, []
    for path, v in flatten(ours):
        if path not in reported:
            failures.append(f"{path}: not reported")
            continue
        r = reported[path]
        checks += 1
        tol = 0.00015 if ("share" in path and "share_of" not in path) or path.endswith("_ratio_of_means") else TOL
        if path.endswith("max_abs_dev_from_50"):
            tol = 1e-9
        if isinstance(v, int) and not isinstance(v, bool):
            if v != r:
                failures.append(f"{path}: {r} reported, {v} recomputed")
        elif not abs(float(v) - float(r)) <= tol:  # a NaN fails too
            failures.append(f"{path}: {r} reported, {v:.6f} recomputed")
    return checks, failures


def judge(primary, amended, endpoints):
    probs = structure(primary, amended)
    ours = recompute(primary, amended)
    n, fails = compare(ours, {k: endpoints[k] for k in ours})
    if endpoints.get("lottery_fits") != 0:
        fails.append("lottery_fits is not 0")
    return probs + fails, n, ours


def corruptions(primary, amended, endpoints):
    tests = []

    def run(name, kind, p, a, e):
        problems, _, _ = judge(p, a, e)
        tests.append({"name": name, "kind": kind, "rejected": bool(problems), "first_problem": problems[0] if problems else None})

    p = copy.deepcopy(primary); p[10], p[11] = p[11], p[10]
    run("swap two primary worlds", "reorder", p, amended, endpoints)
    a = copy.deepcopy(amended); a[0], a[-1] = a[-1], a[0]
    run("swap first and last amended worlds", "reorder", primary, a, endpoints)
    p = copy.deepcopy(primary); p[123]["rules"]["session"]["rho=1.0"]["test"][OVERALL] += 25.0
    run("raise one held-out overall score by 25 points", "score change", p, amended, endpoints)
    p = copy.deepcopy(primary); p[5]["rules"]["rows"]["rho=1.0"]["train"][OVERALL] -= 20.0
    run("lower one copy-rule train score by 20 points", "score change", p, amended, endpoints)
    a = copy.deepcopy(amended); a[7]["halves"]["session"]["a"]["rho=0.4"] = [v - 30.0 for v in a[7]["halves"]["session"]["a"]["rho=0.4"]]
    run("lower one world's half-split scores by 30 points", "score change", primary, a, endpoints)
    p = copy.deepcopy(primary)[:-1]
    run("drop the last primary world", "membership change", p, amended, endpoints)
    a = copy.deepcopy(amended) + [copy.deepcopy(amended[0])]
    run("duplicate an amended world at the end", "membership change", primary, a, endpoints)
    p = copy.deepcopy(primary)
    for r in p[:3000]:
        r["rules"]["session"], r["rules"]["rows"] = r["rules"]["rows"], r["rules"]["session"]
    run("swap the session and copy rule labels in 3,000 worlds", "label flip", p, amended, endpoints)
    p = copy.deepcopy(primary)
    for r in p[:2000]:
        s = r["rules"]["session"]
        s["rho=0.0"], s["rho=1.0"] = s["rho=1.0"], s["rho=0.0"]
    run("swap the rho 0 and rho 1 labels in 2,000 worlds", "label flip", p, amended, endpoints)
    e = copy.deepcopy(endpoints); e["figure_b4_paired"]["session"]["heldout_change_rho1_minus_rho0"]["mean"] = 2.481
    run("reported held-out change off by 1 point", "score change", primary, amended, e)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(PKG, "results", "posthoc-1-validation.json"))
    a = ap.parse_args()
    primary, amended = load(PRIMARY), load(AMENDED)
    with open(ENDPOINTS) as fh:
        endpoints = json.load(fh)
    with open(RUNREC) as fh:
        runrec = json.load(fh)
    inputs = {"results/extension/primary_sessions.jsonl": sha(PRIMARY),
              "results/amendment-1/amended_sessions.jsonl": sha(AMENDED),
              "results/posthoc-1/endpoints.json": sha(ENDPOINTS)}
    hash_problems = []
    for rel, h in runrec["inputs"].items():
        if inputs.get(rel) != h:
            hash_problems.append(f"{rel}: sha256 differs from posthoc-1-run.json")
    if runrec["output_sha256"]["results/posthoc-1/endpoints.json"] != inputs["results/posthoc-1/endpoints.json"]:
        hash_problems.append("endpoints.json sha256 differs from posthoc-1-run.json")
    problems, n_checks, ours = judge(primary, amended, endpoints)
    problems = hash_problems + problems
    tests = corruptions(primary, amended, endpoints)
    rec = {
        "validator": "validate/validate_posthoc1.py (second implementation; imports nothing from src/ or scripts/)",
        "label": "post-hoc re-analysis, validated",
        "inputs": inputs,
        "checks": {"numeric_fields_compared": n_checks, "problems": problems,
                   "hashes_match_run_record": not hash_problems},
        "recomputed": {"figure_b4_paired": ours["figure_b4_paired"], "G_decomposition": ours["G_decomposition"]},
        "corruption_tests": tests,
        "not_covered": ["split_sizes (replays the primary split streams on the raw votes; the AMENDMENT-2 "
                        "experiment-level check recounts test sizes from stored test rows for 100 worlds instead)"],
        "passed": not problems and all(t["rejected"] for t in tests),
    }
    with open(a.out, "x") as fh:
        json.dump(rec, fh, indent=1)
    print(f"posthoc-1: {n_checks} numeric fields compared, {len(problems)} problems, "
          f"{sum(t['rejected'] for t in tests)} of {len(tests)} corruptions rejected, passed={rec['passed']}")
    for p in problems[:20]:
        print("  ", p)


if __name__ == "__main__":
    main()
