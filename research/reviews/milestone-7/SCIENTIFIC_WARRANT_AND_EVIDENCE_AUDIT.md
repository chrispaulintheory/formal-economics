# Scientific Warrant and Evidence Audit — Milestone 7

Scope: brief §6–§9.
- T1–T8 warrant architecture
- evidence-to-verdict pipeline
- enforcement and serialization
- what the SHA-256 digest establishes
- assumption dependencies
- evidence revision

Code: `review_code/warrant_attacks.py` (output `outputs/warrant_attacks.json`) and `review_code/dependency_graph_audit.py` (output `outputs/dependency_graph_audit.json`). Sealed end-to-end evidence: `SEALED_BLIND_VALIDATION_RESULTS.md` §2.

**Bottom line.** The warrant layer is a well-designed *consistency checker of self-reported labels*. It is not a *provenance* system:
- Every field that decides a verdict is a caller-asserted boolean or string. This includes identification, significance, weak-ID, TOST, provenance, inadequacy class, and graph-reality role.
- The SHA-256 digest is a checksum the payload carries for itself. It does not cover `verdict_status` or `explanation`.
- No public interface binds a verdict to the data, the computation that produced it, or a reviewer-held key.

All **22 of 22** adversarial constructions succeeded through public APIs or the frozen CLI `warrant-check`. The handoff's statement that "No public API … can construct … a ScientificVerdict that violates the claim-specific warrant invariants. Any tampering with serialized JSON fails either digest verification or warrant re-validation" (`SCIENTIFIC_WARRANT_ARCHITECTURE.md:70`) is **false**. This is a foundational failure for a milestone named *Epistemic Integrity*.

## 1. What the architecture does correctly (reproduced)
- **Tier caps.** `weakest_tier` propagation is correct for honestly supplied assumptions.
  - **All 7,250 sealed verdicts carry effective tier T6** (`T6_BEHAVIORAL_ASSUMPTION`), whatever the verdict status, because the graph-reality assumption is always T6.
  - The tier is therefore *safe but uninformative*. It never separates a well-identified design from one resting on a misdeclared or undetectable premise.
- **Internal guards work for honest inputs.** The private `_VERDICT_TOKEN` blocks direct `ScientificVerdict(...)` construction and mutation, and `issue_scientific_verdict` rejects all 13 of the developer's adversarial patterns. Reproduced as 27/27 M7 tests.
- **Weak identification is no longer a contradiction.** The validator prohibits weak-IV contradictions, and the sealed F≈4 family shows CONTRA in only 1.3% of reps.
- **Graph reality is never marked verified by the engine itself.** `A_GRAPH_MATCHES_REALITY` is always NOT_IDENTIFIABLE in engine output.
- **Circular support is non-derivable.** W22 and dependency probe P6.

## 2. Adversarial constructions (all through supported interfaces)

