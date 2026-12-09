"""Execute the Pre-Registered Milestone 6 Oil-Supply vs. Global-Demand Study (§§15–19)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
M6_DIR = ROOT / "research" / "milestone-6"
sys.path.insert(0, str(M6_DIR / "src"))

from m6.empirical import build_oil_data_manifest, run_full_oil_discrimination_study


def main() -> None:
    t0 = time.time()
    kaenzig_dir = M6_DIR / "data" / "raw" / "kaenzig"
    us_q_path = ROOT / "research" / "milestone-5" / "data" / "processed" / "US_repaired_quarterly.csv"

    manifest = build_oil_data_manifest(kaenzig_dir, us_q_path)
    man_path = M6_DIR / "data" / "m6_oil_data_manifest.json"
    man_path.parent.mkdir(parents=True, exist_ok=True)
    man_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print("[M6 Oil Study] Executing Känzig (2021 AER) replication, identification audit, quarterly overid, and BOED design...")
    res = run_full_oil_discrimination_study(kaenzig_dir, us_q_path)
    res["runtime_seconds"] = round(time.time() - t0, 2)

    out_path = M6_DIR / "results" / "m6_oil_discrimination_results.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(res, indent=2), encoding="utf-8")

    aer = res["monthly_kaenzig_reproduction"]["aer2021_futures_1983M04_2017M12"]["focal_h12_primary_holm_fwer"]
    print(f"\n=== Känzig (2021) AER Futures Sample (1983M04–2017M12) Focal h=12M per +10% Real Oil ({res['runtime_seconds']}s) ===")
    for k, v in aer.items():
        print(f"  {k:10s}: IV={v['lp_iv_effect']:+.4f} (p={v['lp_iv_p_raw']}, Holm={v['lp_iv_p_holm']}, AR95={v['ar_ci95']}), OLS={v['naive_lp_ols_effect']:+.4f}, verdict={v['horizon_verdict']}")
    print("\nBOED Oil Experiment Ranking:")
    for e in res["experiment_designer_oil_application"]["evaluated_experiments"]:
        print(f"  #{e['informativeness_rank']} {e['experiment']['experiment_id']:42s} EIG={e['expected_information_gain_bits']:.4f} bits, power80={e['discrimination_power_post80']:.2f}")
    print(f"\nSaved -> {out_path}")


if __name__ == "__main__":
    main()
