"""Milestone 6 High-Level Orchestrator: The Economic Hypothesis and Experiment Engine.

Connects:
  1. Substantive clause-by-clause identification certificates (`m6.formal.certificates`)
  2. Assumption epistemology & AND/OR dependency graph (`m6.assumptions`)
  3. Assumption-testing engine (`m6.audit`)
  4. TOST & weak-IV-robust causal uncertainty verdicts (`m6.verdicts`)
  5. Competing-hypothesis representation & BOED experiment designer (`m6.hypotheses`, `m6.experiments`)
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

import pandas as pd

from .assumptions import (
    Assumption,
    AssumptionCategory,
    AssumptionDependencyGraph,
    EpistemicNode,
    EpistemicNodeType,
    EpistemicStatus,
)
from .audit import AssumptionAuditReport, audit_design_assumptions
from .experiments import (
    CandidateExperiment,
    ExperimentDesignReport,
    SequentialEvidenceUpdate,
    design_discriminating_experiments,
    update_hypotheses_with_evidence,
)
from .formal import CausalGraphSpec, SubstantiveIdentificationCertificate, build_identification_certificate
from .hypotheses import EconomicHypothesis
from .verdicts import CausalVerdict, CausalVerdictReport, evaluate_causal_verdict


def build_dependency_graph_for_audit(
    claim_id: str,
    claim_text: str,
    certificate: SubstantiveIdentificationCertificate,
    audit_report: AssumptionAuditReport,
    verdict_report: CausalVerdictReport,
) -> AssumptionDependencyGraph:
    """Construct an executable AND/OR AssumptionDependencyGraph tracing a causal conclusion
    back to its observations, measurements, graphical clauses, and audited assumptions."""
    g = AssumptionDependencyGraph()
    g.add_node(EpistemicNode("OBS_DATASET", EpistemicNodeType.OBSERVATION, f"Observed sample for ({certificate.treatment}, {certificate.outcome})"))
    g.add_node(EpistemicNode("ID_STRATEGY", EpistemicNodeType.IDENTIFICATION_STRATEGY, f"Identification strategy: {certificate.design_regime} ({certificate.identification_method})"))
    g.add_node(EpistemicNode("EST_MAIN", EpistemicNodeType.EMPIRICAL_ESTIMATE, f"Estimated effect beta={verdict_report.point_estimate}, CI95={verdict_report.ci95}"))
    g.add_node(EpistemicNode(claim_id, EpistemicNodeType.SCIENTIFIC_CONCLUSION, f"{claim_text} -> Verdict: {verdict_report.primary_verdict.value}"))

    # Add audited assumptions
    premise_ids: List[str] = ["OBS_DATASET"]
    for a in audit_report.assumptions:
        g.add_assumption(a)
        premise_ids.append(a.assumption_id)

    # Add graphical certificate specification validity as a formal assumption node
    a_graph = Assumption(
        assumption_id="A_GRAPH_SPEC_VALID",
        statement=f"Supplied causal graph '{certificate.certificate_id}' satisfies graphical identification criteria ({certificate.status.value}).",
        categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
        status=EpistemicStatus.FORMALLY_ESTABLISHED if certificate.identified_conditionally else EpistemicStatus.EMPIRICALLY_CONTRADICTED,
        is_testable_with_current_data=False,
        is_sufficiently_verifiable_from_data=False,
    )
    g.add_assumption(a_graph)
    premise_ids.append(a_graph.assumption_id)

    g.add_derivation("RULE_ID", "ID_STRATEGY", premise_ids, "Design identification requires graph criteria and audited assumptions.")
    g.add_derivation("RULE_EST", "EST_MAIN", ["OBS_DATASET", "ID_STRATEGY"], "Empirical estimation conditional on identification strategy.")
    g.add_derivation("RULE_CONC", claim_id, ["EST_MAIN", "ID_STRATEGY"], "Scientific causal conclusion derived from estimate + identification.")
    return g


def run_assumption_aware_audit(
    df: pd.DataFrame,
    outcome_col: str,
    treatment_col: str,
    graph_spec: CausalGraphSpec,
    design_regime: str = "observational_only",
    instrument_cols: Optional[Sequence[str]] = None,
    adjustment_set: Optional[Sequence[str]] = None,
    env_col: Optional[str] = None,
    environment_node: Optional[str] = None,
    intervention_node: Optional[str] = None,
    assignment_col: Optional[str] = None,
    negative_control_col: Optional[str] = None,
    regime_col: Optional[str] = None,
    state_col: Optional[str] = None,
    secondary_proxy_col: Optional[str] = None,
    lag_x: int = 0,
    sesoi_std: float = 0.10,
    sesoi_raw: Optional[float] = None,
    specified_effect_size: Optional[float] = None,
    gamma_max_std: float = 0.10,
    observationally_equivalent_rivals: Optional[List[str]] = None,
    model_misspecification_detected: bool = False,
    causal_claim: Optional[str] = None,
) -> Dict[str, Any]:
    """Run the complete Milestone 6 assumption-aware causal audit pipeline for one treatment -> outcome claim."""
    claim_str = causal_claim or f"Causal effect of {treatment_col} on {outcome_col} ({design_regime})"
    cert = build_identification_certificate(
        certificate_id=f"CERT_{graph_spec.name}_{design_regime}",
        causal_claim=claim_str,
        graph_spec=graph_spec,
        design_regime=design_regime,
        proposed_instruments=instrument_cols,
        proposed_adjustment_set=adjustment_set,
        environment_node=environment_node,
        intervention_node=intervention_node,
        dataset=df,
        lag_x=lag_x,
    )
    audit = audit_design_assumptions(
        df=df,
        outcome_col=outcome_col,
        treatment_col=treatment_col,
        design_regime=design_regime,
        graph_spec=graph_spec,
        instrument_cols=instrument_cols,
        control_cols=adjustment_set,
        env_col=env_col,
        assignment_col=assignment_col,
        negative_control_col=negative_control_col,
        regime_col=regime_col,
        state_col=state_col,
        secondary_proxy_col=secondary_proxy_col,
        lag_x=lag_x,
        gamma_max_std=gamma_max_std,
    )
    verdict = evaluate_causal_verdict(
        certificate=cert,
        audit_report=audit,
        sesoi_std=sesoi_std,
        sesoi_raw=sesoi_raw,
        specified_effect_size=specified_effect_size,
        observationally_equivalent_rivals=observationally_equivalent_rivals,
        model_misspecification_detected=model_misspecification_detected,
    )
    dep_graph = build_dependency_graph_for_audit("CONC_PRIMARY", claim_str, cert, audit, verdict)
    dep_audit = dep_graph.audit_conclusion("CONC_PRIMARY")
    return {
        "claim": claim_str,
        "certificate": cert.to_dict(),
        "assumption_audit": audit.to_dict(),
        "causal_verdict": verdict.to_dict(),
        "dependency_graph_audit": dep_audit,
        "_objects": {
            "certificate": cert,
            "audit": audit,
            "verdict": verdict,
            "dependency_graph": dep_graph,
        },
    }


def run_multi_mechanism_audit(
    df: pd.DataFrame,
    outcome_col: str,
    mechanism_configs: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Audit MULTIPLE simultaneously operative mechanisms independently (fixes M5 I01/I05 single-winner bias!)."""
    per_mech: Dict[str, Any] = {}
    supported: List[str] = []
    contradicted: List[str] = []
    for cfg in mechanism_configs:
        mid = cfg["mechanism_id"]
        res = run_assumption_aware_audit(
            df=df,
            outcome_col=outcome_col,
            treatment_col=cfg["treatment_col"],
            graph_spec=cfg["graph_spec"],
            design_regime=cfg.get("design_regime", "observational_only"),
            instrument_cols=cfg.get("instrument_cols"),
            adjustment_set=cfg.get("adjustment_set"),
            env_col=cfg.get("env_col"),
            assignment_col=cfg.get("assignment_col"),
            negative_control_col=cfg.get("negative_control_col"),
            regime_col=cfg.get("regime_col"),
            secondary_proxy_col=cfg.get("secondary_proxy_col"),
            lag_x=cfg.get("lag_x", 0),
            sesoi_std=cfg.get("sesoi_std", 0.10),
            causal_claim=cfg.get("causal_claim"),
        )
        per_mech[mid] = {k: v for k, v in res.items() if k != "_objects"}
        pv = res["causal_verdict"]["primary_verdict"]
        if pv == CausalVerdict.NONZERO_EFFECT_SUPPORTED_UNDER_ASSUMPTIONS.value:
            supported.append(mid)
        elif pv == CausalVerdict.IDENTIFICATION_ASSUMPTION_CONTRADICTED.value:
            contradicted.append(mid)

    return {
        "n_mechanisms_evaluated": len(mechanism_configs),
        "mechanisms_with_nonzero_effect_supported": supported,
        "mechanisms_with_contradicted_assumptions": contradicted,
        "multiple_mechanisms_supported": len(supported) >= 2,
        "per_mechanism": per_mech,
    }
