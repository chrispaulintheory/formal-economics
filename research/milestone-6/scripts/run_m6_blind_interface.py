"""Frozen Independent Blind-Validation Interface for Milestone 6 (Directive §14).

Supports all three sequential independent-review modes WITHOUT requiring the
independent reviewer (Claude) to disclose hidden ground truth:
  1. `audit`  : Evaluate observational / IV / intervention CSV + graph & assumption metadata
                -> outputs SubstantiveIdentificationCertificate, AssumptionAuditReport,
                   AssumptionDependencyGraph audit, and TOST CausalVerdictReport.
  2. `design` : Evaluate competing hypotheses + observational CSV + neutral candidate
                experiment menu -> outputs ExperimentDesignReport with EIG rankings,
                power, feasibility separation, and requested experiment ID.
  3. `update` : Deliver realized new evidence CSV for a selected experiment -> outputs
                SequentialEvidenceUpdate (updated posteriors, actual IG, goodness-of-fit,
                and out-of-library misspecification flag).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

M6_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(M6_DIR / "src"))

from m6.assumptions import Assumption, AssumptionCategory, EpistemicStatus
from m6.engine import run_assumption_aware_audit
from m6.experiments import (
    CandidateExperiment,
    ExperimentFeasibility,
    ExperimentKind,
    design_discriminating_experiments,
    update_hypotheses_with_evidence,
)
from m6.formal import CausalGraphSpec
from m6.hypotheses import CausalEstimand, EconomicHypothesis, LinearGaussianSCM


def _parse_graph(d: Dict[str, Any]) -> CausalGraphSpec:
    return CausalGraphSpec(
        name=d.get("name", "BlindGraph"),
        treatment=d["treatment"],
        outcome=d["outcome"],
        observed_nodes=list(d["observed_nodes"]),
        unobserved_nodes=list(d.get("unobserved_nodes", [])),
        directed_edges=[tuple(e) for e in d.get("directed_edges", [])],
        instruments=list(d.get("instruments", [])),
        environment_nodes=list(d.get("environment_nodes", [])),
        intervention_nodes=list(d.get("intervention_nodes", [])),
        feedback_pairs=[tuple(p) for p in d.get("feedback_pairs", [])],
        institutional_assumptions=list(d.get("institutional_assumptions", [])),
    )


def _parse_hypothesis(d: Dict[str, Any]) -> EconomicHypothesis:
    edges = {tuple(k.split("->")): float(v) for k, v in d["scm"]["edges"].items()}
    priors = {tuple(k.split("->")): float(v) for k, v in d["scm"].get("edge_prior_sd", {}).items()}
    scm = LinearGaussianSCM(
        nodes=list(d["scm"]["nodes"]),
        edges=edges,
        noise_sd={k: float(v) for k, v in d["scm"]["noise_sd"].items()},
        intercepts={k: float(v) for k, v in d["scm"].get("intercepts", {}).items()},
        edge_prior_sd=priors,
    )
    est = CausalEstimand.from_flexible(
        estimand_id=d.get("estimand_id", f"EST_{d['hypothesis_id']}"),
        informal_claim=d.get("phenomenon", "Competing economic mechanisms"),
        estimand_type=d.get("estimand_type", "total_causal_effect"),
        treatment_node=d["treatment"],
        outcome_node=d["outcome"],
    )
    graph = _parse_graph(d["graph"]) if "graph" in d else CausalGraphSpec(
        name=d["hypothesis_id"],
        treatment=d["treatment"],
        outcome=d["outcome"],
        observed_nodes=list(d["observable_variables"]),
        unobserved_nodes=list(d.get("latent_variables", [])),
        directed_edges=list(edges.keys()),
    )
    assumps = [
        Assumption(
            assumption_id=a["assumption_id"],
            statement=a["statement"],
            categories=[AssumptionCategory(c) for c in a.get("categories", ["CAUSAL"])],
            status=EpistemicStatus(a.get("status", "ASSUMED_NOT_VERIFIED")),
        )
        for a in d.get("necessary_assumptions", [])
    ]
    return EconomicHypothesis(
        hypothesis_id=d["hypothesis_id"],
        name=d.get("name", d["hypothesis_id"]),
        phenomenon=d.get("phenomenon", "Unspecified"),
        causal_estimand=est,
        mechanism=d.get("mechanism", d["hypothesis_id"]),
        actors_and_institutions=list(d.get("actors_and_institutions", [])),
        graph=graph,
        scm=scm,
        observable_variables=list(d["observable_variables"]),
        latent_variables=list(d.get("latent_variables", [])),
        necessary_assumptions=assumps,
    )


def _parse_experiment(d: Dict[str, Any]) -> CandidateExperiment:
    do_int = None
    if d.get("do_interventions"):
        do_int = {k: (float(v[0]), float(v[1])) for k, v in d["do_interventions"].items()}
    return CandidateExperiment(
        experiment_id=d["experiment_id"],
        name=d.get("name", d["experiment_id"]),
        kind=ExperimentKind(d.get("kind", "ADDITIONAL_OBSERVABLE")),
        description=d.get("description", ""),
        observed_variables_after=list(d["observed_variables_after"]),
        sample_size_n=int(d.get("sample_size_n", 80)),
        do_interventions=do_int,
        measurement_reliability=d.get("measurement_reliability"),
        contamination_sd=d.get("contamination_sd"),
        feasibility=ExperimentFeasibility(d.get("feasibility", "MEDIUM")),
        cost_score=float(d.get("cost_score", 0.5)),
        required_assumptions=list(d.get("required_assumptions", [])),
        potential_confounders=list(d.get("potential_confounders", [])),
        failure_modes=list(d.get("failure_modes", [])),
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Milestone 6 Frozen Independent Blind-Validation Interface")
    sub = ap.add_subparsers(dest="mode", required=True)

    # Mode 1: audit
    p_aud = sub.add_parser("audit", help="Run substantive certificate + assumption audit + TOST causal verdict.")
    p_aud.add_argument("--data", type=Path, required=True)
    p_aud.add_argument("--spec", type=Path, required=True)
    p_aud.add_argument("--out", type=Path, required=True)

    # Mode 2: design
    p_des = sub.add_parser("design", help="Rank candidate discriminating experiments via BOED EIG.")
    p_des.add_argument("--data", type=Path, required=False)
    p_des.add_argument("--spec", type=Path, required=True)
    p_des.add_argument("--out", type=Path, required=True)

    # Mode 3: update
    p_upd = sub.add_parser("update", help="Update competing hypotheses with newly delivered experimental evidence.")
    p_upd.add_argument("--new-data", type=Path, required=True)
    p_upd.add_argument("--spec", type=Path, required=True)
    p_upd.add_argument("--prior-report", type=Path, required=False)
    p_upd.add_argument("--experiment-id", type=str, required=True)
    p_upd.add_argument("--out", type=Path, required=True)

    args = ap.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    args.out.parent.mkdir(parents=True, exist_ok=True)

    if args.mode == "audit":
        df = pd.read_csv(args.data)
        g = _parse_graph(spec["graph"])
        res = run_assumption_aware_audit(
            df=df,
            outcome_col=spec["outcome_col"],
            treatment_col=spec["treatment_col"],
            graph_spec=g,
            design_regime=spec.get("design_regime", "observational_only"),
            instrument_cols=spec.get("instrument_cols"),
            adjustment_set=spec.get("adjustment_set"),
            env_col=spec.get("env_col"),
            environment_node=spec.get("environment_node"),
            intervention_node=spec.get("intervention_node"),
            assignment_col=spec.get("assignment_col"),
            negative_control_col=spec.get("negative_control_col"),
            regime_col=spec.get("regime_col"),
            state_col=spec.get("state_col"),
            secondary_proxy_col=spec.get("secondary_proxy_col"),
            lag_x=int(spec.get("lag_x", 0)),
            sesoi_std=float(spec.get("sesoi_std", 0.10)),
            sesoi_raw=spec.get("sesoi_raw"),
            specified_effect_size=spec.get("specified_effect_size"),
            gamma_max_std=float(spec.get("gamma_max_std", 0.10)),
            causal_claim=spec.get("causal_claim"),
        )
        out_obj = {k: v for k, v in res.items() if k != "_objects"}
        args.out.write_text(json.dumps(out_obj, indent=2), encoding="utf-8")
        return 0

    if args.mode == "design":
        obs_df = pd.read_csv(args.data) if args.data else None
        hyps = [_parse_hypothesis(h) for h in spec["hypotheses"]]
        cands = [_parse_experiment(e) for e in spec["candidate_experiments"]] if "candidate_experiments" in spec else None
        rep = design_discriminating_experiments(
            hypotheses=hyps,
            current_observed_vars=spec["current_observed_vars"],
            observational_data=obs_df,
            candidate_experiments=cands,
            prior_probs=spec.get("prior_probs"),
            sample_size_n=int(spec.get("sample_size_n", 80)),
            min_eig_bits=float(spec.get("min_eig_bits", 0.15)),
            min_power=float(spec.get("min_power", 0.55)),
            seed=int(spec.get("seed", 2026)),
        )
        args.out.write_text(json.dumps(rep.to_dict(), indent=2), encoding="utf-8")
        return 0

    if args.mode == "update":
        new_df = pd.read_csv(args.new_data)
        hyps = [_parse_hypothesis(h) for h in spec["hypotheses"]]
        cands = {e["experiment_id"]: _parse_experiment(e) for e in spec["candidate_experiments"]}
        exp = cands[args.experiment_id]
        if args.prior_report and args.prior_report.exists():
            pr = json.loads(args.prior_report.read_text(encoding="utf-8"))
            priors = pr.get("current_hypothesis_posteriors") or pr.get("updated_posteriors")
        else:
            priors = spec.get("prior_probs") or {h.hypothesis_id: 1.0 / len(hyps) for h in hyps}
        upd = update_hypotheses_with_evidence(hyps, priors, exp, new_df, seed=int(spec.get("seed", 9999)))
        args.out.write_text(json.dumps(upd.to_dict(), indent=2), encoding="utf-8")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
