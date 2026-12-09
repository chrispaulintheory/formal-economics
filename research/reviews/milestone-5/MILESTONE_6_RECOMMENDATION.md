# Milestone 6 Recommendation — Independent Review of Milestone 5

**Reviewer:** Claude · **Date:** 2026-12-08

## 1. The most consequential remaining obstacle

**The engine cannot test the assumptions that its conclusions depend on, and it cannot say what evidence would separate competing explanations.**

Every causal verdict in Milestone 5 is set by what the experimenter supplies:

- a closed-backdoor declaration;
- an instrument keyed by the correct family;
- an intervened family.

When those inputs are false, the engine believes them, giving 60.5 % false identification on the sealed suite. When the data are merely uninformative, the engine calls a true effect "refuted" (11.8 %). And when it is uncertain, it recommends generic templates rather than a discriminating observation. An engine that only applies assumptions handed to it cannot discover how the economy works, however good its estimators are.

## 2. Evaluation of the proposed fiscal event study (directive §19)

Gemini proposes to separate **FTPL-style fiscal valuation** from **capacity-constrained demand** using:

- CBO projection revisions and legislative scoring announcements;
- expected primary balances and debt maturity;
- long yields, TIPS breakevens, sectoral capacity utilisation and transfers.

**The precise claims being compared:**

- **FTPL:** news that *lowers expected real primary surpluses without an offsetting backing* lowers the real value of nominal debt. That requires the price level to rise or long bond prices to fall, more so at longer maturity.
- **Capacity:** news that *raises expected demand* raises inflation where capacity is tight, sector by sector, regardless of how it is financed.

| Requirement | Assessment |
|---|---|
| **Distinctive observable implications** | Partly. FTPL predicts revaluation through long-bond prices that scales with **maturity** and with the **unbacked** share. The capacity story predicts responses that scale with **sectoral slack**. But both predict higher breakevens and higher inflation after a deficit-raising announcement |
| **Classifying news as backed or unbacked independently of market outcomes** | **Not possible with public data.** "Unbacked" is a statement about beliefs on future surpluses, and the only market measure of those beliefs is bond prices, the outcome itself. Classifying from the bill text (pay-fors, sunset clauses) is a judgment call, and offsets in legislation are often not believed |
| **Do CBO projections measure private expectations?** | No. They follow current-law conventions: scheduled sunsets and tax expirations are assumed to happen. They are an input to beliefs, not a measure of them |
| **Do announcements bundle information?** | Yes. Legislation moves future spending, taxes, growth forecasts and the expected Fed reaction together. Without a high-frequency window, each event is a combination of shocks |
| **What do yields and breakevens measure?** | Long yields mix expected inflation, the expected real rate and the term premium; fiscal news moves all three. TIPS breakevens carry liquidity and inflation-risk premia (badly distorted in 2008 and 2020) and seasonal carry |
| **Observational equivalence** | Serious. In linear NK models with an active fiscal and passive monetary regime, versus the reverse, the equilibrium paths after a fiscal shock can match; regime-determining parameters are not identified from equilibrium data (Cochrane 2011, JPE). An event-study response alone cannot settle FTPL versus NK |
| **Data availability** | Mostly public: CBO baselines since 1976, daily Treasury yields, TIPS since 1997 (since 2003 for liquid data), Fed holdings (FDHBFRBN), and maturity from the Monthly Statement of the Public Debt. Sectoral capacity is quarterly and coarse |
| **Statistical power** | **Low.** There are a few dozen discrete fiscal events since 1997, and quarterly inflation responses are noisy (sd ≈ 2 pp annualised). On the sealed-suite evidence, the engine would likely call any small true effect "refuted" |

**Verdict:** the proposed study **cannot genuinely discriminate** between the two mechanisms as specified. Running it on the current engine would produce precisely the kind of insignificant-equals-zero or assumption-in, conclusion-out verdict that this review documents.

**A narrower experiment that should come first, if fiscal work goes ahead.** Test **relevance** before discrimination, in a high-frequency window: do 10- and 30-year nominal and real yields, and the breakevens, move within a one-day window around CBO baseline releases and major scoring announcements? If they do not, the fiscal-news instrument has no first stage, and the FTPL-versus-capacity question cannot be addressed with these data at all.

## 3. Recommended primary objective for Milestone 6

### Objective: **Assumption-testing and discriminating-design capability**, validated blind and then applied to one real question with a known, credible benchmark

