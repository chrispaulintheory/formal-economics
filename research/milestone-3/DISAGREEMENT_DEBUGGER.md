# Disagreement debugger: prototype

**Question (brief §7).** When two explanations reach different conclusions, can a tool trace the difference back to the exact assumptions where they diverge?

**Answer: yes, for disagreements that can be written as blocks of equations.** The prototype found three things:

- **A conflict in a stylized hybrid closure.** It found the 7-block minimal conflicting set (`14` scalar equations in `13` unknowns) in `JOINT_PREDET` and proved that set unique (distinct from Lean's 2-period 7-equation scalar core; neither school accepts all conflicting blocks).
- **What a reconciliation costs.** It listed every single-block repair, though some repairs (such as dropping `WAGES_CONFLICT` alone) are algebraic rather than economically sensible.
- **Closure rules in the block library (revised).** The 112-model enumeration extracted exact closure rules over the 3-period library, though the earlier claim that Rule 2 discovered a general requirement for forward-looking households in FTPL has been retracted as a finite-horizon equation-counting artifact (`AUTOMATED_DISCOVERY_ROADMAP.md` §2).
- **Soundness fix (Milestone 3 revision).** `solver.eq_consistent()` and `solver.check()` now apply **Rabinowitsch denominator saturation** (`f * z - 1 = 0` for every distinct irreducible non-constant denominator factor `f`), preventing clearing denominators from admitting spurious zero-denominator roots (such as `[Eq(x/y, 2), Eq(x/y, 3)]`). As a bonus, eliminating degenerate `P1=0, P2=0` branches sped up exact solving of `MMT_SFC` by ~60× (`66.9 s → ~1 s`).

It is weak in three places:

- disagreements that live in words rather than equations (handled by the claim schema instead);
- evidence: it checks consistency, not support (control failures C6 and C7);
- comparing two complete models when the swaps in between do not close (§4.2).

## 1. Components

All code is in `debugger/`. It is about 400 lines of Python on sympy and networkx, with no new dependencies.

| Brief §7 technique | Implementation | Exact? |
|---|---|---|
| Satisfiability (SAT) checking | Gröbner basis over ℚ: a basis of {1} means no complex solution (`solver.eq_consistent`). Admissibility (positivity, inequalities) is checked by exact root isolation for zero-dimensional systems (`solver.check`). | Yes for the algebraic layer. Admissibility is exact for isolated solutions and sampled for continua (reported as `unsat_sampled`, never as `unsat`). |
| Countermodels | Admissible solutions are returned as explicit witnesses. Lean `fiscal_core_minimal` gives a rational countermodel for each deletion. | Yes |
| Minimal unsatisfiable subsets (MUS) | Complete enumeration by increasing size with superset pruning (`Debugger.mus`). Deletion filter for one MUS in n checks (`deletion_mus`, Chinneck's method). | Yes on the algebraic layer |
| Minimal correction sets (MCS) | Minimal hitting sets of the MUSes (`mcs_from_mus`), plus single-block repairs (`single_block_repairs`) | Yes |
| Dependency graph | Bipartite equation–variable incidence graph; maximum matching; Dulmage–Mendelsohn over- and under-determined parts (`structure`) | Exact structurally; a generic statement about parameters |
| Structural causal model | The matching *is* a causal ordering in Simon's sense: each equation "determines" the variable it is matched to. Different block sets give different orderings from shared equations. | Yes, given the blocks |
| Equivalence checking | Solution comparison across stated scenarios (control C4). Lean for general statements on small cores. | Scenario-wise only (a documented limitation) |
| Attribution of a changed conclusion | Shapley values over block swaps (`attribute`), with orders through non-closing models counted separately | Exact values; defined only where intermediates close |

**Two layers, kept apart.** The *algebraic* layer ("can the equations hold at all?") is certified. The *admissibility* layer ("with positive prices and output within capacity?") is exact for unique solutions but sampled otherwise. Every MUS reported as certified is algebraic.

**No SAT or SMT solver.** z3 was not installed (decision log #3). The problems are polynomial and small enough for exact algebra, which also gives certificates. z3 would be the right tool for larger admissibility questions.

## 2. Case 1: why the joint model with predetermined prices fails

```
python3 -I models/run_comparison.py joint      → models/results/joint.json
```

| Output | Result |
|---|---|
| Algebraic consistency | **No**: Gröbner basis {1} |
| MUS | {BUDGET, TERMINAL, FISCAL_ACTIVE_EARLY, FISCAL_ACTIVE_LATE, PEG, PRICES_CONFLICT, WAGES_CONFLICT} |
| Unique? | **Yes**. Every one of the 7 blocks is a single-block repair, so every MUS contains all of them. |
| MCS | 7 singletons, one per block |
| Structure | Full `JOINT_PREDET` has 20 equations in 19 unknowns; the 7-block MUS contains **14 equations in 13 unknowns** |
| Lean | `JointModel.fiscal_core_unsat` and `fiscal_core_minimal` prove a separate 2-period scalar core (**7 scalar equations in 6 unknowns**, 7 witnesses) |

**The repair menu, with economic labels.** These are the "points of divergence" the brief asks for.

| Repair | Who holds it |
|---|---|
| Prices jump on impact (drop the predetermined P₁) | Flexible-price FTPL |
| Later prices adjust (drop the predetermined P₂) | Sticky-price or long-debt FTPL (FTPL-29) |
| Future surplus passive (drop the late active rule) | Ricardian / mainstream; MMT's endogenous deficit |
| Central bank moves the rate (drop the peg) | Taylor-rule mainstream |
| Debt left after the horizon (drop the terminal condition) | Rejects transversality |
| Partial default (drop the budget) | Nobody in the corpus |
| Conflict does not set prices (drop the conflict blocks) | FTPL |

The Euler equation and the goods market are **not** in the conflict. Milestone 2's D4 ("flexible vs mark-up closure") had the right suspect but the wrong scope: the incompatibility needs *active fiscal policy at every date plus a peg plus the terminal condition*, not just the pricing closure.

## 3. Case 2: demand-responsive prices, before and after opening the horizon

| Model | Algebraic | Admissible | MUS | Notes |
|---|---|---|---|---|
| JOINT_DEMAND (output returns to Y*) | no | — | all 10 equation blocks; unique | 20 equations, 19 unknowns; the terminal-output condition is the extra equation |
| JOINT_DEMAND_OPEN, s₃ = 70 | yes, unique | **no**: Y₁ = 104.5 > 100 | admissibility-layer conflict: CAPACITY against the rest | |
| JOINT_DEMAND_OPEN, s₃ ≥ 80 | yes | **yes** | — | Coexistence region (sweep) |

**A parameter repair.** The debugger's repairs are usually *structural*: drop a block. Here the cheapest repair is *parametric*: raise expected surpluses. The sweep (`results/sweep.json`) found the boundary between 75 and 80. Reporting parameter repairs alongside block repairs is a planned extension.

## 4. Case 3: why do FTPL_FLEX and MMT_SFC disagree about a transfer?

**Conclusion compared.** The change in the date-1 price level after a transfer of 5.

- FTPL_FLEX: +0.058.
- MMT_SFC: +0.048, decaying afterwards.
- MMT_SFC with κ = 0: 0, with output absorbing the transfer.

**Swap units.** Each unit replaces part of FTPL_FLEX with the matching part of MMT_SFC:

| Unit | Replaces | With |
|---|---|---|
| fiscal | active rules + terminal condition | tax rule |
| consumption | Euler | stock-flow consumption |
| price/output | endowment | conflict + demand pricing + capacity |
| wages | fixed wages | conflict wages |

### 4.1 Result (`models/results/shapley.json`)

Of the 16 models on the swap lattice, **only 6 close** with a unique admissible equilibrium. The table gives ΔP₁ for those six. A blank cell means the model does not close.

| Units swapped in | ΔP₁ | Status |
|---|---|---|
| none (FTPL_FLEX) | +0.058 | unique |
| wages | +0.058 | unique |
| consumption + fiscal | **+0.200** | unique: flexible prices, fixed output, stock-flow demand. The whole demand impulse goes into prices |
| consumption + fiscal + wages | +0.200 | unique |
| consumption + fiscal + price/output | +0.048 | unique |
| all four (MMT_SFC) | +0.048 | unique |
| consumption alone; fiscal alone; and 8 others | — | inconsistent or not determinate (see §4.2) |

| Unit | Mean effect where defined | Orders defined (of 24) |
|---|---|---|
| consumption | — | **0** |
| fiscal | — | **0** |
| price/output | −0.152 | 8 |
| wages | 0.000 | 14 |

**Reading.** Consumption and fiscal policy can only be swapped *together*. Treated as one "closure unit", they *raise* the impact price effect, from +0.058 to +0.200. Under flexible prices, a stock-flow household sector with an endogenous deficit is more inflationary than FTPL, because nothing absorbs the demand. The price/output unit (conflict + demand pricing + capacity) then *lowers* it by 0.152, because output absorbs most of the impulse. Wages contribute nothing on impact.

So the two models' near-agreement on the impact price effect (+0.058 against +0.048) is **a coincidence of two large, opposite effects**, not a sign of a shared mechanism.

### 4.2 Finding: most intermediate models do not close

Ten of the 16 lattice models do not close. They are:

- **Inconsistent.** Example: `FTPL_FLEX` with 3-date `CONSFN` and `TERMINAL` still active gives 20 equations in 19 unknowns—a finite-horizon boundary double-counting artifact (retracted as an economic requirement; see `AUTOMATED_DISCOVERY_ROADMAP.md` §2 and `tests/test_m3_revisions.py`).
- **Indeterminate.** Example: the tax rule with Euler households and no terminal condition.

So the question "how much of the disagreement is due to the consumption function?" **has no answer that does not depend on the order of the swaps**. The two models are not neighbours in model space: every path between them passes through models that do not close.

This is a substantive result, not a software failure:

- The FTPL and MMT models are not two settings of a common model that differ in a few parameters.
- Their closures are *jointly* chosen: a fiscal rule, a household type and a price block that only work together.
- Attribution methods that assume smooth, closed interpolation between models, such as Shapley values over parameters, will mislead here.

Attribution should be reported for the defined orders only, with the count of undefined orders. `attribute` does that.

## 5. Case 4: the same equations, different causal orderings

BUDGET and GOODS appear in every model. The matching found by `structure` assigns them to different variables:

| Model | BUDGET equation at date 1 determines… | P₁ is determined by… |
|---|---|---|
| FTPL_FLEX | B₁ (given P₁) and, with TERMINAL and the active rules, the valuation pins P₁ | the valuation equation (fiscal) |
| MMT_SFC | s₁ via the tax rule; B₁ is the residual | conflict + demand pricing |
| MMT_CONFLICT | B₁; the passive s₃ absorbs the residual | conflict pricing |

This is the formal content of Milestone 2's D5, "the identity does not carry the causal direction; the closure does". It is now computed rather than asserted.

## 6. What the debugger cannot do yet

1. **Debug disagreements that are not equations.** Semantic (type 1), normative (type 13) and evidential (type 12) disagreements go through the claim schema and checker. The two layers connect only through the `blocks` and `lean` fields.
2. **Weigh evidence.** See controls C6 and C7. A consistent model is not a supported one.
3. **Scale.** Exact Gröbner bases took about 65 s for the 19-unknown stock-flow model. Larger models need numerical continuation (homotopy methods) or SMT, at the price of the certificates.
4. **Prove MUS minimality in Lean automatically.** The Lean core was written by hand. Generating the witnesses for Lean automatically from the Python results is a direct next step: the witnesses are rationals.
5. **Admissibility MUS for continua** is sampled, not proved.
