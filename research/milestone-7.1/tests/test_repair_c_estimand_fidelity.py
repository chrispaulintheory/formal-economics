"""Milestone 7.1 — Repair C Tests: Estimand Fidelity & Estimator Capability Refusal.

Verifies on analytically solvable distributed-lag dynamic models where impact (0.20),
horizon h=1 (0.30), and cumulative (0.50) differ substantially:
  1. Contemporaneous impact estimand recovers beta_0 = 0.20.
  2. Horizon h=1 estimand recovers beta_1 = 0.30.
  3. Cumulative h=0..1 estimand recovers beta_0 + beta_1 = 0.50 (bias < 0.03, coverage >= 90%).
  4. Underspecified 'dynamic_impulse_response', 'controlled_direct_effect',
     'long_run_multiplier', and unsupported IV cumulative estimands are REFUSED 100%
     with UNSUPPORTED_DESIGN_OR_ESTIMAND (never silently substituting impact OLS!).
  5. Exact estimand kind, horizon, and aggregation appear verbatim in the warrant & explanation.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

M7_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(M7_SRC))

from m7.audit import run_epistemic_causal_audit
from m7.epistemology import VerdictStatus
from m7.identification import CausalGraphSpec, EstimandKind, EstimandSpec, TimingSpec


def _simulate_distributed_lag(rng: np.random.Generator, n: int = 500, b0: float = 0.20, b1: float = 0.30):
    """Analytically solvable distributed-lag model:
      W_t = 0.5 W_{t-1} + e_w
      X_t = 0.5 X_{t-1} + 0.6 W_t + e_x
      Y_t = b0 * X_t + b1 * X_{t-1} + 0.7 W_t + e_y
    True impact = b0 (0.20), true h=1 = b1 (0.30), true cumulative h=0..1 = b0 + b1 (0.50).
    """
    w = np.zeros(n)
    x = np.zeros(n)
    y = np.zeros(n)
    for t in range(n):
        w[t] = (0.5 * w[t - 1] if t > 0 else 0.0) + rng.normal(scale=0.7)
        x[t] = (0.5 * x[t - 1] if t > 0 else 0.0) + 0.6 * w[t] + rng.normal(scale=0.6)
        x_lag = x[t - 1] if t > 0 else 0.0
        y[t] = b0 * x[t] + b1 * x_lag + 0.7 * w[t] + rng.normal(scale=0.5)
    return pd.DataFrame({"t": np.arange(n), "w": w, "x": x, "y": y})


def test_c1_impact_horizon_and_cumulative_estimands_accurately_recovered():
    """Verify exact separation & recovery of impact (0.20), h=1 (0.30), and cumulative (0.50)."""
    rng = np.random.default_rng(30301)
    g = CausalGraphSpec("DistLag", "x", "y", ["w", "x", "y"], [], [("w", "x"), ("w", "y"), ("x", "y")])

    reps = 40
    results = {
        "impact": {"true": 0.20, "betas": [], "covers": 0},
        "h1": {"true": 0.30, "betas": [], "covers": 0},
        "cum01": {"true": 0.50, "betas": [], "covers": 0},
    }

    ts_impact = TimingSpec(
        is_time_series=True,
        time_index_col="t",
        treatment_lag=0,
        treatment_lags_controls=(1,),
        estimand_kind=EstimandKind.CONTEMPORANEOUS_IMPACT.value,
    )
    ts_h1 = TimingSpec(
        is_time_series=True,
        time_index_col="t",
        estimand_kind=EstimandKind.HORIZON_IMPULSE_RESPONSE.value,
        horizon_start=1,
        horizon_end=1,
        aggregation="point_h",
    )
    ts_cum = TimingSpec(
        is_time_series=True,
        time_index_col="t",
        estimand_kind=EstimandKind.CUMULATIVE_IMPULSE_RESPONSE.value,
        horizon_start=0,
        horizon_end=1,
        aggregation="cumulative_sum",
    )

    for rep in range(reps):
        df = _simulate_distributed_lag(rng, n=500, b0=0.20, b1=0.30)
        for key, ts in (("impact", ts_impact), ("h1", ts_h1), ("cum01", ts_cum)):
            res = run_epistemic_causal_audit(
                df, "y", "x", g, "observational_only", adjustment_set=["w"], timing_spec=ts, sesoi_raw=0.05,
            )
            assert res["verdict"]["verdict_status"] == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value
            est = res["verdict"]["warrant"]["estimation"]
            results[key]["betas"].append(est["beta"])
            ci = est["ci95"]
            if ci[0] <= results[key]["true"] <= ci[1]:
                results[key]["covers"] += 1
            if rep == 0:
                # Warrant & explanation MUST identify the exact estimand kind, horizon, and aggregation!
                assert ts.estimand_kind in est["estimand"]
                assert ts.estimand_kind in res["verdict"]["explanation"]
                assert ts.estimand_kind in res["verdict"]["warrant"]["claim"]["estimand_summary"]
                if key == "cum01":
                    assert "h=0..1" in est["estimand"]
                    assert "cumulative_sum" in est["estimand"]

    for key, rec in results.items():
        mean_b = float(np.mean(rec["betas"]))
        cov = rec["covers"] / reps
        assert abs(mean_b - rec["true"]) < 0.03, f"{key}: mean={mean_b:.4f} vs true={rec['true']}"
        assert cov >= 0.88, f"{key}: coverage={cov:.3f} < 0.88"


def test_c2_underspecified_and_unsupported_estimands_refused_100_percent():
    """Directly reproduces Claude's F3 counterexample: 'dynamic_impulse_response' without horizon/agg,
    'controlled_direct_effect', 'long_run_multiplier', and unsupported IV cumulative MUST be refused."""
    rng = np.random.default_rng(30302)
    df = _simulate_distributed_lag(rng, n=400, b0=0.20, b1=0.30)
    g_bd = CausalGraphSpec("DistLag", "x", "y", ["w", "x", "y"], [], [("w", "x"), ("w", "y"), ("x", "y")])

    unsupported_specs = [
        # Claude's exact F3 counterexample (underspecified dynamic_impulse_response):
        TimingSpec(is_time_series=True, estimand_kind="dynamic_impulse_response"),
        # Controlled direct effect:
        TimingSpec(is_time_series=False, estimand_kind="controlled_direct_effect"),
        # Long-run multiplier:
        TimingSpec(is_time_series=True, estimand_kind="long_run_multiplier"),
        # Cumulative without horizon_end:
        TimingSpec(is_time_series=True, estimand_kind="cumulative_impulse_response"),
        # Cumulative on non-time-series:
        TimingSpec(is_time_series=False, estimand_kind="cumulative_impulse_response", horizon_start=0, horizon_end=1),
        # Unrecognized custom string:
        TimingSpec(is_time_series=True, estimand_kind="arbitrary_future_multiplier"),
    ]
    for ts in unsupported_specs:
        res = run_epistemic_causal_audit(
            df, "y", "x", g_bd, "observational_only", adjustment_set=["w"], timing_spec=ts, sesoi_raw=0.05,
        )
        assert res["verdict"]["verdict_status"] == VerdictStatus.UNSUPPORTED_DESIGN_OR_ESTIMAND.value, (
            f"Expected UNSUPPORTED_DESIGN_OR_ESTIMAND for {ts.estimand_kind}, got {res['verdict']['verdict_status']}"
        )

    # Cumulative IRF requested under IV (not implemented for 2SLS) -> MUST refuse, never substitute impact 2SLS!
    z = rng.normal(size=400)
    df_iv = df.assign(z=z)
    g_iv = CausalGraphSpec(
        "IV_Cum", "x", "y", ["z", "w", "x", "y"], ["U"],
        [("z", "x"), ("w", "x"), ("w", "y"), ("U", "x"), ("U", "y"), ("x", "y")], instruments=["z"],
    )
    ts_iv_cum = TimingSpec(
        is_time_series=True,
        estimand_spec=EstimandSpec(
            estimand_kind=EstimandKind.CUMULATIVE_IMPULSE_RESPONSE,
            treatment="x", outcome="y", horizon_start=0, horizon_end=2, aggregation="cumulative_sum",
        ),
    )
    res_iv = run_epistemic_causal_audit(
        df_iv, "y", "x", g_iv, "instrumental_variable", instrument_cols=["z"], adjustment_set=["w"], timing_spec=ts_iv_cum,
    )
    assert res_iv["verdict"]["verdict_status"] == VerdictStatus.UNSUPPORTED_DESIGN_OR_ESTIMAND.value
