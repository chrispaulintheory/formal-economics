# Repair A — Evidence Provenance, Scientific Warrants & Dependency-Graph Integrity

**Status:** Developer-tested (pending independent sealed validation by Claude).  
**Addresses:** Claude Milestone 7 Review Failure **F1** (`W01–W22`, 22/22 attacks succeeded on frozen M7) and Dependency-Graph Probes **P3, P4, P5, P7, P8**.  
**Pre-Registered Criteria:** [REPAIR_ACCEPTANCE_CRITERIA.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/REPAIR_ACCEPTANCE_CRITERIA.md)

---

## 1. What Was Wrong & Why It Happened

In frozen Milestone 7 (`56ef107`), `issue_scientific_verdict()` verified only the *shape and boolean fields* of caller-constructed `IdentificationResult`, `EstimationResult`, `DiscriminationResult`, `Derivation`, and `Evidence` objects:
- Any caller could instantiate well-formed objects by hand without running a certificate, estimator, or dataset audit (`W01, W02, W04, W18, W19, W21`).
- `warrant_digest` covered only `warrant.to_dict()`, omitting `verdict_status` (`W07`) and `explanation` (`W06`), and CLI `warrant-check` treated `warrant_digest` as optional (`W02`).
- Statistical summaries (`statistically_significant`, `weak_identification`, `tost_passed`, `specified_effect_size`) and in-memory non-established `Assumption.status` values were accepted as caller assertions without recomputation (`W07, W08, W09, W11, W16, W17`).
- Charter tier ceilings were not enforced by `ClaimType` (`W03`), institution-match guards fired only for `data_provenance == "empirical_observed"` (`W05`), unspecified CLI provenance defaulted to `"empirical_observed"` (`W14`), graph-reality checks matched only a literal substring (`W12`), `is_independent_validation` was self-declarable (`W13`), claim/certificate/estimation variables were unverified (`W15`), `inadequacy_classification` was an unchecked free string (`W18`), T3 institutional rules lacked dated records and Z3 mutual-exclusivity checks (`W21`), `dependency_audit` was optional (`W22`), and no revocable verdict register existed (`W10, W20`).
- `AssumptionDependencyGraph` had five defects (`P3` orphan conclusions established, `P4` derived assumptions defaulting to direct bypass, `P5` weakest tier polluted by unused contradicted OR branches, `P7` retracted non-assumption nodes ignored, `P8` missing `derive_conclusion_support_status()` and unintegrated with `verdicts.py`).

---

## 2. What Changed

1. **New provenance & revocation module — [provenance.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/epistemology/provenance.py):**
   - `TrustOrigin` enum distinguishing `ENGINE_COMPUTED`, `EXTERNALLY_IMPORTED_UNVERIFIED`, and `CALLER_ASSERTED`.
   - `ExecutionProvenance` binding `procedure_name`, `code_version_digest` (SHA-256 across all `src/m7/**/*.py` files), `dataset_fingerprint`, `model_or_graph_hash`, `estimand_summary`, `config_digest`, `assumptions_digest`, `result_digest`, `issued_at_utc`, and HMAC-SHA256 `attestation_mac` (supporting external key injection via `M7_ATTESTATION_KEY_FILE` / `M7_ATTESTATION_KEY`).
   - External reviewer attestation (`M7_REVIEWER_ATTESTATION_KEY_FILE` / `M7_REVIEWER_ATTESTATION_KEY`) required for `INDEPENDENT_BLIND_VALIDATION` (`W13`).
   - Full-verdict digest (`compute_verdict_digest`) and `verdict_attestation` covering `verdict_id`, `issued_at_utc`, `verdict_status`, `effective_tier`, `explanation`, `validation_provenance`, and `warrant_digest` (`W02, W06, W07, W10`).
   - Append-only, non-destructive `VerdictRegister` (`register_verdict`, `revoke_verdict`, `record_contradicting_evidence`, `check_verdict`) wired into `ScientificVerdict.from_dict()` and CLI `audit` / `warrant-check` / `revoke-verdict` / `record-evidence` (`W10, W20`).
2. **Schema & sanctioned computational producers — [schema.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/epistemology/schema.py):**
   - Added `CLAIM_TYPE_MIN_TIER` (`CAUSAL_EFFECT` capped at `T4` or weaker; `W03`), typed `AssumptionRole` (`GRAPH_REALITY`, etc.; `W12`), `specified_effect_size`/`treatment`/`outcome` on `EstimationResult` (`W07, W15`), `dataset_fingerprint` on `DiscriminationResult` (`W19`), `reviewer_id`/`reviewer_attestation` on `Scope` (`W13`), and `ExecutionProvenance` on `Evidence`, `Derivation`, `IdentificationResult`, `EstimationResult`, `DiscriminationResult`.
   - Added sanctioned engine producers `verify_accounting_identity()` (SymPy symbolic check; `W04`), `verify_formal_derivation()`, and `record_institutional_assumption()` (`W21`).
   - Tightened `Assumption.from_dict()` so any mismatch between claimed status and `recompute_status()` raises `ValueError` (`W11`).
