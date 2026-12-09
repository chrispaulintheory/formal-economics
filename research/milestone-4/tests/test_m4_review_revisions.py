"""Regression tests verifying Milestone 4 post-review revisions (relabel, do not retune).

Checks:
  1. Multiple-testing corrections (Holm & BH) confirm 0/567 distinct (and 0/583 all-stored) US DM tests
     survive at < 0.10, and 0/8 survive in the 8-test LOMO 4Q unconditional family.
  2. Immutable historical artifacts remain byte-for-byte intact:
       - results/prospective_forecasts.json matches commit 0210958 SHA-256 (f5913c51b958729f...)
       - src/m4/synthetic/worlds.py was NOT retuned against the review's 104 blind worlds.
  3. Revised evidence_register.json withdraws cross-country conditional fiscal evidence,
     flags M2/M6/M8 as INERT_NOT_TESTED, and flags M7 as placebo-robust / not mechanism-specific.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

M4 = Path(__file__).resolve().parent.parent
ROOT = M4.parent.parent


def test_multiple_testing_zero_surviving():
    mt = json.loads((M4 / "results" / "multiple_testing_summary.json").read_text())
    f_all = mt["full_us_family_all_stored"]
    f_dist = mt["full_us_family_distinct"]
    assert f_all["m_tests"] == 583
    assert f_all["holm_lt_0.10"] == 0
    assert f_all["bh_lt_0.10"] == 0
    assert f_dist["m_tests"] == 567
    assert f_dist["holm_lt_0.10"] == 0
    assert f_dist["bh_lt_0.10"] == 0
    assert mt["subfamily_lomo_uncond_h4"]["holm_lt_0.10"] == 0
    assert mt["subfamily_lomo_uncond_h4"]["bh_lt_0.10"] == 0


def test_prospective_register_immutable_sha256():
    p = M4 / "results" / "prospective_forecasts.json"
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha.startswith("f5913c51b958729f"), f"Prospective register modified! SHA={sha}"


def test_no_retuning_of_synthetic_worlds_or_frozen_protocol():
    """Verify worlds.py, structural_model.py, EXPERIMENTAL_PROTOCOL.md, and configs/* match b350886."""
    frozen_paths = [
        "research/milestone-4/EXPERIMENTAL_PROTOCOL.md",
        "research/milestone-4/configs/protocol_frozen.yaml",
        "research/milestone-4/configs/models_frozen.yaml",
        "research/milestone-4/configs/mechanisms_frozen.yaml",
        "research/milestone-4/src/m4/synthetic/worlds.py",
        "research/milestone-4/src/m4/estimation/structural_model.py",
        "research/milestone-4/src/m4/compiler/structural.py",
    ]
    for rel in frozen_paths:
        diff = subprocess.check_output(["git", "diff", "b350886", "--", rel], cwd=str(ROOT)).decode()
        assert diff == "", f"Frozen file modified (violates relabel-not-retune rule): {rel}"


def test_evidence_register_post_review_relabeling():
    ev = json.loads((M4 / "results" / "evidence_register.json").read_text())
    assert ev["revision_status"] == "POST_M4_REVIEW_RELABELED_NOT_RETUNED"
    assert "WITHDRAWN" in ev["cross_country_conditional_status"]
    by_id = {m["mechanism_id"]: m for m in ev["mechanisms"]}

    for inert_m in ("M2_CAPACITY_NONLINEAR", "M6_FISCAL_TRANSFER_DEMAND", "M8_MONETARY_CREDIT"):
        assert "INERT_NOT_TESTED" in by_id[inert_m]["categories"]["predictively_useful_unconditional_us"]

    m7 = by_id["M7_FISCAL_VALUATION_FTPL"]
    assert "placebo" in m7["post_review_caveat"].lower()
    assert "WITHDRAWN" in m7["quantitative_evidence_us_2020_2025"]["panel6_cond_4q_rmse"]
