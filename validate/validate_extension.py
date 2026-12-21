"""Separate validator for the sealed run in results/extension.

Written from PROTOCOL.md, BASELINE_FIDELITY.md (paper targets) and the paper's held-out metric
0.5 (1 + min_j (p' M_test)_j). It reads only raw outputs and the raw data shards, and imports nothing from src/ or
scripts/. Vector layout in every win-rate list: [en, pl, ru, zh, overall], languages in descending vote count
(derived below from the data, not assumed).

Usage: validate_extension.py [--out results/extension-validation.json] [--ext results/extension]
"""
import argparse
import copy
import glob
import gzip
import hashlib
import json
import os

import numpy as np
import pandas as pd

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(PKG, "..", "..", "cache", "datasets", "hf-lmarena-arena-human-preference-140k-6322995", "raw")
# The 23 models of the released pipeline (paper, Appendix B model list; same names as the release).
MODELS = {
    "chatgpt-4o-latest-20250326", "claude-3-5-haiku-20241022", "claude-3-5-sonnet-20241022",
    "claude-3-7-sonnet-20250219", "claude-3-7-sonnet-20250219-thinking-32k", "claude-opus-4-20250514",
    "claude-opus-4-20250514-thinking-16k", "claude-sonnet-4-20250514", "claude-sonnet-4-20250514-thinking-32k",
    "deepseek-r1-0528", "deepseek-v3-0324", "gemini-2.0-flash-001", "gemini-2.5-flash", "gemini-2.5-pro",
    "gemma-3-27b-it", "gpt-4.1-mini-2025-04-14", "llama-4-maverick-03-26-experimental",
    "llama-4-maverick-17b-128e-instruct", "mistral-medium-2505", "o3-2025-04-16", "o4-mini-2025-04-16",
    "qwen3-235b-a22b-no-thinking", "qwen3-30b-a3b",
}
GEMINI_INDEX = sorted(MODELS).index("gemini-2.5-pro")  # 13 in alphabetical order, the release pipeline's order

# Part: (file, seed range, rule names, lottery labels). From PROTOCOL.md, Methods.
PARTS = {
    "primary_sessions": ("primary_sessions.jsonl", range(20_000_000, 20_010_000), ("session", "rows")),
    "secondary_votes": ("secondary_votes.jsonl", range(30_000_000, 30_002_000), ("rows", "vote")),
    "secondary_time": ("secondary_time.jsonl", range(40_000_000, 40_010_000), ("time",)),
    "secondary_untouched": ("secondary_untouched.jsonl", range(50_000_000, 50_002_000), ("session", "rows")),
}
LOTTERIES = ("rho=0.0", "rho=0.4", "rho=1.0", f"model={GEMINI_INDEX}")
CONTROL_RHOS = [f"rho={round(0.1 * i, 1)}" for i in range(11)]
PAPER = {  # BASELINE_FIDELITY.md, Reported, with its tolerances
    "R3": ({"rho=0.0": -5.97, "rho=0.4": -3.24, "rho=1.0": -1.82}, 0.10),
    "R4": ({"rho=0.0": [40.78, 32.69, 28.99, 32.06, 44.06], "rho=0.4": [41.89, 38.01, 35.71, 37.09, 44.24]}, 1.5),
    "R5": ({"rho=0.0": 72.97, "rho=0.4": 51.86, "rho=1.0": 34.60}, 1.0),
}
TOL_ID = 1e-6     # LP identities, win-rate points


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f]


def ci(x):
    x = np.asarray(x, float)
    return {"mean": float(x.mean()), "p2.5": float(np.percentile(x, 2.5)), "p97.5": float(np.percentile(x, 97.5)),
            "sd": float(x.std(ddof=1)), "sd_ddof0": float(x.std(ddof=0)), "n": int(len(x)), "share_positive": float((x > 0).mean())}


def decision(d):
    lo, hi = d["p2.5"], d["p97.5"]
    if -2.0 <= lo and hi <= 2.0:
        return "tie"
    if hi < -2.0:
        return "leakage inflates the gain"
    if lo > 2.0:
        return "leakage hides part of the gain"
    return "inconclusive"



