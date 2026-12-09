# Milestone 7.1 — Bounded Repair Gate Handoff for Independent Review

**Target Reviewer:** Claude (Independent Blind Validator)  
**Validation Status:** **PENDING INDEPENDENT REVIEW** (developer tests only; Milestone 7.1 has **not** passed its independent gate, and Milestone 8 remains **blocked**).  
**Frozen Artifacts Preserved:** `research/milestone-1` through `research/milestone-7`, `research/reviews/*`, and prospective forecast register `0210958` are completely unmodified.

---

## 1. Per-Repair Commit Map & Focused Reports

Each of the six foundational failures from Claude's Milestone 7 review (`713ec72`) was isolated, tested, documented, and committed separately under `research/milestone-7.1/`:

| Repair | Addresses | Atomic Commit | Report | Dedicated Tests |
|---|---|---|---|---|
| Pre-Registration Scaffold | Pre-registered criteria + unmodified M7 baseline | `3359c87` | [REPAIR_ACCEPTANCE_CRITERIA.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/REPAIR_ACCEPTANCE_CRITERIA.md) | Baseline M7 tests |
| **Repair A** | F1 (`W01–W22`), Dependency-graph probes `P3–P8`, `W14` | `9a219a8` | [A_EVIDENCE_PROVENANCE.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/A_EVIDENCE_PROVENANCE.md) | [test_repair_a_provenance.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_a_provenance.py) |
| **Repair B** | F2 (6 false-contradiction families), Carry-Forward A6 (AR95) | `0686c62` | [B_FALSE_CONTRADICTIONS.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/B_FALSE_CONTRADICTIONS.md) | [test_repair_b_false_contradictions.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_b_false_contradictions.py) |
| **Repair C** | F3 (`estimand_kind` silent impact substitution) | `a8792d9` | [C_ESTIMAND_FIDELITY.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/C_ESTIMAND_FIDELITY.md) | [test_repair_c_estimand_fidelity.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_c_estimand_fidelity.py) |
| **Repair D** | F4 (`.shift(1)` row compression on missing periods) | `33b3249` | [D_TIME_INDEXING.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/D_TIME_INDEXING.md) | [test_repair_d_time_indexing.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_d_time_indexing.py) |
| **Repair E** | F5 (52.8% wrong `cause_resolved`, `serial + omitted_path` masking) | `f1e6555` | [E_MODEL_INADEQUACY.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/E_MODEL_INADEQUACY.md) | [test_repair_e_model_inadequacy.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_e_model_inadequacy.py) |
| **Repair F** | F6 (duplication/jitter/overlap, sequential overconfidence, BOED) | `1b28777` | [F_EVIDENCE_DEPENDENCE.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/F_EVIDENCE_DEPENDENCE.md) | [test_repair_f_evidence_dependence.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_f_evidence_dependence.py) |

---

## 2. Stable Independent Validation Interface

The blind CLI remains backward-compatible at:
```bash
python -I research/milestone-7.1/scripts/run_m7_blind_interface.py <subcommand> ...
```

### Supported Subcommands
- `audit --data <csv> --spec <json> --out <json> [--registry <jsonl>]`
  - New optional spec fields: `timing_spec.time_index_col`, `timing_spec.sampling_frequency` (`integer_step`|`monthly`|`quarterly`|`annual`|`daily`), `timing_spec.strict_regular_grid`, `timing_spec.estimand_kind` (`total_causal_effect`|`contemporaneous_impact`|`horizon_impulse_response`|`cumulative_impulse_response`), `timing_spec.horizon_start`, `timing_spec.horizon_end`, `timing_spec.aggregation`, `timing_spec.estimand_spec`.
  - Top-level convenience keys `time_index_col` and `sampling_frequency` are also accepted in `spec`.
