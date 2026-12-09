"""Real-World Case Study: Oil Supply News vs. Global Demand (Milestone 6 §§15–19).

Uses Diego Känzig's (2021, AER) official published OPEC high-frequency futures-surprise
datasets (CC BY 4.0, github.com/dkaenzig/oilsupplynews) alongside US quarterly FRED/BEA
macro data (`research/milestone-5/data/processed/US_repaired_quarterly.csv`) to:
  1. Document exact provenance, licensing, units, sign conventions, and vintage revisions.
  2. Formally audit Känzig's published identification strategy with Milestone 6's
     SubstantiveIdentificationCertificate, AssumptionAuditReport, and DependencyGraph.
  3. Reproduce Känzig's monthly oil-supply news IRFs via weak-IV-robust LP-IV (Anderson-Rubin
     sets, TOST equivalence, Holm FWER, Conley-Hansen-Rossi bounds) vs naive LP-OLS.
  4. Compare Känzig's high-frequency OPEC surprises against Milestone 5's judgment-coded
     quarterly `Z_oil_supply` instrument via Hansen J overidentification & sign agreement.
  5. Apply Milestone 6's BOED discriminating-experiment designer to the competing oil-market
     hypotheses (explicitly distinguishing retrospective reconstruction from novel discovery).
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm
from linearmodels.iv import IV2SLS

from ..assumptions import Assumption, AssumptionCategory, EpistemicStatus
from ..audit import (
    anderson_rubin_confidence_set,
    audit_design_assumptions,
    cinelli_hazlett_sensitivity,
    conley_hansen_rossi_bounds,
)
from ..engine import build_dependency_graph_for_audit
from ..experiments import (
    CandidateExperiment,
    ExperimentFeasibility,
    ExperimentKind,
    design_discriminating_experiments,
)
from ..formal import CausalGraphSpec, build_identification_certificate
from ..hypotheses import (
    CausalEstimand,
    EconomicHypothesis,
    LinearGaussianSCM,
    build_composite_hypothesis,
)
from ..verdicts import CausalVerdict, evaluate_causal_verdict, tost_equivalence_test


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_oil_data_manifest(kaenzig_dir: Path, us_q_path: Path) -> Dict[str, Any]:
    """Verify and record exact provenance, SHA-256 digests, sample ranges, and licensing."""
    files_meta = {}
    for fn in ("README.md", "VARdata.xlsx", "oilSupplyNewsShocks_2017M12.xlsx", "oilSupplyNewsShocks_2025M12.xlsx"):
        p = kaenzig_dir / fn
        files_meta[fn] = {
            "path": str(p),
            "size_bytes": p.stat().st_size,
            "sha256": _sha256_file(p),
            "source_url": f"https://raw.githubusercontent.com/dkaenzig/oilsupplynews/master/{fn}",
        }
    files_meta["US_repaired_quarterly.csv"] = {
        "path": str(us_q_path),
        "size_bytes": us_q_path.stat().st_size,
        "sha256": _sha256_file(us_q_path),
        "source": "Milestone 5 repaired FRED/BEA quarterly US macro panel (preserved unmodified)",
    }
    return {
        "primary_source": "Känzig, Diego R. (2021). The Macroeconomic Effects of Oil Supply News: Evidence from OPEC Announcements. American Economic Review, 111(4), 1092-1125.",
        "doi": "10.1257/aer.20190964",
        "repository": "https://github.com/dkaenzig/oilsupplynews",
        "license": "Creative Commons Attribution 4.0 International (CC BY 4.0)",
        "shock_construction": (
            "First principal component (PC1) of daily log WTI crude-oil futures price changes "
            "(front-month through 12-month contracts) on OPEC announcement days, aggregated to monthly "
            "frequency (zero in months without OPEC announcements). Positive value = contractionary "
            "oil-supply news (futures prices rise on OPEC announcement)."
        ),
        "units_and_sign": "Percent log futures price surprise (PC1); positive = higher oil price / adverse supply news.",
        "vintages_compared": ["2017M12 (exact AER 2021 published sample)", "2025M12 (updated official vintage, pre-Covid & full)"],
        "files": files_meta,
    }


def _parse_ym_period(s: pd.Series) -> pd.PeriodIndex:
    return pd.PeriodIndex(s.astype(str).str.replace("M", "-", regex=False), freq="M")


def build_kaenzig_monthly_dataset(
    kaenzig_dir: Path,
    vintage: str = "2017M12",
    sheet_name: str = "Monthly",
) -> pd.DataFrame:
    """Load and merge Känzig's `VARdata.xlsx` with the specified official shock vintage Excel file."""
    var_df = pd.read_excel(kaenzig_dir / "VARdata.xlsx", sheet_name="Monthly")
    var_df.index = _parse_ym_period(var_df["Date"])
    var_df = var_df.drop(columns=["Date"])

    shock_file = kaenzig_dir / f"oilSupplyNewsShocks_{vintage}.xlsx"
    sh_df = pd.read_excel(shock_file, sheet_name=sheet_name)
    date_col = "Date" if "Date" in sh_df.columns else "date"
    sh_df.index = _parse_ym_period(sh_df[date_col])
    sh_df = sh_df.rename(columns={
        "Oil supply surprise series": "z_kaenzig_surprise",
        "Oil supply news shock": "kaenzig_var_shock",
    })[["z_kaenzig_surprise", "kaenzig_var_shock"]]

    df = var_df.join(sh_df, how="inner").sort_index()
    # Exact Känzig (2021) transformations (100 * log levels)
    df["ln_poil_nom"] = 100.0 * np.log(df["POIL"].astype(float))
    df["ln_cpi"] = 100.0 * np.log(df["CPI"].astype(float))
    df["ln_real_oil"] = df["ln_poil_nom"] - df["ln_cpi"]
    df["d_ln_real_oil"] = df["ln_real_oil"].diff()
    df["ln_oil_prod"] = 100.0 * np.log(df["OILPROD"].astype(float))
    df["ln_oil_stocks"] = 100.0 * np.log(df["OILSTOCKS"].astype(float))
    df["ln_world_ip"] = 100.0 * np.log(df["WORLDIP"].astype(float))
    df["ln_ip"] = 100.0 * np.log(df["IP"].astype(float))
    return df


def _holm_bonferroni(p_values: Sequence[float]) -> List[float]:
    m = len(p_values)
    if m == 0:
        return []
    order = np.argsort(p_values)
    adj = np.ones(m, dtype=float)
    running = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, float(p_values[idx]) * (m - rank))
        running = max(running, val)
        adj[idx] = running
    return [round(float(x), 5) for x in adj]


