# The economic representation problem

**Question (brief §3).** Between an economy and a prediction there are seven translations. At each one, what is kept and what is dropped? Which ambiguities are settled, and by whose choice? What alternatives are excluded? Which claims need justification from outside the formal system?

**Method.** I followed two worked chains through every step: Cochrane's account of 2021 (C-FTPL-EP) and Wray's (C-MMT-RETRO). For each transition I record what our own pipeline actually did in Milestones 2 and 3, not what an ideal pipeline would do. Each row cites the file where the choice was made.

**Main finding.** Most of the disagreement our tools detect is *created or removed at steps 2 to 4*, before any mathematics. Representation is not neutral packaging.

- Choosing the sense of a word (step 3) decided whether MMT-21 could be scored.
- Choosing the abstraction level (step 3) decided whether Milestone 2 saw a "type 8" non-clash or a "type 9" conflict.
- Choosing the price-setting closure (step 5) decides whether the joint model exists at all.

The formal layer (steps 5 and 6) is checked by machine. Steps 1 to 4 and step 7 are checked only by people.

## The chain

```
reality → observations → conceptual representation → definitions → assumptions → mathematical model → causal interpretation → prediction
   (1)          (2)                  (3)                   (4)            (5)               (6)                  (7)
```

### 1. Reality → observations

| | FTPL chain (C-FTPL-EP) | MMT chain (C-MMT-RETRO) |
|---|---|---|
| Retained | Price indices; stock of federal debt; size of 2020–21 transfers | Price indices by component (oil, food, shelter); supply-chain indicators; transfers |
| Discarded | Composition of spending; sector supply | Expected future surpluses (no measure exists) |
| Assumed | That the CPI or PCE index measures "the price level" | Same, plus that component prices identify "supply side" sources |
| Ambiguities resolved (by whom) | CPI vs PCE: by forecast pre-registration (me, M3) | Headline vs core: same |
| Alternatives excluded | GDP deflator; asset prices | Same |
| Needs independent justification | Index choice; real-time vs revised data (M3 uses ALFRED first releases) | Same, plus the attribution of component moves to supply |

### 2. Observations → conceptual representation

