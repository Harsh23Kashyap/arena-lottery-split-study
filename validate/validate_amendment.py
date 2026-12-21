"""Second implementation for AMENDMENT-1, written from AMENDMENT-1.md and PROTOCOL.md.

Reads results/amendment-1/amended_sessions.jsonl and results/extension/primary_sessions.jsonl with the standard
library and numpy only (nothing from src/ or scripts/), recomputes D_amended, its percentile interval, the decision
label and the variance parts, compares them with results/amendment-1/endpoints.json, and plants corruptions that each
must be rejected. Writes results/amendment-1-validation.json (exclusive).
"""
import copy
import hashlib
import json
import os
import sys

import numpy as np

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
AMD = os.path.join(PKG, "results", "amendment-1")
PRIMARY = os.path.join(PKG, "results", "extension", "primary_sessions.jsonl")
SEEDS = list(range(20_000_000, 20_002_000))
K = 192
LOTS = ("rho=0.0", "rho=0.4", "rho=1.0", "model=13")
MARGIN = 2.0
TOL = 0.0015  # endpoints.json rounds to 3 decimals


def worst_four(xs):
    """Minimum over the four languages; the fifth entry is overall and is excluded."""
    a, b, c, d = xs[0], xs[1], xs[2], xs[3]
    return min(min(a, b), min(c, d))


def world_d(rules):
    s = worst_four(rules["session"]["rho=0.4"]["test"]) - worst_four(rules["session"]["rho=0.0"]["test"])
    r = worst_four(rules["rows"]["rho=0.4"]["test"]) - worst_four(rules["rows"]["rho=0.0"]["test"])
    return s - r


def half_d(halves, side):
    h = halves
    s = worst_four(h["session"][side]["rho=0.4"]) - worst_four(h["session"][side]["rho=0.0"])
    r = worst_four(h["rows"][side]["rho=0.4"]) - worst_four(h["rows"][side]["rho=0.0"])
    return s - r


def pct(x, q):
    """Linear-interpolation percentile written out (numpy's default method), checked against np.percentile."""
    y = sorted(x)
    pos = (len(y) - 1) * q / 100.0
    lo = int(np.floor(pos)); hi = min(lo + 1, len(y) - 1)
    return y[lo] + (y[hi] - y[lo]) * (pos - lo)


def decide(lo, hi):
    if lo >= -MARGIN and hi <= MARGIN:
        return "tie"
    if hi < -MARGIN:
        return "leakage inflates the gain"
    if lo > MARGIN:
        return "leakage hides part of the gain"
    return "inconclusive"


