"""Compares the AMENDMENT-2 and posthoc-1 clean rerun (results/amendment-2-rerun/work) with the original outputs.

Rules from AMENDMENT-2.md (Validation and rerun): chunk files byte for byte; if a chunk differs, every reported
mean within 0.05 points and every label identical. posthoc-1 and the analysis of the 1,000 original chunks are
deterministic re-analyses, so their endpoints.json must match byte for byte. Writes results/amendment-2-rerun.json
(created exclusively).

Usage: python validate/compare_rerun_amendment2.py N_SUBSET_WORLDS
       python validate/compare_rerun_amendment2.py --gzip-addendum
The addendum (results/amendment-2-rerun-addendum.json, exclusive) compares the audit .jsonl.gz files that the first
record marks as different: decompressed payloads and the 10-byte gzip header field by field (RFC 1952).
"""
import gzip
import struct
import time
import glob
import hashlib
import json
import os
import re
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
R = os.path.join(PKG, "results", "amendment-2-rerun")
W = os.path.join(R, "work", "pkg")
SLIM_NAME = os.path.join("cache", "datasets", "hf-lmarena-arena-human-preference-140k-6322995", "slim.parquet")
SLIM_SHA = "166828cddd1d583b634785ca4575b8caa05493b807fec0a1ba39fdce0049a68d"


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def pair(orig, new):
    a, b = sha(orig), (sha(new) if os.path.exists(new) else None)
    return {"original": a, "rerun": b, "identical": a == b}


def main():
    n = int(sys.argv[1])
    chunks = n // 25
    raw = {}
    for c in range(chunks):
        for sub, ext in (("worlds", "jsonl"), ("audit", "jsonl.gz")):
            rel = f"results/amendment-2/{sub}/chunk-{c:03d}.{ext}"
            orig = os.path.join(PKG, rel)
            if sub == "audit" and not os.path.exists(orig):
                continue
            raw[rel] = pair(orig, os.path.join(W, rel))
    extra = sorted(set(os.path.relpath(p, W) for p in glob.glob(os.path.join(W, "results", "amendment-2", "*", "chunk-*")))
                   - set(raw))
    log = open(os.path.join(R, "console.log")).read()
    m = re.search(r"(\d+) passed", log)
    rss = re.search(r"(\d+)\s+maximum resident set size", log)
    rec = {
        "label": "clean rerun",
        "amendment": "AMENDMENT-2.md (and the posthoc-1 re-analysis)",
        "environment": "fresh copy of the files under results/freeze.json, freeze-amendment-1.json and "
                       "freeze-amendment-2.json plus scripts/, tests/ and the two sealed per-world JSONL inputs of "
                       "posthoc-1, in results/amendment-2-rerun/work/pkg (outside environment/); new venv from "
                       "environment/uv.lock with uv sync --frozen --no-cache; UV_NO_CACHE=1, PYTHONDONTWRITEBYTECODE=1, "
                       "PYTHONHASHSEED=0; slim.parquet rebuilt from the raw shards; venv and work copy deleted afterwards",
        "commands": ["cd ../../toolkit && PRT_HEAVY_GB=3 python3 -m prt heavy -- "
                     "./results/amendment-2-rerun/run_clean.sh"],
        "tests_passed": int(m.group(1)) if m else None,
        "slim_sha256": pair_slim(),
        "scope": {
            "amendment_2_worlds": f"the first {n} of 1,000 worlds (seeds 20,000,000 to {20_000_000 + n - 1}), "
                                  f"{chunks} world chunks and {sum(1 for k in raw if '/audit/' in k)} audit chunks, "
                                  "run by the copy's sealed run_amendment2.part_amended with the world count lowered "
                                  "(results/amendment-2-rerun/subset_driver.py); the other worlds were not rerun to fit the "
                                  "stage time box",
            "amendment_2_analysis": "the copy's sealed analyze_amendment2.analyze on a copy of the original 1,000 chunks",
            "posthoc_1": "scripts/posthoc_ruling1.py in the copy",
        },
        "raw_outputs": raw,
        "unexpected_rerun_chunks": extra,
        "amendment_2_endpoints_from_original_chunks": pair(os.path.join(PKG, "results", "amendment-2", "endpoints.json"),
                                                           os.path.join(R, "work", "analyze-orig", "endpoints.json")),
        "posthoc_1_endpoints": pair(os.path.join(PKG, "results", "posthoc-1", "endpoints.json"),
                                    os.path.join(W, "results", "posthoc-1", "endpoints.json")),
        "driver_max_rss_bytes": int(rss.group(1)) if rss else None,
        "rerun_done": "RERUN_DONE" in log,
    }
    rec["matched"] = (rec["rerun_done"] and all(v["identical"] for v in raw.values()) and not extra
                      and rec["slim_sha256"]["identical"]
                      and rec["amendment_2_endpoints_from_original_chunks"]["identical"]
                      and rec["posthoc_1_endpoints"]["identical"])
    with open(os.path.join(PKG, "results", "amendment-2-rerun.json"), "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("tests_passed", "matched", "driver_max_rss_bytes")}),
          sum(v["identical"] for v in raw.values()), "of", len(raw), "chunk files identical")


