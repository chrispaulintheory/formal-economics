# Milestone 3 Independent Scientific Review

**Project:** Formal Economics  
**Reviewed Branch & Commit:** `claude/project-thread-8ysv9b` @ `e4b3983` (pre-registration at `d23ae65`; M2 baseline at tag `m2-original` / `17224a8`)  
**Reviewer:** Independent Scientific & Technical Reviewer  
**Overall Recommendation:** **REVISE (Accept with Mandatory Corrections Before Proceeding to Milestone 4)**

---

## 1. Executive Summary

Milestone 3 is a substantial engineering and methodological step forward from Milestone 2. Claude addressed every Milestone 2 review finding in good faith, rewrote the experimental Lean proofs cleanly over exact rationals (`Rat`), built a working exact-algebra disagreement debugger (`debugger/`), constructed executable 3-period dynamic models (`models/blocks.py`), pre-registered an empirical forecast scoring grid on real-time ALFRED vintages, and candidly documented two adversarial control failures (`C6`, `C7`).

However, **independent reproduction and adversarial auditing reveal three major scientific flaws** in Claude's headline claims:

1. **The "forward-looking household" discovery is a finite-horizon equation-counting artifact, not an economic finding.** In `discovery/enumerate_closures.py`, `CONSFN` contributes 3 equations ($t=1,2,3$) while `EULER` contributes 2 ($t=1,2$), and `active_all` bundles `TERMINAL` ($B_3 = 0$), yielding **20 equations in 19 unknowns**. Fifty-two of the 56 "overdetermined" models are simply 20- or 21-equation systems in 19 unknowns; even non-active `tax_rule_terminal + sfc` triggers the exact same overdetermination (Rule 5). We provide three machine-verified counterexamples (`MECHANISM_DISCOVERY_AUDIT.md`) showing that active FTPL closes uniquely with backward-looking SFC households or 50% hand-to-mouth TANK households.
2. **The "exact set of seven conflicting assumptions" is a stylized finite-horizon closure overdetermination, not an incompatibility between FTPL and MMT.** Lean (`JointModel.lean`) and Python (`JOINT_PREDET`) do not even prove the same seven assumptions—they match in cardinality (`7`) only by a coincidence of 2-period scalar equations vs. 3-period grouped blocks (`14` equations in `13` unknowns). Moreover, MMT rejects at least three of the seven assumptions (`ActiveS1`, `ActiveS2`, `Terminal`), and `PRICES_CONFLICT` unfaithfully translates forward-looking catalogue pricing (`MMT-26`) as purely backward-looking (`CONFLICTING_ASSUMPTIONS_AUDIT.md`).
3. **Cochrane's claimed "modest win over SPF" (F5-a) is an information-set mismatch.** `score.py` compared Cochrane's April 29, 2022 essay against **SPF 2022Q1** (February 2022—before Russia invaded Ukraine and before March 2022 CPI printed 8.54%). Against the information-matched **SPF 2022Q2** (4Q CPI = `4.61% > 4.27%`), SPF passes `F5-a` too, leaving **zero** comparative wins for any forecaster (`FORECAST_REPRODUCTION.md`). In addition, headlining that *"Wray's stagflation prediction failed"* obscures that it is definition-dependent (`F3-a` fails at `+1.0 pp`, `F3-b` passes at `+0.5 pp`, peak rise `+0.6 pp`), though it clearly failed at the Volcker-scale severity implied by Wray's own text (`MMT-36`).

Additionally, we identified a **latent soundness bug in `debugger/solver.py`** (`eq_consistent` clears denominators without Rabinowitsch saturation, falsely returning `True` on `[Eq(x/y, 2), Eq(x/y, 3)]`).

---

## 2. Independent Verification of Implementation & Reproduction Log

All verification checks were independently executed against commit `e4b3983` without modifying Claude's files (model/discovery/control/forecast scripts were reproduced in an isolated copy `/tmp/m3_repro`). Note: the working tree already had a pre-existing unstaged timing-only diff in `research/milestone-3/models/results/baseline.json` (`seconds` fields only).

