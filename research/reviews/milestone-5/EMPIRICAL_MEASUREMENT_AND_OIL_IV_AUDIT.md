# Empirical Measurement and Oil LP-IV Audit — Milestone 5 Independent Review

**Reviewer:** Claude · **Date:** 2026-12-08 · **Reviewed head:** `54f137f`

## 1. Summary

The oil case study **reproduces exactly**. Its central estimate is robust: an oil price rise raises headline CPI within about two quarters, by roughly 0.3–0.4 % per +10 % oil at h = 1. That size is in line with the literature.

Almost everything else the report claims *beyond* that estimate is not supported:

- **"OLS is confounded by global demand / IV eliminates the bias."** The naive OLS estimate lies **inside** the IV 95 % CI in every specification audited. IV and OLS are statistically indistinguishable.
- **"The INDPRO negative control passes."** The IV estimate for industrial production has a 95 % Anderson–Rubin set of roughly [−0.4, +2.1] % at h = 1. It cannot tell a supply shock (INDPRO falls) from a demand shock (INDPRO rises). An insignificant estimate is being read as zero.
- **"Core CPI unaffected / IV = 0."** The core CPI IV CIs are wide, about ±0.25 pp at h = 4. A zero is not established.
- **The h = 4 headline effect is fragile.** Under equal event weights, dropping 2022, or dropping Katrina + COVID + 2022, it becomes insignificant, with F between 4.7 and 20.
- **The instrument is weak at full sample** (F ≈ 10.0–10.8). It falls to F = 4–6 under equal weights, without 2022, or for 2000–2026.

The study is a competent applied exercise that confirms a known result. It does not establish the confounding story it is presented as demonstrating.

## 2. Reproduction

Script: `review_code/oil_iv_audit.py` → `outputs/oil_iv_audit.json`. It imports `build_case_study_dataset` and `run_lp_iv_horizon` unchanged.

All 6 outcomes × 7 horizons reproduce the committed `real_world_oil_case_study.json` to 4 decimals.

## 3. The instrument

`DATED_EXTERNAL_OIL_SUPPLY_EVENTS` has 19 quarters, each with a **judgment weight** between −1.5 and +1.5. The weights are not derived from measured barrels lost or added.

| Concern | Evidence |
|---|---|
| Weights are discretionary | Replacing them with ±1 signs drops F to **5.1** and makes the h = 4 headline insignificant (p = 0.15) |
| **Events chosen with knowledge of price outcomes** | The list contains episodes notable *because* prices moved (2018Q2, 2019Q3, 2023Q3). Selecting on the endogenous variable pulls IV towards OLS, which is what we observe (IV ≈ OLS) |
| 2005Q3 Katrina/Rita is a **US domestic** event | It hits US refining and US activity directly, so the exclusion restriction fails by construction. Dropping it moves h = 4 from p = 0.004 to p = 0.007, and the AR set now includes 0 |
| 2020Q1 coded as an OPEC+ price war (−1.25) | COVID dominates that quarter. Dropping 2020 **raises** F from 10.8 to **37**, so the coding fits poorly |
| 2022Q1–Q2 Russia/Ukraine | Moves gas, food, sanctions, defence spending and global uncertainty at the same time; exclusion is doubtful. Dropping 2022 gives F = 6.3, and h = 4 is insignificant (p = 0.13) |
| Lead placebo | Wald p = 0.071, lead coefficients +0.88 and +0.74. Close to failing; consistent with anticipation or selection |
| Contemporaneous IGREA as a control | IGREA_t responds to the same quarter's oil shock (it is partly built from shipping rates), making it a "bad control". Using lagged IGREA only, F = 17.4 and the estimates change little (h = 1: 0.44; h = 4: 0.40) |

## 4. Weak-IV-robust inference and robustness

Anderson–Rubin 95 % sets come from test inversion with the same HAC reduced form the developer uses. Effects are % per +10 % oil.

| Specification | Headline h = 1 (β̂, p, F, AR set) | Headline h = 4 (β̂, p, AR set) | Core CPI h = 4 (β̂, AR set) | INDPRO h = 1 (β̂, AR set) |
|---|---|---|---|---|
| Developer (full, weights, IGREA₀ + IGREA₋₁) | 0.43, 2e-5, 10.8, [0.28, 0.82] | 0.37, 0.004, [0.01, 0.64] | 0.06, [−0.43, 0.25] | 0.27, **[−0.38, 2.09]** |
| Equal ±1 weights | 0.39, 3e-4, **5.1**, [0.21, 1.39] | 0.27, **0.15**, [−1.79, 0.63] | −0.07, [−3, 0.19] | 0.09, [−0.67, 2.66] |
| Drop Katrina | 0.41, 3e-5, 10.1, [0.26, 0.81] | 0.33, 0.007, **[−0.08, 0.57]** | 0.04, [−0.53, 0.24] | 0.25, [−0.42, 2.16] |
| Drop 2020 | 0.39, <1e-5, **37.3**, [0.25, 0.57] | 0.35, 0.004, [0.10, 0.61] | 0.05, [−0.25, 0.24] | −0.10, [−0.47, 0.27] |
| Drop 2022 | 0.34, 6e-5, **6.3**, [0.19, 0.81] | 0.23, **0.13**, [−0.74, 0.49] | −0.08, [−1.73, 0.16] | 0.23, [−0.51, 3.0+] |
| Drop Katrina + 2020 + 2022 | 0.27, 1e-5, 21.2, [0.14, 0.40] | 0.17, **0.22**, [−0.23, 0.41] | −0.10, [−0.70, 0.15] | −0.26, [−0.86, 0.14] |
| Positive disruptions only | 0.45, 2e-4, 7.7, [0.25, 1.03] | 0.39, 0.024, [−0.09, 0.91] | 0.11, [−0.83, 0.37] | −0.60, [−2.71, 0.08] |
| 1990–2019 | 0.33, <1e-5, 28.3, [0.21, 0.50] | 0.37, 7e-5, [0.21, 0.59] | 0.03, [−0.21, 0.17] | −0.21, [−0.67, 0.20] |
| 1990–2007 | 0.26, <1e-5, 26.3, [0.17, 0.34] | 0.27, 3e-4, [0.08, 0.41] | 0.06, [−0.26, 0.21] | **−0.44, [−0.99, −0.16]** |
| 2000–2026 | 0.65, 0.001, **4.3**, [0.38, 3.0+] | 0.42, 0.19, unbounded | −0.05, unbounded | 0.79, unbounded |
| IGREA lag only | 0.44, 4e-5, 17.4, [0.28, 0.79] | 0.40, 5e-4, [0.16, 0.67] | 0.07, [−0.25, 0.26] | 0.35, [−0.49, 2.10] |
| No IGREA | 0.44, 7e-5, 15.6, [0.28, 0.82] | 0.42, 9e-4, [0.17, 0.75] | 0.12, [−0.18, 0.33] | 0.44, [−0.45, 2.47] |

