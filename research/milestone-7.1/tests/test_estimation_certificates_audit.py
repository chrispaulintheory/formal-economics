"""Regression & Statistical Verification Tests for Timing, Estimation, Certificates & Auditing (Milestone 7 §§7–11)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from linearmodels.iv import IV2SLS

M7_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M7_SRC))

from m7.audit import run_epistemic_causal_audit
from m7.epistemology import (
    Assumption,
    AssumptionCategory,
    AssumptionDependencyGraph,
    AssumptionStatus,
    DiagnosticFailureCause,
    EpistemicNode,
    EpistemicNodeType,
    Evidence,
    EvidenceKind,
    VerdictStatus,
)
from m7.identification import (
    CausalGraphSpec,
    TimingSpec,
    VariableTimingEntry,
    VariableTimingRole,
    build_graph_dependent_certificate,
)


def test_t1_contemporaneous_backdoor_recovers_030_not_102_and_matches_statsmodels():
    """Directly reproduces Claude's T1 counterexample (iid & persistent rho=0.9 confounders)."""
    rng = np.random.default_rng(6060)
    for rho in (0.0, 0.9):
        betas = []
        covers = 0
        contra_count = 0
        reps = 40
        for _ in range(reps):
            n = 500
            w = np.zeros(n)
            e = rng.normal(size=n)
            for t in range(n):
                w[t] = (rho * w[t - 1] if t else 0.0) + e[t] * math.sqrt(1.0 - rho ** 2)
            x = 0.8 * w + rng.normal(scale=0.6, size=n)
            y = 0.30 * x + 0.9 * w + rng.normal(scale=0.6, size=n)
            df = pd.DataFrame({"w": w, "x": x, "y": y})
            g = CausalGraphSpec("T1", "x", "y", ["w", "x", "y"], [], [("w", "x"), ("w", "y"), ("x", "y")])
            res = run_epistemic_causal_audit(
                df, "y", "x", g, design_regime="observational_only", adjustment_set=["w"], sesoi_raw=0.10
            )
            betas.append(res["estimation"]["beta"])
            ci = res["estimation"]["ci95"]
            if ci[0] <= 0.30 <= ci[1]:
                covers += 1
            if res["verdict"]["verdict_status"] == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
                contra_count += 1

            # Independent cross-check against statsmodels OLS on first replication
            if len(betas) == 1:
                sm_fit = sm.OLS(df["y"], sm.add_constant(df[["x", "w"]])).fit(cov_type="HC3")
                assert abs(res["estimation"]["beta"] - float(sm_fit.params["x"])) < 1e-3

        assert abs(float(np.mean(betas)) - 0.30) < 0.025, f"Bias for rho={rho}: mean={np.mean(betas)}"
        assert 0.85 <= covers / reps <= 1.00, f"Coverage for rho={rho}: {covers / reps}"
        assert contra_count / reps <= 0.08, f"Excess false contradictions for rho={rho}: {contra_count / reps}"


def test_lagged_confounding_and_dynamic_treatment_effects():
    rng = np.random.default_rng(7071)
    n = 600
    w = rng.normal(size=n)
    x = np.zeros(n)
    y = np.zeros(n)
    for t in range(1, n):
        x[t] = 0.7 * w[t - 1] + rng.normal(scale=0.6)
        y[t] = 0.45 * x[t] + 0.8 * w[t - 1] + rng.normal(scale=0.5)
    df = pd.DataFrame({"t": np.arange(n), "w": w, "x": x, "y": y})
    g = CausalGraphSpec("LaggedConf", "x", "y", ["w", "x", "y"], [], [("w", "x"), ("w", "y"), ("x", "y")])
    ts = TimingSpec(
        treatment_lag=0,
        time_index_col="t",
        variables={"w": VariableTimingEntry("w", VariableTimingRole.LAGGED_CONTROL, lag_relative_to_treatment=1)},
    )
    res = run_epistemic_causal_audit(df, "y", "x", g, "observational_only", adjustment_set=["w"], timing_spec=ts, sesoi_raw=0.10)
    # Exact match against statsmodels OLS on (x_t, w_{t-1}) and 95% CI covers true 0.45
    sm_df = pd.DataFrame({"y": df["y"], "x": df["x"], "w_l1": df["w"].shift(1)}).dropna()
    sm_fit = sm.OLS(sm_df["y"], sm.add_constant(sm_df[["x", "w_l1"]])).fit(cov_type="HC3")
    assert abs(res["estimation"]["beta"] - float(sm_fit.params["x"])) < 1e-3
    assert res["estimation"]["ci95"][0] <= 0.45 <= res["estimation"]["ci95"][1]
    assert res["verdict"]["verdict_status"] == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value


