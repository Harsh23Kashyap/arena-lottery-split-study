"""Pre-seal development runs on the development slice only (baseline ordering check R6 and the power check)."""
import json
import os
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
from maxlot.experiment import RHOS, load_cohort, run_heldout, summarise_heldout  # noqa: E402

N_REP = int(sys.argv[1]) if len(sys.argv) > 1 else 200
SLICE = sys.argv[2] if len(sys.argv) > 2 else "dev"
OUT = sys.argv[3] if len(sys.argv) > 3 else "results/dev"
ARMS = ["paper", "vote", "session", "session_plain", "time"]


def main():
    enc, langs = load_cohort(SLICE)
    out_dir = os.path.join(PKG, OUT)
    os.makedirs(out_dir, exist_ok=True)
    summary = {"slice": SLICE, "rows": int(len(enc["group"])), "replications_per_arm": N_REP,
               "seeds": "9,000,000 + b, b = 0..N-1", "arms": {}}
    for arm in ARMS:
        t0 = time.time()
        path = os.path.join(out_dir, f"{arm}.jsonl")
        with open(path, "x") as f:
            run_heldout(enc, arm, [9_000_000 + b for b in range(N_REP)], RHOS, f)
        with open(path) as f:
            summary["arms"][arm] = summarise_heldout(f.readlines(), langs)
        summary["arms"][arm]["seconds"] = round(time.time() - t0, 1)
        print(arm, summary["arms"][arm]["seconds"], "s", flush=True)
    with open(os.path.join(out_dir, "summary.json"), "x") as f:
        json.dump(summary, f, indent=1)


if __name__ == "__main__":
    main()
