# Automated economic discovery: roadmap and a small demonstration

**Question (brief §9).** Could the FormalGen idea work for economics? FormalGen composes mechanisms automatically and verifies them formally (Marom & Buehler, arXiv 2611.41809, as cited in `FORMAL_ECONOMICS_HANDOFF.md`). Which existing tools would we build on, and what is the most promising path?

**Short answer.** The front half of Chris's 12-step process already works at small scale in this repository: define mechanisms, check consistency, generate combinations, reject inconsistent ones, simulate the survivors.

The demonstration below enumerated **112 models** from the block library and classified each one exactly. It then **induced 18 exact rules** saying which combinations of assumptions close, which over-determine and which leave the model indeterminate. **Revision note (after independent review):** The originally claimed "new discovery" from Rule 2 (`fiscal=active_all AND households=sfc => overdetermined`) is **retracted**. Independent auditing showed it is a finite-horizon equation-counting artifact (`20` equations in `19` unknowns because `CONSFN` contributes 3 equations while `EULER` contributes 2, and `TERMINAL` adds a 4th household/boundary condition; non-active `tax_rule_terminal + sfc` triggers the exact same Rule 5). Fifty-two of the 56 overdetermined models simply have 20 or 21 equations in 19 unknowns (§2).

The back half is the bottleneck: estimation, held-out evaluation, prospective testing. The reason is not software. Economics offers few independent episodes, the decisive variables cannot be observed, and every test is conditional on policy regimes.

## 1. The 12 steps, with status in this repository

| # | Step (Chris's brief §9) | Status | Where | What blocks scaling |
|---|---|---|---|---|
| 1 | Define candidate mechanisms | **sample** (5 mechanisms, 18 blocks) | `mechanisms/library.yaml`, `models/blocks.py` | Extraction from texts is manual; every block needs a source quote |
| 2 | Specify assumptions and interfaces | **done for the sample** | schema in MECHANISM_LIBRARY_DESIGN | Units not yet checked by machine |
| 3 | Verify mathematical and accounting consistency | **done** (exact Gröbner; Lean for cores) | `debugger/`, `lean/.../JointModel.lean` | Gröbner cost grows doubly exponentially in the worst case; Lean proofs are written by hand |
| 4 | Generate candidate combinations | **done** (slot enumeration) | `discovery/enumerate_closures.py` | Combinatorial growth; needs typed interfaces to prune before solving |
| 5 | Reject structurally inconsistent combinations | **done** (structure + algebra) | same | Generic versus knife-edge: the structural test is exact only generically |
| 6 | Simulate survivors | **done** for 7 hand-picked models | `models/run_comparison.py` | Exact solver too slow beyond about 25 unknowns; would need numerical SFC or DSGE tools |
| 7 | Estimate parameters on training data | **not started** | — | Latent variables (expected surpluses, capacity, targets) |
| 8 | Evaluate on held-out data | **not started** for models; done for statements (forecast F-grid) | `forecast/` | One episode; vintages matter |
| 9 | Compare with statistical benchmarks | **done for statements** (random walk, SPF) | `forecast/score.py` | Needs models that output forecasts |
| 10 | Prospective predictions | **not started** | — | Needs time: register now, score in 2027–28 |
| 11 | Causal validity apart from prediction | **partial** (structural causal ordering, MUS) | `debugger/` | Regime identification (E5) |
| 12 | Retain, revise or reject | **manual** | resolution register, mechanism evidence fields | Needs steps 7 to 10 |

## 2. Demonstration: exact classification of the model space

`python3 -I discovery/enumerate_closures.py` (about 200 s) writes `discovery/closures.json` and `discovery/rules.json`.

**The model space.** Every model is BUDGET + GOODS plus one choice in each of five slots:

| Slot | Options |
|---|---|
| fiscal | active at all dates; active early, passive late; tax rule; tax rule plus terminal |
| monetary | peg; Taylor-type rule |
| households | Euler; stock-flow consumption |
| prices | flexible with endowment; sticky Phillips; conflict, predetermined; conflict plus demand |
| horizon | open; output returns to capacity |