def data_counts():
    files = sorted(glob.glob(os.path.join(RAW, "train-*-of-00007.parquet")))
    cols = ["model_a", "model_b", "language", "evaluation_session_id", "evaluation_order"]
    df = pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True)
    vc = df["language"].value_counts()
    langs = [g for g in vc.index if g != "und"][:4]
    df = df[df["language"].isin(langs) & df["model_a"].isin(MODELS) & df["model_b"].isin(MODELS)]
    per_sess = df.groupby("evaluation_session_id").size()
    multi = per_sess[per_sess > 1]
    h = df["evaluation_session_id"].astype(str).map(lambda s: int(hashlib.sha256(s.encode()).hexdigest(), 16) % 5)
    return {
        "shards": len(files), "languages": langs,
        "rows_filtered": int(len(df)), "rows_per_language": {g: int((df["language"] == g).sum()) for g in langs},
        "sessions": int(per_sess.size), "sessions_multi_vote": int(multi.size), "votes_in_multi_vote_sessions": int(multi.sum()),
        "sessions_two_languages": int((df.groupby("evaluation_session_id")["language"].nunique() > 1).sum()),
        "dev_votes": int((h == 0).sum()), "dev_sessions": int(df.loc[(h == 0).to_numpy(), "evaluation_session_id"].nunique()),
        "untouched_votes": int((h != 0).sum()),
    }


EXPECTED_COUNTS = {  # PROTOCOL.md, Data and Evaluation cohort; paper vote counts per language
    "languages": ["en", "pl", "ru", "zh"], "rows_filtered": 37109,
    "rows_per_language": {"en": 26172, "pl": 4842, "ru": 3530, "zh": 2565},
    "sessions": 34530, "sessions_multi_vote": 2045, "votes_in_multi_vote_sessions": 4624, "sessions_two_languages": 56,
    "dev_votes": 7387, "dev_sessions": 6879, "untouched_votes": 29722,
}



def check_part(name, recs, seeds, rules):
    out = []
    got = [r.get("seed") for r in recs]
    out.append((f"{name}: record count", len(recs) == len(seeds), f"{len(recs)} of {len(seeds)}"))
    out.append((f"{name}: seed set and order", got == list(seeds), "seeds equal the protocol range in increasing order"
                if got == list(seeds) else f"first mismatch at index {next(i for i, (a, b) in enumerate(zip(got, seeds)) if a != b) if len(got) == len(seeds) else 'length'}"))
    shape_bad = bound_bad = id_bad = 0
    worst_id = 0.0
    for r in recs:
        if set(r.get("rules", {})) != set(rules):
            shape_bad += 1
            continue
        for rule in rules:
            block = r["rules"][rule]
            if set(block) != set(LOTTERIES) or any(len(block[l][s]) != 5 for l in LOTTERIES for s in ("train", "test")):
                shape_bad += 1
                continue
            vals = np.array([block[l][s] for l in LOTTERIES for s in ("train", "test")], float)
            # win rate 0.5 (1 + min_j (p'M)_j): M antisymmetric so min_j <= p'Mp = 0, hence 0 <= value <= 50
            if not np.all(np.isfinite(vals)) or vals.min() < -TOL_ID or vals.max() > 50 + TOL_ID:
                bound_bad += 1
            # maximal lottery (rho 0) on its own pooled training data: min_j (p'M)_j = 0 exactly, so 50
            dev0 = abs(block["rho=0.0"]["train"][4] - 50.0)
            # rho 1 maximises the worst training language: no other lottery may beat it there
            w1 = min(block["rho=1.0"]["train"][:4])
            dev1 = max(0.0, max(min(block[l]["train"][:4]) for l in LOTTERIES) - w1)
            # rho 0 maximises the pooled training value: nothing exceeds it overall
            dev2 = max(0.0, max(block[l]["train"][4] for l in LOTTERIES) - block["rho=0.0"]["train"][4])
            worst_id = max(worst_id, dev0, dev1, dev2)
            if max(dev0, dev1, dev2) > TOL_ID:
                id_bad += 1
    out.append((f"{name}: structure (rules, four lotteries, five entries)", shape_bad == 0, f"{shape_bad} malformed blocks"))
    out.append((f"{name}: bounds 0 to 50 on every win rate", bound_bad == 0, f"{bound_bad} blocks out of bounds"))
    out.append((f"{name}: LP identities (rho 0 train overall = 50; rho 1 best worst-language train; rho 0 best pooled train)",
                id_bad == 0, f"{id_bad} blocks violate; largest deviation {worst_id:.2e} points"))
    return out


def worst_gain(recs, rule):
    return np.array([min(r["rules"][rule]["rho=0.4"]["test"][:4]) - min(r["rules"][rule]["rho=0.0"]["test"][:4]) for r in recs])


