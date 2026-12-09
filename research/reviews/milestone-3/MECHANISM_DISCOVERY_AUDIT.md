# Audit of Automated Mechanism Discovery and the Forward-Looking Household Finding

**Target claim:** *"Automated mechanism search identified a requirement for forward-looking households in FTPL's price mechanism"* (`FINAL_REPORT.md` §1.2; `AUTOMATED_DISCOVERY_ROADMAP.md` §2).

**Reviewed files:** `research/milestone-3/discovery/enumerate_closures.py`, `research/milestone-3/discovery/rules.json`, `research/milestone-3/discovery/closures.json`, `research/milestone-3/models/blocks.py`, `research/milestone-3/debugger/solver.py`.  
**Reproduction status:** Independently reproduced `enumerate_closures.py` in `/tmp/m3_repro` (200.6s, exact match on all 112 models and all 18 induced rules: 56 overdetermined, 40 determinate, 16 underdetermined).

## 1. Aggressive Audit of the "Forward-Looking Household" Finding

### What the search actually found
In `discovery/rules.json`, the rule-induction script outputs:
- **Rule 2:** `IF fiscal=active_all AND households=sfc THEN overdetermined (n=14)`
- **Rule 5:** `IF fiscal=tax_rule_terminal AND households=sfc THEN overdetermined (n=14)`
- **Rule 7:** `IF horizon=output_returns AND households=sfc THEN overdetermined (n=24)`

Claude interprets Rule 2 as: *"In plain terms: the fiscal theory's price determination needs forward-looking households. Coupled to a stock-flow household sector of the kind MMT authors use, it over-determines the model... Neither literature states this, as far as our corpus shows."* (`AUTOMATED_DISCOVERY_ROADMAP.md` L65–67, `FINAL_REPORT.md` L10).

### Independent Refutation: It Is a Pure Finite-Horizon Equation-Counting Artifact
Counting the exact number of scalar equations in each block of `models/blocks.py` exposes what actually happened:

| Slot | Option | Equations |
|---|---|---:|
| `BASE` | `BUDGET` (2) + `GOODS` (3) | 5 |
| `monetary` | `PEG` (2) or `TAYLOR` (2) | 2 |
| `prices` | Any of the 4 options (`ENDOWMENT+WAGES_FIXED`, `STICKY_PC+WAGES_FIXED`, `PRICES_CONFLICT+WAGES_CONFLICT`, `PRICES_CONFLICT_DEMAND+WAGES_CONFLICT`) | 6 |
| `fiscal` | `active_all` (3 surplus + `TERMINAL`) or `tax_rule_terminal` (3 tax + `TERMINAL`) | **4** |
| `fiscal` | `active_early_passive_late` (2 surplus + `TERMINAL`) or `tax_rule` (3 tax, no `TERMINAL`) | **3** |
| `households` | `euler` ($t=1,2$ intertemporal ratios) | **2** |
| `households` | `sfc` (`CONSFN` at $t=1,2,3$) | **3** |
| `horizon` | `open` (0) vs `output_returns` (`TERMINAL_OUTPUT`: 1) | 0 or 1 |

Every model has **19 unknowns** (`P1..3, Y1..3, C1..3, W1..3, s1..3, B1..2, Q1..2`). Auditing all 112 models in `closures.json` by total equation count reveals:

| Total Equations | Classification | Model Count |
|---:|---|---:|
| 18 | `underdetermined` | 16 (100% of underdetermined models) |
| 19 | `determinate` | 40 (100% of determinate models) |
| 19 | `overdetermined` | 4 (the 2 `active_all + conflict_predet` and 2 `tax_rule_terminal + flex_endowment` subsystems) |
| **20** | `overdetermined` | **40** |
| **21** | `overdetermined` | **12** |

**52 of the 56 "overdetermined" models simply have 20 or 21 equations in 19 unknowns.**

