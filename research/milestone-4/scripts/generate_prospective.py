"""Generate genuine timestamped 1-to-8-quarter-ahead prospective predictions (Milestone 4 §16).

Strictly distinguishes:
  - NOWCAST / UNRELEASED quarters (calendar quarters already started or ended before forecast
    generation date 2026-12-08 whose official quarterly GDP/CPI release is not yet final, e.g. 2026Q4)
  - GENUINE FUTURE PROSPECTIVE quarters (2027Q1 through 2028Q3, strictly in the future as of 2026-12-08!).

Registers unconditional forecasts for the United States (from latest complete quarterly cutoff 2026Q3)
and the 5 international economies (from latest complete quarterly cutoff 2026Q2/2026Q3), alongside
latest benchmark predictions (Philadelphia Fed SPF 2026Q4, Atkeson-Ohanian RW, AR(4)), plus one
explicitly labeled conditional scenario (oil-shock stress scenario) clearly separated from unconditional calls.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.benchmarks.models import forecast_benchmarks
from m4.compiler.catalog_models import MODEL_BY_ID
from m4.data.catalog import COUNTRIES
from m4.estimation.structural_model import fit_structural_model, forecast_structural_model


def _git_head() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(M4.parent.parent)).decode().strip()
    except Exception:
        return "unknown"


def _quarter_classification(target_q: str, generation_date: str = "2026-12-08") -> str:
    """Classify target quarter relative to generation date (2026-12-08 -> inside 2026Q4)."""
    if target_q <= "2026Q3":
        return "NOWCAST_UNRELEASED_HISTORICAL"
    if target_q == "2026Q4":
        return "NOWCAST_IN_PROGRESS_QUARTER"
    return "GENUINE_PROSPECTIVE_FUTURE"


def _eval_date_for_quarter(q_str: str) -> str:
    p = pd.Period(q_str, freq="Q")
    # Official quarterly CPI/GDP first release arrives ~45 days after quarter end
    end_d = p.end_time.date()
    return (end_d + dt.timedelta(days=45)).isoformat()


def generate_prospective() -> dict:
    manifest = json.loads((M4 / "data" / "data_manifest.json").read_text())
    gen_utc = dt.datetime.now(dt.timezone.utc).isoformat()
    commit = _git_head()

    us_df = pd.read_csv(M4 / "data" / "processed" / "US_rich_quarterly.csv", index_col=0)
    # Ragged-edge stock carry-forward ONLY for 1-quarter lagged BIS/Treasury stock ratios at 2026Q3
    # (prevents resetting 2026Q3 starting debt/credit stock to training-window median 90%!)
    for stock_col in ("gov_debt_gdp", "priv_credit_gdp", "d_debt_gdp", "d_priv_credit_gdp", "priv_debt_service"):
        if stock_col in us_df.columns:
            us_df[stock_col] = us_df[stock_col].ffill(limit=1)
    spf_df = pd.read_csv(M4 / "data" / "processed" / "US_spf_benchmarks.csv", index_col=0)

    # Top diverse structural models registered prospectively:
    # 1. T02_Conventional_NK_Supply (standard open-economy NK + supply + expectations)
    # 2. H02_Nonlinear_PC_Supply_Exp (adds nonlinear capacity convexity M2)
    # 3. H03_SFC_Fiscal_Supply_Exp (adds SFC fiscal-transfer demand M6)
    # 4. T06_FTPL_Inspired_Sticky_Supply (adds FTPL fiscal-valuation proxy M7)
    # 5. H08_Full_Composite_8Mech (encompassing regularized 8-mechanism composite)
    # 6. H09_US_Survey_Exp_NK_Supply (US-only direct MICH household survey expectations)
    us_models = [
        "T02_Conventional_NK_Supply",
        "H02_Nonlinear_PC_Supply_Exp",
        "H03_SFC_Fiscal_Supply_Exp",
        "T06_FTPL_Inspired_Sticky_Supply",
        "H08_Full_Composite_8Mech",
        "H09_US_Survey_Exp_NK_Supply",
    ]

    us_origin = str(us_df.index[-1])  # 2026Q3
    horizons = (1, 2, 3, 4, 5, 6, 7, 8)
    origin_p = pd.Period(us_origin, freq="Q")

    # Fit US benchmarks at latest cutoff (including latest SPF 2026Q4 survey -> origin 2026Q3!)
    us_bench = forecast_benchmarks(
        us_df, horizons=horizons, target_col="pi_cpi", slack_col="u_gap",
        spf_df=spf_df, origin_quarter=us_origin,
    )

    records = []
    # Unconditional US forecasts (1..8Q ahead: 2026Q4 through 2028Q3!)
    for mid in us_models:
        spec = MODEL_BY_ID[mid]
        fit = fit_structural_model(spec, us_df, country_code="US", target_col="pi_cpi", slack_col="u_gap", ridge=0.75)
        fc = forecast_structural_model(fit, us_df, horizons=horizons, mode="unconditional", n_sim=500, seed=20261208)
        for h in horizons:
            tq = str(origin_p + h)
            fh = fc["horizons"][h]
            spf_pt = us_bench.get("B07_SPF_Vintage_Matched", {}).get("horizons", {}).get(h, {}).get("point_cum")
            ao_pt = us_bench["B01b_RW_AtkesonOhanian_4Q"]["horizons"][h]["point_cum"]
            ar4_pt = us_bench["B04_AR4"]["horizons"][h]["point_cum"]
            records.append({
                "economy": "US",
                "currency_regime": "sovereign_fiat",
                "model_id": mid,
                "model_version": "m4-v1.0.0-frozen",
                "forecast_type": "UNCONDITIONAL",
                "conditioning_assumptions": "None (strictly ex-ante information <= 2026Q3; oil/import evolve via AR(1); fiscal/monetary/debt evolve endogenously)",
                "repository_commit_at_generation": commit,
                "data_pull_utc": manifest["fetched_at_utc"],
                "forecast_generation_utc": gen_utc,
                "data_cutoff_quarter": us_origin,
                "forecast_origin_quarter": us_origin,
                "horizon_quarters": h,
                "target_end_quarter": tq,
                "epistemic_timing": _quarter_classification(tq),
                "target_variable": "US CPIAUCSL cumulative h-quarter annualized inflation (%)",
                "point_cum_infl_pct": round(fh["point_cum"], 3),
                "std_cum_infl_pct": round(fh["std_cum"], 3),
                "pi80_lo_pct": round(fh["lo80_cum"], 3),
                "pi80_hi_pct": round(fh["hi80_cum"], 3),
                "pi95_lo_pct": round(fh["lo95_cum"], 3),
                "pi95_hi_pct": round(fh["hi95_cum"], 3),
                "point_q_infl_pct": round(fh["point_q"], 3),
                "implied_debt_gdp_pct": round(fh["debt_gdp_point"], 2),
                "implied_unrate_pct": round(fh["unrate_point"], 2),
                "implied_policy_rate_pct": round(fh["policy_rate_point"], 2),
                "benchmark_rw_ao_pct": round(ao_pt, 3),
                "benchmark_ar4_pct": round(ar4_pt, 3),
                "benchmark_spf_2026Q4_pct": round(spf_pt, 3) if spf_pt is not None else None,
                "scheduled_evaluation_date": _eval_date_for_quarter(tq),
                "scoring_procedure": "RMSE, MAE, 80%/95% interval coverage, Gaussian CRPS, and log score against first-release ALFRED and latest FRED CPIAUCSL",
            })

    # Also register ONE explicitly labeled US Conditional Stress Scenario (+60% annualized oil shock for 2Q + 2% GDP wider primary deficit)
    # so the prospective register also tests conditional discrimination between M3/M6/M7!
    stress_rows = pd.DataFrame({
        "pi_oil": [60.0, 60.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "pi_import": [10.0, 10.0, 2.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        "primary_surplus_gdp": [float(us_df["primary_surplus_gdp"].iloc[-1]) - 2.0] * 4 + [float(us_df["primary_surplus_gdp"].iloc[-1])] * 4,
    })
    for mid in ("T02_Conventional_NK_Supply", "H03_SFC_Fiscal_Supply_Exp", "T06_FTPL_Inspired_Sticky_Supply"):
        spec = MODEL_BY_ID[mid]
        fit = fit_structural_model(spec, us_df, country_code="US", target_col="pi_cpi", slack_col="u_gap", ridge=0.75)
        fc_c = forecast_structural_model(fit, us_df, horizons=(4, 8), mode="conditional", future_exog_df=stress_rows, n_sim=500, seed=20261209)
        for h in (4, 8):
            tq = str(origin_p + h)
            fh = fc_c["horizons"][h]
            records.append({
                "economy": "US",
                "currency_regime": "sovereign_fiat",
                "model_id": mid,
                "model_version": "m4-v1.0.0-frozen",
                "forecast_type": "CONDITIONAL_SCENARIO",
                "conditioning_assumptions": "Oil +60% annualized for 2026Q4-2027Q1 then 0%; Import +10% for 2Q; Primary deficit widens by +2.0% GDP for 4Q (explicit counterfactual stress scenario, NOT an unconditional forecast)",
                "repository_commit_at_generation": commit,
                "data_pull_utc": manifest["fetched_at_utc"],
                "forecast_generation_utc": gen_utc,
                "data_cutoff_quarter": us_origin,
                "forecast_origin_quarter": us_origin,
                "horizon_quarters": h,
                "target_end_quarter": tq,
                "epistemic_timing": _quarter_classification(tq),
                "target_variable": "US CPIAUCSL cumulative h-quarter annualized inflation (%)",
                "point_cum_infl_pct": round(fh["point_cum"], 3),
                "std_cum_infl_pct": round(fh["std_cum"], 3),
                "pi80_lo_pct": round(fh["lo80_cum"], 3),
                "pi80_hi_pct": round(fh["hi80_cum"], 3),
                "pi95_lo_pct": round(fh["lo95_cum"], 3),
                "pi95_hi_pct": round(fh["hi95_cum"], 3),
                "point_q_infl_pct": round(fh["point_q"], 3),
                "implied_debt_gdp_pct": round(fh["debt_gdp_point"], 2),
                "implied_unrate_pct": round(fh["unrate_point"], 2),
                "implied_policy_rate_pct": round(fh["policy_rate_point"], 2),
                "benchmark_rw_ao_pct": None,
                "benchmark_ar4_pct": None,
                "benchmark_spf_2026Q4_pct": None,
                "scheduled_evaluation_date": _eval_date_for_quarter(tq),
                "scoring_procedure": "Conditional scenario comparison only (scored iff actual energy/fiscal path matches conditioning path or via conditional replay)",
            })

    # Unconditional prospective forecasts for the 5 international economies (GBR, EA, CAN, AUS, JPN) at h=4, 8
    intl_models = ["T02_Conventional_NK_Supply", "H02_Nonlinear_PC_Supply_Exp", "T06_FTPL_Inspired_Sticky_Supply"]
    for code in ("GBR", "EA", "CAN", "AUS", "JPN"):
        cdf = pd.read_csv(M4 / "data" / "processed" / f"{code}_harmonized_quarterly.csv", index_col=0)
        for stock_col in ("gov_debt_gdp", "priv_credit_gdp", "d_debt_gdp", "d_priv_credit_gdp", "priv_debt_service"):
            if stock_col in cdf.columns:
                cdf[stock_col] = cdf[stock_col].ffill(limit=1)
        # Drop any trailing NaN rows on core target
        cdf = cdf.dropna(subset=["pi_cpi", "u_gap"])
        c_origin = str(cdf.index[-1])
        c_p = pd.Period(c_origin, freq="Q")
        c_bench = forecast_benchmarks(cdf, horizons=(4, 8), target_col="pi_cpi", slack_col="u_gap")
        for mid in intl_models:
            spec = MODEL_BY_ID[mid]
            fit = fit_structural_model(spec, cdf, country_code=code, target_col="pi_cpi", slack_col="u_gap", ridge=0.75)
            fc = forecast_structural_model(fit, cdf, horizons=(4, 8), mode="unconditional", n_sim=500, seed=20261208)
            for h in (4, 8):
                tq = str(c_p + h)
                fh = fc["horizons"][h]
                records.append({
                    "economy": code,
                    "currency_regime": COUNTRIES[code].currency_regime,
                    "model_id": mid,
                    "model_version": "m4-v1.0.0-frozen",
                    "forecast_type": "UNCONDITIONAL",
                    "conditioning_assumptions": f"None (strictly ex-ante information <= {c_origin}; BIS WS_LONG_CPI causal SA target)",
                    "repository_commit_at_generation": commit,
                    "data_pull_utc": manifest["fetched_at_utc"],
                    "forecast_generation_utc": gen_utc,
                    "data_cutoff_quarter": c_origin,
                    "forecast_origin_quarter": c_origin,
                    "horizon_quarters": h,
                    "target_end_quarter": tq,
                    "epistemic_timing": _quarter_classification(tq),
                    "target_variable": f"{code} BIS WS_LONG_CPI causal-SA cumulative h-quarter annualized inflation (%)",
                    "point_cum_infl_pct": round(fh["point_cum"], 3),
                    "std_cum_infl_pct": round(fh["std_cum"], 3),
                    "pi80_lo_pct": round(fh["lo80_cum"], 3),
                    "pi80_hi_pct": round(fh["hi80_cum"], 3),
                    "pi95_lo_pct": round(fh["lo95_cum"], 3),
                    "pi95_hi_pct": round(fh["hi95_cum"], 3),
                    "point_q_infl_pct": round(fh["point_q"], 3),
                    "implied_debt_gdp_pct": round(fh["debt_gdp_point"], 2),
                    "implied_unrate_pct": round(fh["unrate_point"], 2),
                    "implied_policy_rate_pct": round(fh["policy_rate_point"], 2),
                    "benchmark_rw_ao_pct": round(c_bench["B01b_RW_AtkesonOhanian_4Q"]["horizons"][h]["point_cum"], 3),
                    "benchmark_ar4_pct": round(c_bench["B04_AR4"]["horizons"][h]["point_cum"], 3),
                    "benchmark_spf_2026Q4_pct": None,
                    "scheduled_evaluation_date": _eval_date_for_quarter(tq),
                    "scoring_procedure": "RMSE, MAE, 80%/95% coverage, Gaussian CRPS against BIS WS_LONG_CPI causal-SA realizations",
                })

    out_dir = M4 / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "register_version": "1.0.0",
        "generated_utc": gen_utc,
        "data_pull_utc": manifest["fetched_at_utc"],
        "repository_commit": commit,
        "immutability_policy": "Original registered predictions must never be edited after commit; future forecasts must be registered as new versions.",
        "n_records": len(records),
        "records": records,
    }
    (out_dir / "prospective_forecasts.json").write_text(json.dumps(payload, indent=2))
    # Also write flat CSV for easy automated scoring in 2027-2028
    with open(out_dir / "prospective_forecasts.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)

    print(f"Registered {len(records)} prospective forecast records to results/prospective_forecasts.json & .csv")
    print("\n=== US UNCONDITIONAL PROSPECTIVE FORECASTS (Origin 2026Q3 -> 2027Q3 [4Q] & 2028Q3 [8Q]) ===")
    for r in records:
        if r["economy"] == "US" and r["forecast_type"] == "UNCONDITIONAL" and r["horizon_quarters"] in (4, 8):
            print(
                f"  {r['model_id']:32s} | h={r['horizon_quarters']}Q ({r['target_end_quarter']}, {r['epistemic_timing'][:11]}): "
                f"{r['point_cum_infl_pct']:.2f}% [{r['pi80_lo_pct']:.2f}, {r['pi80_hi_pct']:.2f}] "
                f"| RW_AO={r['benchmark_rw_ao_pct']:.2f}% | AR4={r['benchmark_ar4_pct']:.2f}% | SPF={r['benchmark_spf_2026Q4_pct']}"
            )
    return payload


if __name__ == "__main__":
    generate_prospective()