def sample_cov(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (len(x) - 1)


def structural(amd):
    """Seeds, counts, shapes, bounds and the half-mean identity. Returns a list of problems."""
    out = []
    if [r["seed"] for r in amd] != SEEDS:
        out.append("seed list differs from 20,000,000 to 20,001,999 in order")
    for r in amd:
        if r.get("n_inner") != K:
            out.append(f"world {r['seed']}: n_inner {r.get('n_inner')}")
            break
        for rule in ("session", "rows"):
            if set(r["rules"][rule]) != set(LOTS):
                out.append(f"world {r['seed']} {rule}: lotteries {sorted(r['rules'][rule])}")
                return out
            for lot in LOTS:
                for side in ("train", "test"):
                    v = r["rules"][rule][lot][side]
                    if len(v) != 5 or any(not (0.0 <= x <= 50.0 + 1e-9) for x in v):
                        out.append(f"world {r['seed']} {rule} {lot} {side}: shape or bound")
                        return out
            for lot in ("rho=0.0", "rho=0.4"):
                a, b = r["halves"][rule]["a"][lot], r["halves"][rule]["b"][lot]
                full = r["rules"][rule][lot]["test"]
                if any(abs((x + y) / 2 - z) > 1e-9 for x, y, z in zip(a, b, full)):
                    out.append(f"world {r['seed']} {rule} {lot}: halves do not average to the 192-split mean")
                    return out
    return out


def recompute(amd, prim):
    d192 = [world_d(r["rules"]) for r in amd]
    d16 = [world_d(prim[s]["rules"]) for s in SEEDS]
    g = [worst_four(r["rules"]["session"]["rho=0.4"]["test"]) - worst_four(r["rules"]["session"]["rho=0.0"]["test"]) for r in amd]
    da = [half_d(r["halves"], "a") for r in amd]
    db = [half_d(r["halves"], "b") for r in amd]
    lo, hi = pct(d192, 2.5), pct(d192, 97.5)
    cov = sample_cov(d16, d192)
    return {"D_mean": sum(d192) / len(d192), "D_lo": lo, "D_hi": hi, "label": decide(lo, hi),
            "G_mean": sum(g) / len(g), "cov": cov, "cov_half": sample_cov(da, db),
            "var16": sample_cov(d16, d16), "var192": sample_cov(d192, d192), "d192": d192}


def compare(mine, ep):
    checks = []
    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
    add("D_amended mean", abs(mine["D_mean"] - ep["D_amended"]["mean"]) <= TOL, f"{mine['D_mean']:.4f} vs {ep['D_amended']['mean']}")
    add("D_amended p2.5", abs(mine["D_lo"] - ep["D_amended"]["p2.5"]) <= TOL, f"{mine['D_lo']:.4f} vs {ep['D_amended']['p2.5']}")
    add("D_amended p97.5", abs(mine["D_hi"] - ep["D_amended"]["p97.5"]) <= TOL, f"{mine['D_hi']:.4f} vs {ep['D_amended']['p97.5']}")
    add("percentile written out matches numpy", abs(mine["D_lo"] - float(np.percentile(mine["d192"], 2.5))) < 1e-9)
    add("decision label", mine["label"] == ep["decision"]["leakage_contrast_amended"], f"{mine['label']} vs {ep['decision']['leakage_contrast_amended']}")
    add("G amended mean", abs(mine["G_mean"] - ep["G_session_amended"]["mean"]) <= TOL)
    vd = ep["variance_decomposition"]
    add("cov D16 D192", abs(mine["cov"] - vd["cov_D16_D192"]) <= 1e-4 + 1e-4 * abs(vd["cov_D16_D192"]))
    add("cov halves", abs(mine["cov_half"] - vd["cov_half_a_half_b"]) <= 1e-4 + 1e-4 * abs(vd["cov_half_a_half_b"]))
    add("var D16", abs(mine["var16"] - vd["var_D16"]) <= 1e-4 + 1e-4 * vd["var_D16"])
    add("var D192", abs(mine["var192"] - vd["var_D192"]) <= 1e-4 + 1e-4 * vd["var_D192"])
    return checks


def full_check(amd, prim, ep):
    problems = structural(amd)
    if problems:
        return False, problems, []
    checks = compare(recompute(amd, prim), ep)
    return all(c["ok"] for c in checks), [c["name"] for c in checks if not c["ok"]], checks


def corruptions(amd):
    """Each returns a corrupted copy; full_check must fail on every one."""
    def swap_worlds(a):
        b = copy.deepcopy(a); b[10], b[11] = b[11], b[10]; return b
    def drop_world(a):
        b = copy.deepcopy(a); del b[500]; return b
    def score_up(a):
        b = copy.deepcopy(a)
        for r in b[:400]:
            r["rules"]["session"]["rho=0.4"]["test"] = [x + 3.0 if i < 4 else x for i, x in enumerate(r["rules"]["session"]["rho=0.4"]["test"])]
        return b
    def rules_swapped(a):
        b = copy.deepcopy(a)
        for r in b:
            r["rules"]["session"], r["rules"]["rows"] = r["rules"]["rows"], r["rules"]["session"]
        return b
    def lottery_swapped(a):
        b = copy.deepcopy(a)
        for r in b[:1000]:
            s = r["rules"]["rows"]; s["rho=0.0"], s["rho=0.4"] = s["rho=0.4"], s["rho=0.0"]
        return b
    def wrong_k(a):
        b = copy.deepcopy(a); b[3]["n_inner"] = 16; return b
    def out_of_bound(a):
        b = copy.deepcopy(a); b[7]["rules"]["rows"]["rho=1.0"]["train"][2] = 51.0; return b
    def half_tampered(a):
        b = copy.deepcopy(a); b[9]["halves"]["session"]["a"]["rho=0.4"][0] += 1.0; return b
    def overall_into_worst(a):
        b = copy.deepcopy(a)
        for r in b:
            t = r["rules"]["session"]["rho=0.0"]["test"]; t[0], t[4] = t[4], t[0]
        return b
    return [("two worlds swapped", swap_worlds), ("one world dropped", drop_world),
            ("session rho 0.4 raised 3 points in 400 worlds", score_up), ("rule labels swapped", rules_swapped),
            ("copy-rule rho 0 and rho 0.4 swapped in 1,000 worlds", lottery_swapped), ("n_inner changed in one world", wrong_k),
            ("one train value above 50", out_of_bound), ("one half mean tampered", half_tampered),
            ("overall moved into a language slot", overall_into_worst)]


def main():
    out_path = os.path.join(PKG, "results", "amendment-1-validation.json")
    amd = [json.loads(l) for l in open(os.path.join(AMD, "amended_sessions.jsonl"))]
    want = set(SEEDS)
    prim = {}
    for line in open(PRIMARY):
        r = json.loads(line)
        if r["seed"] in want:
            prim[r["seed"]] = r
    ep = json.load(open(os.path.join(AMD, "endpoints.json")))
    passed, failed, checks = full_check(amd, prim, ep)
    mine = recompute(amd, prim)
    tests = []
    for name, fn in corruptions(amd):
        ok, fails, _ = full_check(fn(amd), prim, ep)
        tests.append({"name": name, "rejected": not ok, "failed_checks": fails[:4]})
    progress = [json.loads(l) for l in open(os.path.join(AMD, "progress.jsonl"))]
    rc_ok = all(p.get("returncode") == 0 for p in progress if p["event"] == "end") and len([p for p in progress if p["event"] == "end"]) == 2
    rec = {
        "validator": "validate/validate_amendment.py",
        "inputs": {rel: hashlib.sha256(open(os.path.join(PKG, rel), "rb").read()).hexdigest()
                          for rel in ("results/amendment-1/amended_sessions.jsonl", "results/amendment-1/endpoints.json")},
        "worlds": len(amd), "n_inner": K,
        "recomputed": {"D_amended_mean": round(mine["D_mean"], 4), "D_amended_p2.5": round(mine["D_lo"], 4),
                       "D_amended_p97.5": round(mine["D_hi"], 4), "label": mine["label"],
                       "G_session_amended_mean": round(mine["G_mean"], 4), "cov_D16_D192": round(mine["cov"], 4),
                       "cov_half_a_half_b": round(mine["cov_half"], 4), "var_D16": round(mine["var16"], 4),
                       "var_D192": round(mine["var192"], 4)},
        "checks": checks + [{"name": "both parts returned 0", "ok": rc_ok}],
        "structural_problems": failed if not checks else [],
        "corruption_tests": tests,
        "passed": bool(passed and rc_ok and all(t["rejected"] for t in tests)),
    }
    with open(out_path, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"passed": rec["passed"], "recomputed": rec["recomputed"],
                      "rejected": sum(t["rejected"] for t in tests), "of": len(tests)}))
    return 0 if rec["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