That gives 128 combinations, minus 16 that duplicate a constraint, so **112 models**.

**Classes.** These are exact on the algebraic layer: a Gröbner basis decides consistency and a Dulmage–Mendelsohn matching decides determinacy.

| Class | Count |
|---|---|
| over-determined (no solution) | 56 |
| determinate | 40 |
| under-determined (free unknowns) | 16 |

**Induced rules.** These are conjunctions of slot choices that imply a class across every model in the space, with support of at least 2, keeping only the shortest. Selected:

| Rule | Class | Support |
|---|---|---|
| fiscal = active at all dates AND prices = conflict, predetermined | over-determined | 8 |
| fiscal = active at all dates AND horizon = output returns | over-determined | 12 |
| **fiscal = active at all dates AND households = stock-flow** | **over-determined** | 14 |
| fiscal = active at all dates AND households = Euler AND prices = flexible | determinate | 2 |
| fiscal = passive late AND horizon = open AND households = Euler | under-determined | 8 |
| fiscal = passive late AND horizon = open AND households = stock-flow | determinate | 8 |

**The first rule is the stylized `JOINT_PREDET` conflict** (DYNAMIC_MODEL_COMPARISON §4.1). The enumeration rediscovered it with no guidance.

**RETRACTED — Rule 2 (`fiscal=active_all AND households=sfc`) is a finite-horizon equation-counting artifact, NOT an economic requirement of FTPL.**

In `models/blocks.py`, every model has **19 unknowns** (`P1..3, Y1..3, C1..3, W1..3, s1..3, B1..2, Q1..2`). Counting scalar equations across the 112 enumerated models shows:

| Total Equations | Classification | Model Count |
|---:|---|---:|
| 18 | `underdetermined` | 16 (100%) |
| 19 | `determinate` | 40 (100%) |
| 19 | `overdetermined` | 4 (`active_all + conflict_predet` and `tax_rule_terminal + flex_endowment`) |
| **20** | `overdetermined` | **40** |
| **21** | `overdetermined` | **12** |

