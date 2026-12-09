# Experiment Design and Sequential Learning Audit — Milestone 7

Scope: brief §15–§17.
- independent EIG verification
- assumption-aware selection against baselines, including misspecified p_holds
- sequential learning

Code:
- `review_code/eig_audit.py` (output `outputs/eig_audit.json`, `outputs/eig_audit.log`)
- `review_code/eig_blockB_library_check.py` (output `outputs/eig_blockB_library_check.json`)
- sealed Blocks B and C (`SEALED_BLIND_VALIDATION_RESULTS.md` §3–4)

## 1. Independent EIG oracle
The oracle is written from scratch and imports no engine code:
- I(H;Y) for linear-Gaussian SEM hypotheses with Gaussian edge priors, plus an optional assumption-failure mixture with a random violation edge (the same violation model the engine declares).
- Estimated by nested Monte Carlo with M=3000 inner and N=3000 outer draws, using sufficient statistics so that every likelihood is exact.
- Oracle precision is about ±0.01 bits. Its own inner-MC bias is −0.002 bits at zero and is probably slightly negative near the 1-bit ceiling.

The engine was run at its defaults (48 outer × 40 inner) over 5 seeds.

| Case | Oracle bits | Engine mean (sd over 5 seeds) | Engine-reported SE (median) | Verdict |
|---|---:|---:|---:|---|
| Identical hypotheses | 0 | 0.000 (0) | 0 | ✔ via the signature shortcut |
| Same hypothesis, latent renamed | 0 | 0.004 (0.008); one seed 0.018 | 0.032 | ≈✔ (no shortcut: a different signature forces MC) |
| Same hypothesis plus explicit zero edge | 0 | 0.000 | 0.031 | ✔ (by the clamp) |
| Near-identical (b_pq −0.50 vs −0.47) | 0.009 | 0.000 (clamped) | 0.048 | ✔ within noise |
| Markov-equivalent p→q vs q→p, no prior | 0 | 0.000 | 0 | ✔ |
| Markov-equivalent, with edge priors | 0.117 | 0.185 (0.056) | 0.067 | biased upward by about +0.07 |
| Distinct, n=30 / 100 / 300 | 0.588 / 0.904 / 0.987 | 0.616 (0.075) / 0.904 (0.073) / 0.999 (0.002) | 0.105 / 0.027 / 0.000 | Unbiased on average, but **seed sd 0.07–0.08 bits**, and the reported SE is often far below the actual spread |
| Unequal prior 0.9/0.1 | 0.418 | 0.404 (0.045) | 0.132 | ✔ |
| Same pair, reversed hypothesis order | 0.913 | 0.930 (0.038) | 0.032 | For a fixed seed the value changes by up to 0.15 bits when the order is reversed (the outer stratification follows list order). The docstring claims "invariant to hypothesis ordering/relabeling". |
| Duplicate pair plus a third hypothesis | 0.836 | 0.825 (0.077) | 0.070 | ✔ on average |
| Measurement degraded (rel 0.4) | 0.661 | 0.703 (0.081) | 0.107 | ✔ on average; monotone in reliability |
| Intervention do(p) | 0.989 | 1.000 (0) | 0 | ✔ (near the ceiling) |
| **Robust EIG**, p_hold 0.6, violation z→q ~ N(0, 0.6²) | **0.824** | **0.714 (0.101)** at defaults; 0.786 (0.060) with 400 inner draws | 0.029 | Biased downward about 13% at defaults; converges as inner draws grow |
| Robust EIG, p_hold 0.9 | 0.890 | 0.872 (0.083) | 0.029 | ✔ on average |

**On the reviewer's Block-B library**, at the sealed-spec configuration of 36 outer × 30 inner, seeds 1–3:

| Experiment | Oracle | Engine (3 seeds) | 96×200 draws |
|---|---:|---|---|
| E2 nominal | 0.703 ± 0.021 | 0.94, 0.85, 0.95 | 0.76, 0.60, 0.77 |
| E3 nominal | 0.800 ± 0.021 | 0.96, 1.01, 0.95 | — |
| E4 robust (p_hold 0.6) | 0.399 ± 0.020 | 0.32, **0.00**, 0.06 | 0.29, 0.27, 0.37 |

On the sealed worlds themselves, robust EIG for E4 was **exactly 0 in 48.6%** of designs.

**Conclusions on EIG:**
1. **The common-random-number shortcut only forces equality on matching signatures.** The exact 0.000 for identical hypotheses comes from `all_identical` (signature equality); CRN would also give 0, but the shortcut decides first. Observationally identical but differently *written* hypotheses (a renamed latent, an added zero edge) fall through to MC and are rescued by the `nom < 0.015 and nom < 1.5·se` clamp, imperfectly: one seed gave 0.018 bits.
2. **The estimator is consistent but not "unbiased" in the sense the documents claim.**
   - At the default draw counts it carries finite-sample bias: nominal EIG is biased *upward* by 0.15–0.25 bits on a 3-hypothesis, 3-observable library, and robust EIG *downward*.
   - Seed-to-seed sd is 0.07–0.10 bits, comparable to the gaps between candidate experiments.
   - The reported MC SE understates the actual seed spread.