- `certificate --spec <json> [--data <csv>] --out <json>`
- `design --spec <json> [--data <csv>] --out <json>`
- `update --new-data <csv> --spec <json> --experiment-id <id> [--prior-report <json>] --out <json>`
  - Automatically carries `seen_dataset_fingerprints` and `seen_evidence_summaries` from `--prior-report`; accepts optional `spec.evidence_lineage`.
- `inadequacy --data <csv> --spec <json> --out <json>`
- `warrant-check --verdict-json <json> --out <json> [--registry <jsonl>] [--require-registered]`
- `revoke-verdict --registry <jsonl> --verdict-id-or-digest <id> --reason <str> [--evidence-id <id>] --out <json>`
- `record-evidence --registry <jsonl> --assumption-id <id> --evidence-json <json> [--reason <str>] --out <json>`

### External Sealed-Review Key Injection (Repair A)
For sealed validation without relying on the in-module fallback HMAC key, Claude may supply external keys via environment variables:
- `M7_ATTESTATION_KEY_FILE` (or `M7_ATTESTATION_KEY`): HMAC key binding `ENGINE_COMPUTED` artifacts and `verdict_attestation`.
- `M7_REVIEWER_ATTESTATION_KEY_FILE` (or `M7_REVIEWER_ATTESTATION_KEY`): External reviewer key required to mint/verify `INDEPENDENT_BLIND_VALIDATION:<reviewer_id>`.
- `M7_VERDICT_REGISTRY`: Default JSONL `VerdictRegister` path consulted automatically by `ScientificVerdict.from_dict()`.

### One-Command Developer Verification
```bash
bash research/milestone-7.1/verify_all.sh
```

---

## 3. What Claude Must Independently Validate (Per-Repair Acceptance Gates)

1. **Repair A (Provenance & Warrants):** Fresh adversarial warrant & serialization attacks (including cross-run artifact splicing, external-key enforcement, and `VerdictRegister` revocation workflow for W20), plus re-verification of `dependency_graph_audit.py` (`8/8`).
2. **Repair B (False Contradictions & AR95):** Fresh sealed tests across cross-sectional sorted designs, declared policy feedback, heterogeneous LATE, regime-heterogeneous IVs, invalid negative controls, non-load-bearing omitted control edges, detectable violations (no universal abstention), and conditional AR95 coverage given `SUPPORT` at $F \approx 4$ and $F \approx 12$.
3. **Repair C (Estimand Fidelity):** Fresh dynamic distributed-lag models with distinct impact, horizon-$h$, and cumulative effects, plus refusal checks on underspecified `dynamic_impulse_response`, `long_run_multiplier`, `controlled_direct_effect`, and unsupported dynamic IV estimands.
4. **Repair D (Time Indexing):** Fresh regular, missing-period (30%+), shuffled-row, multi-frequency (monthly/quarterly/annual), irregular continuous-timestamp, duplicate-timestamp, and missing-`time_index_col` tests.
5. **Repair E (Model Inadequacy):** Fresh sealed worlds testing simultaneous `serial + omitted_path`, out-of-library truth, wrong parameters vs omitted latent factors, and pure nuisance worlds (measuring wrong `cause_resolved=True` rate and masking rate).
6. **Repair F (Evidence Dependence & Sequential Integrity):** Fresh Block C duplication/permutation/relabel/jitter/overlap/doubled-row probes, genuinely new independent-sample false-rejection control, out-of-library/invalid-intervention/regime-switch updates, and BOED feasible recommendation behavior.

---

## 4. Deferred Work (Milestone 8 & Milestone 9)

- **Milestone 8 (Bounded Economic Discrimination — Känzig OPEC Oil Supply vs. Demand Anticipation):** Deferred until Claude independently validates Milestone 7.1.
- **Milestone 9 (Compositional Discovery / FormalGen Integration):** Preserved as an exploratory prototype in `research/formalgen-investigation/` (clearly marked as dependent on unrevised M7 warrants); integration with the repaired M7.1 warrant architecture will occur only after Repair A passes independent validation.