"3.0+" means the set reaches the edge of the ±3 search grid.

**Robust:** headline CPI at h = 1 is positive in every specification, and its AR set excludes zero every time.

**Not robust:** headline at h = 4, and every "zero" claim.

**OLS inside the IV CI:** true in **every** row for headline and core. The only exceptions are INDPRO h = 1 in five rows (drop 2020; drop all three; positive only; 1990–2019; 1990–2007). In those rows the IV estimate turns *negative* while OLS stays positive, which is what the developer's story predicts. But that pattern appears only after dropping the developer's own event codings, or in pre-2008 data. It does not appear in the specification the report relies on.

**Multiple testing.** 14 of 42 outcome-horizon cells have p < 0.05; **9 survive Holm**: headline h0–h2, PPI energy h0–h4 and Michigan expectations h1. No core CPI, core PCE or INDPRO cell survives, at any horizon.

## 5. Comparison with the literature

| Study | Identification | Relation to this result |
|---|---|---|
| Kilian (2009, AER) | SVAR separating supply, aggregate demand and oil-specific demand | Supply disruptions explain little of oil price variation and have small, transitory effects. Consistent with a short-lived headline effect, not with sizable core effects |
| Baumeister & Hamilton (2019, AER) | Bayesian SVAR with informative priors on elasticities | Supply shocks matter more than in Kilian. Does not settle the demand-confounding question this study claims to settle |
| Känzig (2021, AER) | High-frequency oil-futures surprises around OPEC announcements | Supply news raises consumer prices and **lowers** industrial production. About +0.3 pp headline CPI inflation within a year per 10 % real oil price rise (FRBSF Economic Letter summary). This study's h = 4 estimate (0.37) is similar, but its INDPRO response does **not** show the Känzig sign, except pre-2008 |

The case study matches established magnitudes for headline CPI. It adds no information beyond Känzig's (more credibly identified) estimates. The INDPRO response that would distinguish supply from demand is the part this design cannot pin down.

## 6. Measurement repairs (non-oil)

| Repair | Assessment |
|---|---|
| **FYGFDPUN** (debt held by the public) replacing gross debt | Correct direction: it removes about 25 pp of GDP of intragovernmental holdings, and the units are correct (millions/1000 → billions, divided by GDP SAAR). But for **fiscal-valuation (FTPL)** questions, debt held by the public still includes **Federal Reserve holdings**. The consolidated Treasury + Fed liability to the private sector is FYGFDPUN − FDHBFRBN. M6 fiscal work needs that series, plus maturity structure |
| NIPA transfers separated | Sound; transfers were 115 % of the 2020Q2 primary deficit |
| Fixed-regime benchmark fix (VAR2 stale lags) | Sound |
| Recursive SPF SDs | Sound. 80 % coverage is 79 % (h1) and 71 % (h4) with n = 24, so intervals remain too narrow at h4 |
| Fiscal timing-placebo battery, 2020–2025 | Conclusion ("does not rescue an observational fiscal effect") is appropriately negative. But with **n = 24 OOS quarters**, the test has almost no power: a deficit-lag-5 "placebo" gaining 3.7 % (p = 0.11) is noise. This is a non-result, not evidence against fiscal effects |
| Cross-country fiscal = MEASUREMENT_INADEQUATE | Honest and correct |
| Layer A reliability via a secondary proxy | Brent vs WTI (r = 0.976) "validates" an oil-price measure with another price of the same commodity. This is the G05 failure: the wrong concept validated by the same concept. It says nothing about whether Brent measures an *exogenous supply* shock |

## 7. Reproduce

```bash
cd /Volumes/projects/formal_economics
research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/oil_iv_audit.py
```

Sources for the literature comparison: [Känzig (2021) AER](https://www.aeaweb.org/doi/10.1257/aer.20190964); [FRBSF Economic Letter on oil supply disruptions](https://www.frbsf.org/research-and-insights/publications/economic-letter/2026/09/effects-of-oil-supply-disruptions-on-oil-exporters-importers/).