3. **Verdict validator & provenance enforcement — [verdicts.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/epistemology/verdicts.py):**
   - Requires verified `ENGINE_COMPUTED` provenance on authoritative certificates, estimates, derivations, inadequacy diagnoses, empirical model comparisons, dependency audits, institutional records, and contradiction evidence (`W01, W02, W04, W10, W17, W18, W19, W21, W22`).
   - Recomputes `weak_identification`, `statistically_significant`, `tost_passed`, `specified_effect_size` exclusion, and all assumption statuses on both issuance and deserialization (`W07, W08, W09, W11, W16`).
   - Enforces closed `ALLOWED_INADEQUACY_CLASSIFICATIONS` / `RESOLVED_INADEQUACY_CLASSIFICATIONS` (`W18`), Z3 pairwise institutional mutual-exclusivity (`W21`), claim/certificate/estimation variable & graph-hash cross-checks (`W15`), and institution-match guard whenever `data_provenance != "formal_model_only"` (`W05`).
   - Integrates `AssumptionDependencyGraph.derive_conclusion_support_status()` directly into `issue_scientific_verdict()` (`P8, W22`).
4. **Engine producers & blind CLI — [certificates.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/identification/certificates.py), [auditor.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/audit/auditor.py), [designer.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/experiments/designer.py), [run_m7_blind_interface.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/scripts/run_m7_blind_interface.py):**
   - Stamped `ENGINE_COMPUTED` provenance on all genuine engine outputs; changed unspecified default `data_provenance` from `"empirical_observed"` to `"unspecified"` (`W14`); added `run_predictive_association_audit()`; added `--registry`, `--require-registered`, `revoke-verdict`, and `record-evidence` CLI commands (`W20`).
5. **Dependency graph repairs — [dependency_graph.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/epistemology/dependency_graph.py):**
   - Fixed `P3` (orphan `SCIENTIFIC_CONCLUSION` never established), `P4` (`can_be_directly_assumed=None` auto-disables direct bypass on derived assumptions), `P5` (`weakest_assumption_tier` computed over strongest intact consistent path only), `P7` (`retracted` flag / `metadata["retracted"]` propagates retraction across non-assumption nodes), and `P8` (`derive_conclusion_support_status()` + attested `provenance` on `audit_conclusion()`).

---

## 3. Developer Verification Results

### 3.1 Claude's Disclosed `warrant_attacks.py` (22 Attacks)
- **Baseline frozen M7 (`research/milestone-7`):** 22/22 attacks succeeded (0/22 blocked).
- **After Repair A (`research/milestone-7.1`):** **21/22 blocked directly** by Claude's unmodified `warrant_attacks.py` (`W01–W19, W21, W22` all `[blocked]`).
- **Transparent note on `W20` in the unmodified script:** Claude's original M7 script `w20()` creates a local `Evidence("EV_LATER_RCT", ...)` object and *never submits it to any engine API or registry* (because M7 had none), then runs `warrant-check` on a genuinely valid backdoor verdict. Rather than breaking valid `warrant-check` on unrevoked verdicts to game the old script, Repair A adds `VerdictRegister` + CLI `--registry` + `record-evidence` / `revoke-verdict`. `test_w20_revocation_via_python_verdict_register_and_cli` in [test_repair_a_provenance.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_a_provenance.py) demonstrates that submitting `EV_LATER_RCT` against `A_BACKDOOR_UNCONFOUNDEDNESS` immediately revokes the exact `W20` verdict and causes both `ScientificVerdict.from_dict(..., registry=reg)` and CLI `warrant-check --registry` to exit non-zero (`WarrantViolationError: ... REVOKED`).

### 3.2 Claude's `dependency_graph_audit.py` (8 Probes)
- **Baseline frozen M7:** 3/8 passed (`P3, P4, P5, P7, P8` failed).
- **After Repair A:** **8/8 passed** (`P1, P2, P3, P4, P4b, P5, P6, P7, P8` all passing).

### 3.3 Additional Developer Tests
- [test_repair_a_provenance.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_a_provenance.py): 8 new adversarial & revocation tests (internally consistent fabricated payloads, cross-run certificate/estimate graph-hash splicing, forged `ENGINE_COMPUTED` MAC, external reviewer key attestation, Z3 institutional mutual exclusivity, unverified external imports, `specified_effect_size` roundtrip & explanation tampering, full `W20` CLI/Python revocation).
- Full M7.1 pytest suite (`research/milestone-7.1/tests/`): all tests pass (baseline M7 `test_adversarial_warrants.py` updated strictly so its *honest* positive fixtures use sanctioned M7.1 engine producers rather than caller-asserted dataclasses).

---

## 4. Guarantees Enforceable Now vs. Remaining Limitations

**Enforceable Guarantees:**
- No public Python API call, serialized JSON payload, or blind CLI invocation can mint an authoritative scientific verdict from caller-asserted or unverified externally imported fields.
- Any modification to `verdict_status`, `explanation`, `warrant`, `assumptions`, `evidence_history`, or `dependency_audit` after engine execution invalidates `warrant_digest`, `verdict_digest`, `verdict_attestation`, and/or `ExecutionProvenance.attestation_mac`.
- When verdicts are tracked in a `VerdictRegister`, subsequent contradicting evidence non-destructively revokes affected verdicts so stale serialized copies fail re-validation.

**Remaining Limitations (Explicitly Documented):**
- **Content integrity ≠ scientific truth:** Verified `ExecutionProvenance` proves *which M7.1 procedure and code digest produced a result from which dataset and graph*. It does **NOT** establish that the supplied causal graph, institutional premises, or raw input CSV accurately describe economic reality.
- **Python process trust boundary:** Without an externally supplied key file (`M7_ATTESTATION_KEY_FILE`), a caller with full source/memory access in the same Python process could read the fallback module HMAC key. For sealed review, the reviewer can set `M7_ATTESTATION_KEY_FILE` and `M7_REVIEWER_ATTESTATION_KEY_FILE` out-of-band.
- **Independent validation status:** Not yet independently validated; awaits Claude's fresh sealed tests.
