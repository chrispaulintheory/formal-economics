# Milestone 6 sealed blind suite: public hash commitment

Committed to the repository before the frozen engine was run on the sealed suite (2026-12-08).
The suite, its generator, the answer key and the full pre-registration are stored outside this
repository and are not disclosed. This file lets anyone verify later that none of them changed after
the engine was run.

| Object | Identifier |
|---|---|
| Engine under test | commit 65d51df, git tree `research/milestone-6` = 0dc13f8368dd52a4084be8b9a70f56b06661d685 |
| Engine interface | `research/milestone-6/scripts/run_m6_blind_interface.py` (audit / design / update), PYTHONHASHSEED=0 |
| Full pre-registration (private) | SHA-256 df1c71d2255db8d6def7d5b027c4cfab173cea869c05c54855f292be9946eea4 |
| Generator | SHA-256 62de71ec02548c34db12ca11fe16f4d9825711ec58e9e2eb9796fef8f47fda0a |
| Runner (never reads keys) | SHA-256 8dbc2561a928a2c5a1c92851870afdea1770efc4b3f0c807c4d6e4aea0423c13 |
| Scorer | SHA-256 a3e1966a8463c3075f630fe60e4fc8a32ac3725b702b9cc05ab2384e8268f190 |
| Generator sanity check (textbook estimators only) | SHA-256 0858ec27c21c00f109747a3491595c1f35865c0dfffc04bd8c4e4b11e03be351 |
| Answer key | SHA-256 a26f16e240e80cf54ffe49c2321c5722e61dc5c318cff119957f677e3d8cf46a |
| Seed and salt file | SHA-256 c166dfefc6661db2b94d0ebc4d363a2d3b6ae6a4b00b7250bf751676611e6d50 |
| Manifest of all 1,410 sealed input files (sorted `shasum -a 256` listing) | SHA-256 a4f8e63a987d75b7f06abddd4bc321a3f7a4ea5330c7fc472c05ff543e4ef88d |

Size: 390 audit instances in 26 families (valid, detectably invalid, undetectably invalid, not identified,
interface limits) and 120 experiment-design worlds in 12 families (in-library, assumption failure, robustness,
truth outside library, unresolvable, hypothetical-only). Instance ids are salted hashes; variable names are
neutral (x, y, z1, w1, ...); option ids and hypothesis order are shuffled.

Aggregate success bars (family composition withheld): Part A has 9 bars (valid identification >= 0.85,
false negligibility <= 0.05, TOST negligibility >= 0.75, detectable-violation detection >= 0.85, unsupported
promotion <= 0.10, unverified tag on undetectable violations = 1.00, abstention when not identified >= 0.90,
95% CI coverage in [0.85, 0.99], false contradiction <= 0.10). Part B has 8 rate bars plus 4 information-gain
comparisons computed with the reviewer's own Bayesian model against random, more-observational-data,
point-separation and uncertainty heuristics and a true-world oracle.

One pre-run revision is disclosed in the private pre-registration (the design worlds' baseline data were made
observationally equivalent across rival hypotheses after a mock run of the scorer; no engine output existed).
