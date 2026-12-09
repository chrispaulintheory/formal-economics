"""Frozen Independent Blind-Validation Interface for Milestone 7 (Directive §23).

Supports six neutral, ground-truth-free subcommands for independent review:
  1. `audit`         : Full causal audit (graph-dependent certificate, explicit TimingSpec,
                       calibrated estimator + AR sets, FDR-controlled assumption audit,
                       dependency graph, and warrant-enforced ScientificVerdict).
  2. `certificate`   : Standalone genuinely graph-dependent SymPy + NetworkX + Z3 certificate.
  3. `design`        : Unbiased, assumption-aware BOED experiment selection & error-risk analysis.
  4. `update`        : Repaired sequential evidence updating (deduplication, N_eff tempering,
                       assumption-failure mixture, nuisance-robust inadequacy, ScientificVerdict).
  5. `inadequacy`    : Standalone nuisance-robust model inadequacy diagnosis.
  6. `warrant-check` : Strict JSON deserialization & warrant-invariant verification (re-validates
                       every claim-specific warrant and digest; exits non-zero on violation).

NEVER requires hidden ground truth as an input.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

M7_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(M7_DIR / "src"))

from m7.audit import run_epistemic_causal_audit
from m7.epistemology import (
    Assumption,
    AssumptionCategory,
    AssumptionStatus,
    Evidence,
    KnowledgeTier,
    ScientificVerdict,
    Scope,
    VerdictRegister,
    WarrantViolationError,
)
from m7.experiments import (
    CandidateExperiment,
    CausalEstimand,
    EconomicHypothesis,
    EvidenceLineageMetadata,
    ExperimentAssumptionItem,
    ExperimentFeasibility,
    ExperimentKind,
    LinearGaussianSCM,
    design_assumption_aware_experiments,
    update_hypotheses_sequentially,
)
from m7.identification import CausalGraphSpec, TimingSpec, build_graph_dependent_certificate
from m7.inadequacy import diagnose_model_inadequacy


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
        institutional_incompatibilities=[tuple(x) for x in d.get("institutional_incompatibilities", [])],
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
            tier=KnowledgeTier(a.get("tier", KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION.value)),
            status=AssumptionStatus(a.get("status", AssumptionStatus.ASSUMED_NOT_VERIFIED.value)),
        )
        for a in d.get("necessary_assumptions", [])
    ] or [Assumption(f"A_{d['hypothesis_id']}", "Structural model hypothesis", [AssumptionCategory.CAUSAL])]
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
    items: List[ExperimentAssumptionItem] = []
    for it in d.get("assumption_items", []):
        ved = {tuple(k.split("->")): float(v) for k, v in it.get("violation_edge_sd", {}).items()}
        items.append(ExperimentAssumptionItem(
            assumption_id=str(it["assumption_id"]),
            description=str(it.get("description", "")),
            category=str(it.get("category", "IDENTIFICATION")),
            prior_prob_holds=float(it.get("prior_prob_holds", 0.85)),
            failure_mode=str(it.get("failure_mode", "unspecified_violation")),
            violation_edge_sd=ved,
            violation_distortion_sd=float(it.get("violation_distortion_sd", 0.50)),
            preliminary_validation_feasible=bool(it.get("preliminary_validation_feasible", True)),
            preliminary_validation_cost=float(it.get("preliminary_validation_cost", 0.15)),
        ))
    return CandidateExperiment(
        experiment_id=d["experiment_id"],
        name=d.get("name", d["experiment_id"]),
        kind=ExperimentKind(d.get("kind", "ADDITIONAL_OBSERVABLE")),
        description=d.get("description", ""),
        intended_estimand=d.get("intended_estimand", "model_identity_discrimination"),
        observed_variables_after=list(d["observed_variables_after"]),
        sample_size_n=int(d.get("sample_size_n", 80)),
        do_interventions=do_int,
        measurement_reliability=d.get("measurement_reliability"),
        contamination_sd=d.get("contamination_sd"),
        feasibility=ExperimentFeasibility(d.get("feasibility", "MEDIUM")),
        feasibility_conditions=list(d.get("feasibility_conditions", [])),
        cost_score=float(d.get("cost_score", 0.5)),
        required_assumptions=list(d.get("required_assumptions", [])),
        assumption_items=items,
        measurement_assumptions=list(d.get("measurement_assumptions", [])),
        intervention_assumptions=list(d.get("intervention_assumptions", [])),
        alternative_causal_pathways=list(d.get("alternative_causal_pathways", [])),
        failure_modes=list(d.get("failure_modes", [])),
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Milestone 7 Frozen Independent Blind-Validation Interface")
    sub = ap.add_subparsers(dest="mode", required=True)

    p_aud = sub.add_parser("audit")
    p_aud.add_argument("--data", type=Path, required=True)
    p_aud.add_argument("--spec", type=Path, required=True)
    p_aud.add_argument("--out", type=Path, required=True)
    p_aud.add_argument("--registry", type=Path, required=False)

    p_cert = sub.add_parser("certificate")
    p_cert.add_argument("--spec", type=Path, required=True)
    p_cert.add_argument("--data", type=Path, required=False)
    p_cert.add_argument("--out", type=Path, required=True)

    p_des = sub.add_parser("design")
    p_des.add_argument("--spec", type=Path, required=True)
    p_des.add_argument("--data", type=Path, required=False)
    p_des.add_argument("--out", type=Path, required=True)

    p_upd = sub.add_parser("update")
    p_upd.add_argument("--new-data", type=Path, required=True)
    p_upd.add_argument("--spec", type=Path, required=True)
    p_upd.add_argument("--prior-report", type=Path, required=False)
    p_upd.add_argument("--experiment-id", type=str, required=True)
    p_upd.add_argument("--out", type=Path, required=True)

    p_inad = sub.add_parser("inadequacy")
    p_inad.add_argument("--data", type=Path, required=True)
    p_inad.add_argument("--spec", type=Path, required=True)
    p_inad.add_argument("--out", type=Path, required=True)

    p_war = sub.add_parser("warrant-check")
    p_war.add_argument("--verdict-json", type=Path, required=True)
    p_war.add_argument("--out", type=Path, required=True)
    p_war.add_argument("--registry", type=Path, required=False)
    p_war.add_argument("--require-registered", action="store_true", default=False)

    p_rev = sub.add_parser("revoke-verdict")
    p_rev.add_argument("--registry", type=Path, required=True)
    p_rev.add_argument("--verdict-id-or-digest", type=str, required=True)
    p_rev.add_argument("--reason", type=str, required=True)
    p_rev.add_argument("--evidence-id", type=str, required=False)
    p_rev.add_argument("--out", type=Path, required=True)

    p_ev = sub.add_parser("record-evidence")
    p_ev.add_argument("--registry", type=Path, required=True)
    p_ev.add_argument("--assumption-id", type=str, required=True)
    p_ev.add_argument("--evidence-json", type=Path, required=True)
    p_ev.add_argument("--reason", type=str, required=False)
    p_ev.add_argument("--out", type=Path, required=True)

    args = ap.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)

    if args.mode == "revoke-verdict":
        reg = VerdictRegister(args.registry)
        rec = reg.revoke_verdict(
            args.verdict_id_or_digest,
            reason=args.reason,
            superseding_evidence_id=args.evidence_id,
        )
        args.out.write_text(json.dumps(rec, indent=2, sort_keys=True), encoding="utf-8")
        return 0

    if args.mode == "record-evidence":
        reg = VerdictRegister(args.registry)
        ev_raw = json.loads(args.evidence_json.read_text(encoding="utf-8"))
        rec = reg.record_contradicting_evidence(
            args.assumption_id,
            ev_raw,
            reason=args.reason,
        )
        args.out.write_text(json.dumps(rec, indent=2, sort_keys=True), encoding="utf-8")
        return 0

    if args.mode == "warrant-check":
        raw = json.loads(args.verdict_json.read_text(encoding="utf-8"))
        reg = VerdictRegister(args.registry) if args.registry else None
        try:
            v = ScientificVerdict.from_dict(raw, registry=reg, require_registered=bool(args.require_registered))
            res = {
                "valid": True,
                "verdict_id": v.verdict_id,
                "verdict_status": v.status.value,
                "warrant_digest": v.warrant_digest,
                "verdict_digest": v.verdict_digest,
            }
            args.out.write_text(json.dumps(res, indent=2, sort_keys=True), encoding="utf-8")
            return 0
        except WarrantViolationError as exc:
            res = {"valid": False, "error_type": "WarrantViolationError", "error": str(exc)}
            args.out.write_text(json.dumps(res, indent=2, sort_keys=True), encoding="utf-8")
            return 2

    spec = json.loads(args.spec.read_text(encoding="utf-8"))

    if args.mode == "certificate":
        df = pd.read_csv(args.data) if args.data else None
        g = _parse_graph(spec["graph"])
        ts = TimingSpec.from_dict(spec.get("timing_spec"))
        cert = build_graph_dependent_certificate(
            certificate_id=spec.get("certificate_id", f"CERT_{g.name}"),
            causal_claim=spec.get("causal_claim", f"{g.treatment}->{g.outcome}"),
            graph_spec=g,
            design_regime=spec.get("design_regime", "observational_only"),
            proposed_instruments=spec.get("instrument_cols"),
            proposed_adjustment_set=spec.get("adjustment_set"),
            environment_node=spec.get("environment_node"),
            intervention_node=spec.get("intervention_node"),
            dataset=df,
            timing_spec=ts,
        )
        args.out.write_text(json.dumps(cert.to_dict(), indent=2, sort_keys=True), encoding="utf-8")
        return 0

    if args.mode == "audit":
        df = pd.read_csv(args.data)
        g = _parse_graph(spec["graph"])
        ts = TimingSpec.from_dict(spec.get("timing_spec"))
        if "lag_x" in spec and "timing_spec" not in spec:
            ts = TimingSpec(treatment_lag=int(spec["lag_x"]))
        if "time_index_col" in spec and ts.time_index_col is None:
            ts.time_index_col = spec["time_index_col"]
        if "sampling_frequency" in spec and "timing_spec" not in spec:
            ts.sampling_frequency = str(spec["sampling_frequency"])
        scope = Scope.from_dict(spec["scope"]) if "scope" in spec else None
        reg = VerdictRegister(args.registry) if args.registry else None
        res = run_epistemic_causal_audit(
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
            timing_spec=ts,
            sesoi_raw=spec.get("sesoi_raw"),
            sesoi_std=spec.get("sesoi_std"),
            specified_effect_size=spec.get("specified_effect_size"),
            gamma_max_std=float(spec.get("gamma_max_std", 0.10)),
            scope=scope,
            causal_claim=spec.get("causal_claim"),
            interference_detected=bool(spec.get("interference_detected", False)),
            registry=reg,
        )
        out_obj = {k: v for k, v in res.items() if k != "_objects"}
        args.out.write_text(json.dumps(out_obj, indent=2, sort_keys=True), encoding="utf-8")
        return 0

    if args.mode == "design":
        obs_df = pd.read_csv(args.data) if args.data else None
        hyps = [_parse_hypothesis(h) for h in spec["hypotheses"]]
        cands = [_parse_experiment(e) for e in spec["candidate_experiments"]]
        rep = design_assumption_aware_experiments(
            hypotheses=hyps,
            current_observed_vars=spec["current_observed_vars"],
            candidate_experiments=cands,
            observational_data=obs_df,
            prior_probs=spec.get("prior_probs"),
            min_eig_bits=float(spec.get("min_eig_bits", 0.15)),
            min_power=float(spec.get("min_power", 0.50)),
            n_mc_outer=int(spec.get("n_mc_outer", 48)),
            n_param_inner=int(spec.get("n_param_inner", 40)),
            seed=int(spec.get("seed", 2026)),
            is_hypothetical_parameterization=bool(spec.get("is_hypothetical_parameterization", obs_df is None)),
        )
        args.out.write_text(json.dumps(rep, indent=2, sort_keys=True), encoding="utf-8")
        return 0

    if args.mode == "update":
        new_df = pd.read_csv(args.new_data)
        hyps = [_parse_hypothesis(h) for h in spec["hypotheses"]]
        cands = {e["experiment_id"]: _parse_experiment(e) for e in spec["candidate_experiments"]}
        exp = cands[args.experiment_id]
        seen = []
        seen_summaries = []
        if args.prior_report and args.prior_report.exists():
            pr = json.loads(args.prior_report.read_text(encoding="utf-8"))
            priors = pr.get("updated_posteriors") or pr.get("current_hypothesis_posteriors")
            seen = pr.get("seen_dataset_fingerprints", [])
            seen_summaries = pr.get("seen_evidence_summaries", [])
        else:
            priors = spec.get("prior_probs") or {h.hypothesis_id: 1.0 / len(hyps) for h in hyps}
        lineage = EvidenceLineageMetadata.from_dict(spec.get("evidence_lineage")) if "evidence_lineage" in spec else None
        upd = update_hypotheses_sequentially(
            hyps,
            priors,
            exp,
            new_df,
            seen_dataset_fingerprints=seen,
            seen_evidence_summaries=seen_summaries,
            evidence_lineage=lineage,
            seed=int(spec.get("seed", 9999)),
        )
        args.out.write_text(json.dumps(upd, indent=2, sort_keys=True), encoding="utf-8")
        return 0

    if args.mode == "inadequacy":
        df = pd.read_csv(args.data)
        hyps = [_parse_hypothesis(h) for h in spec["hypotheses"]]
        obs_vars = list(spec["observed_vars"])
        cm = {h.hypothesis_id: [h.scm.moments(obs_vars)[1:]] for h in hyps}
        ff = {h.hypothesis_id: (lambda X_in, scm=h.scm: scm.fit_free_dag_correlation(X_in, obs_vars)) for h in hyps}
        diag = diagnose_model_inadequacy(df, obs_vars, cm, candidate_free_corr_fn=ff)
        args.out.write_text(json.dumps(diag, indent=2, sort_keys=True), encoding="utf-8")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