Fifty-two of the 56 "overdetermined" models simply have 20 or 21 equations in 19 unknowns:
- `EULER` supplies $T - 1 = 2$ intertemporal conditions, so `EULER` + `TERMINAL` ($B_3 = 0$) supply $2 + 1 = 3$ household/boundary conditions.
- `CONSFN` supplies $T = 3$ consumption equations ($t=1,2,3$), leaving $B_3$ endogenous. Adding `TERMINAL` ($B_3 = 0$) imposes a 4th condition and double-counts the terminal period.
- **Confirmatory smoking gun:** Rule 5 (`IF fiscal=tax_rule_terminal AND households=sfc THEN overdetermined`, $n=14$) triggers the exact same overdetermination even though `tax_rule_terminal` is **not active fiscal policy**.
- **Three machine-verified counterexamples** (`tests/test_m3_revisions.py`, incorporating Gemini's audit) prove that active FTPL closes uniquely with:
  1. Backward-looking SFC households with consistent terminal wealth liquidation (`CONSFN_T12` at $t=1,2$ + `TERMINAL`, 19 eqs in 19 unknowns);
  2. Full 3-period `CONSFN` + active surpluses WITHOUT artificial $B_3 = 0$ (Patinkin real-balance FTPL, 19 eqs in 19 unknowns);
  3. 50% hand-to-mouth TANK households + 50% bond-pricing intermediaries (distinguishing forward-looking asset valuation from forward-looking household consumption).

Lesson carried into Milestone 4: **never interpret equation-counting mismatches in a finite-horizon block library as discoveries about the real economy**, and enforce typed boundary interfaces so double-counting cannot occur by construction.

**The under-determined class** is a passive late surplus with Euler households and an open horizon, under either monetary rule. That leaves one free unknown. With flexible prices and an endowment, the free unknown is the price level itself: the textbook price-level indeterminacy under passive fiscal policy (Sargent–Wallace; Leeper; cited from general knowledge). The enumeration found it without guidance. The finite-horizon Taylor-type rule does not remove the indeterminacy here; that is a limit of the three-period set-up, not a general result.

**What this is not.** It is not data-driven discovery. The rules are exact consequences of the blocks. This is the FormalGen-style half: composition and verification. The data-driven half would need steps 7 to 10.

## 3. Existing tools, and where each would fit

All of the following are cited from general knowledge and were not re-read for this milestone. Versions and current status should be checked before adoption.

| Area | Tool or literature | Fit | Step |
|---|---|---|---|
| Symbolic regression | PySR (Cranmer 2023); AI Feynman (Udrescu & Tegmark 2020) | Discover functional forms of single blocks, such as the price response κ(·), from data. Risk: too few macro observations | 7 |
| Sparse equation discovery | SINDy (Brunton, Proctor & Kutz 2016) | Identify dynamics from a candidate-term library. Our block library *is* a candidate library | 6–7 |
| Causal discovery | PC/FCI algorithms (Spirtes, Glymour & Scheines); causal-learn (Python) | Test edges of mechanism graphs on micro or sector data. Equilibrium simultaneity violates acyclicity (review §4 remark) | 11 |
| Stock-flow consistent modelling | Godley & Lavoie (2007); Minsky (software); sfcr (R) | Transaction-flow matrix checks; larger SFC models than our exact solver can handle | 3, 6 |
| Compositional modelling | AlgebraicJulia / StockFlow.jl (category-theoretic composition) | Typed interfaces between blocks; composition by pushouts. Closest to FormalGen's category-theory layer | 2, 4 |
| Model comparison | Macroeconomic Model Data Base (Wieland et al. 2012) | Same-shock comparisons across many published models | 6, 9 |
| Formal verification | Lean 4 (used here); Mathlib for real analysis (not installed, by decision) | Certify consistency and minimality results; scaling needs automation (grind, polyrith-style tactics) | 3, 5 |
| SAT/SMT | z3 (not installed, by decision) | Nonlinear real arithmetic for admissibility; faster MUS extraction | 3, 5 |
| Forecast evaluation | Real-time data (Croushore & Stark 2001); Diebold–Mariano tests | Steps 8–9, once models produce forecasts | 8–9 |

## 4. Most promising path (recommendation)

1. **Type the interfaces first** (AlgebraicJulia-style). Every block declares the variables it determines and the ones it takes as given. This turns the structural test into a type check *before* any algebra, which removes most of the 56 over-determined models without solving anything.
2. **Grow the library from texts with provenance.** Each new block requires a verbatim quote (the existing `locate_corpus.py` discipline). Priority additions: long debt, a Job Guarantee buffer, New Keynesian pricing, mixed household types (which tests the new rule above), interest-income stimulus.
3. **Hand admissible survivors to a numerical SFC/DSGE toolkit** for simulation and estimation. Keep exact algebra for the consistency verdicts only.
4. **Register prospective forecasts now.** Each surviving model should output dated, scored predictions under the same pre-registration protocol, so that steps 8 to 10 have data by 2027–28.
5. **Keep causal validity separate** (step 11). Use institutional coding for regimes and design-based micro evidence for single blocks, and never treat out-of-sample fit as causal confirmation.

## 5. What would make automated discovery fail in economics

- **Latent decisive variables.** Both schools' key quantities are unobserved, so data-driven search will fit residuals (Lean `residual_*_always_fits`).
- **Regime dependence.** The same equations, under different policy rules, produce different causal orderings, and the rules change over time.
- **Few independent episodes.** Held-out evaluation is weak, and any search over many models will overfit them.
- **Equilibrium simultaneity.** Standard causal discovery assumes acyclic graphs that equilibrium models violate.

None of these is a software problem. They set the ceiling on what automation can achieve, which is why the roadmap stresses consistency and falsifiability over fitting.
