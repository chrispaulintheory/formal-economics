# Known Milestone 1 defects (recorded, not fixed)

**Status:** Recorded 8 Dec 2026 under Chris's Milestone 2 constraint ("Record the known Milestone 1 defects for future resolution"). **Nothing in Milestone 1 has been changed.** `lean/FormalEconomics/MonetaryObligations.lean` is untouched, and `lake build` still succeeds (6 jobs).

**Source:** Astra's [MILESTONE_1_INDEPENDENT_REVIEW.md](../reviews/milestone-1/MILESTONE_1_INDEPENDENT_REVIEW.md) and [THEOREM_AUDIT.md](../reviews/milestone-1/THEOREM_AUDIT.md). Each entry gives the finding in my own words, a pointer to the review, and whether I verified it during Milestone 2. Fixing any of these needs Chris's approval, because they touch foundational definitions.

| # | Severity (Astra) | Finding, in brief | Affects | Verified in M2? | Proposed route (for later) |
|---|---|---|---|---|---|
| 1 | Critical | No settlement witness. `HasCapacity`, `HasAuthority` and `CanSelfSettle` are coverage flags. They do not show that a funded, permitted action happens by the deadline, and the "choice" label can fire without either prerequisite being established. | Interpretation of `possibleCauses`, `DefaultCause.choice` | Not re-run. Astra's probe file is quoted in the review. | Rename the flags as coverage tests. Add a feasibility witness (this is the deferred Treasury-payment milestone). |
| 2 | High | Consolidation is being asked to confer power. `usConsolidated` is given both flags before `boundary` selects it. | `consolidation_changes_conclusion`, `consolidation_convention_matters` | No | Separate the accounting perimeter from legal authority (open question 1) |
| 3 | High | `SurplusRequired R o = !HasAuthority R o` for all R and o. The surplus label reduces to a permission bit. | (d) theorems | Not re-run. Astra's probe includes a proof. | Rename it or add a financing identity. Note the contrast with Kirkby's surplus, a dated real flow. |
| 4 | High | Default labels mix scope, cause and willingness. Several labels can hold at once, and there is no payment event. | `DefaultCause`, `admissible` | No | Separate observations of balances, disabled actions and decisions |
| 5 | High | The amount has no contractual conversion. Denomination and settlement asset share a natural number with no price or fixing. | `convertsTo`, gold and peso cases | No | Split unit of account from instrument. Add a delivery quantity. |
| 6 | High | Some case fixtures load institutional conclusions into their inputs (US headroom, gold permission, ECB switch). | Case theorems (14) | No | Reclassify as fictional variations until sourced |
| 7 | Medium | Dates are labels only. Quantifier order differs from some prose. A zero amount is admitted. | `Regime.date`, `selfSettlement_depends_on_date`, scope prose | No | Align prose to quantifiers. Validate inputs. |
| 8 | Medium | The charter's single certainty ladder conflates kinds of validation. | `PROJECT_CHARTER.md` | **Addressed in M2 practice, not in the charter.** The claim schema separates premise *role* from epistemic *status* (ECONOMIC_CLAIM_SCHEMA.md §1). | Propose a charter amendment for Chris's decision |
| 9 | Low | Numerical precision: 770 rounds a 776.921 bn headroom figure. A 775 example would flip. | US fixtures | No | Use the official figure with its date |

**Also recorded:** ARG-000 in `ARGUMENT_TEST_SET.md` maps "inability to *obtain*" to a test of inability to *create*. Astra notes this is a translation error. It is a direct precedent for the type 1 problems studied in Milestone 2. The charter's checklist items that remain open (20 sourced arguments, external review, upstream discussion) are unchanged.
