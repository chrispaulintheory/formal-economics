"""Comprehensive pytest suite for Milestone 4 core infrastructure, structural filter,
anti-leakage guarantees, SPF timing guard, and synthetic worlds."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.benchmarks.models import forecast_benchmarks
from m4.compiler.catalog_models import CANDIDATE_MODELS, MODEL_BY_ID
from m4.compiler.structural import ModelSpec, compile_and_verify
from m4.data.prepare import (
    one_sided_adaptive_expectation,
    one_sided_hamilton_gap,
    one_sided_rolling_median_gap,
    one_sided_seasonal_adjust_cpi,
)
from m4.estimation.structural_model import fit_structural_model, forecast_structural_model
from m4.synthetic.worlds import _build_synthetic_panel, evaluate_world_dataframe


DATA_DIR = M4 / "data" / "processed"


def test_all_24_models_pass_structural_verification_us():
    assert len(CANDIDATE_MODELS) == 24
    for spec in CANDIDATE_MODELS:
        cm = compile_and_verify(spec, "US")
        assert cm.verification.passed, f"{spec.id} failed verification: {cm.verification.errors}"
        assert cm.verification.accounting_ok
        assert cm.verification.dimensional_ok
        assert cm.verification.closure_ok
        assert cm.verification.z3_params_sat
        assert cm.verification.denominator_safe
        assert cm.verification.no_contradictions


def test_euro_area_monetary_union_institutional_warning():
    """M7_FISCAL_VALUATION_FTPL must trigger an explicit institutional scope caveat on Euro Area."""
    cm_ea = compile_and_verify(MODEL_BY_ID["S06_Fiscal_Valuation_FTPL"], "EA")
    assert cm_ea.verification.passed
    assert len(cm_ea.verification.institutional_warnings) >= 1
    assert "monetary_union" in cm_ea.verification.institutional_warnings[0]

    cm_us = compile_and_verify(MODEL_BY_ID["S06_Fiscal_Valuation_FTPL"], "US")
    assert len(cm_us.verification.institutional_warnings) == 0


def test_structural_filter_rejects_five_defect_classes():
    """Mandatory negative regression tests (including Milestone 3 defects)."""
    # 1. Dropped accounting debt law of motion
    s1 = ModelSpec("BAD_NO_DEBT_LAW", "bad", "single_mechanism", ("M1_DEMAND_SLACK",), "bad", drop_accounting_debt_law=True)
    r1 = compile_and_verify(s1, "US").verification
    assert not r1.passed and not r1.accounting_ok

    # 2. Milestone 3 finite-horizon boundary double-counting artifact
    s2 = ModelSpec("BAD_DOUBLE_BOUNDARY", "bad", "single_mechanism", ("M1_DEMAND_SLACK",), "bad", double_count_terminal_boundary=True)
    r2 = compile_and_verify(s2, "US").verification
    assert not r2.passed and not r2.closure_ok

    # 3. Dimensional mismatch (adding % GDP stock directly to %/yr inflation flow)
    s3 = ModelSpec("BAD_DIM", "bad", "single_mechanism", ("M1_DEMAND_SLACK",), "bad", inject_dimensional_mismatch=True)
    r3 = compile_and_verify(s3, "US").verification
    assert not r3.passed and not r3.dimensional_ok

    # 4. Contradictory parameter assumptions caught by Z3 SMT
    s4 = ModelSpec("BAD_CONTRA", "bad", "single_mechanism", ("M1_DEMAND_SLACK",), "bad", inject_contradictory_bounds=True)
    r4 = compile_and_verify(s4, "US").verification
    assert not r4.passed and not r4.z3_params_sat

    # 5. Milestone 3 denominator-clearing soundness guard: Z3 catches unguarded 1/slack_l (can vanish at 0)
    s5 = ModelSpec("BAD_DENOM", "bad", "single_mechanism", ("M1_DEMAND_SLACK",), "bad", inject_unguarded_zero_denom=True)
    r5 = compile_and_verify(s5, "US").verification
    assert not r5.passed and not r5.denominator_safe


def test_strict_no_future_leakage_in_causal_filters_and_forecasts():
    """Mutating data after 2016Q4 must leave every causal feature, parameter estimate, and
    unconditional forecast at origin 2016Q4 bit-for-bit identical."""
    us = pd.read_csv(DATA_DIR / "US_rich_quarterly.csv", index_col=0)
    cut = "2016Q4"

    # 1. Causal filters invariance
    unrate_orig = us["unrate"].copy()
    unrate_corrupt = us["unrate"].copy()
    unrate_corrupt.loc["2017Q1":] = 99.0

    g1 = one_sided_rolling_median_gap(unrate_orig).loc[:cut]
    g2 = one_sided_rolling_median_gap(unrate_corrupt).loc[:cut]
    np.testing.assert_allclose(g1.values, g2.values, rtol=0, atol=0)

    gdp_orig = us["real_gdp"].copy()
    gdp_corrupt = us["real_gdp"].copy()
    gdp_corrupt.loc["2017Q1":] = 1.0
    h1 = one_sided_hamilton_gap(gdp_orig).loc[:cut].dropna()
    h2 = one_sided_hamilton_gap(gdp_corrupt).loc[:cut].dropna()
    np.testing.assert_allclose(h1.values, h2.values, rtol=0, atol=0)

    pi_orig = us["pi_cpi"].copy()
    pi_corrupt = us["pi_cpi"].copy()
    pi_corrupt.loc["2017Q1":] = 50.0
    e1 = one_sided_adaptive_expectation(pi_orig).loc[:cut]
    e2 = one_sided_adaptive_expectation(pi_corrupt).loc[:cut]
    np.testing.assert_allclose(e1.values, e2.values, rtol=0, atol=0)

    cpi_orig = us["cpi_nsa"].copy()
    cpi_corrupt = us["cpi_nsa"].copy()
    cpi_corrupt.loc["2017Q1":] = 9999.0
    s1 = one_sided_seasonal_adjust_cpi(cpi_orig).loc[:cut].dropna()
    s2 = one_sided_seasonal_adjust_cpi(cpi_corrupt).loc[:cut].dropna()
    np.testing.assert_allclose(s1.values, s2.values, rtol=0, atol=0)

    # 2. Structural fit & unconditional forecast invariance
    spec = MODEL_BY_ID["H08_Full_Composite_8Mech"]
    sub = us.loc[:cut]
    f1 = fit_structural_model(spec, sub, country_code="US")
    fc1 = forecast_structural_model(f1, sub, horizons=(1, 4, 8), mode="unconditional", n_sim=60, seed=123)
    us_mut = us.copy()
    us_mut.loc["2017Q1":, ["pi_cpi", "pi_oil", "u_gap", "primary_surplus_gdp"]] = 77.0
    sub_mut = us_mut.loc[:cut]
    f2 = fit_structural_model(spec, sub_mut, country_code="US")
    fc2 = forecast_structural_model(f2, sub_mut, horizons=(1, 4, 8), mode="unconditional", n_sim=60, seed=123)
    for h in (1, 4, 8):
        assert fc1["horizons"][h]["point_cum"] == fc2["horizons"][h]["point_cum"]


def test_spf_timing_alignment_guard():
    """Milestone 3 regression requirement: misaligned SPF vintage MUST raise AssertionError."""
    us = pd.read_csv(DATA_DIR / "US_rich_quarterly.csv", index_col=0).loc[:"2019Q4"]
    spf = pd.read_csv(DATA_DIR / "US_spf_benchmarks.csv", index_col=0)

    # Valid alignment at 2019Q4 -> survey 2020Q1
    b_ok = forecast_benchmarks(us, horizons=(1, 4), spf_df=spf, origin_quarter="2019Q4")
    assert "B07_SPF_Vintage_Matched" in b_ok
    assert b_ok["B07_SPF_Vintage_Matched"]["spf_survey_quarter"] == "2020Q1"

    # Corrupt survey_quarter to stale 2019Q4 (simulating Milestone 3's SPF 2022Q1 bug!) -> MUST raise!
    spf_bad = spf.copy()
    spf_bad.loc["2019Q4", "spf_survey_quarter"] = "2019Q4"
    with pytest.raises(AssertionError, match="SPF TIMING MISMATCH GUARD"):
        forecast_benchmarks(us, horizons=(1, 4), spf_df=spf_bad, origin_quarter="2019Q4")


def test_synthetic_worlds_recovery_equivalence_and_misspecification():
    """Verify all 5 core synthetic worlds behave accurately on independent held-out seed 77."""
    # World A: Demand driven -> recovers DEMAND (M1 or M1+M2)
    df_a, _ = _build_synthetic_panel("demand_driven", seed=77)
    ev_a = evaluate_world_dataframe(df_a, "test_A", forecast_mode="conditional")
    assert ev_a["identification_status"] == "MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD"
    assert ev_a["top_family"] == "DEMAND"

    # World B: Supply driven -> recovers SUPPLY (M3)
    df_b, _ = _build_synthetic_panel("supply_driven", seed=77)
    ev_b = evaluate_world_dataframe(df_b, "test_B", forecast_mode="conditional")
    assert ev_b["identification_status"] == "MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD"
    assert ev_b["top_family"] == "SUPPLY"

    # World C: Expectations driven -> recovers EXPECTATIONS (M5)
    df_c, _ = _build_synthetic_panel("expectations_driven", seed=77)
    ev_c = evaluate_world_dataframe(df_c, "test_C", forecast_mode="unconditional")
    assert ev_c["identification_status"] == "MECHANISM_RECOVERED_IN_SYNTHETIC_WORLD"
    assert ev_c["top_family"] == "EXPECTATIONS"

    # World D: Confounded observational equivalence -> MUST flag OBSERVATIONALLY_EQUIVALENT
    df_d, _ = _build_synthetic_panel("confounding_obs_equivalence", seed=77)
    ev_d = evaluate_world_dataframe(df_d, "test_D", forecast_mode="conditional")
    assert ev_d["identification_status"] == "OBSERVATIONALLY_EQUIVALENT", ev_d["decision_reason"]

    # World E: Missing mechanism -> MUST flag MODEL_INADEQUATE_MISSING_MECHANISM
    df_e, _ = _build_synthetic_panel("misspecification_missing_mech", seed=77)
    ev_e = evaluate_world_dataframe(df_e, "test_E", forecast_mode="conditional")
    assert ev_e["identification_status"] == "MODEL_INADEQUATE_MISSING_MECHANISM", ev_e["decision_reason"]
