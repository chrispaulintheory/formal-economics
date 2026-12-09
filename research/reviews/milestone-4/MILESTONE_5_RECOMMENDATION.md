# Milestone 5 Recommendation

## The demonstrated problem

Milestone 4 built a reproducible, leak-free forecasting tournament. The review shows that its
scientific bottleneck is **not estimation sophistication**. It is three related failures:

1. **The engine cannot tell a cause from a predictive proxy.** In blind worlds F1 and F2 it
   "recovered" wage conflict 8/8 and fiscal valuation 7/8 when those variables were non-causal
   proxies for a hidden shock. It calls pure noise a "missing mechanism" 16/16.
2. **The key variables do not measure the concepts.** The cross-country "primary surplus" is a
   GDP-denominator and inflation artefact (UK swings from +58% to −85% of GDP in 2020). The US debt
   series includes intragovernmental holdings. "Expected future surpluses", which are FTPL's actual
   object, are not measured anywhere. The FTPL signal survives a one-year timing placebo.
3. **The data have about one informative episode.** There are 24 overlapping origins, 0 of 583 tests
   survive multiple-testing correction, six economies behave like about two (PC1 = 67%), and the
   discovery screen cannot find an injected effect as large as the residual noise.

None of these is solved by better estimation of the same variables on the same episode.

## Is Kalman or Bayesian state-space estimation the answer? No, not as the primary objective.

A state-space model would estimate latent expectations, the natural rate and trend inflation
jointly. That is more coherent than the current single-equation fits, and it would remove the
hard-coded 0.60/0.15/0.25 expectations recursion (C6). But:

* It does not address confounding. A Kalman filter fed a non-causal fiscal proxy will estimate a
  coefficient on it just as confidently.
* It does not create information. One 2021–2022 surge remains one episode. Priors would substitute
  for the missing data, which is precisely how schools talk past each other.
* The matched-twin tests show the current structural layer **loses** to OLS twins with the same
  variables. Adding estimation sophistication to a layer that adds no value is not progress.

Revisit state-space estimation once measurement and identification are fixed, as a tool for
measuring latent expectations against survey and market data, not as the milestone goal.

## Primary objective

> **Make mechanism claims falsifiable: separate causal identification from forecast improvement,
> starting with the fiscal channel, and gate every empirical claim on passing independent blind
> controls.**

The fiscal channel goes first because it is where the schools disagree most (MMT, FTPL, NK), where
M4's headline signal sits, and where better measurement is available.

## Bounded experiments (each has a pass or fail criterion fixed in advance)

### E1 — Blind-control gate (prerequisite, about 1 week)
* A third party (or a reviewer session that never sees the engine code) writes a sealed suite of at
  least 150 worlds. It should extend this review's A–G, adding lag misspecification,
  regime-switching nulls, and confounders for every mechanism family.
* Redesign the engine's decision rule so that "recovered" requires **out-of-sample stability across
  a structural break, plus failure of a proxy-placebo**, and not just a forecast gain. Make
  "inadequate" relative to an ARMA baseline rather than an absolute OOS R² threshold.
* **Pass standard (unchanged from this review):** ≥ 75% correct recovery on identifiable worlds and
  ≤ 10% false identification on D–G. No empirical mechanism claim is made by an engine that has not
  passed.

### E2 — Fiscal measurement rebuild (about 1–2 weeks)
* US: debt **held by the public** (FYGFDPUN), split transfers to persons from government purchases
  (NIPA), CBO baseline-projection vintages as a measured **expected** surplus path, and market-value
  debt with maturity structure (Hall–Sargent style).
* Cross-country: OECD or IMF quarterly general-government primary balances in place of
  debt-implied ones. Drop EA from sovereign-fiscal tests, or use member states.
* **Standard placebo battery** for every fiscal regressor: a 4- and 8-quarter lag shift, a lead
  shift, and permutation within year. A mechanism is credited only if it beats its own placebos.
* Pass: a fiscal measure that beats its placebos *and* its OLS twin, out of sample, in at least two
  independent episodes. Otherwise M7 and M6 are recorded as "not identifiable with current data".

### E3 — Distinctive-implication tests via policy variation (about 2 weeks)
Test what *only* one theory predicts, not which one forecasts better:
* **FTPL:** with long-maturity debt, an unbacked fiscal expansion lowers long bond prices and raises
  inflation *together*, holding monetary policy fixed. Use local projections on identified fiscal
  news (CBO projection revisions; dated legislative events such as CARES, ARP and the UK 2022
  mini-budget) and the response of long yields, break-evens and inflation.
* **MMT and demand transfers:** inflation responds more to transfers when capacity is tight. Use
  TCU and sectoral bottleneck data, not unemployment-squared.
* **NK and expectations:** survey and market expectations move *before* realised inflation after
  monetary news (high-frequency monetary shocks).
* Pass: each test has a pre-registered sign and magnitude band. A result outside the band counts
  against the theory's operationalisation and is logged in the evidence register as such.

### E4 — Twin-matched crediting rule (about 2 days, then permanent)
Every reported structural gain must be compared with an information-matched statistical twin (same
variables, lags, bounds and anchoring). Structure is credited only for the margin over the twin.
Reuse `review_code/matched_benchmarks.py`.

### E5 — Discriminating prospective register v1.1 and automated scoring (about 2 days)
* Keep v1.0.0 untouched. Score it with `review_code/score_prospective.py` into the append-only
  ledger at each first-release date (first US h=4 score in November 2027).
* Register v1.1 only for model pairs whose point forecasts differ by more than one predictive SD
  (for example survey- versus adaptive-anchored expectations), plus E3's sign predictions for
  dated fiscal events.

## What Milestone 5 should **not** do
* Add more mechanisms, models or countries before E1 passes.
* Tune thresholds on this review's blind worlds, which are now development data.
* Report any mechanism as supported on the basis of conditional-mode forecasts that use realised
  future regressors.
