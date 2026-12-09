"""Unit and regression tests for Milestone 6 §§6–7:
  - Assumption-testing engine (Hansen J, regime IV stability, compliance/selection,
    Anderson-Rubin sets, Conley-Hansen-Rossi bounds, Cinelli-Hazlett, negative controls)
  - Corrected causal verdicts (TOST equivalence, small true effect -> INSUFFICIENT_PRECISION,
    statistically significant yet negligible, specified effect contradicted, untestable boundary)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

M6_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M6_SRC))

from m6.assumptions import EpistemicStatus
from m6.audit import audit_design_assumptions
from m6.formal import CausalGraphSpec, build_identification_certificate
from m6.verdicts import CausalVerdict, evaluate_causal_verdict, tost_equivalence_test


def test_tost_distinguishes_negligible_vs_uncertain_vs_significant_negligible():
    # Tight CI inside [-0.15, +0.15] -> negligible supported
    t_neg = tost_equivalence_test(beta=0.01, se=0.03, sesoi=0.15)
    assert t_neg["practically_negligible_supported"] is True

    # Wide CI around small true effect (E07-like: beta=0.13, se=0.09, sesoi=0.15) -> NOT negligible!
    t_unc = tost_equivalence_test(beta=0.13, se=0.09, sesoi=0.15)
    assert t_unc["practically_negligible_supported"] is False

    # Statistically significant (beta=0.03, se=0.005 -> z=6) yet strictly inside [-0.10, +0.10] -> negligible!
    t_sig_neg = tost_equivalence_test(beta=0.03, se=0.005, sesoi=0.10)
    assert t_sig_neg["practically_negligible_supported"] is True


def test_clean_iv_nonzero_and_small_effect_insufficient_precision():
    rng = np.random.default_rng(101)
    n = 220
    z = rng.normal(size=n)
    u = rng.normal(size=n)
    x = 0.9 * z + 0.7 * u + rng.normal(scale=0.5, size=n)
    y_big = 0.55 * x + 0.8 * u + rng.normal(scale=0.5, size=n)
    y_small = 0.08 * x + 0.8 * u + rng.normal(scale=0.9, size=n)
    df = pd.DataFrame({"z": z, "x": x, "y_big": y_big, "y_small": y_small})

    g_big = CausalGraphSpec("IV_big", "x", "y_big", ["z", "x", "y_big"], ["U"], [("z", "x"), ("U", "x"), ("U", "y_big"), ("x", "y_big")])
    cert_big = build_identification_certificate("C_BIG", "x->y_big", g_big, "instrumental_variable", ["z"], dataset=df, lag_x=0)
    aud_big = audit_design_assumptions(df, "y_big", "x", "instrumental_variable", g_big, instrument_cols=["z"], lag_x=0)
    v_big = evaluate_causal_verdict(cert_big, aud_big, sesoi_std=0.10)
    assert v_big.primary_verdict == CausalVerdict.NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS
    assert CausalVerdict.IDENTIFICATION_ASSUMPTION_UNVERIFIED in v_big.secondary_tags
    assert v_big.ar_bounded is True
    assert v_big.sensitivity_bounds["conley_hansen_rossi"]["breakdown_gamma_std"] > 0.15

    # Small true effect (E07/IR3 style) with noisy Y -> INSUFFICIENT_PRECISION (never falsely called negligible/zero!)
    g_sm = CausalGraphSpec("IV_sm", "x", "y_small", ["z", "x", "y_small"], ["U"], [("z", "x"), ("U", "x"), ("U", "y_small"), ("x", "y_small")])
    cert_sm = build_identification_certificate("C_SM", "x->y_small", g_sm, "instrumental_variable", ["z"], dataset=df, lag_x=0)
    aud_sm = audit_design_assumptions(df, "y_small", "x", "instrumental_variable", g_sm, instrument_cols=["z"], lag_x=0)
    v_sm = evaluate_causal_verdict(cert_sm, aud_sm, sesoi_std=0.10)
    assert v_sm.primary_verdict == CausalVerdict.INSUFFICIENT_PRECISION

    # If we test a large specified hypothesis beta_spec = 0.80 against y_small -> SPECIFIED_EFFECT_SIZE_CONTRADICTED!
    v_spec = evaluate_causal_verdict(cert_sm, aud_sm, sesoi_std=0.10, specified_effect_size=0.80)
    assert v_spec.primary_verdict == CausalVerdict.SPECIFIED_EFFECT_SIZE_CONTRADICTED


def test_true_zero_precise_iv_passes_tost_negligible():
    rng = np.random.default_rng(202)
    n = 400
    z = rng.normal(size=n)
    u = rng.normal(size=n)
    x = 1.2 * z + 0.5 * u + rng.normal(scale=0.3, size=n)
    y = 0.0 * x + 0.6 * u + rng.normal(scale=0.3, size=n)
    df = pd.DataFrame({"z": z, "x": x, "y": y})

    g = CausalGraphSpec("IV_zero", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")])
    cert = build_identification_certificate("C_Z", "x->y", g, "instrumental_variable", ["z"], dataset=df, lag_x=0)
    aud = audit_design_assumptions(df, "y", "x", "instrumental_variable", g, instrument_cols=["z"], lag_x=0)
    v = evaluate_causal_verdict(cert, aud, sesoi_std=0.15)
    assert v.primary_verdict == CausalVerdict.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED
    assert v.tost["practically_negligible_supported"] is True


def test_overid_hansen_j_catches_invalid_second_instrument():
    rng = np.random.default_rng(303)
    n = 240
    z1 = rng.normal(size=n)
    z2 = rng.normal(size=n)
    u = rng.normal(size=n)
    x = 0.8 * z1 + 0.8 * z2 + 0.6 * u + rng.normal(scale=0.4, size=n)
    # z2 violates exclusion directly (z2 -> y with slope 0.7), while true x -> y is 0!
    y = 0.0 * x + 0.7 * z2 + 0.6 * u + rng.normal(scale=0.4, size=n)
    df = pd.DataFrame({"z1": z1, "z2": z2, "x": x, "y": y})

    g = CausalGraphSpec("IV_overid", "x", "y", ["z1", "z2", "x", "y"], ["U"], [("z1", "x"), ("z2", "x"), ("U", "x"), ("U", "y"), ("x", "y")])
    cert = build_identification_certificate("C_OV", "x->y", g, "instrumental_variable", ["z1", "z2"], dataset=df, lag_x=0)
    aud = audit_design_assumptions(df, "y", "x", "instrumental_variable", g, instrument_cols=["z1", "z2"], lag_x=0)
    assert aud.estimation["overidentification"]["passed"] is False
    assert aud.any_identification_assumption_contradicted is True
    v = evaluate_causal_verdict(cert, aud)
    assert v.primary_verdict == CausalVerdict.IDENTIFICATION_ASSUMPTION_CONTRADICTED


def test_cross_regime_iv_instability_catches_regime_violation():
    rng = np.random.default_rng(404)
    n = 240
    z = rng.normal(size=n)
    u = rng.normal(size=n)
    reg = np.array([0] * (n // 2) + [1] * (n - n // 2))
    x = 0.9 * z + 0.5 * u + rng.normal(scale=0.4, size=n)
    # In regime 1, z has a massive direct violation +0.8 * z -> y!
    y = 0.1 * x + 0.8 * z * reg + 0.5 * u + rng.normal(scale=0.4, size=n)
    df = pd.DataFrame({"z": z, "x": x, "y": y, "reg": reg})

    g = CausalGraphSpec("IV_reg", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")])
    cert = build_identification_certificate("C_REG", "x->y", g, "instrumental_variable", ["z"], dataset=df, lag_x=0)
    aud = audit_design_assumptions(df, "y", "x", "instrumental_variable", g, instrument_cols=["z"], regime_col="reg", lag_x=0)
    assert aud.estimation["cross_regime_stability"]["passed"] is False
    v = evaluate_causal_verdict(cert, aud)
    assert v.primary_verdict == CausalVerdict.IDENTIFICATION_ASSUMPTION_CONTRADICTED


def test_imperfect_compliance_and_selection_contradict_clean_intervention():
    rng = np.random.default_rng(505)
    n = 240
    env = np.array([0] * 120 + [1] * 120)
    u = rng.normal(size=n)
    assign = rng.normal(size=n) * env
    # Imperfect compliance + selective take-up driven by unobserved confounder u!
    x = np.where(env == 0, 0.9 * u + rng.normal(scale=0.4, size=n), 0.35 * assign + 0.85 * u + rng.normal(scale=0.3, size=n))
    y = 0.0 * x + 0.9 * u + rng.normal(scale=0.4, size=n)
    df = pd.DataFrame({"x": x, "y": y, "env": env, "assign": assign})

    g = CausalGraphSpec("INT_imp", "x", "y", ["x", "y"], ["U"], [("U", "x"), ("U", "y"), ("x", "y")])
    cert = build_identification_certificate("C_IMP", "x->y", g, "controlled_intervention", dataset=df)
    aud = audit_design_assumptions(df, "y", "x", "controlled_intervention", g, env_col="env", assignment_col="assign", lag_x=0)
    assert aud.estimation["compliance_diagnostic"]["imperfect_compliance"] is True
    assert aud.estimation["compliance_diagnostic"]["selective_takeup"] is True
    assert aud.any_identification_assumption_contradicted is True
    v = evaluate_causal_verdict(cert, aud)
    assert v.primary_verdict == CausalVerdict.IDENTIFICATION_ASSUMPTION_CONTRADICTED


def test_undetectably_invalid_single_iv_reports_unverified_boundary():
    """When Z -> Y exists in the true world but is omitted from the DAG and no second IV / negative control exists,
    the violation is logically undetectable from observational data; the engine MUST NOT claim verified exclusion."""
    rng = np.random.default_rng(606)
    n = 220
    z = rng.normal(size=n)
    u = rng.normal(size=n)
    x = 0.8 * z + 0.5 * u + rng.normal(scale=0.4, size=n)
    y = 0.0 * x + 0.45 * z + 0.5 * u + rng.normal(scale=0.4, size=n)
    df = pd.DataFrame({"z": z, "x": x, "y": y})

    g = CausalGraphSpec("IV_hidden_excl", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")])
    cert = build_identification_certificate("C_HID", "x->y", g, "instrumental_variable", ["z"], dataset=df, lag_x=0)
    aud = audit_design_assumptions(df, "y", "x", "instrumental_variable", g, instrument_cols=["z"], lag_x=0)
    excl_a = [a for a in aud.assumptions if a.assumption_id == "A_IV_EXCLUSION_EXOGENEITY"][0]
    assert excl_a.status == EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE
    assert len(aud.identification_boundaries) >= 1
    v = evaluate_causal_verdict(cert, aud)
    assert CausalVerdict.IDENTIFICATION_ASSUMPTION_UNVERIFIED in v.secondary_tags
    assert len(v.unverified_assumptions) >= 1
