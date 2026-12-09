"""Run Milestone 5 Empirical Measurement Repairs, Repaired Benchmarks, Fiscal Placebo Battery,
and Power-Calibrated Pre-2020 Discovery Screen (§13, §15)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
M4_DIR = ROOT / "research" / "milestone-4"
M5_DIR = ROOT / "research" / "milestone-5"
sys.path.insert(0, str(M5_DIR / "src"))

from m5.discovery.power_discovery import run_power_calibrated_discovery
from m5.empirical.measurement_repairs import (
    build_repaired_us_panel,
    evaluate_fixed_regime_repaired_benchmarks,
    evaluate_repaired_spf_benchmark,
    evaluate_us_fiscal_placebo_battery,
)


def main() -> None:
    t0 = time.time()
    us_df, panel_audit = build_repaired_us_panel(M4_DIR / "data", M5_DIR / "data")
    proc_path = M5_DIR / "data" / "processed" / "US_repaired_quarterly.csv"
    proc_path.parent.mkdir(parents=True, exist_ok=True)
    us_df.to_csv(proc_path)

    spf_repaired = evaluate_repaired_spf_benchmark(M4_DIR / "data", us_df)
    fixed_repaired = evaluate_fixed_regime_repaired_benchmarks(us_df)
    fiscal_placebos = evaluate_us_fiscal_placebo_battery(us_df)

    # Run power-calibrated discovery screen strictly on pre-2020 US data (zero 2020-2025 leakage!)
    dev_df = us_df.loc["1995Q1":"2019Q4"].copy()
    assert str(dev_df.index.max()) <= "2019Q4"
    emp_discovery = run_power_calibrated_discovery(
        dev_df, outcome_col="pi_cpi", slack_col="cap_util_gap", fdr_alpha=0.10, cw_alpha=0.05, min_oos_gain_pct=1.0
    )

    # Also explicitly document missing cross-country wage & direct fiscal coverage (Layer A)
    cross_country_measurement_audit = {
        "US": {"direct_cash_flow_fiscal": "ADEQUATE (BEA NIPA + FYGFDPUN)", "wages": "ADEQUATE (ULCNFB, AHETPI)"},
        "GBR": {"direct_cash_flow_fiscal": "MEASUREMENT_INADEQUATE (no unauth FRED quarterly cash-flow primary balance)", "wages": "ADEQUATE (LCEAMN01GBQ661S)"},
        "EA": {"direct_cash_flow_fiscal": "MEASUREMENT_INADEQUATE & INSTITUTIONALLY_INAPPLICABLE (monetary union, no single sovereign treasury)", "wages": "MEASUREMENT_INADEQUATE (missing harmonized series)"},
        "CAN": {"direct_cash_flow_fiscal": "MEASUREMENT_INADEQUATE (no unauth FRED quarterly cash-flow primary balance)", "wages": "MEASUREMENT_INADEQUATE (missing harmonized series)"},
        "AUS": {"direct_cash_flow_fiscal": "MEASUREMENT_INADEQUATE (no unauth FRED quarterly cash-flow primary balance)", "wages": "ADEQUATE (LCEAMN01AUQ661S)"},
        "JPN": {"direct_cash_flow_fiscal": "MEASUREMENT_INADEQUATE (no unauth FRED quarterly cash-flow primary balance)", "wages": "ADEQUATE (LCEAMN01JPQ661S)"},
    }

    out = {
        "version": "m5_empirical_repairs_v1",
        "runtime_seconds": round(time.time() - t0, 2),
        "us_panel_audit": panel_audit,
        "spf_repaired": spf_repaired,
        "fixed_regime_repaired_benchmarks": fixed_repaired,
        "us_fiscal_placebo_battery_2020_2025": fiscal_placebos,
        "pre2020_power_calibrated_discovery": emp_discovery,
        "cross_country_measurement_audit": cross_country_measurement_audit,
    }
    out_path = M5_DIR / "results" / "empirical_repairs_results.json"
    out_path.write_text(json.dumps(out, indent=2))

    print(f"[M5 Empirical Repairs] Done in {out['runtime_seconds']}s -> {out_path}")
    print("  Panel audit:", json.dumps(panel_audit, indent=2))
    print("  SPF repaired:", json.dumps(spf_repaired, indent=2))
    print("  Fixed-regime repaired benchmarks:", json.dumps(fixed_repaired, indent=2))
    print("  Fiscal placebo battery:")
    for k, v in fiscal_placebos.items():
        print(f"    {k:30s}: main_gain={v['true_lag_t_minus_1']['gain_pct']:+.2f}% (p={v['true_lag_t_minus_1']['p_onesided']:.4f}) | lag5={v['placebo_lag_t_minus_5']['gain_pct']:+.2f}% | lag9={v['placebo_lag_t_minus_9']['gain_pct']:+.2f}% | passes={v['passes_timing_placebo_bar']}")
    print("  Pre-2020 US discovery survivors:", emp_discovery["discovered_candidates"])
    for c in emp_discovery["candidates"]:
        print(f"    {c['candidate']:26s}: beta_std={c['beta_std']:+.3f} t={c['t_hac']:+.2f} q_hac={c['bh_fdr_q']:.4f} q_cw={c['oos_cw_bh_q']:.4f} gain={c['oos_gain_pct']:+.2f}%")


if __name__ == "__main__":
    main()
