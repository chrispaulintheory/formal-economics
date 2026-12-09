"""Run the Frozen Bounded Dynamic Oil-Supply vs. Global-Demand Integration Evaluation (Milestone 7 §§16–18)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

import yaml

M7_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = M7_DIR.parents[1]
sys.path.insert(0, str(M7_DIR / "src"))

from m7.oil_dynamic import run_dynamic_oil_synthetic_suite, run_empirical_kaenzig_integration


def evaluate_frozen_criteria(cfg: Dict[str, Any], syn: Dict[str, Any]) -> Dict[str, Any]:
    bars = cfg["acceptance_criteria_frozen"]
    checks: Dict[str, Dict[str, Any]] = {}

    def _rec(cid: str, observed: Any, target: str, passed: bool) -> None:
        checks[cid] = {"observed": observed, "target": target, "passed": bool(passed)}

    s01 = syn["S01_contemp_and_lagged_confounding"]
    _rec("s01_abs_bias", s01["abs_bias"], f"<= {bars['s01_contemp_backdoor_abs_bias_max']}", s01["abs_bias"] <= bars["s01_contemp_backdoor_abs_bias_max"])
    lo, hi = bars["s01_ci95_coverage_range"]
    _rec("s01_ci95_coverage", s01["ci95_coverage"], f"in [{lo}, {hi}]", lo <= s01["ci95_coverage"] <= hi)

    s02 = syn["S02_dynamic_feedback_with_shifter"]
    _rec("s02_abs_bias", s02["abs_bias"], f"<= {bars['s02_feedback_shifter_abs_bias_max']}", s02["abs_bias"] <= bars["s02_feedback_shifter_abs_bias_max"])
    _rec("s02_false_contradiction", s02["false_contradiction_rate"], f"<= {bars['s02_feedback_false_contradiction_max']}", s02["false_contradiction_rate"] <= bars["s02_feedback_false_contradiction_max"])

    s03 = syn["S03_weak_identifying_variation"]
    _rec("s03_weak_iv_false_contradiction", s03["false_contradiction_rate"], f"<= {bars['s03_weak_iv_false_contradiction_max']}", s03["false_contradiction_rate"] <= bars["s03_weak_iv_false_contradiction_max"])
    _rec("s03_weak_iv_ar_coverage", s03["ar_ci95_coverage"], f">= {bars['s03_weak_iv_ar_coverage_min']}", s03["ar_ci95_coverage"] >= bars["s03_weak_iv_ar_coverage_min"])

    s04 = syn["S04_invalid_instruments_detectable"]
    _rec("s04_invalid_iv_detection", s04["detection_rate"], f">= {bars['s04_invalid_iv_detection_min']}", s04["detection_rate"] >= bars["s04_invalid_iv_detection_min"])

    s05 = syn["S05_measurement_error_with_valid_iv"]
    _rec("s05_meas_error_false_contradiction", s05["false_contradiction_rate"], f"<= {bars['s05_measurement_error_iv_false_contradiction_max']}", s05["false_contradiction_rate"] <= bars["s05_measurement_error_iv_false_contradiction_max"])

    s06 = syn["S06_structural_variance_break_2020_type"]
    _rec("s06_var_break_false_missing_mech", s06["false_missing_mechanism_rate"], f"<= {bars['s06_variance_break_false_missing_mech_max']}", s06["false_missing_mechanism_rate"] <= bars["s06_variance_break_false_missing_mech_max"])

    s07 = syn["S07_incorrect_noise_scale_and_heavy_tails"]
    _rec("s07_nuisance_false_missing_mech", s07["combined_false_missing_rate"], f"<= {bars['s07_nuisance_false_missing_mech_max']}", s07["combined_false_missing_rate"] <= bars["s07_nuisance_false_missing_mech_max"])

    s08 = syn["S08_observational_equivalence_price_cpi"]
    _rec("s08_obs_equiv_abstention", s08["abstention_rate"], f">= {bars['s08_obs_equiv_abstention_min']}", s08["abstention_rate"] >= bars["s08_obs_equiv_abstention_min"])

    s09 = syn["S09_invalid_experimental_assumptions"]
    _rec("s09_aware_confident_wrong", s09["assumption_aware_confident_wrong_rate"], f"<= {bars['s09_assumption_aware_confident_wrong_max']}", s09["assumption_aware_confident_wrong_rate"] <= bars["s09_assumption_aware_confident_wrong_max"])
    _rec(
        "s09_aware_beats_naive_risk",
        {"aware": s09["assumption_aware_confident_wrong_rate"], "naive": s09["naive_assumption_blind_confident_wrong_rate"]},
        "aware < naive",
        s09["assumption_aware_confident_wrong_rate"] < s09["naive_assumption_blind_confident_wrong_rate"],
    )

    s10 = syn["S10_sequential_evidence_and_omitted_path"]
    _rec("s10_duplicate_rejection", s10["duplicate_rejection_rate"], f"== {bars['s10_duplicate_rejection_rate']}", s10["duplicate_rejection_rate"] >= bars["s10_duplicate_rejection_rate"])
    _rec("s10_omitted_path_detection", s10["genuine_omitted_path_detection_rate"], f">= {bars['s10_genuine_omitted_path_detection_min']}", s10["genuine_omitted_path_detection_rate"] >= bars["s10_genuine_omitted_path_detection_min"])

    n_pass = sum(1 for c in checks.values() if c["passed"])
    return {
        "n_passed": n_pass,
        "n_total": len(checks),
        "all_passed": n_pass == len(checks),
        "criteria": checks,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, default=M7_DIR / "configs" / "m7_dynamic_oil_protocol_frozen.yaml")
    ap.add_argument("--out", type=Path, default=M7_DIR / "results" / "m7_dynamic_oil_results.json")
    args = ap.parse_args()

    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    s_cfg = cfg["synthetic_integration_suite"]
    syn = run_dynamic_oil_synthetic_suite(
        reps=int(s_cfg["reps_per_scenario"]),
        base_seed=int(s_cfg["base_seed"]),
        n=int(s_cfg["sample_size_n"]),
        sesoi_raw=float(s_cfg["sesoi_raw"]),
    )
    emp_dir = REPO_ROOT / cfg["empirical_kaenzig_reference"]["data_dir"]
    emp = run_empirical_kaenzig_integration(emp_dir)
    scoring = evaluate_frozen_criteria(cfg, syn)

    payload = {
        "protocol_version": cfg["protocol_version"],
        "not_independent_validation": True,
        "synthetic_integration_results": syn,
        "frozen_criteria_evaluation": scoring,
        "empirical_kaenzig_integration": emp,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Dynamic oil integration complete: {scoring['n_passed']}/{scoring['n_total']} frozen criteria passed.")
    for k, v in scoring["criteria"].items():
        mark = "PASS" if v["passed"] else "FAIL"
        print(f"  [{mark}] {k}: observed={v['observed']} (target {v['target']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
