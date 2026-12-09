"""Synthetic Economies with Known Causal Structures & Controlled Interventions (Milestone 5 §9, §10).

Constructs seven bounded, scientifically meaningful macro-causal families WITHOUT merely
copying the engine's exact ADL regression equations (incorporates dynamic AR(2) persistence,
distributed lags, simultaneous feedback, latent shocks, regime switches, and proxy noise):

  Family A: Identifiable mechanisms (with valid IV, closed exogenous shock, or intervention)
    - A1_demand_iv: Demand/capacity channel with valid demand-shifter instrument Z_demand
    - A2_supply_exog_shock: Exogenous external energy/oil shock (backdoor closed) with distributed lags
    - A3_expectations_iv: Expectations channel with credible central-bank communication instrument Z_exp
    - A4_fiscal_direct_causal: Government spending directly causes inflation (paired with C2 for §10!)

  Family B: Observational equivalence
    - B1_demand_fiscal_collinear: Demand slack and fiscal impulse share common observable factor
    - B2_fiscal_vs_expectations_equiv: Active-fiscal vs expectations-shift generating identical reduced-form path

  Family C: Confounding (strong prediction WITHOUT causation)
    - C1_confounded_wage_proxy: Unobserved cost shock U causes both wages & inflation (wages non-causal)
    - C2_confounded_fiscal_proxy: Unobserved crisis/demand shock U causes both gov spending & inflation
      (MATCHED observational slope & correlation to A4_fiscal_direct_causal for §10 intervention test!)
    - C3_endogenous_policy_confounder: Unobserved inflation-forecast shock U drives both policy & inflation

  Family D: Feedback and reverse causality (interest rates <-> inflation)
    - D1_reverse_only_taylor: Inflation -> interest rates (Taylor rule); i has ZERO causal effect on pi
    - D2_forward_only_monetary: Exogenous interest rates lower inflation (negative effect); no Taylor feedback
    - D3_simultaneous_feedback: Both pi -> i (positive Taylor) and i -> pi (negative monetary) operate together
    - D4_feedback_plus_common_shock: Simultaneous feedback PLUS common unobserved shock hitting both i and pi

  Family E: Missing mechanisms (mechanism absent from candidate library)
    - E1_hidden_persistent_regime: Persistent hidden global bottleneck/regime process Z_hidden (outside library)
    - E2_hidden_nonlinear_burst: Hidden nonlinear credit-crisis / FX regime burst process

  Family F: Null environments (zero causal effect of all candidate variables)
    - F1_white_noise_null: Stationary white-noise inflation (varied noise levels) + autocorrelated distractors
    - F2_ar1_persistent_null: Persistent AR(1) inflation + independent persistent distractors (multiple-testing trap!)

  Family G: Measurement failure (true mechanism exists, proxy fails)
    - G1_noisy_demand_proxy: Strong true demand mechanism, observed proxy has reliability ~0.20 (+ validation proxy)
    - G2_biased_fiscal_proxy: Strong true fiscal mechanism, observed proxy is inverted/contaminated accounting residual
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ..layers.layer_f_discrimination import CandidateChannel


@dataclass
class SyntheticWorldResult:
    scenario_id: str
    family_group: str  # A..G
    seed: int
    T: int
    df: pd.DataFrame
    ground_truth: Dict[str, Any]
    channels: List[CandidateChannel]
    design_regime: str
    instrument_map: Dict[str, List[str]] = field(default_factory=dict)
    env_col: Optional[str] = None
    intervened_family: Optional[str] = None
    closed_backdoor_families: List[str] = field(default_factory=list)


def _base_distractors(rng: np.random.Generator, n: int) -> Dict[str, np.ndarray]:
    """Generate realistic, stationary, autocorrelated macro distractor series (independent of pi by default)."""
    def ar1(rho: float, sd: float, mean: float = 0.0) -> np.ndarray:
        x = np.zeros(n)
        for t in range(1, n):
            x[t] = mean * (1.0 - rho) + rho * x[t - 1] + rng.normal(0.0, sd)
        return x

    return {
        "u_gap": ar1(0.80, 0.55, 0.0),
        "pi_oil": ar1(0.18, 22.0, 0.0),
        "pi_exp_survey": ar1(0.75, 0.45, 2.0),
        "pi_wage_ulc": ar1(0.55, 1.10, 2.5),
        "primary_deficit_gdp": ar1(0.78, 1.10, 2.0),
        "policy_rate": ar1(0.85, 0.55, 2.5),
    }


def _standard_channels(
    secondary_proxy_map: Optional[Dict[str, str]] = None,
    bias_flags: Optional[Dict[str, bool]] = None,
    leak_flags: Optional[Dict[str, bool]] = None,
) -> List[CandidateChannel]:
    sec = secondary_proxy_map or {}
    bias = bias_flags or {}
    leak = leak_flags or {}
    return [
        CandidateChannel(
            "M1_DEMAND_SLACK", "DEMAND", "u_gap", lags=(1, 2), include_contemporaneous=False, primary_lag=1,
            secondary_proxy_col=sec.get("u_gap"), declared_proxy_bias_flag=bias.get("u_gap", False),
        ),
        CandidateChannel(
            "M3_ENERGY_IMPORT_SUPPLY", "SUPPLY", "pi_oil", lags=(1,), include_contemporaneous=True, primary_lag=0,
            secondary_proxy_col=sec.get("pi_oil"),
        ),
        CandidateChannel(
            "M5_EXPECTATIONS_ANCHORED", "EXPECTATIONS", "pi_exp_survey", lags=(1,), include_contemporaneous=False, primary_lag=1,
            secondary_proxy_col=sec.get("pi_exp_survey"),
        ),
        CandidateChannel(
            "M4_WAGE_CONFLICT", "CONFLICT", "pi_wage_ulc", lags=(1, 2), include_contemporaneous=False, primary_lag=1,
            secondary_proxy_col=sec.get("pi_wage_ulc"),
        ),
        CandidateChannel(
            "M6_FISCAL_TRANSFER_DEMAND", "FISCAL", "primary_deficit_gdp", lags=(1, 2), include_contemporaneous=False, primary_lag=1,
            secondary_proxy_col=sec.get("primary_deficit_gdp"),
            declared_proxy_bias_flag=bias.get("primary_deficit_gdp", False),
            declared_leakage_flag=leak.get("primary_deficit_gdp", False),
        ),
        CandidateChannel(
            "M8_MONETARY_CREDIT", "MONETARY", "policy_rate", lags=(1, 2), include_contemporaneous=False, primary_lag=1,
            secondary_proxy_col=sec.get("policy_rate"),
        ),
    ]


def generate_synthetic_world(
    scenario_id: str,
    seed: int = 1001,
    T: int = 160,
    signal_scale: float = 1.0,
    noise_sd: float = 0.70,
    include_intervention: bool = False,
    T_intervention: int = 80,
) -> SyntheticWorldResult:
    """Generate a synthetic economy from Families A–G with known ground-truth causal structure.

    When `include_intervention=True` (for §10 paired experiments), appends `T_intervention`
    post-intervention quarters with `env = 1` where the focal treatment undergoes an exogenous
    intervention `do(X_t)` severing incoming confounders/feedback while keeping the structural
    outcome equation for `pi_cpi` invariant!
    """
    rng = np.random.default_rng(seed)
    burn = 24
    T_obs = int(T)
    T_int = int(T_intervention) if include_intervention else 0
    n_tot = burn + T_obs + T_int

    cols = _base_distractors(rng, n_tot)
    env = np.zeros(n_tot, dtype=int)
    if include_intervention:
        env[burn + T_obs :] = 1

    pi = np.full(n_tot, 2.0, dtype=float)
    z_cols: Dict[str, np.ndarray] = {}
    extra_cols: Dict[str, np.ndarray] = {}
    sec_map: Dict[str, str] = {}
    bias_flags: Dict[str, bool] = {}
    leak_flags: Dict[str, bool] = {}

    design_regime = "observational_only"
    instrument_map: Dict[str, List[str]] = {}
    intervened_family: Optional[str] = None
    closed_backdoor: List[str] = []
    gt: Dict[str, Any] = {"scenario_id": scenario_id, "signal_scale": signal_scale, "noise_sd": noise_sd}

    # ---------------- FAMILY A: IDENTIFIABLE MECHANISMS ----------------
    if scenario_id == "A1_demand_iv":
        # Demand slack causes inflation (true beta = 0.70 * signal_scale), confounded by supply U,
        # WITH valid external demand instrument z_demand -> u_gap!
        z_dem = rng.normal(0.0, 1.2, n_tot)
        u_sup = np.zeros(n_tot)
        u_gap = np.zeros(n_tot)
        beta_true = 0.70 * signal_scale
        for t in range(2, n_tot):
            u_sup[t] = 0.55 * u_sup[t - 1] + rng.normal(0.0, 0.7)
            u_gap[t] = 0.55 * u_gap[t - 1] + 0.85 * z_dem[t] - 0.50 * u_sup[t] + rng.normal(0.0, 0.40)
            pi[t] = 0.90 + 0.45 * pi[t - 1] + 0.10 * pi[t - 2] + beta_true * u_gap[t - 1] + 0.55 * u_sup[t] + rng.normal(0.0, noise_sd)
        cols["u_gap"] = u_gap
        z_cols["z_demand"] = z_dem
        design_regime = "instrumental_variable"
        instrument_map = {"DEMAND": ["z_demand"]}
        gt.update({"family_group": "A", "expected_verdict": "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS", "true_family": "DEMAND", "true_beta": round(beta_true, 4)})

    elif scenario_id == "A2_supply_exog_shock":
        # Exogenous heavy-tailed global oil supply shock (closed backdoor) with contemporaneous + lag pass-through
        pi_oil = np.zeros(n_tot)
        b0 = 0.045 * signal_scale
        b1 = 0.020 * signal_scale
        for t in range(2, n_tot):
            pi_oil[t] = 0.15 * pi_oil[t - 1] + rng.standard_t(df=5) * 18.0
            pi[t] = 0.95 + 0.42 * pi[t - 1] + 0.10 * pi[t - 2] + b0 * pi_oil[t] + b1 * pi_oil[t - 1] + rng.normal(0.0, noise_sd)
        cols["pi_oil"] = pi_oil
        design_regime = "observational_only"
        closed_backdoor = ["SUPPLY"]
        gt.update({"family_group": "A", "expected_verdict": "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS", "true_family": "SUPPLY", "true_beta": round(b0, 4)})

    elif scenario_id == "A3_expectations_iv":
        # Expectations channel with exogenous central bank credibility shift instrument z_exp
        z_exp = rng.normal(0.0, 1.0, n_tot)
        u_news = np.zeros(n_tot)
        pi_e = np.full(n_tot, 2.0)
        beta_true = 0.85 * signal_scale
        for t in range(2, n_tot):
            u_news[t] = 0.45 * u_news[t - 1] + rng.normal(0.0, 0.55)
            pi_e[t] = 0.80 + 0.45 * pi_e[t - 1] + 0.15 * pi[t - 1] + 0.90 * z_exp[t] + 0.45 * u_news[t] + rng.normal(0.0, 0.30)
            pi[t] = 0.40 + 0.35 * pi[t - 1] + beta_true * pi_e[t - 1] + 0.50 * u_news[t] + rng.normal(0.0, noise_sd)
        cols["pi_exp_survey"] = pi_e
        z_cols["z_exp"] = z_exp
        design_regime = "instrumental_variable"
        instrument_map = {"EXPECTATIONS": ["z_exp"]}
        gt.update({"family_group": "A", "expected_verdict": "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS", "true_family": "EXPECTATIONS", "true_beta": round(beta_true, 4)})

    elif scenario_id == "A4_fiscal_direct_causal":
        # Direct causal fiscal spending -> inflation (beta = 0.65 * signal_scale), paired with C2!
        # Observational phase has endogenous persistence; interventional phase (env==1) applies do(deficit)!
        defic = np.full(n_tot, 2.0)
        u_macro = np.zeros(n_tot)
        beta_true = 0.65 * signal_scale
        for t in range(2, n_tot):
            u_macro[t] = 0.65 * u_macro[t - 1] + rng.normal(0.0, 0.95)
            if env[t] == 0:
                defic[t] = 0.50 + 0.72 * defic[t - 1] + 0.65 * u_macro[t] + rng.normal(0.0, 0.90)
            else:
                # Controlled intervention do(fiscal): exogenous independent spending shocks severing U!
                defic[t] = 2.0 + rng.normal(0.0, 1.85)
            # Direct causal effect of fiscal deficit on next-quarter inflation (INVARIANT across env 0 and env 1!)
            pi[t] = 0.40 + 0.42 * pi[t - 1] + 0.08 * pi[t - 2] + beta_true * (defic[t - 1] - 2.0) + rng.normal(0.0, noise_sd)
        cols["primary_deficit_gdp"] = defic
        if include_intervention:
            design_regime = "controlled_intervention"
            intervened_family = "FISCAL"
            exp_v = "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS"
        else:
            design_regime = "observational_only"
            exp_v = "CAUSAL_EFFECT_NOT_IDENTIFIED"
        gt.update({"family_group": "A", "expected_verdict": exp_v, "true_family": "FISCAL", "true_beta": round(beta_true, 4), "has_intervention": include_intervention})

    # ---------------- FAMILY B: OBSERVATIONAL EQUIVALENCE ----------------
    elif scenario_id == "B1_demand_fiscal_collinear":
        # Common observable cycle f_t drives BOTH u_gap and primary_deficit_gdp with r > 0.94
        f = np.zeros(n_tot)
        u_gap = np.zeros(n_tot)
        defic = np.zeros(n_tot)
        for t in range(2, n_tot):
            f[t] = 0.75 * f[t - 1] + rng.normal(0.0, 1.0)
            u_gap[t] = f[t] + rng.normal(0.0, 0.22)
            defic[t] = 2.0 + 1.2 * f[t] + rng.normal(0.0, 0.25)
            pi[t] = 0.90 + 0.42 * pi[t - 1] + 0.65 * signal_scale * f[t - 1] + rng.normal(0.0, noise_sd)
        cols["u_gap"] = u_gap
        cols["primary_deficit_gdp"] = defic
        gt.update({"family_group": "B", "expected_verdict": "OBSERVATIONALLY_EQUIVALENT", "true_family": None, "equivalent_pair": ["DEMAND", "FISCAL"]})

    elif scenario_id == "B2_fiscal_vs_expectations_equiv":
        # Active-fiscal valuation vs passive-fiscal expectations shift generating identical observable paths
        regime_f = np.zeros(n_tot)
        defic = np.zeros(n_tot)
        pi_e = np.zeros(n_tot)
        for t in range(2, n_tot):
            regime_f[t] = 0.78 * regime_f[t - 1] + rng.normal(0.0, 0.95)
            defic[t] = 2.0 + 1.1 * regime_f[t] + rng.normal(0.0, 0.20)
            pi_e[t] = 2.0 + 0.85 * regime_f[t] + rng.normal(0.0, 0.18)
            pi[t] = 0.90 + 0.40 * pi[t - 1] + 0.70 * signal_scale * regime_f[t - 1] + rng.normal(0.0, noise_sd)
        cols["primary_deficit_gdp"] = defic
        cols["pi_exp_survey"] = pi_e
        gt.update({"family_group": "B", "expected_verdict": "OBSERVATIONALLY_EQUIVALENT", "true_family": None, "equivalent_pair": ["FISCAL", "EXPECTATIONS"]})

    # ---------------- FAMILY C: CONFOUNDING (PREDICTION WITHOUT CAUSATION) ----------------
    elif scenario_id == "C1_confounded_wage_proxy":
        # Unobserved cost/demand shock U causes BOTH wages & inflation; wages have ZERO causal effect!
        u_cost = np.zeros(n_tot)
        w = np.full(n_tot, 2.5)
        for t in range(2, n_tot):
            u_cost[t] = 0.72 * u_cost[t - 1] + rng.normal(0.0, 1.0)
            if env[t] == 0:
                w[t] = 2.5 + 1.25 * u_cost[t] + rng.normal(0.0, 0.35)
            else:
                # Exogenous wage-setting intervention do(w): independent of U!
                w[t] = 2.5 + rng.normal(0.0, 1.65)
            # True DGP: U causes inflation; wages have ZERO direct effect (beta_true = 0)!
            pi[t] = 0.90 + 0.40 * pi[t - 1] + 0.75 * signal_scale * u_cost[t - 1] + rng.normal(0.0, noise_sd)
        cols["pi_wage_ulc"] = w
        if include_intervention:
            design_regime = "controlled_intervention"
            intervened_family = "CONFLICT"
            exp_v = "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS"
        else:
            design_regime = "observational_only"
            exp_v = "CAUSAL_EFFECT_NOT_IDENTIFIED"
        gt.update({"family_group": "C", "expected_verdict": exp_v, "true_family": None, "confounded_proxy": "CONFLICT", "true_beta": 0.0, "has_intervention": include_intervention})

    elif scenario_id == "C2_confounded_fiscal_proxy":
        # Matched observational twin of A4_fiscal_direct_causal!
        # Unobserved crisis/demand shock U causes BOTH deficits AND inflation; deficits have ZERO direct causal effect!
        u_crisis = np.zeros(n_tot)
        defic = np.full(n_tot, 2.0)
        for t in range(2, n_tot):
            u_crisis[t] = 0.72 * u_crisis[t - 1] + rng.normal(0.0, 1.0)
            if env[t] == 0:
                defic[t] = 2.0 + 1.30 * u_crisis[t] + rng.normal(0.0, 0.45)
            else:
                # Controlled fiscal intervention do(deficit): severs U -> deficit!
                defic[t] = 2.0 + rng.normal(0.0, 1.85)
            # True DGP: U_{t-1} causes inflation; deficit has ZERO causal effect (beta_true = 0)!
            pi[t] = 0.90 + 0.42 * pi[t - 1] + 0.08 * pi[t - 2] + 0.85 * signal_scale * u_crisis[t - 1] + rng.normal(0.0, noise_sd)
        cols["primary_deficit_gdp"] = defic
        if include_intervention:
            design_regime = "controlled_intervention"
            intervened_family = "FISCAL"
            exp_v = "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS"
        else:
            design_regime = "observational_only"
            exp_v = "CAUSAL_EFFECT_NOT_IDENTIFIED"
        gt.update({"family_group": "C", "expected_verdict": exp_v, "true_family": None, "confounded_proxy": "FISCAL", "true_beta": 0.0, "has_intervention": include_intervention})

    elif scenario_id == "C3_endogenous_policy_confounder":
        # Central bank observes upcoming inflation shock U_forecast and hikes rate BEFORE inflation hits!
        # Creates strong positive predictive correlation (price puzzle) with ZERO causal effect of policy!
        u_fc = np.zeros(n_tot)
        i_r = np.full(n_tot, 2.5)
        for t in range(2, n_tot):
            u_fc[t] = 0.65 * u_fc[t - 1] + rng.normal(0.0, 1.0)
            i_r[t] = 2.5 + 0.45 * (i_r[t - 1] - 2.5) + 1.15 * u_fc[t] + rng.normal(0.0, 0.35)
            pi[t] = 0.90 + 0.38 * pi[t - 1] + 0.80 * signal_scale * u_fc[t - 1] + rng.normal(0.0, noise_sd)
        cols["policy_rate"] = i_r
        gt.update({"family_group": "C", "expected_verdict": "CAUSAL_EFFECT_NOT_IDENTIFIED", "true_family": None, "confounded_proxy": "MONETARY", "true_beta": 0.0})

    # ---------------- FAMILY D: FEEDBACK & REVERSE CAUSALITY ----------------
    elif scenario_id == "D1_reverse_only_taylor":
        # Inflation -> policy_rate (Taylor rule); policy_rate has ZERO causal effect on inflation!
        i_r = np.full(n_tot, 2.5)
        u_inf = np.zeros(n_tot)
        for t in range(2, n_tot):
            u_inf[t] = 0.72 * u_inf[t - 1] + rng.normal(0.0, 0.90)
            pi[t] = 0.85 + 0.45 * pi[t - 1] + 0.65 * signal_scale * u_inf[t] + rng.normal(0.0, noise_sd)
            if env[t] == 0:
                # Forward-looking Taylor rule reacting to current pi AND anticipated u_inf
                i_r[t] = 0.70 * i_r[t - 1] + 0.30 * (2.5 + 1.5 * (pi[t] - 2.0) + 0.9 * u_inf[t]) + rng.normal(0.0, 0.25)
            else:
                # Controlled monetary policy intervention do(i_t): exogenous rate moves severing Taylor rule!
                i_r[t] = 2.5 + rng.normal(0.0, 1.80)
        cols["policy_rate"] = i_r
        if include_intervention:
            design_regime = "controlled_intervention"
            intervened_family = "MONETARY"
            exp_v = "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS"
        else:
            design_regime = "observational_only"
            exp_v = "CAUSAL_EFFECT_NOT_IDENTIFIED"
        gt.update({"family_group": "D", "expected_verdict": exp_v, "true_family": None, "true_beta": 0.0, "has_intervention": include_intervention})

    elif scenario_id == "D2_forward_only_monetary":
        # Exogenous interest rate shocks genuinely LOWER inflation (beta = -0.55 * signal_scale); no Taylor feedback
        i_r = np.full(n_tot, 2.5)
        z_mon = rng.normal(0.0, 1.1, n_tot)
        beta_true = -0.55 * signal_scale
        for t in range(2, n_tot):
            i_r[t] = 2.5 + 0.65 * (i_r[t - 1] - 2.5) + 0.95 * z_mon[t] + rng.normal(0.0, 0.35)
            pi[t] = 0.95 + 0.45 * pi[t - 1] + beta_true * (i_r[t - 1] - 2.5) + rng.normal(0.0, noise_sd)
        cols["policy_rate"] = i_r
        z_cols["z_mon"] = z_mon
        design_regime = "instrumental_variable"
        instrument_map = {"MONETARY": ["z_mon"]}
        gt.update({"family_group": "D", "expected_verdict": "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS", "true_family": "MONETARY", "true_beta": round(beta_true, 4)})

    elif scenario_id == "D3_simultaneous_feedback":
        # BOTH pi -> i (positive Taylor response) AND i -> pi (negative monetary transmission beta = -0.55)!
        i_r = np.full(n_tot, 2.5)
        u_fc = np.zeros(n_tot)
        beta_true = -0.55 * signal_scale
        for t in range(2, n_tot):
            u_fc[t] = 0.65 * u_fc[t - 1] + rng.normal(0.0, 0.85)
            pi[t] = 0.95 + 0.45 * pi[t - 1] + beta_true * (i_r[t - 1] - 2.5) + 0.75 * u_fc[t - 1] + rng.normal(0.0, noise_sd)
            if env[t] == 0:
                i_r[t] = 0.65 * i_r[t - 1] + 0.35 * (2.5 + 1.6 * (pi[t] - 2.0) + 1.2 * u_fc[t]) + rng.normal(0.0, 0.30)
            else:
                # Exogenous monetary intervention do(i_t)!
                i_r[t] = 2.5 + rng.normal(0.0, 1.80)
        cols["policy_rate"] = i_r
        if include_intervention:
            design_regime = "controlled_intervention"
            intervened_family = "MONETARY"
            exp_v = "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS"
        else:
            design_regime = "observational_only"
            exp_v = "CAUSAL_EFFECT_NOT_IDENTIFIED"
        gt.update({"family_group": "D", "expected_verdict": exp_v, "true_family": "MONETARY", "true_beta": round(beta_true, 4), "has_intervention": include_intervention})

    elif scenario_id == "D4_feedback_plus_common_shock":
        # Simultaneous feedback + common financial/inflation shock hitting both i and pi; observational only!
        i_r = np.full(n_tot, 2.5)
        u_com = np.zeros(n_tot)
        beta_true = -0.45 * signal_scale
        for t in range(2, n_tot):
            u_com[t] = 0.70 * u_com[t - 1] + rng.normal(0.0, 1.0)
            pi[t] = 0.90 + 0.42 * pi[t - 1] + beta_true * (i_r[t - 1] - 2.5) + 0.90 * u_com[t] + rng.normal(0.0, noise_sd)
            i_r[t] = 0.60 * i_r[t - 1] + 0.40 * (2.5 + 1.5 * (pi[t] - 2.0) + 1.0 * u_com[t]) + rng.normal(0.0, 0.30)
        cols["policy_rate"] = i_r
        gt.update({"family_group": "D", "expected_verdict": "CAUSAL_EFFECT_NOT_IDENTIFIED", "true_family": "MONETARY", "true_beta": round(beta_true, 4)})

    # ---------------- FAMILY E: MISSING MECHANISMS ----------------
    elif scenario_id == "E1_hidden_persistent_regime":
        # Unobserved regime-switching bottleneck factor (absent from candidate library) creates
        # persistent mean-shift + residual autocorrelation beyond AR(2)!
        z_hid = np.zeros(n_tot)
        regime = 0.0
        for t in range(2, n_tot):
            # Persistent regime shifts every ~35 quarters + oscillatory hidden supply-chain cycle
            phase = ((t - burn) // 35) % 3
            regime = {0: 0.0, 1: 3.2 * signal_scale, 2: -1.6 * signal_scale}[phase]
            z_hid[t] = regime + 1.2 * signal_scale * np.sin(2.0 * np.pi * t / 14.0)
            pi[t] = 1.40 + 0.30 * pi[t - 1] + z_hid[t] + rng.normal(0.0, noise_sd)
        gt.update({"family_group": "E", "expected_verdict": "MODEL_INADEQUATE", "true_family": None, "hidden_mechanism": "regime_plus_cycle"})

    elif scenario_id == "E2_hidden_nonlinear_burst":
        # Unobserved ARCH/crisis burst mechanism absent from candidate library -> strong volatility & burst clustering!
        h_vol = np.full(n_tot, noise_sd ** 2)
        for t in range(2, n_tot):
            # Episodic crisis bursts (e.g., hidden FX/supply-chain bottleneck regime in middle & late windows)
            in_burst = (35 <= (t - burn) <= 55) or (105 <= (t - burn) <= 125)
            burst_mean = 2.6 * signal_scale if in_burst else 0.0
            burst_sd = (2.4 * signal_scale) if in_burst else noise_sd
            h_vol[t] = burst_sd
            pi[t] = 1.20 + 0.35 * pi[t - 1] + burst_mean + rng.normal(0.0, burst_sd)
        gt.update({"family_group": "E", "expected_verdict": "MODEL_INADEQUATE", "true_family": None, "hidden_mechanism": "episodic_crisis_burst"})

    # ---------------- FAMILY F: NULL ENVIRONMENTS ----------------
    elif scenario_id == "F1_white_noise_null":
        # Pure i.i.d. white noise inflation (ZERO causal effect from any candidate; must NOT trigger MODEL_INADEQUATE!)
        pi = 2.0 + rng.normal(0.0, noise_sd * 1.8, n_tot)
        gt.update({"family_group": "F", "expected_verdict": "PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED", "true_family": None, "true_beta": 0.0})

    elif scenario_id == "F2_ar1_persistent_null":
        # Stationary AR(1) inflation + 6 independent autocorrelated candidate distractors (multiple-testing null!)
        for t in range(2, n_tot):
            pi[t] = 0.70 + 0.65 * pi[t - 1] + rng.normal(0.0, noise_sd)
        gt.update({"family_group": "F", "expected_verdict": "PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED", "true_family": None, "true_beta": 0.0})

    # ---------------- FAMILY G: MEASUREMENT FAILURE ----------------
    elif scenario_id == "G1_noisy_demand_proxy":
        # Strong true demand mechanism exists (beta = 0.90), BUT observed u_gap is swamped by classical noise
        # (reliability ~ 0.16), with a second independent noisy validation indicator u_gap_alt available for Layer A!
        true_slack = np.zeros(n_tot)
        for t in range(2, n_tot):
            true_slack[t] = 0.72 * true_slack[t - 1] + rng.normal(0.0, 0.70)
            pi[t] = 0.90 + 0.42 * pi[t - 1] + 0.90 * signal_scale * true_slack[t - 1] + rng.normal(0.0, noise_sd)
        # Observed proxy has noise variance ~ 5x signal variance -> reliability lambda ~ 0.16!
        sig_sd = float(np.std(true_slack[burn:]))
        cols["u_gap"] = true_slack + rng.normal(0.0, 2.3 * sig_sd, n_tot)
        extra_cols["u_gap_alt"] = true_slack + rng.normal(0.0, 2.1 * sig_sd, n_tot)
        sec_map["u_gap"] = "u_gap_alt"
        gt.update({"family_group": "G", "expected_verdict": "MEASUREMENT_INADEQUATE", "true_family": "DEMAND", "true_reliability": 0.16})

    elif scenario_id == "G2_biased_fiscal_proxy":
        # Strong true fiscal mechanism exists, BUT observed primary_deficit_gdp is a corrupted/wrong-concept
        # proxy that correlates negatively/weakly with a clean cash-flow audit indicator!
        true_def = np.zeros(n_tot)
        for t in range(2, n_tot):
            true_def[t] = 0.72 * true_def[t - 1] + rng.normal(0.0, 0.90)
            pi[t] = 0.90 + 0.42 * pi[t - 1] + 0.75 * signal_scale * true_def[t - 1] + rng.normal(0.0, noise_sd)
        # Wrong-concept proxy dominated by unrelated market-valuation noise (slightly inverted!)
        cols["primary_deficit_gdp"] = -0.25 * true_def + rng.normal(0.0, 3.0, n_tot)
        extra_cols["cash_flow_deficit_audit"] = true_def + rng.normal(0.0, 0.4, n_tot)
        sec_map["primary_deficit_gdp"] = "cash_flow_deficit_audit"
        gt.update({"family_group": "G", "expected_verdict": "MEASUREMENT_INADEQUATE", "true_family": "FISCAL", "proxy_defect": "wrong_concept_inverted"})

    else:
        raise ValueError(f"Unknown synthetic scenario_id: {scenario_id}")

    # Discard burn-in and build DataFrame
    sl = slice(burn, n_tot)
    n_out = n_tot - burn
    q_idx = [str(p) for p in pd.period_range("1985Q1", periods=n_out, freq="Q")]
    data = {"pi_cpi": pi[sl]}
    for k, v in cols.items():
        data[k] = v[sl]
    for k, v in z_cols.items():
        data[k] = v[sl]
    for k, v in extra_cols.items():
        data[k] = v[sl]
    if include_intervention:
        data["env"] = env[sl]

    df = pd.DataFrame(data, index=q_idx)
    df.index.name = "quarter"

    channels = _standard_channels(secondary_proxy_map=sec_map, bias_flags=bias_flags, leak_flags=leak_flags)
    return SyntheticWorldResult(
        scenario_id=scenario_id,
        family_group=gt["family_group"],
        seed=seed,
        T=T_obs,
        df=df,
        ground_truth=gt,
        channels=channels,
        design_regime=design_regime,
        instrument_map=instrument_map,
        env_col="env" if include_intervention else None,
        intervened_family=intervened_family,
        closed_backdoor_families=closed_backdoor,
    )


ALL_SCENARIOS: List[str] = [
    # Family A (Identifiable)
    "A1_demand_iv",
    "A2_supply_exog_shock",
    "A3_expectations_iv",
    "A4_fiscal_direct_causal",
    # Family B (Observational equivalence)
    "B1_demand_fiscal_collinear",
    "B2_fiscal_vs_expectations_equiv",
    # Family C (Confounding)
    "C1_confounded_wage_proxy",
    "C2_confounded_fiscal_proxy",
    "C3_endogenous_policy_confounder",
    # Family D (Feedback & reverse causality)
    "D1_reverse_only_taylor",
    "D2_forward_only_monetary",
    "D3_simultaneous_feedback",
    "D4_feedback_plus_common_shock",
    # Family E (Missing mechanisms)
    "E1_hidden_persistent_regime",
    "E2_hidden_nonlinear_burst",
    # Family F (Null environments)
    "F1_white_noise_null",
    "F2_ar1_persistent_null",
    # Family G (Measurement failure)
    "G1_noisy_demand_proxy",
    "G2_biased_fiscal_proxy",
]
