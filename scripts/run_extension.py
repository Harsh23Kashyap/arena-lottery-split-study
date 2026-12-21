"""Sealed runner: the control reproduction at full scale and the session-holdout extension.

Usage: run_extension.py            run every part (each part is a receipted subprocess), then the analysis
       run_extension.py --part P   run one part (called by the parent)
Refuses to start if the seal in results/freeze.json does not match, and never writes into an existing output.
"""
import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOOLKIT = os.path.abspath(os.path.join(PKG, "..", "..", "toolkit"))
OUT = os.path.join(PKG, "results", "extension")
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, TOOLKIT)

WORKERS = 8
RHOS_GRID = [round(0.1 * i, 1) for i in range(11)]
RHOS_NESTED = [0.0, 0.4, 1.0]
N_INNER = 16
PARTS = {
    # part: (cohort, world, outer seeds, n_inner)
    "primary_sessions": ("full", "sessions", range(20_000_000, 20_010_000), N_INNER),
    "secondary_votes": ("full", "votes", range(30_000_000, 30_002_000), N_INNER),
    "secondary_time": ("full", "time", range(40_000_000, 40_010_000), 1),
    "secondary_untouched": ("untouched", "sessions", range(50_000_000, 50_002_000), N_INNER),
}


def guard(pkg=PKG, out=OUT, seal="results/freeze.json"):
    from prt import integrity
    if not os.path.exists(os.path.join(pkg, seal)):
        raise SystemExit("refusing to run: no seal at results/freeze.json")
    changed = integrity.check_seal(pkg, seal)
    if changed:
        raise SystemExit("refusing to run: sealed files changed: " + "; ".join(changed))
    if os.path.exists(out):
        raise SystemExit(f"refusing to run: {out} already exists (results are never overwritten)")


def _world(args):
    cohort, world, seed, n_inner = args
    from maxlot.experiment import load_cohort, nested_world
    from maxlot.protocols import session_strata
    global _CACHE
    if "_CACHE" not in globals() or _CACHE[0] != cohort:
        enc, langs = load_cohort(cohort)
        _CACHE = (cohort, enc, session_strata(enc))
    _, enc, strata = _CACHE
    return {"seed": seed, "rules": nested_world(enc, world, seed, n_inner, RHOS_NESTED, strata)}


def part_control(path):
    """Authors' protocol with the authors' seeds: held-out (seed 42 + 100000 b) and Figure 4 weights (1 + 100000 b)."""
    from maxlot.experiment import PURE, load_cohort, run_heldout, run_weights
    enc, _ = load_cohort("full")
    with open(os.path.join(path, "control-heldout.jsonl"), "x") as f:
        run_heldout(enc, "paper", [42 + 100000 * b for b in range(200)], RHOS_GRID, f, pure=tuple(PURE.values()))
    with open(os.path.join(path, "control-weights.jsonl"), "x") as f:
        run_weights(enc, [1 + 100000 * b for b in range(200)], RHOS_GRID, f)


def part_nested(name, path):
    cohort, world, seeds, n_inner = PARTS[name]
    with Pool(WORKERS) as pool, open(os.path.join(path, f"{name}.jsonl"), "x") as f:
        for i, rec in enumerate(pool.imap(_world, [(cohort, world, s, n_inner) for s in seeds], chunksize=20)):
            f.write(json.dumps(rec) + "\n")
            if (i + 1) % 500 == 0:
                print(f"{name}: {i + 1}/{len(seeds)}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part")
    a = ap.parse_args()
    if a.part:
        if a.part == "control":
            part_control(OUT)
        elif a.part == "analyze":
            from analyze_extension import analyze
            analyze(OUT)
        else:
            part_nested(a.part, OUT)
        return
    guard()
    from prt import integrity
    os.makedirs(OUT)
    os.makedirs(os.path.join(OUT, "receipts"))
    progress = os.path.join(OUT, "progress.jsonl")
    for part in ["control", *PARTS, "analyze"]:
        integrity.append_progress(progress, {"part": part, "event": "start", "time": time.strftime("%Y-%m-%dT%H:%M:%S")})
        rec = integrity.run_with_receipt([sys.executable, os.path.abspath(__file__), "--part", part],
                                         os.path.join(OUT, "receipts", f"{part}.json.gz"), cwd=PKG, timeout=4 * 3600)
        integrity.append_progress(progress, {"part": part, "event": "end", "returncode": rec["returncode"],
                                             "seconds": rec["seconds"], "timed_out": rec["timed_out"]})
        if rec["returncode"] != 0:
            raise SystemExit(f"part {part} failed (returncode {rec['returncode']}); receipt kept")


if __name__ == "__main__":
    main()
