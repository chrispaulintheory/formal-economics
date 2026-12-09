# A common economic substrate

**Question (brief §4).** Can competing theories be built on one foundation that does not presuppose either side's conclusions?

**Answer: yes, but only a thin one, and it is thinner than either school thinks.** It holds three things:

- observables with named data series;
- accounting relations that hold by construction;
- a vocabulary of sectors and units.

Everything that *determines* anything is left out of the substrate and kept as a removable block. That includes equilibrium conditions, pricing rules, consumption behaviour and terminal conditions. Including any of them would settle part of the dispute before it is examined.

The draft substrate is `substrate/substrate.yaml`. The blocks built on it are `models/blocks.py`. The fact that all seven models in DYNAMIC_MODEL_COMPARISON share BUDGET and GOODS and differ only in removable blocks is the working demonstration.

## 1. Three layers

| Layer | Content | Test for inclusion | Count |
|---|---|---|---|
| **O: observables** | Price indices, unemployment, output, debt, policy rate, transfers, wages, SPF forecasts | A named series exists, whatever its revision history | 15 (7 fetched in M3) |
| **L: latent constructs** | Expected PV of surpluses, discount factor, fiscal regime, capacity, NAIRU, target shares, κ, expected permanence | Used by some theory, observed by none; can only be inferred through a model | 9 |
| **A: accounting** | Government flow budget, sectoral balances, NFA change with revaluation, goods market, nominal spending = P·Y | Holds for any behaviour, by definition of the terms | 5 |

**The asymmetry is uncomfortable for both schools.** FTPL's central variable (expected PV of surpluses) is latent, and so is MMT's (capacity, and the conflict targets). Neither school's decisive variable is in the observable layer. This is the deepest reason Milestone 2's empirical designs could not discriminate (review EI-1 to EI-3). Lean makes the point formally: `residual_backing_always_fits` and `residual_capacity_always_fits` show that any latent variable inferred from P will fit P.

## 2. What was kept out, and why

| Candidate | Why it is not substrate |
|---|---|
| The valuation equation B/P = PV(s) as an *equilibrium condition* | Its accounting core (BUDGET plus TERMINAL) is substrate. Reading it as what *determines* P requires the active-fiscal block, which is disputed. |
| The transversality / terminal condition | Part of the minimal conflict in JOINT_PREDET (Lean witness g). Treating it as given would make conflict-determined prices inconsistent by fiat. |
| Mark-up pricing | A behavioural claim about firms, which FTPL does not make |
| Euler equation | A behavioural claim that brings in Ricardian neutrality (MMT_CONFLICT, §5) |
| "Taxes drive money" | Disputed in kind: sufficient for Cochrane, foundational for MWW (D8) |
| NAIRU / potential output | Latent, model-estimated. Kelton (MMT-37) and Cochrane (FTPL-28 on Lerner's L-shaped curve) both question how it is measured. |

## 3. Reuse of existing standards

**SNA 2008.** The System of National Accounts 2008 supplies the sector list and the identity "financial balance = change in net financial assets − revaluation". Our Lean control (`wordings_differ_with_revaluation`) needed exactly the revaluation term that SNA already distinguishes. Milestone 2 had left it out (review CTRL-A). I cite the standard but did not import it: SNA is a manual, not machine-readable.

**FRED and ALFRED series identifiers.** These are the observable layer's keys. They are machine-readable and have vintages, which the forecast evaluation depends on.

**SDMX.** The statistical data and metadata exchange standard is the natural serialisation for layer O if the substrate grows. I have not used it here.

**FIBO** (the Financial Industry Business Ontology) is the obvious ontology for instruments such as bonds and reserves. I checked whether it would help at this scale and decided not yet: our models have one bond and no instrument detail.

**Stock-flow consistent (SFC) transaction matrices** (Godley and Lavoie 2007) are the closest existing formalism to layer A. MMT_SFC follows their SIM structure. A full transaction-flow matrix check (every row and column sums to zero) is the next substrate test (roadmap step 4).

**Citation status.** SNA, SDMX and FIBO are cited from general knowledge and were not re-read for this milestone.

## 4. Does the substrate presuppose a conclusion? Checks done

1. **Both schools' models can be built on it without modification.** Yes, for the seven models here. Each uses BUDGET and GOODS unchanged.
2. **Removing any non-substrate block still leaves the substrate consistent.** Yes. BUDGET + GOODS is satisfiable. Every minimal unsatisfiable set found contains at least one non-substrate block.
3. **No latent variable appears in layer A.** Yes. Layer A uses only P, Y, C, B, s, Q and W.
4. **Neutral naming.** Block names describe content (PRICES_CONFLICT, FISCAL_ACTIVE_EARLY), not schools. The school label is kept only for indexing, as in Milestone 2.

## 5. What a richer substrate would need

- **Measured expectations as observables.** Surveys and market-implied measures, each tagged with what it contaminates (risk premia, survey design).
- **Sector-level capacity indicators.** Delivery times, capacity utilisation and inventory ratios, so that "bottleneck" can become an observable claim rather than a latent one.
- **Institutional facts as data.** Statutory fiscal rules and debt limits, coded with dates, to address E5.
- **Revisions as first-class data.** ALFRED vintages, so that "before", "during" and "after" refer to what was knowable at the time.