def run_monthly_lp_iv_horizon(
    df: pd.DataFrame,
    outcome_col: str,
    horizon: int,
    n_lags: int = 6,
    shock_scale_pct: float = 10.0,
    sesoi_raw: float = 0.15,
) -> Dict[str, Any]:
    """Stock & Watson (2018) / Känzig (2021) Monthly LP-IV vs Naive LP-OLS.

    Target: y_{t+h} = Y_{t+h} - Y_{t-1} (exact cumulative % change from t-1 to t+h).
    Treatment: x_t = ln_real_oil_t - ln_real_oil_{t-1} (% change in real WTI oil price).
    Instrument: z_t = z_kaenzig_surprise (high-frequency OPEC futures surprise PC1).
    Controls: n_lags lags of all 6 VAR growth rates / differences (strictly <= t-1!).
    """
    work = pd.DataFrame(index=df.index)
    work["y_h"] = df[outcome_col].shift(-horizon) - df[outcome_col].shift(1)
    work["x"] = df["ln_real_oil"] - df["ln_real_oil"].shift(1)
    work["z"] = df["z_kaenzig_surprise"]
    work["const"] = 1.0
    exog = ["const"]

    diff_cols = {
        "roil": df["ln_real_oil"].diff(),
        "prod": df["ln_oil_prod"].diff(),
        "stck": df["ln_oil_stocks"].diff(),
        "wip": df["ln_world_ip"].diff(),
        "ip": df["ln_ip"].diff(),
        "cpi": df["ln_cpi"].diff(),
    }
    for name, ser in diff_cols.items():
        for lg in range(1, n_lags + 1):
            cn = f"{name}_l{lg}"
            work[cn] = ser.shift(lg)
            exog.append(cn)

    work = work.dropna()
    n = len(work)
    bw = max(4, horizon + 1)

    # Compute first-stage F directly via HAC OLS (avoids linearmodels ZeroDivisionError when y_h == x at h=0 for real_oil_price!)
    fs_hac = sm.OLS(work["x"], work[exog + ["z"]]).fit(cov_type="HAC", cov_kwds={"maxlags": bw})
    f_stat = float(fs_hac.tvalues["z"] ** 2)
    fs_base = sm.OLS(work["x"], work[exog]).fit()
    fs_r2 = max(0.0, 1.0 - float(fs_hac.ssr) / max(float(fs_base.ssr), 1e-12))

    # Special identity case: real_oil_price at h = 0 (y_h == x by normalization = +shock_scale_pct!)
    if np.allclose(work["y_h"].values, work["x"].values, atol=1e-10):
        return {
            "horizon_m": int(horizon),
            "n": int(n),
            "lp_iv_effect": round(float(shock_scale_pct), 4),
            "lp_iv_se": 0.0,
            "lp_iv_ci95": [round(float(shock_scale_pct), 4), round(float(shock_scale_pct), 4)],
            "lp_iv_p": 0.0,
            "first_stage_f": round(f_stat, 2),
            "first_stage_partial_r2": round(fs_r2, 4),
            "ar_ci95": [round(float(shock_scale_pct), 4), round(float(shock_scale_pct), 4)],
            "ar_bounded": True,
            "ar_p_zero": 0.0,
            "ar_excludes_zero": True,
            "tost_sesoi_raw": sesoi_raw,
            "tost_p": 1.0,
            "tost_negligible_supported": False,
            "conley_hansen_rossi_gamma005": {"ok": True, "note": "Normalized impact horizon h=0 (unit identity)."},
            "naive_lp_ols_effect": round(float(shock_scale_pct), 4),
            "naive_lp_ols_se": 0.0,
            "naive_lp_ols_ci95": [round(float(shock_scale_pct), 4), round(float(shock_scale_pct), 4)],
            "naive_lp_ols_p": 0.0,
            "ols_inside_iv_ci95": True,
            "horizon_verdict": "NORMALIZED_IMPACT_HORIZON",
        }

    # Naive LP-OLS
    ols_fit = sm.OLS(work["y_h"], work[exog + ["x"]]).fit(cov_type="HAC", cov_kwds={"maxlags": bw})
    b_ols = float(ols_fit.params["x"]) * shock_scale_pct
    se_ols = float(ols_fit.bse["x"]) * shock_scale_pct
    p_ols = float(ols_fit.pvalues["x"])
    ci_ols = [round(b_ols - 1.96 * se_ols, 4), round(b_ols + 1.96 * se_ols, 4)]

    # LP-IV via linearmodels IV2SLS (debiased=True Bartlett HAC)
    iv_mod = IV2SLS(work["y_h"], work[exog], work[["x"]], work[["z"]])
    iv_fit = iv_mod.fit(cov_type="kernel", kernel="bartlett", bandwidth=bw, debiased=True)
    b_iv = float(iv_fit.params["x"]) * shock_scale_pct
    se_iv = float(iv_fit.std_errors["x"]) * shock_scale_pct
    p_iv = float(iv_fit.pvalues["x"])
    ci95_raw = iv_fit.conf_int(level=0.95).loc["x"]
    ci95 = [round(float(ci95_raw["lower"]) * shock_scale_pct, 4), round(float(ci95_raw["upper"]) * shock_scale_pct, 4)]
    fs = iv_fit.first_stage.diagnostics
    f_stat = float(fs.loc["x", "f.stat"])
    fs_r2 = float(fs.loc["x", "partial.rsquared"])

    # Weak-IV-robust Anderson-Rubin 95% and 90% confidence sets (in shock_scale_pct units!)
    x_scaled = work["x"].values / shock_scale_pct
    ar95 = anderson_rubin_confidence_set(work["y_h"].values, x_scaled, work[["z"]].values, work[exog].values, alpha=0.05, maxlags=bw)
    ar90 = anderson_rubin_confidence_set(work["y_h"].values, x_scaled, work[["z"]].values, work[exog].values, alpha=0.10, maxlags=bw)

    # Conley-Hansen-Rossi plausibly exogenous bounds (in shock_scale_pct units)
    fs_ols = sm.OLS(x_scaled, work[exog + ["z"]]).fit()
    pi_fs = float(fs_ols.params["z"])
    chr_b = conley_hansen_rossi_bounds(
        beta_iv=b_iv, se_iv=se_iv, first_stage_pi=pi_fs,
        std_z=float(work["z"].std()), std_y=float(work["y_h"].std()),
        gamma_max_std=0.05,
    )

    # TOST equivalence against declared SESOI (incorporating AR90!)
    tost = tost_equivalence_test(b_iv, se_iv, sesoi_raw, alpha=0.05, ar_ci90=ar90)

    # Classify uncertainty verdict honestly (NEVER calling wide AR set zero!)
    ar_excl_zero = bool(ar95.get("ok") and ar95.get("bounded") and ar95.get("excludes_zero"))
    if tost["practically_negligible_supported"]:
        h_verdict = CausalVerdict.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED.value
    elif p_iv < 0.05 and ar_excl_zero and abs(b_iv) >= sesoi_raw:
        h_verdict = CausalVerdict.NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS.value
    else:
        h_verdict = CausalVerdict.INSUFFICIENT_PRECISION.value

    ols_inside_iv_ci = bool(ci95[0] <= b_ols <= ci95[1])
    return {
        "horizon_m": int(horizon),
        "n": int(n),
        "lp_iv_effect": round(b_iv, 4),
        "lp_iv_se": round(se_iv, 4),
        "lp_iv_ci95": ci95,
        "lp_iv_p": round(p_iv, 5),
        "first_stage_f": round(f_stat, 2),
        "first_stage_partial_r2": round(fs_r2, 4),
        "ar_ci95": ar95.get("ar_ci"),
        "ar_bounded": ar95.get("bounded"),
        "ar_p_zero": ar95.get("ar_p_zero"),
        "ar_excludes_zero": ar_excl_zero,
        "tost_sesoi_raw": sesoi_raw,
        "tost_p": tost["p_tost"],
        "tost_negligible_supported": tost["practically_negligible_supported"],
        "conley_hansen_rossi_gamma005": chr_b,
        "naive_lp_ols_effect": round(b_ols, 4),
        "naive_lp_ols_se": round(se_ols, 4),
        "naive_lp_ols_ci95": ci_ols,
        "naive_lp_ols_p": round(p_ols, 5),
        "ols_inside_iv_ci95": ols_inside_iv_ci,
        "horizon_verdict": h_verdict,
    }