3. **The robust-EIG collapse to 0 is a clamp artefact.** A negative MC mean, which is the nested-MC bias of the poorly integrated violation branch with 30 draws, is clamped to `max(0, ·)` and then read as "uninformative". This mechanically disqualifies IV-type experiments.
4. **The milestone-6 defect is resolved:** identical hypotheses no longer receive 0.03–0.25 bits (M6-R09). The replacement still needs adaptive precision (draws until the SE is below a tolerance), an SE that reflects the actual variability, and a "statistically indistinguishable" status instead of a silent clamp to zero.

## 2. Assumption-aware experiment selection (sealed Block B, 320 worlds)
See `SEALED_BLIND_VALIDATION_RESULTS.md` §3 for the full table.

- **Selection beats meaningful alternatives:**
  - ENGINE minus RANDOM log score: +0.237 [0.158, 0.312]
  - TOP_RANKED minus NOMINAL-EIG: +0.048
  - ENGINE minus MORE_DATA and minus CHEAPEST: more than +0.45
  - ORACLE remains +0.25 above TOP_RANKED
- **Misspecified p_holds** (overconfident 0.95 against a true failure rate of 0.7, or an unknown violation pathway k→z):
  - No confidently wrong update occurred under any policy evaluated with the engine updater.
  - The ranking placed E3/E2 above E4 (TOP_RANKED picked E4 in 3 of these 80 worlds).
  - The engine's *recommendation* in those worlds was **"hypothetical only, no feasible experiment" in 80/80**. That is over-abstention. Running the top-ranked feasible experiment instead gave a mean log score of −0.53 (overconfident) and −0.42 (unknown pathway), against −0.94 and −0.69 for random selection, with zero confident errors.
- **Protection mostly comes from the updater.** After E4 in IV-failure worlds the engine updater was ≥ 0.9 confident in 0/111 cases. A naive Bayes updater on the same data was confidently wrong in 8.2% of ENGINE-policy worlds. The mixture likelihood is the component that delivers the M6-R10 repair.
- **Validate-first recommendations** (113/320) are sensible where E4's exclusion really fails 40% of the time. They are inert, though: no validation experiment exists in the candidate set, and the engine does not say what to run.

**Answer:** selection is useful against random, more-data and cheapest baselines, and modestly better than nominal-EIG ranking. It stays safe under misspecified p_holds, mainly through the updater. Its *recommendation layer* is over-conservative, and its EIG numbers are too noisy and biased to justify fine distinctions between experiments.

## 3. Sequential learning (sealed Block C, 390 probes)

| Requirement | Result | Classification |
|---|---|---|
| Exact duplicate rejected | 30/30 rejected (posterior moves ≤ 1e-5 from 5-decimal rounding) | Resolved |
| Same rows re-ordered | **accepted as new evidence in 30/30**; median posterior shift 0.130, entropy 0.95 → 0.41 | **Superficial** |
| Same data, new experiment id | **accepted 30/30**; shift 0.130 | **Superficial** |
| One value changed by 1e-3 | **accepted 30/30**; shift 0.109 | **Superficial** |
| Each row duplicated within one delivery | posterior differs from the deduplicated rows by a median of 0.068 (max 0.37) | Not handled |
| Two noisy measurements of the same latent rows | entropy 0.94 → 0.51, treated as independent | Not handled |
| AR(0.9) rows | N_eff ≈ 8 for n=200; 0/40 confident | **Resolved** |
| Out-of-library truth | 22.5% confidently wrong; inadequacy labelled "incorrect parameter values" (a *resolved* nuisance cause) in 37/40 | Unresolved (M5-R13) |
| Invalid intervention (spillover) | 30% confidently wrong | Unresolved |
| Regime switch | 30% confident and unflagged | Unresolved |
| Measurement changed mid-stream | 10% confidently wrong; noise-scale flagged 30/30 | Borderline |

**Mechanism.** `_data_fingerprint` hashes the experiment id, the column names, and the values rounded to 6 decimals, in row order. Any permutation, relabel or jitter defeats it. Deduplication needs content-level provenance such as row-set hashing, overlap detection and declared source identities. A cryptographic hash of one serialization cannot provide that.

**Also inspected (not sealed):**
- When structural inadequacy or assumption failure is favoured, the updater rescales log-likelihoods to a maximum span of 0.45 ("mixture tempering"). That is an ad hoc confidence cap, not a likelihood, and it is not disclosed in the verdict.
- Nuisance-only inadequacy gets a fixed 0.5× tempering.
- The update's default scope is `empirical_observed`, the same issue as W14.

## 4. Smallest corrections
1. **EIG:**
   - Add adaptive MC with a target SE.
   - Report an SE that reflects actual seed variability, or repeat the computation over several seeds.
   - Replace the `max(0, ·)` clamp with an explicit "indistinguishable from zero" status.
   - Make outer stratification order-invariant.
2. **Recommendation:** when no experiment passes the robust-power gate, recommend the best feasible experiment *with* its power, instead of "hypothetical only".
3. **Deduplication at content level.** Use an order-invariant row-multiset hash plus near-duplicate detection on sufficient statistics, keyed to a declared data source, not to the experiment id.
4. **Disclose the mixture tempering** in the verdict, or replace it with a properly specified likelihood.