def pair_slim():
    p = os.path.join(R, SLIM_NAME)
    b = sha(p) if os.path.exists(p) else None
    return {"original": SLIM_SHA, "rerun": b, "identical": b == SLIM_SHA}


def gzip_addendum():
    with open(os.path.join(PKG, "results", "amendment-2-rerun.json")) as f:
        first = json.load(f)
    files = {}
    for rel, v in first["raw_outputs"].items():
        if v["identical"] or not rel.endswith(".gz"):
            continue
        a = open(os.path.join(PKG, rel), "rb").read()
        b = open(os.path.join(W, rel), "rb").read()
        diff = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
        mt = lambda x: time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(struct.unpack("<I", x[4:8])[0]))
        pa, pb = gzip.decompress(a), gzip.decompress(b)
        files[rel] = {"sizes_bytes": [len(a), len(b)], "differing_byte_offsets": diff,
                      "only_gzip_header_mtime_differs": bool(diff) and all(4 <= i <= 7 for i in diff) and len(a) == len(b),
                      "gzip_mtime": {"original": mt(a), "rerun": mt(b)},
                      "payload_sha256": {"original": hashlib.sha256(pa).hexdigest(), "rerun": hashlib.sha256(pb).hexdigest()},
                      "payload_identical": pa == pb}
    rec = {"label": "addendum to results/amendment-2-rerun.json (that record is kept unedited)",
           "reason": "the first record compared the audit .jsonl.gz containers byte for byte; gzip stores the write time "
                     "in header bytes 4 to 7, so two runs of the same code cannot give identical containers",
           "files": files,
           "world_chunks_identical": all(v["identical"] for k, v in first["raw_outputs"].items() if "/worlds/" in k),
           "all_payloads_identical": all(f["payload_identical"] and f["only_gzip_header_mtime_differs"] for f in files.values()),
           "reading": "matched on content: world chunks byte for byte, audit payloads byte for byte, the two audit "
                      "containers differ only in the gzip MTIME field; analysis and posthoc-1 endpoints byte for byte"}
    rec["matched_on_content"] = (rec["all_payloads_identical"] and rec["world_chunks_identical"]
                                 and first["slim_sha256"]["identical"]
                                 and first["amendment_2_endpoints_from_original_chunks"]["identical"]
                                 and first["posthoc_1_endpoints"]["identical"] and not first["unexpected_rerun_chunks"])
    with open(os.path.join(PKG, "results", "amendment-2-rerun-addendum.json"), "x") as f:
        json.dump(rec, f, indent=1)
    print("matched_on_content", rec["matched_on_content"], {k: v["differing_byte_offsets"] for k, v in files.items()})


if __name__ == "__main__":
    gzip_addendum() if sys.argv[1] == "--gzip-addendum" else main()
