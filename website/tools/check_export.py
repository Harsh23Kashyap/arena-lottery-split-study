"""Check a world record downloaded from the explorer against the page's own data.

Usage: python3 tools/check_export.py <world-record.json> [--data <data.json>]

Exit 0 when the record's provenance (data hash, package version, claim ids) matches the shipped data.json, the
world exists there with the same seed and values, and the worst languages and gains recompute to what the record
states. Exit 1 on the first class of mismatch, with every problem printed.
"""
import argparse
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]
KEYS = {"s": "session", "r": "rows"}


def recomputed_hash(data):
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def worst(values):
    four = values[:4]
    return four.index(min(four))


def check(record, data):
    problems = []
    if not isinstance(record, dict):
        return ["world record must be a JSON object"]
    if type(record.get("schema")) is not int or record["schema"] != 1:
        return ["schema must be integer 1"]
    for key in ("source", "world", "rules"):
        if not isinstance(record.get(key), dict):
            return [f"{key} must be an object"]
    if record.get("claim_ids") != ["C2", "C4", "C5"]:
        return ["world record evidence must be C2, C4 and C5 exactly once, in order"]
    if record.get("value_order") != [*data["languages"], "overall"]:
        return ["value order must match the four languages followed by overall"]
    for key in ("index", "position", "seed"):
        if type(record["world"].get(key)) is not int or record["world"][key] < 0:
            return [f"world {key} must be a non-negative integer"]
    if type(record["source"].get("line")) is not int:
        return ["source line must be an integer"]
    if record["source"].get("file") != data["source"]["file"]:
        return ["source file path differs"]
    def finite_number(value, lo, hi):
        return type(value) in (int, float) and lo <= value <= hi and math.isfinite(value)
    if not finite_number(record.get("contrast_session_minus_rows"), -200, 200):
        return ["contrast must be a finite number between -200 and 200"]
    for name in KEYS.values():
        rule = record["rules"].get(name)
        if not isinstance(rule, dict):
            return [f"{name} rule must be an object"]
        for field in ("rho0", "rho04", "gemini"):
            values = rule.get(field)
            if not isinstance(values, list) or len(values) != 5 or not all(finite_number(v, 0, 100) for v in values):
                return [f"{name} {field} must contain five finite win rates from 0 to 100"]
        if not finite_number(rule.get("gain"), -100, 100):
            return [f"{name} gain must be a finite number from -100 to 100"]
    if record.get("schema") != 1 or record.get("kind") != "world-record":
        problems.append("not a world record of schema 1")
        return problems
    if recomputed_hash(data) != data.get("data_sha256"):
        problems.append("data.json does not match its own data_sha256")
    if record.get("data_sha256") != data.get("data_sha256"):
        problems.append("record was exported from different data (data_sha256 differs)")
    if record.get("package_version") != data.get("package_version"):
        problems.append("package_version differs")
    claim_ids = {c["id"] for c in data["claims"]}
    missing = [c for c in record.get("claim_ids", []) if c not in claim_ids]
    if missing or not record.get("claim_ids"):
        problems.append(f"claim ids not in the data: {missing or 'none given'}")
    if record.get("source", {}).get("sha256") != data["source"]["sha256"]:
        problems.append("source file hash differs")

    langs = data["languages"]
    if record.get("languages") != langs:
        problems.append("language order differs")
    worlds = {w["index"]: w for w in data["worlds"]}
    meta = record.get("world", {})
    world = worlds.get(meta.get("index"))
    if world is None:
        problems.append(f"world index {meta.get('index')} is not among the saved worlds")
        return problems
    if world["seed"] != meta.get("seed") or meta.get("position") != world["index"] + 1:
        problems.append("seed or position differs from the saved world")
    if record.get("source", {}).get("line") != world["index"] + 1:
        problems.append("source line does not point at the world")
    gains = {}
    for key, name in KEYS.items():
        rec = record.get("rules", {}).get(name, {})
        ref = world[key]
        for field in ("rho0", "rho04", "gemini"):
            if rec.get(field) != ref[field]:
                problems.append(f"{name} {field} differs from the saved world")
        if rec.get("worst_rho0") != langs[worst(ref["rho0"])] or rec.get("worst_rho04") != langs[worst(ref["rho04"])]:
            problems.append(f"{name}: worst language does not recompute")
        g = round(min(ref["rho04"][:4]) - min(ref["rho0"][:4]), 2)
        if abs(g - ref["gain"]) > 0.011 or rec.get("gain") != ref["gain"]:
            problems.append(f"{name}: gain does not recompute ({g} against {rec.get('gain')})")
        gains[key] = ref["gain"]
    if abs(record.get("contrast_session_minus_rows", 1e9) - round(gains["s"] - gains["r"], 2)) > 0.005:
        problems.append("session minus rows contrast does not recompute")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("record")
    ap.add_argument("--data")
    args = ap.parse_args()
    data_path = args.data or next((p for p in DEFAULT_DATA if os.path.exists(p)), None)
    if not data_path:
        print("FAIL no data.json found; build the site or pass --data")
        sys.exit(1)
    def reject_constant(value):
        raise ValueError(f"non-finite JSON number: {value}")
    try:
        with open(args.record) as source:
            record = json.load(source, parse_constant=reject_constant)
        with open(data_path) as source:
            data = json.load(source, parse_constant=reject_constant)
    except (OSError, ValueError) as error:
        sys.exit(f"FAIL cannot read export or data: {error}")
    problems = check(record, data)
    for p in problems:
        print("FAIL", p)
    if problems:
        sys.exit(1)
    w = record.get("world", {})
    print(f"export check {'FAIL' if problems else 'PASS'}: world {w.get('position')} seed {w.get('seed')}, "
          f"claims {','.join(record.get('claim_ids', []))}, data {str(record.get('data_sha256'))[:12]}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
