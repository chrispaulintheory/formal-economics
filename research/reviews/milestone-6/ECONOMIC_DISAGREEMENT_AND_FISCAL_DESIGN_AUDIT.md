# Fiscal Experiment-Design Exercise and Economic Language Formalisation: Audit

**Headline.**
- The fiscal exercise does not establish anything substantive about FTPL versus capacity-constrained demand. Its conclusion that the proposed CBO-based event study cannot discriminate is built into hand-assigned model structure: the two hypotheses respond identically to the observable CBO news by construction. The conclusion holds even when measurement is made nearly perfect.
- The conclusion is still correct for an independent reason: the arguments in the M5 review.
- The narrow 1-day fiscal-news relevance test is a sensible preliminary step, but it has not been executed.
- Language formalisation is a hand-authored catalogue checked by exact field equality. It cannot recognise synonyms, parse new statements, or propose readings.

Probe code: `review_code/language_fiscal_probes.py`, output `outputs/language_fiscal_probes.json`. Patches were applied in memory only.

## 1. Fiscal design exercise (§18)

**Representation.**
- `H_FTPL_VALUATION`, `H_CAPACITY_DEMAND` and their composite are nine-node linear-Gaussian SCMs with hand-assigned coefficients.
- Both hypotheses give the observable `z_cbo_news` **identical** edges: to the deficit 0.45, to the 1-day breakeven 0.25.
- They differ only through the latent `z_unbacked_exante` (to the long-yield maturity spread: 0.85 vs 0.10; to breakevens: 0.65 vs 0.55) and through deficit → sectoral CPI spread (0 vs 0.80).
- Deficit → CPI is 0.35 in both.
- No parameter is estimated or taken from a quantitative literature source.
- For this exercise only, the informativeness gates were raised to EIG ≥ 0.30 bits and power ≥ 0.65.

**Result and sensitivity.** The engine reports `HYPOTHETICAL_ONLY_NO_FEASIBLE_EXPERIMENT`. The CBO event study gets EIG 0.11 bits and power 0. The reviewer varied the CBO design's reliability, contamination and sample size:

| CBO design | EIG (bits) | Power | Sufficient |
|---|---|---|---|
| Gemini: reliability 0.25, contamination 1.4, N = 30 | 0.113 | 0.00 | no |
| Reliability 0.6, contamination 0.6, N = 30 | 0.131 | 0.00 | no |
| Reliability 0.9, contamination 0.2, N = 30 | 0.165 | 0.00 | no |
| Reliability 0.9, contamination 0.2, N = 120 | 0.159 | 0.08 | no |

Even a near-perfect, four-times-larger CBO study fails. That is because the model makes CBO news and breakevens respond almost identically under both theories. The **structure** determines the result, not the measurement problems that Gemini's report emphasises.

The hypothetical design, which observes an ex-ante "unbacked" measure, the maturity spread and the sectoral split, reaches the maximum 1.585 bits (log₂ 3) because those edges were written to differ sharply.

**Do the proposed observations separate the theories?** Only under the assumed structure. The model omits most of what decides the question:
- **Expected fiscal backing:** latent and assumed classifiable without bond prices, which is the circularity the M5 review flagged.
- **Endogenous monetary and fiscal reactions:** absent.
- **Discount-rate effects and term premia:** absent.
- **Maturity structure:** a single reduced-form spread node.
- **Consolidated liabilities:** named in the estimand boundary but not modelled.
- **Sectoral capacity:** a single node.
- **Anticipated versus unanticipated news:** not separated.
- **Both theories operating at once:** the composite averages edges (see the experiment design audit, §5), so "both operate" means each at half strength.

A real discrimination needs equilibrium models in which the same fiscal news has different predicted joint responses under active-fiscal versus passive-fiscal regimes, with parameters disciplined by estimates.

**The 1-day relevance test.** The proposal is to test whether 1-day nominal and real yield and breakeven moves around CBO releases are distinguishable from non-release days, via a variance-ratio or heteroskedasticity test like Känzig's announcement design. This is defensible as a **relevance** check on whether CBO releases carry market-relevant fiscal news at all. It is not a test of FTPL against capacity or MMT, and must not be described as one. It is not implemented, so nothing has been learned yet.

**Recommendation: do not authorise a full fiscal discrimination study.** The identifying logic is not defensible with current data. The relevance test is a low-cost optional preliminary step.

## 2. Language formalisation (§19)

`disambiguate_economic_statement(statement, claims)` takes **caller-authored** claims. It neither reads the statement nor proposes readings. "Rising oil prices caused inflation" has eight readings hand-written by Gemini:
- forecasting;
- total causal effect;
- direct effect controlling for mediators;
- state-dependent effect;
- a regime / expectations reading;
- accounting contribution;
- counterfactual episode;
- distinct aggregation.

These are genuinely different propositions; the reviewer agrees with the content. But the "0/28 interchangeable pairs" check is automatic only in the trivial sense: claims built with different field values compare as different.

The comparator `compare_causal_estimands` is exact equality on 13 normalised fields:

| Probe | Engine says | Correct answer |
|---|---|---|
| `oil_price` vs `p_oil` (same proposition, different words) | different | same |
| Same estimand, mechanism labels "cost_push" vs "supply shock pass-through" | different | same estimand (the mechanism is not part of a total effect) |
| "+10%" vs "+10 percent" | same | same |
| Horizon (0, 4) vs "0-4" | same | same |
| Identical words, different propositions | depends entirely on the author's field choices | — |

New statements, recorded as a capability test:
- "Deficits cause inflation."
- "Government debt must be repaid."
- "Money creation causes inflation."
- "Higher interest rates reduce demand."
- "The economy is at capacity."

The engine provides no parsing, no reading generation, and no way to recognise:
- accounting statements presented as causal claims, for example "deficits equal private saving minus investment, so deficits cause private saving";
- a causal claim that omits the intervention (deficit relative to what baseline, financed how?);
- mixed aggregation levels;
- claims needing definitions, for example what "capacity" or "repaid" mean for a currency issuer.

A person could encode each reading by hand into `CausalEstimand` fields, and the comparator would then report the difference. **All of the semantic reasoning is manual.**

**Smallest useful extension:**
- an ontology-backed normaliser for variable synonyms and units;
- a required-field checker that refuses to formalise a causal claim until the intervention, baseline, horizon, population and conditioning set are stated;
- a rule that flags an identity, from the accounting module, being asserted causally.

This could use an LLM to *propose* candidate field fillings, with deterministic validation of each one.
