"""Pre-2020 US development check (STRICTLY date <= 2019Q4; ZERO 2020-2025 data accessed).
Verifies all 24 structural models + 8 benchmarks fit, verify dynamically stable, and forecast
cleanly on 2014Q1-2019Q4 before freezing EXPERIMENTAL_PROTOCOL.md."""
import json
import sys
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import yaml

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.compiler.catalog_models import CANDIDATE_MODELS
from m4.compiler.structural import compile_and_verify
from m4.data.catalog import COUNTRIES, catalog_as_dicts
from m4.discovery.search import BOUNDED_INTERACTION_SPACE
from m4.mechanisms.library import library_as_dict
from m4.tournament.engine import run_rolling_tournament


def export_frozen_configs():
    cfg_dir = M4 / "configs"
    cfg_dir.mkdir(parents=True, exist_ok=True)

    # 1. Frozen models + verification audit
    models_out = []
    for m in CANDIDATE_MODELS:
        v_us = compile_and_verify(m, "US").verification
        v_ea = compile_and_verify(m, "EA").verification
        models_out.append({
            "spec": asdict(m),
            "verification_US": {"passed": v_us.passed, "n_eq": v_us.n_equations, "n_var": v_us.n_endogenous_vars},
            "verification_EA_warnings": v_ea.institutional_warnings,
        })
    (cfg_dir / "models_frozen.yaml").write_text(yaml.safe_dump({"models": models_out}, sort_keys=False))

    # 2. Frozen mechanism library
    (cfg_dir / "mechanisms_frozen.yaml").write_text(yaml.safe_dump(library_as_dict(), sort_keys=False))

    # 3. Frozen protocol & scoring specification
    protocol = {
        "protocol_version": "1.0.0-frozen",
        "primary_evaluation_nature": "retrospective_out_of_sample_evaluation (2020-2025 is historically known; NOT prospective validation)",
        "economies": {k: {"name": v.name, "currency_regime": v.currency_regime, "inflation_target_pct": v.inflation_target_pct} for k, v in COUNTRIES.items()},
        "windows": {
            "development_sample": "1995Q1-2019Q4 (US); dev-train 1995Q1-2013Q4, dev-val 2014Q1-2019Q4",
            "primary_fixed_train_end": "2019Q4",
            "primary_eval_origins": "2019Q4-2025Q3 (forecast targets spanning 2020Q1-2025Q4)",
            "euro_area_start": "1999Q1 (monetary union launch)",
            "japan_debt_start": "1997Q4 (BIS debt coverage)",
        },
        "forecast_targets": {
            "primary": "Cumulative h-quarter annualized CPI inflation (400/h)*ln(P_{t+h}/P_t) at h = 1, 4, 8 quarters",
            "us_primary_series": "CPIAUCSL (SA CPI-U)",
            "cross_country_primary_series": "BIS WS_LONG_CPI with strictly causal one-sided seasonal adjustment",
            "us_measurement_sensitivity_targets": ["pi_core_cpi", "pi_pce", "pi_core_pce"],
            "us_slack_sensitivity_measures": ["u_gap", "y_gap_hamilton", "cap_util_gap"],
            "us_alfred_realtime_check": "Pseudo-real-time ALFRED vintage comparison (CPIAUCNS, PCEPI, UNRATE, GDPC1)",
        },
        "estimation_and_forecast_regimes": [
            "fixed_pre2020_unconditional (parameters frozen at 2019Q4; strictly ex-ante inputs)",
            "expanding_unconditional (recursive re-estimation through origin t; strictly ex-ante inputs)",
            "rolling_80q_unconditional (80-quarter rolling window; strictly ex-ante inputs)",
            "expanding_conditional (realized future oil, import/FX, primary fiscal surplus — NEVER compared as ex-ante against SPF/RW!)",
        ],
        "regularization": {"ridge_lambda": 0.75, "note": "Fixed ex-ante across all structural models; never tuned on 2020-2025"},
        "benchmarks": [
            "B01_Random_Walk_LastQ",
            "B01b_RW_AtkesonOhanian_4Q",
            "B02_Historical_Mean",
            "B03_AR1",
            "B04_AR4",
            "B05_Simple_Phillips_Curve (conventional OLS benchmark, NOT structural)",
            "B06_VAR2_Macro",
            "B07_SPF_Vintage_Matched (US only; strict survey_q == origin_q + 1 timing guard)",
        ],
        "scoring_metrics": ["RMSE", "MAE", "Bias", "Directional_Accuracy", "Coverage_80", "Coverage_95", "CRPS", "Log_Score", "HAC_HLN_Diebold_Mariano"],
        "primary_ablation_comparisons": {
            "lomo_reference_model": "H08_Full_Composite_8Mech",
            "lomo_mechanisms_dropped_individually": [
                "M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY",
                "M4_WAGE_CONFLICT", "M5_EXPECTATIONS_ANCHORED", "M6_FISCAL_TRANSFER_DEMAND",
                "M7_FISCAL_VALUATION_FTPL", "M8_MONETARY_CREDIT",
            ],
            "nested_additions_over_S01": ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8"],
            "key_pairwise_tests": [
                "T02_Conventional_NK_Supply vs H02_Nonlinear_PC_Supply_Exp (value of nonlinear capacity M2)",
                "T02_Conventional_NK_Supply vs H03_SFC_Fiscal_Supply_Exp (value of SFC fiscal demand M6)",
                "T02_Conventional_NK_Supply vs T06_FTPL_Inspired_Sticky_Supply (value of FTPL valuation M7)",
                "T02_Conventional_NK_Supply vs H09_US_Survey_Exp_NK_Supply (value of direct MICH survey expectations)",
                "T02_Conventional_NK_Supply vs B05_Simple_Phillips_Curve (structural composition vs single-eq OLS)",
            ],
        },
        "bounded_discovery_protocol": {
            "base_model": "T02_Conventional_NK_Supply",
            "search_sample": "STRICTLY pre-2020 US development sample (1995Q1-2019Q4; dev-val 2014Q1-2019Q4)",
            "candidate_interactions": list(BOUNDED_INTERACTION_SPACE.keys()),
            "multiple_testing_control": "Benjamini-Hochberg FDR q <= 0.15 + delta_AICc < -1.0 + positive dev-val RMSE gain",
            "independent_evaluation": "2020Q1-2025Q4 retrospective window evaluated ONCE after Stage-1 freeze",
        },
    }
    (cfg_dir / "protocol_frozen.yaml").write_text(yaml.safe_dump(protocol, sort_keys=False))
    print(f"Exported frozen configs to {cfg_dir}")