Why did `households=sfc` + `fiscal=active_all` have 20 equations while `households=euler` + `fiscal=active_all` had 19?
- In a $T=3$-period economy, an optimizing household has $T-1=2$ Euler equations (`EULER`) **plus** 1 lifetime budget constraint (which, by Walras's Law + `BUDGET` + `GOODS`, is equivalent to `TERMINAL`: $B_3 = 0$). Together, `EULER` + `TERMINAL` provide $2 + 1 = 3$ household conditions.
- By contrast, `CONSFN` imposes a consumption function at **all $T=3$ dates** ($C_t = \alpha_1 Y_t^d + \alpha_2 B_{t-1}/P_t$ for $t=1,2,3$), which leaves end-of-horizon wealth $B_3 \neq 0$ endogenous. Adding `TERMINAL` ($B_3 = 0$) imposes a **4th household/boundary condition**, double-counting the terminal period!
- **Smoking gun:** Look at **Rule 5** in `discovery/rules.json`: `IF fiscal=tax_rule_terminal AND households=sfc THEN overdetermined (n=14)`. `tax_rule_terminal` is **not even active fiscal policy**—yet it triggers the exact same overdetermination for the exact same reason (`TERMINAL` + 3-date `CONSFN` = 20 equations in 19 unknowns). The effect has nothing uniquely to do with FTPL's price mechanism!

## 2. Three Machine-Verified Counterexamples

Using Claude's own exact SymPy solver (`debugger/solver.py`) on `models/blocks.py` parameters, we constructed and verified three counterexamples showing that active fiscal policy / FTPL price determination does **not** require forward-looking household consumption smoothing:

### Counterexample 1: Backward-Looking SFC Households with Consistent Terminal Wealth Liquidation (`CONSFN_T12`)
Replace `CONSFN` ($t=1,2,3$) with `CONSFN_T12` ($t=1,2$, allowing date-3 consumption to liquidate remaining wealth so $B_3 = 0$ via `TERMINAL`—the exact finite-horizon counterpart of `EULER` + `TERMINAL`).
- `BUDGET + GOODS + FISCAL_ACTIVE_EARLY + FISCAL_ACTIVE_LATE + TERMINAL + PEG + CONSFN_T12 + ENDOWMENT + WAGES_FIXED`:
  - **Structure:** 19 equations in 19 unknowns.
  - **Solver result:** `status = unique`, $P = (0.6000, 0.5984, 1.2732)$, $Y = (100, 100, 100)$, $B = (95.74, 89.12)$.
- Same with `STICKY_PC` (`status = unique`, $P = (0.9584, 0.9186, 1.1179)$) and `PRICES_CONFLICT_DEMAND` (`status = unique`, $P = (0.9223, 0.8822, 1.1348)$).

### Counterexample 2: Full 3-Period SFC Households + Active Surpluses Without Artificial $B_3 = 0$ (Patinkin Real-Balance FTPL)
Drop `TERMINAL` ($B_3 = 0$), keeping active surpluses at all 3 dates (`FISCAL_ACTIVE_EARLY`, `FISCAL_ACTIVE_LATE`), `PEG`, `ENDOWMENT`, and full 3-period `CONSFN`:
- **Structure:** 19 equations in 19 unknowns.
- **Solver result:** `status = unique`, $P = (0.6000, 0.5984, 0.5570)$, $B = (95.74, 89.12)$, implied $Q_3 B_3 = 50.13$.
- Here, $P_t$ is uniquely pinned at every date by the real-wealth effect ($\alpha_2 B_{t-1}/P_t$) in `CONSFN`—purely backward-looking households, zero forward-looking Euler equations!

### Counterexample 3: Forward-Looking Valuation vs. Forward-Looking Household Consumption (TANK / Financial Intermediary)
In economics, **forward-looking asset valuation** (pricing nominal government debt against expected future primary surpluses) is distinct from **forward-looking household consumption smoothing**. We tested a Two-Agent New Keynesian (TANK) closure with 50% purely static hand-to-mouth households ($C_t^H = (1-\tau) Y_t$) and 50% bond-pricing intermediaries/investors obeying the Euler equation, under active FTPL + `PEG` + `ENDOWMENT`:
- **Solver result:** `status = unique`, $P = (1.0244, 1.0462, 1.0685)$—identical to `FTPL_FLEX`!
- In general, as long as *any* positive mass of financial intermediaries, banks, or bond dealers prices government debt forward-lookingly (or as long as firms/intermediaries transmit expected fiscal backing into bond prices $Q_t$ and asset values), households themselves can be entirely hand-to-mouth or backward-looking.

### Classification of the Forward-Looking Household Claim
- **Genuinely new economic finding?** No.
- **Consequence of selected model closure & library construction?** **Yes** — specifically, bundling `TERMINAL` ($B_3 = 0$) into `active_all` and writing `CONSFN` with 3 equations while `EULER` has 2.
- **Unsupported generalization?** **Yes** — generalizing a 3-period equation-count mismatch to *"FTPL's price mechanism needs forward-looking households"* conflates finite-horizon boundary double-counting with economic necessity, and conflates forward-looking asset valuation with household Euler consumption.

## 3. Solver Soundness Bug Discovered During Audit

In `debugger/solver.py` L99 and L191, `eq_consistent()` converts rational equations to polynomials by clearing denominators:
```python
polys = [sp.numer(sp.together(e.lhs - e.rhs)) for e in eqs]
```
without adding Rabinowitsch saturation constraints ($d \cdot z_d - 1 = 0$) to forbid zero denominators.
- **Verified counterexample:** For `[Eq(x/y, 2), Eq(x/y, 3)]` (with `x, y` declared `positive=True`), `solver.eq_consistent()` returns **`True`** (falsely declaring the system consistent via the spurious root `x = 0, y = 0`), while `solver.check()` catches it only at the positivity filter (`unsat`).
- Because `Debugger.mus()`, `Debugger.eq_sat()`, and `enumerate_closures.py` all rely solely on `eq_consistent()`, this is a latent soundness bug whenever rational terms like `W / (a * P)` can admit a `P = 0` root. (In M3's 112 models, `B0 = 96 ≠ 0` prevented `P1 = 0` from slipping through, but it is not guarded in general.)

## 4. Has Formal Economics Begun Automated Scientific Discovery?

Evaluating `discovery/enumerate_closures.py` against the seven epistemic levels of discovery:

| Level | Achieved in M3? | Evidence |
|---|---|---|
| 1. Enumerating predefined combinations | **Yes** | 112 slot combinations of 18 hand-coded blocks |
| 2. Discovering logical consequences | **Yes (local)** | Exact algebraic consistency and Dulmage–Mendelsohn determinacy of each combination |
| 3. Discovering necessary assumptions | **Partially** | MUS/MCS finds minimal conflicts within the fixed block library, though granularity-dependent |
| 4. Identifying inconsistent mechanisms | **Partially** | Overwhelmingly dominated by 20-vs-19 equation counting (52/56 overdetermined models) |
| 5. Rediscovering established economic results | **Weakly** | Rediscovered passive-fiscal price-level indeterminacy (Sargent–Wallace/Leeper) in 16 models; Taylor rule failed to restore determinacy due to 3-period truncation |
| 6. Generating genuinely novel hypotheses | **No** | The one claimed novel rule (`active_all + sfc`) is a finite-horizon equation-counting artifact |
| 7. Discovering empirically supported mechanisms | **No** | Zero estimation, zero parameter fitting, zero held-out model testing |

**Can the current search discover a mechanism neither Claude nor the original economists anticipated?**  
**No.** The search space is the Cartesian product of 5 hand-coded slots containing 18 equations pre-written by Claude. It cannot invent a new variable, a new institutional channel (e.g., bank credit creation, convenience yield, segmented asset markets), or a new functional form—and it has no contact with empirical data. Genuine automated scientific discovery requires closing the loop from **candidate model generation → estimation on real data → out-of-sample falsification → structural revision**.
