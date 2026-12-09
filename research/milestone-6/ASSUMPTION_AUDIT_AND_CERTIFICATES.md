# Milestone 6 — Assumption Epistemology, Dependency Graph, Substantive Certificates, and Assumption-Testing Engine

> [!WARNING]
> **Independent Review Correction Notice (Milestone 7, post-review `f55e953`):**
> Original Milestone 6 code (`research/milestone-6/src/m6/`) is preserved for historical reproducibility. Per Claude's independent audit (`ASSUMPTION_AND_CERTIFICATE_AUDIT.md`, `SEALED_BLIND_VALIDATION_RESULTS.md`), the following implementation defects were identified and are repaired in Milestone 7 (`research/milestone-7/src/m7/`):
> 1. **Vacuous Z3 check (WITHDRAWN as "graph-specific proof"):** `_graph_specific_linear_z3_check` solved a graph-independent tautology (`pi1=pi2=c, b1*pi1=b2*pi2=d, b1!=b2`) that returned UNSAT for every graph; only the graphical NetworkX checks were substantive.
> 2. **Supplied graph marked verified:** `engine.py` set `A_GRAPH_SPEC_VALID` to `FORMALLY_ESTABLISHED` ("verified") whenever conditional graphical identification passed, even for wrong graphs omitting `Z -> Y`.
> 3. **Descriptive-only dependency graph & truncation bug:** Causal verdicts did not consult `AssumptionDependencyGraph`, and `max_sets=32` truncation silently corrupted `essential_assumptions_all_paths`.
> 4. **Control-variable `.shift(1)` lag defect:** Backdoor, IV, and intervention estimators lagged controls by 1 period, producing severe bias on contemporaneous confounders (T1: mean `1.02` vs. true `0.30`, `0%` CI coverage).
> 5. **Misclassified contradictions & multiplicity:** Weak valid IVs (`F < 10`), classical measurement error (`r < 0.60`), and simultaneous feedback with a valid shifter were labeled `EMPIRICALLY_CONTRADICTED`; single failures were irreversible; up to ~12 tests ran at `α = 0.01` without multiplicity control or power reporting.
> 6. **Data-dependent TOST margin:** When `sesoi_raw` was omitted, `delta = 0.10 * sd(y)/sd(x)` depended on sample variances.

