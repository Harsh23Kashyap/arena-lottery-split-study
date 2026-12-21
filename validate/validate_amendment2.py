"""Second implementation for AMENDMENT-2, written from AMENDMENT-2.md, PROTOCOL.md and the paper's definitions.

Imports nothing from src/ or scripts/. Two parts:

experiment  (results/amendment-2/audit/, worlds 20,000,000 to 20,000,099)
  Rebuilds the cohort from the column-pruned shard copy (sha256 checked against PROTOCOL.md): the four languages and
  the 23 models of the released pipeline, release order, 37,109 votes. For every audited world and arm it checks
  that the world is a union of whole resampled sessions, recounts sessions on each side, recomputes the sha256
  digests of the sorted evaluation_session_id strings, asserts train/test disjointness for the grouped arms
  (no shared vote for vote-ID, no shared vote or session for session-ID), checks the copy split's 80/20 sizes and the
  distinct-vote size matching, and recomputes the held-out win rates of the stored lotteries from the raw votes:
  M_ij = (w_ij - w_ji) / (w_ij + w_ji + 2) per language (wins only, the released pipeline's smoothing with
  alpha = 1), win rate 50 (1 + min_j (p' M)_j), overall from the test side's language shares.

contrasts  (results/amendment-2/worlds/ and endpoints.json)
  Checks seeds, chunk sizes, the half-mean identity and the size-matching flags, recomputes C_dup and C_sess, their
  2.5 and 97.5 percentiles over worlds and the PROTOCOL.md decision rule at the 2.0 margin, and compares them with
  endpoints.json. Without all 1,000 worlds and endpoints.json it reports a partial recomputation and passes nothing.

Each part plants corruptions (reorder, score change, membership change, label flip) that must be rejected.

Usage: python validate/validate_amendment2.py experiment|contrasts [--out PATH]   (outputs are created exclusively)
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
ROOT = os.path.abspath(os.path.join(PKG, "..", ".."))
SLIM = os.path.join(ROOT, "cache", "datasets", "hf-lmarena-arena-human-preference-140k-6322995", "slim.parquet")
SLIM_SHA = "166828cddd1d583b634785ca4575b8caa05493b807fec0a1ba39fdce0049a68d"
AMD = os.path.join(PKG, "results", "amendment-2")
MODELS = [
    "chatgpt-4o-latest-20250326", "claude-3-5-haiku-20241022", "claude-3-5-sonnet-20241022",
    "claude-3-7-sonnet-20250219", "claude-3-7-sonnet-20250219-thinking-32k", "claude-opus-4-20250514",
    "claude-opus-4-20250514-thinking-16k", "claude-sonnet-4-20250514", "claude-sonnet-4-20250514-thinking-32k",
    "deepseek-r1-0528", "deepseek-v3-0324", "gemini-2.0-flash-001", "gemini-2.5-flash", "gemini-2.5-pro",
    "gemma-3-27b-it", "gpt-4.1-mini-2025-04-14", "llama-4-maverick-03-26-experimental",
    "llama-4-maverick-17b-128e-instruct", "mistral-medium-2505", "o3-2025-04-16", "o4-mini-2025-04-16",
    "qwen3-235b-a22b-no-thinking", "qwen3-30b-a3b",
]
LANGS = ["en", "pl", "ru", "zh"]
ARMS = ("rows", "vote", "session")
LOTS = ("rho=0.0", "rho=0.4")
SEED0 = 20_000_000
N_WORLDS = 1_000
N_AUDIT = 100
CHUNK = 25
N_INNER = 384
MARGIN = 2.0
TOL_WR = 1e-9
TOL_END = 0.0015


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def digest(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


class Cohort:
    def __init__(self):
        df = pd.read_parquet(SLIM, columns=["model_a", "model_b", "winner", "language", "evaluation_session_id"])
        keep = df["language"].isin(LANGS) & df["model_a"].isin(MODELS) & df["model_b"].isin(MODELS)
        c = df[keep].reset_index(drop=True)
        idx = {m: i for i, m in enumerate(MODELS)}
        self.n = len(c)
        self.a = c["model_a"].map(idx).to_numpy()
        self.b = c["model_b"].map(idx).to_numpy()
        self.win_a = (c["winner"] == "model_a").to_numpy()
        self.win_b = (c["winner"] == "model_b").to_numpy()
        self.lang = c["language"].map({l: i for i, l in enumerate(LANGS)}).to_numpy()
        self.sess = c["evaluation_session_id"].to_numpy()
        self.rows_of_session = {}
        for i, s in enumerate(self.sess):
            self.rows_of_session.setdefault(s, []).append(i)

    def win_rates(self, rows, counts, p):
        rows = np.asarray(rows, dtype=np.int64)
        counts = np.asarray(counts, dtype=float)
        mats, sizes = [], []
        for k in range(4):
            m = self.lang[rows] == k
            r, w = rows[m], counts[m]
            sizes.append(w.sum())
            win = np.zeros((23, 23))
            ma, mb = self.win_a[r], self.win_b[r]
            np.add.at(win, (self.a[r][ma], self.b[r][ma]), w[ma])
            np.add.at(win, (self.b[r][mb], self.a[r][mb]), w[mb])
            tot = win + win.T
            mats.append((win - win.T) / (tot + 2.0))
        p = np.asarray(p, dtype=float)
        out = [50.0 * (1.0 + float(np.min(p @ M))) for M in mats]
        shares = np.array(sizes) / sum(sizes)
        pooled = sum(s * M for s, M in zip(shares, mats))
        out.append(50.0 * (1.0 + float(np.min(p @ pooled))))
        return out


def read_jsonl_gz(path):
    with gzip.open(path, "rt") as fh:
        return [json.loads(x) for x in fh]


def read_jsonl(path):
    with open(path) as fh:
        return [json.loads(x) for x in fh]


# ---------------------------------------------------------------- experiment level

def check_audit_world(c, r, world_rec):
    """Problems for one audited world; world_rec is the same seed's record in worlds/ (or None)."""
    pr = []
    s = r["seed"]
    wrows = r["world_rows"]
    wcnt = dict(zip(wrows, r["world_counts"]))
    if len(wcnt) != len(wrows) or any(not (0 <= i < c.n) for i in wrows) or any(v < 1 for v in wcnt.values()):
        pr.append(f"seed {s}: world rows not unique, out of range or with a zero count")
        return pr
    # a world is a resample of whole sessions: every row of a drawn session is present with the same count
    for sid in set(c.sess[wrows]):
        cs = {wcnt.get(i, 0) for i in c.rows_of_session[sid]}
        if len(cs) != 1 or 0 in cs:
            pr.append(f"seed {s}: session {sid[:8]}... is not resampled whole")
            break
    tv = {}
    for arm in ARMS:
        a = r["arms"][arm]
        tcnt = dict(zip(a["test_rows"], a["test_counts"]))
        if len(tcnt) != len(a["test_rows"]):
            pr.append(f"seed {s} {arm}: duplicate test rows")
            continue
        if any(i not in wcnt or not (1 <= n <= wcnt[i]) for i, n in tcnt.items()):
            pr.append(f"seed {s} {arm}: a test row is outside the world or has more copies than the world")
            continue
        test = set(tcnt)
        train = {i for i, n in wcnt.items() if n - tcnt.get(i, 0) > 0}
        ts, trs = set(c.sess[list(test)]), set(c.sess[list(train)])
        got = {"n_test_sessions": len(ts), "n_train_sessions": len(trs),
               "shared_sessions": len(ts & trs), "shared_votes": len(test & train),
               "test_session_sha256": digest(ts), "train_session_sha256": digest(trs)}
        for k, v in got.items():
            if a[k] != v:
                pr.append(f"seed {s} {arm}: {k} {a[k]} stored, {v} recomputed")
        if arm == "vote" and got["shared_votes"] != 0:
            pr.append(f"seed {s} vote: {got['shared_votes']} votes on both sides")
        if arm == "vote" and any(n != wcnt[i] for i, n in tcnt.items()):
            pr.append(f"seed {s} vote: a test vote does not carry all its copies")
        if arm == "session" and (got["shared_sessions"] or got["shared_votes"]):
            pr.append(f"seed {s} session: {got['shared_sessions']} sessions and {got['shared_votes']} votes on both sides")
        if arm == "rows":
            for k in range(4):
                n_all = sum(n for i, n in wcnt.items() if c.lang[i] == k)
                n_test = sum(n for i, n in tcnt.items() if c.lang[i] == k)
                if n_test != n_all - int(0.8 * n_all):
                    pr.append(f"seed {s} rows {LANGS[k]}: {n_test} test copies, expected {n_all - int(0.8 * n_all)}")
        tv[arm] = [sum(1 for i in test if c.lang[i] == k) for k in range(4)]
        # Definition 2, equation (1): the rho 0 lottery is maximal on the pooled train matrix, so its overall train
        # win rate is exactly 50 (an identity of the definition, used here only to tie each lottery to its label)
        tr_rows = sorted(train)
        tr_cnt = [wcnt[i] - tcnt.get(i, 0) for i in tr_rows]
        p0 = a["lotteries"]["rho=0.0"]["p"]
        tr_overall = c.win_rates(tr_rows, tr_cnt, p0)[4]
        if not abs(tr_overall - 50.0) <= 1e-6:
            pr.append(f"seed {s} {arm}: the rho 0 lottery's overall train win rate is {tr_overall:.6f}, not 50")
        for lot in LOTS:
            p = np.asarray(a["lotteries"][lot]["p"], dtype=float)
            if len(p) != 23 or p.min() < -1e-12 or abs(p.sum() - 1.0) > 1e-9:
                pr.append(f"seed {s} {arm} {lot}: stored lottery is not a distribution over 23 models")
                continue
            wr = c.win_rates(a["test_rows"], a["test_counts"], p)
            dev = max(abs(x - y) for x, y in zip(wr, a["lotteries"][lot]["test"]))
            if not dev <= TOL_WR:
                pr.append(f"seed {s} {arm} {lot}: held-out win rate off by {dev:.3g} after recomputation from votes")
    if len(tv) == 3:
        if tv["vote"] != tv["rows"]:
            pr.append(f"seed {s}: vote-ID distinct test votes {tv['vote']} differ from row-copy {tv['rows']}")
        miss = max(abs(x - y) for x, y in zip(tv["session"], tv["rows"]))
        cap = world_rec["max_vote_mismatch"]["session"] if world_rec else None
        if cap is not None and miss > cap:
            pr.append(f"seed {s}: session-ID size miss {miss} above the run's recorded largest {cap}")
    return pr, tv


