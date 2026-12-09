# Känzig (2021) Oil-Supply-News Replication and Oil Discrimination: Audit

**Headline.**
- Gemini's proxy-SVAR is an **approximate replication**, not the "exact reproduction" its report claims.
- The reviewer independently re-estimated it from the raw official files, and it reproduces the published headline results closely: first-stage F 22.8 vs 22.67 published; peak US industrial production −0.96% vs −1.0%; peak CPI +0.42% vs +0.4% per 10% oil-price shock.
- Gemini's "F = 12.34 falling to 7.92" is the **heteroskedasticity-robust** F (published robust F: 10.55), not the conventional F, and the report does not say so.
- The post-2020 weakening of the robust F is mostly a 2020–21 phenomenon. Censoring the proxy over 2020M3–2021M12 restores a robust F of 11.4. The conventional F stays above 20 in every sample.
- The oil supply-versus-demand "experiment design" ranks hand-assigned structural models. It does not derive distinguishing predictions.

## 1. Provenance (§16)

| Item | Finding |
|---|---|
| Source | Känzig (2021, AER 111(4)); official repository `github.com/dkaenzig/oilsupplynews` (CC BY 4.0) |
| File hashes | Recomputed SHA-256 of `README.md`, `VARdata.xlsx`, `oilSupplyNewsShocks_2017M12.xlsx` and `oilSupplyNewsShocks_2025M12.xlsx` match Gemini's manifest exactly |
| Proxy series | monthly "Oil supply surprise series" (PC1 of WTI futures surprises on OPEC announcement days; zero in other months and before 1983M04), consistent with the paper's censoring |
| Macro data vintage | `VARdata.xlsx` is the **current** vintage running to 2025M12, so the "1975–2017 AER baseline" uses revised IP, CPI and inventory data, not the 2017 vintage. Exactness is unattainable from these files. |
| Published reference | The reviewer used Känzig's working-paper version (MPRA 106249, Nov 2020), Table 1 and §4.2: VAR 1974M01–2017M12, 12 lags, six variables in logs; proxy 516 observations; F = 22.67, robust F = 10.55; peak responses per +10% real oil price: oil production −0.7, inventories +1.2, world IP −0.6, US IP −1.0, US CPI +0.4; 68/90% moving-block bootstrap (block 24, 10,000 reps). The AER version was not separately consulted. |

## 2. Specification comparison

| Element | Känzig | Gemini (`run_kaenzig_proxy_svar`) | Consequence |
|---|---|---|---|
| VAR sample | 1974M01–2017M12 | 1975M01–2017M12 (drops 1974 by `dropna` on the proxy) | minor |
| Lags, variables, normalisation | 12; six variables in log levels; +10% real oil on impact | same | — |
| Real oil price | WTI deflated by US CPI | `ln_real_oil` built the same way | — |
| First stage | conventional F (and robust F) | HC1 robust F only, labelled "F" | **misleading**: 12.34 is a robust F; the conventional F is 22.5 |
| Bands | moving-block bootstrap, block 24 | Rademacher wild bootstrap, 400 reps | different and usually narrower under serial dependence |
| LP-IV | LP on the VAR-identified shock | LP-IV on the raw proxy with HAC errors and AR sets | a related alternative, reported separately |

## 3. Independent re-estimation

Code: `review_code/oil_independent_proxy_svar.py`, written from scratch without engine code. It uses a moving-block bootstrap (block 24, 300 reps). Output: `outputs/oil_independent_proxy_svar.json`.

```bash
research/milestone-5/.venv/bin/python research/reviews/milestone-6/review_code/oil_independent_proxy_svar.py research/milestone-6/data/raw/kaenzig research/reviews/milestone-6/outputs/oil_independent_proxy_svar.json --boot 300
```