def summarise(recs, rules):
    s = {}
    for rule in rules:
        rs = {"worst_language_gain": ci(worst_gain(recs, rule))}
        for l in LOTTERIES:
            te = np.array([r["rules"][rule][l]["test"] for r in recs])
            tr = np.array([r["rules"][rule][l]["train"] for r in recs])
            rs[l] = {"test_mean": te.mean(0).tolist(), "train_mean": tr.mean(0).tolist(),
                     "overall_gap": ci(te[:, 4] - tr[:, 4])}
        rob = np.array([r["rules"][rule]["rho=0.4"]["test"] for r in recs])
        gem = np.array([r["rules"][rule][LOTTERIES[3]]["test"] for r in recs])
        rs["robust_minus_gemini"] = {k: ci(rob[:, i] - gem[:, i]) for i, k in enumerate(["en", "pl", "ru", "zh", "overall"])}
        s[rule] = rs
    return s


def check_control(heldout, weights):
    out, rec = [], {}
    seeds_h = [r["seed"] for r in heldout]
    seeds_w = [r["seed"] for r in weights]
    out.append(("control: held-out seeds 42 + 100000 b, b = 0..199", seeds_h == [42 + 100000 * b for b in range(200)], f"{len(heldout)} records"))
    out.append(("control: weight seeds 1 + 100000 b, b = 0..199", seeds_w == [1 + 100000 * b for b in range(200)], f"{len(weights)} records"))
    bad = 0
    gaps = {k: [] for k in PAPER["R3"][0]}
    r4 = {k: [] for k in PAPER["R4"][0]}
    for r in heldout:
        rows = {x["lottery"]: x for x in r["rows"]}
        if not set(CONTROL_RHOS) <= set(rows):
            bad += 1
            continue
        for x in r["rows"]:
            p = np.array(x.get("p", [1.0]), float)
            v = np.array(x["train"] + x["test"], float)
            if abs(p.sum() - 1) > 1e-6 or p.min() < -1e-9 or v.min() < -1e-9 or v.max() > 0.5 + 1e-9:
                bad += 1
        if abs(rows["rho=0.0"]["train"][4] - 0.5) > 1e-8:
            bad += 1
        for k in gaps:
            gaps[k].append(100 * (rows[k]["test"][4] - rows[k]["train"][4]))
        for k in r4:
            r4[k].append(100 * np.array(rows[k]["test"]))
    out.append(("control: simplex, bounds and rho 0 identity on every held-out row", bad == 0, f"{bad} violations"))
    for r in weights:
        for k, p in r["p"].items():
            p = np.array(p, float)
            if abs(p.sum() - 1) > 1e-6 or p.min() < -1e-9:
                bad += 1
    out.append(("control: weight vectors on the simplex", bad == 0, f"{bad} violations"))
    rec["dup_share_mean"] = float(np.mean([r["dup_share"] for r in heldout]))
    rec["session_share_mean"] = float(np.mean([r["session_share"] for r in heldout]))
    target, tol = PAPER["R3"]
    rec["R3"] = {k: float(np.mean(v)) for k, v in gaps.items()}
    rec["R3_se"] = {k: float(np.std(v, ddof=1) / np.sqrt(len(v))) for k, v in gaps.items()}
    d3 = max(abs(rec["R3"][k] - target[k]) for k in target)
    out.append(("control R3: overall gap within 0.10 of the paper", d3 <= tol, f"largest difference {d3:.4f}"))
    target, tol = PAPER["R4"]
    rec["R4"] = {k: np.mean(v, 0).tolist() for k, v in r4.items()}
    d4 = max(abs(a - b) for k in target for a, b in zip(rec["R4"][k], target[k]))
    out.append(("control R4: Table 1 entries within 1.5 (protocol inferred)", d4 <= tol, f"largest difference {d4:.4f}"))
    target, tol = PAPER["R5"]
    rec["R5"] = {k: float(100 * np.mean([r["p"][k][GEMINI_INDEX] for r in weights])) for k in target}
    d5 = max(abs(rec["R5"][k] - target[k]) for k in target)
    out.append(("control R5: Gemini 2.5 Pro weight within 1.0 of the paper", d5 <= tol, f"largest difference {d5:.4f}"))
    return out, rec



LANGS = ["en", "pl", "ru", "zh", "overall"]
EP_PARTS = {"primary_sessions": "primary", "secondary_votes": "secondary_votes", "secondary_time": "secondary_time",
            "secondary_untouched": "secondary_untouched"}
