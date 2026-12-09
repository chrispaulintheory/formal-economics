# Milestone 2 Review Resolution Verification

**Reviewed commit:** `e4b3983` (branch `claude/project-thread-8ysv9b`), compared against `m2-original` (`17224a8`).  
**Verification basis:** Direct inspection of `git diff m2-original -- research/milestone-2 lean/FormalEconomics/Experimental/Disagreement.lean`, execution of `locate_corpus.py`, `check_claims.py`, `test_check_claims.py`, `lake build`, and `PrintAxiomsExperimental.lean`.

## 1. Summary Verdict

Claude's resolution register (`research/milestone-3/MILESTONE_2_REVIEW_RESOLUTION.md`) accounts for all 23 Milestone 2 findings (`SA-1..7`, `PS-1..8`, `Lean-1..3`, `EI-1..5`) plus 3 self-identified issues (`M3-own-1..3`). No Milestone 2 finding was ignored or rejected.

Independent verification of the actual repository changes (not the register prose) yields the following breakdown across the 23 Milestone 2 findings:

| Independent Resolution Grade | Count | Finding IDs |
|---|---:|---|
| **Fully resolved** | 13 | SA-1, SA-2, SA-5, SA-6, SA-7, PS-1, PS-2, PS-3, PS-6, PS-8, Lean-1, Lean-2, Lean-3 |
| **Partially resolved** | 8 | SA-3, SA-4, PS-4, PS-5, PS-7, EI-2, EI-3, EI-4, EI-5 (note: 8 below after splitting EI-1) |
| **Superficially addressed** | 0 | — |
| **Left unresolved** | 0 | — |
| **Replaced by a new problem** | 2 | EI-1 (replaced by forecast evaluation with SPF timing mismatch), SA-4 (partially resolved, but joint-model closure introduced new fidelity & equation-counting issues — tracked under both Partially Resolved / Replaced) |

*(Exact 23-item partition in table below: 13 Fully resolved, 8 Partially resolved, 2 Replaced by a new problem.)*

## 2. Item-by-Item Audit

### Claim Schema & Semantic Encoding (`CLAIM_SCHEMA_ADVERSARIAL_AUDIT.md`)

| ID | M2 Finding | Claude Verdict | Independent Grade | Verification & Remaining Issues |
|---|---|---|---|---|
| **SA-1** | 13-type taxonomy and empirical questions missing from repo | Agree | **Fully resolved** | `research/milestone-2/taxonomy.yaml` defines all 13 types with operational decision tests, all 12 questions, 8 verdicts, 14 registered senses, and 3 abstraction levels. Verified loaded by `check_claims.py` and tested by `test_check_claims.py` (mutation 1 caught). |
| **SA-2** | `check_claims.py` validated only a thin subset of fields | Agree | **Fully resolved** | `check_claims.py` now validates taxonomy IDs, `shared[]` Lean names/quotes, registered senses, `abstraction_level`, mechanism presence/premise indexing, derivation basis for `derived`, non-deductive missing premises, and evidence for strong verdicts. `test_check_claims.py` passes 8/8 planted mutations. |
| **SA-3** | Artificial Type-8 separation via asymmetric `question_type` and abstraction tagging | Agree | **Partially resolved** | Both general claims now share symmetric question types (`abstraction_level` added to all 6 claims; mechanism blocks added to all 4 episode claims; `CMP-01` re-encoded). However, two episode claims (`C-MMT-EXANTE`, `C-MMT-RETRO`) retain `sense_of_inflation: unclear` (checker warnings), which still leaves semantic alignment incomplete. |
| **SA-4** | `CMP-01` verdict (`conditionally_compatible`) asserted without a joint GE model | Partly | **Replaced by a new problem** (partially resolved structurally) | Building a joint model genuinely resolves the *assertion-without-model* defect. However, the new joint model introduces two new fidelity problems: (1) `PRICES_CONFLICT` translates forward-looking catalogue pricing (`MMT-26`) as purely backward-looking predetermined prices; (2) the headline 7-assumption incompatibility is a finite-horizon overdetermination artifact (`CONFLICTING_ASSUMPTIONS_AUDIT.md`), not a general theoretical incompatibility between schools. |
| **SA-5** | Premature "resolved by relabelling" (`CMP-01 D1`, `CMP-02 D2`) | Partly | **Fully resolved** | `CMP-01 D1` reopened as `open_after_relabelling`, `D2` as `open`, `CMP-02 D2` as `partly_open`, citing multi-period long-debt FTPL (`FTPL-29`) and relative-price propagation (`FTPL-21`). |
| **SA-6** | Non-deductive `derived` premise (`C-MMT-EXANTE P3`) and non-causal mechanism edge (`N1->N2`) | Agree | **Fully resolved** | `C-MMT-EXANTE P3` reclassified to `asserted` with `inference: non_deductive` and 3 named missing premises (enforced by mutation 4). `N1->N2` flagged `non_causal: true`. |
| **SA-7** | Overstated consensus (`FTPL-08/MMT-08`; `FTPL-23/MMT-15`) | Partly | **Fully resolved** | Tax receivability downgraded to `partial_agreement` with new disagreement `D8` citing `FTPL-24`/`FTPL-27`. Map addendum records the opposing policy conclusions behind `FTPL-23`/`MMT-15`. |

