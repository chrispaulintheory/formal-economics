# Adversarial control suite: results

**Question (brief §10).** Does the method tell apart the eight hard cases listed in the brief? Wherever it cannot, the failure is reported here as a finding.

**Result.** 6 of 8 controls pass and 2 fail. Both failures have the same cause: the tools check whether conclusions follow from assumptions, but nothing in the pipeline asks whether the assumptions are supported by evidence. These controls are **not blind**. I wrote them alongside the method, so the passes are a test of what the tools can express, not a validation. Section 3 sets out a sealed protocol so the reviewer can supply blind controls.

Reproduce with `python3 -I controls/run_controls.py`, which writes `controls/results.json`. The Lean-backed controls are checked by `lake build` and the axiom audit.

## 1. Results

| # | Category (brief §10) | Control | Expected | Observed | Pass? |
|---|---|---|---|---|---|
| C1 | Equivalent meaning, different wording | FTPL_FLEX with the budget written two ways: the standard form, and a scaled, rearranged residual form | Equivalent (type 2) | Identical unique solutions, to 20 digits | ✓ |
| C2 | Similar wording, incompatible meaning | "Inflation" as period change, continuous rise, or acceleration; one price path | Type 1 | Lean: `same_word_different_truth`, `continuous_but_not_accelerating` | ✓ |
| C3 | Same mathematics, different causal interpretation | One equation B = P·s under an active rule and under a passive rule | Type 7 | Lean: `same_equation_different_rule`, `rules_differ_off_path` | ✓ |
| C4 | Observationally equivalent models | Active FTPL, versus passive fiscal policy with a price anchor set to the FTPL price | Same baseline path; different response to an intervention | Baseline paths identical. After a transfer, P₁ is 1.082 (active) vs 1.024 (passive) | ✓, with a caveat |
| C5 | Genuine contradiction | JOINT_PREDET | Unsatisfiable, with a minimal unsatisfiable subset (MUS) | 7-block MUS, unique; Lean agrees | ✓ |
| C6 | Compatible but unsupported mechanisms | JOINT_DEMAND_OPEN with s₃ = 90: consistent and admissible | Consistent **and** flagged as lacking evidence | Reported "unique"; no evidence status at all | **✗** |
| C7 | Correct proof from false premises | MMT_CONFLICT proves exact transfer neutrality, but its premise (Ricardian households plus a passive surplus) is rejected by both schools' sources for 2021 | Valid **and** flagged "premise contested" | Proved without any flag; only the hand-written mechanism-library entry records the contradiction | **✗** |
| C8 | Accounting-consistent model, poor prediction | MMT_SFC: closes with BUDGET and GOODS; its conflict-shock implication (stagflation) corresponds to F3, whose primary cell failed | Accounting passes; prediction fails; on separate axes | Both reported, but by different tools | ✓, with a caveat |

## 2. Findings

1. **Gap between logic and evidence (C6, C7).** The debugger and Lean answer "does it follow?" and "can these hold together?". Neither answers "should we believe the premises?". A consistent joint model (C6) and a valid neutrality theorem (C7) come out looking like successes.
   - Fix, for Milestone 4: every model verdict should carry the evidence status of each block. That status should be pulled from the mechanism library's `supporting_evidence` and `contradicting_evidence` fields and reported per standard (see §4).
2. **Equivalence is tested only scenario by scenario (C4).** The debugger compares the solutions it is given. It caught the active/passive difference because I chose to run the transfer shock. Off-equilibrium differences that no listed intervention exercises would be missed. Lean proves the general statement only for a two-period core.
   - Fix: symbolic comparison of the solution maps as functions of the parameters, not of single solutions.
3. **Standards are kept apart only because the tools are (C8).** Accounting consistency (debugger), logical validity (Lean) and predictive performance (`forecast/score.py`) are never joined into one report. That keeps them from being conflated, but it also means no one sees all three together.
4. **The Milestone 2 controls (CTRL-A, B, C) were repeated.** All three still pass after the Lean rewrite. CTRL-C now passes only with the explicit unit-cost hypothesis, and `compatible_with_cost_shock` records the case where it fails. That is the review's point (Lean-1) put into effect.

## 3. Sealed protocol for blind controls (for the reviewer)

Milestone 2 review M3-2 asked for controls written by the reviewer. Proposed protocol:

1. **Authoring.** The reviewer writes N ≥ 8 pairs of claims or models, at least one per category. Each is either a pair of quotations (real or constructed, labelled as such) or a pair of block sets in the `models/blocks.py` format.
2. **Sealing.** The reviewer writes the expected verdict for each pair (taxonomy type, plus a verdict from `taxonomy.yaml`) into `answers.yaml`. The reviewer commits only its SHA-256 hash, `answers.sha256`, alongside the unlabelled pairs, in a new directory `research/milestone-4/blind_controls/`.
3. **Running.** Claude runs the pipeline on the pairs and commits verdicts and reasons **before** the answers are revealed. The commit order is checked with `git log`.
4. **Unsealing.** The reviewer commits `answers.yaml`, and the hash is checked.
5. **Scoring.** For each category, report agreement, disagreement, or "method cannot represent". A disagreement where the method's reasons are defensible is scored separately from a plain miss.

None of this is done yet. It needs the reviewer.

## 4. Standards (brief §11) applied to this milestone's main results

| Result | Logical validity | Mathematical validity | Accounting consistency | Institutional accuracy | Semantic fidelity | Causal validity | Empirical support | Predictive performance |
|---|---|---|---|---|---|---|---|---|
| Joint model: 7-block conflict | ✓ Lean | ✓ exact | ✓ | n/a: no institution modelled | partial: blocks paraphrase sources | ✓ for the structure; the direction of each block is assumed | not tested | not tested |
| Coexistence when s₃ is large enough | ✓ (Python, exact; not Lean) | ✓ | ✓ | n/a | partial | assumed | none | none |
| Transfer persistence differs (FTPL vs MMT_SFC) | ✓ | ✓ | ✓ | unclear: depends on the fiscal regime | partial | assumed | none yet | not tested: no forecast in the corpus is stated this way |
| F1/F2 passes (Wray) | n/a | ✓ | n/a | n/a | definition fixed before scoring | n/a | statement supported | ✓, but no comparative credit |
| F3-a fails (Wray) | n/a | ✓ | n/a | n/a | the author's definition | n/a | statement not supported | ✗ |
| F5 passes (Cochrane) | n/a | ✓ | n/a | n/a | grid | n/a | statement supported | ✓; beats SPF, ties random walk |
| Revised taxonomy and claims | checker | n/a | n/a | n/a | verbatim quotes; senses partly mine | n/a | n/a | n/a |

Each column is a separate question. No row passes all eight. That is the honest state of the project, not a defect of the table.
