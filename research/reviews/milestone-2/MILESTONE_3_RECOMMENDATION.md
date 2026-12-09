# Milestone 3 Recommendation — Smallest Useful Next Research Milestone

**Reviewer:** Astra (Independent Scientific & Technical Review)  
**Date:** 8 December 2026  
**Objective:** Define the smallest scientifically rigorous milestone that resolves Milestone 2's core defects and tests whether Claude's "conditionally compatible" synthesis actually holds mathematically.

---

## 1. Gatekeeping Prerequisite: Targeted Revisions to Milestone 2

Before advancing to Milestone 3 (or as Phase 0 of Milestone 3), four specific defects in Milestone 2 should be fixed so the baseline is reproducible and unbiased:

1. **Publish the complete taxonomy & question specifications in the repo:** Add the exact definitions of disagreement types `1–13` and the 11 empirical-design questions to [ECONOMIC_CLAIM_SCHEMA.md](file:///Volumes/projects/formal_economics/research/milestone-2/ECONOMIC_CLAIM_SCHEMA.md) (and enforce type-definition lookup in `check_claims.py`).
2. **Correct asymmetric claim encodings and corpus omissions:**
   - Update [C-FTPL-GEN.yaml](file:///Volumes/projects/formal_economics/research/milestone-2/claims/C-FTPL-GEN.yaml) to reflect multi-period inflation-rate determination (`Book §1.4, §2.5`, `JEP §§4, 6`) and update `question_type` symmetrically (include `initiating_cause` and `transmission_mechanism` where `PR1` and `FTPL-07` explicitly supply them, and include `equilibrium_determinant` on `C-MMT-GEN` for `MMT-06`/`MMT-09`).
   - Update [C-FTPL-EXANTE.yaml](file:///Volumes/projects/formal_economics/research/milestone-2/claims/C-FTPL-EXANTE.yaml) (`sense_of_inflation` -> persistent multi-period inflation) and [C-MMT-RETRO.yaml](file:///Volumes/projects/formal_economics/research/milestone-2/claims/C-MMT-RETRO.yaml) (`OP 70` explicitly contests the `$5T` check cause of pandemic inflation).
   - Add Cochrane's Book `§1.2` (*"paying taxes in dollars is not essential"*), `§9.6` (JG critique), `§23.2` (Chartalism/Kelton critique), and `Hoover §3` (NKPC) to `corpus_quotes.yaml`, and inspect `cochrane_rba_2023.pdf`.
   - Downgrade `CMP-01` verdict from `conditionally_compatible` to `insufficiently_specified_to_compare` until a joint model is actually constructed; downgrade `CMP-01 D1` and `CMP-02 D2` so the surviving substantive disagreements over persistent inflation and 2021–22 causes remain flagged.
3. **Fix or remove `Nat` division artifacts in `Disagreement.lean`:** Replace `passiveRule B P = B / P` (which has a unique equilibrium at `B = 1` and fails at non-divisors) with a rational/real formulation or an explicit relational predicate `s * P = B` / divisibility witness, and remove the misleading gloss on `FixedMarkupBelowCapacity` (`p1 = p0` omits unit-cost shocks) and `CTRL-A` (stock-change vs flow-balance premise).
4. **Harden `check_claims.py`:** Validate `shared[].lean`, `disagreements[].term` against `terms`, require `mechanism` (or explicit `non_causal` flag) on causal claims, and distinguish deductive `derived` claims (checked by Lean) from informal `supported_by` claims.

---

## 2. Recommended Milestone 3: "One Joint Minimal Dynamic Model + Blind Control Suite + Pre-Registered Forecast Test"

Rather than expanding into more qualitative claim records, large frameworks, or unidentifiable retrospective regressions (`E4`, `E6`), the **smallest useful next milestone** should execute three tightly scoped, falsifiable tests of Milestone 2's own conclusions:

### Deliverable M3-1: One Minimal 2–3 Period Joint Dynamic Model (Tests `CMP-01`'s Core Hypothesis)
- **Question:** Does combining FTPL debt valuation with MMT mark-up pricing, capacity constraints, and wage–price conflict actually produce a mathematically coherent equilibrium system, or do the two closures contradict each other in multi-period dynamics?
- **Scope:** A small 2- or 3-period discrete-time model over `ℝ` (first written and solved algebraically/numerically in a short versioned Python script, and—if Chris approves Mathlib or a rational `ℚ` encoding—verified in Lean for existence/uniqueness/incompatibility) containing:
  1. Consolidated government flow budget & terminal valuation equation ($B_{t-1}/P_t = s_t + \beta E_t(B_t/P_{t+1})$).
  2. Policy rules: active fiscal rule ($s_t = \bar{s}$ or s-shaped rule) vs passive fiscal rule ($s_t$ adjusts to stabilize $B_t/P_t$), plus interest-rate rule $i_t$.
  3. Goods-market / pricing block: reverse-L / bottleneck supply with capacity $Y^*$ and cost-push / conflict rule ($P_t = (1 + m_t) W_t / \gamma$, $W_t$ responding to past $P_{t-1}$ and slack $Y_t/Y^*$).
- **Falsifiable payoff:** Directly resolves [MMT_FTPL_DISAGREEMENT_MAP.md](file:///Volumes/projects/formal_economics/research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md) §9 Question 6 (*"Would a capacity-constrained FTPL model and a fiscal-expectations-augmented MMT model be observationally distinguishable?"* and whether they are jointly consistent!). It will show explicitly whether active fiscal backing forces either output contraction or fiscal surrender when cost-push conflict raises $P_t$.

### Deliverable M3-2: Blind Natural-Language Control Suite (Validates the Schema Without Author Leakage)
- **Protocol:** Astra (or an external party) authors **4 realistic, unlabeled control pairs** (e.g., two authentic historical/textbook pairs such as Friedman vs Tobin on velocity/money, or Cochrane vs Summers on 2021 stimulus, plus two synthetic tricky pairs testing stock-vs-flow conflation and hidden scope shifts) with answers sealed beforehand.
- **Test:** Claude applies the revised Milestone 2 schema *blindly* (without modifying the schema mid-test) and checks whether the method recovers the sealed classifications (`type 1`, `type 2`, `type 8`, `type 9`, `insufficiently_specified`). This directly cures Milestone 2's non-blind control limitation.

### Deliverable M3-3: Pre-Registered Narrow Empirical Execution & Timing Gap Closure
- **Close the corpus timing gap:** Search for and ingest **2021–22 MMT statements during the surge** (e.g., Kelton/Mitchell/Wray essays from May 2021–June 2022) and **Cochrane's Book Chapter 21** (if library access is obtained) + `cochrane_rba_2023.pdf` so `CMP-02` compares contemporaneous claims rather than Feb/Dec 2021–22 asymmetries.
- **Execute one genuinely clean empirical scoring exercise:** Pre-commit exact operational definitions for `MMT-21` (*"not accelerating and is likely to gradually fall"*) and Wray's December 2022 stagflation prediction (*OP 70*), pull **St. Louis Fed ALFRED** first-release 2023–24 CPI/PCE and unemployment vintages *after* committing the rubric, and publish the exact forecast score.
- **Premise literature check (`E1`):** Verify the `29%` check-spending statistic cited in `OP 65` against the primary survey/NBER household-MPC papers (without claiming it decides between FTPL and MMT as schools).

---

## 3. What Remains Out of Scope for Milestone 3
- Executing `E4` (expected fiscal backing) or `E6` (supply-shock variance decomposition) on 2021–23 US data—unless an external identification strategy (e.g., cross-country or high-frequency fiscal-announcement event study with SDF controls) is separately justified.
- Full Mathlib port of `MonetaryObligations.lean` or fixing Milestone 1's Treasury-payment defects (keep M1's Treasury-payment pilot as an independent track per [MILESTONE_2_PROPOSAL.md](file:///Volumes/projects/formal_economics/research/reviews/milestone-1/MILESTONE_2_PROPOSAL.md)).
- Automated LLM claim extraction, OWL ontologies, or macOS UI tooling.