| | FTPL | MMT |
|---|---|---|
| Retained | Government as one consolidated issuer of nominal debt; households as holders | Sectors (government, private, foreign); firms as price-setters; workers as wage claimants |
| Discarded | Firms, wages, sectors, capacity | Expectations of future surpluses; asset valuation |
| Assumed | Representative household | Sectoral aggregates; behavioural rules |
| Alternatives excluded | Heterogeneous agents; default | Optimising households |
| Needs independent justification | Consolidation of the Treasury and the Fed (C-FTPL-GEN P7) | Same consolidation (implicit, Kelton's "Uncle Sam") |

**What this means.** The two ontologies overlap only in prices, debt, transfers and the consolidated government. Every other entity exists in one representation and not the other. In the dynamic models this is exactly what made the conflict shock enter MMT_SFC and have no effect at all in FTPL (DYNAMIC_MODEL_COMPARISON §5). It is a type-3 difference and needs no contradiction.

### 3. Conceptual representation → definitions

**The step with the most consequential choices.**

| Term | Senses found in the sources | Who chose, and where |
|---|---|---|
| inflation | period change (Cochrane); continuous rise (MWW §11.2, Kelton p. 46); accelerating (Kelton p. 45); month-to-month basket (Kelton p. 47); persistent (Cochrane–Hassett 2021) | Taxonomy senses: me (M3, `taxonomy.yaml`). Forecast scoring: fixed before seeing the data, every cell reported (`forecast/PREREGISTRATION.md`) |
| transitory | "as long as the special circumstances are present" (MMT-33) | Not fixable. The definition makes the claim unfalsifiable (F-grid: not scoreable) |
| supply shock | relative-price change (Cochrane) vs capacity and input shortfall (Wray) | Recorded as two senses (CMP-02 D2) |
| taxes matter | future backing (FTPL) vs current spending withdrawal (MMT) | Two senses (CMP-01 D2); the dynamic models give them different effects |
| money's value | tax receivability as sufficient (Cochrane) vs foundational (MWW) | D8, added in M3 |

**Ambiguities resolved by my choice.** There are three, and each is recorded and can be reversed:

- `inflation.persistent` for C-FTPL-EXANTE;
- the strict reading of `ContinuousRise`;
- the primary forecast cell for F3 (+1.0 percentage point of unemployment with core CPI > 3%, taken from the Milestone 2 text).

**Ambiguities I left open.** `sense_of_inflation: unclear` for C-MMT-EXANTE and C-MMT-RETRO. The sources do not fix a sense, and picking one would be invention.

### 4. Definitions → assumptions

| | FTPL | MMT |
|---|---|---|
| Assumptions made explicit | Active fiscal rule (P4); no demand for idle cash at the horizon (P2); flexible prices (P6); peg (FTPL-25) | Mark-up pricing below capacity (P2); capacity limit (P3); conflict (P5, P6) |
| Assumptions *made* explicit only by formalisation | Terminal condition = transversality; Ricardian off-equilibrium behaviour excluded | Price response below capacity (κ): MMT texts say bottlenecks appear *before* full capacity (MMT-07) but give no slope |
| Mis-classified in Milestone 2 | none found | C-MMT-EXANTE P3 was "derived" but needs three unstated premises (fixed in M3) |

### 5. Assumptions → mathematical model

The choices made here, and their consequences, are shown in the debugger (`DISAGREEMENT_DEBUGGER.md`).

| Choice | Alternatives excluded | Consequence |
|---|---|---|
| Finite horizon, with TERMINAL standing in for transversality | Infinite horizon | One of the seven blocks in the minimal conflict. Drop it and the conflict disappears (Lean witness g) |
| Prices predetermined vs demand-responsive within the period | Continuous-time adjustment | **Decides whether a joint model exists** |
| Linear demand-pull κ(Y − Y*) | Reverse-L (zero below capacity) | Decides whether a transfer raises prices on impact (DYNAMIC_MODEL_COMPARISON §5) |
| Euler vs stock-flow consumption | Hand-to-mouth mixtures | Decides Ricardian neutrality |
| Exact rationals | Natural numbers (M2) | M2's Nat division produced false theorems (Lean-1) |

### 6. Mathematical model → causal interpretation

The same equation supports opposite causal readings (Lean `same_equation_different_rule`, `active_passive_same_path`). The causal direction comes from which variables are treated as exogenous:

- **FTPL.** Surpluses are exogenous and P is endogenous.
- **MMT_SFC.** P comes from conflict and demand; the surplus is endogenous through the tax rule.

The debugger's structural analysis makes this checkable. A matching of equations to unknowns *is* a causal ordering in Simon's (1953) sense. Different blocks produce different matchings, and so different causal stories, from shared equations such as BUDGET and GOODS.

**Needs justification from outside the model.** Which variable is exogenous in the actual US institutions in 2021. That is the regime question (E5), which equilibrium data cannot answer.

### 7. Causal interpretation → prediction

| | FTPL | MMT |
|---|---|---|
| Predictions with dates in the corpus | FTPL-17/18 (2021, conditional, not scoreable); Hoover persistence (F5) | MMT-18 (2021, "without inflation"); MMT-21 and MMT-36 (Dec 2022: gradual fall, stagflation) |
| Scored (M3) | F5 passes all cells, but ties a random walk | F1 and F2 pass but tie the SPF consensus; F3 (stagflation) fails in its primary cell |
| What a failure challenges | F5 passing says nothing about P4 (active regime) | F3 failing challenges the conflict propagation or the Fed-response premise, not capacity (see EMPIRICAL_FORECAST_EVALUATION §5) |

## What the pipeline cannot check today

1. **Steps 1 and 2.** Whether an index or aggregate represents the concept. No formal check exists.
2. **Step 3.** Whether the sense assigned to a word is the author's. We check that the quote exists (`locate_corpus.py`), not that the sense is right. Mitigation: `defined_by: author_explicit | inferred`.
3. **Step 6.** Whether the exogeneity assumptions hold in the world. Lean proves they matter, not which one holds.
4. **Step 7.** Whether a forecast was meant at the precision we score it at. Mitigation: grids of cells, reported in full.

These are the places where independent justification is needed. A reviewer should start there.