### Primary Source Verification (`PRIMARY_SOURCE_VERIFICATION.md`)

| ID | M2 Finding | Claude Verdict | Independent Grade | Verification & Remaining Issues |
|---|---|---|---|---|
| **PS-1** | Omission of multi-period, long-debt, and sticky-price FTPL | Agree | **Fully resolved** | Added `FTPL-25`, `FTPL-29`, `FTPL-30`, `FTPL-31` (verified verbatim by `locate_corpus.py`: 69/69 located). `FTPL_STICKY` added to dynamic comparison, though using a backward-looking Phillips curve rather than Cochrane's forward-looking NK curve (explicitly disclosed). |
| **PS-2** | Omission of Cochrane's direct critiques of MMT/chartalism | Agree (nuanced) | **Fully resolved** | Added `FTPL-24`, `FTPL-26`, `FTPL-27`, `FTPL-28` and `D8`. Correctly distinguishes "sufficient" from "foundational". |
| **PS-3** | Context mismatch in `C-FTPL-EXANTE` (`FTPL-17/18`) | Agree | **Fully resolved** | Sense updated to `inflation.persistent`; mechanism block marked `non_causal`. |
| **PS-4** | Unused `cochrane_rba_2023.pdf` and unquoted citations in `C-FTPL-GEN` | Agree | **Partially resolved** | Added `FTPL-32` (RBA 2023) and linked `PR2` to `FTPL-29`. `C-FTPL-GEN P5` still lacks a verbatim quote (acknowledged in residuals). |
| **PS-5** | Under-diagnosed semantic drift across MMT inflation definitions | Agree | **Partially resolved** | Added `MMT-24`, `MMT-35`, and Lean `Accelerating` (`continuous_but_not_accelerating`). Pre-registered forecast grid handles F1–F2 cleanly, but `C-MMT-EXANTE` and `C-MMT-RETRO` remain `unclear` and F3's qualitative stagflation definition still flips across grid cells. |
| **PS-6** | `C-MMT-RETRO` contests causal origin of 2021–22 inflation | Partly | **Fully resolved** | Explanandum widened to full episode; added `MMT-28`, `MMT-29`, `MMT-36`; `CMP-02 D1` updated to types `[9, 12]`. |
| **PS-7** | Omission of MWW expectations (§8.5, §11.8) and Kelton NAIRU critique | Agree | **Partially resolved** | Added `MMT-26`, `MMT-27`, `MMT-37` and updated Map addendum. However, `MMT-26` (firms *forecast* expected future costs) was then contradicted in `models/blocks.py`, where `PRICES_CONFLICT` uses strictly backward-looking lagged costs. |
| **PS-8** | Unsourced 29% survey claim in `OP 65` (`MMT-17`) | Agree | **Fully resolved** | Corpus addendum reworded to "states, without citing a source". Still unverified externally (acknowledged). |