**Core Code:**
- [epistemology.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/assumptions/epistemology.py)
- [dependency_graph.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/assumptions/dependency_graph.py)
- [certificates.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/formal/certificates.py)
- [structural_compiler.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/formal/structural_compiler.py)
- [assumption_auditor.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/audit/assumption_auditor.py)
- [causal_verdicts.py](file:///Volumes/projects/formal_economics/research/milestone-6/src/m6/verdicts/causal_verdicts.py)

**Regression Tests:** [test_assumptions_and_certificates.py](file:///Volumes/projects/formal_economics/research/milestone-6/tests/test_assumptions_and_certificates.py), [test_audit_and_verdicts.py](file:///Volumes/projects/formal_economics/research/milestone-6/tests/test_audit_and_verdicts.py)

---

## 1. Formal Epistemology of Economic Assumptions (§3)

Every substantive assumption in Milestone 6 is represented as a structured `Assumption` carrying:
1. **Multi-role `categories`** (non-mutually-exclusive subset of 10 categories): `DEFINITION`, `ACCOUNTING_IDENTITY`, `MATHEMATICAL`, `INSTITUTIONAL`, `BEHAVIORAL`, `MEASUREMENT`, `CAUSAL`, `IDENTIFICATION`, `BOUNDARY`, `STATISTICAL`. For example, Känzig's OPEC announcement exclusion assumption simultaneously plays `CAUSAL`, `IDENTIFICATION`, and `INSTITUTIONAL` roles.
2. **Explicit `EpistemicStatus`** (10 statuses; **no scalar truth score**): `DEFINITIONAL`, `FORMALLY_ESTABLISHED`, `INSTITUTIONALLY_VERIFIED`, `EMPIRICALLY_SUPPORTED`, `EMPIRICALLY_CONTRADICTED`, `ASSUMED_NOT_VERIFIED`, `TESTABLE_NOT_TESTED`, `UNTESTABLE_WITH_AVAILABLE_EVIDENCE`, `SENSITIVE_TO_SPECIFICATION`, `UNKNOWN`.
3. **Necessary-vs-Sufficient Promotion Guard (`Assumption.record_test()`):**
   - Failing a `necessary_implication` test (e.g., Hansen $J$ overidentification, lead placebo, negative-control violation, compliance/selection failure) transitions the assumption to `EMPIRICALLY_CONTRADICTED`.
   - Passing a `necessary_implication` test **NEVER** upgrades an untestable assumption to `EMPIRICALLY_SUPPORTED` — it records the passed check while keeping status at `UNTESTABLE_WITH_AVAILABLE_EVIDENCE` or `ASSUMED_NOT_VERIFIED`.
   - Only `sufficient_evidence` checks on empirically verifiable assumptions (e.g., first-stage $F \ge 10$ for relevance itself) can upgrade status to `EMPIRICALLY_SUPPORTED`.

---

## 2. Machine-Readable Assumption Dependency Graph (§4)

`AssumptionDependencyGraph` (`dependency_graph.py`) represents an **AND/OR derivation hypergraph** over 8 node types (`DEFINITION`, `OBSERVATION`, `MEASUREMENT`, `ASSUMPTION`, `MATHEMATICAL_PROPOSITION`, `IDENTIFICATION_STRATEGY`, `EMPIRICAL_ESTIMATE`, `SCIENTIFIC_CONCLUSION`), supporting multiple alternative derivation paths per conclusion and Z3 SAT mutual-exclusivity checks (`check_logical_consistency()`).

For any conclusion $C$, `audit_conclusion(C)` computes:
1. **Required assumptions** — both `essential_assumptions_all_paths` (intersection across minimal sufficient sets) and `all_candidate_path_assumptions` (union);
2. **Verified assumptions** (`DEFINITIONAL`, `FORMALLY_ESTABLISHED`, `INSTITUTIONALLY_VERIFIED`, `EMPIRICALLY_SUPPORTED`);
3. **Empirically testable assumptions**;
4. **Unsupported / untestable assumptions**;
5. **Contradicted assumptions**;
6. **Conclusion survival under removal** (`conclusions_surviving_removal()` via exact AND/OR fixed-point reachability, distinguishing conclusions with an intact alternative derivation path from those that collapse);
7. **Minimal sufficient assumption sets** (exact antichain minimization over AND/OR rules) and **alternative conclusions** entailed by differing assumptions.

---

## 3. Substantive Identification Certificates (§5)

Milestone 5's blanket `"PROVEN_UNIQUE_UNDER_ASSUMPTIONS"` and `"PROVEN_OBSERVATIONALLY_EQUIVALENT"` labels are permanently retired. `build_identification_certificate()` emits a `SubstantiveIdentificationCertificate` with atomic `CertificateClause` items that actually inspect the graph, dataset, and institutional constraints:

| Verified Clause / Guarantee | Method | What It Catches (Verified in `test_negative_certificates_all_12_plus_cases`) |
|---|---|---|
| Graph schema & acyclicity | `networkx.is_directed_acyclic_graph` + node-set checks | Undeclared edge endpoints, overlapping obs/unobs sets, directed cycles |
| Institutional consistency | Z3 SAT against canonical & custom incompatibilities | Contradictory institutional claims (e.g., sovereign fiat + currency union) |
| Treatment, outcome, & instrument membership/observability | Graph + DataFrame column checks | Phantom instruments (`NOT_A_VAR`), missing dataset columns, unobserved treatment in `do(X)` |
| Adjustment-set admissibility | Descendant & observability checks | Conditioning on post-treatment mediators or treatment descendants |
| Graphical IV relevance & exclusion | `nx.has_path(G, Z, X)` + **unbounded** `nx.is_d_separator(G_under_X, {Z}, {Y}, W)` | Direct $Z \to Y$, bypassing $Z \to M \to Y$, latent $U \to (Z, Y)$, collider conditioning `Z -> C <- U -> Y`, length-10+ unobserved backdoors (fixes M5 `cutoff=6`) |
| Intervention & ICP metadata | Graphical path & d-separation checks on `intervention_node` / `environment_node` | Spillover $I \to Y$, direct environment shift $E \to Y$, unaligned intervention target |
| Empirical first-stage relevance | HAC Wald $F \ge 10, p < 0.05$ (when dataset supplied) | Weak instruments (`EMPIRICALLY_UNSUPPORTED_DESIGN`) |
| Graph-specific symbolic check | Linear structural equations built from actual `G` edges (no hardcoded `2, 1, 2`) | Preserves non-Gaussian caveat (never claims global equivalence outside linear-Gaussian scope) |
| Explicit unverified exclusion guard | Always emits `exclusion_restriction_empirical_status` as `UNTESTABLE_WITH_AVAILABLE_EVIDENCE` / `ASSUMED_NOT_VERIFIED` | Prevents conditional graphical identification from ever being confused with verified empirical truth |

### Structural Compiler Dynamic Repairs (`M5-R09`: S1, S2, V3, V5)
`research/milestone-6/src/m6/formal/structural_compiler.py` eliminates Milestone 5's hard-coded stability matrix: `_compute_symbolic_jacobian_spectral_radius()` differentiates the actual compiled SymPy equations $F(y_t, y_{t-1}) = 0$ to compute $J = A^{-1}B$. An explosive inflation equation ($\pi = 1.5\pi_{t-1}$) now yields spectral radius $\ge 1.5$, `dynamically_stable_at_default = False`, and `passed = False`. Policy-rate reachability (`policy_rate_reaches_slack`) is computed directly from compiled equations, `Abs(x)` is supported in Z3, and `Eq(1/(x-1), 1/(x-1), evaluate=False)` with $x=1$ returns `unsat` (with an explicit `reject_folded_boolean_true` guard when SymPy folds a raw identity prior to invocation).

---

## 4. Assumption-Testing Engine & Corrected Causal Verdicts (§§6–7)

`audit_design_assumptions()` runs design-appropriate empirical tests while preserving identification boundaries:
- **IV designs:** Debiased Bartlett HAC `IV2SLS`, HAC first-stage $F$, weak-IV-robust **Anderson–Rubin 95% & 90% confidence sets** (grid test inversion), **Hansen $J$ / Wooldridge HAC overidentification test** ($p < 0.01$ when $\ge 2$ IVs), **cross-regime IV stability** ($p < 0.005$), **lead placebo**, **negative-control outcome test**, DAG-implied **conditional independence checks**, and **Conley–Hansen–Rossi (2012) plausibly exogenous UCI bounds + breakdown $\gamma^*$**.
- **Intervention designs:** Compliance $R^2$ and residual selection-into-treatment test (when `assignment_col` is present), incoming pre-treatment edge-severing diagnostic (detects incomplete severing / selection even without an assignment column), and state-dependence interaction test (prevents mislabeling state-dependent slopes as observational confounding).
- **Observational designs:** Lead placebo, 4Q timing placebo, split-sample stability, negative control, and **Cinelli–Hazlett (2020) $RV_{q=1}$ & $RV_{q=1,\alpha=0.05}$**.

`evaluate_causal_verdict()` replaces Milestone 5's `p >= 0.10 -> REFUTED` rule with **TOST equivalence testing** (`tost_equivalence_test()`) against a declared smallest economically meaningful effect size (SESOI $\delta$, default `0.10` SD), requiring **both** the 90% Wald CI and (for IV) the bounded 90% Anderson–Rubin set to lie strictly inside $(-\delta, +\delta)$ before issuing `PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED`. Wide confidence intervals around small or insignificant estimates receive `INSUFFICIENT_PRECISION` — never a false zero-effect verdict.

### Certificate & Audit Limitations (Stated Explicitly)
1. **Fundamentally untestable assumptions remain untestable:** A single-instrument exclusion violation ($Z \to Y$ constant across regimes, with no second IV or negative control) and a contemporaneous unobserved confounder under a falsely declared closed backdoor cannot be detected from observational data alone. The engine's guarantee in such cases is preserving `UNTESTABLE_WITH_AVAILABLE_EVIDENCE`, `IDENTIFICATION_ASSUMPTION_UNVERIFIED`, and reporting quantitative sensitivity/breakdown bounds (Conley–Hansen–Rossi / Cinelli–Hazlett).
2. **Necessary tests have finite-sample size and power limits:** Passing Hansen $J$ does not prove all instruments are valid (both may share bias), and failing a placebo at $\alpha = 0.01$ can occur by chance ~1% of the time under valid designs.
