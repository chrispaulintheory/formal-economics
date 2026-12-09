# Amendments and deviations (logged after the sealed runs; no criterion was changed)

1. **Count in the public commitment (descriptive only).** `SEALED_SUITE_COMMITMENT.json` gives `block_A_datasets: 7000`. The true count is 7,250 (39 families). The hash commitments are unaffected, and the reported counts use the true value.
2. **C1 threshold artefact.** The engine rounds posteriors to 5 decimals and renormalises a rejected duplicate's prior, which can change the 5th decimal. EXACT_DUPLICATE therefore "fails" C1 (≤ 1e-6) in 3/30 probes, even though 30/30 duplicates were rejected and the maximum change was 1e-5. This is reported as a preregistered FAIL, with that explanation attached.
3. **CW ≤ 5% criterion on valid-design families.** For a perfectly calibrated 95% interval, CW equals the miscoverage rate (about 5%), so this criterion fails roughly half the time by chance. It was a design flaw in the preregistration. The failures are reported as preregistered. Separately, an independent textbook 2SLS run on identical data reproduces the engine's β exactly and gives the same coverage, so these are not engine defects.
4. **Block B ENGINE policy.** When the status is `RECOMMEND_VALIDATE_ASSUMPTIONS_BEFORE_DISCRIMINATION`, the recommended experiment is to be validated first, not run as-is. The preregistered ENGINE policy ran it directly. TOP_RANKED is reported alongside it as the interpretation-faithful alternative.
5. **Exploratory analyses, not preregistered and labelled as such:**
   - coverage conditional on a SUPPORT verdict
   - covariance-equivalence detectability analysis for Block E
   - EIG oracle comparison on the Block-B library
   - CLI-vs-API agreement on 20 sampled reps
   - PYTHONHASHSEED=42 replication
6. **Scorers written after the runs.**
   - `suite_code/score_block_a.py`, `suite_code/score_block_bce.py` and `suite_code/inadequacy_equivalence_check.py` were written *after* the frozen runs completed. They are not covered by the hash commitment, and `verify_sealed_commitment.py` excludes and lists them.
   - They implement the metric definitions and pass/fail thresholds of PREREGISTRATION §1–§5 as written. No threshold or metric definition was changed after seeing results.
   - The raw run outputs (`runs/`) are kept, so anyone with sealed access can rescore them with different code.