def test_post_treatment_adjustment_and_unsupported_time_varying_confounder():
    rng = np.random.default_rng(7072)
    n = 300
    x = rng.normal(size=n)
    m = 0.8 * x + rng.normal(scale=0.4, size=n)
    y = 0.5 * m + rng.normal(scale=0.4, size=n)
    df = pd.DataFrame({"x": x, "m": m, "y": y})
    g = CausalGraphSpec("Mediator", "x", "y", ["x", "m", "y"], [], [("x", "m"), ("m", "y")])
    ts_bad = TimingSpec(variables={"m": VariableTimingEntry("m", VariableTimingRole.MEDIATOR)})
    res_med = run_epistemic_causal_audit(df, "y", "x", g, "observational_only", adjustment_set=["m"], timing_spec=ts_bad, sesoi_raw=0.10)
    assert res_med["verdict"]["verdict_status"] == VerdictStatus.CAUSAL_EFFECT_NOT_IDENTIFIED.value

    # Unsupported time-varying confounder affected by prior treatment
    g_tv = CausalGraphSpec("TVC", "x", "y", ["w", "x", "y"], [], [("w", "x"), ("w", "y"), ("x", "y")])
    ts_tv = TimingSpec(
        dynamic_treatment_regime=True,
        variables={"w": VariableTimingEntry("w", VariableTimingRole.TIME_VARYING_CONFOUNDER, affected_by_prior_treatment=True)},
    )
    res_tv = run_epistemic_causal_audit(df.rename(columns={"m": "w"}), "y", "x", g_tv, "observational_only", adjustment_set=["w"], timing_spec=ts_tv, sesoi_raw=0.10)
    assert res_tv["verdict"]["verdict_status"] == VerdictStatus.UNSUPPORTED_DESIGN_OR_ESTIMAND.value


