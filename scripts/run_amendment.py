"""AMENDMENT-1 runner: 2,000 primary worlds with 192 inner splits per rule, then the amended analysis.

Usage: run_amendment.py            run the amended part and the analysis (each a receipted subprocess)
       run_amendment.py --part P   run one part (called by the parent)
Refuses to start unless both seals match (results/freeze.json and results/freeze-amendment-1.json) and the output
directory is absent.
"""
import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOOLKIT = os.path.abspath(os.path.join(PKG, "..", "..", "toolkit"))
OUT = os.path.join(PKG, "results", "amendment-1")
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, TOOLKIT)

WORKERS = int(os.environ.get("AMENDMENT_WORKERS", "10"))
RHOS = [0.0, 0.4, 1.0]
N_INNER = 192
SEEDS = range(20_000_000, 20_002_000)
SEALS = ("results/freeze.json", "results/freeze-amendment-1.json")


def guard(pkg=PKG, out=OUT, seals=SEALS):
    from prt import integrity
    for seal in seals:
        if not os.path.exists(os.path.join(pkg, seal)):
            raise SystemExit(f"refusing to run: no seal at {seal}")
        changed = integrity.check_seal(pkg, seal)
        if changed:
            raise SystemExit(f"refusing to run: files under {seal} changed: " + "; ".join(changed))
    if os.path.exists(out):
        raise SystemExit(f"refusing to run: {out} already exists (results are never overwritten)")


def _world(seed):
    from maxlot.amendment import amended_world
    from maxlot.experiment import PURE, load_cohort
    from maxlot.protocols import session_strata
    global _CACHE
    if "_CACHE" not in globals():
        enc, _ = load_cohort("full")
        _CACHE = (enc, session_strata(enc))
    enc, strata = _CACHE
    rec = amended_world(enc, seed, N_INNER, RHOS, strata, pure=(PURE["gemini-2.5-pro"],))
    return {"seed": seed, "n_inner": N_INNER, **rec}


def part_amended(path):
    with Pool(WORKERS) as pool, open(os.path.join(path, "amended_sessions.jsonl"), "x") as f:
        for i, rec in enumerate(pool.imap(_world, list(SEEDS), chunksize=5)):
            f.write(json.dumps(rec) + "\n")
            if (i + 1) % 100 == 0:
                print(f"amended: {i + 1}/{len(SEEDS)}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part")
    a = ap.parse_args()
    if a.part == "amended":
        part_amended(OUT)
        return
    if a.part == "analyze":
        from analyze_amendment import analyze
        analyze(OUT, os.path.join(PKG, "results", "extension", "primary_sessions.jsonl"))
        return
    guard()
    from prt import integrity
    os.makedirs(os.path.join(OUT, "receipts"))
    progress = os.path.join(OUT, "progress.jsonl")
    for part in ("amended", "analyze"):
        integrity.append_progress(progress, {"part": part, "event": "start", "time": time.strftime("%Y-%m-%dT%H:%M:%S")})
        rec = integrity.run_with_receipt([sys.executable, os.path.abspath(__file__), "--part", part],
                                         os.path.join(OUT, "receipts", f"{part}.json.gz"), cwd=PKG, timeout=4 * 3600)
        integrity.append_progress(progress, {"part": part, "event": "end", "returncode": rec["returncode"],
                                             "seconds": rec["seconds"], "timed_out": rec["timed_out"]})
        if rec["returncode"] != 0:
            raise SystemExit(f"part {part} failed (returncode {rec['returncode']}); receipt kept")


if __name__ == "__main__":
    main()
