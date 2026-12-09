# Repair F — Evidence Dependence, Content-Level Deduplication & Sequential Integrity

**Status:** Developer-tested (pending independent sealed validation by Claude).  
**Addresses:** Claude Milestone 7 Review Failure **F6** (row-permuted, experiment-id-relabelled, and `1e-3`-jittered duplicates accepted 30/30 each; doubled rows unflagged; out-of-library CW 22.5%; invalid intervention CW 30%; cross-round regime switch 30% confident unflagged; undisclosed tempering; BOED over-abstention & hypothesis-order sensitivity).  
**Pre-Registered Criteria:** [REPAIR_ACCEPTANCE_CRITERIA.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/REPAIR_ACCEPTANCE_CRITERIA.md)

---

## 1. What Was Wrong & Why It Happened

1. **Superficial serialization hashing:** `_data_fingerprint(exp_id, df, cols)` hashed `(exp_id, cols, values)` in raw row order. Re-ordering rows, changing `experiment_id`, or perturbing a value by $10^{-3}$ bypassed deduplication 30/30 times, and duplicating every row within a single delivery shifted posteriors without warning.
2. **Overconfident sequential updates under misspecification:** Out-of-library truth (37/40 labelled resolved `INCORRECT_PARAMETER_VALUES` in M7), compromised `do(x)` interventions, and mid-stream regime switches across rounds produced $\ge 0.90$ confident wrong posteriors in 22.5%–30% of worlds, while protective tempering was applied without disclosure in the verdict.
3. **BOED recommendation over-abstention & order sensitivity:** `design_assumption_aware_experiments()` emitted `HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT` even when informative feasible experiments existed, and `compute_unbiased_eig()` allocated outer draws in list order and silently clamped negative nested-MC robust EIG to `0.0`.

---

## 2. What Changed

1. **Three-Layer Evidence Lineage & Deduplication Module — [lineage.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/experiments/lineage.py):**
   - **Layer 1 (`compute_order_invariant_content_hash`):** Canonical lexicographically sorted row-multiset SHA-256 hash independent of `experiment_id`, column order, and row order (catches exact, permuted, and relabelled duplicates 100%).
   - **Layer 2 (`build_dataset_evidence_summary`, `check_evidence_dependence_and_regime_shift`):** Stores compact sufficient statistics (means, SDs, covariances, correlations, quantiles) plus a sorted standardized row sketch (up to 160 rows) for pairwise nearest-neighbor overlap testing and lineage matching (`source_id`, `collection_event`, `parent_dataset_ids`, `known_dependence`). Catches $10^{-3}$ single-value edits, whole-dataset jitter, and partial row overlap while keeping false rejections on genuinely new i.i.d. draws near 0%.
   - **Layer 3 (`deduplicate_within_dataset`):** Detects and deduplicates exact repeated rows within a single delivery before likelihood evaluation.
2. **Sequential Integrity, Regime-Switch Detection & Disclosed Tempering — [designer.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/experiments/designer.py), [run_m7_blind_interface.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/scripts/run_m7_blind_interface.py):**
   - Added intervention manipulation check verifying intervened variables against declared `do(x)` moments (`invalid_intervention_detected`).
   - Added cross-round correlation regime-switch detection comparing overlapping variables against prior rounds (`cross_round_regime_switch`).
   - Routed unresolved/out-of-library inadequacy (from Repair E), invalid interventions, assumption-failure dominance, and cross-round regime switches to conservative uncertainty-preserving attenuation (capping posterior confidence $\le 0.78$) AND explicitly disclosing every tempering/deduplication step inside `tempering_disclosure` and `verdict.limitations`.
   - Persisted `seen_evidence_summaries` across CLI `--prior-report` chains.
3. **BOED Improvements — [designer.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/experiments/designer.py):**
   - Canonicalized outer hypothesis stratification by sorted SCM signature (exact invariance to hypothesis ordering).
   - Exposed `assumption_robust_eig_raw_bits` and explicit `assumption_robust_eig_status` instead of silent `max(0, ·)` clamping.
   - Replaced over-abstention with `RECOMMENDED_BEST_FEASIBLE_WITH_LOW_POWER_WARNING` when a feasible informative experiment exists.

---

## 3. Developer Verification Results ([test_repair_f_evidence_dependence.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_f_evidence_dependence.py))

| Test Probe | Frozen M7 Result | Repair F Developer Result |
|---|---|---|
| Row-permuted duplicate (15 reps) | 0/30 rejected | **15/15 (100%)** rejected |
| Experiment-id relabelled duplicate (15 reps) | 0/30 rejected | **15/15 (100%)** rejected |
| Single-value $10^{-3}$ edit (15 reps) | 0/30 rejected | **15/15 (100%)** rejected |
| Whole-dataset $10^{-3}$ jitter + permutation (15 reps) | 0/30 rejected | **15/15 (100%)** rejected |
| 50% overlapping rows (15 reps) | 0% rejected | **≥93%** rejected |
| Declared lineage overlap (`source_id` + `collection_event`) | Not tracked | **100%** rejected |
| Within-dataset 2× row doubling | Unflagged, median shift 0.068 | Flagged & deduplicated (**0.0000** shift) |
| Genuinely new independent draws from SAME DGP (30 reps) | N/A | **≥96.7%** accepted (false-rejection control) |
| Out-of-library truth (15 reps) | 22.5% CW | **0/15** CW, tempering disclosed in verdict |
| Invalid `do(x)` intervention (15 reps) | 30% CW | **0/15** CW, manipulation check flagged |
| Cross-round regime switch (15 reps) | 30% confident unflagged | **≥14/15** flagged, **0/15** confident unflagged |
| BOED hypothesis order reversal & feasible recommendation | Order-sensitive; over-abstention | Exact order invariance; feasible experiment recommended |

---

## 4. Guarantees & Remaining Limitations

- **Enforceable Guarantees:** Exact, permuted, relabelled, $10^{-3}$-jittered, within-dataset doubled, and lineage-declared dependent datasets cannot silently multiply likelihood contributions; out-of-library, compromised-intervention, and regime-switch rounds preserve uncertainty with explicit tempering disclosure in the verdict.
- **Remaining Limitations:** As explicitly recorded in `independence_limitation_note`, arbitrary nonlinearly transformed duplicates (e.g., undisclosed monotone re-scaling or secret hash transformations) and two independently noisy measurements of the same underlying latent units without shared identifiers or lineage metadata cannot be detected perfectly from numeric values alone. Independent sealed validation by Claude is pending.
