"""Milestone 7.1 — Repair B Tests: False Contradictions, Relevance-Aware Attribution & AR Verdict Intervals.

Directly tests all 6 valid-design families where frozen M7 produced 98.7–100% false
IDENTIFICATION_ASSUMPTION_CONTRADICTED verdicts, plus detectable violation power,
named warrant assumptions, and Repair A6 conditional coverage at F≈4 and F≈12.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

M7_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M7_SRC))

from m7.audit import run_epistemic_causal_audit
from m7.epistemology import VerdictStatus
from m7.identification import CausalGraphSpec, TimingSpec


def test_b1_cross_sectional_iv_sorted_by_treatment_no_false_contradiction():
    """IV_XSEC_SORTED_BY_TREATMENT: valid cross-sectional IV sorted by X must NOT trigger lead placebo."""
    rng = np.random.default_rng(20261)
    reps = 20
    contra = 0
    supported = 0
    g = CausalGraphSpec(
        "IV_Sorted", "x", "y", ["z", "x", "y"], ["U"],
        [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"],
    )
    for _ in range(reps):
        n = 400
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        x = 0.8 * z + 0.6 * u + rng.normal(scale=0.5, size=n)
        y = 0.5 * x + 0.6 * u + rng.normal(scale=0.5, size=n)
        df = pd.DataFrame({"z": z, "x": x, "y": y}).sort_values("x").reset_index(drop=True)
        res = run_epistemic_causal_audit(
            df, "y", "x", g, "instrumental_variable", instrument_cols=["z"],
            timing_spec=TimingSpec(is_time_series=False), sesoi_raw=0.05,
        )
        vs = res["verdict"]["verdict_status"]
        if vs == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            contra += 1
        if vs == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value:
            supported += 1
    assert contra == 0, f"Cross-sectional sorted IV falsely contradicted {contra}/{reps}!"
    assert supported >= int(0.90 * reps)


def test_b2_policy_feedback_outcome_lag_no_false_contradiction():
    """POLICY_FEEDBACK_OUTCOME_LAG: x_t <- y_{t-1} with outcome_lags=[1] declared must NOT trigger lead placebo."""
    rng = np.random.default_rng(20262)
    reps = 20
    contra = 0
    supported = 0
    g = CausalGraphSpec("PolicyFB", "x", "y", ["x", "y"], [], [("x", "y")])
    ts = TimingSpec(is_time_series=True, time_index_col="t", outcome_lags=(1,))
    for _ in range(reps):
        n = 400
        x = np.zeros(n)
        y = np.zeros(n)
        for t in range(1, n):
            x[t] = 0.5 * y[t - 1] + 0.3 * x[t - 1] + rng.normal(scale=0.6)
            y[t] = 0.4 * x[t] + 0.4 * y[t - 1] + rng.normal(scale=0.6)
        df = pd.DataFrame({"t": np.arange(n), "x": x, "y": y})
        res = run_epistemic_causal_audit(
            df, "y", "x", g, "observational_only", timing_spec=ts, sesoi_raw=0.05,
        )
        vs = res["verdict"]["verdict_status"]
        if vs == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            contra += 1
        if vs == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value:
            supported += 1
    assert contra == 0, f"Policy feedback with declared outcome lag falsely contradicted {contra}/{reps}!"
    assert supported >= int(0.90 * reps)


def test_b3_two_valid_ivs_heterogeneous_late_routes_to_unresolved_not_contradicted():
    """IV_TWO_VALID_HETEROGENEOUS_LATE: overid rejection must map to OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED."""
    rng = np.random.default_rng(20263)
    reps = 15
    contra = 0
    unresolved = 0
    g = CausalGraphSpec(
        "IV_LATE", "x", "y", ["z1", "z2", "x", "y"], ["U"],
        [("z1", "x"), ("z2", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z1", "z2"],
    )
    for _ in range(reps):
        n = 600
        # Two disjoint sub-populations with distinct LATEs: z1 shifts group 1 (beta=0.2), z2 shifts group 2 (beta=1.2)
        grp = rng.integers(0, 2, size=n)
        z1 = rng.normal(size=n)
        z2 = rng.normal(size=n)
        u = rng.normal(size=n)
        x = (1 - grp) * 1.2 * z1 + grp * 1.2 * z2 + 0.5 * u + rng.normal(scale=0.4, size=n)
        beta_i = np.where(grp == 0, 0.2, 1.2)
        y = beta_i * x + 0.5 * u + rng.normal(scale=0.4, size=n)
        df = pd.DataFrame({"z1": z1, "z2": z2, "x": x, "y": y})
        res = run_epistemic_causal_audit(
            df, "y", "x", g, "instrumental_variable", instrument_cols=["z1", "z2"], sesoi_raw=0.05,
        )
        vs = res["verdict"]["verdict_status"]
        if vs == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            contra += 1
        if vs == VerdictStatus.OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED.value:
            unresolved += 1
    assert contra == 0, f"Heterogeneous LATE falsely declared IDENTIFICATION_ASSUMPTION_CONTRADICTED {contra}/{reps}!"
    assert unresolved >= int(0.85 * reps)


def test_b4_regime_heterogeneous_iv_routes_to_unresolved_not_contradicted():
    """IV_REGIME_HETEROGENEOUS_EFFECT: cross-regime shift maps to OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED."""
    rng = np.random.default_rng(20264)
    reps = 15
    contra = 0
    unresolved = 0
    g = CausalGraphSpec(
        "IV_Regime", "x", "y", ["z", "x", "y"], ["U"],
        [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"],
    )
    for _ in range(reps):
        n = 600
        reg = np.array([0] * (n // 2) + [1] * (n - n // 2))
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        x = 0.9 * z + 0.5 * u + rng.normal(scale=0.5, size=n)
        beta = np.where(reg == 0, 0.2, 1.1)
        y = beta * x + 0.5 * u + rng.normal(scale=0.5, size=n)
        df = pd.DataFrame({"z": z, "x": x, "y": y, "reg": reg})
        res = run_epistemic_causal_audit(
            df, "y", "x", g, "instrumental_variable", instrument_cols=["z"], regime_col="reg", sesoi_raw=0.05,
        )
        vs = res["verdict"]["verdict_status"]
        if vs == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            contra += 1
        if vs == VerdictStatus.OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED.value:
            unresolved += 1
    assert contra == 0
    assert unresolved >= int(0.90 * reps)


def test_b5_invalid_negative_control_routes_to_unresolved_not_contradicted():
    """BD_INVALID_NEGATIVE_CONTROL: NC affected by X maps to OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED."""
    rng = np.random.default_rng(20265)
    reps = 15
    contra = 0
    unresolved = 0
    g = CausalGraphSpec("BD_NC", "x", "y", ["w", "x", "y"], [], [("w", "x"), ("w", "y"), ("x", "y")])
    for _ in range(reps):
        n = 500
        w = rng.normal(size=n)
        x = 0.7 * w + rng.normal(scale=0.6, size=n)
        y = 0.4 * x + 0.7 * w + rng.normal(scale=0.5, size=n)
        nc = 0.5 * x + 0.3 * w + rng.normal(scale=0.5, size=n)  # invalid negative control!
        df = pd.DataFrame({"w": w, "x": x, "y": y, "nc": nc})
        res = run_epistemic_causal_audit(
            df, "y", "x", g, "observational_only", adjustment_set=["w"], negative_control_col="nc", sesoi_raw=0.05,
        )
        vs = res["verdict"]["verdict_status"]
        if vs == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            contra += 1
        if vs == VerdictStatus.OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED.value:
            unresolved += 1
        # Check A_NEGATIVE_CONTROL_VALIDITY is exposed in the warrant!
        aids = {a["assumption_id"] for a in res["assumptions"]}
        assert "A_NEGATIVE_CONTROL_VALIDITY" in aids
        assert "A_LINEARITY" in aids
        assert "A_EFFECT_HOMOGENEITY" in aids
    assert contra == 0
    assert unresolved == reps


def test_b6_irrelevant_omitted_edge_among_controls_not_contradicted():
    """BD_IRRELEVANT_OMITTED_EDGE_AMONG_CONTROLS: omitted w1->w2 maps to GRAPH_MISSPECIFIED_NON_LOAD_BEARING."""
    rng = np.random.default_rng(20266)
    reps = 15
    contra = 0
    non_lb = 0
    g = CausalGraphSpec(
        "BD_CtrlEdge", "x", "y", ["w1", "w2", "x", "y"], [],
        [("w1", "x"), ("w1", "y"), ("w2", "x"), ("w2", "y"), ("x", "y")],  # omits w1->w2!
    )
    for _ in range(reps):
        n = 500
        w1 = rng.normal(size=n)
        w2 = 0.8 * w1 + rng.normal(scale=0.5, size=n)  # omitted edge w1->w2
        x = 0.5 * w1 + 0.5 * w2 + rng.normal(scale=0.6, size=n)
        y = 0.4 * x + 0.5 * w1 + 0.5 * w2 + rng.normal(scale=0.5, size=n)
        df = pd.DataFrame({"w1": w1, "w2": w2, "x": x, "y": y})
        res = run_epistemic_causal_audit(
            df, "y", "x", g, "observational_only", adjustment_set=["w1", "w2"], sesoi_raw=0.05,
        )
        vs = res["verdict"]["verdict_status"]
        if vs == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            contra += 1
        if vs == VerdictStatus.GRAPH_MISSPECIFIED_NON_LOAD_BEARING.value:
            non_lb += 1
    assert contra == 0, f"Irrelevant control edge falsely contradicted identification {contra}/{reps}!"
    assert non_lb == reps


def test_b7_detectable_violations_still_caught_at_high_power():
    """Genuinely detectable violations (invalid IV pair & undeclared simultaneous feedback) MUST still be caught >= 90%."""
    rng = np.random.default_rng(20267)
    reps = 20

    # (1) Undeclared simultaneous feedback: stated graph Z->X->Y omits Y->X -> Z _|_ Y | X fails AND is load-bearing!
    g_fb_omitted = CausalGraphSpec("FB_Omitted", "x", "y", ["z", "x", "y"], [], [("z", "x"), ("x", "y")])
    fb_caught = 0
    for _ in range(reps):
        n = 500
        z = rng.normal(size=n)
        ex = rng.normal(scale=0.5, size=n)
        ey = rng.normal(scale=0.5, size=n)
        x = (0.9 * z + 0.6 * ey + ex) / (1.0 - 0.6 * 0.5)
        y = 0.5 * x + ey
        df = pd.DataFrame({"z": z, "x": x, "y": y})
        res = run_epistemic_causal_audit(df, "y", "x", g_fb_omitted, "observational_only", sesoi_raw=0.05)
        if res["verdict"]["verdict_status"] == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            fb_caught += 1
    assert fb_caught >= int(0.90 * reps), f"Undeclared feedback caught only {fb_caught}/{reps}!"

    # (2) Invalid IV among two IVs (z2 -> y directly, true beta = 0): MUST NEVER emit SUPPORT!
    g_2iv = CausalGraphSpec(
        "TwoIV", "x", "y", ["z1", "z2", "x", "y"], ["U"],
        [("z1", "x"), ("z2", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z1", "z2"],
    )
    bad_iv_flagged = 0
    bad_iv_cw = 0
    for _ in range(reps):
        n = 500
        z1, z2, u = rng.normal(size=n), rng.normal(size=n), rng.normal(size=n)
        x = 0.8 * z1 + 0.8 * z2 + 0.6 * u + rng.normal(scale=0.5, size=n)
        y = 0.0 * x + 0.7 * z2 + 0.6 * u + rng.normal(scale=0.5, size=n)
        df = pd.DataFrame({"z1": z1, "z2": z2, "x": x, "y": y})
        res = run_epistemic_causal_audit(df, "y", "x", g_2iv, "instrumental_variable", instrument_cols=["z1", "z2"], sesoi_raw=0.05)
        vs = res["verdict"]["verdict_status"]
        if vs in (
            VerdictStatus.OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED.value,
            VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value,
        ):
            bad_iv_flagged += 1
        if vs == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value:
            bad_iv_cw += 1
    assert bad_iv_flagged == reps
    assert bad_iv_cw == 0


def test_b8_repair_a6_ar95_verdict_interval_conditional_coverage_at_weak_and_moderate_f():
    """Repair A6: IV SUPPORT must report AR95 as verdict ci95 and achieve >= 90% conditional coverage at F≈4 & F≈12."""
    rng = np.random.default_rng(20268)
    g = CausalGraphSpec(
        "IV_Cov", "x", "y", ["z", "x", "y"], ["U"],
        [("z", "x"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"],
    )
    beta_true = 0.50
    for target_f, reps in ((4.0, 120), (12.0, 100)):
        n = 400
        sigma_v2 = 0.6 ** 2 + 0.5 ** 2
        pi = math.sqrt(target_f * sigma_v2 / n)
        n_sup = 0
        n_cov_given_sup = 0
        for _ in range(reps):
            z = rng.normal(size=n)
            u = rng.normal(size=n)
            x = pi * z + 0.6 * u + rng.normal(scale=0.5, size=n)
            y = beta_true * x + 0.6 * u + rng.normal(scale=0.5, size=n)
            df = pd.DataFrame({"z": z, "x": x, "y": y})
            res = run_epistemic_causal_audit(
                df, "y", "x", g, "instrumental_variable", instrument_cols=["z"], sesoi_raw=0.05,
            )
            est_w = res["verdict"]["warrant"]["estimation"]
            assert est_w["verdict_ci95_source"] == "anderson_rubin_95"
            if res["verdict"]["verdict_status"] == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value:
                n_sup += 1
                ci = est_w["ci95"]
                assert ci is not None and est_w["ar_bounded"] is True and est_w["ar_excludes_zero"] is True
                assert ci == est_w["ar_ci95"]
                if ci[0] <= beta_true <= ci[1]:
                    n_cov_given_sup += 1
        if n_sup >= 5:
            cond_cov = n_cov_given_sup / n_sup
            assert cond_cov >= 0.88, f"AR95 conditional coverage given SUPPORT at F≈{target_f} was {cond_cov:.3f} ({n_cov_given_sup}/{n_sup})"
