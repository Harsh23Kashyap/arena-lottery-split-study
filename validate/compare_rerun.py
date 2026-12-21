"""Compare the clean rerun (results/rerun/work/pkg) with the sealed run and write results/rerun.json.

Rule from PROTOCOL.md, Rerun tolerance: endpoints.json must match exactly; if HiGHS picks a different optimal
lottery somewhere, every reported mean must agree within 0.05 points and every decision label must be identical.
Timings, paths and receipts' stdout are excluded. Imports nothing from src/ or scripts/.
"""
import glob
import gzip
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ORIG = os.path.join(PKG, "results", "extension")
WORK = os.path.join(PKG, "results", "rerun", "work", "pkg")
NEW = os.path.join(WORK, "results", "extension")
SLIM_NEW = os.path.join(PKG, "results", "rerun", "cache", "datasets", "hf-lmarena-arena-human-preference-140k-6322995", "slim.parquet")
SLIM_SHA = "166828cddd1d583b634785ca4575b8caa05493b807fec0a1ba39fdce0049a68d"  # PROTOCOL.md, Data
RAW_FILES = ["control-heldout.jsonl", "control-weights.jsonl", "primary_sessions.jsonl", "secondary_votes.jsonl",
             "secondary_time.jsonl", "secondary_untouched.jsonl"]


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def flatten(d, path=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from flatten(v, f"{path}.{k}" if path else k)
    elif isinstance(d, list):
        for i, v in enumerate(d):
            yield from flatten(v, f"{path}[{i}]")
    else:
        yield path, d


def main():
    differences, compared = [], []
    # 1. raw outputs, byte for byte
    raw = {}
    for f in RAW_FILES:
        a, b = os.path.join(ORIG, f), os.path.join(NEW, f)
        same = os.path.exists(b) and sha(a) == sha(b)
        raw[f] = {"original": sha(a), "rerun": sha(b) if os.path.exists(b) else None, "identical": same}
        compared.append(f"results/extension/{f} (sha256)")
        if not same:
            differences.append(f"{f}: sha256 differs")
    # 2. endpoints.json, every field
    e1 = dict(flatten(json.load(open(os.path.join(ORIG, "endpoints.json")))))
    e2 = dict(flatten(json.load(open(os.path.join(NEW, "endpoints.json"))))) if os.path.exists(os.path.join(NEW, "endpoints.json")) else {}
    exact = e1 == e2
    worst = 0.0
    for k in sorted(set(e1) | set(e2)):
        a, b = e1.get(k), e2.get(k)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
            worst = max(worst, abs(a - b))
            if a != b and (k.endswith(".mean") or "test_mean" in k or "train_overall_mean" in k or k.endswith("ours")) and abs(a - b) > 0.05:
                differences.append(f"endpoints {k}: {a} vs {b} (over 0.05)")
            elif a != b:
                differences.append(f"endpoints {k}: {a} vs {b} (within tolerance)")
        elif a != b:
            differences.append(f"endpoints {k}: {a!r} vs {b!r}")
    compared.append(f"results/extension/endpoints.json (all {len(e1)} fields)")
    labels_same = all(e1.get(k) == e2.get(k) for k in e1 if k.startswith("decision.") or k.endswith(".within"))
    # 3. data preparation from the raw shards, and the cohort summary
    slim_sha = sha(SLIM_NEW) if os.path.exists(SLIM_NEW) else None
    compared.append("slim.parquet rebuilt from the raw shards (sha256 against PROTOCOL.md)")
    if slim_sha != SLIM_SHA:
        differences.append(f"slim.parquet sha256 {slim_sha} differs from PROTOCOL.md {SLIM_SHA}")
    c1 = json.load(open(os.path.join(PKG, "results", "baseline", "cohort-structure.json")))
    c2p = os.path.join(WORK, "results", "baseline", "cohort-structure.json")
    c2 = json.load(open(c2p)) if os.path.exists(c2p) else {}
    compared.append("results/baseline/cohort-structure.json (every field)")
    for k in sorted(set(c1) | set(c2)):
        if c1.get(k) != c2.get(k):
            differences.append(f"cohort-structure {k}: {c1.get(k)!r} vs {c2.get(k)!r}")
    # 4. return codes (timings excluded)
    rc = {}
    for f in sorted(glob.glob(os.path.join(NEW, "receipts", "*.json.gz"))):
        with gzip.open(f) as g:
            rc[os.path.basename(f)] = json.load(g)["returncode"]
    compared.append("receipts return codes")
    if len(rc) != 6 or any(v != 0 for v in rc.values()):
        differences.append(f"receipts: {rc}")
    real = [d for d in differences if "(within tolerance)" not in d]
    matched = not real and labels_same
    seconds = {}
    prog = os.path.join(NEW, "progress.jsonl")
    if os.path.exists(prog):
        for line in open(prog):
            e = json.loads(line)
            if e.get("event") == "end":
                seconds[e["part"]] = e["seconds"]
    rec = {
        "label": "clean rerun",
        "environment": "fresh copy of the 15 sealed files plus scripts/prepare_data.py in results/rerun/work/pkg; new venv from "
                       "environment/uv.lock with uv sync --frozen --no-cache (UV_NO_CACHE=1); PYTHONDONTWRITEBYTECODE=1; "
                       "slim.parquet rebuilt from the raw shards into a new cache path; pytest run with its cache disabled",
        "commands": [
            "cd ../../toolkit && PRT_HEAVY_GB=4 python3 -m prt heavy -- "
            "./results/rerun/run_clean.sh",
            "python3 validate/compare_rerun.py",
        ],
        "compared": compared,
        "excluded_fields": ["timings (progress.jsonl times and seconds, receipt seconds)", "receipt cmd, cwd and stdout (paths differ)"],
        "tolerances": {"raw outputs": "byte-identical expected", "endpoints.json": "exact; fallback per PROTOCOL.md: every mean within 0.05 points and identical decision labels",
                       "slim.parquet": "sha256 equal to PROTOCOL.md"},
        "matched": matched,
        "exact_endpoints": exact,
        "largest_endpoint_difference": worst,
        "decision_labels_identical": labels_same,
        "raw_outputs": raw,
        "slim_sha256": slim_sha,
        "rerun_part_seconds": seconds,
        "differences": differences,
    }
    with open(os.path.join(PKG, "results", "rerun.json"), "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("matched", "exact_endpoints", "largest_endpoint_difference", "decision_labels_identical", "differences", "rerun_part_seconds")}, indent=1))


if __name__ == "__main__":
    main()
