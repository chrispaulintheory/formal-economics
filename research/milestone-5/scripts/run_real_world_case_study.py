"""Execute the Milestone 5 Real-World Causal Identification Case Study (§16):
External Energy-Price Supply Shocks and US Domestic Inflation (1990Q1–2026Q2)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
M4_DIR = ROOT / "research" / "milestone-4"
M5_DIR = ROOT / "research" / "milestone-5"
sys.path.insert(0, str(M5_DIR / "src"))

from m5.empirical.measurement_repairs import build_repaired_us_panel
from m5.empirical.oil_supply_case_study import run_energy_shock_case_study


def main() -> None:
    t0 = time.time()
    proc_path = M5_DIR / "data" / "processed" / "US_repaired_quarterly.csv"
    if proc_path.exists():
        us_df = pd.read_csv(proc_path, index_col=0)
    else:
        us_df, _ = build_repaired_us_panel(M4_DIR / "data", M5_DIR / "data")
        proc_path.parent.mkdir(parents=True, exist_ok=True)
        us_df.to_csv(proc_path)

    res = run_energy_shock_case_study(us_df)
    res["runtime_seconds"] = round(time.time() - t0, 2)

    out_path = M5_DIR / "results" / "real_world_oil_case_study.json"
    out_path.write_text(json.dumps(res, indent=2))

    print(f"[M5 Real-World Case Study] Done in {res['runtime_seconds']}s ({res['sample']}) -> {out_path}")
    print("  Lead placebo on Z_oil_supply:", res["lead_placebo_z"])
    print("  Certificates: obs_only identified =", res["certificates"]["observational_only"]["identified_under_stated_assumptions"],
          "| lp_iv identified =", res["certificates"]["lp_iv_external_supply"]["identified_under_stated_assumptions"])
    print("  Layer verdicts:")
    for lname, ldoc in res["layers_summary"].items():
        print(f"    {lname:26s}: {ldoc['verdict']}")
    print("\n  Impulse Responses per +10% Exogenous Oil Price Shock (LP-IV vs Naive LP-OLS):")
    for out_name, rows in res["irfs_per_10pct_oil_shock"].items():
        print(f"    Outcome: {out_name}")
        for r in rows:
            if r["horizon_q"] in (0, 1, 2, 4, 8):
                print(
                    f"      h={r['horizon_q']}: IV={r['lp_iv_effect']:+.3f} (SE={r['lp_iv_se']:.3f}, p={r['lp_iv_p']:.4f}, F={r['first_stage_f']:.1f}, AR_p={r['anderson_rubin_p']:.4f}) "
                    f"| OLS={r['naive_lp_ols_effect']:+.3f} (p={r['naive_lp_ols_p']:.4f})"
                )
    print("\n  Robustness checks:")
    for rname, rval in res["robustness_checks"].items():
        print(f"    {rname:30s}: IV={rval['lp_iv_effect']:+.3f} (SE={rval['lp_iv_se']:.3f}, p={rval['lp_iv_p']:.4f}, F={rval['first_stage_f']:.1f})")


if __name__ == "__main__":
    main()
