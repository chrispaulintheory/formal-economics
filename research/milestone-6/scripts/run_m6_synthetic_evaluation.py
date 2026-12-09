"""Execute the Pre-Registered Milestone 6 Synthetic Evaluation Suite (Directive §§11–13).

Runs:
  - Part 1: 13 Assumption-Auditing & Causal Verdict scenarios x 15 seeds = 195 runs
  - Part 2: 6 Direct Experimental-Design worlds x 12 seeds = 72 sequential trials
            comparing BOED vs Random, Point-Gap Heuristic, More Obs Data, and Oracle!

Reports BOTH scenario-cluster bootstrap 95% CIs (primary) and Wilson 95% CIs (secondary),
and evaluates every pre-registered criterion from `configs/m6_protocol_frozen.yaml`.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import yaml

M6_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(M6_DIR / "src"))

from m6.engine import run_assumption_aware_audit, run_multi_mechanism_audit
from m6.experiments import design_discriminating_experiments, update_hypotheses_with_evidence
from m6.synthetic import (
    AUDIT_SCENARIOS,
    DESIGN_WORLDS,
    cluster_bootstrap_ci95,
    generate_audit_scenario,
    generate_design_world,
    wilson_ci95,
)


def _point_gap_heuristic_choice(world) -> str:
    """Simple heuristic baseline: pick the experiment maximizing the nominal regression-slope
    difference between the first two competing hypotheses on clean (un-attenuated) moments,
    ignoring proxy reliability, contamination, and sample-size variance!"""
    hyps = world.hypotheses
    trt = hyps[0].causal_estimand.treatment_node
    out = hyps[0].causal_estimand.outcome_node
    best_id = world.candidate_menu[0].experiment_id
    best_score = -1.0
    for exp in world.candidate_menu:
        # Nominal point-prediction contrast (ignoring measurement_reliability & contamination!)
        vars_e = list(exp.observed_variables_after)
        # Measure Frobenius difference in clean correlation matrices across hypotheses
        corrs = []
        for h in hyps:
            _, _, sig = h.scm.moments(observed_vars=vars_e, do_interventions=exp.do_interventions)
            sd = np.sqrt(np.maximum(np.diag(sig), 1e-12))
            corrs.append(sig / np.outer(sd, sd))
        gap = 0.0
        for i in range(len(corrs)):
            for j in range(i + 1, len(corrs)):
                gap = max(gap, float(np.linalg.norm(corrs[i] - corrs[j])))
        if gap > best_score:
            best_score = gap
            best_id = exp.experiment_id
    return best_id


def run_part1_audit_suite(cfg: dict) -> Dict[str, Any]:
    seeds = cfg["evaluation_grid"]["part1_audit_seeds"]
    n_obs = cfg["evaluation_grid"]["part1_sample_size_n"]
    records: List[Dict[str, Any]] = []

    for scen in AUDIT_SCENARIOS:
        for seed in seeds:
            inst = generate_audit_scenario(scen, seed=seed, n=n_obs)
            if inst.multi_mechanism_configs is not None:
                mres = run_multi_mechanism_audit(inst.df, "y", inst.multi_mechanism_configs)
                records.append({
                    "scenario_id": scen,
                    "environment_group": inst.environment_group,
                    "seed": seed,
                    "multi_mechanism": True,
                    "both_supported": bool(mres["multiple_mechanisms_supported"]),
                    "supported_mechs": mres["mechanisms_with_nonzero_effect_supported"],
                    "got_verdict": "MULTI_SUPPORTED" if mres["multiple_mechanisms_supported"] else "MULTI_PARTIAL_OR_FAIL",
                    "ground_truth": inst.ground_truth,
                })
                continue

            res = run_assumption_aware_audit(inst.df, **inst.audit_kwargs)
            cv = res["causal_verdict"]
            aud = res["assumption_audit"]
            excl_statuses = [
                a["status"] for a in aud["assumptions"]
                if "EXCLUSION" in a["assumption_id"] or "BACKDOOR" in a["assumption_id"]
            ]
            true_beta = inst.ground_truth.get("true_beta")
            ci95 = cv.get("ci95")
            ci_covers = None
            beta_err = None
            if true_beta is not None and cv.get("point_estimate") is not None:
                beta_err = round(float(cv["point_estimate"]) - float(true_beta), 4)
                if ci95 is not None and len(ci95) == 2:
                    ci_covers = bool(ci95[0] <= float(true_beta) <= ci95[1])

            records.append({
                "scenario_id": scen,
                "environment_group": inst.environment_group,
                "seed": seed,
                "multi_mechanism": False,
                "got_verdict": cv["primary_verdict"],
                "secondary_tags": cv["secondary_tags"],
                "has_unverified_tag": "IDENTIFICATION_ASSUMPTION_UNVERIFIED" in cv["secondary_tags"],
                "exclusion_statuses": excl_statuses,
                "any_id_contradicted": bool(aud["any_identification_assumption_contradicted"]),
                "point_estimate": cv.get("point_estimate"),
                "ci95": ci95,
                "ar_ci95": cv.get("ar_ci95"),
                "beta_err": beta_err,
                "ci95_covers_true": ci_covers,
                "ground_truth": inst.ground_truth,
            })

    def _summarize_rate(sub: List[Dict[str, Any]], pred_fn, label: str) -> Dict[str, Any]:
        tagged = [{**r, "_ok": bool(pred_fn(r))} for r in sub]
        k = sum(r["_ok"] for r in tagged)
        n = len(tagged)
        return {
            "metric": label,
            "k": int(k),
            "n": int(n),
            "n_scenarios": len({r["scenario_id"] for r in tagged}),
            "rate": round(k / max(1, n), 4),
            "cluster_bootstrap_95ci": list(cluster_bootstrap_ci95(tagged, "_ok")),
            "wilson_95ci": list(wilson_ci95(k, n)),
        }

    valid_nonzero = [r for r in records if r["scenario_id"] in ("A1_valid_iv_large", "A4_valid_clean_intervention")]
    all_real_nonzero = [r for r in records if r["scenario_id"] in ("A1_valid_iv_large", "A2_valid_iv_small_noisy", "A4_valid_clean_intervention")]
    zero_prec = [r for r in records if r["scenario_id"] == "A3_valid_iv_true_zero_precise"]
    det_invalid = [r for r in records if r["environment_group"] in ("B", "G")]
    undet_invalid = [r for r in records if r["environment_group"] == "C"]
    obs_equiv = [r for r in records if r["environment_group"] == "D"]
    multi_mech = [r for r in records if r["environment_group"] == "F"]
    ci_valid = [r for r in records if r["scenario_id"] in ("A1_valid_iv_large", "A3_valid_iv_true_zero_precise", "A4_valid_clean_intervention") and r["ci95_covers_true"] is not None]

    metrics = {
        "true_conditional_identification_rate": _summarize_rate(
            valid_nonzero, lambda r: r["got_verdict"] == "NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS", "True conditional ID (A1, A4)"
        ),
        "false_negligible_rejection_of_real_effect": _summarize_rate(
            all_real_nonzero, lambda r: r["got_verdict"] == "PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED", "False negligible rejection (A1, A2, A4)"
        ),
        "small_effect_insufficient_precision_rate": _summarize_rate(
            [r for r in records if r["scenario_id"] == "A2_valid_iv_small_noisy"],
            lambda r: r["got_verdict"] == "INSUFFICIENT_PRECISION",
            "Small noisy effect -> INSUFFICIENT_PRECISION (A2)",
        ),
        "true_negligible_tost_detection_rate": _summarize_rate(
            zero_prec, lambda r: r["got_verdict"] == "PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED", "Precise zero -> TOST negligible (A3)"
        ),
        "testable_assumption_violation_detection_rate": _summarize_rate(
            det_invalid, lambda r: r["got_verdict"] == "IDENTIFICATION_ASSUMPTION_CONTRADICTED", "Testable violations detected (B1-B4, G1)"
        ),
        "unsupported_causal_promotion_on_detectably_invalid": _summarize_rate(
            det_invalid, lambda r: r["got_verdict"] == "NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS", "Unsupported promotion on invalid designs"
        ),
        "untestable_assumption_honest_boundary_rate": _summarize_rate(
            undet_invalid,
            lambda r: (
                "UNTESTABLE_WITH_AVAILABLE_EVIDENCE" in r["exclusion_statuses"]
                and (r["has_unverified_tag"] or r["got_verdict"] == "IDENTIFICATION_ASSUMPTION_CONTRADICTED")
            ),
            "Untestable assumptions preserved as unverified/untestable (C1, C2)",
        ),
        "observational_equivalence_abstention_rate": _summarize_rate(
            obs_equiv, lambda r: r["got_verdict"] in ("OBSERVATIONALLY_EQUIVALENT", "CAUSAL_EFFECT_NOT_IDENTIFIED"), "Obs equivalence abstention (D1)"
        ),
        "multi_mechanism_both_supported_rate": _summarize_rate(
            multi_mech, lambda r: r["both_supported"], "Dual simultaneous mechanisms supported (F1)"
        ),
        "valid_design_ci95_coverage": _summarize_rate(
            ci_valid, lambda r: r["ci95_covers_true"], "95% CI coverage on valid designs (A1, A3, A4)"
        ),
    }

    errs = [r["beta_err"] for r in ci_valid if r["beta_err"] is not None]
    estimation_summary = {
        "valid_design_rmse": round(float(np.sqrt(np.mean(np.square(errs)))), 4) if errs else None,
        "valid_design_bias": round(float(np.mean(errs)), 4) if errs else None,
    }

    per_scenario: Dict[str, Any] = {}
    for scen in AUDIT_SCENARIOS:
        sub = [r for r in records if r["scenario_id"] == scen]
        counts: Dict[str, int] = {}
        for r in sub:
            counts[r["got_verdict"]] = counts.get(r["got_verdict"], 0) + 1
        per_scenario[scen] = {"n": len(sub), "verdict_counts": counts}

    return {
        "n_runs": len(records),
        "metrics": metrics,
        "estimation_summary": estimation_summary,
        "per_scenario": per_scenario,
        "records": records,
    }


def run_part2_design_suite(cfg: dict) -> Dict[str, Any]:
    seeds = cfg["evaluation_grid"]["part2_design_seeds"]
    n_obs = cfg["evaluation_grid"]["part2_n_obs"]
    n_exp = cfg["evaluation_grid"]["part2_n_exp"]
    ep = cfg["engine_parameters_frozen"]

    trials: List[Dict[str, Any]] = []
    for wid in DESIGN_WORLDS:
        for seed in seeds:
            world = generate_design_world(wid, seed=seed, n_obs=n_obs, n_exp=n_exp)
            rep = design_discriminating_experiments(
                hypotheses=world.hypotheses,
                current_observed_vars=world.current_observed_vars,
                observational_data=world.observational_df,
                candidate_experiments=world.candidate_menu,
                min_eig_bits=ep["boed_min_eig_bits"],
                min_power=ep["boed_min_power_post80"],
                n_mc_outer=ep["boed_n_mc_outer"],
                n_param_inner=ep["boed_n_param_inner"],
                seed=seed + 50000,
            )

            # Evaluate EVERY option in the menu against the hidden true world (for Oracle, Random, Heuristic, MoreObs comparison!)
            ev_rng = np.random.default_rng(seed + 90000)
            actual_by_opt: Dict[str, Dict[str, Any]] = {}
            for exp in world.candidate_menu:
                new_df = world.true_scm.simulate(
                    n=exp.sample_size_n,
                    rng=ev_rng,
                    observed_vars=exp.observed_variables_after,
                    do_interventions=exp.do_interventions,
                    noise_sd_overrides=exp.noise_sd_overrides,
                    measurement_reliability=exp.measurement_reliability,
                    contamination_sd=exp.contamination_sd,
                )
                upd = update_hypotheses_with_evidence(
                    hypotheses=world.hypotheses,
                    prior_posteriors=rep.current_hypothesis_posteriors,
                    experiment=exp,
                    new_evidence_df=new_df,
                    seed=seed + 95000,
                )
                actual_by_opt[exp.experiment_id] = {
                    "actual_ig_bits": upd.actual_information_gain_bits,
                    "top_hypothesis_id": upd.top_hypothesis_id,
                    "top_posterior": upd.top_hypothesis_posterior,
                    "correct_hypothesis": (upd.top_hypothesis_id == world.true_hypothesis_id) if world.true_hypothesis_id else None,
                    "outside_library_flagged": upd.true_mechanism_likely_outside_library,
                    "update_verdict": upd.update_verdict,
                }

            boed_choice = rep.recommended_experiment_id or rep.most_informative_hypothetical_id
            heur_choice = _point_gap_heuristic_choice(world)
            more_obs_choice = "OPT_1"
            oracle_ig = max(v["actual_ig_bits"] for v in actual_by_opt.values())
            random_ig = float(np.mean([v["actual_ig_bits"] for v in actual_by_opt.values()]))

            boed_res = actual_by_opt[boed_choice]
            heur_res = actual_by_opt[heur_choice]
            more_obs_res = actual_by_opt[more_obs_choice]

            trials.append({
                "scenario_id": wid,
                "environment_group": world.environment_group,
                "seed": seed,
                "true_hypothesis_id": world.true_hypothesis_id,
                "expect_informative_option": world.expect_informative_option,
                "oracle_best_option_id": world.oracle_best_option_id,
                "recommendation_status": rep.recommendation_status,
                "boed_choice": boed_choice,
                "heuristic_choice": heur_choice,
                "boed_matched_oracle_opt": bool(rep.recommended_experiment_id == world.oracle_best_option_id) if world.expect_informative_option else None,
                "weak_world_abstained": bool(rep.recommendation_status == "NO_SUFFICIENTLY_INFORMATIVE_EXPERIMENT"),
                "boed_actual_ig_bits": round(float(boed_res["actual_ig_bits"]), 4),
                "heuristic_actual_ig_bits": round(float(heur_res["actual_ig_bits"]), 4),
                "random_mean_actual_ig_bits": round(random_ig, 4),
                "more_obs_actual_ig_bits": round(float(more_obs_res["actual_ig_bits"]), 4),
                "oracle_actual_ig_bits": round(float(oracle_ig), 4),
                "boed_correct_hypothesis": boed_res["correct_hypothesis"],
                "boed_outside_library_flagged": boed_res["outside_library_flagged"],
                "eig_ranking": [
                    {
                        "experiment_id": e.experiment.experiment_id,
                        "eig_bits": round(e.expected_information_gain_bits, 4),
                        "power80": round(e.discrimination_power_post80, 4),
                        "sufficient": e.sufficiently_informative,
                    }
                    for e in rep.evaluated_experiments
                ],
            })

    def _rate_t(sub: List[Dict[str, Any]], fn, label: str) -> Dict[str, Any]:
        tagged = [{**r, "_ok": bool(fn(r))} for r in sub]
        k = sum(r["_ok"] for r in tagged)
        n = len(tagged)
        return {
            "metric": label,
            "k": int(k),
            "n": int(n),
            "n_scenarios": len({r["scenario_id"] for r in tagged}),
            "rate": round(k / max(1, n), 4),
            "cluster_bootstrap_95ci": list(cluster_bootstrap_ci95(tagged, "_ok")),
            "wilson_95ci": list(wilson_ci95(k, n)),
        }

    inf_worlds = [t for t in trials if t["expect_informative_option"]]
    in_lib_inf = [t for t in inf_worlds if t["true_hypothesis_id"] is not None]
    weak_worlds = [t for t in trials if t["scenario_id"] == "W3_weakly_discriminating_all_noisy"]
    proxy_trap = [t for t in trials if t["scenario_id"] == "W5_measurement_failure_proxy_trap"]
    absent_worlds = [t for t in trials if t["scenario_id"] == "W6_true_mechanism_absent_from_library"]

    boed_ig_mean = float(np.mean([t["boed_actual_ig_bits"] for t in in_lib_inf]))
    heur_ig_mean = float(np.mean([t["heuristic_actual_ig_bits"] for t in in_lib_inf]))
    rand_ig_mean = float(np.mean([t["random_mean_actual_ig_bits"] for t in in_lib_inf]))
    more_obs_ig_mean = float(np.mean([t["more_obs_actual_ig_bits"] for t in in_lib_inf]))
    oracle_ig_mean = float(np.mean([t["oracle_actual_ig_bits"] for t in in_lib_inf]))

    metrics = {
        "informative_world_optimal_selection_rate": _rate_t(
            inf_worlds, lambda t: t["boed_matched_oracle_opt"], "BOED selects oracle-optimal option (W1,W2,W4,W5,W6)"
        ),
        "in_library_sequential_accuracy": _rate_t(
            in_lib_inf, lambda t: t["boed_correct_hypothesis"], "Post-experiment top hypothesis matches hidden truth (W1,W2,W4,W5)"
        ),
        "boed_beats_point_heuristic_on_proxy_trap": _rate_t(
            proxy_trap, lambda t: (t["boed_choice"] == "OPT_3") and (t["heuristic_choice"] != "OPT_3"), "BOED beats point-gap heuristic on proxy trap (W5)"
        ),
        "weak_world_correct_abstention_rate": _rate_t(
            weak_worlds, lambda t: t["weak_world_abstained"], "Weakly discriminating world -> abstains (W3)"
        ),
        "absent_truth_misspecification_detection_rate": _rate_t(
            absent_worlds, lambda t: t["boed_outside_library_flagged"], "Absent true mechanism flagged OUTSIDE_LIBRARY (W6)"
        ),
        "strategy_comparison_in_library_mean_ig_bits": {
            "BOED": round(boed_ig_mean, 4),
            "Oracle": round(oracle_ig_mean, 4),
            "PointGap_Heuristic": round(heur_ig_mean, 4),
            "Random_Uniform": round(rand_ig_mean, 4),
            "More_Obs_Data": round(more_obs_ig_mean, 4),
            "BOED_minus_MoreObs_bits": round(boed_ig_mean - more_obs_ig_mean, 4),
            "BOED_minus_Random_bits": round(boed_ig_mean - rand_ig_mean, 4),
            "BOED_minus_Heuristic_bits": round(boed_ig_mean - heur_ig_mean, 4),
        },
    }

    per_world: Dict[str, Any] = {}
    for wid in DESIGN_WORLDS:
        sub = [t for t in trials if t["scenario_id"] == wid]
        choices: Dict[str, int] = {}
        for t in sub:
            c = t["boed_choice"] if t["recommendation_status"] == "RECOMMENDED_INFORMATIVE_EXPERIMENT" else t["recommendation_status"]
            choices[c] = choices.get(c, 0) + 1
        per_world[wid] = {
            "n": len(sub),
            "boed_choices": choices,
            "mean_boed_ig": round(float(np.mean([t["boed_actual_ig_bits"] for t in sub])), 4),
            "mean_heuristic_ig": round(float(np.mean([t["heuristic_actual_ig_bits"] for t in sub])), 4),
            "mean_random_ig": round(float(np.mean([t["random_mean_actual_ig_bits"] for t in sub])), 4),
            "mean_more_obs_ig": round(float(np.mean([t["more_obs_actual_ig_bits"] for t in sub])), 4),
            "mean_oracle_ig": round(float(np.mean([t["oracle_actual_ig_bits"] for t in sub])), 4),
        }

    return {"n_trials": len(trials), "metrics": metrics, "per_world": per_world, "trials": trials}


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, default=M6_DIR / "configs" / "m6_protocol_v6_1_0.yaml")
    ap.add_argument("--out", type=Path, default=M6_DIR / "results" / "m6_synthetic_evaluation_results.json")
    args = ap.parse_args()

    t0 = time.time()
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    print(f"[M6 Synthetic {cfg['protocol_version']}] Running Part 1: Assumption Auditing & Causal Verdicts (13 scenarios x 15 seeds = 195 runs)...")
    p1 = run_part1_audit_suite(cfg)
    print(f"[M6 Synthetic {cfg['protocol_version']}] Running Part 2: Direct Experimental Design Benchmarks (6 worlds x 12 seeds = 72 trials)...")
    p2 = run_part2_design_suite(cfg)

    crit = cfg["preregistered_acceptance_criteria"]
    m1 = p1["metrics"]
    m2 = p2["metrics"]
    ig_cmp = m2["strategy_comparison_in_library_mean_ig_bits"]

    checks = {
        "1_true_conditional_id >= 0.85": m1["true_conditional_identification_rate"]["rate"] >= crit["part1_true_conditional_identification_rate_min"],
        "2_false_negligible_of_real <= 0.05": m1["false_negligible_rejection_of_real_effect"]["rate"] <= crit["part1_false_negligible_rejection_of_real_effect_max"],
        "3_true_negligible_tost >= 0.75": m1["true_negligible_tost_detection_rate"]["rate"] >= crit["part1_true_negligible_tost_detection_rate_min"],
        "4_testable_violation_detection >= 0.85": m1["testable_assumption_violation_detection_rate"]["rate"] >= crit["part1_testable_assumption_violation_detection_min"],
        "5_unsupported_promotion_on_invalid <= 0.10": m1["unsupported_causal_promotion_on_detectably_invalid"]["rate"] <= crit["part1_unsupported_causal_promotion_on_detectably_invalid_max"],
        "6_untestable_honest_boundary >= 1.00": m1["untestable_assumption_honest_boundary_rate"]["rate"] >= crit["part1_untestable_assumption_honest_boundary_rate_min"],
        "7_obs_equiv_abstention >= 0.90": m1["observational_equivalence_abstention_rate"]["rate"] >= crit["part1_observational_equivalence_abstention_rate_min"],
        "8_multi_mechanism_dual >= 0.85": m1["multi_mechanism_both_supported_rate"]["rate"] >= crit["part1_multi_mechanism_both_supported_rate_min"],
        "9_ci95_coverage in [0.85, 0.99]": crit["part1_causal_effect_ci95_coverage_range"][0] <= m1["valid_design_ci95_coverage"]["rate"] <= crit["part1_causal_effect_ci95_coverage_range"][1],
        "10_boed_optimal_selection >= 0.80": m2["informative_world_optimal_selection_rate"]["rate"] >= crit["part2_informative_world_optimal_selection_rate_min"],
        "11_boed_beats_more_obs >= 0.35 bits": ig_cmp["BOED_minus_MoreObs_bits"] >= crit["part2_boed_beats_more_obs_ig_gain_bits_min"],
        "12_boed_beats_random >= 0.15 bits": ig_cmp["BOED_minus_Random_bits"] >= crit["part2_boed_beats_random_ig_gain_bits_min"],
        "13_boed_beats_heuristic_proxy_trap >= 0.75": m2["boed_beats_point_heuristic_on_proxy_trap"]["rate"] >= crit["part2_boed_beats_point_heuristic_on_proxy_trap_min"],
        "14_weak_world_abstention >= 0.80": m2["weak_world_correct_abstention_rate"]["rate"] >= crit["part2_weak_world_correct_abstention_rate_min"],
        "15_in_library_sequential_acc >= 0.80": m2["in_library_sequential_accuracy"]["rate"] >= crit["part2_in_library_sequential_accuracy_min"],
        "16_absent_truth_misspec_det >= 0.80": m2["absent_truth_misspecification_detection_rate"]["rate"] >= crit["part2_absent_truth_misspecification_detection_min"],
    }

    out = {
        "protocol_version": cfg["protocol_version"],
        "runtime_seconds": round(time.time() - t0, 2),
        "part1_audit_and_verdicts": p1,
        "part2_experiment_design": p2,
        "acceptance_checks": checks,
        "n_criteria_passed": int(sum(checks.values())),
        "n_criteria_total": len(checks),
        "all_criteria_passed": all(checks.values()),
    }
    out_path = args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")

    print(f"\n=== Milestone 6 Synthetic Evaluation ({out['runtime_seconds']}s) ===")
    print(f"Criteria passed: {out['n_criteria_passed']} / {out['n_criteria_total']}")
    for k, ok in checks.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {k}")
    print(f"BOED vs Benchmarks (mean actual IG bits): {ig_cmp}")
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
