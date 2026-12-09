"""M7 review: crossover of the v7.0.0 -> v7.0.1 diagnostics.py change on the frozen developer suite.

The developer reported the change as a single-line `or -> and` fix. The actual diff changes three
things in diagnose_model_inadequacy():
  (1) Stage 6 operator  `or`  -> `and`
  (2) Stage 6 threshold 0.14 -> 0.16
  (3) Stage 7 threshold 0.18 -> 0.10
This script runs the frozen developer synthetic suite (identical seeds 77001, reps 25, N 360) with
an arbitrary m7 source tree on sys.path so each component can be isolated.

Usage: python -I crossover_v700_v701.py --src <path-to-m7-src-parent> --label <name> --out <json>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.src)
    from m7.oil_dynamic import run_dynamic_oil_synthetic_suite  # noqa: E402
    import m7.inadequacy.diagnostics as dg  # noqa: E402

    syn = run_dynamic_oil_synthetic_suite(reps=25, base_seed=77001, n=360, sesoi_raw=0.10)
    out = {
        "label": a.label,
        "diagnostics_file": dg.__file__,
        "s06_false_missing": syn["S06_structural_variance_break_2020_type"]["false_missing_mechanism_rate"],
        "s07_false_missing": syn["S07_incorrect_noise_scale_and_heavy_tails"]["combined_false_missing_rate"],
        "s10_omitted_detect": syn["S10_sequential_evidence_and_omitted_path"]["genuine_omitted_path_detection_rate"],
        "s01_false_contradiction": syn["S01_contemp_and_lagged_confounding"]["false_contradiction_rate"],
        "full": syn,
    }
    Path(a.out).write_text(json.dumps(out, indent=2, sort_keys=True))
    print(a.label, out["s06_false_missing"], out["s07_false_missing"], out["s10_omitted_detect"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