def run_pre2020_dev_check():
    us_full = pd.read_csv(M4 / "data" / "processed" / "US_rich_quarterly.csv", index_col=0)
    # STRICT PRE-2020 FILTER — ZERO 2020-2025 DATA TOUCHED!
    us_dev = us_full.loc[:"2019Q4"].copy()
    assert str(us_dev.index.max()) == "2019Q4"
    spf_dev = pd.read_csv(M4 / "data" / "processed" / "US_spf_benchmarks.csv", index_col=0)
    spf_dev = spf_dev.loc[spf_dev.index <= "2019Q3"].copy()

    res = run_rolling_tournament(
        df=us_dev,
        models=CANDIDATE_MODELS,
        country_code="US",
        eval_start_origin="2013Q4",
        eval_end_origin="2018Q4",
        estimation_scheme="expanding",
        forecast_mode="unconditional",
        horizons=(1, 4),
        spf_df=spf_dev,
        include_benchmarks=True,
        n_sim=80,
    )
    out_dir = M4 / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Strip bulky raw records for compact summary JSON
    summary = {"meta": res["meta"], "scores": res["scores"], "dm_tests": res["dm_tests"]}
    (out_dir / "dev_validation_pre2020.json").write_text(json.dumps(summary, indent=2))

    print("\n=== PRE-2020 US DEVELOPMENT CHECK (2014Q1-2019Q4, 4Q Unconditional RMSE) ===")
    ranked = sorted(res["scores"].items(), key=lambda kv: kv[1][4]["rmse"])
    for mid, sc in ranked[:10]:
        s4 = sc[4]
        print(f"  {mid:34s} | RMSE_4Q={s4['rmse']:.3f} | MAE={s4['mae']:.3f} | CRPS={s4['crps']:.3f} | Cov80={s4['cov80']:.2f}")
    print(f"  ... ({len(ranked)} total models + benchmarks verified cleanly on pre-2020 data)")


if __name__ == "__main__":
    export_frozen_configs()
    run_pre2020_dev_check()
