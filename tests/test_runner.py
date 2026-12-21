import json
import os

import pytest

import run_extension
from analyze_extension import interval
from prt import integrity


def fake_pkg(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("protocol\n")
    integrity.seal(str(tmp_path), ["PROTOCOL.md"])
    return tmp_path


def test_guard_refuses_without_seal(tmp_path):
    with pytest.raises(SystemExit, match="no seal"):
        run_extension.guard(str(tmp_path), str(tmp_path / "results" / "extension"))


def test_guard_refuses_changed_file(tmp_path):
    pkg = fake_pkg(tmp_path)
    (pkg / "PROTOCOL.md").write_text("edited\n")
    with pytest.raises(SystemExit, match="changed"):
        run_extension.guard(str(pkg), str(pkg / "results" / "extension"))


def test_guard_refuses_existing_output(tmp_path):
    pkg = fake_pkg(tmp_path)
    (pkg / "results" / "extension").mkdir()
    with pytest.raises(SystemExit, match="already exists"):
        run_extension.guard(str(pkg), str(pkg / "results" / "extension"))


def test_guard_passes_clean(tmp_path):
    pkg = fake_pkg(tmp_path)
    run_extension.guard(str(pkg), str(pkg / "results" / "extension"))


def test_interval():
    r = interval(list(range(1, 101)))
    assert r["n"] == 100 and r["share_positive"] == 1.0 and 2 < r["p2.5"] < 4 and 97 < r["p97.5"] < 99
