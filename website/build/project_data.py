"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os
import statistics

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
EXT = os.path.join(PKG, "results", "extension")

MODELS = [
    "chatgpt-4o-latest-20250326", "claude-3-5-haiku-20241022", "claude-3-5-sonnet-20241022",
    "claude-3-7-sonnet-20250219", "claude-3-7-sonnet-20250219-thinking-32k", "claude-opus-4-20250514",
    "claude-opus-4-20250514-thinking-16k", "claude-sonnet-4-20250514", "claude-sonnet-4-20250514-thinking-32k",
    "deepseek-r1-0528", "deepseek-v3-0324", "gemini-2.0-flash-001", "gemini-2.5-flash", "gemini-2.5-pro",
    "gemma-3-27b-it", "gpt-4.1-mini-2025-04-14", "llama-4-maverick-03-26-experimental",
    "llama-4-maverick-17b-128e-instruct", "mistral-medium-2505", "o3-2025-04-16", "o4-mini-2025-04-16",
    "qwen3-235b-a22b-no-thinking", "qwen3-30b-a3b",
]
GEMINI = 13
LANGS = ["en", "pl", "ru", "zh"]
RHOS = ["rho=0.0", "rho=0.4", "rho=1.0"]
SAMPLE = 400          # first worlds in file order that the explorer carries in full
BIN_LO, BIN_HI, BIN_W = -10, 26, 1


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def worst_gain(test0, test4):
    return min(test4[:4]) - min(test0[:4])


def world_record(index, rec):
    out = {"index": index, "seed": rec["seed"]}
    for rule, key in (("session", "s"), ("rows", "r")):
        r = rec["rules"][rule]
        out[key] = {"rho0": [round(v, 2) for v in r["rho=0.0"]["test"]],
                    "rho04": [round(v, 2) for v in r["rho=0.4"]["test"]],
                    "gemini": [round(v, 2) for v in r[f"model={GEMINI}"]["test"]],
                    "gain": round(worst_gain(r["rho=0.0"]["test"], r["rho=0.4"]["test"]), 2)}
    return out


def bins(values):
    edges = list(range(BIN_LO, BIN_HI + 1, BIN_W))
    counts = [0] * (len(edges) - 1)
    for v in values:
        i = min(max(int((v - BIN_LO) // BIN_W), 0), len(counts) - 1)
        counts[i] += 1
    return {"lo": BIN_LO, "width": BIN_W, "counts": counts}


def build():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            # The shared dataset cache sits outside the package; the validator checked its hash.
            if rel.endswith(" (cache)"):
                continue
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"

    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    weights = [json.loads(line) for line in open(os.path.join(EXT, "control-weights.jsonl"))]
    lottery = {k: [round(100 * statistics.fmean(w["p"][k][m] for w in weights), 2) for m in range(len(MODELS))] for k in RHOS}

    gains = {"s": [], "r": []}
    sample, negative, extremes = [], [], {}
    with open(os.path.join(EXT, "primary_sessions.jsonl")) as f:
        for i, line in enumerate(f):
            rec = json.loads(line)
            g = {k: worst_gain(rec["rules"][rule]["rho=0.0"]["test"], rec["rules"][rule]["rho=0.4"]["test"])
                 for k, rule in (("s", "session"), ("r", "rows"))}
            gains["s"].append(g["s"])
            gains["r"].append(g["r"])
            if i < SAMPLE:
                sample.append(world_record(i, rec))
            elif g["s"] <= 0:
                negative.append(world_record(i, rec))
            for tag, better in (("smallest", lambda a, b: a < b), ("largest", lambda a, b: a > b)):
                if tag not in extremes or better(g["s"], extremes[tag][0]):
                    extremes[tag] = (g["s"], i, rec)
    worlds = sample + negative
    have = {w["index"] for w in worlds}
    for tag in ("smallest", "largest"):
        _, i, rec = extremes[tag]
        if i not in have:
            worlds.append(world_record(i, rec))
            have.add(i)
    worlds.sort(key=lambda w: w["index"])
    median = statistics.median(w["s"]["gain"] for w in worlds[:SAMPLE])

    data = {
        "schema": 1, "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims],
        "models": MODELS, "gemini_index": GEMINI, "languages": LANGS,
        "lottery_mean_percent": lottery, "lottery_replications": len(weights),
        "worlds_total": len(gains["s"]), "inner_splits": 16,
        "worlds": worlds,
        "featured": {"smallest": extremes["smallest"][1], "largest": extremes["largest"][1],
                     "median_of_sample": min((w for w in worlds[:SAMPLE]), key=lambda w: abs(w["s"]["gain"] - median))["index"]},
        "gain_bins": {"s": bins(gains["s"]), "r": bins(gains["r"])},
        "gain_bins_by_count": {k: [{"worlds": n, **bins(gains[k][:n])} for n in range(1000, len(gains[k]) + 1, 1000)] for k in ("s", "r")},
        "negative_session_worlds": sum(1 for v in gains["s"] if v <= 0),
        "source": {"file": "results/extension/primary_sessions.jsonl", "sha256": sha256(os.path.join(EXT, "primary_sessions.jsonl")),
                   "weights_file": "results/extension/control-weights.jsonl", "weights_sha256": sha256(os.path.join(EXT, "control-weights.jsonl"))},
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    return data


def main():
    data = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    print("wrote", os.path.relpath(OUT, PKG), len(data["worlds"]), "worlds")


if __name__ == "__main__":
    main()