def judge_audit(c, audit, worlds_by_seed):
    pr = []
    if [r["seed"] for r in audit] != list(range(SEED0, SEED0 + N_AUDIT)):
        pr.append(f"audit seeds are not 20,000,000 to 20,000,099 in order ({len(audit)} records)")
    sizes = {}
    for r in audit:
        p, tv = check_audit_world(c, r, worlds_by_seed.get(r["seed"]))
        pr += p
        sizes[r["seed"]] = tv
    return pr, sizes


def audit_corruptions(c, audit, worlds_by_seed):
    tests = []

    def run(name, kind, recs):
        pr, _ = judge_audit(c, recs, worlds_by_seed)
        tests.append({"name": name, "kind": kind, "rejected": bool(pr), "first_problem": pr[0] if pr else None})

    def one(i, f):
        recs = list(audit)
        recs[i] = copy.deepcopy(audit[i])
        f(recs[i])
        return recs

    recs = list(audit); recs[3], recs[4] = recs[4], recs[3]
    run("swap two audited worlds", "reorder", recs)
    run("raise a stored held-out win rate by 0.5 points", "score change",
        one(10, lambda r: r["arms"]["session"]["lotteries"]["rho=0.4"]["test"].__setitem__(2, r["arms"]["session"]["lotteries"]["rho=0.4"]["test"][2] + 0.5)))

    def move_train_row_to_session_test(r):
        a = r["arms"]["session"]
        test = set(a["test_rows"])
        i = next(x for x in r["world_rows"] if x not in test)
        a["test_rows"].append(i); a["test_counts"].append(r["world_counts"][r["world_rows"].index(i)])
    run("move one train vote into the session-ID test side", "membership change", one(20, move_train_row_to_session_test))

    def drop_test_row(r):
        a = r["arms"]["vote"]
        a["test_rows"].pop(0); a["test_counts"].pop(0)
    run("drop one vote from the vote-ID test side", "membership change", one(30, drop_test_row))

    def flip(r):
        r["arms"]["rows"], r["arms"]["vote"] = r["arms"]["vote"], r["arms"]["rows"]
    run("swap the row-copy and vote-ID arm labels", "label flip", one(40, flip))

    def flip_lot(r):
        l = r["arms"]["vote"]["lotteries"]
        l["rho=0.0"], l["rho=0.4"] = l["rho=0.4"], l["rho=0.0"]
    run("swap the rho 0 and rho 0.4 lottery labels", "label flip", one(50, flip_lot))

    def flip_winner(r):
        # a planted change in the stored lottery: move 0.2 of mass to another model
        p = r["arms"]["rows"]["lotteries"]["rho=0.0"]["p"]
        j = int(np.argmax(p)); k = (j + 1) % 23
        p[j] -= 0.2; p[k] += 0.2
    run("move 0.2 lottery mass without rescoring", "score change", one(60, flip_winner))

    def digest_edit(r):
        r["arms"]["session"]["train_session_sha256"] = r["arms"]["session"]["test_session_sha256"]
    run("replace the session-ID train digest", "membership change", one(70, digest_edit))
    return tests