def _audit_kaenzig_identification_strategy(df_aer: pd.DataFrame, df_full: pd.DataFrame) -> Dict[str, Any]:
    """Formally audit Känzig's published OPEC high-frequency identification strategy (§17)."""
    g_kaenzig = CausalGraphSpec(
        name="Kaenzig2021_OPEC_OilSupplyNews",
        treatment="d_ln_real_oil",
        outcome="d_ln_cpi_12m",
        observed_nodes=["z_kaenzig_surprise", "d_ln_real_oil", "d_ln_cpi_12m", "d_ln_ip_12m", "d_ln_world_ip_12m"],
        unobserved_nodes=["U_global_demand", "U_precautionary_oil_demand"],
        directed_edges=[
            ("z_kaenzig_surprise", "d_ln_real_oil"),
            ("d_ln_real_oil", "d_ln_cpi_12m"),
            ("d_ln_real_oil", "d_ln_ip_12m"),
            ("d_ln_real_oil", "d_ln_world_ip_12m"),
            ("U_global_demand", "d_ln_real_oil"),
            ("U_global_demand", "d_ln_cpi_12m"),
            ("U_global_demand", "d_ln_ip_12m"),
            ("U_global_demand", "d_ln_world_ip_12m"),
            ("U_precautionary_oil_demand", "d_ln_real_oil"),
        ],
        instruments=["z_kaenzig_surprise"],
        institutional_assumptions=["opec_scheduled_announcement_window", "liquid_wti_futures_market"],
    )

    work = df_aer.copy()
    work["d_ln_cpi_12m"] = work["ln_cpi"].shift(-12) - work["ln_cpi"].shift(1)
    work["d_ln_ip_12m"] = work["ln_ip"].shift(-12) - work["ln_ip"].shift(1)
    work["d_ln_world_ip_12m"] = work["ln_world_ip"].shift(-12) - work["ln_world_ip"].shift(1)
    work = work.dropna()

    cert = build_identification_certificate(
        certificate_id="CERT_KAENZIG_OPEC_LPIV",
        causal_claim="Contractionary OPEC oil-supply news (+10% real oil price) raises US headline CPI and lowers US IP at 12 months.",
        graph_spec=g_kaenzig,
        design_regime="local_projection_external_shock",
        proposed_instruments=["z_kaenzig_surprise"],
        dataset=work,
        lag_x=0,
    )

    # Pre-announcement predictability / anticipation check (do lagged macro variables predict OPEC surprises?)
    pred_df = pd.DataFrame(index=df_aer.index)
    pred_df["z"] = df_aer["z_kaenzig_surprise"]
    pred_df["const"] = 1.0
    lag_cols = []
    for col, nm in [("ln_real_oil", "roil"), ("ln_world_ip", "wip"), ("ln_ip", "ip"), ("ln_cpi", "cpi"), ("ln_oil_prod", "prod")]:
        for lg in (1, 2, 3):
            cn = f"{nm}_l{lg}"
            pred_df[cn] = df_aer[col].diff().shift(lg)
            lag_cols.append(cn)
    pred_df = pred_df.dropna()
    # Restrict to non-zero announcement months AND check full monthly series!
    f_all = sm.OLS(pred_df["z"], pred_df[["const"] + lag_cols]).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    R_all = np.zeros((len(lag_cols), 1 + len(lag_cols)))
    for i in range(len(lag_cols)):
        R_all[i, 1 + i] = 1.0
    w_all = f_all.wald_test(R_all, scalar=True)

    ann = pred_df[pred_df["z"] != 0.0]
    f_ann = sm.OLS(ann["z"], ann[["const"] + lag_cols]).fit(cov_type="HC3")
    w_ann = f_ann.wald_test(R_all, scalar=True)

    # Lead placebo: do future OPEC surprises z_{t+1}, z_{t+2} predict current real oil change?
    lp_df = pd.DataFrame({
        "y": df_aer["d_ln_real_oil"],
        "y_l1": df_aer["d_ln_real_oil"].shift(1),
        "z0": df_aer["z_kaenzig_surprise"],
        "z_lead1": df_aer["z_kaenzig_surprise"].shift(-1),
        "z_lead2": df_aer["z_kaenzig_surprise"].shift(-2),
    }).dropna()
    lp_fit = sm.OLS(lp_df["y"], sm.add_constant(lp_df[["y_l1", "z0", "z_lead1", "z_lead2"]])).fit(cov_type="HAC", cov_kwds={"maxlags": 4})
    R_lp = np.array([[0, 0, 0, 1, 0], [0, 0, 0, 0, 1]], dtype=float)
    w_lp = lp_fit.wald_test(R_lp, scalar=True)

    # Cross-regime first-stage & CPI/IP slope stability across early (1983-2003), late pre-Covid (2004-2017), and post-2019 (2020-2025)
    regimes = {
        "early_1983_2003": df_full.loc["1983-04":"2003-12"],
        "late_precovid_2004_2019": df_full.loc["2004-01":"2019-12"],
        "post2019_2020_2025": df_full.loc["2020-01":"2025-12"],
    }
    regime_audit = {}
    for rname, rdf in regimes.items():
        if len(rdf) >= 36:
            r_cpi = run_monthly_lp_iv_horizon(rdf, "ln_cpi", horizon=12, n_lags=3, sesoi_raw=0.15)
            r_ip = run_monthly_lp_iv_horizon(rdf, "ln_ip", horizon=12, n_lags=3, sesoi_raw=0.25)
            regime_audit[rname] = {
                "n": r_cpi["n"],
                "first_stage_f": r_cpi["first_stage_f"],
                "cpi_h12_iv": r_cpi["lp_iv_effect"],
                "cpi_h12_ar95": r_cpi["ar_ci95"],
                "ip_h12_iv": r_ip["lp_iv_effect"],
                "ip_h12_ar95": r_ip["ar_ci95"],
            }

    # Build formal assumption ledger for Känzig (2021)
    a_fs = Assumption(
        "A_KAENZIG_FIRST_STAGE",
        "High-frequency OPEC futures surprises strongly shift monthly real oil prices (F >= 10).",
        [AssumptionCategory.STATISTICAL, AssumptionCategory.IDENTIFICATION],
        EpistemicStatus.EMPIRICALLY_SUPPORTED,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=True,
    )
    a_unant = Assumption(
        "A_KAENZIG_UNANTICIPATED",
        "OPEC futures surprises are unanticipated by lagged macro/oil fundamentals.",
        [AssumptionCategory.STATISTICAL, AssumptionCategory.BEHAVIORAL, AssumptionCategory.IDENTIFICATION],
        EpistemicStatus.EMPIRICALLY_SUPPORTED if float(w_all.pvalue) >= 0.05 else EpistemicStatus.SENSITIVE_TO_SPECIFICATION,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=False,
    )
    a_no_info = Assumption(
        "A_KAENZIG_NO_DEMAND_INFO_EFFECT",
        "OPEC announcement futures surprises reflect oil-supply news ONLY, not private OPEC information about global aggregate demand (no central-bank-style information effect).",
        [AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION, AssumptionCategory.INSTITUTIONAL],
        EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE,
        is_testable_with_current_data=False,
        is_sufficiently_verifiable_from_data=False,
        identification_boundary_note="If OPEC announcements reveal OPEC's private assessment of weak/strong global demand, futures surprises mix supply news with demand news; sign of IP response provides a necessary check (supply contraction -> IP falls; positive demand news -> IP rises) but does not rule out mixed shocks.",
    )
    a_excl = Assumption(
        "A_KAENZIG_EXCLUSION",
        "OPEC announcements affect US CPI and IP solely through oil-market prices/expectations, not through simultaneous geopolitical/financial risk-premium channels.",
        [AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
        EpistemicStatus.UNTESTABLE_WITH_AVAILABLE_EVIDENCE,
        is_testable_with_current_data=False,
        is_sufficiently_verifiable_from_data=False,
        identification_boundary_note="Exclusion of non-oil announcement channels (e.g., global uncertainty or equity risk premia) remains conditional and untestable from macro time series alone.",
    )
    a_regime = Assumption(
        "A_KAENZIG_REGIME_INVARIANCE",
        "Transmission and first-stage strength are stable across pre-shale (1983-2003), shale/pre-Covid (2004-2019), and post-2020 regimes.",
        [AssumptionCategory.STATISTICAL, AssumptionCategory.BOUNDARY, AssumptionCategory.INSTITUTIONAL],
        EpistemicStatus.SENSITIVE_TO_SPECIFICATION,
        is_testable_with_current_data=True,
        is_sufficiently_verifiable_from_data=False,
        identification_boundary_note="Post-2020 sample includes COVID lockdowns (Apr 2020 OPEC+ deal) and Russia-Ukraine energy disruptions, altering first-stage variance and pass-through.",
    )

    return {
        "certificate": cert.to_dict(),
        "pre_announcement_predictability_all_months": {
            "n": int(len(pred_df)),
            "wald_stat": round(float(w_all.statistic), 3),
            "p_value": round(float(w_all.pvalue), 5),
            "r2": round(float(f_all.rsquared), 4),
            "passed_alpha05": bool(float(w_all.pvalue) >= 0.05),
        },
        "pre_announcement_predictability_announcement_days_only": {
            "n": int(len(ann)),
            "wald_stat": round(float(w_ann.statistic), 3),
            "p_value": round(float(w_ann.pvalue), 5),
            "r2": round(float(f_ann.rsquared), 4),
            "passed_alpha05": bool(float(w_ann.pvalue) >= 0.05),
        },
        "lead_placebo_future_opec_to_current_oil": {
            "n": int(len(lp_df)),
            "wald_stat": round(float(w_lp.statistic), 3),
            "p_value": round(float(w_lp.pvalue), 5),
            "passed_alpha05": bool(float(w_lp.pvalue) >= 0.05),
        },
        "cross_regime_stability": regime_audit,
        "audited_assumptions": [a.to_dict() for a in (a_fs, a_unant, a_no_info, a_excl, a_regime)],
    }


def _run_quarterly_us_comparison_and_overid(kaenzig_full: pd.DataFrame, us_q_path: Path) -> Dict[str, Any]:
    """Compare quarterly-aggregated Känzig OPEC surprises vs Milestone 5's judgment-coded Z_oil_supply
    on US quarterly data (1990Q1–2025Q4), including Hansen J overidentification test!"""
    us_df = pd.read_csv(us_q_path, index_col=0)
    us_df.index = pd.PeriodIndex(us_df.index, freq="Q")
    # Aggregate monthly Känzig surprises to quarterly sum
    kq = kaenzig_full["z_kaenzig_surprise"].groupby(kaenzig_full.index.asfreq("Q")).sum()
    df = us_df.loc["1990Q1":"2025Q4"].copy()
    df["z_kaenzig_q"] = kq.reindex(df.index).fillna(0.0)
    df["d_ln_brent_pct"] = 100.0 * np.log(df["oil_brent"] / df["oil_brent"].shift(1))
    df["d_ln_wti_pct"] = 100.0 * np.log(df["oil_wti"] / df["oil_wti"].shift(1))
    df["ln_cpi"] = 100.0 * np.log(df["cpi"])
    df["ln_core_cpi"] = 100.0 * np.log(df["core_cpi"])
    df["ln_ppi_eng"] = 100.0 * np.log(df["ppi_eng"])
    df["ln_indpro"] = 100.0 * np.log(df["indpro"])

    # Reconstruct M5's exact judgment-coded events (for side-by-side Hansen J audit ONLY!)
    m5_events = {
        "1990Q3": 1.5, "1990Q4": 1.0, "1991Q1": -1.0, "1999Q2": 0.75, "2002Q4": 0.75,
        "2003Q1": 1.0, "2005Q3": 0.75, "2011Q1": 1.0, "2011Q2": 0.5, "2014Q4": -1.5,
        "2015Q1": -1.0, "2016Q4": 0.75, "2018Q2": 0.5, "2019Q3": 0.5, "2020Q1": -1.25,
        "2020Q2": 0.75, "2022Q1": 1.5, "2022Q2": 1.0, "2023Q3": 0.75,
    }
    df["z_m5_judgment"] = [m5_events.get(str(q), 0.0) for q in df.index]

    # Correlation between Känzig HF OPEC surprises and M5's judgment-coded instrument
    corr_z = float(df["z_kaenzig_q"].corr(df["z_m5_judgment"]))

    # Run quarterly LP-IV with z_kaenzig_q (using LAGGED IGREA only — fixing M5's contemporaneous bad-control defect!)
    horizons = [0, 1, 2, 4, 6]
    outcomes = {
        "headline_cpi": ("ln_cpi", 0.15),
        "core_cpi": ("ln_core_cpi", 0.15),
        "ppi_energy": ("ln_ppi_eng", 1.0),
        "mich_1y": ("mich_1y", 0.10),
        "indpro": ("ln_indpro", 0.25),
    }

    def _run_q_iv(sub_df: pd.DataFrame, col: str, h: int, iv_cols: List[str], sesoi: float) -> Dict[str, Any]:
        w = pd.DataFrame(index=sub_df.index)
        w["y_h"] = sub_df[col].shift(-h) - sub_df[col].shift(1)
        w["x"] = sub_df["d_ln_wti_pct"]
        w["const"] = 1.0
        w["pi_l1"] = sub_df["pi_cpi"].shift(1)
        w["pi_l2"] = sub_df["pi_cpi"].shift(2)
        w["ugap_l1"] = sub_df["u_gap"].shift(1)
        w["ff_l1"] = sub_df["policy_rate"].shift(1)
        w["oil_l1"] = sub_df["d_ln_wti_pct"].shift(1)
        w["igrea_l1"] = sub_df["igrea"].shift(1)  # strictly lagged (fixes M5 bad control!)
        exog = ["const", "pi_l1", "pi_l2", "ugap_l1", "ff_l1", "oil_l1", "igrea_l1"]
        for zc in iv_cols:
            w[zc] = sub_df[zc]
        w = w.dropna()
        bw = max(4, h + 2)
        mod = IV2SLS(w["y_h"], w[exog], w[["x"]], w[iv_cols])
        res = mod.fit(cov_type="kernel", kernel="bartlett", bandwidth=bw, debiased=True)
        b = float(res.params["x"]) * 10.0
        se = float(res.std_errors["x"]) * 10.0
        pv = float(res.pvalues["x"])
        ci = res.conf_int(level=0.95).loc["x"]
        f_st = float(res.first_stage.diagnostics.loc["x", "f.stat"])
        ar95 = anderson_rubin_confidence_set(w["y_h"].values, w["x"].values / 10.0, w[iv_cols].values, w[exog].values, alpha=0.05, maxlags=bw)
        ar90 = anderson_rubin_confidence_set(w["y_h"].values, w["x"].values / 10.0, w[iv_cols].values, w[exog].values, alpha=0.10, maxlags=bw)
        tost = tost_equivalence_test(b, se, sesoi, alpha=0.05, ar_ci90=ar90)
        overid = None
        if len(iv_cols) >= 2:
            try:
                ov = res.wooldridge_overid
                overid = {"stat": round(float(ov.stat), 4), "p_value": round(float(ov.pval), 5)}
            except Exception:
                ov = res.sargan
                overid = {"stat": round(float(ov.stat), 4), "p_value": round(float(ov.pval), 5)}
        ar_ex0 = bool(ar95.get("ok") and ar95.get("bounded") and ar95.get("excludes_zero"))
        if tost["practically_negligible_supported"]:
            verdict = CausalVerdict.PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED.value
        elif pv < 0.05 and ar_ex0 and abs(b) >= sesoi:
            verdict = CausalVerdict.NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS.value
        else:
            verdict = CausalVerdict.INSUFFICIENT_PRECISION.value
        return {
            "horizon_q": h, "n": int(len(w)), "beta_10pct": round(b, 4), "se_10pct": round(se, 4),
            "ci95": [round(float(ci["lower"]) * 10.0, 4), round(float(ci["upper"]) * 10.0, 4)],
            "p_value": round(pv, 5), "first_stage_f": round(f_st, 2),
            "ar_ci95": ar95.get("ar_ci"), "ar_bounded": ar95.get("bounded"), "ar_p_zero": ar95.get("ar_p_zero"),
            "tost_p": tost["p_tost"], "verdict": verdict, "overid_hansen_j": overid,
        }

    # Evaluate on pre-Covid 1990Q1–2019Q4 (cleanest first stage) and full 1990Q1–2025Q4
    df_pre = df.loc["1990Q1":"2019Q4"]
    q_irfs_precovid = {name: [_run_q_iv(df_pre, col, h, ["z_kaenzig_q"], sesoi) for h in horizons] for name, (col, sesoi) in outcomes.items()}
    q_irfs_full = {name: [_run_q_iv(df, col, h, ["z_kaenzig_q"], sesoi) for h in horizons] for name, (col, sesoi) in outcomes.items()}

    # Joint Hansen J overidentification test: Känzig HF vs M5 judgment-coded Z_oil_supply!
    overid_tests = {}
    for label, sub in [("precovid_1990_2019", df_pre), ("full_1990_2025", df)]:
        overid_tests[label] = {
            "headline_cpi_h1": _run_q_iv(sub, "ln_cpi", 1, ["z_kaenzig_q", "z_m5_judgment"], 0.15),
            "headline_cpi_h4": _run_q_iv(sub, "ln_cpi", 4, ["z_kaenzig_q", "z_m5_judgment"], 0.15),
            "core_cpi_h4": _run_q_iv(sub, "ln_core_cpi", 4, ["z_kaenzig_q", "z_m5_judgment"], 0.15),
            "indpro_h4": _run_q_iv(sub, "ln_indpro", 4, ["z_kaenzig_q", "z_m5_judgment"], 0.25),
        }

    return {
        "quarterly_sample_full": "1990Q1..2025Q4",
        "quarterly_sample_precovid": "1990Q1..2019Q4",
        "corr_kaenzig_vs_m5_judgment_instrument": round(corr_z, 4),
        "kaenzig_quarterly_precovid_irfs": q_irfs_precovid,
        "kaenzig_quarterly_full_irfs": q_irfs_full,
        "overidentification_kaenzig_vs_m5_judgment": overid_tests,
    }


# ---------------------------------------------------------------------------
# Experiment Designer Applied to Competing Oil-Market Hypotheses (§19)
# ---------------------------------------------------------------------------

def build_oil_competing_hypotheses() -> List[EconomicHypothesis]:
    """Construct executable SCMs for the competing oil-market explanations (§15 & §19).

    Calibrated so that H_A (Oil Supply Contraction) and H_B (Global Aggregate Demand)
    and H_C (Oil-Specific Precautionary Demand) all generate SIMILAR positive oil-price
    and headline-CPI co-movement when ONLY (p_oil, cpi) are observed — explaining formally
    why observing oil prices and inflation alone cannot separate them!
    """
    nodes = ["z_opec_hf", "u_supply", "u_demand", "u_oil_spec", "p_oil", "oil_prod", "oil_stocks", "world_ip", "cpi"]
    est = CausalEstimand.from_flexible(
        "EST_OIL_CPI", "Rising oil prices cause inflation", "total_causal_effect",
        "p_oil", "cpi", intervention_text="+10% oil", horizon=(0, 4), mechanism_tag="oil_supply_vs_demand",
    )

    # H_A: External Oil Supply Contraction (raises p_oil, raises cpi, LOWERS world_ip, lowers oil_prod, raises precautionary oil_stocks; driven by OPEC announcements z_opec_hf!)
    scm_a = LinearGaussianSCM(
        nodes=nodes,
        edges={
            ("z_opec_hf", "p_oil"): 0.75,
            ("u_supply", "p_oil"): 0.70,
            ("z_opec_hf", "oil_prod"): -0.35,
            ("u_supply", "oil_prod"): -0.75,
            ("z_opec_hf", "oil_stocks"): 0.30,
            ("p_oil", "cpi"): 0.45,
            ("p_oil", "world_ip"): -0.45,
        },
        noise_sd={"z_opec_hf": 1.0, "u_supply": 1.0, "u_demand": 1.0, "u_oil_spec": 1.0, "p_oil": 0.65, "oil_prod": 0.60, "oil_stocks": 0.70, "world_ip": 0.65, "cpi": 0.70},
        edge_prior_sd={("p_oil", "cpi"): 0.06, ("p_oil", "world_ip"): 0.08},
    )

    # H_B: Global Aggregate Demand Expansion (raises p_oil, raises cpi, RAISES world_ip, raises oil_prod; NOT driven by OPEC announcements!)
    scm_b = LinearGaussianSCM(
        nodes=nodes,
        edges={
            ("u_demand", "p_oil"): 1.02,
            ("u_demand", "world_ip"): 0.90,
            ("u_demand", "oil_prod"): 0.45,
            ("u_demand", "oil_stocks"): -0.35,
            ("u_demand", "cpi"): 0.46,
            ("p_oil", "cpi"): 0.05,
        },
        noise_sd={"z_opec_hf": 1.0, "u_supply": 1.0, "u_demand": 1.0, "u_oil_spec": 1.0, "p_oil": 0.66, "oil_prod": 0.65, "oil_stocks": 0.70, "world_ip": 0.55, "cpi": 0.68},
        edge_prior_sd={("u_demand", "cpi"): 0.06, ("u_demand", "world_ip"): 0.08},
    )

    # H_C: Oil-Specific Precautionary / Expectations Demand (raises p_oil and SHARPLY raises oil_stocks, slight positive oil_prod, modest/ambiguous world_ip, NOT driven by OPEC announcements)
    scm_c = LinearGaussianSCM(
        nodes=nodes,
        edges={
            ("u_oil_spec", "p_oil"): 1.02,
            ("u_oil_spec", "oil_stocks"): 0.95,
            ("p_oil", "oil_prod"): 0.25,
            ("p_oil", "cpi"): 0.44,
            ("p_oil", "world_ip"): -0.10,
        },
        noise_sd={"z_opec_hf": 1.0, "u_supply": 1.0, "u_demand": 1.0, "u_oil_spec": 1.0, "p_oil": 0.66, "oil_prod": 0.70, "oil_stocks": 0.45, "world_ip": 0.80, "cpi": 0.70},
        edge_prior_sd={("u_oil_spec", "oil_stocks"): 0.08, ("p_oil", "cpi"): 0.06},
    )

    h_a = EconomicHypothesis(
        "H_A_OIL_SUPPLY_CONTRACTION", "External Oil-Supply Contraction (Känzig 2021 / Kilian)",
        "Oil-price increases and inflation", est, "Exogenous contraction in current/expected oil supply",
        ["OPEC+", "oil_producers", "us_households", "firms"],
        CausalGraphSpec("G_HA", "p_oil", "cpi", ["z_opec_hf", "p_oil", "oil_prod", "oil_stocks", "world_ip", "cpi"], ["u_supply"], list(scm_a.edges.keys()), instruments=["z_opec_hf"]),
        scm_a, ["p_oil", "cpi"], ["z_opec_hf", "u_supply", "oil_prod", "oil_stocks", "world_ip"],
        [Assumption("A_HA", "Oil-price spikes originate from exogenous supply news; lowers real activity.", [AssumptionCategory.CAUSAL], EpistemicStatus.ASSUMED_NOT_VERIFIED)],
    )
    h_b = EconomicHypothesis(
        "H_B_GLOBAL_AGGREGATE_DEMAND", "Global Aggregate Demand Expansion (Kilian 2009)",
        "Oil-price increases and inflation", est, "Common global business-cycle boom driving oil, activity, and inflation together",
        ["global_consumers", "industrial_firms", "central_banks"],
        CausalGraphSpec("G_HB", "p_oil", "cpi", ["p_oil", "oil_prod", "oil_stocks", "world_ip", "cpi"], ["u_demand"], list(scm_b.edges.keys())),
        scm_b, ["p_oil", "cpi"], ["z_opec_hf", "u_demand", "oil_prod", "oil_stocks", "world_ip"],
        [Assumption("A_HB", "Global aggregate demand drives oil prices, global IP, and inflation jointly.", [AssumptionCategory.CAUSAL], EpistemicStatus.ASSUMED_NOT_VERIFIED)],
    )
    h_c = EconomicHypothesis(
        "H_C_OIL_SPECIFIC_DEMAND", "Oil-Specific Precautionary / Expectations Demand",
        "Oil-price increases and inflation", est, "Precautionary storage demand & expectations shift raising oil prices and inventories independently of physical supply",
        ["oil_traders", "refiners", "strategic_reserves"],
        CausalGraphSpec("G_HC", "p_oil", "cpi", ["p_oil", "oil_prod", "oil_stocks", "world_ip", "cpi"], ["u_oil_spec"], list(scm_c.edges.keys())),
        scm_c, ["p_oil", "cpi"], ["z_opec_hf", "u_oil_spec", "oil_prod", "oil_stocks", "world_ip"],
        [Assumption("A_HC", "Precautionary inventory demand drives oil prices without an initial global IP boom or OPEC cut.", [AssumptionCategory.CAUSAL], EpistemicStatus.ASSUMED_NOT_VERIFIED)],
    )
    h_ab = build_composite_hypothesis(h_a, h_b, weight_1=0.55, weight_2=0.55, composite_id="H_AB_SIMULTANEOUS_SUPPLY_AND_DEMAND")
    return [h_a, h_b, h_c, h_ab]


def run_oil_experiment_design_analysis() -> Dict[str, Any]:
    """Apply Milestone 6's BOED experiment designer to the oil-market hypotheses (§19)."""
    hyps = build_oil_competing_hypotheses()
    curr = ["p_oil", "cpi"]
    menu = [
        CandidateExperiment(
            "OIL_EXP_1_MORE_PRICE_CPI", "Collect more (oil price, CPI) observations only",
            ExperimentKind.MORE_OBSERVATIONAL_DATA, "Extend sample of oil prices and headline CPI without adding real-activity, inventory, or announcement data.",
            ["p_oil", "cpi"], sample_size_n=120, feasibility=ExperimentFeasibility.HIGH, cost_score=0.10,
            required_assumptions=["Stationarity"], failure_modes=["Cannot break observational equivalence between supply and demand shocks."],
        ),
        CandidateExperiment(
            "OIL_EXP_2_ADD_PRODUCTION", "Add world crude oil production (Kilian 2009 block 1)",
            ExperimentKind.ADDITIONAL_OBSERVABLE, "Observe global oil production alongside oil prices and CPI.",
            ["p_oil", "cpi", "oil_prod"], sample_size_n=120, feasibility=ExperimentFeasibility.HIGH, cost_score=0.20,
            required_assumptions=["Accurate monthly global crude production measurement (EIA/IEA)."],
            failure_modes=["Short-run supply elasticity is small; news shocks move prices before current production falls."],
        ),
        CandidateExperiment(
            "OIL_EXP_3_ADD_GLOBAL_ACTIVITY", "Add global/US real economic activity (WORLDIP / INDPRO)",
            ExperimentKind.ADDITIONAL_OBSERVABLE, "Observe global and US industrial production alongside oil prices and CPI.",
            ["p_oil", "cpi", "world_ip"], sample_size_n=120, feasibility=ExperimentFeasibility.HIGH, cost_score=0.20,
            required_assumptions=["WORLDIP/INDPRO accurately reflects global demand shocks without large lag distortion."],
            failure_modes=["Cannot cleanly separate supply contraction from precautionary demand without inventories or external shocks."],
        ),
        CandidateExperiment(
            "OIL_EXP_4_ADD_INVENTORIES", "Add world crude oil inventories (Baumeister & Hamilton 2019)",
            ExperimentKind.ADDITIONAL_OBSERVABLE, "Observe OECD/global crude oil stock changes alongside oil prices and CPI.",
            ["p_oil", "cpi", "oil_stocks"], sample_size_n=120, feasibility=ExperimentFeasibility.HIGH, cost_score=0.25,
            required_assumptions=["OECD inventory proxy represents global stocks without large non-OECD measurement error."],
            failure_modes=["Measurement error in non-OECD / floating storage inventories."],
        ),
        CandidateExperiment(
            "OIL_EXP_5_ADD_HF_OPEC_SURPRISES", "Add high-frequency OPEC announcement futures surprises (Känzig 2021)",
            ExperimentKind.HIGHER_FREQUENCY, "Use 1-day WTI futures surprises strictly around OPEC press announcements.",
            ["p_oil", "cpi", "z_opec_hf"], sample_size_n=120, feasibility=ExperimentFeasibility.HIGH, cost_score=0.35,
            required_assumptions=["No global-demand information effect inside OPEC announcements; exclusion restriction."],
            failure_modes=["OPEC announcements may bundle global-demand assessment news or geopolitical risk."],
        ),
        CandidateExperiment(
            "OIL_EXP_6_JOINT_HF_ACTIVITY_INVENTORIES", "Joint design: HF OPEC surprises + Global Activity + Oil Inventories + Production",
            ExperimentKind.NATURAL_EXPERIMENT_IV, "Combine high-frequency OPEC futures surprises with global/US IP, inventories, and production (Känzig 2021 + Kilian + Baumeister-Hamilton).",
            ["p_oil", "cpi", "z_opec_hf", "world_ip", "oil_stocks", "oil_prod"], sample_size_n=120, feasibility=ExperimentFeasibility.HIGH, cost_score=0.45,
            required_assumptions=["OPEC announcement exclusion", "Proxy validity of global IP & OECD inventories"],
            failure_modes=["Mixed shocks and regime shifts (e.g., 2020 COVID lockdowns) reduce precision."],
        ),
        CandidateExperiment(
            "OIL_EXP_7_JUDGMENT_EVENT_DUMMY", "Informal quarterly judgment-weighted geopolitical event dummy (M5 style)",
            ExperimentKind.ALTERNATIVE_MEASUREMENT, "Construct a judgment-weighted narrative dummy with low reliability and demand contamination.",
            ["p_oil", "cpi", "z_opec_hf"], sample_size_n=120,
            measurement_reliability={"z_opec_hf": 0.25}, contamination_sd={"p_oil": 0.65, "cpi": 0.35},
            feasibility=ExperimentFeasibility.HIGH, cost_score=0.15,
            required_assumptions=["Discretionary event selection is exogenous to realized oil prices (doubtful!)."],
            failure_modes=["Retrospective selection on price moves biases IV toward OLS; domestic/bundled events violate exclusion."],
        ),
    ]

    rep = design_discriminating_experiments(
        hypotheses=hyps,
        current_observed_vars=curr,
        observational_data=None,
        candidate_experiments=menu,
        sample_size_n=120,
        n_mc_outer=48,
        n_param_inner=16,
        seed=202606,
    )
    out = rep.to_dict()
    out["novelty_epistemic_note"] = (
        "RETROSPECTIVE RECONSTRUCTION DISCLOSURE (Directive §19): The competing oil-market SCMs "
        "encode structural relationships established in Kilian (2009), Baumeister & Hamilton (2019), "
        "and Känzig (2021). That the BOED engine independently ranks high-frequency OPEC surprises "
        "+ real economic activity + inventories far above observing oil prices alone or using a "
        "contaminated judgment dummy demonstrates internal coherence of the experimental-design "
        "engine — NOT the discovery of a new econometric strategy."
    )
    return out


def run_kaenzig_proxy_svar(
    df: pd.DataFrame,
    n_lags: int = 12,
    horizons: Sequence[int] = (0, 3, 6, 12, 18, 24),
    shock_scale_pct: float = 10.0,
    n_boot: int = 400,
    seed: int = 2021,
) -> Dict[str, Any]:
    """Exact Mertens & Ravn (2013) / Känzig (2021, AER) 6-variable Proxy-SVAR(12) in log levels.

    Variables (Känzig 2021 baseline order):
      [ln_real_oil, ln_oil_prod, ln_oil_stocks, ln_world_ip, ln_ip, ln_cpi]
    External instrument: z_kaenzig_surprise (raw PC1 OPEC announcement futures surprises).
    Uncertainty: Wild bootstrap (Rademacher signs on reduced-form residuals & instrument,
    Känzig 2021 / Mertens & Ravn 2013) reporting both 90% and 95% confidence bands.
    """
    var_cols = ["ln_real_oil", "ln_oil_prod", "ln_oil_stocks", "ln_world_ip", "ln_ip", "ln_cpi"]
    sub = df[var_cols + ["z_kaenzig_surprise"]].dropna().copy()
    Y_full = sub[var_cols].values.astype(float)
    z_full = sub["z_kaenzig_surprise"].values.astype(float)
    T_all, K = Y_full.shape
    if T_all <= n_lags + 20:
        return {"ok": False, "reason": "insufficient_observations"}

    def _fit_var_and_irf(Y_mat: np.ndarray, z_vec: np.ndarray) -> Tuple[np.ndarray, float, np.ndarray, np.ndarray, np.ndarray]:
        T_eff = len(Y_mat) - n_lags
        Y_dep = Y_mat[n_lags:]
        X_lags = [np.ones((T_eff, 1))]
        for lg in range(1, n_lags + 1):
            X_lags.append(Y_mat[n_lags - lg : len(Y_mat) - lg])
        X_des = np.hstack(X_lags)
        B_hat = np.linalg.lstsq(X_des, Y_dep, rcond=None)[0]  # (1 + K*p, K)
        U_hat = Y_dep - X_des @ B_hat
        z_eff = z_vec[n_lags:]

        # External instrument identification on reduced-form residuals U_hat (restrict to z_eff sample / full sample)
        u1 = U_hat[:, 0]
        # First stage: regress u1 on [1, z_eff]
        Z_fs = np.column_stack([np.ones(T_eff), z_eff])
        fs_fit = sm.OLS(u1, Z_fs).fit(cov_type="HC1")
        f_stat = float(fs_fit.tvalues[1] ** 2)
        u1_hat = fs_fit.fittedvalues

        # Relative impact vector s / s_1 = Cov(U_hat, z) / Cov(u1, z)
        cov_uz = (U_hat.T @ (z_eff - z_eff.mean())) / T_eff
        cov_u1z = cov_uz[0]
        if abs(cov_u1z) < 1e-10:
            s_vec = np.zeros(K)
        else:
            s_vec = (cov_uz / cov_u1z) * shock_scale_pct  # normalized to +10% real oil price impact!

        # Companion matrix for multi-horizon IRF propagation
        max_h = max(horizons)
        A_mats = [B_hat[1 + (lg - 1) * K : 1 + lg * K, :].T for lg in range(1, n_lags + 1)]
        irf = np.zeros((max_h + 1, K), dtype=float)
        irf[0] = s_vec
        for h in range(1, max_h + 1):
            acc = np.zeros(K, dtype=float)
            for lg in range(1, min(h, n_lags) + 1):
                acc += A_mats[lg - 1] @ irf[h - lg]
            irf[h] = acc
        return irf, f_stat, B_hat, U_hat, Y_mat[:n_lags]

    irf_hat, f_stat, B_hat, U_hat, Y_init = _fit_var_and_irf(Y_full, z_full)
    T_eff = len(U_hat)
    z_eff = z_full[n_lags:]

    # Recursive-design wild bootstrap (Mertens & Ravn 2013; Känzig 2021)
    rng = np.random.default_rng(seed)
    boot_irfs = np.zeros((n_boot, len(horizons), K), dtype=float)
    h_idx = list(horizons)
    for b in range(n_boot):
        w = rng.choice([-1.0, 1.0], size=T_eff)
        U_b = U_hat * w[:, None]
        z_b = np.concatenate([z_full[:n_lags], z_eff * w])
        Y_b = np.zeros_like(Y_full)
        Y_b[:n_lags] = Y_init
        for t in range(n_lags, len(Y_full)):
            x_t = np.concatenate([[1.0]] + [Y_b[t - lg] for lg in range(1, n_lags + 1)])
            Y_b[t] = x_t @ B_hat + U_b[t - n_lags]
        irf_b, _, _, _, _ = _fit_var_and_irf(Y_b, z_b)
        boot_irfs[b] = irf_b[h_idx]

    out_irfs: Dict[str, List[Dict[str, Any]]] = {}
    labels = ["real_oil_price", "oil_prod", "oil_stocks", "world_ip", "ip", "cpi"]
    for k_i, name in enumerate(labels):
        rows = []
        for hi, h in enumerate(horizons):
            pt = float(irf_hat[h, k_i])
            draws = boot_irfs[:, hi, k_i]
            ci90 = [round(float(np.percentile(draws, 5)), 4), round(float(np.percentile(draws, 95)), 4)]
            ci95 = [round(float(np.percentile(draws, 2.5)), 4), round(float(np.percentile(draws, 97.5)), 4)]
            rows.append({
                "horizon_m": int(h),
                "effect_per_10pct_real_oil": round(pt, 4),
                "wild_boot_ci90": ci90,
                "wild_boot_ci95": ci95,
                "ci90_excludes_zero": bool(ci90[0] > 0 or ci90[1] < 0),
                "ci95_excludes_zero": bool(ci95[0] > 0 or ci95[1] < 0),
            })
        out_irfs[name] = rows

    return {
        "ok": True,
        "sample_span": f"{sub.index.min()}..{sub.index.max()}",
        "n_months_effective": int(T_eff),
        "n_lags": int(n_lags),
        "n_bootstrap": int(n_boot),
        "first_stage_f_reduced_form_oil": round(f_stat, 2),
        "irfs_per_10pct_real_oil": out_irfs,
    }


def run_full_oil_discrimination_study(kaenzig_dir: Path, us_q_path: Path) -> Dict[str, Any]:
    """Execute the complete pre-registered oil-shock replication, audit, and experiment-design study."""
    manifest = build_oil_data_manifest(kaenzig_dir, us_q_path)

    df_2017 = build_kaenzig_monthly_dataset(kaenzig_dir, vintage="2017M12", sheet_name="Monthly")
    df_2025_pre = build_kaenzig_monthly_dataset(kaenzig_dir, vintage="2025M12", sheet_name="Monthly (pre-Covid)")
    df_2025_full = build_kaenzig_monthly_dataset(kaenzig_dir, vintage="2025M12", sheet_name="Monthly")

    samples = {
        "aer2021_futures_1983M04_2017M12": df_2017.loc["1983-04":"2017-12"],
        "aer2021_full_var_1975M01_2017M12": df_2017.loc["1975-01":"2017-12"],
        "precovid_2025v_1983M04_2019M12": df_2025_pre.loc["1983-04":"2019-12"],
        "full_2025v_1983M04_2025M12": df_2025_full.loc["1983-04":"2025-12"],
    }
    horizons = [0, 3, 6, 12, 18, 24]
    outcomes_meta = {
        "real_oil_price": ("ln_real_oil", 0.50),
        "cpi": ("ln_cpi", 0.15),
        "ip": ("ln_ip", 0.25),
        "world_ip": ("ln_world_ip", 0.25),
        "oil_prod": ("ln_oil_prod", 0.25),
        "oil_stocks": ("ln_oil_stocks", 0.25),
    }

    monthly_results: Dict[str, Any] = {}
    for sname, sdf in samples.items():
        irfs = {}
        for oname, (col, sesoi) in outcomes_meta.items():
            irfs[oname] = [run_monthly_lp_iv_horizon(sdf, col, h, n_lags=6, sesoi_raw=sesoi) for h in horizons]
        # Holm-Bonferroni FWER across the 3 pre-registered primary outcomes at focal h = 12 months!
        prim_names = ["cpi", "ip", "world_ip"]
        h12_idx = horizons.index(12)
        raw_ps = [irfs[nm][h12_idx]["lp_iv_p"] for nm in prim_names]
        ar_ps = [irfs[nm][h12_idx]["ar_p_zero"] for nm in prim_names]
        holm_iv = _holm_bonferroni(raw_ps)
        holm_ar = _holm_bonferroni(ar_ps)
        monthly_results[sname] = {
            "sample_span": f"{sdf.index.min()}..{sdf.index.max()}",
            "n_months": int(len(sdf)),
            "n_nonzero_opec_months": int((sdf["z_kaenzig_surprise"] != 0.0).sum()),
            "irfs_per_10pct_real_oil": irfs,
            "focal_h12_primary_holm_fwer": {
                nm: {
                    "lp_iv_effect": irfs[nm][h12_idx]["lp_iv_effect"],
                    "lp_iv_p_raw": raw_ps[i],
                    "lp_iv_p_holm": holm_iv[i],
                    "ar_p_raw": ar_ps[i],
                    "ar_p_holm": holm_ar[i],
                    "ar_ci95": irfs[nm][h12_idx]["ar_ci95"],
                    "naive_lp_ols_effect": irfs[nm][h12_idx]["naive_lp_ols_effect"],
                    "horizon_verdict": irfs[nm][h12_idx]["horizon_verdict"],
                }
                for i, nm in enumerate(prim_names)
            },
        }

    # Vintage revision comparison between 2017M12 and 2025M12 over overlapping 1983M04–2017M12
    ov_17 = df_2017.loc["1983-04":"2017-12", "z_kaenzig_surprise"]
    ov_25 = df_2025_full.loc["1983-04":"2017-12", "z_kaenzig_surprise"]
    vintage_rev = {
        "overlap_span": "1983-04..2017-12",
        "corr_2017_vs_2025_vintage": round(float(ov_17.corr(ov_25)), 6),
        "max_abs_diff": round(float((ov_17 - ov_25).abs().max()), 5),
        "note": "PC1 loadings shift slightly when re-estimated on the extended 1983–2025 announcement set.",
    }

    # Exact Känzig (2021, AER) Proxy-SVAR(12) reproduction across published 1975–2017 & updated 1975–2019 / 1975–2025 samples!
    proxy_svar = {
        "aer2021_baseline_1975M01_2017M12": run_kaenzig_proxy_svar(df_2017.loc["1975-01":"2017-12"], n_lags=12, n_boot=400, seed=2021),
        "aer2021_futures_1983M04_2017M12": run_kaenzig_proxy_svar(df_2017.loc["1983-04":"2017-12"], n_lags=12, n_boot=400, seed=2022),
        "precovid_2025v_1975M01_2019M12": run_kaenzig_proxy_svar(df_2025_pre.loc["1975-01":"2019-12"], n_lags=12, n_boot=400, seed=2023),
        "full_2025v_1975M01_2025M12": run_kaenzig_proxy_svar(df_2025_full.loc["1975-01":"2025-12"], n_lags=12, n_boot=400, seed=2024),
    }

    id_audit = _audit_kaenzig_identification_strategy(samples["aer2021_futures_1983M04_2017M12"], df_2025_full)
    quarterly_comp = _run_quarterly_us_comparison_and_overid(df_2025_full, us_q_path)
    exp_design = run_oil_experiment_design_analysis()

    return {
        "manifest": manifest,
        "vintage_revision_audit": vintage_rev,
        "identification_audit": id_audit,
        "proxy_svar_kaenzig_reproduction": proxy_svar,
        "monthly_kaenzig_reproduction": monthly_results,
        "quarterly_us_and_m5_overid_comparison": quarterly_comp,
        "experiment_designer_oil_application": exp_design,
    }
