"""Pre-seal discriminating-power check of the nested design on the development slice and its half."""
import json
import os
import sys
import time

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(PKG, "src"))
from maxlot.experiment import load_cohort, run_nested, summarise_heldout  # noqa: E402

B, S = int(sys.argv[1]), int(sys.argv[2])


def main():
    out_dir = os.path.join(PKG, "results", "dev", "nested")
    os.makedirs(out_dir, exist_ok=True)
    summary = {"outer": B, "inner": S, "seeds": "9,500,000 + b", "slices": {}}
    for sl in ("dev-half", "dev"):
        enc, langs = load_cohort(sl)
        summary["slices"][sl] = {"rows": int(len(enc["group"]))}
        for arm in ("paper_nested", "session_nested"):
            t0 = time.time()
            path = os.path.join(out_dir, f"{sl}-{arm}.jsonl")
            with open(path, "x") as f:
                run_nested(enc, arm, [9_500_000 + b for b in range(B)], S, [0.0, 0.4], f)
            with open(path) as f:
                summary["slices"][sl][arm] = summarise_heldout(f.readlines(), langs)
            summary["slices"][sl][arm]["seconds"] = round(time.time() - t0, 1)
            print(sl, arm, summary["slices"][sl][arm]["seconds"], flush=True)
    with open(os.path.join(out_dir, "summary.json"), "x") as f:
        json.dump(summary, f, indent=1)


if __name__ == "__main__":
    main()