The engine must stop treating supplied identifying assumptions as facts. For any pair of competing structures, it must produce:

- **(i)** the testable implications that differ between them;
- **(ii)** a falsification attempt on every supplied assumption, wherever the data allow one;
- **(iii)** honest uncertainty, meaning partial-identification bounds and equivalence tests rather than "refuted";
- **(iv)** a ranked proposal for the observation or intervention that would best separate the structures, with its expected power.

This is the capability the directive names as the priority. Every later empirical milestone, fiscal work included, depends on it.

### Why not more architecture

None of the work below needs a new layer or a new library. It needs four existing methods wired to the engine's decisions:

- over-identification tests (Sargan/Hansen) for multiple instruments;
- TOST equivalence tests against a declared smallest effect of interest;
- Conley–Hansen–Rossi plausibly-exogenous bounds, or Manski-style bounds, when exclusion is doubtful;
- a design search that simulates candidate observations under each competing structure and picks the one with the largest expected separation.

### Bounded program (about 4 working sessions)

| Step | Work | Output |
|---|---|---|
| 1 | Replace the REFUTED rule with TOST against a declared smallest effect, and report a CI or bound in every verdict | engine change; unit tests |
| 2 | Add assumption-falsification checks wherever data permit: overidentification (E06), stability of the IV across regimes (E05), compliance and selection diagnostics for interventions (F01, F02), sensitivity bounds driven by Cinelli–Hazlett and Conley et al. when a backdoor is *declared* (C02, C05) | engine change; per-check tests |
| 3 | **Design generator.** Given competing structures (as DAGs plus parametric ranges), simulate each candidate additional observation (a second instrument, an outcome excluded under one structure, an intervention on a node, a longer sample) and rank them by expected discrimination power | `design_proposals` in each dossier |
| 4 | **Fresh sealed suite**, generated by the reviewer and never shown to the developer, focused on false assumptions, small effects and imperfect interventions. Pre-registered before the engine sees it | blind scores |
| 5 | **Real application: oil supply versus global demand**, with Känzig's (2021) high-frequency OPEC surprise series as an external benchmark the engine does not see while designing. The engine must (a) say which outcomes separate supply from demand (INDPRO sign, inventories, global activity); (b) test the judgment-coded M5 instrument against the high-frequency one (overidentification and sign agreement); (c) report bounds for INDPRO and core CPI rather than "zero". All predictions are registered before the benchmark is revealed | pre-registered predictions, then the comparison |

### Success criteria (all must hold)

| # | Criterion | Bar |
|---|---|---|
| S1 | False identification under false assumptions, strict, on the new sealed suite | ≤ 20 % (M5: 60.5 %) |
| S2 | False refutation of true non-zero effects | ≤ 5 % (M5: 11.8 %) |
| S3 | True identification in clean worlds | ≥ 80 % (no regression against M5's clean-world 90 %+) |
| S4 | Design proposals: in worlds where a discriminating observation exists, the top-ranked proposal, when the reviewer supplies that observation, actually separates the true from the false structure | ≥ 70 % of worlds |
| S5 | Design proposals are world-specific: distinct proposals across competing-structure pairs | ≥ 80 % of pairs receive a different top proposal |
| S6 | Oil application: pre-registered INDPRO sign and headline magnitude agree with the Känzig benchmark within its 90 % band, and the engine's overidentification check correctly flags or clears the judgment-coded instrument | pass or fail, reported either way |

### Failure criteria (stop and reassess if any holds)

- **F1:** S1 or S2 is missed after step 2. This means assumption-testing cannot be bolted on, and a redesign is needed before any further real-world work.
- **F2:** design proposals remain generic (S5 < 50 %). The design generator is not working, and fiscal work must not start.
- **F3:** any change to scoring rules or thresholds after the sealed suite has been seen. That invalidates the milestone, as in v5.0.0 → v5.1.0.

### What this unlocks

If S1–S6 pass, Milestone 7 can attempt the fiscal question. The engine would then be able to say whether CBO-news events have a first stage and which sharp observable separates FTPL from capacity constraints. It would also report bounds rather than refutations when the evidence is thin.

## 4. Answer to directive §22 Q19

**Milestone 6 should build and blind-validate assumption-testing and discriminating-design capability, then apply it to oil supply versus global demand against Känzig's high-frequency benchmark.** The fiscal event study should wait until the engine passes. If fiscal work is pursued in parallel, it should start with the one-day yield and breakeven **relevance** test around CBO releases, not the full discrimination study.
