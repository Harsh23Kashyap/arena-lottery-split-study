"""Download the seven parquet shards of lmarena-ai/arena-human-preference-140k at the pinned revision and check sha256.

Writes into <root>/cache/datasets/hf-lmarena-arena-human-preference-140k-6322995/raw/, where <root> is two levels above
the package folder (the layout the code expects). Skips a shard already present with the right hash. About 1.6 GB.
"""
import hashlib
import os
import sys
import urllib.request

REV = "6322995ab34d7c2693e3f47dd13fa5caa0789a74"
SHA = {
    0: "7b871a964dc9b238fe0d59f817dbe1a7a56934e23ec4d989f86e6891e5a891cf",
    1: "0cd29a6e3261159f41a69b28cd7f08c0bbbc1ef08ba18438d386a1b0c144af8a",
    2: "c633264fe8f0fa26cc9aa49961a75dc428791f70c7a476cbed766963b88bee24",
    3: "5bcf04c9f4488006a4a7ee944d886ee123e118b7f7d2db04b4ff6dbd8125e6b0",
    4: "2c50b4b3f6a5c02d660f5a70d5006332ddc00f5eb21f8e4d92bde3856647969b",
    5: "de59f74dce7477beaec55936b31a88537b93c5cbb4b483cfc6879a6862ce5e3b",
    6: "1a32a1c6934ebcaa3019643a08fb57563ee0a9be282d3222def3c572a49e9f4c",
}
PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(PKG, "..", "..", "cache", "datasets", "hf-lmarena-arena-human-preference-140k-6322995", "raw")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    os.makedirs(RAW, exist_ok=True)
    bad = 0
    for n, want in SHA.items():
        name = f"train-{n:05d}-of-00007.parquet"
        path = os.path.join(RAW, name)
        if not (os.path.exists(path) and sha256(path) == want):
            url = f"https://huggingface.co/datasets/lmarena-ai/arena-human-preference-140k/resolve/{REV}/data/{name}"
            urllib.request.urlretrieve(url, path + ".part")
            os.replace(path + ".part", path)
        ok = sha256(path) == want
        bad += not ok
        print(f"{name} {'OK' if ok else 'SHA256 MISMATCH'}")
    print("fetch PASS" if not bad else f"fetch FAIL: {bad} shard(s) mismatched")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
