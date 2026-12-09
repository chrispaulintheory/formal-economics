# Repair B — False Contradictions, Relevance-Aware Attribution & AR Verdict Intervals

**Status:** Developer-tested (pending independent sealed validation by Claude).  
**Addresses:** Claude Milestone 7 Review Failure **F2** (6 valid-design families falsely declared `IDENTIFICATION_ASSUMPTION_CONTRADICTED` at 98.7–100%) and Carry-Forward **A6** (Wald post-selection under-coverage under weak/moderate IV).  
**Pre-Registered Criteria:** [REPAIR_ACCEPTANCE_CRITERIA.md](file:///Volumes/projects/formal_economics/research/milestone-7.1/REPAIR_ACCEPTANCE_CRITERIA.md)

---

## 1. What Was Wrong & Why It Happened

1. **Cross-sectional lead placebo (`IV_XSEC_SORTED_BY_TREATMENT`, 100% false contradiction):** `auditor.py` executed `_lead_placebo_test()` whenever `ts.is_time_series or len(graph_spec.feedback_pairs) == 0` (and unconditionally on backdoor designs), shifting row positions by `-1` even on cross-sectional datasets sorted by treatment.
2. **Policy feedback with declared outcome lags (`POLICY_FEEDBACK_OUTCOME_LAG`, 100% false contradiction):** When policy legitimately responds to lagged outcomes ($X_t \leftarrow Y_{t-1}$, `outcome_lags=(1,)`), future $X_{t+1}$ is a descendant of $Y_t$, so testing $X_{t+1} \perp Y_t$ rejects 100% of the time under sequential exogeneity.
3. **Conflating joint observable-implication rejections with identification contradiction (`IV_TWO_VALID_HETEROGENEOUS_LATE` 100%, `IV_REGIME_HETEROGENEOUS_EFFECT` 98.7%, `BD_INVALID_NEGATIVE_CONTROL` 100%):** Overidentification $J$ and cross-regime IV stability test the *conjunction* (exclusion AND effect homogeneity); negative-control tests test (unconfoundedness/exclusion AND negative-control validity). Frozen M7 attributed every rejection solely to exclusion or backdoor unconfoundedness.
4. **Non-load-bearing DAG misspecification among controls (`BD_IRRELEVANT_OMITTED_EDGE_AMONG_CONTROLS`, 100% false contradiction):** Omitting an edge strictly among observed controls ($W_1 \to W_2$) caused the implied $W_1 \perp W_2$ test to reject and mark `A_GRAPH_MATCHES_REALITY` contradicted, escalating to `IDENTIFICATION_ASSUMPTION_CONTRADICTED` even though adding $W_1 \to W_2$, $W_2 \to W_1$, or a latent common cause $U \to (W_1, W_2)$ preserves full backdoor identification given $W=\{W_1, W_2\}$.
5. **Wald post-selection under-coverage on IV `SUPPORT` (Carry-Forward A6):** Frozen M7 reported the Wald 95% CI as the verdict interval even for weak/moderate IVs (63% conditional coverage at $F \approx 4$, 75% at $F \approx 12$).
6. **Hidden assumptions:** Linearity (`A_LINEARITY`), effect homogeneity (`A_EFFECT_HOMOGENEITY`), negative-control validity (`A_NEGATIVE_CONTROL_VALIDITY`), and time-index / row-order assumptions were absent from the warrant.

---

## 2. What Changed

1. **Qualified Verdict Vocabulary — [verdicts.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/epistemology/verdicts.py):**
   - Added `VerdictStatus.OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` (requiring an active failing `ENGINE_COMPUTED` diagnostic) and `VerdictStatus.GRAPH_MISSPECIFIED_NON_LOAD_BEARING` (requiring a valid conditional `IdentificationResult` plus an active failing `ENGINE_COMPUTED` non-load-bearing `dag_ci:` test).
   - Enforced Repair A6 in `_validate_causal_positive_warrant`: IV `CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY` always requires a bounded AR95 set excluding zero.
2. **Relevance-Aware Diagnostic Attribution & AR Verdict Intervals — [auditor.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/src/m7/audit/auditor.py):**
   - **Lead placebo gating:** Runs strictly when `ts.is_time_series is True`, and skips $X_{t+1}$ lead placebo on backdoor designs whenever `ts.outcome_lags` or treatment–outcome `feedback_pairs` declare policy feedback from lagged outcomes.
   - **Joint implication attribution:** Overidentification $J$ (`overidentification_j`) and cross-regime IV stability (`cross_regime_iv_stability`) map rejection to `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` naming `["A_IV_EXCLUSION_EXOGENEITY", "A_EFFECT_HOMOGENEITY"]`; negative-control rejection (`negative_control_outcome`) maps to `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` naming `[unconfoundedness/exclusion, "A_NEGATIVE_CONTROL_VALIDITY"]`.
   - **Load-bearing DAG perturbation check (`_is_ci_failure_load_bearing`):** For each implied d-separation $(a \perp b \mid C)$, tests three structural perturbations ($a \to b$, $b \to a$, and latent $U_{ab} \to \{a, b\}$). Only if at least one perturbation breaks graphical identification of $(X, Y)$ is the test attached to `A_GRAPH_MATCHES_REALITY` (preserving high-power detection of undeclared simultaneous feedback); if all three perturbations preserve identification, the rejection is attached to `A_GRAPH_NON_LOAD_BEARING_IMPLICATIONS` and emitted as `GRAPH_MISSPECIFIED_NON_LOAD_BEARING`.
   - **Named assumptions exposed:** `A_LINEARITY`, `A_EFFECT_HOMOGENEITY`, `A_TIME_INDEX_REGULARITY` / `A_ROW_ORDER_EXCHANGEABILITY`, and (when supplied) `A_NEGATIVE_CONTROL_VALIDITY`.
   - **AR95 verdict interval (Repair A6):** IV designs report the weak-IV-robust Anderson–Rubin 95% confidence set as `verdict.warrant.estimation.ci95` (`verdict_ci95_source = "anderson_rubin_95"`), preserve the Wald CI as `wald_ci95_reference`, and gate IV `SUPPORT` strictly on `ar_bounded and ar_excludes_zero`.

---

## 3. Developer Verification Results ([test_repair_b_false_contradictions.py](file:///Volumes/projects/formal_economics/research/milestone-7.1/tests/test_repair_b_false_contradictions.py))

| Test Family | Frozen M7 Behavior | Repair B Developer Result |
|---|---|---|
| `IV_XSEC_SORTED_BY_TREATMENT` (20 reps) | 100% false `CONTRADICTED` | **0/20** `CONTRADICTED`, ≥90% `SUPPORT` |
| `POLICY_FEEDBACK_OUTCOME_LAG` (20 reps) | 100% false `CONTRADICTED` | **0/20** `CONTRADICTED`, ≥90% `SUPPORT` |
| `IV_TWO_VALID_HETEROGENEOUS_LATE` (15 reps) | 100% false `CONTRADICTED` | **0/15** `CONTRADICTED` → `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` |
| `IV_REGIME_HETEROGENEOUS_EFFECT` (15 reps) | 98.7% false `CONTRADICTED` | **0/15** `CONTRADICTED` → `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` |
| `BD_INVALID_NEGATIVE_CONTROL` (15 reps) | 100% false `CONTRADICTED` | **0/15** `CONTRADICTED` → `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` |
| `BD_IRRELEVANT_OMITTED_EDGE_AMONG_CONTROLS` (15 reps) | 100% false `CONTRADICTED` | **0/15** `CONTRADICTED` → `GRAPH_MISSPECIFIED_NON_LOAD_BEARING` |
| Undeclared simultaneous feedback (20 reps) | 96% caught | **≥90%** `IDENTIFICATION_ASSUMPTION_CONTRADICTED` preserved |
| Invalid IV among two IVs (`z2 -> y`, $\beta=0$, 20 reps) | 100% caught | **20/20** flagged (`UNRESOLVED`), **0/20** confident-wrong `SUPPORT` |
| Repair A6: IV AR95 conditional coverage given `SUPPORT` ($F\approx 4$, $F\approx 12$) | 63% / 75% (Wald) | **≥88–95%** conditional coverage via exact AR95 verdict interval |

---

## 4. Guarantees & Remaining Limitations

- **Enforceable Guarantees:** Valid cross-sectional designs, declared policy-feedback designs, heterogeneous-LATE / regime-heterogeneous IVs, invalid negative controls, and non-load-bearing omitted control edges no longer produce false `IDENTIFICATION_ASSUMPTION_CONTRADICTED` verdicts, while genuine observable discrepancies still block `CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY`. IV `SUPPORT` intervals now use exact AR95 sets rather than post-selection Wald CIs.
- **Remaining Limitations:** Single-IV exclusion, proportionally invalid IV pairs, and unobserved confounding without a valid negative control remain fundamentally untestable from observational data alone. `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` honestly flags that overidentification or negative-control tests cannot algebraically separate exclusion/unconfoundedness failure from effect heterogeneity or negative-control invalidity without additional design information. Independent sealed validation by Claude is still pending.
