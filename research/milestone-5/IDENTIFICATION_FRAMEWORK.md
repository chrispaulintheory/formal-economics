# Milestone 5 — The Economic Identification Framework

> [!WARNING]
> **Independent Review Correction — Certificate & Refutation Scope (`2026-12-08`, Verdict: `REVISE`)**  
> Independent audit (`PROTOCOL_AND_IDENTIFICATION_AUDIT.md` §4 & §6) showed that Milestone 5's `certify_identification()` and Layer E `REFUTED` rules overstate their guarantees:
> 1. **Vacuous certificates withdrawn:** `PROVEN_UNIQUE_UNDER_ASSUMPTIONS` and `PROVEN_OBSERVATIONALLY_EQUIVALENT` are **withdrawn** as proof claims. In M5, the IV, intervention, and ICP branches set `identified = True` without checking graph exclusion, graph membership, or treatment observability; the Z3 witnesses were constant hardcoded formulas; NetworkX backdoor search used `cutoff=6`; and `PROVEN_OBSERVATIONALLY_EQUIVALENT` holds only within linear-Gaussian second-moment models.
> 2. **Unsupported `REFUTED` rule withdrawn:** Calling `p >= 0.10` (and AR `p >= 0.10`) `CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS` without an equivalence test (TOST) caused an `11.8%` false-refutation rate on genuine non-zero effects in the sealed blind suite.
> 3. **Assumption acceptance:** M5 applies supplied identifying designs (`--instruments-json`, `--intervened-family`, `--closed-backdoor-families`) without testing them (`60.5%` false ID under false assumptions). Substantive certificates, assumption auditing, and TOST uncertainty verdicts replace these in Milestone 6 (`research/milestone-6/`).

**Version:** `5.1.0-frozen`  
**Core Implementation:** [ontology.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/ontology.py), [spec.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/mechanisms/spec.py), [identification_verifier.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/formal/identification_verifier.py), [engine.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/engine.py)

---

## 1. The Scientific Problem Addressed

Milestone 4 delivered a reproducible empirical forecasting engine, but independent review (`research/reviews/milestone-4/`) exposed its foundational scientific obstacle: **the system could not distinguish predictive relationships from causal economic mechanisms**. On 104 independent blind worlds it declared non-causal proxies to be "recovered mechanisms" (`F1` wages `8/8`, `F2` deficits `7/8`) and misclassified pure white noise as a missing mechanism (`G` `16/16`).

Milestone 5 separates forecasting from scientific identification across **13 operational epistemic concepts**, **7 independent scientific layers (`A`–`G`)**, **10+ non-collapsible structured verdicts**, **DoWhy + Z3 formal identification certificates**, and **established causal/econometric estimators**.

---

## 2. Operational Definitions of the 13 Core Concepts (§4)

Implemented programmatically in [ontology.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/ontology.py) (`EPISTEMIC_DEFINITIONS`):

