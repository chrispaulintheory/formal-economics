# SPEC — Protocol v0.1: Layer 0 Epistemology & Gatekeeper

**Repository:** `formal-economics`
**Layer:** Layer 0 — Epistemological Acceptance Rules & Gatekeeper
**Status:** v0.1 (foundational; executable)
**Schema:** `schema/epistemology_v0_1.py` (stdlib-only, frozen, strictly typed)
**Reference slice:** `claims/banks_lend_deposits.py`
**Tests:** `tests/test_epistemology_v0_1.py` (38 tests, all passing)

---

## Purpose

Layer 0 is the machine-enforced filter through which every economic statement must
pass before it can be treated as established knowledge in this project. Its job is
not to decide economic truth; its job is to reject **category errors, missing
definitions, unverified claims, and unfalsifiable predictions**, and to enforce
**neutrality toward economic schools**.

No statement enters `accepted` status by authority or by self-assigned school label.
Every `accepted` statement carries a verified evidence artifact matching its
category, and normative preferences cannot derive positive conclusions.

This layer is deliberately dependency-free (Python standard library only) so the
gate can run in any environment and be audited by inspection.

---

## 1. Epistemic categories

Every statement carries exactly one of nine categories:

| Category | Meaning | Typical tier (T1–T8) |
|---|---|---|
| `definition` | An explicit term definition (one label, one meaning). | T1 |
| `theorem` | A conditional deduction inheriting the weakest tier of its premises. | capped by premises |
| `accounting_identity` | True by construction (double-entry bookkeeping). | T1 |
| `physical_constraint` | A real/physical limit (e.g. energy, labour time). | T2 |
| `institutional_rule` | A dated, sourced legal / institutional rule (never a bare boolean). | T3 |
| `empirical_observation` | An observed statistical regularity. | T5 |
| `causal_mechanism` | A causally identified mechanism. | T4 |
| `prediction` | An untested, falsifiable forecast. | T7 |
| `normative_preference` | A value judgment (T8); cannot derive positive conclusions. | T8 |

Tiers follow the Project Charter's T1–T8 knowledge types (definition/identity → T1,
physical constraint → T2, institutional rule → T3, ... value judgment → T8). A
conclusion's tier is capped at its weakest load-bearing premise; only T1–T3 may be
used as hard constraints. This aligns with `research/milestone-7.1/.../schema.py`
(`KnowledgeTier`) and the Project Charter.


---

## 2. Status lifecycle

```
draft -> pending_review -> accepted
                  |         |
                  v         v
              contested   falsified
```

| Status | Meaning |
|---|---|
| `draft` | Statement entered; structure not yet complete. |
| `pending_review` | Structure complete; awaiting evidence/review. |
| `accepted` | Passes the gate: verified, category-matched evidence. |
| `contested` | Challenge under review; returns to `pending_review` on revision. |
| `falsified` | Refuted by evidence; may return to `pending_review` only on revision. |

Transitions: a statement may not jump straight to `accepted` from `draft`; it must
pass through `pending_review`. `contested` / `falsified` are challenge outcomes,
not destinations reached by assertion.

---

## 3. Acceptance rules (the gate)

`verify_epistemic_gate(claim) -> (ok, errors)` is deterministic and rejects a claim
if any of the following hold:

1. **Structure errors** (`FormalClaim.validate_structure`): empty `claim_id`,
   `statement`, `conclusion`; missing `terms` (explicit definitions required);
   tier/category incoherence; a positive category carrying T8; a
   `normative_preference` not at T8.

2. **Normative → positive firewall:** a non-normative claim that lists
   `normative_premise_ids` is rejected — normative preferences cannot derive
   positive conclusions. Enforced at construction and re-asserted by the gate.

3. **Unverified `accepted` claims:** an `accepted` claim must carry at least one
   evidence artifact, and at least one artifact of the type required by its
   category (see §4). An `accepted` claim may not rest on caller-asserted evidence
   alone; at least one artifact must be engine-computed (or externally imported).

4. **`theorem` at `accepted`:** the `LeanProofArtifact` must have
   `lean_exit_code == 0`, `contains_sorry == False`, and `axiom_free == True`.
   A theorem with `contains_sorry=True` or a non-zero Lean exit code is rejected.

5. **`prediction` at `accepted`:** must carry a `FalsificationSpecArtifact`
   stating what evidence would count against it. Unfalsifiable predictions are
   rejected.

