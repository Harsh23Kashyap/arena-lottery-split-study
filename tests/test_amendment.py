import json

import numpy as np
import pytest

import run_amendment
from analyze_amendment import contrast, label
from maxlot.amendment import amended_world
from maxlot.experiment import PURE, load_cohort, nested_world
from maxlot.protocols import session_strata
from prt import integrity


@pytest.fixture(scope="module")
def dev():
    enc, _ = load_cohort("dev")
    return enc, session_strata(enc)


def test_untagged_stream_reproduces_primary_world(dev):
    enc, strata = dev
    a = amended_world(enc, 7, 2, [0.0, 0.4], strata, pure=(PURE["gemini-2.5-pro"],), tag=None)
    b = nested_world(enc, "sessions", 7, 2, [0.0, 0.4], strata)
    for rule in ("session", "rows"):
        for lot, v in b[rule].items():
            assert np.allclose(a["rules"][rule][lot]["test"], v["test"])
            assert np.allclose(a["rules"][rule][lot]["train"], v["train"])


def test_tagged_stream_differs_and_halves_average(dev):
    enc, strata = dev
    a = amended_world(enc, 7, 4, [0.0, 0.4], strata, pure=(PURE["gemini-2.5-pro"],))
    b = nested_world(enc, "sessions", 7, 4, [0.0, 0.4], strata)
    assert not np.allclose(a["rules"]["session"]["rho=0.0"]["test"], b["session"]["rho=0.0"]["test"])
    for rule in ("session", "rows"):
        for lot in ("rho=0.0", "rho=0.4"):
            mean = (np.array(a["halves"][rule]["a"][lot]) + np.array(a["halves"][rule]["b"][lot])) / 2
            assert np.allclose(mean, a["rules"][rule][lot]["test"])


def test_label_rule():
    assert label({"p2.5": -1.9, "p97.5": 1.9}) == "tie"
    assert label({"p2.5": -6.0, "p97.5": -2.1}) == "leakage inflates the gain"
    assert label({"p2.5": 2.1, "p97.5": 6.0}) == "leakage hides part of the gain"
    assert label({"p2.5": -3.0, "p97.5": 1.0}) == "inconclusive"


def test_contrast_uses_groups_only():
    lot = lambda xs: {"test": xs}
    rules = {"session": {"rho=0.0": lot([30, 40, 50, 60, 0]), "rho=0.4": lot([35, 40, 50, 60, 99])},
             "rows": {"rho=0.0": lot([30, 40, 50, 60, 0]), "rho=0.4": lot([31, 40, 50, 60, 99])}}
    assert contrast(rules) == pytest.approx(5 - 1)


def test_guard_needs_both_seals(tmp_path):
    (tmp_path / "results").mkdir()
    (tmp_path / "PROTOCOL.md").write_text("p\n")
    integrity.seal(str(tmp_path), ["PROTOCOL.md"])
    with pytest.raises(SystemExit, match="no seal"):
        run_amendment.guard(str(tmp_path), str(tmp_path / "results" / "amendment-1"))
    (tmp_path / "AMENDMENT-1.md").write_text("a\n")
    integrity.seal(str(tmp_path), ["AMENDMENT-1.md"], out="results/freeze-amendment-1.json", label="amendment-1")
    run_amendment.guard(str(tmp_path), str(tmp_path / "results" / "amendment-1"))
    (tmp_path / "AMENDMENT-1.md").write_text("edited\n")
    with pytest.raises(SystemExit, match="changed"):
        run_amendment.guard(str(tmp_path), str(tmp_path / "results" / "amendment-1"))