| Check | Exact Command Executed | Result |
|---|---|---|
| Lean build & experimental modules | `cd lean && lake build && lake build FormalEconomics.Experimental.Disagreement FormalEconomics.Experimental.JointModel` | **PASS** (6 + 5 jobs; Lean v4.36.0) |
| Lean axiom audit | `cd lean && lake env lean scripts/PrintAxiomsExperimental.lean` | **PASS** (28 theorems; only `propext`, `Classical.choice`, `Quot.sound`; zero `sorry`/`admit`/`native_decide`) |
| M2 corpus, claims, mutation tests | `cd research/milestone-2 && python3 -I tools/locate_corpus.py && python3 -I tools/check_claims.py && python3 -I tools/test_check_claims.py` | **PASS** (69/69 quotes verbatim; 0 errors, 2 `unclear` warnings; 8/8 mutations caught) |
| M3 mechanism library checker | `cd research/milestone-3 && python3 -I mechanisms/check_library.py` | **PASS** (9 entries, 5 mechanisms) |
| M3 adversarial controls | `cd /tmp/m3_repro && python3 -I controls/run_controls.py` | **PASS** (6 pass, C6 & C7 fail; byte-identical to `controls/results.json`) |
| M3 forecast scoring | `cd /tmp/m3_repro && python3 -I forecast/score.py` | **PASS** (byte-identical to `forecast/results.json`) |
| M3 discovery enumeration | `cd /tmp/m3_repro && python3 -I discovery/enumerate_closures.py` | **PASS** (200.6s; 112 models, 18 rules; byte-identical to `rules.json` & `closures.json`) |
| M3 exact dynamic model solves | `cd /tmp/m3_repro && python3 -I models/run_comparison.py` | **PASS** (7m17s; exact match across all 6 JSON files excluding `seconds` timing fields) |

**Code defects found during audit:**
1. **`debugger/solver.py` L99, L191 (`eq_consistent`):** Clearing denominators with `sp.numer(sp.together(...))` admits spurious zero-denominator roots (e.g., `x/y = 2 ∧ x/y = 3` returns `True`). Must add Rabinowitsch saturation variables (`denom * z - 1 = 0`) before certifying algebraic consistency.
2. **`DYNAMIC_MODEL_COMPARISON.md` L114:** States *"The seven blocks contain 20 equations in 19 unknowns"*—inaccurate; the 7 MUS blocks contain **14 equations in 13 unknowns** (`20` equations in `19` unknowns is the full 10-block `JOINT_PREDET` model).
3. **`forecast/score.py` L174, L195–199:** Uses `SPF 2022Q1` (Feb 2022) instead of `SPF 2022Q2` (May 2022) to benchmark Cochrane's April 29, 2022 essay (`F5`).
4. **`mechanisms/library.yaml` L47:** Cites `F3 primary cell failed` as contradicting evidence for `M-CONFLICT`, whereas `MMT-36` explicitly attributes the expected stagflation to Fed tightening (*"Chairman Volcker sharply increased rates"*).

---

## 3. Audit of the Economic Representation Methodology (Section 6)

