# Mechanism library: design

**Question (brief §5).** Design a library of economic mechanisms, each recorded with the same fields, so that competing theories become *combinations* of shared parts. The library must tell a mechanism apart from an identity, an equilibrium condition, a statistical relationship or a narrative. It must also say which mechanisms can be tested on their own.

**What exists now.**
- `mechanisms/library.yaml` holds 9 entries: 5 mechanisms, plus one each of identity, equilibrium condition, statistical relationship and narrative.
- `mechanisms/check_library.py` validates the entries.
- Every mechanism is linked to executable blocks in `models/blocks.py`. The debugger can therefore assemble any combination and check it (`DISAGREEMENT_DEBUGGER.md`).

## 1. Schema

A `kind: mechanism` entry must have every field below. The validator enforces this.

| Field | Meaning | Example (M-CONFLICT) |
|---|---|---|
| actors | Who decides | workers, firms |
| inputs, outputs | Variables taken in and produced | targets, last period's wage share → W, P |
| state | Variables carried between periods | W, P |
| units | Unit of every variable | ω ratio, W in USD/hour |
| horizon | Time over which it operates | quarters to years |
| prerequisites | Institutions it needs | wage bargaining, mark-up pricing |
| accounting_constraints | Layer-A relations it must respect | wage share + profit share = 1 |
| behavioural_assumptions | The decision rules: the part that can be false | W rises when ω < ω_w |
| causal_relationships | Directed claims, each with what licenses the direction | ω_w − ω_f > 0 → π > 0 |
| parameters | Values to estimate or calibrate | θ_w, θ_f, ω_w, ω_f |
| scope | Where it is claimed to hold | no full indexation |
| observable_implications | What it predicts in layer-O terms | π* formula; stagflation after an ω_w shock |
| falsifiers | Observations that would count against it | inflation with a stable wage share and stable margins |
| independently_testable | `true`, `partly` or `false`: can a falsifier be checked without inferring a latent variable through the mechanism itself? | partly |
| supporting / contradicting evidence | Each item cited, with its strength stated | F3 primary cell failed |
| blocks | Executable counterparts | WAGES_CONFLICT, PRICES_CONFLICT |
| sources | Corpus quote ids | MMT-04, MMT-06, MMT-26 |

## 2. Five kinds, and why the distinction matters

| Kind | Defining test | Carries behaviour? | Can be "false"? | Example |
|---|---|---|---|---|
| **mechanism** | Has actors with decision rules and a direction licensed by those rules | yes | yes, empirically | M-CONFLICT |
| **identity** | Holds for any values, by the definition of its terms | no | only by mis-measurement | I-GOV-BUDGET |
| **equilibrium condition** | Identity plus a boundary condition. Says which states are consistent, not how they are reached | no | yes, if the boundary condition fails | E-VALUATION |
| **statistical relationship** | An estimated regularity with no decision rule attached | no | it can fail to replicate | S-PHILLIPS |
| **narrative** | Names a cause in words; maps to a mechanism only after extra assumptions | implicitly | not testable until mapped | N-HELICOPTER |

**The distinction does real work.** Milestone 2 read the valuation equation as FTPL's mechanism. The library separates it into three parts:

- E-VALUATION, an equilibrium condition;
- I-GOV-BUDGET, an identity;
- M-FISCAL-VALUATION, the mechanism, which adds the *active rule*.

The minimal conflict found in the joint model sits exactly on that extra rule. It is in neither the identity nor the equilibrium condition alone.

## 3. Which mechanisms can be tested on their own?

| Mechanism | Independently testable | Why |
|---|---|---|
| M-SFC-WEALTH | yes | Propensities to consume out of income and wealth are estimable. Caveat: micro responses are not the macro outcome (review EI-1). |
| M-RICARDIAN | yes | Predicts *no* aggregate spending response. The 2021 data and both schools' own accounts reject it. |
| M-CONFLICT | partly | The wage share is observable. The targets ω_w and ω_f are latent. |
| M-DEMAND-CAPACITY | partly | κ is estimable; Y* is latent (a model estimate). |
| M-FISCAL-VALUATION | **no** | Expected PV of surpluses and the discount factor are both latent. Inferring them from P fits by construction (Lean `residual_backing_always_fits`). |

**The asymmetry is the main result of this section.** The mechanism at the centre of FTPL cannot be tested apart from the rest of the model. The MMT mechanisms can be tested in part. That does not make MMT right. It means the two theories are exposed to evidence to different degrees, which a fair evaluation has to report rather than penalise.

## 4. Composition rules

1. A model is a set of blocks. A theory is a set of mechanisms plus the identities they rely on.
2. **Two mechanisms coexist** if the debugger finds the union of their blocks satisfiable *and admissible* on a non-empty parameter set. Example: M-FISCAL-VALUATION + M-CONFLICT + M-DEMAND-CAPACITY, for s₃ ≥ about 76.
3. **Two mechanisms conflict** if every admissible parameter set leaves the union unsatisfiable. The conflict is reported as the minimal unsatisfiable subset (MUS) of blocks, and the MUS names which assumptions conflict: rules, boundary conditions or identities.
4. **Two mechanisms are rivals for one variable** when each is the block matched to that variable in its own model's causal ordering, as M-FISCAL-VALUATION and M-CONFLICT both are for P. Rival mechanisms conflict unless a third block frees up an unknown for one of them, as M-DEMAND-CAPACITY does by moving Y.

## 5. Gaps and next steps

- **Coverage.** Five mechanisms is a sample, not a library. The obvious next candidates are:
  - the Job Guarantee buffer stock (MMT-09);
  - long-debt valuation (FTPL-29);
  - New Keynesian forward-looking pricing (FTPL-30);
  - interest-income stimulus (MMT-15);
  - an expectations-anchoring channel.
- **Evidence fields** cite our own scoring and the authors' accounts. An independent literature review is needed before any entry's evidence can be called balanced.
- **Units are declared but not checked.** A dimensional check, for example with sympy units, is a cheap next step that would catch mixing real and nominal quantities in a block.
- **Reuse of existing tools.** The schema is close to a stock-flow (SFC) "behavioural equation" plus metadata. A port to AlgebraicJulia's StockFlow or to the Macroeconomic Model Data Base format would make the entries reusable (see AUTOMATED_DISCOVERY_ROADMAP).