| ID | Construction | Result |
|---|---|---|
| W01 | Fabricated `IdentificationResult`/`EstimationResult` with no certificate, data or graph → `issue_scientific_verdict` | CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY issued |
| W02 | The W01 verdict serialized → frozen CLI `warrant-check`, with and without `warrant_digest` | `valid: true`, exit 0 in **both** cases (the digest is optional) |
| W03 | Causal claim self-assigned tier T1 | Effective tier T1, `is_hard_constraint=true` |
| W04 | Causal proposition declared ACCOUNTING_IDENTITY | ESTABLISHED_BY_DEFINITION_OR_IDENTITY at T1 (a boolean, not a checked identity) |
| W05 | Named real economy with `data_provenance="unspecified"` | Institution-match guard bypassed (it fires only for `empirical_observed`) |
| W06 | `explanation` replaced by "PROVEN … independently validated" | CLI `valid`. `explanation` is excluded from the digest. |
| W07 | `verdict_status` relabelled to SPECIFIED_EFFECT_SIZE_CONTRADICTED; digest unchanged | CLI `valid`. The status is excluded from the digest, and the CI [−0.21, 0.23] is not checked. |
| W08 | `statistically_significant` flipped to true; CI [−0.154, 0.187] kept | CAUSAL support. Significance is not recomputed from the CI. |
| W09 | `weak_identification=false` with recorded robust F = 1.7 | Accepted. The flag is not cross-checked against F. |
| W10 | **Genuine** engine verdict IDENTIFICATION_ASSUMPTION_CONTRADICTED (overid failure, true β = 0): delete the overid evidence, set status to SUPPORTED, recompute the digest | CLI `valid`. CAUSAL support at β = 0.372 when the truth is 0. |
| W11 | Evidence history appended after issuance (stale in-memory status) | The in-memory verdict stands; JSON round-trip then fails. The two paths are inconsistent. |
| W12 | Graph-reality assumption renamed `A_DAG_IS_TRUE`, status EMPIRICALLY_SUPPORTED_DIRECT | Accepted. The guard is a substring match on `graph_matches_reality`. |
| W13 | `validation_provenance=INDEPENDENT_BLIND_VALIDATION` self-declared by the developer | Accepted. The guard fires only if both flags are set. |
| W14 | CLI `audit` on *simulated* CSV with no scope | Scope defaults to `empirical_observed` and provenance to EMPIRICAL_OBSERVED_DATA |
| W15 | Claim "deficits raise Japanese long rates"; certificate for policy→inflation; estimand "anything" | Accepted. Claim, certificate and estimand are never cross-checked. |
| W16 | `tost_passed=true` with CI90 [−0.83, 0.85] and SESOI 0.05 | PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED |
| W17 | IDENTIFICATION_ASSUMPTION_CONTRADICTED with no contradicting evidence (a status label only) | CLI `valid` |
| W18 | Inadequacy class given as free string "NEW_MECHANISM_DISCOVERED", `cause_resolved=true` | MODEL_INADEQUACY_CAUSE_RESOLVED |
| W19 | M6 fiscal hypothetical design relabelled `is_hypothetical=false` | Empirical MODEL_COMPARISON accepted. The hypothetical guard is a flag. |
| W20 | Verdict issued, then the underlying assumption contradicted by new evidence | The old verdict still validates. There is no supersession or revocation register. |
| W21 | Mutually exclusive institutional premises (from the engine's own incompatibility list) | Recorded at T3. The Z3 incompatibility check is not applied to warrant assumptions. |
| W22 | Circular dependency audit | Correctly non-derivable, **but** `dependency_audit` is optional. Omit it and the verdict issues. |

**What the SHA-256 digest establishes:** that the `warrant.to_dict()` payload has not changed *since someone last computed the digest*. It does **not** establish:
- who computed it (it is not a MAC or signature, and there is no key)
- that the payload came from engine computation on any data
- anything about `verdict_status` or `explanation`, which are outside the hashed payload

Re-digesting after tampering (W10) is a one-line operation using public functions.

## 3. End-to-end pipeline: scientifically invalid evidence reaching confident verdicts (no tampering)
These cases need no fabrication. They are ordinary calls to `run_epistemic_causal_audit` / CLI `audit` on fresh sealed data.

| Counterexample (minimal form) | Verdict produced | Rate on sealed suite |
|---|---|---|
| Declared `estimand_kind="dynamic_impulse_response"`; y depends on x_t and x_{t−1} | SUPPORTED for the *impact* effect. The estimand string omits the kind. | 99% SUPPORT, CW 83% |
| `is_time_series=True`, LAGGED_CONTROL w, 30% rows missing | SUPPORTED with a misaligned lag | 97% SUPPORT, CW 95% |
| Valid IV, cross-section rows sorted by x | IDENTIFICATION_ASSUMPTION_CONTRADICTED (exclusion) | 100% |
| Two valid IVs, heterogeneous complier effects | CONTRADICTED (exclusion) | 100% |
| Valid IV, effect differs by declared regime | CONTRADICTED (exclusion) | 98.7% |
| Valid backdoor; negative control affected by x | CONTRADICTED (*backdoor unconfoundedness*) | 100% |
| Valid backdoor; graph omits an irrelevant w1→w2 edge | CONTRADICTED (graph reality) | 100% |
| Policy feedback x_t←y_{t−1}, y_{t−1} controlled | CONTRADICTED (backdoor) | 100% |
| Weak IV (F≈4) that happens to pass the first-stage gate | SUPPORTED with Wald CI coverage of 63% given SUPPORT (exploratory) | 9% SUPPORT |

**Root causes** (inspected in `audit/auditor.py`, `verdicts.py`):
1. **Every assumption-test failure is routed to a load-bearing identification assumption.** `contra_substantive` includes `A_GRAPH_MATCHES_REALITY`, so a d-separation failure among controls counts as an identification contradiction. Negative-control failure is mapped to backdoor unconfoundedness. Overidentification and regime-stability failures are mapped to exclusion, even when the engine's own notes list heterogeneous LATE as a possible cause.
2. **The lead placebo runs whenever `ts.is_time_series or len(feedback_pairs)==0`,** so it runs on cross-sectional row order and on declared-static models with policy feedback.
3. **`estimand_kind` is parsed but never consumed** by estimation or the certificate. The estimand string omits it.
4. **There is no time-index input, and "rows are consecutive equally spaced periods" is not a warrant assumption.**
5. **The `IDENTIFICATION_ASSUMPTION_CONTRADICTED` validator accepts any contradicted assumption of any category.** It does not check that the contradicted assumption is load-bearing *for this estimand*.

## 4. Assumption dependencies (`dependency_graph_audit.py`)

| Probe | Expected | Engine | Status |
|---|---|---|---|
| P1 OR alternatives (C via {A} or {B}) | essential = ∅ | ∅ | ✔ |
| P2 shared assumption S in two conclusions | both collapse when S is removed | both collapse | ✔ |
| P3 conclusion node with **no** derivation rule | not established | **established**; minimal set = {∅}; `has_intact_derivation=True` | ✘ |
| P4 derived assumption D whose only premise is CONTRADICTED (default `can_be_directly_assumed=True`) | no intact derivation | **`has_intact_derivation=True`** | ✘ |
| P5 weakest tier, with intact path {T3} and unused contradicted branch at T8 | tier of the intact path | T8 (worst over *all* candidates) | ✘ (conservative) |
| P6 circular X⇄Y with no direct assumption | not established | not established | ✔ |
| P7 retracted EMPIRICAL_ESTIMATE as premise | should propagate retraction | always established (non-assumption nodes carry no status) | ✘ |
| P8 `derive_conclusion_support_status()` "consumed by issue_scientific_verdict" (module docstring) | exists | **does not exist**; `verdicts.py` never references the graph | ✘ (documentation claim false) |

P4 contradicts the module's own docstring ("`allow_direct_assumption_bypass=False` by default for derived nodes"). The same derivation with `can_be_directly_assumed=False` passed explicitly behaves correctly (P4b).

In the audit pipeline the dependency graph is a **single AND rule over all assumptions**, so OR-structure never arises in practice. The graph is computed after the verdict logic and is not a precondition of it.

## 5. Evidence revision
- `Assumption.from_dict` recomputes status from `evidence_history` only when the history is non-empty, and raises an error only when an *established* claimed status cannot be recomputed. A contradicted or conditional status with empty history passes unchanged (W17).
- `supersede_evidence()` exists. However, verdicts are snapshots and there is no register of issued verdicts, so revision cannot revoke anything (W20). The in-memory and JSON paths disagree on staleness (W11).
- BH-FDR across necessary-implication tests is implemented and reported with power. The sealed failures in §3 are not multiplicity problems: each one is a single test whose *interpretation* is wrong.

## 6. Classification
| Component | Classification |
|---|---|
| Warrant invariants for honest in-process use | Correctly implemented |
| Warrant enforcement against untrusted inputs or serialization | **Foundational failure.** The documented guarantee is false. |
| Contradiction attribution in the evidence-to-verdict pipeline | **Foundational failure** (6 sealed valid-design families at 99–100% false contradiction) |
| Estimand fidelity (declared kind) | **Foundational failure** (silent substitution) |
| Dependency graph | Partially resolved (M6-R06). Truncation is fixed; four new semantic defects; verdict integration is not implemented as claimed. |
| Evidence revision | Partially resolved. History is kept but cannot revoke, and the paths are inconsistent. |

## 7. Smallest corrections
1. **Make verdict issuance a closed computation.** `issue_scientific_verdict` should accept only engine-produced result objects that carry a data fingerprint and code version. It should recompute significance, TOST, weak-ID and contradiction status from recorded statistics. The digest must cover the whole verdict, including status and explanation, and the CLI must reject a missing digest. If cross-party trust is wanted, use a keyed MAC or a verdict register.
2. **Make contradictions relevance-aware.** Only an implication whose failure would bias *this* estimator under *this* adjustment set can produce IDENTIFICATION_ASSUMPTION_CONTRADICTED. Other failures should become a separately labelled "graph or premise misspecified, not load-bearing" finding. Expose NC validity, effect homogeneity and row order as named assumptions.
3. **Honour `estimand_kind` or refuse it.** For an unimplemented kind, return UNSUPPORTED_DESIGN_OR_ESTIMAND and include the kind in the estimand string.
4. **Require a time index for time-series designs.** Shift by period rather than by row, and add "consecutive periods" to the warrant.
5. **Fix the dependency graph:**
   - a conclusion with no rule is not established
   - derived assumptions default to no bypass
   - tier comes from the best intact path
   - a dependency audit is required for causal claims