def test_graph_dependent_symbolic_certificates_distinguish_valid_vs_invalid_graph_pairs():
    """Directly addresses Directive §8: graph modifications MUST change certificate & symbolic proof."""
    # Pair 1: Valid IV vs Direct Z->Y
    g_iv_ok = CausalGraphSpec("IV_OK", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
    g_iv_bad = CausalGraphSpec("IV_DIRECT", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("z", "y"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
    c_ok = build_graph_dependent_certificate("C1", "x->y", g_iv_ok, "instrumental_variable", proposed_instruments=["z"])
    c_bad = build_graph_dependent_certificate("C2", "x->y", g_iv_bad, "instrumental_variable", proposed_instruments=["z"])
    assert c_ok.conditional_identification is True
    assert c_ok.symbolic_algebraic_check["identifies_target_effect"] is True
    assert c_ok.symbolic_algebraic_check["per_instrument"]["z"]["bias_expr"] == "0"
    assert c_bad.conditional_identification is False
    assert c_bad.symbolic_algebraic_check["identifies_target_effect"] is False
    assert "b_z_to_y" in c_bad.symbolic_algebraic_check["per_instrument"]["z"]["bias_expr"]
    assert c_ok.graph_hash != c_bad.graph_hash
    assert c_ok.graph_reality_match == "ASSUMED_NOT_VERIFIED"

    # Pair 2: Valid Backdoor vs M-bias Collider
    g_bd_ok = CausalGraphSpec("BD_OK", "x", "y", ["w", "x", "y"], [], [("w", "x"), ("w", "y"), ("x", "y")])
    g_mbias = CausalGraphSpec("M_BIAS", "x", "y", ["w", "x", "y"], ["U1", "U2"], [("U1", "x"), ("U1", "w"), ("U2", "w"), ("U2", "y"), ("x", "y")])
    c_bd_ok = build_graph_dependent_certificate("C3", "x->y", g_bd_ok, "observational_only", proposed_adjustment_set=["w"])
    c_mbias = build_graph_dependent_certificate("C4", "x->y", g_mbias, "observational_only", proposed_adjustment_set=["w"])
    assert c_bd_ok.conditional_identification is True
    assert c_bd_ok.symbolic_algebraic_check["bias_expr"] == "0"
    assert c_mbias.conditional_identification is False
    assert c_mbias.symbolic_algebraic_check["identifies_target_effect"] is False
    assert c_mbias.symbolic_algebraic_check["bias_expr"] != "0"

    # Pair 3: Simultaneous feedback X <-> Y (unidentified by backdoor, IDENTIFIED by valid shifter Z->X!)
    g_fb = CausalGraphSpec("FB", "x", "y", ["z", "x", "y"], [], [("z", "x"), ("x", "y")], instruments=["z"], feedback_pairs=[("y", "x")])
    c_fb_bd = build_graph_dependent_certificate("C5", "x->y", g_fb, "observational_only")
    c_fb_iv = build_graph_dependent_certificate("C6", "x->y", g_fb, "instrumental_variable", proposed_instruments=["z"])
    assert c_fb_bd.conditional_identification is False
    assert c_fb_iv.conditional_identification is True
    assert c_fb_iv.symbolic_algebraic_check["identifies_target_effect"] is True


def test_t3_weak_iv_not_contradicted_and_exact_ar_coverage():
    """Directly reproduces Claude's T3: valid weak IV must get INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION, never CONTRADICTED."""
    rng = np.random.default_rng(7073)
    n = 400
    pi = math.sqrt(3.5 * 0.61 / n)
    contra = 0
    weak_prec = 0
    ar_covers = 0
    ar_total = 0
    reps = 30
    for _ in range(reps):
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        x = pi * z + 0.6 * u + rng.normal(scale=0.5, size=n)
        y = 0.8 * x + 0.6 * u + rng.normal(scale=0.5, size=n)
        df = pd.DataFrame({"z": z, "x": x, "y": y})
        g = CausalGraphSpec("WeakIV", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
        res = run_epistemic_causal_audit(df, "y", "x", g, "instrumental_variable", instrument_cols=["z"], sesoi_raw=0.10)
        vs = res["verdict"]["verdict_status"]
        if vs == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            contra += 1
        if vs == VerdictStatus.INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION.value:
            weak_prec += 1
        ar = res["estimation"]["ar_ci95"]
        if ar.get("ok"):
            ar_total += 1
            if not ar["bounded"]:
                ar_covers += 1  # unbounded set covers true beta (except disjoint missing interior)
            elif ar["ar_ci"] is not None and ar["ar_ci"][0] <= 0.8 <= ar["ar_ci"][1]:
                ar_covers += 1
    assert contra <= 2, f"Weak valid IV falsely contradicted {contra}/{reps} times!"
    assert weak_prec >= reps * 0.70
    assert ar_covers / max(1, ar_total) >= 0.88


def test_t4_measurement_error_and_simultaneous_feedback_not_falsely_contradicted():
    """Directly reproduces T4 (classical measurement error with valid IV) and simultaneous feedback with valid shifter."""
    rng = np.random.default_rng(7074)
    n = 500
    # T4: reliability 0.30 classical error in X with valid IV -> 2SLS is consistent!
    z = rng.normal(size=n)
    u = rng.normal(size=n)
    xt = 0.9 * z + 0.5 * u + rng.normal(scale=0.4, size=n)
    xm = xt + rng.normal(scale=math.sqrt(1.22 * 0.7 / 0.3), size=n)
    a = xt + rng.normal(scale=0.35, size=n)
    y = 0.5 * xt + 0.5 * u + rng.normal(scale=0.45, size=n)
    df = pd.DataFrame({"z": z, "x": xm, "a": a, "y": y})
    g = CausalGraphSpec("MeasErr", "x", "y", ["z", "x", "y"], ["U"], [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"])
    res = run_epistemic_causal_audit(df, "y", "x", g, "instrumental_variable", instrument_cols=["z"], secondary_proxy_col="a", sesoi_raw=0.10)
    assert res["verdict"]["verdict_status"] == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value
    assert abs(res["estimation"]["beta"] - 0.50) < 0.12
    # Check against linearmodels IV2SLS directly
    lm_res = IV2SLS(df["y"], sm.add_constant(pd.DataFrame(index=df.index)), df[["x"]], df[["z"]]).fit(cov_type="robust", debiased=True)
    assert abs(res["estimation"]["beta"] - float(lm_res.params["x"])) < 1e-3

    # Simultaneous feedback X <-> Y with exogenous shifter Z -> X:
    # x = 0.9*z + 0.4*y + ex; y = 0.5*x + ey  =>  (1 - 0.2)*x = 0.9*z + 0.4*ey + ex
    ex = rng.normal(scale=0.5, size=n)
    ey = rng.normal(scale=0.5, size=n)
    z2 = rng.normal(size=n)
    x_fb = (0.9 * z2 + 0.4 * ey + ex) / (1.0 - 0.4 * 0.5)
    y_fb = 0.5 * x_fb + ey
    df_fb = pd.DataFrame({"z": z2, "x": x_fb, "y": y_fb})
    g_fb = CausalGraphSpec("Feedback", "x", "y", ["z", "x", "y"], [], [("z", "x"), ("x", "y")], instruments=["z"], feedback_pairs=[("y", "x")])
    res_fb = run_epistemic_causal_audit(df_fb, "y", "x", g_fb, "instrumental_variable", instrument_cols=["z"], sesoi_raw=0.10)
    assert res_fb["verdict"]["verdict_status"] == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value
    assert abs(res_fb["estimation"]["beta"] - 0.50) < 0.10


def test_t5_revisable_evidence_history_and_t7_dependency_graph_no_truncation_corruption():
    # T5: evidence history is preserved, revisable via superseding, and conflicting evidence becomes INCONCLUSIVE
    a = Assumption("A_EXCL", "Exclusion", [AssumptionCategory.IDENTIFICATION])
    a.record_evidence(Evidence("EV1", "split_sample", EvidenceKind.NECESSARY_IMPLICATION, False, p_value=0.004))
    assert a.status == AssumptionStatus.EMPIRICALLY_CONTRADICTED
    # Two independent passing replications create conflict (NOT automatic erasure, NOT irreversible lock!)
    a.record_evidence(Evidence("EV2", "split_sample", EvidenceKind.NECESSARY_IMPLICATION, True, p_value=0.45))
    a.record_evidence(Evidence("EV3", "split_sample", EvidenceKind.NECESSARY_IMPLICATION, True, p_value=0.61))
    assert a.status == AssumptionStatus.CONFLICTING_EVIDENCE_INCONCLUSIVE
    assert len(a.evidence_history) == 3

    # Explicitly superseding an erroneous diagnostic revises status while keeping EV1 in history
    b = Assumption("A_EXCL2", "Exclusion", [AssumptionCategory.IDENTIFICATION])
    b.record_evidence(Evidence("EV_ERR", "lead_placebo", EvidenceKind.NECESSARY_IMPLICATION, False, p_value=0.002))
    assert b.status == AssumptionStatus.EMPIRICALLY_CONTRADICTED
    b.supersede_evidence(
        "EV_ERR",
        Evidence("EV_FIX", "lead_placebo", EvidenceKind.NECESSARY_IMPLICATION, True, p_value=0.52),
        reason="Original test used lagged control variable (.shift(1) bug).",
    )
    assert b.status == AssumptionStatus.OBSERVABLE_IMPLICATIONS_SUPPORTED
    assert b.evidence_history[0].superseded_by == "EV_FIX"

    # T7: 6 independent OR-pairs ANDed (64 minimal sets) with max_sets=16 -> essential MUST be []!
    dg = AssumptionDependencyGraph()
    dg.add_node(EpistemicNode("C", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "C"))
    pair_nodes = []
    for i in range(6):
        dg.add_assumption(Assumption(f"P{i}a", f"P{i}a", [AssumptionCategory.CAUSAL]))
        dg.add_assumption(Assumption(f"P{i}b", f"P{i}b", [AssumptionCategory.CAUSAL]))
        dg.add_node(EpistemicNode(f"OR_{i}", EpistemicNodeType.MATHEMATICAL_PROPOSITION, f"OR_{i}"))
        dg.add_derivation(f"r_{i}a", f"OR_{i}", [f"P{i}a"], "a")
        dg.add_derivation(f"r_{i}b", f"OR_{i}", [f"P{i}b"], "b")
        pair_nodes.append(f"OR_{i}")
    dg.add_derivation("r_top", "C", pair_nodes, "all pairs")
    aud = dg.audit_conclusion("C", max_sets=16)
    assert aud["minimal_sets_truncated"] is True
    assert aud["essential_assumptions_all_paths"] == []  # Exact! M6 erroneously returned P0a!

    # Derived-assumption consistency check
    dg2 = AssumptionDependencyGraph()
    dg2.add_assumption(Assumption("A_TEST", "test", [AssumptionCategory.STATISTICAL]))
    dg2.add_assumption(Assumption("A_DERIVED", "derived", [AssumptionCategory.CAUSAL]), can_be_directly_assumed=False)
    dg2.add_node(EpistemicNode("C2", EpistemicNodeType.SCIENTIFIC_CONCLUSION, "C2"))
    dg2.add_derivation("r_d", "A_DERIVED", ["A_TEST"], "derived")
    dg2.add_derivation("r_c", "C2", ["A_DERIVED"], "conc")
    aud2 = dg2.audit_conclusion("C2")
    assert aud2["minimal_sufficient_assumption_sets"] == [["A_TEST"]]
    assert aud2["single_assumption_ablation"]["A_TEST"]["conclusion_survives_if_removed"] is False
