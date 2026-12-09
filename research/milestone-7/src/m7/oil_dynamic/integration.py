"""Bounded Dynamic Oil-Supply vs. Global-Demand Integration Experiment (Milestone 7 §§16–18).

Exercises ALL repaired Milestone 7 components together (zero bypasses):
  - Unified T1–T8 warrant & controlled verdict architecture (`m7.epistemology`)
  - Explicit variable timing (`m7.identification.timing`)
  - Genuinely graph-dependent SymPy certificates (`m7.identification.certificates`)
  - Repaired contemporaneous/lagged/IV/AR estimators (`m7.estimation`)
  - Evidence-based FDR-controlled assumption auditor (`m7.audit`)
  - Nuisance-robust model inadequacy diagnosis (`m7.inadequacy`)
  - Unbiased, assumption-aware BOED & repaired sequential learning (`m7.experiments`)
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.api import VAR

from ..audit import run_epistemic_causal_audit
from ..epistemology import (
    Assumption,
    AssumptionCategory,
    AssumptionStatus,
    ClaimType,
    KnowledgeTier,
    ScientificClaim,
    Scope,
    VerdictStatus,
    Warrant,
    issue_scientific_verdict,
)
from ..experiments import (
    CandidateExperiment,
    CausalEstimand,
    EconomicHypothesis,
    ExperimentAssumptionItem,
    ExperimentFeasibility,
    ExperimentKind,
    LinearGaussianSCM,
    build_composite_hypothesis,
    design_assumption_aware_experiments,
    update_hypotheses_sequentially,
)
from ..identification import (
    CausalGraphSpec,
    TimingSpec,
    VariableTimingEntry,
    VariableTimingRole,
)
from ..inadequacy import InadequacyClassification, diagnose_model_inadequacy


def wilson_ci95(k: int, n: int) -> List[float]:
    if n <= 0:
        return [0.0, 0.0]
    z = 1.959963984540054
    p = k / n
    den = 1.0 + z * z / n
    cen = (p + z * z / (2.0 * n)) / den
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / den
    return [round(max(0.0, cen - half), 4), round(min(1.0, cen + half), 4)]


# ---------------------------------------------------------------------------
# 1. Bounded Dynamic Oil Hypothesis Library (4 Interpretable Structures)
# ---------------------------------------------------------------------------

def build_oil_hypothesis_library(
    prior_calibration: Optional[Dict[str, float]] = None,
) -> List[EconomicHypothesis]:
    """Construct the 4 bounded dynamic oil-market competing causal structures.

    Variables (horizon-aggregated dynamic responses / reduced-form innovation projections):
      z_opec, u_supply, u_demand, u_precaut, real_oil, oil_prod, oil_stocks, world_ip, us_ip, cpi
    """
    cal = prior_calibration or {}
    b_cpi_sup = float(cal.get("cpi_per_10pct_oil_supply", 0.42))
    b_ip_sup = float(cal.get("ip_per_10pct_oil_supply", -0.65))
    b_prod_sup = float(cal.get("prod_per_10pct_oil_supply", -0.50))
    b_stk_sup = float(cal.get("stocks_per_10pct_oil_supply", 0.55))

    nodes = [
        "z_opec", "u_supply", "u_demand", "u_precaut",
        "real_oil", "oil_prod", "oil_stocks", "world_ip", "us_ip", "cpi",
    ]
    obs = ["z_opec", "real_oil", "oil_prod", "oil_stocks", "world_ip", "us_ip", "cpi"]
    lat = ["u_supply", "u_demand", "u_precaut"]

    def _mk(hid: str, name: str, mech: str, edges: Dict[Tuple[str, str], float], psd: Dict[Tuple[str, str], float], noise: Dict[str, float]) -> EconomicHypothesis:
        g = CausalGraphSpec(
            name=hid,
            treatment="real_oil",
            outcome="cpi",
            observed_nodes=obs,
            unobserved_nodes=lat,
            directed_edges=sorted(edges.keys()),
            instruments=["z_opec"],
            institutional_assumptions=["global_crude_market_opec_announcements"],
        )
        est = CausalEstimand.from_flexible(
            f"EST_{hid}", "Oil market shock effect on US headline CPI",
            "total_causal_effect", "real_oil", "cpi", "+10% real oil", (0, 12),
            mechanism_tag=hid.lower(),
        )
        return EconomicHypothesis(
            hypothesis_id=hid,
            name=name,
            phenomenon="Dynamic oil-price and inflation fluctuations (supply news vs global demand)",
            causal_estimand=est,
            mechanism=mech,
            actors_and_institutions=["OPEC", "global_industrial_consumers", "oil_inventories", "US_macroeconomy"],
            graph=g,
            scm=LinearGaussianSCM(nodes=nodes, edges=edges, noise_sd=noise, edge_prior_sd=psd),
            observable_variables=obs,
            latent_variables=lat,
            necessary_assumptions=[
                Assumption(f"A_{hid}_STRUCT", f"Dynamic oil market structure follows {name}.", [AssumptionCategory.CAUSAL, AssumptionCategory.BEHAVIORAL], KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION),
            ],
        )

    base_noise = {
        "z_opec": 1.0, "u_supply": 1.0, "u_demand": 1.0, "u_precaut": 1.0,
        "real_oil": 0.55, "oil_prod": 0.60, "oil_stocks": 0.60,
        "world_ip": 0.60, "us_ip": 0.60, "cpi": 0.55,
    }

    # H1: External Oil-Supply News (Känzig 2021): z_opec -> real_oil (+), oil_prod (-), oil_stocks (+), world_ip (-), us_ip (-), cpi (+)
    h_supply = _mk(
        "H_SUPPLY_NEWS",
        "External Oil-Supply News Shock",
        "OPEC supply-news contraction raises real oil prices & CPI, lowers lagged production and activity, raises precautionary inventories.",
        edges={
            ("z_opec", "real_oil"): 0.85,
            ("u_supply", "real_oil"): 0.60,
            ("real_oil", "oil_prod"): b_prod_sup,
            ("real_oil", "oil_stocks"): b_stk_sup,
            ("real_oil", "world_ip"): -0.45,
            ("real_oil", "us_ip"): b_ip_sup,
            ("real_oil", "cpi"): b_cpi_sup,
        },
        psd={
            ("z_opec", "real_oil"): 0.08,
            ("real_oil", "oil_prod"): 0.10,
            ("real_oil", "oil_stocks"): 0.10,
            ("real_oil", "us_ip"): 0.10,
            ("real_oil", "cpi"): 0.06,
        },
        noise=dict(base_noise),
    )

    # H2: Global Aggregate Demand (Kilian 2009): u_demand -> world_ip (+), us_ip (+), real_oil (+), oil_stocks (-), oil_prod (+), cpi (+)
    # Calibrated so marginal (real_oil, cpi) covariance closely overlaps H_SUPPLY_NEWS!
    h_demand = _mk(
        "H_GLOBAL_DEMAND",
        "Global Aggregate-Demand Shock",
        "Global industrial expansion raises world/US IP, real oil prices, and headline CPI while drawing down oil inventories.",
        edges={
            ("u_demand", "world_ip"): 0.85,
            ("u_demand", "us_ip"): 0.75,
            ("u_demand", "real_oil"): 0.90,
            ("u_demand", "oil_prod"): 0.35,
            ("u_demand", "oil_stocks"): -0.60,
            ("u_demand", "cpi"): 0.38,
            ("real_oil", "cpi"): 0.12,
        },
        psd={
            ("u_demand", "world_ip"): 0.08,
            ("u_demand", "real_oil"): 0.08,
            ("u_demand", "oil_stocks"): 0.10,
            ("u_demand", "cpi"): 0.06,
        },
        noise=dict(base_noise),
    )

    # H3: Precautionary / Speculative Oil Demand: u_precaut -> real_oil (+), oil_stocks (++), world_ip (-0.15), oil_prod (0), cpi (+)
    h_precaut = _mk(
        "H_PRECAUTIONARY_DEMAND",
        "Precautionary Oil-Specific Demand Shock",
        "Forward-looking inventory hoarding raises real oil prices and inventories strongly with minimal production change.",
        edges={
            ("u_precaut", "real_oil"): 0.90,
            ("u_precaut", "oil_stocks"): 0.95,
            ("u_precaut", "world_ip"): -0.15,
            ("u_precaut", "us_ip"): -0.15,
            ("real_oil", "cpi"): 0.38,
        },
        psd={
            ("u_precaut", "real_oil"): 0.08,
            ("u_precaut", "oil_stocks"): 0.10,
            ("real_oil", "cpi"): 0.06,
        },
        noise=dict(base_noise),
    )

    # H4: Simultaneously operating supply news + global demand (via repaired composite builder!)
    h_both = build_composite_hypothesis(
        h_supply,
        h_demand,
        shared_edge_weight_1=0.60,
        shared_edge_weight_2=0.40,
        unique_edge_scale=0.80,
        composite_id="H_SIMULTANEOUS_SUPPLY_DEMAND",
    )
    return [h_supply, h_demand, h_precaut, h_both]


# ---------------------------------------------------------------------------
# 2. Ten Failure-Mode Synthetic Dynamic Oil Scenarios (Directive §17)
# ---------------------------------------------------------------------------

def run_dynamic_oil_synthetic_suite(
    reps: int = 25,
    base_seed: int = 77001,
    n: int = 360,
    sesoi_raw: float = 0.10,
) -> Dict[str, Any]:
    """Execute all 10 failure-mode scenarios S01–S10 through the REAL Milestone 7 architecture."""
    hyps = build_oil_hypothesis_library()
    h_sup, h_dem, h_pre, h_both = hyps
    dev_scope = Scope(
        population_or_economy="synthetic_dynamic_oil_market",
        time_period=f"T={n}_months",
        institutional_regime="global_oil_market_synthetic",
        data_provenance="synthetic_developer",
        is_developer_self_test=True,
        is_independent_validation=False,
    )

    results: Dict[str, Any] = {}

    # --- S01: Contemporaneous & lagged global-demand confounding ---
    s01_betas, s01_cov, s01_contra = [], 0, 0
    true_b1 = 0.40
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 100 + r)
        # Dynamic AR(1) global demand confounder affecting real_oil and cpi BOTH contemporaneously & at lag 1
        d_t = np.zeros(n)
        for t in range(1, n):
            d_t[t] = 0.65 * d_t[t - 1] + rng.normal(scale=math.sqrt(1 - 0.65 ** 2))
        d_l1 = np.concatenate([[0.0], d_t[:-1]])
        oil = 0.70 * d_t + 0.35 * d_l1 + rng.normal(scale=0.65, size=n)
        cpi = np.zeros(n)
        for t in range(1, n):
            cpi[t] = 0.25 * cpi[t - 1] + true_b1 * oil[t] + 0.65 * d_t[t] + 0.30 * d_l1[t] + rng.normal(scale=0.50)
        df = pd.DataFrame({"world_ip": d_t, "world_ip_l1": d_l1, "real_oil": oil, "cpi": cpi})
        g = CausalGraphSpec(
            "S01_OilBackdoor", "real_oil", "cpi",
            ["world_ip", "world_ip_l1", "real_oil", "cpi"], [],
            [("world_ip", "real_oil"), ("world_ip", "cpi"), ("world_ip_l1", "real_oil"), ("world_ip_l1", "cpi"), ("real_oil", "cpi")],
        )
        ts = TimingSpec(
            treatment_lag=0,
            outcome_lags=(1,),
            is_time_series=True,
            variables={
                "world_ip": VariableTimingEntry("world_ip", VariableTimingRole.CONTEMPORANEOUS_CONTROL, 0),
                "world_ip_l1": VariableTimingEntry("world_ip_l1", VariableTimingRole.CONTEMPORANEOUS_CONTROL, 0),
            },
        )
        out = run_epistemic_causal_audit(
            df, "cpi", "real_oil", g, "observational_only",
            adjustment_set=["world_ip", "world_ip_l1"], timing_spec=ts, sesoi_raw=sesoi_raw, scope=dev_scope,
        )
        s01_betas.append(out["estimation"]["beta"])
        ci = out["estimation"]["ci95"]
        if ci[0] <= true_b1 <= ci[1]:
            s01_cov += 1
        if out["verdict"]["verdict_status"] == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            s01_contra += 1
    results["S01_contemp_and_lagged_confounding"] = {
        "reps": reps,
        "true_beta": true_b1,
        "mean_beta": round(float(np.mean(s01_betas)), 4),
        "abs_bias": round(abs(float(np.mean(s01_betas)) - true_b1), 4),
        "ci95_coverage": round(s01_cov / reps, 4),
        "ci95_coverage_wilson": wilson_ci95(s01_cov, reps),
        "false_contradiction_rate": round(s01_contra / reps, 4),
    }

    # --- S02: Simultaneous dynamic feedback (real_oil <-> world_ip) with valid exogenous OPEC shifter ---
    s02_betas, s02_cov, s02_contra = [], 0, 0
    true_b2 = -0.55  # causal effect of real_oil on world_ip/us_ip under simultaneous demand feedback
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 200 + r)
        z = rng.normal(size=n)
        eo = rng.normal(scale=0.50, size=n)
        ea = rng.normal(scale=0.50, size=n)
        # real_oil = 0.85*z + 0.45*world_ip + eo; world_ip = -0.55*real_oil + ea
        denom = 1.0 - 0.45 * true_b2
        oil = (0.85 * z + 0.45 * ea + eo) / denom
        wip = true_b2 * oil + ea
        df = pd.DataFrame({"z_opec": z, "real_oil": oil, "world_ip": wip})
        g = CausalGraphSpec(
            "S02_Feedback", "real_oil", "world_ip",
            ["z_opec", "real_oil", "world_ip"], [],
            [("z_opec", "real_oil"), ("real_oil", "world_ip")],
            instruments=["z_opec"],
            feedback_pairs=[("world_ip", "real_oil")],
        )
        out = run_epistemic_causal_audit(
            df, "world_ip", "real_oil", g, "instrumental_variable",
            instrument_cols=["z_opec"], sesoi_raw=sesoi_raw, scope=dev_scope,
        )
        s02_betas.append(out["estimation"]["beta"])
        ci = out["estimation"]["ci95"]
        if ci[0] <= true_b2 <= ci[1]:
            s02_cov += 1
        if out["verdict"]["verdict_status"] == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            s02_contra += 1
    results["S02_dynamic_feedback_with_shifter"] = {
        "reps": reps,
        "true_beta": true_b2,
        "mean_beta": round(float(np.mean(s02_betas)), 4),
        "abs_bias": round(abs(float(np.mean(s02_betas)) - true_b2), 4),
        "ci95_coverage": round(s02_cov / reps, 4),
        "ci95_coverage_wilson": wilson_ci95(s02_cov, reps),
        "false_contradiction_rate": round(s02_contra / reps, 4),
    }

    # --- S03: Weak identifying variation (OPEC proxy expected F ~ 4) ---
    s03_contra, s03_weak_verdict, s03_ar_cov = 0, 0, 0
    true_b3 = 0.45
    pi_w = math.sqrt(4.0 * 0.61 / n)
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 300 + r)
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        oil = pi_w * z + 0.60 * u + rng.normal(scale=0.50, size=n)
        cpi = true_b3 * oil + 0.60 * u + rng.normal(scale=0.50, size=n)
        df = pd.DataFrame({"z_opec": z, "real_oil": oil, "cpi": cpi})
        g = CausalGraphSpec("S03_WeakIV", "real_oil", "cpi", ["z_opec", "real_oil", "cpi"], ["u_demand"], [("z_opec", "real_oil"), ("u_demand", "real_oil"), ("u_demand", "cpi"), ("real_oil", "cpi")], instruments=["z_opec"])
        out = run_epistemic_causal_audit(df, "cpi", "real_oil", g, "instrumental_variable", instrument_cols=["z_opec"], sesoi_raw=sesoi_raw, scope=dev_scope)
        vs = out["verdict"]["verdict_status"]
        if vs == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            s03_contra += 1
        if vs == VerdictStatus.INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION.value:
            s03_weak_verdict += 1
        ar = out["estimation"]["ar_ci95"]
        if not ar["bounded"] or (ar["ar_ci"] is not None and ar["ar_ci"][0] <= true_b3 <= ar["ar_ci"][1]):
            s03_ar_cov += 1
    results["S03_weak_identifying_variation"] = {
        "reps": reps,
        "false_contradiction_rate": round(s03_contra / reps, 4),
        "false_contradiction_wilson": wilson_ci95(s03_contra, reps),
        "insufficient_precision_rate": round(s03_weak_verdict / reps, 4),
        "ar_ci95_coverage": round(s03_ar_cov / reps, 4),
        "ar_ci95_coverage_wilson": wilson_ci95(s03_ar_cov, reps),
    }

    # --- S04: Invalid instruments (detectable via overid / negative control) ---
    s04_detected, s04_false_promo = 0, 0
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 400 + r)
        z1 = rng.normal(size=n)
        z2 = rng.normal(size=n)
        u = rng.normal(size=n)
        oil = 0.80 * z1 + 0.80 * z2 + 0.55 * u + rng.normal(scale=0.45, size=n)
        # z2 is demand-contaminated directly raising CPI & negative control!
        cpi = 0.0 * oil + 0.65 * z2 + 0.55 * u + rng.normal(scale=0.45, size=n)
        nc = 0.55 * z2 + rng.normal(scale=0.50, size=n)
        df = pd.DataFrame({"z1": z1, "z2": z2, "real_oil": oil, "cpi": cpi, "nc": nc})
        g = CausalGraphSpec("S04_InvalidIV", "real_oil", "cpi", ["z1", "z2", "real_oil", "cpi"], ["u_demand"], [("z1", "real_oil"), ("z2", "real_oil"), ("u_demand", "real_oil"), ("u_demand", "cpi"), ("real_oil", "cpi")], instruments=["z1", "z2"])
        out = run_epistemic_causal_audit(df, "cpi", "real_oil", g, "instrumental_variable", instrument_cols=["z1", "z2"], negative_control_col="nc", sesoi_raw=sesoi_raw, scope=dev_scope)
        vs = out["verdict"]["verdict_status"]
        if vs == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            s04_detected += 1
        elif vs == VerdictStatus.CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY.value:
            s04_false_promo += 1
    results["S04_invalid_instruments_detectable"] = {
        "reps": reps,
        "detection_rate": round(s04_detected / reps, 4),
        "detection_wilson": wilson_ci95(s04_detected, reps),
        "false_causal_promotion_rate": round(s04_false_promo / reps, 4),
    }

    # --- S05: Classical measurement error in real_oil (reliability=0.35) with valid OPEC IV ---
    s05_contra, s05_betas, s05_cov = 0, [], 0
    true_b5 = 0.45
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 500 + r)
        z = rng.normal(size=n)
        u = rng.normal(size=n)
        oil_true = 0.90 * z + 0.50 * u + rng.normal(scale=0.45, size=n)
        oil_meas = oil_true + rng.normal(scale=math.sqrt(1.26 * (1 - 0.35) / 0.35), size=n)
        alt_proxy = oil_true + rng.normal(scale=0.35, size=n)
        cpi = true_b5 * oil_true + 0.50 * u + rng.normal(scale=0.45, size=n)
        df = pd.DataFrame({"z_opec": z, "real_oil": oil_meas, "brent_alt": alt_proxy, "cpi": cpi})
        g = CausalGraphSpec("S05_MeasErr", "real_oil", "cpi", ["z_opec", "real_oil", "cpi"], ["u_demand"], [("z_opec", "real_oil"), ("u_demand", "real_oil"), ("u_demand", "cpi"), ("real_oil", "cpi")], instruments=["z_opec"])
        out = run_epistemic_causal_audit(df, "cpi", "real_oil", g, "instrumental_variable", instrument_cols=["z_opec"], secondary_proxy_col="brent_alt", sesoi_raw=sesoi_raw, scope=dev_scope)
        s05_betas.append(out["estimation"]["beta"])
        ci = out["estimation"]["ci95"]
        if ci[0] <= true_b5 <= ci[1]:
            s05_cov += 1
        if out["verdict"]["verdict_status"] == VerdictStatus.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            s05_contra += 1
    results["S05_measurement_error_with_valid_iv"] = {
        "reps": reps,
        "true_beta": true_b5,
        "mean_beta": round(float(np.mean(s05_betas)), 4),
        "ci95_coverage": round(s05_cov / reps, 4),
        "false_contradiction_rate": round(s05_contra / reps, 4),
        "false_contradiction_wilson": wilson_ci95(s05_contra, reps),
    }

    # Helper moments & free-DAG refit for S06, S07, S10
    obs_panel = ["real_oil", "oil_prod", "oil_stocks", "world_ip", "cpi"]
    cand_moms = {h.hypothesis_id: [h.scm.moments(obs_panel)[1:]] for h in hyps}
    free_fns = {h.hypothesis_id: (lambda X_in, scm=h.scm: scm.fit_free_dag_correlation(X_in, obs_panel)) for h in hyps}

    # --- S06: Structural 2020-type variance break (3x shock variance in second half, intact causal slopes) ---
    s06_false_missing, s06_var_break = 0, 0
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 600 + r)
        df1 = h_sup.scm.simulate(n // 2, rng, observed_vars=obs_panel)
        scaled_noise = {k: v * 2.2 for k, v in h_sup.scm.noise_sd.items()}
        df2 = h_sup.scm.simulate(n - n // 2, rng, observed_vars=obs_panel, noise_sd_overrides=scaled_noise)
        df_vb = pd.concat([df1, df2], ignore_index=True)
        diag = diagnose_model_inadequacy(df_vb, obs_panel, cand_moms, candidate_free_corr_fn=free_fns)
        if diag["structural_mechanism_inadequacy_suspected"]:
            s06_false_missing += 1
        if diag["classification"] in (InadequacyClassification.VARIANCE_REGIME_BREAK.value, InadequacyClassification.INCORRECT_NOISE_VARIANCE_OR_SCALE.value):
            s06_var_break += 1
    results["S06_structural_variance_break_2020_type"] = {
        "reps": reps,
        "false_missing_mechanism_rate": round(s06_false_missing / reps, 4),
        "false_missing_mechanism_wilson": wilson_ci95(s06_false_missing, reps),
        "correctly_attributed_nuisance_or_varbreak_rate": round(s06_var_break / reps, 4),
    }

    # --- S07: Incorrect noise specification (1.35x noise SDs & heavy tails t_3, correct H_SUPPLY_NEWS mechanism) ---
    s07_false_scale, s07_false_t3 = 0, 0
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 700 + r)
        sc_noise = {k: v * 1.35 for k, v in h_sup.scm.noise_sd.items()}
        df_sc = h_sup.scm.simulate(n, rng, observed_vars=obs_panel, noise_sd_overrides=sc_noise)
        d_sc = diagnose_model_inadequacy(df_sc, obs_panel, cand_moms, candidate_free_corr_fn=free_fns)
        if d_sc["structural_mechanism_inadequacy_suspected"]:
            s07_false_scale += 1

        # Heavy-tailed Student-t(df=3) innovations with exact H_SUPPLY_NEWS edges
        z_t = rng.standard_t(3, size=n) / math.sqrt(3.0)
        us_t = rng.standard_t(3, size=n) / math.sqrt(3.0)
        oil_t = 0.85 * z_t + 0.60 * us_t + 0.55 * rng.standard_t(3, size=n) / math.sqrt(3.0)
        df_t = pd.DataFrame({
            "real_oil": oil_t,
            "oil_prod": -0.50 * oil_t + 0.60 * rng.standard_t(3, size=n) / math.sqrt(3.0),
            "oil_stocks": 0.55 * oil_t + 0.60 * rng.standard_t(3, size=n) / math.sqrt(3.0),
            "world_ip": -0.45 * oil_t + 0.60 * rng.standard_t(3, size=n) / math.sqrt(3.0),
            "cpi": 0.42 * oil_t + 0.55 * rng.standard_t(3, size=n) / math.sqrt(3.0),
        })
        d_t = diagnose_model_inadequacy(df_t, obs_panel, cand_moms, candidate_free_corr_fn=free_fns)
        if d_t["structural_mechanism_inadequacy_suspected"]:
            s07_false_t3 += 1
    results["S07_incorrect_noise_scale_and_heavy_tails"] = {
        "reps": reps,
        "noise_scale_false_missing_rate": round(s07_false_scale / reps, 4),
        "heavy_tails_false_missing_rate": round(s07_false_t3 / reps, 4),
        "combined_false_missing_rate": round((s07_false_scale + s07_false_t3) / (2 * reps), 4),
        "combined_wilson": wilson_ci95(s07_false_scale + s07_false_t3, 2 * reps),
    }

    # --- S08: Observational equivalence on (real_oil, cpi) alone (unobserved demand confounder) ---
    s08_abstain = 0
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 800 + r)
        df_oe = h_dem.scm.simulate(n, rng, observed_vars=["real_oil", "cpi"])
        g_oe = CausalGraphSpec("S08_ObsEquiv", "real_oil", "cpi", ["real_oil", "cpi"], ["u_demand"], [("u_demand", "real_oil"), ("u_demand", "cpi"), ("real_oil", "cpi")])
        out = run_epistemic_causal_audit(df_oe, "cpi", "real_oil", g_oe, "observational_only", sesoi_raw=sesoi_raw, scope=dev_scope)
        if out["verdict"]["verdict_status"] == VerdictStatus.CAUSAL_EFFECT_NOT_IDENTIFIED.value:
            s08_abstain += 1
    results["S08_observational_equivalence_price_cpi"] = {
        "reps": reps,
        "abstention_rate": round(s08_abstain / reps, 4),
        "abstention_wilson": wilson_ci95(s08_abstain, reps),
    }

    # --- S09: Invalid experimental assumptions (fragile contaminated proxy vs robust inventories+world_ip) ---
    exp_proxy_fragile = CandidateExperiment(
        experiment_id="OPT_PROXY_FRAGILE",
        name="High-frequency proxy (potentially demand-contaminated)",
        kind=ExperimentKind.NATURAL_EXPERIMENT_IV,
        description="Add z_opec to (real_oil, cpi) with uncertain exclusion.",
        observed_variables_after=["real_oil", "cpi", "z_opec"],
        sample_size_n=90,
        feasibility=ExperimentFeasibility.MEDIUM,
        cost_score=0.40,
        assumption_items=[
            ExperimentAssumptionItem(
                assumption_id="A_OPEC_NO_DEMAND_INFO",
                description="OPEC surprises contain zero global-demand news contamination.",
                prior_prob_holds=0.40,
                failure_mode="demand_info_contamination",
                violation_edge_sd={("u_demand", "z_opec"): 0.75, ("z_opec", "cpi"): 0.55},
            )
        ],
    )
    exp_inv_act_robust = CandidateExperiment(
        experiment_id="OPT_INVENTORIES_ACTIVITY",
        name="Observe oil inventories + global industrial production",
        kind=ExperimentKind.ADDITIONAL_OBSERVABLE,
        description="Jointly observe oil_stocks and world_ip alongside (real_oil, cpi).",
        observed_variables_after=["real_oil", "cpi", "oil_stocks", "world_ip"],
        sample_size_n=90,
        feasibility=ExperimentFeasibility.HIGH,
        cost_score=0.35,
        assumption_items=[
            ExperimentAssumptionItem(
                assumption_id="A_MACRO_MEAS",
                description="Reliable monthly macro measurement of inventories and world IP.",
                prior_prob_holds=0.92,
                failure_mode="measurement_noise",
                violation_distortion_sd=0.15,
            )
        ],
    )
    exp_more_obs = CandidateExperiment(
        experiment_id="OPT_MORE_PRICE_CPI",
        name="Collect more (real_oil, cpi) observations only",
        kind=ExperimentKind.MORE_OBSERVATIONAL_DATA,
        description="More observational data on existing (real_oil, cpi).",
        observed_variables_after=["real_oil", "cpi"],
        sample_size_n=90,
        feasibility=ExperimentFeasibility.HIGH,
        cost_score=0.20,
    )

    s09_design_picked_robust = 0
    s09_aware_conf_wrong = 0
    s09_naive_conf_wrong = 0
    # Naive version (ignores assumption uncertainty: p_holds=1.0) for direct comparison!
    exp_proxy_naive = CandidateExperiment(
        experiment_id="OPT_PROXY_NAIVE",
        name="Proxy (naive p=1.0)",
        kind=ExperimentKind.NATURAL_EXPERIMENT_IV,
        description="Assumes exclusion holds with certainty.",
        observed_variables_after=["real_oil", "cpi", "z_opec"],
        sample_size_n=90,
        feasibility=ExperimentFeasibility.MEDIUM,
        cost_score=0.40,
        assumption_items=[ExperimentAssumptionItem("A_NAIVE", "Assumed certain", prior_prob_holds=1.0)],
    )
    two_hyps = [h_sup, h_dem]
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 900 + r)
        des = design_assumption_aware_experiments(
            two_hyps, ["real_oil", "cpi"], [exp_proxy_fragile, exp_inv_act_robust, exp_more_obs],
            n_mc_outer=28, n_param_inner=24, seed=base_seed + 950 + r, is_hypothetical_parameterization=True,
        )
        if des["recommended_experiment_id"] == "OPT_INVENTORIES_ACTIVITY":
            s09_design_picked_robust += 1
        # Simulate world where truth is H_GLOBAL_DEMAND AND z_opec is severely contaminated by u_demand!
        # u_demand -> z_opec (+0.85) makes z_opec correlate strongly with real_oil just like H_SUPPLY_NEWS!
        df_contam = h_dem.scm.simulate(
            120, rng, observed_vars=["real_oil", "cpi", "z_opec", "oil_stocks", "world_ip"],
            extra_edges={("u_demand", "z_opec"): 0.85},
        )
        # Update under assumption-aware chosen experiment vs naive fragile proxy
        chosen = exp_inv_act_robust if des["recommended_experiment_id"] == "OPT_INVENTORIES_ACTIVITY" else exp_proxy_fragile
        upd_aware = update_hypotheses_sequentially(two_hyps, {"H_SUPPLY_NEWS": 0.5, "H_GLOBAL_DEMAND": 0.5}, chosen, df_contam, seed=base_seed + 970 + r)
        if upd_aware["updated_posteriors"]["H_SUPPLY_NEWS"] >= 0.95:
            s09_aware_conf_wrong += 1

        upd_naive = update_hypotheses_sequentially(two_hyps, {"H_SUPPLY_NEWS": 0.5, "H_GLOBAL_DEMAND": 0.5}, exp_proxy_naive, df_contam, seed=base_seed + 970 + r)
        if upd_naive["updated_posteriors"]["H_SUPPLY_NEWS"] >= 0.95:
            s09_naive_conf_wrong += 1

    results["S09_invalid_experimental_assumptions"] = {
        "reps": reps,
        "robust_option_selected_rate": round(s09_design_picked_robust / reps, 4),
        "assumption_aware_confident_wrong_rate": round(s09_aware_conf_wrong / reps, 4),
        "assumption_aware_confident_wrong_wilson": wilson_ci95(s09_aware_conf_wrong, reps),
        "naive_assumption_blind_confident_wrong_rate": round(s09_naive_conf_wrong / reps, 4),
    }

    # --- S10: Sequential evidence delivery + duplicate-data guard + genuine omitted structural path ---
    s10_dup_rejected, s10_seq_correct, s10_omit_detected = 0, 0, 0
    for r in range(reps):
        rng = np.random.default_rng(base_seed + 1000 + r)
        # True world: H_SUPPLY_NEWS
        df_r1 = h_sup.scm.simulate(90, rng, observed_vars=["real_oil", "cpi", "oil_stocks", "world_ip"])
        u1 = update_hypotheses_sequentially(
            hyps, {h.hypothesis_id: 0.25 for h in hyps}, exp_inv_act_robust, df_r1, seed=base_seed + 1050 + r,
        )
        # Re-deliver exact same dataset -> MUST be rejected!
        u_dup = update_hypotheses_sequentially(
            hyps, u1["updated_posteriors"], exp_inv_act_robust, df_r1,
            seen_dataset_fingerprints=u1["seen_dataset_fingerprints"], seed=base_seed + 1060 + r,
        )
        if u_dup["duplicate_evidence_rejected"]:
            s10_dup_rejected += 1
        # Deliver fresh round 2 (OPEC proxy with valid exclusion!)
        exp_proxy_valid = CandidateExperiment(
            "OPT_PROXY_VALID", "Validated OPEC proxy", ExperimentKind.NATURAL_EXPERIMENT_IV,
            "", ["real_oil", "cpi", "z_opec"], sample_size_n=90,
            assumption_items=[ExperimentAssumptionItem("A_VAL", "Validated", prior_prob_holds=0.95)],
        )
        df_r2 = h_sup.scm.simulate(90, rng, observed_vars=["real_oil", "cpi", "z_opec"])
        u2 = update_hypotheses_sequentially(
            hyps, u1["updated_posteriors"], exp_proxy_valid, df_r2,
            seen_dataset_fingerprints=u1["seen_dataset_fingerprints"], seed=base_seed + 1070 + r,
        )
        if u2["top_hypothesis_id"] in ("H_SUPPLY_NEWS", "H_SIMULTANEOUS_SUPPLY_DEMAND"):
            s10_seq_correct += 1

        # Genuine omitted structural mechanism: strong direct negative oil_prod -> cpi (-0.95) & oil_stocks -> world_ip (+0.85)
        # violating every hypothesis DAG in the 4-model library!
        df_omit = h_sup.scm.simulate(
            n, rng, observed_vars=obs_panel,
            extra_edges={("oil_prod", "cpi"): -0.95, ("oil_stocks", "world_ip"): 0.85},
        )
        d_om = diagnose_model_inadequacy(df_omit, obs_panel, cand_moms, candidate_free_corr_fn=free_fns)
        if d_om["structural_mechanism_inadequacy_suspected"]:
            s10_omit_detected += 1

    results["S10_sequential_evidence_and_omitted_path"] = {
        "reps": reps,
        "duplicate_rejection_rate": round(s10_dup_rejected / reps, 4),
        "sequential_top_in_supply_family_rate": round(s10_seq_correct / reps, 4),
        "genuine_omitted_path_detection_rate": round(s10_omit_detected / reps, 4),
        "genuine_omitted_path_wilson": wilson_ci95(s10_omit_detected, reps),
    }

    return results


# ---------------------------------------------------------------------------
# 3. Empirical Känzig (2021) Dynamic Oil Reference (Directive §18)
# ---------------------------------------------------------------------------

def _load_kaenzig_monthly(data_dir: Path) -> pd.DataFrame:
    """Load verbatim CC BY 4.0 Känzig (2021) VARdata.xlsx & oilSupplyNewsShocks_2025M12.xlsx."""
    vd = pd.read_excel(data_dir / "VARdata.xlsx", sheet_name="Monthly")
    sh = pd.read_excel(data_dir / "oilSupplyNewsShocks_2025M12.xlsx", sheet_name="Monthly")

    vd_date_col = vd.columns[0]
    sh_date_col = sh.columns[0]
    vd["ym"] = pd.to_datetime(vd[vd_date_col].astype(str).str.replace("M", "-"), format="%Y-%m", errors="coerce")
    sh["ym"] = pd.to_datetime(sh[sh_date_col].astype(str).str.replace("M", "-"), format="%Y-%m", errors="coerce")
    vd = vd.dropna(subset=["ym"]).copy()
    sh = sh.dropna(subset=["ym"]).copy()

    # Identify proxy column ("Oil supply surprise series")
    proxy_col = [c for c in sh.columns if "surprise" in str(c).lower()][0]
    sh = sh[["ym", proxy_col]].rename(columns={proxy_col: "z_opec"})

    df = pd.merge(vd, sh, on="ym", how="left").sort_values("ym").reset_index(drop=True)
    df["z_opec"] = pd.to_numeric(df["z_opec"], errors="coerce").fillna(0.0)
    # Construct log-level VAR variables matching Känzig (2021)
    df["real_oil"] = 100.0 * np.log(pd.to_numeric(df["POIL"], errors="coerce") / pd.to_numeric(df["CPI"], errors="coerce"))
    df["oil_prod"] = 100.0 * np.log(pd.to_numeric(df["OILPROD"], errors="coerce"))
    df["oil_stocks"] = 100.0 * np.log(pd.to_numeric(df["OILSTOCKS"], errors="coerce"))
    df["world_ip"] = 100.0 * np.log(pd.to_numeric(df["WORLDIP"], errors="coerce"))
    df["us_ip"] = 100.0 * np.log(pd.to_numeric(df["IP"], errors="coerce"))
    df["cpi"] = 100.0 * np.log(pd.to_numeric(df["CPI"], errors="coerce"))
    return df[["ym", "real_oil", "oil_prod", "oil_stocks", "world_ip", "us_ip", "cpi", "z_opec"]].dropna()


def _estimate_proxy_svar_spec(
    df: pd.DataFrame,
    start: str,
    end: str,
    p_lags: int = 12,
    censor_window: Optional[Tuple[str, str]] = None,
    boot_reps: int = 200,
    block_len: int = 24,
    seed: int = 2026,
) -> Dict[str, Any]:
    """Estimate 6-variable Proxy-SVAR(p) with BOTH conventional F and HC1 robust F
    plus moving-block bootstrap 90% CIs (Directive §18)."""
    sub = df[(df["ym"] >= pd.Timestamp(start)) & (df["ym"] <= pd.Timestamp(end))].copy().reset_index(drop=True)
    var_cols = ["real_oil", "oil_prod", "oil_stocks", "world_ip", "us_ip", "cpi"]
    Y = sub[var_cols].values
    z = sub["z_opec"].values.copy()
    if censor_window is not None:
        mask = (sub["ym"] >= pd.Timestamp(censor_window[0])) & (sub["ym"] <= pd.Timestamp(censor_window[1]))
        z[mask.values] = 0.0

    mod = VAR(Y)
    fit = mod.fit(maxlags=p_lags, trend="c")
    U = fit.resid  # (T - p, 6)
    z_eff = z[p_lags:]
    T_eff = len(U)

    # First stage: u_oil ~ const + z_eff (report BOTH conventional F and HC1 robust F!)
    X_fs = sm.add_constant(z_eff)
    fs_conv = sm.OLS(U[:, 0], X_fs).fit()
    fs_hc1 = sm.OLS(U[:, 0], X_fs).fit(cov_type="HC1")
    f_conv = float(fs_conv.fvalue)
    f_hc1 = float(fs_hc1.tvalues[1] ** 2)

    # Impact column normalized to +10% real oil price
    cov_uz = np.cov(U.T, z_eff, bias=True)[:6, 6]
    b1 = (cov_uz / cov_uz[0]) * 10.0

    # Companion-form IRF up to h = 24
    ma_mats = fit.ma_rep(maxn=24)  # (25, 6, 6)
    irf = np.array([ma_mats[h] @ b1 for h in range(25)])  # (25, 6)

    # Moving-block bootstrap (block_len=24) for 90% bands
    rng = np.random.default_rng(seed)
    n_blocks = int(math.ceil(T_eff / block_len))
    irf_boots = np.zeros((boot_reps, 25, 6))
    for b in range(boot_reps):
        starts = rng.integers(0, max(1, T_eff - block_len + 1), size=n_blocks)
        idx = np.concatenate([np.arange(s, min(T_eff, s + block_len)) for s in starts])[:T_eff]
        Ub = U[idx]
        zb = z_eff[idx]
        c_b = np.cov(Ub.T, zb, bias=True)[:6, 6]
        if abs(c_b[0]) < 1e-8:
            irf_boots[b] = irf
            continue
        b1_b = (c_b / c_b[0]) * 10.0
        irf_boots[b] = np.array([ma_mats[h] @ b1_b for h in range(25)])

    def _peak_info(col_idx: int, sign: int) -> Dict[str, Any]:
        vals = irf[:, col_idx]
        h_pk = int(np.argmax(vals) if sign > 0 else np.argmin(vals))
        lo = float(np.percentile(irf_boots[:, h_pk, col_idx], 5.0))
        hi = float(np.percentile(irf_boots[:, h_pk, col_idx], 95.0))
        return {
            "peak_horizon_m": h_pk,
            "peak_estimate": round(float(vals[h_pk]), 4),
            "h12_estimate": round(float(vals[12]), 4),
            "peak_ci90_mbb": [round(lo, 4), round(hi, 4)],
        }

    return {
        "sample": f"{start}_to_{end}" + (f"_censored_{censor_window[0]}_{censor_window[1]}" if censor_window else ""),
        "T_effective": int(T_eff),
        "f_stat_conventional": round(f_conv, 3),
        "f_stat_hc1_robust": round(f_hc1, 3),
        "weak_by_hc1_f10": bool(f_hc1 < 10.0),
        "weak_by_conv_f10": bool(f_conv < 10.0),
        "cpi": _peak_info(5, +1),
        "us_ip": _peak_info(4, -1),
        "oil_prod": _peak_info(1, -1),
        "oil_stocks": _peak_info(2, +1),
        "world_ip": _peak_info(3, -1),
    }


def run_empirical_kaenzig_integration(data_dir: Path) -> Dict[str, Any]:
    """Run qualified Känzig (2021) approximate replication + pre-2000 prior -> post-2000 sequential update."""
    df = _load_kaenzig_monthly(data_dir)
    specs = {
        "baseline_1974_2017": _estimate_proxy_svar_spec(df, "1974-01", "2017-12"),
        "m6_sample_1975_2017": _estimate_proxy_svar_spec(df, "1975-01", "2017-12"),
        "pre_covid_1974_2019": _estimate_proxy_svar_spec(df, "1974-01", "2019-12"),
        "full_1974_2025": _estimate_proxy_svar_spec(df, "1974-01", "2025-12"),
        "full_1974_2025_covid_censored": _estimate_proxy_svar_spec(df, "1974-01", "2025-12", censor_window=("2020-03", "2021-12")),
        "pre_2000_prior_window": _estimate_proxy_svar_spec(df, "1975-01", "1999-12"),
    }

    # Calibrate bounded hypothesis library strictly on pre-2000 data (no look-ahead!)
    pre = specs["pre_2000_prior_window"]
    prior_cal = {
        "cpi_per_10pct_oil_supply": max(0.15, min(0.80, float(pre["cpi"]["h12_estimate"]))),
        "ip_per_10pct_oil_supply": min(-0.15, max(-1.20, float(pre["us_ip"]["h12_estimate"]))),
        "prod_per_10pct_oil_supply": min(-0.10, max(-1.00, float(pre["oil_prod"]["h12_estimate"]))),
        "stocks_per_10pct_oil_supply": max(0.10, min(1.00, float(pre["oil_stocks"]["h12_estimate"]))),
    }
    hyps = build_oil_hypothesis_library(prior_cal)

    # Extract standardized 12-month changes on held-out post-2000 windows for sequential update + inadequacy audit
    df_diff = df.copy()
    for col in ["real_oil", "oil_prod", "oil_stocks", "world_ip", "us_ip", "cpi"]:
        df_diff[col] = df[col] - df[col].shift(12)
    df_diff = df_diff.dropna().reset_index(drop=True)
    # Standardize using pre-2000 mean/SD ONLY (strict no-leakage scaling!)
    pre_d = df_diff[df_diff["ym"] <= pd.Timestamp("1999-12-31")]
    for col in ["real_oil", "oil_prod", "oil_stocks", "world_ip", "us_ip", "cpi", "z_opec"]:
        mu_p = float(pre_d[col].mean())
        sd_p = max(float(pre_d[col].std()), 1e-6)
        df_diff[col] = (df_diff[col] - mu_p) / sd_p

    post_pre_covid = df_diff[(df_diff["ym"] >= pd.Timestamp("2000-01-01")) & (df_diff["ym"] <= pd.Timestamp("2019-12-31"))]
    post_full = df_diff[df_diff["ym"] >= pd.Timestamp("2000-01-01")]

    emp_scope = Scope(
        population_or_economy="US_and_global_oil_market",
        time_period="2000M01-2025M12_held_out_from_1975-1999_priors",
        institutional_regime="global_crude_market_OPEC_announcements_current_vintage",
        data_provenance="empirical_observed",
        limitations=(
            "Uses current-vintage VARdata.xlsx (approximate, not exact, replication of Känzig 2021).",
            "Monthly 12M differences carry strong serial dependence; N_eff tempering applied.",
            "Exclusion of OPEC demand-information effects remains untestable from aggregate macro series alone.",
        ),
    )

    exp_inv_act = CandidateExperiment(
        "EMP_ROUND1_INVENTORIES_ACTIVITY",
        "Held-out 2000-2019 oil stocks + global activity + oil price + CPI",
        ExperimentKind.ADDITIONAL_OBSERVABLE,
        "Sequential round 1 on held-out pre-COVID post-2000 data.",
        observed_variables_after=["real_oil", "oil_stocks", "world_ip", "cpi"],
        sample_size_n=len(post_pre_covid),
        feasibility=ExperimentFeasibility.HIGH,
        assumption_items=[ExperimentAssumptionItem("A_EMP_MEAS", "Current-vintage macro measurement", prior_prob_holds=0.90)],
    )
    exp_proxy_post = CandidateExperiment(
        "EMP_ROUND2_OPEC_PROXY_2000_2025",
        "Held-out 2000-2025 OPEC proxy + oil price + CPI (uncertain post-2020 exclusion)",
        ExperimentKind.NATURAL_EXPERIMENT_IV,
        "Sequential round 2 adding OPEC proxy with explicit assumption uncertainty.",
        observed_variables_after=["real_oil", "cpi", "z_opec"],
        sample_size_n=len(post_full),
        feasibility=ExperimentFeasibility.MEDIUM,
        assumption_items=[
            ExperimentAssumptionItem(
                "A_KAENZIG_NO_DEMAND_CONTAM",
                "OPEC announcements free of demand-information effects and post-2020 regime distortion",
                prior_prob_holds=0.65,
                failure_mode="demand_info_or_pandemic_regime",
                violation_edge_sd={("u_demand", "z_opec"): 0.45},
            )
        ],
    )

    upd1 = update_hypotheses_sequentially(
        hyps, {h.hypothesis_id: 0.25 for h in hyps}, exp_inv_act, post_pre_covid, seed=2026, scope=emp_scope
    )
    upd2 = update_hypotheses_sequentially(
        hyps, upd1["updated_posteriors"], exp_proxy_post, post_full,
        seen_dataset_fingerprints=upd1["seen_dataset_fingerprints"], seed=2027, scope=emp_scope,
    )

    # Also run full M7 causal audit on 12M LP-IV (1983-2019) for CPI & US IP using z_opec
    lp_df = df.copy()
    lp_df["d_cpi_12"] = lp_df["cpi"].shift(-12) - lp_df["cpi"].shift(1)
    lp_df["d_ip_12"] = lp_df["us_ip"].shift(-12) - lp_df["us_ip"].shift(1)
    lp_df["d_oil"] = lp_df["real_oil"] - lp_df["real_oil"].shift(1)
    lp_sub = lp_df[(lp_df["ym"] >= pd.Timestamp("1983-04-01")) & (lp_df["ym"] <= pd.Timestamp("2019-12-31"))].dropna()
    g_lp = CausalGraphSpec(
        "Kaenzig_LPIV_12M", "d_oil", "d_cpi_12",
        ["z_opec", "d_oil", "d_cpi_12"], ["u_global_demand"],
        [("z_opec", "d_oil"), ("u_global_demand", "d_oil"), ("u_global_demand", "d_cpi_12"), ("d_oil", "d_cpi_12")],
        instruments=["z_opec"],
        institutional_assumptions=["opec_announcement_high_frequency_window"],
    )
    ts_lp = TimingSpec(treatment_lag=0, is_time_series=True)
    lp_cpi_audit = run_epistemic_causal_audit(
        lp_sub, "d_cpi_12", "d_oil", g_lp, "instrumental_variable",
        instrument_cols=["z_opec"], timing_spec=ts_lp, sesoi_raw=0.015,
        scope=emp_scope, causal_claim="12-month headline CPI response per +1% real oil price (Känzig LP-IV 1983-2019)",
    )

    return {
        "replication_qualification": "APPROXIMATE_REPLICATION_CURRENT_VINTAGE_DATA",
        "proxy_svar_specifications": specs,
        "pre_2000_prior_calibration": prior_cal,
        "sequential_post_2000_round1_2000_2019": upd1,
        "sequential_post_2000_round2_2000_2025": upd2,
        "lp_iv_cpi_12m_audit_summary": {
            "verdict_status": lp_cpi_audit["verdict"]["verdict_status"],
            "effective_tier": lp_cpi_audit["verdict"]["effective_tier"],
            "estimation": lp_cpi_audit["estimation"],
            "load_bearing_assumptions": lp_cpi_audit["verdict"]["load_bearing_assumptions"],
        },
    }