| Specification | F (conv.) | F (HC1) | Peak US IP | Peak CPI | Peak oil production | Peak inventories | Peak world IP |
|---|---|---|---|---|---|---|---|
| **Published** (1974–2017, p = 12) | 22.67 | 10.55 | −1.0 | +0.4 | −0.7 | +1.2 | −0.6 |
| Reviewer baseline 1974–2017, p = 12 | 22.77 | 11.89 | −0.96 | +0.42 | −0.58 | +0.92 | −0.44 |
| p = 6 | 21.31 | 9.22 | −0.88 | +0.41 | −0.46 | +0.93 | −0.31 |
| p = 24 | 22.19 | 12.42 | −0.61 | +0.34 | −0.54 | +0.56 | −0.32 |
| Gemini's sample, 1975–2017 | 22.51 | **12.34** (= Gemini's reported F) | −0.93 | +0.41 | −0.59 | +0.83 | −0.41 |
| Pre-Covid 1974–2019 (2025 proxy vintage) | 19.88 | 10.30 | −0.95 | +0.43 | −0.56 | +0.96 | −0.41 |
| Full 1974–2025 | 20.68 | **8.00** | −0.95 | +0.61 | −0.67 | +0.97 | −0.59 |
| Full, proxy censored 2020M03–2021M12 | 21.60 | 11.37 | −0.71 | +0.53 | −0.48 | +1.00 | −0.37 |

Gemini's IRF point estimates are close to the reviewer's for the same sample. For example, Gemini's CPI at h = 12 is +0.410 and the reviewer's CPI peak is +0.412. The robust F matches exactly (12.34). Gemini's narrower bands come from its wild bootstrap.

**Classification: approximate replication**, with the qualitative results confirmed:
- oil price up;
- production falls with a lag;
- inventories rise;
- US IP falls by about 0.6–1.0%;
- CPI rises by about 0.35–0.45% per 10% oil shock.

Inventories and world IP are 25–30% smaller than published, consistent with data revisions and the different sample start.

## 4. Post-2020 weakening (§16)

Gemini reports the first stage falling to F = 7.92 over the full sample and collapsing to 1.52 for 2020–2025 alone (monthly LP-IV), and labels the instrument `SENSITIVE_TO_SPECIFICATION`.

- The reviewer reproduces the full-sample robust F of 8.0. But the conventional F is 20.7, and censoring the 2020M03–2021M12 proxy values restores a robust F of 11.4. The robust-F fall reflects a few high-leverage pandemic-era months interacting with heteroskedastic residuals. It is not a general loss of relevance.
- The 2020–2025 subsample has about 70 months and few announcements. An F of 1.52 there is uninformative, and must not be read as "no effect".
- Gemini's report does correctly avoid calling imprecise post-2020 responses zero.

## 5. Which oil causal conclusions survive

| Conclusion | Status |
|---|---|
| A +10% oil-supply-news shock raises US headline CPI (about +0.4% within a year) | **survives**: every specification and lag length, and with or without 2020–21 |
| US industrial production falls (about −0.6 to −1.0% at 1–2 years) | **survives** in the VAR; LP-IV versions are imprecise |
| Oil production falls with a lag; inventories rise | survives qualitatively; magnitudes below published |
| Core CPI responds | **not established** (AR sets include zero); not evidence of zero |
| Post-2020 effects are larger (CPI +0.61) | suggestive only; sensitive to the 2020–21 months |
| Inflation-expectations responses | Gemini's report does not establish any expectations-channel result. Its exclusion assumption ("via oil prices/expectations") is correctly marked untestable. |
| The instrument is uncontaminated by demand information | untestable here; Känzig's heteroskedasticity-based robustness is not reproduced by Gemini |

## 6. Oil supply versus global demand: who supplied the predictions? (§17)

`build_oil_competing_hypotheses` encodes three linear SCMs with **hand-assigned coefficients**, for example `z_opec_hf → p_oil` 0.75 and `z_opec_hf → oil_prod` −0.35, with noise SDs around 0.6–0.7 and small prior SDs. The engine then ranks candidate observation sets by EIG with **no data** (`observational_data=None`).

| Prediction source | Share |
|---|---|
| Derived from an explicit economic model | none (no model of optimising agents or market clearing) |
| Estimated from data | none |
| Taken from published research (in sign) | yes: the signs follow Kilian (2009), Baumeister–Hamilton (2019) and Känzig (2021) |
| Manually assigned magnitudes | all |

The top-ranked option observes every distinguishing variable jointly, and ranks top mechanically, because it nests the other options' variables. Gemini's own file says this is a retrospective reconstruction demonstrating internal coherence, not discovery. That disclosure is accurate and should be kept.

The SCMs fix the signs that distinguish supply from demand. Under alternative parameters, for example a precautionary-demand shock that raises inventories and lowers world IP, the "supply" and "speculative demand" models can produce the same signs on (p_oil, oil_stocks, world_ip). The ranking would then depend on the assumed magnitudes.

The recommended observations are all feasible: they are the variables already in Känzig's VAR.
