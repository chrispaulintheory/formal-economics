"""End-to-end integration tests for Milestone 5: The Economic Identification Engine.

Verifies:
  1. Observational-vs-interventional resolution on paired Fiscal & Monetary worlds (§10)
  2. Non-inheritance invariant: Layer D predictive support does NOT upgrade Layer E/F under confounding
  3. Null white-noise specificity (no false missing-mechanism, no false causal ID)
  4. Measurement-failure separation (Family G -> MEASUREMENT_INADEQUATE)
  5. Observational equivalence detection (Family B -> OBSERVATIONALLY_EQUIVALENT)
  6. Repaired discovery procedure power (detects k=1.0 injected interaction!)
  7. Immutable prospective register 0210958 integrity & scoring self-test (§18)
  8. Repaired empirical US panel (FYGFDPUN public debt, separated transfers, zero leakage)
  9. Real-world energy-shock LP-IV case study artifacts & negative control
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
M4_DIR = ROOT / "research" / "milestone-4"
M5_DIR = ROOT / "research" / "milestone-5"
sys.path.insert(0, str(M5_DIR / "src"))

from m5.discovery.power_discovery import run_synthetic_discovery_power_study
from m5.engine import run_identification_engine
from m5.ontology import IdentificationVerdict
from m5.prospective.scorer import score_register_against_vintage, verify_immutable_register
from m5.synthetic.economies import generate_synthetic_world


def test_paired_fiscal_observational_vs_interventional_resolution():
    # Phase 1: Observational only -> BOTH A4 (causal) and C2 (confounded) get Layer D support,
    # AND BOTH refuse causal ID in Layer E/F!
    w_a4_obs = generate_synthetic_world("A4_fiscal_direct_causal", seed=3001, T=160, include_intervention=False)
    w_c2_obs = generate_synthetic_world("C2_confounded_fiscal_proxy", seed=3001, T=160, include_intervention=False)
    r_a4_obs = run_identification_engine(w_a4_obs.df, channels=w_a4_obs.channels, design_regime="observational_only")
    r_c2_obs = run_identification_engine(w_c2_obs.df, channels=w_c2_obs.channels, design_regime="observational_only")

    assert r_a4_obs["layer_verdicts"]["D_Prediction"] == "PREDICTIVE_RELATIONSHIP_SUPPORTED"
    assert r_c2_obs["layer_verdicts"]["D_Prediction"] == "PREDICTIVE_RELATIONSHIP_SUPPORTED"
    assert r_a4_obs["overall_discrimination_verdict"] == "CAUSAL_EFFECT_NOT_IDENTIFIED"
    assert r_c2_obs["overall_discrimination_verdict"] == "CAUSAL_EFFECT_NOT_IDENTIFIED"

    # Phase 2: Controlled intervention do(fiscal) -> A4 IDENTIFIED (+0.65), C2 REFUTED (~0.0)!
    w_a4_int = generate_synthetic_world("A4_fiscal_direct_causal", seed=3001, T=160, include_intervention=True, T_intervention=80)
    w_c2_int = generate_synthetic_world("C2_confounded_fiscal_proxy", seed=3001, T=160, include_intervention=True, T_intervention=80)
    r_a4_int = run_identification_engine(
        w_a4_int.df, channels=w_a4_int.channels, design_regime="controlled_intervention", env_col="env", intervened_family="FISCAL"
    )
    r_c2_int = run_identification_engine(
        w_c2_int.df, channels=w_c2_int.channels, design_regime="controlled_intervention", env_col="env", intervened_family="FISCAL"
    )
    assert r_a4_int["overall_discrimination_verdict"] == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS"
    assert r_a4_int["selected_family"] == "FISCAL"
    assert 0.45 <= r_a4_int["layers"]["E_CausalIdentification"]["uncertainty"]["beta_int"] <= 0.85
    assert r_c2_int["overall_discrimination_verdict"] == "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS"


def test_null_equivalence_and_measurement_failure_discrimination():
    # White-noise null -> NOT missing mechanism, NOT causal ID
    w_null = generate_synthetic_world("F1_white_noise_null", seed=3002, T=160)
    r_null = run_identification_engine(w_null.df, channels=w_null.channels, design_regime="observational_only")
    assert r_null["overall_discrimination_verdict"] == IdentificationVerdict.PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED.value

    # Observational equivalence -> OBSERVATIONALLY_EQUIVALENT
    w_eq = generate_synthetic_world("B1_demand_fiscal_collinear", seed=3002, T=160)
    r_eq = run_identification_engine(w_eq.df, channels=w_eq.channels, design_regime="observational_only")
    assert r_eq["overall_discrimination_verdict"] == IdentificationVerdict.OBSERVATIONALLY_EQUIVALENT.value

    # Measurement failure -> MEASUREMENT_INADEQUATE
    w_meas = generate_synthetic_world("G1_noisy_demand_proxy", seed=3002, T=160)
    r_meas = run_identification_engine(w_meas.df, channels=w_meas.channels, design_regime="observational_only")
    assert r_meas["overall_discrimination_verdict"] == IdentificationVerdict.MEASUREMENT_INADEQUATE.value


def test_discovery_power_beats_milestone_4_zero_power():
    # Fast 6-seed sanity check verifying real detection at k=1.0 and clean null at k=0.0
    res = run_synthetic_discovery_power_study(n_seeds=6, T=120, effect_multiples_k=(0.0, 1.0))
    rows_def = {r["k_sigma"]: r for r in res["by_target"]["deficit_x_tight_capacity"]}
    assert rows_def[1.0]["true_discovery_power"] >= 0.65
    assert rows_def[0.0]["false_discovery_any_rate"] <= 0.20


def test_prospective_register_0210958_byte_identical_and_scorable():
    ver = verify_immutable_register(ROOT)
    assert ver["integrity_ok"] is True
    assert ver["sha256"].startswith("f5913c51b958729f")
    reg = ver["register"]
    fake = pd.Series(2.5, index=pd.period_range("2026Q3", "2028Q4", freq="Q"))
    out = score_register_against_vintage(
        reg, {e: fake for e in ("US", "GBR", "EA", "CAN", "AUS", "JPN")},
        vintage_label="pytest_synthetic", vintage_type="synthetic_self_test", release_date="2029-01-15",
    )
    assert out["n_scored"] == 84
    assert out["n_pending_or_unavailable"] == 0


def test_real_world_case_study_and_repaired_panel_artifacts():
    rep_path = M5_DIR / "results" / "empirical_repairs_results.json"
    cs_path = M5_DIR / "results" / "real_world_oil_case_study.json"
    assert rep_path.exists() and cs_path.exists()
    rep = json.loads(rep_path.read_text())
    cs = json.loads(cs_path.read_text())

    # Debt held by public removed >20% GDP intragovernmental wedge
    assert rep["us_panel_audit"]["debt_public_vs_gross_wedge_mean_pct_gdp"] > 20.0
    # Real-world LP-IV: obs_only NOT identified, lp_iv identified under assumptions, F >= 10, Headline h=1 significant
    assert cs["certificates"]["observational_only"]["identified_under_stated_assumptions"] is False
    assert cs["certificates"]["lp_iv_external_supply"]["identified_under_stated_assumptions"] is True
    h1 = cs["irfs_per_10pct_oil_shock"]["headline_cpi_pct"][1]
    assert h1["first_stage_f"] >= 10.0
    assert h1["lp_iv_effect"] > 0.20 and h1["lp_iv_p"] < 0.01


def test_blind_cli_smoke_on_temp_csv(tmp_path: Path):
    w = generate_synthetic_world("C2_confounded_fiscal_proxy", seed=3005, T=140)
    csv_p = tmp_path / "blind_test.csv"
    out_p = tmp_path / "blind_verdict.json"
    w.df.to_csv(csv_p)
    cmd = [
        sys.executable,
        str(M5_DIR / "scripts" / "run_blind_interface.py"),
        "--data", str(csv_p),
        "--label", "pytest_blind_c2",
        "--design", "observational_only",
        "--out", str(out_p),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert out_p.exists()
    d = json.loads(out_p.read_text())
    assert d["overall_discrimination_verdict"] == "CAUSAL_EFFECT_NOT_IDENTIFIED"
    assert d["layer_verdicts"]["D_Prediction"] == "PREDICTIVE_RELATIONSHIP_SUPPORTED"