| Concept | Operational Definition | What It Establishes | What It Does NOT Establish |
|---|---|---|---|
| **Observation** | Realization of a measurement procedure on a unit at date $t$ and data vintage $v$. | Value returned by a measurement procedure. | Construct validity or causal link. |
| **Association** | Statistical dependence $P(X, Y \mid W) \ne P(X \mid W)P(Y \mid W)$. | Co-movement in the observed sample. | Causal direction or stability under intervention. |
| **Prediction** | Strictly ex-ante OOS loss reduction $\mathbb{E}[L(Y_{t+h}, f(I_t))]$ vs information-matched benchmark. | Forecasting value under historical regime. | Causation or invariance under $do(X)$. |
| **Mathematical implication** | Deductive consequence $\Gamma \vdash \phi$ verified symbolically or via SMT/Lean. | Conditional logical entailment. | Empirical truth of $\Gamma$ or $\phi$. |
| **Accounting implication** | Stock-flow / balance-sheet identity holding by national-accounts definition. | Consistency constraint every model must obey. | Which behavioral variable adjusts (causal direction). |
| **Causal explanation** | Structural equations $Y := f_Y(\text{Pa}(Y), U_Y)$ describing generative transmission. | Falsifiable counterfactual hypothesis. | Identification from observational data. |
| **Causal identification** | Uniqueness of $\theta(P(Y \mid do(X=x)))$ from observable/interventional distributions under assumptions $A$. | Recoverability *conditional on $A$*. | Empirical truth of untestable assumptions in $A$. |
| **Mechanism identification** | Identification of the *specific structural pathway* (e.g., M6 demand-capacity vs M7 FTPL valuation) linking $X$ to $Y$. | Discrimination among competing channels. | Universal law outside scope conditions. |
| **Parameter identification** | Injectivity of $\theta \mapsto P_\theta(V)$ (point) or set containment $\theta \in \mathcal{S}(P)$ (partial). | Whether structural slopes ($\kappa, \beta, \phi$) are pinned down. | Correctness of overall model class. |
| **Model identification** | Unique selection of structural model $M$ from library $\{M_1, \dots, M_K\}$ ruling out equivalence and misspecification. | Single library match up to statistical power. | Absence of unconsidered mechanisms outside library. |
| **Observational equivalence** | Distinct causal structures $M_1 \ne M_2$ inducing identical observational distribution $P_{M_1}(V_{\text{obs}}) = P_{M_2}(V_{\text{obs}})$. | Fundamental boundary of observational data. | Equal counterfactual behavior under $do(X)$. |
| **Intervention** | Exogenous operation $do(X=x)$ or soft shift perturbing $P(X \mid \text{Pa}(X))$ while keeping $P(Y \mid \text{Pa}(Y))$ invariant. | Direct access to post-intervention response. | External validity under Lucas-critique regime shifts. |
| **Counterfactual inference** | Episode-specific query $Y_{x'}(u)$ via Abduction–Action–Prediction (Pearl Level 3). | Conditional counterfactual under a fully specified SCM. | Model-free truth. |

---

## 3. Selected Open-Source Scientific Methods & Packages (§5)

Rather than implementing ad-hoc substitutes or bloated toolchains, Milestone 5 selects the smallest coherent established stack (pinned in [requirements-lock.txt](file:///Volumes/projects/formal_economics/research/milestone-5/requirements-lock.txt), Python `3.13.12`):

| Scientific Method | Established Library & Version | Role in Milestone 5 Engine |
|---|---|---|
| Graphical causal identification (back-door, front-door, IV, d-separation) | `dowhy==0.14`, `networkx==3.7` | Formal DAG identification & collider/backdoor path enumeration (`identification_verifier.py`) |
| Instrumental variables 2SLS, weak-IV Stock–Yogo $F$, Wu–Hausman, Bartlett HAC LP-IV | `linearmodels==7.1` | Layer E IV estimation & §16 external energy-supply shock LP-IV case study |
| Time-series regression, Newey–West HAC, Ljung–Box, McLeod–Li, VAR | `statsmodels==0.15.0`, `scipy==1.18.1` | Layer D Clark–West OOS tests, residual-structure diagnostics, Andrews Sup-Wald breaks |
| Formal verification of identifiability, observational equivalence, denominator safety & exact real-algebraic solving | `z3-solver==5.5.0.0`, `sympy==1.14.0` | Machine-checked Z3 proofs of observational equivalence / IV uniqueness + repaired structural compiler (`C1–C6`, M3 12-case solver) |
| Sensitivity analysis & Invariant Causal Prediction | Cinelli–Hazlett (2020) $RV_{q=1}$, Peters et al. (2016) ICP / Chow invariance | Layer E unobserved-confounding sensitivity & observational-vs-interventional slope invariance |

---

## 4. Identification-Aware Mechanism Specification (§6)

Every mechanism (`M1`–`M8`) in [spec.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/mechanisms/spec.py) explicitly separates: hypothesized causal mechanism, mathematical representation, observable vs latent variables, measurement assumptions, potential confounders, mediating variables, colliders (which MUST NOT be conditioned on, e.g., contemporaneous `policy_rate` in `M1`), feedback relationships, temporal ordering, institutional prerequisites, valid interventions, exclusion restrictions, testable implications vs untestable assumptions, alternative explanations, scope conditions, and an executable `CausalGraphSpec` (GML/NetworkX graph).

### Formal Verification Scope (DoWhy + Z3 SMT)
[identification_verifier.py](file:///Volumes/projects/formal_economics/research/milestone-5/src/m5/formal/identification_verifier.py) generates machine-readable `IdentificationCertificate` JSON objects combining DoWhy graphical identification with four Z3 SMT theorems:
1. `unobserved_confounding_implies_observational_equivalence` (Z3 `SAT` witness: $\beta_1 = 0$ and $\beta_2 = 1/2$ generate identical $(\Sigma_{XX}, \Sigma_{XY}, \Sigma_{YY}) = (2, 1, 2)$).
2. `reverse_vs_forward_causality_observational_equivalence` (Z3 `SAT` witness: pure $Y \to X$ and pure $X \to Y$ match identical covariance matrices).
3. `iv_relevance_and_exclusion_entail_unique_beta` (Z3 `UNSAT` of $\beta_1 \ne \beta_2$ under $\pi \ne 0$ and exclusion).
4. `intervention_and_icp_shift_entail_unique_beta` (Z3 `UNSAT` under hard `do(X)` and soft ICP variance shift).

> [!IMPORTANT]
> **Explicit Epistemic Guard on Every Certificate:** Formal verification proves **ONLY logical entailment from stated graphical and structural assumptions**. It **NEVER** implies that any exclusion restriction, exogeneity assumption, or DAG omission holds empirically.

---

## 5. Seven Independent Scientific Layers (`A`–`G`) & Non-Collapsible Verdicts (§7, §8)

```mermaid
flowchart LR
    A["Layer A: Measurement<br/>(reliability, leakage, missingness)"]
    B["Layer B: Accounting<br/>(stock-flow, C4 reachability)"]
    C["Layer C: Math Structure<br/>(units algebra, Z3 denoms, closure)"]
    D["Layer D: Prediction<br/>(OOS Clark-West + Holm, AR(2) residuals)"]
    E["Layer E: Causal Identification<br/>(DoWhy+Z3 cert, IV/ICP/placebos/RV1)"]
    F["Layer F: Discrimination<br/>(equiv, missing mech, null, meas fail)"]
    G["Layer G: Scientific Evidence<br/>(7-layer dossier + ID boundary report)"]
    A --> G
    B --> G
    C --> G
    D --> G
    E --> G
    F --> G
```

**Non-Inheritance Invariant:** No layer automatically inherits a positive verdict from another layer. As verified on real US observational data (`run_blind_interface.py` on `US_repaired_quarterly.csv`), a channel can simultaneously receive `MEASUREMENT_ADEQUATE_WITH_CAVEATS` (A), `ACCOUNTING_CONSISTENT` (B), `STRUCTURAL_MODEL_VALID_CONDITIONALLY` (C), and `PREDICTIVE_RELATIONSHIP_SUPPORTED` (D) while remaining **`CAUSAL_EFFECT_NOT_IDENTIFIED`** in Layers E and F.

**Structured Verdict Set (`IdentificationVerdict`):** Never collapsed into a scalar truth score. Every `StructuredVerdict` mandates: `claim`, `evidence`, `assumptions_required`, `uncertainty`, `alternatives_considered`, `limits_of_conclusion`, and `what_would_resolve`. Supported verdicts include all 10 required categories (`PREDICTIVE_RELATIONSHIP_SUPPORTED`, `PREDICTIVE_RELATIONSHIP_NOT_SUPPORTED`, `CAUSAL_EFFECT_IDENTIFIED_UNDER_ASSUMPTIONS`, `CAUSAL_EFFECT_NOT_IDENTIFIED`, `OBSERVATIONALLY_EQUIVALENT`, `INSUFFICIENT_EVIDENCE`, `MODEL_INADEQUATE`, `MEASUREMENT_INADEQUATE`, `MECHANISM_NOT_TESTED`, `STRUCTURAL_MODEL_INVALID`), plus `CAUSAL_EFFECT_REFUTED_UNDER_ASSUMPTIONS` (when controlled intervention or strong IV actively refutes a predictive proxy), `ACCOUNTING_CONSISTENT/INCONSISTENT`, `STRUCTURAL_MODEL_VALID_CONDITIONALLY`, and `MEASUREMENT_ADEQUATE_WITH_CAVEATS`.
