"""Protocol crossover for Milestone 6: engine version x scenario-generator version x seed set.

The v6.0.0 -> v6.1.0 change bundled three different kinds of change:
  (a) engine changes (IV2SLS debiased=True; uniform design prior when all hypotheses fail GoF),
  (b) scenario-generator changes (A3 sample size 320->480, C2 DGP replaced, F1 graph metadata,
      W5 recalibrated), and
  (c) new seeds.
Scoring rules and thresholds were unchanged. This script separates (a), (b) and (c) by running
every combination with the SAME frozen runner/scoring code (v6.1.0 runner; its only diff from
v6.0.0 is argparse plumbing).

Usage (from repo root):
  PYTHONHASHSEED=0 python protocol_crossover.py --engine-root <worktree> --gen-root <worktree> \
      --seeds {v600,v610} --out out.json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

SEEDS = {
    "v600": {"part1": list(range(6001, 6016)), "part2": list(range(7001, 7013))},
    "v610": {"part1": list(range(6101, 6116)), "part2": list(range(7101, 7113))},
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine-root", type=Path, required=True)
    ap.add_argument("--gen-root", type=Path, required=True)
    ap.add_argument("--runner-root", type=Path, required=True)
    ap.add_argument("--seeds", choices=list(SEEDS), required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    eng_src = args.engine_root / "research/milestone-6/src"
    sys.path.insert(0, str(eng_src))
    import m6  # noqa: F401  (engine package)
    import m6.synthetic as syn_pkg

    gen_file = args.gen_root / "research/milestone-6/src/m6/synthetic/scenarios.py"
    spec = importlib.util.spec_from_file_location("m6.synthetic.scenarios", gen_file,
                                                  submodule_search_locations=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "m6.synthetic"
    sys.modules["m6.synthetic.scenarios"] = mod
    spec.loader.exec_module(mod)
    for name in ["AUDIT_SCENARIOS", "DESIGN_WORLDS", "cluster_bootstrap_ci95",
                 "generate_audit_scenario", "generate_design_world", "wilson_ci95"]:
        setattr(syn_pkg, name, getattr(mod, name))

    runner_file = args.runner_root / "research/milestone-6/scripts/run_m6_synthetic_evaluation.py"
    rspec = importlib.util.spec_from_file_location("m6_runner", runner_file)
    runner = importlib.util.module_from_spec(rspec)
    rspec.loader.exec_module(runner)

    import yaml
    cfg = yaml.safe_load((args.runner_root / "research/milestone-6/configs/m6_protocol_v6_1_0.yaml").read_text())
    cfg["evaluation_grid"]["part1_audit_seeds"] = SEEDS[args.seeds]["part1"]
    cfg["evaluation_grid"]["part2_design_seeds"] = SEEDS[args.seeds]["part2"]

    p1 = runner.run_part1_audit_suite(cfg)
    p2 = runner.run_part2_design_suite(cfg)
    crit = cfg["preregistered_acceptance_criteria"]
    m1, m2 = p1["metrics"], p2["metrics"]
    ig = m2["strategy_comparison_in_library_mean_ig_bits"]
    checks = {
        "1_true_conditional_id": m1["true_conditional_identification_rate"]["rate"] >= crit["part1_true_conditional_identification_rate_min"],
        "2_false_negligible": m1["false_negligible_rejection_of_real_effect"]["rate"] <= crit["part1_false_negligible_rejection_of_real_effect_max"],
        "3_tost_zero": m1["true_negligible_tost_detection_rate"]["rate"] >= crit["part1_true_negligible_tost_detection_rate_min"],
        "4_violation_detection": m1["testable_assumption_violation_detection_rate"]["rate"] >= crit["part1_testable_assumption_violation_detection_min"],
        "5_unsupported_promotion": m1["unsupported_causal_promotion_on_detectably_invalid"]["rate"] <= crit["part1_unsupported_causal_promotion_on_detectably_invalid_max"],
        "6_untestable_boundary": m1["untestable_assumption_honest_boundary_rate"]["rate"] >= crit["part1_untestable_assumption_honest_boundary_rate_min"],
        "7_obs_equiv": m1["observational_equivalence_abstention_rate"]["rate"] >= crit["part1_observational_equivalence_abstention_rate_min"],
        "8_dual_mechanism": m1["multi_mechanism_both_supported_rate"]["rate"] >= crit["part1_multi_mechanism_both_supported_rate_min"],
        "9_ci_coverage": crit["part1_causal_effect_ci95_coverage_range"][0] <= m1["valid_design_ci95_coverage"]["rate"] <= crit["part1_causal_effect_ci95_coverage_range"][1],
        "10_boed_optimal": m2["informative_world_optimal_selection_rate"]["rate"] >= crit["part2_informative_world_optimal_selection_rate_min"],
        "11_vs_more_obs": ig["BOED_minus_MoreObs_bits"] >= crit["part2_boed_beats_more_obs_ig_gain_bits_min"],
        "12_vs_random": ig["BOED_minus_Random_bits"] >= crit["part2_boed_beats_random_ig_gain_bits_min"],
        "13_vs_heuristic_trap": m2["boed_beats_point_heuristic_on_proxy_trap"]["rate"] >= crit["part2_boed_beats_point_heuristic_on_proxy_trap_min"],
        "14_weak_abstention": m2["weak_world_correct_abstention_rate"]["rate"] >= crit["part2_weak_world_correct_abstention_rate_min"],
        "15_sequential_acc": m2["in_library_sequential_accuracy"]["rate"] >= crit["part2_in_library_sequential_accuracy_min"],
        "16_absent_truth": m2["absent_truth_misspecification_detection_rate"]["rate"] >= crit["part2_absent_truth_misspecification_detection_min"],
    }
    rates = {k: v["rate"] for k, v in m1.items() if isinstance(v, dict) and "rate" in v}
    rates.update({k: v["rate"] for k, v in m2.items() if isinstance(v, dict) and "rate" in v})
    out = {
        "engine_root": str(args.engine_root.name),
        "generator_root": str(args.gen_root.name),
        "seed_set": args.seeds,
        "n_passed": int(sum(checks.values())),
        "checks": checks,
        "rates": rates,
        "ig_comparison": ig,
        "per_scenario_part1": p1["per_scenario"],
        "per_world_part2": p2["per_world"],
    }
    args.out.write_text(json.dumps(out, indent=2))
    print(f"engine={args.engine_root.name} gen={args.gen_root.name} seeds={args.seeds}: {out['n_passed']}/16 "
          + " ".join(k.split('_')[0] for k, v in checks.items() if not v))


if __name__ == "__main__":
    main()
