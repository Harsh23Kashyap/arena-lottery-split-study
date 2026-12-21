"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(__file__))
import project_data  # noqa: E402

PKG = project_data.PKG
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")
EXT = project_data.EXT


def main():
    data = json.load(open(DIST))
    problems = []
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    if len(data["claims"]) != len(claims):
        problems.append("claim count differs from claims.json")

    # Every projected field, rebuilt from the validated results, must equal what the site ships.
    fresh = project_data.build()
    for key in sorted(set(fresh) | set(data)):
        if fresh.get(key) != data.get(key):
            problems.append(f"field {key} differs from a fresh projection of results/")

    # Independent spot checks against the raw JSONL and endpoints.json.
    lines = open(os.path.join(EXT, "primary_sessions.jsonl")).read().splitlines()
    for w in data["worlds"]:
        rec = json.loads(lines[w["index"]])
        if rec["seed"] != w["seed"]:
            problems.append(f"world {w['index']}: seed differs")
        for rule, key in (("session", "s"), ("rows", "r")):
            r = rec["rules"][rule]
            for field, src in (("rho0", r["rho=0.0"]["test"]), ("rho04", r["rho=0.4"]["test"]), ("gemini", r["model=13"]["test"])):
                if any(abs(a - b) > 0.0051 for a, b in zip(w[key][field], src)):
                    problems.append(f"world {w['index']} {rule} {field} differs from the JSONL")
    ends = json.load(open(os.path.join(EXT, "endpoints.json")))
    gains = [project_data.worst_gain(json.loads(l)["rules"]["session"]["rho=0.0"]["test"], json.loads(l)["rules"]["session"]["rho=0.4"]["test"]) for l in lines]
    if round(statistics.fmean(gains), 3) != ends["primary"]["session"]["worst_group_gain_rho0.4_vs_rho0"]["mean"]:
        problems.append("mean worst-language gain does not match endpoints.json")
    if sum(data["gain_bins"]["s"]["counts"]) != data["worlds_total"] or data["worlds_total"] != ends["primary"]["session"]["worst_group_gain_rho0.4_vs_rho0"]["n"]:
        problems.append("histogram does not cover every world")
    gem = data["lottery_mean_percent"]
    for k, claim in (("rho=0.0", "72.97"), ("rho=0.4", "51.86"), ("rho=1.0", "34.60")):
        if f"{gem[k][data['gemini_index']]:.2f}" != claim:
            problems.append(f"Gemini 2.5 Pro weight at {k} is not the claimed {claim}")

    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(data['worlds'])} worlds, {len(data['claims'])} claims)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