# ---------------------------------------------------------------- contrasts

def worst(x):
    return min(x[0], x[1], x[2], x[3])


def pct(x, q):
    y = sorted(x)
    pos = (len(y) - 1) * q / 100.0
    lo = int(pos // 1)
    hi = min(lo + 1, len(y) - 1)
    return y[lo] + (y[hi] - y[lo]) * (pos - lo)


def label(lo, hi):
    if -MARGIN <= lo and hi <= MARGIN:
        return "tie"
    if hi < -MARGIN:
        return "leakage inflates the gain"
    if lo > MARGIN:
        return "leakage hides part of the gain"
    return "inconclusive"


def gain(w, arm):
    return worst(w["arms"][arm]["rho=0.4"]["test"]) - worst(w["arms"][arm]["rho=0.0"]["test"])


def judge_worlds(worlds, chunk_sizes):
    pr = []
    if [w["seed"] for w in worlds] != list(range(SEED0, SEED0 + len(worlds))):
        pr.append("world seeds are not contiguous from 20,000,000 in chunk order")
    if any(n != CHUNK for n in chunk_sizes):
        pr.append(f"a chunk does not hold {CHUNK} worlds: {chunk_sizes}")
    for w in worlds:
        if w.get("n_inner") != N_INNER:
            pr.append(f"seed {w['seed']}: n_inner {w.get('n_inner')}")
        for arm in ARMS:
            for lot in ("rho=0.0", "rho=0.4", "model=13"):
                for side in ("train", "test"):
                    v = w["arms"][arm][lot][side]
                    if len(v) != 5 or not all(0.0 <= x <= 100.0 for x in v):
                        pr.append(f"seed {w['seed']} {arm} {lot} {side}: bad vector")
            for lot in LOTS:
                ha, hb = w["halves"][arm]["a"][lot], w["halves"][arm]["b"][lot]
                full = w["arms"][arm][lot]["test"]
                if any(abs((x + y) / 2 - z) > 1e-9 for x, y, z in zip(ha, hb, full[:4])):
                    pr.append(f"seed {w['seed']} {arm} {lot}: the two 192-split halves do not average to the 384-split mean")
        mm = w["max_vote_mismatch"]
        if mm["rows"] != 0 or mm["vote"] != 0:
            pr.append(f"seed {w['seed']}: vote-ID or row-copy distinct-vote miss is not 0")
        sz = w["sizes"]
        if any(abs(x - y) > 1e-9 for x, y in zip(sz["vote"]["test_votes"], sz["rows"]["test_votes"])):
            pr.append(f"seed {w['seed']}: mean distinct test votes differ between vote-ID and row-copy")
    return pr


def contrasts(worlds):
    cd = [gain(w, "vote") - gain(w, "rows") for w in worlds]
    cs = [gain(w, "session") - gain(w, "vote") for w in worlds]
    out = {}
    for name, x in (("C_dup", cd), ("C_sess", cs)):
        lo, hi = pct(x, 2.5), pct(x, 97.5)
        out[name] = {"mean": sum(x) / len(x), "p2.5": lo, "p97.5": hi, "n": len(x), "label": label(lo, hi)}
    return out


def load_worlds():
    files = sorted(glob.glob(os.path.join(AMD, "worlds", "chunk-*.jsonl")))
    worlds, sizes = [], []
    for f in files:
        recs = read_jsonl(f)
        sizes.append(len(recs))
        worlds += recs
    return worlds, sizes, files


ENDPOINT_NAMES = {"C_dup": "duplicate_leakage_vote_minus_rows", "C_sess": "session_leakage_session_minus_vote"}


def find_endpoint_contrasts(e):
    """Locate C_dup and C_sess in endpoints.json: by key name, or under the long names AMENDMENT-2.md describes
    (duplicate leakage = vote-ID minus row-copy, session leakage = session-ID minus vote-ID), label from 'decision'."""
    found = {}

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("C_dup", "C_sess") and isinstance(v, dict):
                    found[k] = v
                else:
                    walk(v)
    walk(e)
    for short, long_ in ENDPOINT_NAMES.items():
        if short not in found and isinstance(e.get("contrasts", {}).get(long_), dict):
            found[short] = dict(e["contrasts"][long_])
            if long_ in e.get("decision", {}):
                found[short]["label"] = e["decision"][long_]
    return found


def compare_contrasts(ours, rep):
    pr = []
    for name in ("C_dup", "C_sess"):
        if name not in rep:
            pr.append(f"endpoints.json has no {name}")
            continue
        for k in ("mean", "p2.5", "p97.5"):
            if k in rep[name] and not abs(rep[name][k] - ours[name][k]) <= TOL_END:
                pr.append(f"{name} {k}: {rep[name][k]} reported, {ours[name][k]:.4f} recomputed")
        lab = rep[name].get("label", rep[name].get("decision"))
        if lab is None:
            pr.append(f"{name}: endpoints.json gives no decision label")
        elif lab != ours[name]["label"]:
            pr.append(f"{name} label: {lab!r} reported, {ours[name]['label']!r} recomputed")
    return pr


# ------------------------------------------------ descriptive values of endpoints.json (AMENDMENT-2.md, Descriptive)

def sd1(x):
    m = sum(x) / len(x)
    return (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5


def cov1(x, y):
    mx, my = sum(x) / len(x), sum(y) / len(y)
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (len(x) - 1)


def summary(x):
    lo, hi = pct(x, 2.5), pct(x, 97.5)
    return {"mean": sum(x) / len(x), "p2.5": lo, "p97.5": hi, "sd": sd1(x), "n": len(x),
            "share_positive": sum(1 for v in x if v > 0) / len(x)}


def half_gain(w, arm, half):
    h = w["halves"][arm][half]
    return worst(h["rho=0.4"]) - worst(h["rho=0.0"])


def descriptive(worlds):
    """Gain per arm, the three contrasts, the inner-noise split and the mean test and train sizes, from the chunks.
    Sample (n - 1) variances and covariances; the covariance of the two 192-split halves estimates the outer part."""
    g = {arm: [gain(w, arm) for w in worlds] for arm in ARMS}
    gh = {arm: {h: [half_gain(w, arm, h) for w in worlds] for h in ("a", "b")} for arm in ARMS}
    out = {"gain_by_arm": {}, "contrasts": {}, "inner_noise": {}, "sizes_mean_per_split": {}}
    for arm in ARMS:
        out["gain_by_arm"][arm] = summary(g[arm]) | {"halves_cov": cov1(gh[arm]["a"], gh[arm]["b"])}
    pairs = {"duplicate_leakage_vote_minus_rows": ("vote", "rows"), "session_leakage_session_minus_vote": ("session", "vote"),
             "total_session_minus_rows_descriptive": ("session", "rows")}
    for name, (x, y) in pairs.items():
        d = [a - b for a, b in zip(g[x], g[y])]
        out["contrasts"][name] = summary(d)
        if name.endswith("_descriptive"):
            continue
        da = [a - b for a, b in zip(gh[x]["a"], gh[y]["a"])]
        db = [a - b for a, b in zip(gh[x]["b"], gh[y]["b"])]
        var, cv = sd1(d) ** 2, cov1(da, db)
        out["inner_noise"][name] = {"var_contrast": var, "cov_half_a_half_b": cv, "inner_share_of_var": 1 - cv / var,
                                    "half_width_floor_normal": 1.96 * max(cv, 0.0) ** 0.5}
    for arm in ARMS:
        out["sizes_mean_per_split"][arm] = {k: dict(zip(LANGS, [sum(w["sizes"][arm][k][i] for w in worlds) / len(worlds)
                                                                for i in range(4)]))
                                            for k in worlds[0]["sizes"][arm]}
    out["max_unique_vote_mismatch_vs_rows_target"] = {arm: max(w["max_vote_mismatch"][arm] for w in worlds) for arm in ARMS}
    return out


def compare_descriptive(ours, e):
    """Every numeric leaf of the reported blocks against ours, at half a unit of its displayed decimals."""
    pr, n = [], [0]

    def tol(v):
        t = repr(float(v))
        d = len(t.split(".")[1]) if "." in t and "e" not in t else 6
        return 0.5 * 10 ** -d + 1e-9

    def walk(rep, mine, path):
        if isinstance(rep, dict):
            for k, v in rep.items():
                if k not in mine:
                    pr.append(f"{path}/{k}: reported but not recomputed")
                    continue
                walk(v, mine[k], f"{path}/{k}")
        elif isinstance(rep, (int, float)) and not isinstance(rep, bool):
            n[0] += 1
            if abs(rep - mine) > max(tol(rep), 1e-9):
                pr.append(f"{path}: {rep} reported, {mine:.6f} recomputed")
    for block in ("gain_by_arm", "contrasts", "inner_noise", "sizes_mean_per_split", "max_unique_vote_mismatch_vs_rows_target"):
        if block not in e:
            pr.append(f"endpoints.json has no {block}")
            continue
        walk(e[block], ours[block], block)
    if e.get("worlds") != N_WORLDS or e.get("n_inner") != N_INNER or e.get("seeds") != [SEED0, SEED0 + N_WORLDS - 1]:
        pr.append("endpoints.json worlds, n_inner or seeds differ from AMENDMENT-2.md")
    if e.get("decision", {}).get("margin_points") != MARGIN:
        pr.append("endpoints.json margin is not the sealed 2.0")
    return pr, n[0]


def world_corruptions(worlds, sizes, rep):
    tests = []

    def run(name, kind, ws, rep_=rep):
        pr = judge_worlds(ws, sizes if len(ws) == len(worlds) else [len(ws)])
        if rep_ is not None:
            pr += compare_contrasts(contrasts(ws), rep_)
        tests.append({"name": name, "kind": kind, "rejected": bool(pr), "first_problem": pr[0] if pr else None})

    ws = list(worlds); ws[1], ws[2] = ws[2], ws[1]
    run("swap two worlds", "reorder", ws)
    ws = list(worlds); ws[5] = copy.deepcopy(ws[5])
    ws[5]["arms"]["vote"]["rho=0.4"]["test"] = [v + 3.0 for v in ws[5]["arms"]["vote"]["rho=0.4"]["test"]]
    run("raise one world's vote-ID rho 0.4 held-out scores by 3 points", "score change", ws)
    ws = list(worlds)[:-1]
    run("drop the last world", "membership change", ws)
    ws = list(worlds)
    for i in range(len(ws)):
        ws[i] = copy.deepcopy(ws[i])
        a = ws[i]["arms"]; h = ws[i]["halves"]
        a["session"], a["rows"] = a["rows"], a["session"]
        h["session"], h["rows"] = h["rows"], h["session"]
        ws[i]["max_vote_mismatch"]["session"], ws[i]["max_vote_mismatch"]["rows"] = ws[i]["max_vote_mismatch"]["rows"], ws[i]["max_vote_mismatch"]["session"]
    run("swap the session-ID and row-copy arm labels in every world", "label flip", ws)
    if rep is not None:
        r2 = copy.deepcopy(rep)
        r2["C_sess"]["label"] = "tie" if contrasts(worlds)["C_sess"]["label"] != "tie" else "inconclusive"
        run("flip the reported C_sess decision label", "label flip", worlds, r2)
    return tests


def endpoint_corruptions(worlds, e):
    ours = descriptive(worlds)
    tests = []
    for name, kind, edit in (
            ("raise the reported vote-ID gain mean by 0.01", "score change",
             lambda x: x["gain_by_arm"]["vote"].__setitem__("mean", x["gain_by_arm"]["vote"]["mean"] + 0.01)),
            ("swap the reported row-copy and session-ID gain blocks", "label flip",
             lambda x: x["gain_by_arm"].update(rows=x["gain_by_arm"]["session"], session=x["gain_by_arm"]["rows"])),
            ("raise the reported duplicate-leakage inner-noise covariance by 0.01", "score change",
             lambda x: x["inner_noise"]["duplicate_leakage_vote_minus_rows"].__setitem__(
                 "cov_half_a_half_b", x["inner_noise"]["duplicate_leakage_vote_minus_rows"]["cov_half_a_half_b"] + 0.01)),
            ("report 999 worlds", "membership change", lambda x: x.__setitem__("worlds", 999))):
        e2 = copy.deepcopy(e)
        edit(e2)
        pr, _ = compare_descriptive(ours, e2)
        tests.append({"name": name, "kind": kind, "rejected": bool(pr), "first_problem": pr[0] if pr else None})
    return tests


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["experiment", "contrasts"])
    ap.add_argument("--out")
    args = ap.parse_args()
    worlds, sizes, wfiles = load_worlds()
    by_seed = {w["seed"]: w for w in worlds}

    if args.part == "experiment":
        out = args.out or os.path.join(PKG, "results", "amendment-2-experiment-validation.json")
        slim_sha = sha(SLIM)
        c = Cohort()
        pr = [] if slim_sha == SLIM_SHA else [f"slim.parquet sha256 {slim_sha} differs from PROTOCOL.md"]
        if c.n != 37_109 or len(c.rows_of_session) != 34_530:
            pr.append(f"cohort has {c.n} votes in {len(c.rows_of_session)} sessions, expected 37,109 in 34,530")
        afiles = sorted(glob.glob(os.path.join(AMD, "audit", "chunk-*.jsonl.gz")))
        audit = [r for f in afiles for r in read_jsonl_gz(f)]
        p2, tv = judge_audit(c, audit, by_seed)
        pr += p2
        tests = audit_corruptions(c, audit, by_seed)
        misses = [max(abs(x - y) for x, y in zip(v["session"], v["rows"])) for v in tv.values() if len(v) == 3]
        rec = {
            "validator": "validate/validate_amendment2.py experiment (second implementation; imports nothing from src/ or scripts/)",
            "scope": "experiment-level check of AMENDMENT-2 on the 100 audited worlds (seeds 20,000,000 to 20,000,099), "
                     "first inner split of each arm; the contrasts are checked separately once the run ends",
            "inputs": {os.path.relpath(f, PKG): sha(f) for f in afiles} | {"slim.parquet (cache)": slim_sha},
            "worlds_checked": len(audit),
            "arms": list(ARMS),
            "metric_note": "held-out win rates recomputed with the released pipeline's smoothing, denominator "
                           "w_ij + w_ji + 2 (alpha = 1); the stored values match to the tolerance below",
            "tolerance_win_rate": TOL_WR,
            "checks": [
                "audit seeds 20,000,000 to 20,000,099 in order, 4 chunks of 25",
                "every world a resample of whole sessions (all rows of a drawn session, equal counts)",
                "test rows inside the world, copies on test at most the world's copies",
                "sha256 of sorted evaluation_session_id strings on each side recomputed for 3 arms",
                "train and test session counts, shared sessions and shared votes recomputed",
                "vote-ID: 0 shared votes and every test vote carries all its copies",
                "session-ID: 0 shared sessions and 0 shared votes",
                "row-copy: test copies per language equal n minus int(0.8 n)",
                "distinct test votes per language: vote-ID equals row-copy; session-ID within the run's recorded largest miss",
                "held-out win rates of the stored rho 0 and rho 0.4 lotteries recomputed from the raw votes (5 values each)",
                "rho 0 lottery: overall train win rate 50 on the train side (identity of Definition 2, ties lottery to label)",
            ],
            "recomputed": {
                "held_out_win_rate_vectors": len(audit) * 3 * 2,
                "session_digests": len(audit) * 3 * 2,
                "shared_sessions_by_arm_world0": {arm: audit[0]["arms"][arm]["shared_sessions"] for arm in ARMS},
                "shared_votes_by_arm_world0": {arm: audit[0]["arms"][arm]["shared_votes"] for arm in ARMS},
                "session_id_distinct_vote_miss_first_split": {"max": max(misses) if misses else None,
                                                               "worlds_with_miss": sum(1 for m in misses if m > 0)},
            },
            "problems": pr,
            "corruption_tests": tests,
            "passed": not pr and all(t["rejected"] for t in tests),
        }
    else:
        out = args.out or os.path.join(PKG, "results", "amendment-2-validation.json")
        ep_path = os.path.join(AMD, "endpoints.json")
        rep, e = None, None
        if os.path.exists(ep_path):
            with open(ep_path) as fh:
                e = json.load(fh)
            rep = find_endpoint_contrasts(e)
        complete = len(worlds) == N_WORLDS and rep is not None
        pr = judge_worlds(worlds, sizes)
        ours = contrasts(worlds) if worlds else {}
        n_desc = 0
        if complete:
            pr += compare_contrasts(ours, rep)
            p2, n_desc = compare_descriptive(descriptive(worlds), e)
            pr += p2
        tests = world_corruptions(worlds, sizes, rep if complete else None) if worlds else []
        if complete:
            tests += endpoint_corruptions(worlds, e)
        rec = {
            "validator": "validate/validate_amendment2.py contrasts (second implementation; imports nothing from src/ or scripts/)",
            "inputs": {os.path.relpath(f, PKG): sha(f) for f in wfiles}
                      | ({"results/amendment-2/endpoints.json": sha(ep_path)} if os.path.exists(ep_path) else {}),
            "worlds": len(worlds),
            "complete": complete,
            "recomputed": ours,
            "descriptive_values_compared": n_desc,
            "scope": "contrasts C_dup and C_sess (mean, 2.5 and 97.5 percentiles, label at the 2.0 margin) and every "
                     "numeric value of the gain_by_arm, contrasts, inner_noise, sizes_mean_per_split and "
                     "max_unique_vote_mismatch_vs_rows_target blocks of endpoints.json, from the 40 world chunks; "
                     "the audit block and the vote-level checks are in results/amendment-2-experiment-validation.json",
            "checks": ["seeds contiguous from 20,000,000 in chunk order, 40 chunks of 25 worlds, n_inner 384",
                       "every win-rate vector has 5 values in [0, 100]",
                       "the two 192-split halves average to the 384-split held-out mean (rho 0 and 0.4, every arm)",
                       "distinct-vote miss 0 for vote-ID and row-copy; mean distinct test votes equal between them",
                       "C_dup and C_sess recomputed with percentile intervals over worlds and the sealed rule",
                       "descriptive values within half a unit of their displayed decimals"],
            "problems": pr,
            "corruption_tests": tests,
            "passed": complete and not pr and all(t["rejected"] for t in tests),
        }
        if not complete:
            rec["note"] = f"partial: {len(worlds)} of {N_WORLDS} worlds and endpoints.json {'present' if rep is not None else 'absent'}; not a validation of the endpoints"
    with open(out, "x") as fh:
        json.dump(rec, fh, indent=1)
    print(f"{args.part}: {len(rec['problems'])} problems, {sum(t['rejected'] for t in rec['corruption_tests'])} of "
          f"{len(rec['corruption_tests'])} corruptions rejected, passed={rec['passed']}")
    for p in rec["problems"][:20]:
        print("  ", p)
    for t in rec["corruption_tests"]:
        print("   corruption:", t["rejected"], t["name"], "|", t["first_problem"])


if __name__ == "__main__":
    main()