TOL_ROUND = 5e-4 + 1e-9  # half a unit in the third decimal


def as_producer_layout(rec):
    """Rename the recomputed summary into the producer's field names (mapping read after recomputing)."""
    out = {}
    for part, name in EP_PARTS.items():
        block = {}
        for rule, rs in rec["parts"][part].items():
            if rule == "paired_difference":
                continue
            b = {"worst_group_gain_rho0.4_vs_rho0": rs["worst_language_gain"], "lotteries": {},
                 "rho0.4_minus_gemini": rs["robust_minus_gemini"]}
            for l in LOTTERIES:
                b["lotteries"][l] = {"test_mean": dict(zip(LANGS, rs[l]["test_mean"])),
                                     "train_overall_mean": rs[l]["train_mean"][4], "gap_overall": rs[l]["overall_gap"]}
            block[rule] = b
        out[name] = block
    out["primary"]["leakage_contrast_session_minus_rows"] = rec["leakage_contrast_D"]
    c = rec["control"]
    out["control"] = {"dup_share_mean": c["dup_share_mean"], "session_share_mean": c["session_share_mean"]}
    out["fidelity"] = {"R3": {k: {"ours": v} for k, v in c["R3"].items()},
                       "R5": {k: {"ours": v} for k, v in c["R5"].items()},
                       "R4": {k: {"ours_en_pl_zh_ru_overall": [v[0], v[1], v[3], v[2], v[4]]} for k, v in c["R4"].items()}}
    return out


def _pop_sd(d):
    """The producer reports the population SD (ddof 0); compare like with like, report ddof 1 ourselves."""
    if isinstance(d, dict):
        out = {k: _pop_sd(v) for k, v in d.items() if k != "sd_ddof0"}
        if "sd_ddof0" in d:
            out["sd"] = d["sd_ddof0"]
        return out
    return d


def compare_endpoints(rec, ep):
    """Every recomputed number the producer also reported must agree to its rounding (3 decimals)."""
    pairs, missing = [], []

    def walk(mine, theirs, path):
        if isinstance(mine, dict):
            if not isinstance(theirs, dict):
                missing.append(path)
                return
            for k in mine:
                if k in theirs:
                    walk(mine[k], theirs[k], f"{path}.{k}")
                else:
                    missing.append(f"{path}.{k}")
        elif isinstance(mine, list) and isinstance(theirs, list) and len(mine) == len(theirs):
            for i, (a, b) in enumerate(zip(mine, theirs)):
                walk(a, b, f"{path}[{i}]")
        elif isinstance(mine, (int, float)) and isinstance(theirs, (int, float)):
            pairs.append((path, float(mine), float(theirs)))
        else:
            missing.append(path)
    walk(_pop_sd(as_producer_layout(rec)), ep, "")
    bad = [p for p in pairs if abs(p[1] - p[2]) > TOL_ROUND]
    d = ep.get("decision", {})
    if d.get("gain_for_unseen_sessions") != rec["primary_label"] or d.get("leakage_contrast") != rec["leakage_label"]:
        bad.append(("decision labels", rec["primary_label"] + " / " + rec["leakage_label"], str(d)))
    return pairs, bad, missing


def compare_reference(ext, ref):
    """Independent regeneration (the clean rerun): every raw output file must be byte-identical."""
    out = []
    for f in [v[0] for v in PARTS.values()] + ["control-heldout.jsonl", "control-weights.jsonl"]:
        a, b = os.path.join(ext, f), os.path.join(ref, f)
        out.append((f, os.path.exists(b) and sha(a) == sha(b)))
    return out


