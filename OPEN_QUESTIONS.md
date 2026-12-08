# Open questions

Unresolved questions, grouped by type. Each one names the design decision it affects, where there is one. Adding an answer means changing `DESIGN_DECISIONS.md`, and possibly the Lean file, in the same commit.

## Conceptual

1. **Is consolidation a fact or a modelling convention?** The file treats it as a convention (DD-1) and proves that the answer changes with it. Is there a principled criterion for choosing the boundary, e.g. "who bears the losses" or "who controls the account"? Or is the honest output always a table over conventions?
2. **How should a choice-default be told apart from a `legalBar`?** A legislature that refuses to raise its own debt limit is making a choice, but the Treasury faces a legal bar. Should the causes be indexed by entity (legalBar for the Treasury, choice for Congress)? (DD-4)
3. **What does "insolvency" mean here?** The file reads it narrowly as "asset-shortage default is admissible". The standard economic meaning (debt exceeds the present value of feasible surpluses) is a different concept. Should both be named siblings, e.g. `Insolvency.assetShortage` and `Insolvency.presentValue`, following the labelling rule? (DD-4)
4. **Should the attribution rule be kept?** The rule that counts a law-caused cash shortage as `legalBar` reproduces the handoff's table but differs from the handoff's literal definition of (b). Which convention best separates verbal from substantive disputes? (DD-4)
5. **Debt as one stock vs. a set of obligations.** MathEconLib #442 models debt as a single accumulating stock `B(t+1) = R·B(t) − S(t)`. We model individual obligations with their own settlement assets. Is there a bridge (summing obligations by settlement asset) that lets results from both be combined without losing the denomination/settlement distinction? (DD-12)
6. **Unconsolidated vs. consolidated government in other formalizations.** #442, #539 and #540 have one unconsolidated fiscal agent and no central bank. Cochrane's FTPL formalization has both conventions. Should our `boundary` be the shared vocabulary for that choice? (DD-1, DD-12)

## Institutional

7. **How should a contingent central-bank backstop be represented?** The Italy case uses a Boolean premise (`backstop`). ECB TPI and OMT are conditional on fiscal compliance and on ECB judgment. Should the premise carry its conditions as data (eligibility criteria, dates)? (DD-10)
8. **How should the 2022 gilt crisis be represented?** The UK issues its own currency, so in this model `assetShortage` is not admissible. The crisis was a market and pension-fund (LDI) event, followed by BoE intervention. The handoff suggests modelling it as a `SettlementEffects` event, not insolvency. That needs a vocabulary for market stress, which the file does not have.
9. **Platinum coin.** Does 31 U.S.C. §5112(k) give the Treasury operational capacity? If so, the Treasury-alone case changes. (DD-5)
10. **Rollover vs. net issuance.** Paying maturing debt by issuing new debt does not raise debt subject to the US limit. The US cases treat the obligation amount as net new issuance. Is a separate refinancing route needed? (DD-2, DD-8)
11. **Other legal constraints.** Appropriations law, the Fed's mandate, Utah's balanced-budget requirement and the EU fiscal framework are all T3 rules not modelled here. Which ones matter for the 20 test arguments?
12. **Japan and the UK.** Both are in the handoff's table but not yet encoded. Are they different enough from the US case to be worth encoding?

## Mathematical and technical

13. **Bool vs. Prop.** The core-Lean file uses `Bool` fields for decidability. A Mathlib port would use `Prop` with `Decidable` instances. Does anything change in the statements? (DD-9, DD-11)
14. **Amounts.** Natural numbers cannot represent net positions or interest. Which results would need `ℚ` or `ℝ`? (DD-9)
15. **Lean version.** The file is checked on Lean 4.34.1. MathEconLib uses 4.36.0, which is not yet installed because the internal disk is full. Re-check on 4.36.0 before any contribution. (DD-11)
16. **Bridge to the FTPL formalization.** Can we state and prove, on one shared case, how our classification relates to `RealDebt.foreign_default_required` and `CentralBankIndependence.independence_default_vs_inflation` in LeanEconomics? This would be a direct cross-school check. (DD-12)

## Empirical (for the tribunal, not the formal layer)

17. **Do debt-limit episodes raise borrowing costs, and by how much?** (GAO says they do. How large and how persistent is the effect?)
18. **When does nominal self-settlement produce inflation?** This is the main real constraint both sides name, and it is outside the formal layer. (DD-7)
19. **Does reserve availability constrain bank lending?** This is the empirical residue of the "bank lending creates money" example in the handoff.
20. **How credible are contingent backstops?** For example, would the ECB activate TPI for a given country at a given spread?

## Project and governance

21. **Is MathEconLib the right home?** A monetary-settlement layer would count as a new foundational layer there, so it needs a design issue. The content is mostly institutional definitions with short proofs, which may not fit a library of mathematical economics. Alternatives are a companion package that depends on MathEconLib, or contributing only the parts that pass its design principles. See `research/MATHECONLIB_NOTES.md` §4.
22. **Should we coordinate with LeanEconomics?** Its FTPL work overlaps with ours and comes from a different school. Engaging with it early would strengthen the neutrality claim.
