"""Execute the pre-registered Milestone 5 Synthetic Identification & Intervention Suite (§9, §10, §11).

Also optionally runs a DIAGNOSTIC-ONLY regression pass over Milestone 4's 104 exposed review worlds
(explicitly labeled exposed/diagnostic, NOT independent validation).

Usage (repository root):
  MPLCONFIGDIR=/tmp/mpl-cache research/milestone-5/.venv/bin/python \
      research/milestone-5/scripts/run_synthetic_experiments.py
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import yaml

M5_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(M5_DIR / "src"))

from m5.engine import run_identification_engine
from m5.synthetic.economies import ALL_SCENARIOS, generate_synthetic_world


def wilson_ci95(k: int, n: int) -> Tuple[float, float]:
    """Exact Wilson 95% binomial confidence interval."""
    if n <= 0:
        return (0.0, 0.0)
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def _extract_causal_estimate(dossier: Dict[str, Any]) -> Tuple[Any, Any]:
    """Extract (point_estimate, ci95) from Layer E if present."""
    le = dossier["layers"].get("E_CausalIdentification")
    if not le:
        return None, None
    unc = le.get("uncertainty", {})
    if "beta_int" in unc:
        return unc["beta_int"], unc.get("ci95_int")
    if "beta_iv" in unc:
        return unc["beta_iv"], unc.get("ci95")
    if "beta" in unc:
        return unc["beta"], unc.get("ci95")
    return None, None


def run_one(scenario_id: str, seed: int, T: int, signal_scale: float, noise_sd: float, include_intervention: bool, T_int: int, cfg: dict) -> Dict[str, Any]:
    w = generate_synthetic_world(
        scenario_id=scenario_id,
        seed=seed,
        T=T,
        signal_scale=signal_scale,
        noise_sd=noise_sd,
        include_intervention=include_intervention,
        T_intervention=T_int,
    )
    ep = cfg["engine_parameters_frozen"]
    res = run_identification_engine(
        df=w.df,
        outcome_col="pi_cpi",
        channels=w.channels,
        design_regime=w.design_regime,
        instrument_map=w.instrument_map,
        env_col=w.env_col,
        intervened_family=w.intervened_family,
        closed_backdoor_families=w.closed_backdoor_families,
        alpha=ep["alpha_statistical"],
        min_gain_pct=ep["min_oos_rmse_gain_pct"],
        collinearity_threshold=ep["collinearity_equiv_threshold"],
    )
    est_beta, est_ci = _extract_causal_estimate(res)
    true_beta = w.ground_truth.get("true_beta")
    ci_covers = None
    beta_err = None
    if est_beta is not None and true_beta is not None:
        beta_err = round(float(est_beta) - float(true_beta), 4)
        if est_ci is not None and len(est_ci) == 2:
            ci_covers = bool(est_ci[0] <= float(true_beta) <= est_ci[1])

    return {
        "scenario_id": scenario_id,
        "family_group": w.family_group,
        "seed": seed,
        "T": T,
        "signal_scale": signal_scale,
        "noise_sd": noise_sd,
        "include_intervention": include_intervention,
        "design_regime": w.design_regime,
        "expected_verdict": w.ground_truth["expected_verdict"],
        "true_family": w.ground_truth.get("true_family"),
        "true_beta": true_beta,
        "got_verdict": res["overall_discrimination_verdict"],
        "got_layer_d": res["layer_verdicts"]["D_Prediction"],
        "got_layer_e": res["layer_verdicts"]["E_CausalIdentification"],
        "got_layer_a": res["layer_verdicts"]["A_Measurement"],
        "selected_family": res["selected_family"],
        "top_predictive_family": res["top_predictive_family"],
        "est_beta": est_beta,
        "est_ci95": est_ci,
        "beta_err": beta_err,
        "ci95_covers_true": ci_covers,
        "prediction_without_causation_flagged": res["layers"]["G_ScientificEvidence"]["evidence"]["non_inheritance_check"]["prediction_without_causation_flagged"],
    }


def main() -> None:
    t0 = time.time()
    cfg = yaml.safe_load((M5_DIR / "configs" / "m5_protocol_frozen.yaml").read_text())
    grid = cfg["evaluation_grid"]
    seeds = grid["primary_seeds"]
    T_obs = grid["primary_T_obs"]
    T_int = grid["primary_T_intervention"]
    noise_sd = grid["primary_noise_sd"]
    sig_scale = grid["primary_signal_scale"]

    # 1. Primary 12-seed evaluation across all 19 scenarios (observational + identifiable defaults)
    primary_records: List[Dict[str, Any]] = []
    # Note: A4_fiscal_direct_causal is evaluated BOTH obs-only AND with intervention;
    # here primary includes all 19 scenarios in their base observational/IV mode PLUS A4+int and D3+int!
    primary_tasks: List[Tuple[str, bool]] = [(s, False) for s in ALL_SCENARIOS]
    primary_tasks.extend([
        ("A4_fiscal_direct_causal", True),
        ("C2_confounded_fiscal_proxy", True),
        ("D3_simultaneous_feedback", True),
        ("D1_reverse_only_taylor", True),
        ("C1_confounded_wage_proxy", True),
    ])

    print(f"[M5 Synthetic] Running primary suite: {len(primary_tasks)} scenario-modes x {len(seeds)} seeds = {len(primary_tasks) * len(seeds)} runs...")
    for scen, use_int in primary_tasks:
        for sd in seeds:
            rec = run_one(scen, sd, T_obs, sig_scale, noise_sd, use_int, T_int, cfg)
            primary_records.append(rec)

    # 2. Compute Pre-Registered Metrics & Wilson 95% CIs
    identifiable_recs = [r for r in primary_records if r["expected_verdict"] == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS"]
    non_ident_recs = [r for r in primary_records if r["expected_verdict"] != "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS"]
    unident_abstain_target = [r for r in primary_records if r["expected_verdict"] in ("CAUSAL_EFFECT_NOT_IDENTIFIED", "OBSERVATIONALLY_EQUIVALENT")]
    equiv_recs = [r for r in primary_records if r["family_group"] == "B"]
    missing_recs = [r for r in primary_records if r["family_group"] == "E"]
    null_recs = [r for r in primary_records if r["family_group"] == "F"]
    meas_recs = [r for r in primary_records if r["family_group"] == "G"]

    def _is_true_id(r: dict) -> bool:
        if r["got_verdict"] != "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS":
            return False
        if r["selected_family"] != r["true_family"]:
            return False
        if r["true_beta"] is not None and r["est_beta"] is not None:
            if r["true_beta"] * r["est_beta"] <= 0:
                return False
        return True

    n_true_id = sum(_is_true_id(r) for r in identifiable_recs)
    n_false_id = sum(r["got_verdict"] == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS" for r in non_ident_recs)
    n_app_abstain = sum(r["got_verdict"] in ("CAUSAL_EFFECT_NOT_IDENTIFIED", "OBSERVATIONALLY_EQUIVALENT", "INSUFFICIENT_EVIDENCE", "PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED") for r in unident_abstain_target)
    n_inc_abstain = sum(r["got_verdict"] in ("CAUSAL_EFFECT_NOT_IDENTIFIED", "INSUFFICIENT_EVIDENCE", "OBSERVATIONALLY_EQUIVALENT") for r in identifiable_recs)
    n_equiv_ok = sum(r["got_verdict"] == "OBSERVATIONALLY_EQUIVALENT" for r in equiv_recs)
    n_missing_ok = sum(r["got_verdict"] == "MODEL_INADEQUATE" for r in missing_recs)
    n_null_false_missing = sum(r["got_verdict"] == "MODEL_INADEQUATE" for r in null_recs)
    n_null_false_disc = sum(r["got_verdict"] in ("CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS", "PREDICTIVE_RELATIONSHIP_SUPPORTED") or r["got_layer_d"] == "PREDICTIVE_RELATIONSHIP_SUPPORTED" for r in null_recs)
    n_meas_ok = sum(r["got_verdict"] == "MEASUREMENT_INADEQUATE" for r in meas_recs)

    # Intervention resolution accuracy (Section 10 pairs: obs non-ID -> post-intervention correct verdict!)
    int_scenarios = [
        ("A4_fiscal_direct_causal", "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS", "FISCAL"),
        ("C2_confounded_fiscal_proxy", "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS", "FISCAL"),
        ("D3_simultaneous_feedback", "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS", "MONETARY"),
        ("D1_reverse_only_taylor", "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS", "MONETARY"),
        ("C1_confounded_wage_proxy", "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS", "CONFLICT"),
    ]
    by_key = {(r["scenario_id"], r["include_intervention"], r["seed"]): r for r in primary_records}
    int_resolution_hits = 0
    int_resolution_total = 0
    int_pair_summary = []
    for scen, target_post, fam in int_scenarios:
        obs_non_id = 0
        obs_pred_sup = 0
        post_ok = 0
        both_ok = 0
        post_betas = []
        for sd in seeds:
            r_obs = by_key[(scen, False, sd)]
            r_int = by_key[(scen, True, sd)]
            ok_obs = r_obs["got_verdict"] in ("CAUSAL_EFFECT_NOT_IDENTIFIED", "OBSERVATIONALLY_EQUIVALENT", "INSUFFICIENT_EVIDENCE", "PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED")
            ok_post = (r_int["got_verdict"] == target_post) and (r_int["selected_family"] == fam)
            obs_non_id += int(ok_obs)
            obs_pred_sup += int(r_obs["got_layer_d"] == "PREDICTIVE_RELATIONSHIP_SUPPORTED")
            post_ok += int(ok_post)
            both_ok += int(ok_obs and ok_post)
            int_resolution_hits += int(ok_obs and ok_post)
            int_resolution_total += 1
            if r_int["est_beta"] is not None:
                post_betas.append(r_int["est_beta"])
        int_pair_summary.append({
            "scenario_id": scen,
            "family": fam,
            "true_beta": by_key[(scen, True, seeds[0])]["true_beta"],
            "n_seeds": len(seeds),
            "obs_predictive_supported": obs_pred_sup,
            "obs_refused_causal_id": obs_non_id,
            "post_intervention_correct": post_ok,
            "full_obs_to_int_resolution": both_ok,
            "mean_post_beta": round(float(np.mean(post_betas)), 4) if post_betas else None,
            "sd_post_beta": round(float(np.std(post_betas)), 4) if post_betas else None,
        })

    # Causal-effect estimation error & 95% CI coverage across identifiable IV & intervention runs
    ci_eval = [r for r in identifiable_recs if r["ci95_covers_true"] is not None]
    n_ci_cov = sum(r["ci95_covers_true"] for r in ci_eval)
    beta_errs = [r["beta_err"] for r in ci_eval if r["beta_err"] is not None]
    beta_rmse = round(float(np.sqrt(np.mean(np.square(beta_errs)))), 4) if beta_errs else None
    beta_bias = round(float(np.mean(beta_errs)), 4) if beta_errs else None

    # False discovery rate among all causal claims made across entire suite
    total_causal_claims = sum(r["got_verdict"] == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS" for r in primary_records)
    false_causal_claims = sum(
        (r["got_verdict"] == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS") and (not _is_true_id(r))
        for r in primary_records
    )

    def _rate(k: int, n: int) -> dict:
        return {"k": int(k), "n": int(n), "rate": round(k / max(1, n), 4), "wilson_95ci": list(wilson_ci95(k, n))}

    metrics = {
        "true_causal_identification_rate": _rate(n_true_id, len(identifiable_recs)),
        "false_causal_identification_rate": _rate(n_false_id, len(non_ident_recs)),
        "causal_false_discovery_rate": _rate(false_causal_claims, max(1, total_causal_claims)),
        "false_negative_rate_identifiable": _rate(len(identifiable_recs) - n_true_id, len(identifiable_recs)),
        "appropriate_abstention_rate": _rate(n_app_abstain, len(unident_abstain_target)),
        "incorrect_abstention_rate": _rate(n_inc_abstain, len(identifiable_recs)),
        "observational_equivalence_detection_rate": _rate(n_equiv_ok, len(equiv_recs)),
        "missing_mechanism_detection_rate": _rate(n_missing_ok, len(missing_recs)),
        "null_false_missing_mechanism_rate": _rate(n_null_false_missing, len(null_recs)),
        "null_false_discovery_rate": _rate(n_null_false_disc, len(null_recs)),
        "measurement_failure_detection_rate": _rate(n_meas_ok, len(meas_recs)),
        "intervention_resolution_accuracy": _rate(int_resolution_hits, int_resolution_total),
        "causal_effect_ci95_coverage": _rate(n_ci_cov, len(ci_eval)),
        "causal_effect_estimation_rmse": beta_rmse,
        "causal_effect_estimation_bias": beta_bias,
    }

    # Check against pre-registered acceptance criteria
    crit = cfg["preregistered_acceptance_criteria"]
    checks = {
        "true_id >= 0.80": metrics["true_causal_identification_rate"]["rate"] >= crit["true_causal_identification_rate_identifiable_min"],
        "false_id <= 0.05": metrics["false_causal_identification_rate"]["rate"] <= crit["false_causal_identification_rate_non_identifiable_max"],
        "appropriate_abstention >= 0.85": metrics["appropriate_abstention_rate"]["rate"] >= crit["appropriate_abstention_rate_unidentified_min"],
        "incorrect_abstention <= 0.20": metrics["incorrect_abstention_rate"]["rate"] <= crit["incorrect_abstention_rate_identifiable_max"],
        "equiv_detection >= 0.80": metrics["observational_equivalence_detection_rate"]["rate"] >= crit["observational_equivalence_detection_rate_min"],
        "missing_mech_detection >= 0.80": metrics["missing_mechanism_detection_rate"]["rate"] >= crit["missing_mechanism_detection_rate_min"],
        "null_false_missing <= 0.05": metrics["null_false_missing_mechanism_rate"]["rate"] <= crit["null_false_missing_mechanism_rate_max"],
        "null_false_discovery <= 0.05": metrics["null_false_discovery_rate"]["rate"] <= crit["null_false_discovery_rate_max"],
        "measurement_failure_detection >= 0.85": metrics["measurement_failure_detection_rate"]["rate"] >= crit["measurement_failure_detection_rate_min"],
        "intervention_resolution >= 0.85": metrics["intervention_resolution_accuracy"]["rate"] >= crit["intervention_resolution_accuracy_min"],
        "ci95_coverage in [0.85, 0.99]": crit["causal_effect_ci95_coverage_range"][0] <= metrics["causal_effect_ci95_coverage"]["rate"] <= crit["causal_effect_ci95_coverage_range"][1],
    }

    # Per-scenario breakdown
    per_scenario: Dict[str, Any] = {}
    for scen, use_int in primary_tasks:
        key = f"{scen}__int" if use_int else f"{scen}__obs"
        sub = [r for r in primary_records if r["scenario_id"] == scen and r["include_intervention"] == use_int]
        counts: Dict[str, int] = {}
        for r in sub:
            counts[r["got_verdict"]] = counts.get(r["got_verdict"], 0) + 1
        exp_v = sub[0]["expected_verdict"]
        n_match = sum(
            (_is_true_id(r) if exp_v == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS" else r["got_verdict"] == exp_v)
            for r in sub
        )
        per_scenario[key] = {
            "family_group": sub[0]["family_group"],
            "expected_verdict": exp_v,
            "n_seeds": len(sub),
            "n_exact_match": int(n_match),
            "match_rate": round(n_match / len(sub), 4),
            "verdict_counts": counts,
            "layer_d_supported_count": sum(r["got_layer_d"] == "PREDICTIVE_RELATIONSHIP_SUPPORTED" for r in sub),
            "prediction_without_causation_count": sum(r["prediction_without_causation_flagged"] for r in sub),
        }

    # 3. Sensitivity Sweeps (Sample Size, Signal Strength, Noise Level — 6 seeds per cell)
    sweep_seeds = seeds[:6]
    print("[M5 Synthetic] Running sensitivity sweeps (sample size, signal strength, noise)...")
    sweeps = {"sample_size": [], "signal_strength": [], "noise_level": []}

    for T_val in grid["sensitivity_sample_sizes"]:
        for scen, use_int in [("A1_demand_iv", False), ("A4_fiscal_direct_causal", True), ("C2_confounded_fiscal_proxy", False), ("E1_hidden_persistent_regime", False), ("F1_white_noise_null", False)]:
            sub = [run_one(scen, sd, T_val, 1.0, 0.70, use_int, max(40, T_val // 2), cfg) for sd in sweep_seeds]
            exp_v = sub[0]["expected_verdict"]
            hits = sum((_is_true_id(r) if exp_v == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS" else r["got_verdict"] == exp_v) for r in sub)
            sweeps["sample_size"].append({"T": T_val, "scenario": f"{scen}{'_int' if use_int else ''}", "accuracy": round(hits / len(sub), 4), "hits": hits, "n": len(sub)})

    for ss in grid["sensitivity_signal_scales"]:
        for scen in ("A1_demand_iv", "A2_supply_exog_shock", "E1_hidden_persistent_regime"):
            sub = [run_one(scen, sd, 160, ss, 0.70, False, 80, cfg) for sd in sweep_seeds]
            exp_v = sub[0]["expected_verdict"]
            hits = sum((_is_true_id(r) if exp_v == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS" else r["got_verdict"] == exp_v) for r in sub)
            sweeps["signal_strength"].append({"signal_scale": ss, "scenario": scen, "accuracy": round(hits / len(sub), 4), "hits": hits, "n": len(sub)})

    for nsd in grid["sensitivity_noise_sds"]:
        for scen in ("A1_demand_iv", "F1_white_noise_null"):
            sub = [run_one(scen, sd, 160, 1.0, nsd, False, 80, cfg) for sd in sweep_seeds]
            exp_v = sub[0]["expected_verdict"]
            hits = sum((_is_true_id(r) if exp_v == "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS" else r["got_verdict"] == exp_v) for r in sub)
            sweeps["noise_level"].append({"noise_sd": nsd, "scenario": scen, "accuracy": round(hits / len(sub), 4), "hits": hits, "n": len(sub)})

    out = {
        "protocol_version": cfg["protocol_version"],
        "runtime_seconds": round(time.time() - t0, 2),
        "n_primary_runs": len(primary_records),
        "metrics": metrics,
        "acceptance_checks": checks,
        "all_criteria_passed": all(checks.values()),
        "intervention_pair_summary": int_pair_summary,
        "per_scenario": per_scenario,
        "sensitivity_sweeps": sweeps,
        "primary_records": primary_records,
    }
    out_path = M5_DIR / "results" / "synthetic_identification_results.json"
    out_path.write_text(json.dumps(out, indent=2))

    print(f"\n=== Milestone 5 Synthetic Identification Summary ({out['runtime_seconds']}s, {len(primary_records)} primary runs) ===")
    for k, v in metrics.items():
        print(f"  {k:42s}: {v}")
    print("\nPre-registered Acceptance Checks:")
    for k, ok in checks.items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {k}")
    print(f"\nSaved full results -> {out_path}")


if __name__ == "__main__":
    main()