def validate(ext, counts=None, ep_override=None, ref=None):
    checks, recomputed = [], {"parts": {}}
    data = {p: read_jsonl(os.path.join(ext, f)) for p, (f, _, _) in PARTS.items()}
    for p, (_, seeds, rules) in PARTS.items():
        checks += check_part(p, data[p], seeds, rules)
    ok_shape = all(c[1] for c in checks)
    if ok_shape:
        for p, (_, _, rules) in PARTS.items():
            recomputed["parts"][p] = summarise(data[p], rules)
        g = worst_gain(data["primary_sessions"], "session")
        d = g - worst_gain(data["primary_sessions"], "rows")
        recomputed["primary_endpoint"] = ci(g)
        recomputed["primary_label"] = "survives" if recomputed["primary_endpoint"]["p2.5"] > 0 else "does not survive"
        recomputed["leakage_contrast_D"] = ci(d)
        recomputed["leakage_label"] = decision(recomputed["leakage_contrast_D"])
        for p in ("secondary_votes", "secondary_untouched"):
            rules = PARTS[p][2]
            if len(rules) == 2:
                recomputed["parts"][p]["paired_difference"] = ci(worst_gain(data[p], rules[0]) - worst_gain(data[p], rules[1]))
    ctrl_checks, ctrl = check_control(read_jsonl(os.path.join(ext, "control-heldout.jsonl")),
                                      read_jsonl(os.path.join(ext, "control-weights.jsonl")))
    checks += ctrl_checks
    recomputed["control"] = ctrl
    # receipts and progress: every part returned 0
    prog = read_jsonl(os.path.join(ext, "progress.jsonl"))
    ends = {e["part"]: e for e in prog if e.get("event") == "end"}
    want = ["control", *PARTS, "analyze"]
    checks.append(("progress: every part ended with return code 0", all(ends.get(p, {}).get("returncode") == 0 for p in want), str({p: ends.get(p, {}).get("returncode") for p in want})))
    rcpt = sorted(os.path.basename(f) for f in glob.glob(os.path.join(ext, "receipts", "*.json.gz")))
    rc_ok = len(rcpt) == len(want)
    for f in rcpt:
        with gzip.open(os.path.join(ext, "receipts", f)) as g_:
            rc_ok &= json.load(g_).get("returncode") == 0
    checks.append(("receipts: six gzip receipts, all return code 0", rc_ok, ", ".join(rcpt)))
    # the producer's summary, opened only now
    ep = ep_override if ep_override is not None else json.load(open(os.path.join(ext, "endpoints.json")))
    if ok_shape:
        pairs, bad, missing = compare_endpoints(recomputed, ep)
        checks.append(("recomputed summaries equal the producer's endpoints.json to its 3-decimal rounding, labels identical",
                       len(pairs) > 100 and not bad,
                       f"{len(pairs)} numbers compared, {len(bad)} differ, {len(missing)} recomputed fields not reported by the producer"
                       + (f"; first difference: {bad[0]}" if bad else "")))
    if ref is not None:
        res = compare_reference(ext, ref)
        checks.append(("raw outputs byte-identical to the clean rerun's regeneration (sha256)", all(ok for _, ok in res),
                       ", ".join(f"{f}: {'same' if ok else 'DIFFERENT'}" for f, ok in res)))
    if counts is not None:
        for k, v in EXPECTED_COUNTS.items():
            checks.append((f"data count {k}", counts[k] == v, f"{counts[k]} (expected {v})"))
    return checks, recomputed


def seal_check():
    seal = json.load(open(os.path.join(PKG, "results", "freeze.json")))
    changed = [f for f, h in seal["files"].items() if not os.path.exists(os.path.join(PKG, f)) or sha(os.path.join(PKG, f)) != h]
    return ("seal: every sealed file still has its frozen sha256", not changed, f"{len(seal['files'])} files, changed: {changed}")



