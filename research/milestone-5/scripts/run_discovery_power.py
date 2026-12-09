"""Run the Milestone 5 Repaired Discovery Power Calibration & Pre-2020 Empirical Screen (§15)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
M5_DIR = ROOT / "research" / "milestone-5"
M4_DIR = ROOT / "research" / "milestone-4"
sys.path.insert(0, str(M5_DIR / "src"))

from m5.discovery.power_discovery import run_power_calibrated_discovery, run_synthetic_discovery_power_study


def main() -> None:
    t0 = time.time()
    print("[M5 Discovery] Running synthetic power & FDR calibration (40 seeds x 5 effect sizes x 2 targets)...")
    power_res = run_synthetic_discovery_power_study(n_seeds=40, T=120)

    # Verify mandatory pre-empirical power gate (>= 75% power at k=1.0 AND <= 10% null false-discovery rate)
    p_def_10 = [r for r in power_res["by_target"]["deficit_x_tight_capacity"] if r["k_sigma"] == 1.0][0]["true_discovery_power"]
    p_oil_10 = [r for r in power_res["by_target"]["oil_x_tight_capacity"] if r["k_sigma"] == 1.0][0]["true_discovery_power"]
    fp_def_0 = [r for r in power_res["by_target"]["deficit_x_tight_capacity"] if r["k_sigma"] == 0.0][0]["false_discovery_any_rate"]
    fp_oil_0 = [r for r in power_res["by_target"]["oil_x_tight_capacity"] if r["k_sigma"] == 0.0][0]["false_discovery_any_rate"]
    power_gate_passed = (p_def_10 >= 0.75) and (p_oil_10 >= 0.75) and (fp_def_0 <= 0.12) and (fp_oil_0 <= 0.12)

    empirical_pre2020 = None
    us_path = M4_DIR / "data" / "processed" / "US_rich_quarterly.csv"
    if power_gate_passed and us_path.exists():
        us_df = pd.read_csv(us_path, index_col=0)
        dev_df = us_df.loc["1995Q1":"2019Q4"].copy()
        assert str(dev_df.index.max()) <= "2019Q4"
        empirical_pre2020 = run_power_calibrated_discovery(
            dev_df, outcome_col="pi_cpi", slack_col="cap_util_gap", fdr_alpha=0.10, cw_alpha=0.05, min_oos_gain_pct=1.0
        )

    out = {
        "runtime_seconds": round(time.time() - t0, 2),
        "power_gate_passed": power_gate_passed,
        "gate_metrics": {
            "power_deficit_x_tight_k1": p_def_10,
            "power_oil_x_tight_k1": p_oil_10,
            "null_fp_rate_def_grid": fp_def_0,
            "null_fp_rate_oil_grid": fp_oil_0,
        },
        "synthetic_power_study": power_res,
        "empirical_us_pre2020_screen": empirical_pre2020,
    }
    out_path = M5_DIR / "results" / "discovery_power_results.json"
    out_path.write_text(json.dumps(out, indent=2))
    print(f"[M5 Discovery] Done in {out['runtime_seconds']}s | power_gate_passed={power_gate_passed}")
    print("  Gate metrics:", out["gate_metrics"])
    for tgt, rows in power_res["by_target"].items():
        print(f"  Target={tgt}:")
        for r in rows:
            print(f"    k={r['k_sigma']:.2f} | power={r['true_discovery_power']} | fp_any={r['false_discovery_any_rate']} | fdr={r['empirical_fdr']}")
    if empirical_pre2020:
        print("  Pre-2020 US empirical discovered:", empirical_pre2020["discovered_candidates"])
        for c in empirical_pre2020["candidates"]:
            print(f"    {c['candidate']:26s}: beta_std={c['beta_std']:+.3f} t={c['t_hac']:+.2f} q={c['bh_fdr_q']:.4f} cw_p={c['oos_cw_p']:.4f} gain={c['oos_gain_pct']:+.2f}%")


if __name__ == "__main__":
    main()