**Progress toward the motivating question (*"Why do economists studying the same reality arrive at different explanations?"*):**  
Milestone 3 makes **genuine, concrete progress** on mapping *where* disagreement enters the 7-step chain (`ECONOMIC_REPRESENTATION_PROBLEM.md`):
- **Strengths:** The pipeline now cleanly separates **semantic ambiguity** (registered senses in `taxonomy.yaml`, Lean `Definitions`), **accounting identity vs. causal ordering** (Dulmage–Mendelsohn matchings in `debugger.py`, Lean `same_equation_different_rule`), **model closure conflicts** (MUS/MCS), and **observational equivalence** (Lean `active_passive_same_path`, control `C4`).
- **Weaknesses:**
  1. **Researcher-dependent translation at Steps 2–5:** Every major verdict still hinges on how Claude translated verbal prose into equations (e.g., translating `MMT-26`'s forward-looking catalogue pricing into backward-looking `PRICES_CONFLICT`; choosing `TERMINAL: B_3 = 0`; choosing `F3-a` thresholds). Because the formal tools only audit Steps 5–6, reproducibility of classifications across *different* human/AI encoders remains untested.
  2. **Adversarial controls are non-blind and incomplete:** As Claude candidly admits, controls `C1–C8` were authored by the same system that built the pipeline. Controls `C6` (compatible but unsupported) and `C7` (valid proof from false premise) **fail**, exposing the core architectural blind spot: the debugger cannot distinguish an empirically supported mechanism from an empirically absurd one. The proposed sealed blind-control protocol (`ADVERSARIAL_CONTROL_RESULTS.md` §3) is well-designed and should be executed in Milestone 4.

---

## 4. Evaluation of the Common Economic Substrate (Section 7)

`substrate/substrate.yaml` and `COMMON_ECONOMIC_SUBSTRATE.md` adopt the right minimalist philosophy: keep the substrate thin (Layer O observables, Layer L latents, Layer A accounting identities) and leave behavioural rules, pricing closures, and `TERMINAL` as removable blocks.

**Hidden theoretical commitments & exclusions still embedded in the operational substrate (`models/blocks.py`):**
1. **Consolidated Treasury + Central Bank (`BUDGET`):** Pre-consolidates fiscal and monetary authorities into one issuer of a single 1-period nominal bond. This excludes institutional monetary-transmission mechanisms (reserve-market segmentation, commercial bank credit creation, balance-sheet constraints, central bank independence/remittances) and excludes **long-term debt maturity / revaluation**.
2. **One-good closed economy without investment, capital, or physical production (`GOODS: C + g = Y`):** Excludes investment accelerator/multiplier dynamics, sectoral bottlenecks, import/energy terms-of-trade shocks (central to 2021–22 inflation!), physical resource constraints, and supply chains.
3. **Deterministic perfect foresight with 3 discrete periods:** Excludes uncertainty, risk premia, learning/adaptive expectations, and forecast errors—which automatically forces exact intertemporal identities and creates finite-horizon truncation artifacts (`TERMINAL`).
4. **Aggregate representative quantities:** Excludes income/wealth distribution heterogeneity (despite MMT's emphasis on distributional conflict and modern macro's TANK/HANK literature).

Thus, while `substrate.yaml` is conceptually neutral on paper, the *executable* substrate in `models/blocks.py` excludes several of the most important real-world macroeconomic channels by construction.

---

## 5. Cross-Reference to Companion Audit Reports

- **[MILESTONE_2_RESOLUTION_VERIFICATION.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-3/MILESTONE_2_RESOLUTION_VERIFICATION.md):** Item-by-item audit of all 23 Milestone 2 findings (13 fully resolved, 8 partially resolved, 2 replaced by new problems).
- **[CONFLICTING_ASSUMPTIONS_AUDIT.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-3/CONFLICTING_ASSUMPTIONS_AUDIT.md):** Audit of Lean `JointModel.lean` and Python `JOINT_PREDET`, granularity dependence, fidelity gaps, and counterexamples.
- **[MECHANISM_DISCOVERY_AUDIT.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-3/MECHANISM_DISCOVERY_AUDIT.md):** Refutation of the "forward-looking household" discovery (equation-counting proof + 3 machine-verified counterexamples), `eq_consistent` soundness bug, and discovery-methodology assessment.
- **[FORECAST_REPRODUCTION.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-3/FORECAST_REPRODUCTION.md):** Full reproduction of `score.py`, discovery of the `SPF 2022Q1` vs. `2022Q2` timing error, latest-vintage re-scoring across all cells, and audit of Wray's `F3` stagflation call.
- **[MILESTONE_4_RECOMMENDATION.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-3/MILESTONE_4_RECOMMENDATION.md):** Concrete, executable, falsifiable Milestone 4 experiment (Cross-Country Out-of-Sample Mechanism Tournament) and open-source tooling stack.

---

## 6. Acceptance Verdict & Required Revisions

**Verdict: REVISE (Minor targeted corrections required before locking Milestone 3; do NOT reject the milestone).**

Milestone 3's core infrastructure (exact-rational Lean proofs, M2 resolutions, pre-registered ALFRED pipeline, honest control failure reporting, and block-level debugger) is genuinely valuable. Before closing Milestone 3 and launching Milestone 4, four specific corrections should be applied:

1. **Retract or reframe the "forward-looking household" discovery claim** in `FINAL_REPORT.md` and `AUTOMATED_DISCOVERY_ROADMAP.md` to accurately reflect that it is a finite-horizon boundary-counting conflict (`TERMINAL` + 3-date `CONSFN` = 20 eqs in 19 unknowns), not a general requirement of FTPL.
2. **Qualify the "seven conflicting assumptions" headline** to note its granularity dependence, the difference between Lean's 2-period core and Python's 3-period 14-equation subsystem, and the fact that neither school accepts all seven assumptions (and fix the "20 equations in 19 unknowns" typo in `DYNAMIC_MODEL_COMPARISON.md` L114).
3. **Fix the `SPF 2022Q1 → 2022Q2` benchmark mismatch for `F5`** in `forecast/score.py` and update `EMPIRICAL_FORECAST_EVALUATION.md`, and qualify `F3` as *failed at the +1.0 pp / Volcker scale, passing at +0.5 pp* (consistent with `PREREGISTRATION.md`).
4. **Patch the denominator-clearing soundness bug** in `debugger/solver.py` (`eq_consistent`) using Rabinowitsch saturation.
