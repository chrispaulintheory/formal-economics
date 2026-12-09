"""Run all 5 transparent synthetic world validation experiments and save machine-readable JSON."""
import json
import sys
from pathlib import Path

M4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(M4 / "src"))

from m4.synthetic.worlds import run_all_five_synthetic_worlds


def main():
    out_dir = M4 / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    res = run_all_five_synthetic_worlds(seeds=(42, 137))
    out_path = out_dir / "synthetic_results.json"
    out_path.write_text(json.dumps(res, indent=2))
    print("=== SYNTHETIC WORLD VALIDATION SUMMARY ===")
    for label, block in res.items():
        for run in block["runs"]:
            print(
                f"{run['world_label']:38s} | status={run['identification_status']:38s} | "
                f"top={run['top_model']:20s} ({run['top_rmse_1q']:.3f} vs null {run['null_rmse_1q']:.3f}, "
                f"gain={run['gain_vs_null']:.1%}, LB_p={run['misspecification_diagnostics']['ljung_box_lag4_pvalue']:.4f})"
            )
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()
