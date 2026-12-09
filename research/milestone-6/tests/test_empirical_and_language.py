"""Integration and artifact-verification tests for Milestone 6 §§15–22:
  - Känzig (2021 AER) Proxy-SVAR(12) reproduction & LP-IV audit
  - Oil-market BOED experiment designer ranking
  - Economic language disambiguation (8 distinct readings of 'Rising oil prices caused inflation')
  - Deferred fiscal experiment-design exercise (refuses to fabricate a feasible design)
  - Immutable Milestone 4 prospective forecast register 0210958 preservation (§22)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
M5_SRC = ROOT / "research" / "milestone-5" / "src"
M6_DIR = ROOT / "research" / "milestone-6"
sys.path.insert(0, str(M6_DIR / "src"))
sys.path.insert(0, str(M5_SRC))

from m5.prospective.scorer import verify_immutable_register
from m6.empirical.fiscal_design_exercise import run_fiscal_experiment_design_exercise
from m6.language import build_oil_inflation_disambiguation


def test_oil_study_artifacts_and_kaenzig_reproduction():
    oil_path = M6_DIR / "results" / "m6_oil_discrimination_results.json"
    assert oil_path.exists()
    d = json.loads(oil_path.read_text(encoding="utf-8"))

    # Proxy-SVAR(12) AER 2021 baseline reproduces Känzig (2021): CPI rises AND US IP contracts!
    svar = d["proxy_svar_kaenzig_reproduction"]["aer2021_baseline_1975M01_2017M12"]
    assert svar["first_stage_f_reduced_form_oil"] >= 10.0
    cpi_h12 = [r for r in svar["irfs_per_10pct_real_oil"]["cpi"] if r["horizon_m"] == 12][0]
    ip_h12 = [r for r in svar["irfs_per_10pct_real_oil"]["ip"] if r["horizon_m"] == 12][0]
    assert cpi_h12["effect_per_10pct_real_oil"] > 0.25 and cpi_h12["ci95_excludes_zero"] is True
    assert ip_h12["effect_per_10pct_real_oil"] < -0.25 and ip_h12["ci95_excludes_zero"] is True

    # Identification audit preserves untestable exclusion & no-demand-info-effect boundaries
    aud_assumps = {a["assumption_id"]: a["status"] for a in d["identification_audit"]["audited_assumptions"]}
    assert aud_assumps["A_KAENZIG_EXCLUSION"] == "UNTESTABLE_WITH_AVAILABLE_EVIDENCE"
    assert aud_assumps["A_KAENZIG_NO_DEMAND_INFO_EFFECT"] == "UNTESTABLE_WITH_AVAILABLE_EVIDENCE"

    # BOED oil ranking puts joint HF+activity+inventories #1 and more-(p_oil,cpi)-only LAST!
    evals = d["experiment_designer_oil_application"]["evaluated_experiments"]
    assert evals[0]["experiment"]["experiment_id"] == "OIL_EXP_6_JOINT_HF_ACTIVITY_INVENTORIES"
    assert evals[-1]["experiment"]["experiment_id"] == "OIL_EXP_1_MORE_PRICE_CPI"


def test_language_disambiguation_and_fiscal_design_exercise():
    lang = build_oil_inflation_disambiguation()
    assert lang["n_distinct_formal_claims"] == 8
    assert lang["n_interchangeable_pairs"] == 0
    assert "ACCOUNTING_AND_MEASUREMENT_ONLY" in lang["by_epistemic_requirement"]
    assert "CAUSAL_IDENTIFICATION_REQUIRED" in lang["by_epistemic_requirement"]

    fisc = run_fiscal_experiment_design_exercise()
    assert fisc["recommendation_status"] == "HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT"
    assert fisc["recommended_experiment_id"] is None
    assert fisc["most_informative_hypothetical_id"] == "FISC_EXP_3_HYPOTHETICAL_INDEP_UNBACKED_MATURITY_X_SECTORAL"


def test_prospective_register_0210958_preserved_byte_identical():
    ver = verify_immutable_register(ROOT)
    assert ver["integrity_ok"] is True
    assert ver["sha256"].startswith("f5913c51b958729f")
