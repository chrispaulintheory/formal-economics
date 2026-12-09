"""Operational definitions, structured epistemic verdicts, causal estimands,
and machine-readable identification certificates (Milestone 5 §4, §8, §12, §17).

Core design invariant:
  - Epistemic categories are NEVER collapsed into a single scalar "truth score".
  - Predictive improvement NEVER automatically upgrades into causal identification.
  - Formal verification proves logical entailment from stated assumptions ONLY;
    it NEVER proves that those assumptions hold empirically in the economy.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# 1. Precise Operational Definitions (Milestone 5 §4)
# ---------------------------------------------------------------------------

EPISTEMIC_DEFINITIONS: Dict[str, Dict[str, str]] = {
    "observation": {
        "operational_definition": (
            "A recorded realization of an empirical measurement procedure applied to an economic "
            "unit at a specified date and data vintage (e.g., BLS CPI-U level at 2022Q2 in vintage v)."
        ),
        "what_it_establishes": "That a measurement procedure returned a specific value for a defined vintage.",
        "what_it_does_not_establish": "That the measurement equals the theoretical construct without bias, or any causal relation.",
    },
    "association": {
        "operational_definition": (
            "Statistical dependence in the joint observational distribution P(X, Y | W) != P(X | W) P(Y | W), "
            "including contemporaneous correlation, partial correlation, or regression slope."
        ),
        "what_it_establishes": "Co-movement in the observed sample distribution.",
        "what_it_does_not_establish": "Direction of causation, absence of confounding, or effect of intervention.",
    },
    "prediction": {
        "operational_definition": (
            "Reduction in out-of-sample expected loss E[L(Y_{t+h}, f(I_t))] achieved by a forecasting "
            "rule f using strictly ex-ante information set I_t relative to an information-matched benchmark."
        ),
        "what_it_establishes": "Information content of X_t for forecasting Y_{t+h} under the historical data-generating regime.",
        "what_it_does_not_establish": "That X causes Y, that intervening on X changes Y, or that the relationship survives regime shifts.",
    },
    "mathematical_implication": {
        "operational_definition": (
            "A deductive proposition phi entailed by an axiom/equation system Gamma (Gamma |- phi), "
            "verified symbolically or by SMT/theorem proving."
        ),
        "what_it_establishes": "Internal logical consistency and conditional consequence: IF Gamma holds, THEN phi holds.",
        "what_it_does_not_establish": "Empirical truth of Gamma or empirical validity of phi.",
    },
    "accounting_implication": {
        "operational_definition": (
            "A stock-flow or balance-sheet identity holding by definition of double-entry monetary/national "
            "accounts (e.g., government debt law of motion, sectoral financial balances, nominal GDP = real * deflator)."
        ),
        "what_it_establishes": "Constraints that any coherent behavioral theory must satisfy; impossibility of violating balance-sheet closure.",
        "what_it_does_not_establish": "Which behavioral variable adjusts to satisfy the identity (causal direction).",
    },
    "causal_explanation": {
        "operational_definition": (
            "A specification of structural equations and directed causal links (SCM: Y := f_Y(Pa(Y), U_Y)) "
            "describing how changes in antecedent economic variables or shocks generate changes in Y."
        ),
        "what_it_establishes": "A falsifiable structural hypothesis about generative channels and counterfactual responses.",
        "what_it_does_not_establish": "Empirical identification from available data without identifying assumptions or variation.",
    },
    "causal_identification": {
        "operational_definition": (
            "Uniqueness of a target causal estimand theta(P(Y | do(X=x))) as a functional of the "
            "observable data distribution P(V) (and any available interventional/IV distributions) "
            "under explicitly stated graphical, institutional, or structural assumptions A."
        ),
        "what_it_establishes": "That IF assumptions A hold, the causal effect is uniquely recoverable from the available data design.",
        "what_it_does_not_establish": "That untestable assumptions in A (e.g., exclusion restriction, no unobserved confounding) are true.",
    },
    "mechanism_identification": {
        "operational_definition": (
            "Identification not merely of a reduced-form total causal effect P(Y | do(X)), but of the "
            "specific structural transmission channel (e.g., demand-capacity vs FTPL fiscal valuation vs "
            "expectations re-anchoring) distinguishing it from competing mechanisms that share X and Y."
        ),
        "what_it_establishes": "Discrimination among alternative structural pathways linking X to Y.",
        "what_it_does_not_establish": "Universal law outside the tested institutional and capacity scope conditions.",
    },
    "parameter_identification": {
        "operational_definition": (
            "Injectivity of the mapping from structural parameter vector theta in Theta to the observable "
            "distribution P_theta(V): P_{theta_1} = P_{theta_2} implies theta_1 = theta_2 (point) or "
            "theta in S(P) subset Theta (partial identification)."
        ),
        "what_it_establishes": "Whether specific structural coefficients (e.g., Phillips slope kappa, pass-through beta) are pinned down.",
        "what_it_does_not_establish": "Correct specification of the overarching model class.",
    },
    "model_identification": {
        "operational_definition": (
            "Ability of the observable distribution(s) to uniquely select a structural model class M "
            "from a candidate set {M_1, ..., M_K}, ruling out both observational equivalence among "
            "candidates and systematic misspecification outside the library."
        ),
        "what_it_establishes": "That a single structural candidate in the library matches the data-generating structure up to test power.",
        "what_it_does_not_establish": "That no unconsidered mechanism outside the library could match the same moments.",
    },
    "observational_equivalence": {
        "operational_definition": (
            "Two distinct causal structures or parameterizations M_1 != M_2 that induce the identical "
            "joint probability distribution over all observed variables, P_{M_1}(V_obs) = P_{M_2}(V_obs), "
            "under the available observational regime."
        ),
        "what_it_establishes": "A fundamental boundary: NO statistical estimator on V_obs alone can separate M_1 from M_2.",
        "what_it_does_not_establish": "That M_1 and M_2 make the same counterfactual predictions under intervention do(X).",
    },
    "intervention": {
        "operational_definition": (
            "An exogenous operation do(X = x) (or soft policy/instrument shift changing P(X | Pa(X)) "
            "while leaving the outcome mechanism P(Y | Pa(Y)) invariant) that severs or perturbs incoming "
            "confounding/feedback edges into X."
        ),
        "what_it_establishes": "Direct empirical access to post-intervention distribution P(Y | do(X)), breaking observational equivalence.",
        "what_it_does_not_establish": "External validity if the intervention also alters structural expectations (Lucas critique) or violates exclusion.",
    },
    "counterfactual_inference": {
        "operational_definition": (
            "Evaluation of a unit- or episode-specific query Y_{x'}(u) given observed history (X=x, Y=y) "
            "via abduction-action-prediction in a fully specified SCM (e.g., 'Would 2022 inflation have "
            "been lower without the 2021 transfer package?')."
        ),
        "what_it_establishes": "Conditional counterfactual distribution under a fully specified SCM and structural invariance.",
        "what_it_does_not_establish": "Model-free truth; sits at the top of Pearl's causal hierarchy and requires the strongest assumptions.",
    },
}


# ---------------------------------------------------------------------------
# 2. Structured Verdict Taxonomy (Milestone 5 §8)
# ---------------------------------------------------------------------------

class IdentificationVerdict(str, Enum):
    PREDICTIVE_RELATIONSHIP_SUPPORTED = "PREDICTIVE_RELATIONSHIP_SUPPORTED"
    PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED = "PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED"
    CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS = "CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS"
    CAUSAL_EFFECT_NOT_IDENTIFIED = "CAUSAL_EFFECT_NOT_IDENTIFIED"
    OBSERVATIONALLY_EQUIVALENT = "OBSERVATIONALLY_EQUIVALENT"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    MODEL_INADEQUATE = "MODEL_INADEQUATE"
    MEASUREMENT_INADEQUATE = "MEASUREMENT_INADEQUATE"
    MECHANISM_NOT_TESTED = "MECHANISM_NOT_TESTED"
    STRUCTURAL_MODEL_INVALID = "STRUCTURAL_MODEL_INVALID"
    # Additional diagnostic verdicts for Layer B (accounting) & Layer C (structure) & causal rejection
    CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS = "CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS"
    STRUCTURAL_MODEL_VALID_CONDITIONALLY = "STRUCTURAL_MODEL_VALID_CONDITIONALLY"
    ACCOUNTING_CONSISTENT = "ACCOUNTING_CONSISTENT"
    ACCOUNTING_INCONSISTENT = "ACCOUNTING_INCONSISTENT"
    MEASUREMENT_ADEQUATE_WITH_CAVEATS = "MEASUREMENT_ADEQUATE_WITH_CAVEATS"


@dataclass
class StructuredVerdict:
    """Mandatory structured output for every scientific layer (A–G).

    Never collapses multi-dimensional epistemic uncertainty into a single truth score.
    """
    layer: str  # "A_Measurement", ..., "G_ScientificEvidence"
    verdict: IdentificationVerdict
    claim: str
    evidence: Dict[str, Any] = field(default_factory=dict)
    assumptions_required: List[str] = field(default_factory=list)
    uncertainty: Dict[str, Any] = field(default_factory=dict)
    alternatives_considered: List[str] = field(default_factory=list)
    limits_of_conclusion: List[str] = field(default_factory=list)
    what_would_resolve: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["verdict"] = self.verdict.value
        return d


# ---------------------------------------------------------------------------
# 3. Formal Causal Estimand Specification (Milestone 5 §17)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CausalEstimandSpec:
    """Disambiguates informal economic questions into non-interchangeable formal estimands."""
    estimand_id: str
    informal_question: str
    precise_question: str
    estimand_type: str  # "forecasting" | "total_causal_effect" | "direct_mechanism_effect" | "state_dependent_effect" | "regime_expectation_effect" | "counterfactual_episode"
    treatment_concept: str
    treatment_operational_var: str
    outcome_concept: str
    outcome_operational_var: str
    intervention_definition: str
    conditioning_or_state_set: List[str]
    horizon_quarters: str
    aggregation_level: str
    institutional_boundary: str
    counterfactual_baseline: str
    minimum_identifying_evidence: str
    school_affiliations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------------
# 4. Machine-Readable Identification Certificate (Milestone 5 §12)
# ---------------------------------------------------------------------------

@dataclass
class IdentificationCertificate:
    """Machine-readable certificate stating what is logically identified under explicit assumptions.

    Explicit epistemic guard: formal_verification_scope ALWAYS states that Z3/DoWhy/SymPy
    verify logical entailment from stated assumptions, NOT empirical truth of those assumptions.
    """
    certificate_id: str
    causal_claim: str
    treatment: str
    outcome: str
    design_regime: str  # "observational_only" | "instrumental_variable" | "controlled_intervention" | "multi_environment_invariance" | "local_projection_external_shock"
    identified_under_stated_assumptions: bool
    identification_method: str  # "backdoor" | "frontdoor" | "iv" | "intervention_do" | "invariance_icp" | "none_unidentified"
    graph_nodes: List[str]
    graph_directed_edges: List[List[str]]
    unobserved_variables: List[str]
    open_backdoor_paths: List[List[str]]
    colliders_avoided: List[str]
    valid_adjustment_set: Optional[List[str]]
    valid_instruments: List[str]
    dowhy_estimand_summary: str
    z3_formal_result: str  # "PROVEN_UNIQUE_UNDER_ASSUMPTIONS" | "PROVEN_OBSERVATIONALLY_EQUIVALENT" | "NOT_APPLICABLE"
    z3_proof_witness: Dict[str, Any]
    testable_implications: List[str]
    untestable_assumptions: List[str]
    competing_admissible_structures: List[str]
    what_would_identify: List[str]
    formal_verification_scope: str = (
        "Formal verification (DoWhy d-separation + Z3 SMT) certifies ONLY the logical entailment "
        "from the stated causal graph and structural assumptions to identifiability or non-identifiability. "
        "It does NOT prove that any stated exclusion restriction, exogeneity, or graph omission holds empirically."
    )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