6. **`institutional_rule` at `accepted`:** must carry a
   `DocumentaryEvidenceArtifact` with a citation and an accessed date.

7. **Category errors:** a `RealAsset` has no counterparty liability; a
   `FinancialClaim` requires distinct `holder`/`issuer` and a NOMINAL
   `settlement_unit`; unit kind (REAL vs NOMINAL) must match the unit — physical
   constraints are strictly separated from nominal claims.

---

## 4. Evidence artifacts required per category (for `accepted`)

| Category | Required artifact |
|---|---|
| `definition` | `DocumentaryEvidenceArtifact` |
| `theorem` | `LeanProofArtifact` (exit 0, no sorry, axiom-free) |
| `accounting_identity` | `AccountingDerivationArtifact` (balances check) |
| `physical_constraint` | `DocumentaryEvidenceArtifact` |
| `institutional_rule` | `DocumentaryEvidenceArtifact` (citation + dates) |
| `empirical_observation` | `EmpiricalSeriesArtifact` |
| `causal_mechanism` | `CausalIdentificationArtifact` |
| `prediction` | `FalsificationSpecArtifact` |
| `normative_preference` | `DocumentaryEvidenceArtifact` |

Every artifact carries a content hash and an `ExecutionProvenance` trust origin
(`CALLER_ASSERTED`, `EXTERNALLY_IMPORTED_UNVERIFIED`, `ENGINE_COMPUTED`), mirroring
the Milestone 7.1 trust boundary.


---

## 5. Assets & institutions (typed, not booleans)

- `RealAsset` — no counterparty liability (e.g. gold, energy).
- `FinancialClaim` — explicit `holder`, `issuer`, `settlement_unit: Unit`,
  `accounting_standard`. A loan is the bank's claim on the borrower; a deposit is
  the customer's claim on the bank; reserves are the bank's claim on the central
  bank.
- `UnitKind` is strictly `REAL` (physical quantities: hours, kWh, goods) vs.
  `NOMINAL` (currency/accounting units: USD, EUR, reserves). The two are never
  interchangeable.
- `InstitutionalRule` carries `rule_id`, `statement`, `jurisdiction`,
  `citations: tuple[str, ...]`, `effective_from`, `effective_until`,
  `source_text`, `accessed_date` — institutional facts are dated, sourced inputs,
  never booleans and never axioms.
- `SystemBoundary` is `closed_world` or `open_economy`.

---

## 6. Neutrality toward economic schools

- No statement reaches `accepted` by authority or self-assigned school label.
- Competing definitions coexist, each labelled (e.g. `Money.broad` vs `Money.base`);
  a bare ambiguous term is a type error.
- Propositions that matter to any school's critics are included alongside that
  school's own; counterexamples are sought in both directions.
- Every modelling choice is a dated, supplied input (recorded with
  justification, alternatives, objections, sources), never an axiom.

---

## 7. Reference vertical slice: "Banks lend out their customers' deposits"

`claims/banks_lend_deposits.py` encodes the classic claim using Protocol v0.1,
separating:

- **Term definitions:** `bank_deposit`, `central_bank_reserve`,
  `commercial_bank_loan` (typed `FinancialClaim`s).
- **Institutional / accounting rules:** double-entry loan origination
  (Dr loan, Cr new deposit — the loan creates the deposit; no pre-existing deposit
  required), plus reserve, capital, liquidity-coverage, and settlement-reserve
  rules.
- **Where the colloquial statement fails:** on balance-sheet mechanics — "lending
  out deposits" inverts causality; loans create deposits.
- **Where constraints genuinely bind:** reserve requirements, capital ratios, the
  LCR, and access to central-bank settlement constrain expansion and settlement,
  but do not fund loan creation.

The reference claim is `causal_mechanism` at `pending_review` (T4): its structure
passes `validate_structure` and `verify_epistemic_gate`, but `accepted` is a review
decision, not an assertion made here. This matches the open empirical question in
`OPEN_QUESTIONS.md` #19: *"Does reserve availability constrain bank lending?"*

---

## 8. Verification

Run the suite from the repository root:

```
research/milestone-5/.venv/bin/python -m pytest tests/ -q
```

All 38 tests pass. The layer is additive: no existing files were modified, so
existing Lean and Milestone test suites are unaffected.

