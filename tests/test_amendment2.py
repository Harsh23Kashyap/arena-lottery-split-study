import numpy as np
import pytest

import run_amendment2
from analyze_amendment2 import label
from maxlot.amendment2 import distinct_test_votes, matched_sessions, matched_votes
from maxlot.experiment import load_cohort
from maxlot.protocols import inner_rows, session_strata, world_sessions
from prt import integrity


@pytest.fixture(scope="module")
def world():
    enc, _ = load_cohort("dev")
    strata = session_strata(enc)
    mult = world_sessions(enc, np.random.default_rng(11), strata)
    return enc, strata, mult, np.bincount(enc["session"], minlength=enc["n_sessions"])


def test_world_matches_primary_draw(world):
    enc, strata, mult, _ = world
    again = world_sessions(enc, np.random.default_rng(11), strata)
    assert np.array_equal(mult, again)


def test_vote_arm_matches_target_and_keeps_copies_together(world):
    enc, strata, mult, _ = world
    _, te_r = inner_rows(enc, mult, np.random.default_rng(1))
    target = distinct_test_votes(enc, te_r)
    tr, te = matched_votes(enc, mult, np.random.default_rng(2), target)
    assert np.array_equal(distinct_test_votes(enc, te), target)
    assert not ((tr > 0) & (te > 0)).any()
    assert np.allclose(tr + te, mult)


def test_session_arm_no_session_crosses_and_near_target(world):
    enc, strata, mult, sess_rows = world
    _, te_r = inner_rows(enc, mult, np.random.default_rng(1))
    target = distinct_test_votes(enc, te_r)
    tr, te = matched_sessions(enc, mult, np.random.default_rng(3), strata, target, sess_rows)
    s_tr = set(np.unique(enc["session"][tr > 0])); s_te = set(np.unique(enc["session"][te > 0]))
    assert not s_tr & s_te
    assert np.allclose(tr + te, mult)
    assert np.abs(distinct_test_votes(enc, te) - target).max() <= 5


def test_row_arm_leaks_copies(world):
    enc, _, mult, _ = world
    tr, te = inner_rows(enc, mult, np.random.default_rng(1))
    assert ((tr > 0) & (te > 0)).any()


def test_label_rule():
    assert label({"p2.5": -1.9, "p97.5": 1.9}) == "tie"
    assert label({"p2.5": -6.0, "p97.5": -2.1}) == "leakage inflates the gain"
    assert label({"p2.5": 2.1, "p97.5": 6.0}) == "leakage hides part of the gain"
    assert label({"p2.5": -3.0, "p97.5": 1.0}) == "inconclusive"


def test_guard_needs_three_seals_and_refuses_overwrite(tmp_path):
    (tmp_path / "results").mkdir()
    out = str(tmp_path / "results" / "amendment-2")
    for name, seal in (("PROTOCOL.md", "results/freeze.json"), ("AMENDMENT-1.md", "results/freeze-amendment-1.json")):
        (tmp_path / name).write_text("x\n")
        integrity.seal(str(tmp_path), [name], out=seal)
    with pytest.raises(SystemExit, match="no seal"):
        run_amendment2.guard(False, str(tmp_path), out)
    (tmp_path / "AMENDMENT-2.md").write_text("a\n")
    integrity.seal(str(tmp_path), ["AMENDMENT-2.md"], out="results/freeze-amendment-2.json")
    run_amendment2.guard(False, str(tmp_path), out)
    with pytest.raises(SystemExit, match="does not exist"):
        run_amendment2.guard(True, str(tmp_path), out)
    (tmp_path / "results" / "amendment-2").mkdir()
    with pytest.raises(SystemExit, match="already exists"):
        run_amendment2.guard(False, str(tmp_path), out)
    run_amendment2.guard(True, str(tmp_path), out)
    (tmp_path / "AMENDMENT-2.md").write_text("edited\n")
    with pytest.raises(SystemExit, match="changed"):
        run_amendment2.guard(True, str(tmp_path), out)
