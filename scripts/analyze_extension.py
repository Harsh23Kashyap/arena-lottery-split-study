"""Endpoints from the sealed run's JSONL outputs. Writes results/extension/endpoints.json (exclusive)."""
import json
import os

import numpy as np

LANGS = ["en", "pl", "ru", "zh"]
MARGIN = 2.0  # equivalence margin for the leakage contrast, win-rate points
TARGETS = {  # BASELINE_FIDELITY.md, fixed before the run
    "R3_gap_overall": {"rho=0.0": -5.97, "rho=0.4": -3.24, "rho=1.0": -1.82, "tol": 0.10},
    "R4_table1": {"rho=0.0": [40.78, 32.69, 32.06, 28.99, 44.06], "rho=0.4": [41.89, 38.01, 37.09, 35.71, 44.24], "tol": 1.5},
    "R5_gemini_weight": {"rho=0.0": 72.97, "rho=0.4": 51.86, "rho=1.0": 34.60, "tol": 1.0},
}
GEMINI = 13


def interval(x):
    x = np.asarray(x, float)
    lo, hi = np.percentile(x, [2.5, 97.5])
    return {"mean": round(float(x.mean()), 3), "p2.5": round(float(lo), 3), "p97.5": round(float(hi), 3),
            "sd": round(float(x.std()), 3), "n": int(len(x)), "share_positive": round(float((x > 0).mean()), 4)}


def worst(rec, rule, lot):
    return min(rec["rules"][rule][lot]["test"][:-1])


def read(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def nested_summary(recs, rules):
    out = {}
    for rule in rules:
        d = [worst(r, rule, "rho=0.4") - worst(r, rule, "rho=0.0") for r in recs]
        lots = recs[0]["rules"][rule]
        per = {}
        for lot in lots:
            te = np.array([r["rules"][rule][lot]["test"] for r in recs])
            tr = np.array([r["rules"][rule][lot]["train"] for r in recs])
            per[lot] = {"test_mean": dict(zip(LANGS + ["overall"], te.mean(0).round(3).tolist())),
                        "train_overall_mean": round(float(tr[:, -1].mean()), 3),
                        "gap_overall": interval(te[:, -1] - tr[:, -1])}
        vs_gemini = {}
        for j, g in enumerate(LANGS + ["overall"]):
            vs_gemini[g] = interval([r["rules"][rule]["rho=0.4"]["test"][j] - r["rules"][rule][f"model={GEMINI}"]["test"][j] for r in recs])
        out[rule] = {"worst_group_gain_rho0.4_vs_rho0": interval(d), "lotteries": per, "rho0.4_minus_gemini": vs_gemini}
    return out


def analyze(out_dir):
    res = {}
    ctrl = read(os.path.join(out_dir, "control-heldout.jsonl"))
    names = [r["lottery"] for r in ctrl[0]["rows"]]
    c = {}
    for n in names:
        te = np.array([[x for x in r["rows"] if x["lottery"] == n][0]["test"] for r in ctrl]) * 100
        tr = np.array([[x for x in r["rows"] if x["lottery"] == n][0]["train"] for r in ctrl]) * 100
        c[n] = {"test_mean": dict(zip(LANGS + ["overall"], te.mean(0).round(3).tolist())),
                "test_se_mc": dict(zip(LANGS + ["overall"], (te.std(0) / np.sqrt(len(ctrl))).round(3).tolist())),
                "test_sd": dict(zip(LANGS + ["overall"], te.std(0).round(3).tolist())),
                "gap_overall_mean": round(float((te[:, -1] - tr[:, -1]).mean()), 3)}
    wts = read(os.path.join(out_dir, "control-weights.jsonl"))
    gem = {k: round(float(np.mean([w["p"][k][GEMINI] for w in wts]) * 100), 3) for k in wts[0]["p"]}
    res["control"] = {"replications": len(ctrl), "dup_share_mean": round(float(np.mean([r["dup_share"] for r in ctrl])), 4),
                      "session_share_mean": round(float(np.mean([r["session_share"] for r in ctrl])), 4),
                      "lotteries": c, "gemini_weight_mean": gem}
    fid = {"R3": {k: {"ours": c[k]["gap_overall_mean"], "reported": v, "within": abs(c[k]["gap_overall_mean"] - v) <= TARGETS["R3_gap_overall"]["tol"]}
                  for k, v in TARGETS["R3_gap_overall"].items() if k != "tol"},
           "R5": {k: {"ours": gem[k], "reported": v, "within": abs(gem[k] - v) <= TARGETS["R5_gemini_weight"]["tol"]}
                  for k, v in TARGETS["R5_gemini_weight"].items() if k != "tol"}}
    fid["R4"] = {}
    for k in ("rho=0.0", "rho=0.4"):
        ours = list(c[k]["test_mean"].values())
        ours = [ours[i] for i in [0, 1, 3, 2, 4]]  # ours is en, pl, ru, zh, overall; Table 1 lists EN, PL, ZH, RU
        rep = TARGETS["R4_table1"][k]
        fid["R4"][k] = {"ours_en_pl_zh_ru_overall": ours, "reported_en_pl_zh_ru_overall": rep,
                        "within": all(abs(a - b) <= TARGETS["R4_table1"]["tol"] for a, b in zip(ours, rep))}
    res["fidelity"] = fid

    prim = read(os.path.join(out_dir, "primary_sessions.jsonl"))
    res["primary"] = nested_summary(prim, ["session", "rows"])
    d = [(worst(r, "session", "rho=0.4") - worst(r, "session", "rho=0.0")) - (worst(r, "rows", "rho=0.4") - worst(r, "rows", "rho=0.0")) for r in prim]
    res["primary"]["leakage_contrast_session_minus_rows"] = interval(d)
    g = res["primary"]["session"]["worst_group_gain_rho0.4_vs_rho0"]
    lc = res["primary"]["leakage_contrast_session_minus_rows"]
    res["decision"] = {
        "gain_for_unseen_sessions": "survives" if g["p2.5"] > 0 else ("reversed" if g["p97.5"] < 0 else "inconclusive"),
        "leakage_contrast": ("tie" if lc["p2.5"] >= -MARGIN and lc["p97.5"] <= MARGIN else
                             "leakage inflates the gain" if lc["p97.5"] < -MARGIN else
                             "leakage hides part of the gain" if lc["p2.5"] > MARGIN else "inconclusive"),
        "margin_points": MARGIN,
    }
    res["secondary_votes"] = nested_summary(read(os.path.join(out_dir, "secondary_votes.jsonl")), ["rows", "vote"])
    res["secondary_time"] = nested_summary(read(os.path.join(out_dir, "secondary_time.jsonl")), ["time"])
    res["secondary_untouched"] = nested_summary(read(os.path.join(out_dir, "secondary_untouched.jsonl")), ["session"])
    with open(os.path.join(out_dir, "endpoints.json"), "x") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res["decision"]))
