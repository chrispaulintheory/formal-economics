# Milestone 7 — Scientific Warrant Architecture

**Core Modules:**
- [schema.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/epistemology/schema.py)
- [verdicts.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/epistemology/verdicts.py)
- [dependency_graph.py](file:///Volumes/projects/formal_economics/research/milestone-7/src/m7/epistemology/dependency_graph.py)

**Adversarial Verification:** [test_adversarial_warrants.py](file:///Volumes/projects/formal_economics/research/milestone-7/tests/test_adversarial_warrants.py) (`13/13` passing)

---

## 1. Charter Integration: Machine-Enforcing T1–T8

Milestone 7 does **not** invent a competing epistemological framework. It elevates the original [PROJECT_CHARTER.md](file:///Volumes/projects/formal_economics/PROJECT_CHARTER.md) T1–T8 certainty tiers directly into Python data structures (`KnowledgeTier`) with deterministic weakest-link propagation (`weakest_tier()`):

| Charter Tier | Enum Value | Hard Constraint? | Typical Claim / Premise Role |
|---|---|---|---|
| **T1** | `T1_DEFINITION_OR_IDENTITY` | Yes | Definitions, mathematical identities, accounting identities |
| **T2** | `T2_PHYSICAL_CONSTRAINT` | Yes | Physical / resource feasibility limits |
| **T3** | `T3_INSTITUTIONAL_RULE` | Yes (dated) | Legal/institutional rules with explicit effective dates |
| **T4** | `T4_CAUSAL_IDENTIFIED` | No | Conditionally identified causal effects |
| **T5** | `T5_EMPIRICAL_REGULARITY` | No | Predictive associations, statistical regularities, model comparisons |
| **T6** | `T6_BEHAVIORAL_ASSUMPTION` | No | Behavioral or structural graph assumptions |
| **T7** | `T7_PREDICTION_OR_UNTESTED` | No | Untested hypotheses, hypothetical design calculations |
| **T8** | `T8_VALUE_JUDGMENT` | No | Normative/policy preferences |

Every `ScientificVerdict` automatically computes `effective_tier = weakest_tier([claim.claimed_tier] + [a.tier for a in warrant.assumptions])`. A causal conclusion relying on a T6 graph-reality assumption is automatically capped at T6.

---

## 2. Ten Non-Linear Scientific Dimensions & Claim-Specific Warrants

The warrant schema represents all 10 scientific dimensions from Directive §4 (`ScientificDimension`) as a **non-linear profile** rather than a single ladder:

| `ClaimType` | Required Warrant Components | Explicitly NOT Required | Permitted Positive Verdict |
|---|---|---|---|
| `ACCOUNTING_IDENTITY` | Semantic precision + valid `Derivation` (`accounting_balance`) + `Scope` | Causal identification, statistical estimation | `ESTABLISHED_BY_DEFINITION_OR_IDENTITY` |
| `DEFINITION_OR_MATH_THEOREM` | Semantic precision + valid formal `Derivation` + `Scope` (plus `premise_institution_match_verified=True` if applied to empirical institution) | Empirical confirmation of the mathematical derivation itself | `FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES` |
| `INSTITUTIONAL_RULE` | Semantic precision + non-contradicted dated `INSTITUTIONAL` assumption + `Scope` | Causal identification | `INSTITUTIONAL_RULE_RECORDED` |
| `PREDICTIVE_ASSOCIATION` | Semantic precision + valid `EstimationResult` + `measurement_valid_for_estimator=True` + statistical significance | Causal identification or causal graph | `PREDICTIVE_ASSOCIATION_SUPPORTED` |
| `CAUSAL_EFFECT` | Semantic precision + graph-dependent `IdentificationResult` (`graph_reality_verified=False`, `timing_validated=True`) + valid `EstimationResult` (`measurement_valid_for_estimator=True`, `interference_detected=False`) + non-contradicted assumptions + intact `AssumptionDependencyGraph` path + exposed load-bearing assumptions + precision (or TOST + explicit SESOI) | Never claims unconditional causal truth | `CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY`, `PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY`, `SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY` |
| `MODEL_DISCRIMINATION` | `DiscriminationResult` (`library_conditional_only=True`, `claims_novel_discovery=False`, non-hypothetical) + `Scope` | — | `MODEL_COMPARISON_CONDITIONAL_ON_LIBRARY` |
| `HYPOTHETICAL_DESIGN_CALCULATION` | Explicit hypothetical scope (`is_hypothetical_only=True`) | Empirical data | `HYPOTHETICAL_DESIGN_CALCULATION_ONLY` |
| `MODEL_INADEQUACY_DIAGNOSIS` | `DiscriminationResult` (`inadequacy_cause_resolved=True` required for resolved cause; otherwise defaults to unresolved!) | — | `MODEL_INADEQUACY_CAUSE_RESOLVED` or `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED` |

---

## 3. Controlled Verdict Construction & Machine-Enforced Invariants

1. **No Unconditional Causal Truth Status:** `VerdictStatus` deliberately contains zero `PROVEN`, `UNCONDITIONAL`, or `ABSOLUTE` causal statuses. Every positive causal verdict carries `_CONDITIONALLY` and explicitly attaches load-bearing assumptions and scope limitations.
2. **Private Construction Token & Immutability:** `ScientificVerdict.__init__` rejects any caller that does not supply the module-private sentinel `_VERDICT_TOKEN`, and overrides `__setattr__` / `__delattr__` to raise `AttributeError`. All verdicts must be issued through `issue_scientific_verdict(status, warrant)`.
3. **Tamper-Evident Serialization & Re-Validation:** Every verdict computes a deterministic SHA-256 `warrant_digest`. Calling `ScientificVerdict.from_dict(payload)` or `ScientificVerdict.from_json(raw)` **never trusts** serialized labels: it reconstructs `Warrant` (re-verifying assumption statuses against `evidence_history`), verifies `warrant_digest`, and re-runs every validator inside `issue_scientific_verdict()`.
4. **All 9 Prohibited Promotions Blocked by Construction:**
   - Assumed graph marked `graph_reality_verified=True` → `WarrantViolationError`
   - Significant regression without `IdentificationResult` → `WarrantViolationError`
   - Valid graph without `EstimationResult` → `WarrantViolationError`
   - Weak IV (`INSUFFICIENT_IDENTIFYING_VARIATION`) promoted to `IDENTIFICATION_ASSUMPTION_CONTRADICTED` → `WarrantViolationError`
   - Statistically insignificant estimate without passing TOST promoted to negligible/zero → `WarrantViolationError`
   - Raw GoF rejection (`inadequacy_cause_resolved=False`) promoted to `MODEL_INADEQUACY_CAUSE_RESOLVED` → `WarrantViolationError`
   - Hypothetical parameterization promoted to empirical verdict → `WarrantViolationError`
   - Developer self-test labeled `is_independent_validation=True` → `WarrantViolationError`
   - Fixed-library model selection labeled `claims_novel_discovery=True` or `library_conditional_only=False` → `WarrantViolationError`

---

## 4. Honest Statement of Verification Guarantee (Python vs. Lean 4 Kernel)

Per Directive §6, Milestone 7 states its exact formal guarantee without overstatement:

- **What Python runtime enforcement guarantees:** No public API call, constructor, estimation pipeline, or JSON/CLI deserialization path (`run_m7_blind_interface.py warrant-check`) can construct, emit, or load a `ScientificVerdict` that violates the claim-specific warrant invariants. Any tampering with serialized JSON fails either digest verification or warrant re-validation.
- **What Python does NOT guarantee (unlike Lean 4's trusted kernel):** Python has no memory-isolated, unforgeable type-checking kernel. A malicious Python process running in the same interpreter can bypass any Python guard via reflection (`object.__setattr__`, importing private `_VERDICT_TOKEN`, or monkey-patching module functions). Consequently, `ScientificVerdict` provides **API-level structural enforcement and tamper-evident auditability**, NOT a Lean-kernel-equivalent mathematical proof of memory immutability.
