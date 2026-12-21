"""AMENDMENT-2 runner: the first 1,000 primary worlds, three split rules with matched test sizes, 384 inner splits each.

Usage: run_amendment2.py            run (or resume) the amended part, then the analysis; each a receipted subprocess
       run_amendment2.py --part P   run one part (called by the parent)
Refuses to start unless all three seals match. A fresh start refuses an existing output directory. A resumed start
(--resume) needs one: finished 25-world chunks are kept and skipped, and each attempt gets its own receipt.
"""
import argparse
import glob
import gzip
import json
import os
import sys
import time
from multiprocessing import Pool

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TOOLKIT = os.path.abspath(os.path.join(PKG, "..", "..", "toolkit"))
OUT = os.path.join(PKG, "results", "amendment-2")
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))
sys.path.insert(0, TOOLKIT)

WORKERS = int(os.environ.get("AMENDMENT_WORKERS", "12"))
RHOS = [0.0, 0.4]
N_INNER = 384
FIRST, N_WORLDS, CHUNK = 20_000_000, 1_000, 25
AUDIT_WORLDS = 100
SEALS = ("results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json")


def guard(resume, pkg=PKG, out=OUT, seals=SEALS):
    from prt import integrity
    for seal in seals:
        if not os.path.exists(os.path.join(pkg, seal)):
            raise SystemExit(f"refusing to run: no seal at {seal}")
        changed = integrity.check_seal(pkg, seal)
        if changed:
            raise SystemExit(f"refusing to run: files under {seal} changed: " + "; ".join(changed))
    if os.path.exists(out) and not resume:
        raise SystemExit(f"refusing to run: {out} already exists (results are never overwritten; use --resume)")
    if resume and not os.path.exists(out):
        raise SystemExit(f"refusing to resume: {out} does not exist")
    if resume and os.path.exists(os.path.join(out, "endpoints.json")):
        raise SystemExit("refusing to resume: the run already finished")


def _world(seed):
    from maxlot.amendment2 import amended2_world
    from maxlot.experiment import PURE, load_cohort
    from maxlot.protocols import session_strata
    global _CACHE
    if "_CACHE" not in globals():
        import numpy as np
        import pandas as pd
        from maxlot.data import SLIM, filtered
        enc, _ = load_cohort("full")
        df, _ = filtered(pd.read_parquet(SLIM))
        _, uniques = pd.factorize(df["evaluation_session_id"])
        _CACHE = (enc, session_strata(enc), np.bincount(enc["session"], minlength=enc["n_sessions"]),
                  np.asarray(uniques.astype(str)))
    enc, strata, sess_rows, ids = _CACHE
    rec = amended2_world(enc, seed, N_INNER, RHOS, strata, pure=(PURE["gemini-2.5-pro"],), sess_rows=sess_rows,
                         session_ids=ids if seed < FIRST + AUDIT_WORLDS else None)
    return {"seed": seed, "n_inner": N_INNER, **rec}


def _write_exclusive(path, lines, gz=False):
    tmp = path + ".part"
    if os.path.exists(tmp):
        os.rename(tmp, tmp + f".abandoned-{int(time.time())}")
    with (gzip.open(tmp, "xt") if gz else open(tmp, "x")) as f:
        f.writelines(lines)
    os.link(tmp, path)  # fails if path exists, so a finished chunk is never replaced
    os.unlink(tmp)


def part_amended(path):
    chunks = [list(range(FIRST + c * CHUNK, FIRST + (c + 1) * CHUNK)) for c in range(N_WORLDS // CHUNK)]
    todo = [(c, s) for c, s in enumerate(chunks) if not os.path.exists(os.path.join(path, "worlds", f"chunk-{c:03d}.jsonl"))]
    os.makedirs(os.path.join(path, "worlds"), exist_ok=True)
    os.makedirs(os.path.join(path, "audit"), exist_ok=True)
    print(f"amended2: {len(chunks) - len(todo)} of {len(chunks)} chunks already done", flush=True)
    with Pool(WORKERS) as pool:
        for c, seeds in todo:
            lines, audit = [], []
            for rec in pool.imap(_world, seeds, chunksize=1):
                a = rec.pop("audit")
                lines.append(json.dumps(rec) + "\n")
                if a is not None:
                    audit.append(json.dumps({"seed": rec["seed"], **a}) + "\n")
            if audit:
                apath = os.path.join(path, "audit", f"chunk-{c:03d}.jsonl.gz")
                if not os.path.exists(apath):
                    _write_exclusive(apath, audit, gz=True)
            _write_exclusive(os.path.join(path, "worlds", f"chunk-{c:03d}.jsonl"), lines)
            print(f"amended2: chunk {c + 1}/{len(chunks)} {time.strftime('%H:%M:%S')}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()
    if a.part == "amended":
        part_amended(OUT)
        return
    if a.part == "analyze":
        from analyze_amendment2 import analyze
        analyze(OUT)
        return
    guard(a.resume)
    from prt import integrity
    os.makedirs(os.path.join(OUT, "receipts"), exist_ok=True)
    progress = os.path.join(OUT, "progress.jsonl")
    attempt = len(glob.glob(os.path.join(OUT, "receipts", "amended-attempt*.json.gz"))) + 1
    for part in ("amended", "analyze"):
        name = f"amended-attempt{attempt}" if part == "amended" else "analyze"
        integrity.append_progress(progress, {"part": part, "attempt": attempt, "event": "start",
                                             "time": time.strftime("%Y-%m-%dT%H:%M:%S")})
        rec = integrity.run_with_receipt([sys.executable, os.path.abspath(__file__), "--part", part],
                                         os.path.join(OUT, "receipts", f"{name}.json.gz"), cwd=PKG, timeout=6 * 3600)
        integrity.append_progress(progress, {"part": part, "attempt": attempt, "event": "end", "returncode": rec["returncode"],
                                             "seconds": rec["seconds"], "timed_out": rec["timed_out"],
                                             "time": time.strftime("%Y-%m-%dT%H:%M:%S")})
        if rec["returncode"] != 0:
            raise SystemExit(f"part {part} failed (returncode {rec['returncode']}); receipt kept; rerun with --resume")


if __name__ == "__main__":
    main()