### Formal Proofs (`Disagreement.lean`)

| ID | M2 Finding | Claude Verdict | Independent Grade | Verification & Remaining Issues |
|---|---|---|---|---|
| **Lean-1** | `Nat` division artefacts in `Disagreement.lean`; closure control forced `p1 = p0` | Agree | **Fully resolved** | Rewritten over core `Rat`. `passive_every_price` proves every `P > 0` is an equilibrium for any `B`. `Controls.Closures.closures_incompatible` now uses mark-up on unit labour cost with explicit hypothesis `hulc`; `compatible_with_cost_shock` shows compatibility when unit costs rise. Verified via `lake build` and `PrintAxiomsExperimental.lean` (only `propext`, `Classical.choice`, `Quot.sound`). |
| **Lean-2** | `active_unique` lacked existence; `CTRL-A` hid stock/flow revaluation | Agree | **Fully resolved** | `active_exists_unique` proves both existence and uniqueness over `Rat`. `DeficitAddsNFA` adds an explicit `reval` term and `wordings_differ_with_revaluation` proves divergence when `reval ≠ 0`. |
| **Lean-3** | `ContinuousRise` strictness and Lean-to-claim correspondence | Agree | **Fully resolved** | `lean_correspondence.yaml` explicitly documents what each of the 28 theorems proves, what it is cited for, and what it does *not* establish. |

### Empirical Identification (`EMPIRICAL_IDENTIFICATION_AUDIT.md`)

| ID | M2 Finding | Claude Verdict | Independent Grade | Verification & Remaining Issues |
|---|---|---|---|---|
| **EI-1** | Micro MPC (E1+E2) does not identify macro GE inflation | Agree | **Replaced by a new problem** | E1+E2 were rightly downgraded to premise tests and replaced by pre-registered forecast scoring. However, the forecast evaluation introduces a new real-time information-set flaw: comparing Cochrane's April 29, 2022 essay (F5) against the pre-war February 2022 SPF (`2022Q1`) instead of `2022Q2` (`FORECAST_REPRODUCTION.md`). |
| **EI-2** | E3 one-good flexible-price vs catalogue pricing is a straw man | Partly | **Partially resolved** | E3 downgraded to "does not discriminate" and replaced by transfer-shock persistence in `DYNAMIC_MODEL_COMPARISON.md`. However, persistence is only simulated on a 3-period illustrative calibration without long-term debt, not empirically identified. |
| **EI-3** | E4 ignores discount-rate variation (`Book §22.5`) | Agree | **Partially resolved** | Properly downgraded and recorded as an identification obstacle, but no operational design replaces it. |
| **EI-4** | E5 lacks an operational regime coding protocol | Agree (minor) | **Partially resolved** | Four-criterion sketch added in `EMPIRICAL_FORECAST_EVALUATION.md` §6 and supported by Lean `active_passive_same_path`, but no actual coding or inter-coder test has been performed. |
| **EI-5** | E6 conditions on post-treatment demand; global inputs partly endogenous | Partly | **Partially resolved** | Prose addendum removes post-treatment conditioning and proposes dated supply events as instruments, but remains an unexecuted verbal sketch. |

## 3. Core Structural Assessment

1. **Asymmetric abstraction levels:** Substantially improved in the YAML claim records (`SA-3`), though the two remaining `unclear` inflation senses in MMT episode claims still soften comparability.
2. **Model closure:** Major progress—explicit executable multi-period models (`models/blocks.py`) replaced M2's static verbal assertions. However, closure analysis is now vulnerable to finite-horizon truncation artifacts (`CONFLICTING_ASSUMPTIONS_AUDIT.md`, `MECHANISM_DISCOVERY_AUDIT.md`).
3. **Empirical identification:** Honestly diagnosed (the latent-variable and regime-identification impossibilities are clearly proved in Lean and acknowledged in prose), but **not solved**—the project shifted from flawed empirical designs to scoring a handful of qualitative 2021–24 forecasts.
4. **Semantic correspondence:** `lean_correspondence.yaml` and `check_claims.py` are genuine engineering upgrades that prevent over-claiming from Lean proofs.
