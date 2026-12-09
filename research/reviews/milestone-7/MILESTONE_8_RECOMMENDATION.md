# Milestone 8 Recommendation

Scope: brief §22–§24. This report does not set out a broad agenda.

## 1. Is the precondition met?
Brief §23 asks for an M8 economic problem only "if the foundations survive". The roadmap's own M8 entry gate (`research/milestone-7/ROADMAP.md:13`) requires that "Milestone 7 independent review passes without foundational defects in epistemic integrity, estimation, certificates, or experimental inference". **Neither condition is met today.** Six foundational failures remain (see `MILESTONE_7_INDEPENDENT_REVIEW.md` §3). Three of them would directly corrupt any real-data discrimination study:

1. **Verdicts are not bound to evidence.** A real-data conclusion could not be checked by a third party (W01–W22).
2. **Valid designs are declared "identification contradicted"** when effects are heterogeneous, an auxiliary control is invalid, or the graph has an irrelevant error. Real macro data contain all three.
3. **A declared dynamic estimand is silently replaced** by the impact effect, and lags are taken by row. A macro IRF study depends on both.

My recommendation therefore has two stages, run in strict order. Stage B starts only after Stage A passes.

## 2. Stage A (mandatory, bounded): the M7.2 repair gate
Repair only the defects listed below. Do not add new capability.

| # | Repair | Acceptance test (fresh sealed worlds, built by the reviewer, never seen by the developer) |
|---|---|---|
| A1 | Verdicts issued only from engine-produced results bound to a data fingerprint and code version. Significance, TOST and weak-ID recomputed from recorded statistics. Digest covers the full verdict including status and explanation. CLI rejects a missing digest. A verdict register supports revocation. | All 22 attacks in `review_code/warrant_attacks.py` rejected, plus a fresh set of attacks |
| A2 | Contradictions are relevance-aware. Test failures map to the assumptions they actually test. NC validity, effect homogeneity, linearity and row order are named assumptions. | The six Block-A false-contradiction families: CONTRA ≤ 5%. Detectable violations still detected ≥ 90%. |
| A3 | `estimand_kind` is honoured or refused. A time index is required for time series, and lags are taken by period. | Distributed-cumulative and irregular-rows families: CW ≤ 10%, or UNSUPPORTED ≥ 95% |
| A4 | Inadequacy `cause_resolved` requires a nested comparison against the structural alternative. No stage short-circuit. | Wrong resolved cause ≤ 10%. Serial+omitted no longer 100% masked. |
| A5 | Content-level deduplication (order-invariant, near-duplicate). Out-of-library and invalid-intervention outcomes routed to "unresolved". | Permuted, relabelled and jittered duplicates rejected ≥ 95%. Out-of-library CW ≤ 5%. |
| A6 | IV verdicts report the AR set, and SUPPORT requires that the AR set excludes zero. | Coverage given SUPPORT ≥ 0.90 at F≈4 and F≈12 |

The tests in the table must run on **new** sealed worlds. This review publishes the family designs, so the Milestone 7 sealed worlds can only serve as a regression set, not as a blind test.

## 3. Stage B: the single M8 discrimination problem (only after Stage A passes)

**Question.** Does an OPEC-announcement oil-price surprise move US prices because it is an *oil supply news shock*, or because OPEC announcements react to *anticipated global demand*? In the second case the surprise would violate the exclusion restriction for a supply interpretation.

This is the right bounded problem for four reasons:
- **It reuses verified work.** The Känzig (2021) proxy, the data in the repository and the independent M6 proxy-SVAR replication already exist. The M7 F statistics match the independent replication within 0.05.
- **Its crux is one assumption-sensitive identification question,** exactly the kind M7 claims to handle: an IV exclusion premise that the data can only partly test. It therefore exercises warrant tiers, assumption-aware design, inadequacy diagnosis and conditional language together, on a single question.
- **The two hypotheses make opposite-signed short-horizon predictions,** so discrimination does not rest on one fragile number:

  | Hypothesis | Predicted response (h = 0–6 months) |
  |---|---|
  | H_SUPPLY | Real oil price up; world oil production down with a lag; global industrial activity flat or down; inventories up (precautionary) |
  | H_DEMAND_ANTICIPATION | Real oil price up; global industrial activity up; production up or flat; inventories down |
  | H_NEITHER_IDENTIFIED | Weak or unstable first stage; responses not significantly different from zero (the honest null) |

- **It produces a bounded, checkable deliverable:** a preregistered, conditional verdict, not a claim of "discovery".

**Protocol requirements**

1. **Freeze before looking at outcome responses:**
   - variables (real oil price, world production, a global activity index, OECD inventories, US CPI)
   - sample split (estimation 1975–2007; held-out 2008–2019, excluding 2020–21 as in the M7 sensitivity)
   - lags and horizon set
   - SESOI for each sign prediction
   - the decision rule mapping response signs to {SUPPLY, DEMAND_ANTICIPATION, NOT_DISCRIMINATED}
2. **The engine must report:**
   - the identification certificate under the stated SVAR-IV graph
   - AR/weak-IV-robust sets at each horizon
   - the exclusion restriction as T6 / NOT_IDENTIFIABLE, with the demand-anticipation pathway named as the specific threat
   - assumption-aware EIG ranking over at least four candidate evidence sources (production, activity, inventories, a pre-announcement placebo window)
   - a held-out inadequacy diagnosis that, after the A4 repair, may say "unresolved"
3. **A sealed synthetic counterpart runs first.** The reviewer generates SVAR-IV worlds calibrated to the 1975–2007 moments under each hypothesis, including an exclusion-violating mixture. The engine must classify them at ≥ 90% accuracy with ≤ 5% confident-wrong verdicts before it touches the held-out real data.
4. **Success is honest classification, not a particular answer.** The study succeeds if the engine reaches a well-calibrated verdict. NOT_DISCRIMINATED is an acceptable verdict.
5. **Language.** Any real-data conclusion is stated as conditional on the proxy's exclusion restriction. "Discovered", "proves" and "confirms" are forbidden.

**Out of scope for M8:**
- new hypothesis families beyond these three
- fiscal policy, Japan, or other macro questions
- nonlinear or regime-switching models
- any claim of new economic knowledge beyond the conditional verdict