def corruption_tests(ext, counts, ref):
    """Each corruption is planted into a scratch copy of the outputs; the validator must reject it."""
    import shutil
    import tempfile
    base_ep = json.load(open(os.path.join(ext, "endpoints.json")))
    tests = []

    def plant(name, part, fn):
        with tempfile.TemporaryDirectory(dir=os.path.join(PKG, "validate")) as tmp:
            for f in os.listdir(ext):
                src = os.path.join(ext, f)
                (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, os.path.join(tmp, f))
            fname = PARTS[part][0] if part in PARTS else part
            recs = read_jsonl(os.path.join(tmp, fname))
            recs = fn(copy.deepcopy(recs))
            with open(os.path.join(tmp, fname), "w") as f:
                f.writelines(json.dumps(r) + "\n" for r in recs)
            try:
                chk, _ = validate(tmp, counts, ep_override=base_ep, ref=ref)
                rejected = not all(c[1] for c in chk)
                why = next((c[0] for c in chk if not c[1]), "")
            except Exception as e:  # a crash on corrupted input also counts as rejection
                rejected, why = True, f"exception {type(e).__name__}"
        tests.append({"name": name, "rejected": bool(rejected), "caught_by": why})

    def reorder(r):
        r[10], r[11] = r[11], r[10]
        return r

    def score(r):
        r[5000]["rules"]["session"]["rho=0.4"]["test"][2] += 0.5
        return r

    def score_big(r):  # lower the worst language at rho 0.4 by 10 points in one world: G moves by 0.001
        v = r[5000]["rules"]["session"]["rho=0.4"]["test"]
        v[int(np.argmin(v[:4]))] -= 10.0
        return r

    def drop_dup(r):
        r[777] = copy.deepcopy(r[778])
        return r

    def swap_rule(r):
        x = r[123]["rules"]
        x["session"], x["rows"] = x["rows"], x["session"]
        return r

    def swap_rho(r):
        x = r[321]["rules"]["session"]
        x["rho=0.0"], x["rho=0.4"] = x["rho=0.4"], x["rho=0.0"]
        return r

    def swap_lang(r):
        v = r[42]["rules"]["session"]["rho=0.4"]["test"]
        v[1], v[2] = v[2], v[1]
        return r

    def ctrl_weight(r):
        r[0]["p"]["rho=0.4"][GEMINI_INDEX] += 0.05
        return r

    def drop_world(r):
        return r[:-1]

    plant("reorder: swap two primary worlds", "primary_sessions", reorder)
    plant("score change: +0.5 on one held-out win rate in one world", "primary_sessions", score)
    plant("score change: worst language at rho 0.4 lowered by 10 in one world", "primary_sessions", score_big)
    plant("membership change: one world replaced by a copy of its neighbour", "primary_sessions", drop_dup)
    plant("membership change: last world dropped", "secondary_untouched", drop_world)
    plant("label flip: session and copy rule swapped in one world", "primary_sessions", swap_rule)
    plant("label flip: rho 0 and rho 0.4 swapped in one world", "primary_sessions", swap_rho)
    plant("label flip: Polish and Russian entries swapped in one vector", "primary_sessions", swap_lang)
    plant("score change: one control lottery weight off the simplex", "control-weights.jsonl", ctrl_weight)
    return tests


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ext", default=os.path.join(PKG, "results", "extension"))
    ap.add_argument("--out", default=os.path.join(PKG, "results", "extension-validation.json"))
    ap.add_argument("--reference", help="raw outputs of the clean rerun, for the byte-identity check")
    a = ap.parse_args()
    counts = data_counts()
    checks, rec = validate(a.ext, counts, ref=a.reference)
    checks.append(seal_check())
    corr = corruption_tests(a.ext, counts, a.reference)
    inputs = {os.path.relpath(f, PKG): sha(f) for f in sorted(glob.glob(os.path.join(a.ext, "*.json*")))}
    if a.reference:
        inputs.update({os.path.relpath(f, PKG): sha(f) for f in sorted(glob.glob(os.path.join(a.reference, "*.jsonl")))})
    out = {
        "validator": os.path.relpath(__file__, PKG),
        "inputs": inputs,
        "passed": all(c[1] for c in checks) and all(t["rejected"] for t in corr),
        "checks": [{"name": n, "ok": bool(o), "detail": d} for n, o, d in checks],
        "corruption_tests": corr,
        "recomputed": {
            "primary_endpoint": rec.get("primary_endpoint"), "primary_label": rec.get("primary_label"),
            "leakage_contrast_D": rec.get("leakage_contrast_D"), "leakage_label": rec.get("leakage_label"),
            "copy_rule_gain": rec["parts"]["primary_sessions"]["rows"]["worst_language_gain"] if rec.get("parts") else None,
            "secondary_worst_language_gain": {p: {r: rec["parts"][p][r]["worst_language_gain"] for r in PARTS[p][2]}
                                              for p in PARTS if p != "primary_sessions"} if rec.get("parts") else None,
            "robust_minus_gemini_session_rule": rec["parts"]["primary_sessions"]["session"]["robust_minus_gemini"] if rec.get("parts") else None,
            "control": rec["control"],
            "data_counts": counts,
        },
        "not_covered": [
            "Split membership inside each nested world is not stored in the outputs, so the no-crossing property of the "
            "session rule is checked only by the producer's tests, not here.",
            "Held-out win rates are not recomputed from votes (that needs the producer's resampling streams); they are "
            "checked by LP identities, bounds and agreement with the producer's summary.",
        ],
    }
    with open(a.out, "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"passed": out["passed"], "failed_checks": [c for c in out["checks"] if not c["ok"]],
                      "corruption": [(t["name"], t["rejected"]) for t in corr],
                      "G": rec.get("primary_endpoint"), "D": rec.get("leakage_contrast_D"), "labels": [rec.get("primary_label"), rec.get("leakage_label")]}, indent=1))


if __name__ == "__main__":
    main()
