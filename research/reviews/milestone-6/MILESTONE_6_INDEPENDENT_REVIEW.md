# Milestone 6: Independent Scientific Review

Reviewer: Claude. Scope: commits `9503e31` → `4fb3f4c` → `4325f77` → `c3b54be` → `65d51df`. Gemini's implementation and reports were not modified. Review artefacts live in `research/reviews/milestone-6/`; sealed answer keys are outside the repository.

## Verdict: **REVISE**

Milestone 6 contains one genuine capability. The Bayesian experiment designer computes expected information gain essentially correctly. In fresh blind worlds it chose experiments that beat random choice, more observational data and simple heuristics, and it matched a true-world oracle *when the truth was inside its model class*.

The milestone's central claim is an assumption-aware causal engine that challenges supplied assumptions. That claim **fails fresh independent blind validation** (10 of 17 pre-registered bars), for identifiable implementation and methodological defects, not threshold choices:
- controls lagged by one period;
- weak, measurement-error and feedback designs labelled contradicted;
- a vacuous Z3 "graph-specific" certificate;
- a supplied graph recorded as verified;
- a misspecification flag that cannot tell missing mechanisms from wrong noise scales;
- an experiment designer that ignores whether an experiment's own assumptions hold.

The reported 11/16 → 14/16 improvement comes from changes to the scenario generator. The Känzig study is an approximate replication, which the reviewer confirms independently, not an exact one. No new economic hypothesis has been generated.

## 1. Reproduction (§3)

| Item | Status | Detail |
|---|---|---|
| `verify_all.sh` (fast) | **reproduced** | M6 18/18, M5 16/16, M4 4/4; register `0210958` integrity ok; self-test 84/84 |
| `FULL=1` in a clean worktree of `65d51df` | **reproduced** (after symlinking the M4 venv the script expects) | about 35 s |
| v6.1.0 synthetic evaluation (14/16) | **reproduced in pass count**, not bit-for-bit | 122 of 6,239 values differ; caused by `PYTHONHASHSEED`; pass count stable for hash seeds 0–4 |
| v6.0.0 synthetic evaluation (11/16) | **reproduced** (worktree `4fb3f4c`) | — |
| Assumption audit, certificate, TOST and compiler tests | **reproduced as tests**; adversarially re-tested | see the assumption and certificate audit |
| BOED selection, sequential updates, missing-mechanism results | **reproduced**; re-tested on fresh worlds | see the experiment design audit and sealed results |
| Oil study | **reproduced in pass count, approximately in values** | 44 of 7,446 values differ (hash-seed order); reviewer's independent proxy-SVAR confirms the headline numbers |
| Fiscal design exercise | **reproduced** | ranks 2 and 3 swap across runs |
| Prospective register | **intact** | `git diff 0210958 HEAD` on the register files is empty; scorer tests pass |
| Inspected but not independently executed | M5-R09 compiler internals beyond regression tests; scorer behaviour on real 2027 releases (not yet available) | — |

Environment: Python 3.13.12 (`research/milestone-5/.venv`), `MPLCONFIGDIR=/tmp/mpl-cache`; worktrees under `/Volumes/projects/formal_economics_m6_worktrees/`.

## 2. Findings by area

- **M5 resolutions:** 9 fully resolved (mostly documentation or test-level), 6 partially resolved, 1 acknowledged but unresolved, 1 superficially resolved, 1 replaced by a new defect. See `MILESTONE_5_RESOLUTION_AND_PROTOCOL_AUDIT.md`.
- **Protocol:** the generator change alone is worth +4 criteria; the engine change is worth +1 or 0. The v6.1.0 C2 change turned a correctly detected confounder into an undetectable one and scored the engine's wrong answers as success.
- **Sealed blind suite:** 10/17 bars. See `SEALED_BLIND_VALIDATION_RESULTS.md`.
- **Ontology, dependency graph and certificates:** the vocabulary is good. The graph is descriptive rather than inferential, and its "essential assumption" output is corrupted by truncation at 32 sets. The Z3 step is a tautology; graphical checks are real. See `ASSUMPTION_AND_CERTIFICATE_AUDIT.md`.
- **Empirical tests and TOST:** the tests detect real violations, but low power, weak instruments and small samples are treated as contradiction, and contradiction is irreversible. TOST is correct; the default margin is data-dependent.
- **BOED and sequential learning:** EIG is correct up to an upward bias for near-identical hypotheses (up to 0.25 bits). The likelihood is iid Gaussian with known noise; required assumptions are ignored; the misspecification flag is non-specific. See `EXPERIMENT_DESIGN_AND_SEQUENTIAL_LEARNING_AUDIT.md`.
- **Oil:** approximate replication; Gemini's "F" is a robust F; the post-2020 weakening is mostly 2020–21. See `OIL_SHOCK_REPLICATION_AUDIT.md`.
- **Fiscal and language:** the fiscal conclusion is built into hand-assigned structure; the language readings are hand-authored, with an exact-match comparator. See `ECONOMIC_DISAGREEMENT_AND_FISCAL_DESIGN_AUDIT.md`.

## 3. Novelty classification (§22)

| Achievement | Classification |
|---|---|
| TOST, Anderson–Rubin sets, Hansen J, Cinelli–Hazlett, Conley–Hansen–Rossi | established econometric methods, implemented |
| BOED nested Monte Carlo EIG for linear-Gaussian SCMs | established method; **successful software implementation** that survives blind testing in-library |
| Assumption ontology and dependency graph | software organisation; methodology improvement in intent, not yet operational |
| Graphical identification checks in certificates | established graphical results, implemented |
| Z3 "graph-specific" proof | **unsupported novelty claim** (tautology) |
| Känzig proxy-SVAR | **independent approximate replication** of a previously known finding |
| Oil supply vs demand design ranking | previously known economic distinctions, hand-encoded |
| Fiscal design exercise | hypothetical analysis; no new finding |
| New empirical findings | none beyond the 2025-vintage update of known results |
| New testable economic hypotheses generated by the system | **none** |

Formal Economics has not yet produced a scientifically useful hypothesis that its developers did not explicitly supply.

## 4. Plain-language answers (§24)

1. **Which reported Milestone 6 results reproduce?**
   - The verification suite, the 11/16 and 14/16 pass counts, the oil and fiscal pipelines, and the forecast register all reproduce, though the numbers are not bit-identical because of hash-seed ordering.
   - The Känzig headline results reproduce approximately.
2. **Which Milestone 5 defects are genuinely resolved?**
   - The documentation and claim withdrawals (R04, R06, R08, R14, R15).
   - Conventions and cluster CIs (R16, R17).
   - The prospective scorer (R11) and the structural-compiler regressions (R09), at test level.
   - The causal-assumption, refutation, certificate, leakage, estimand-comparison and sensitivity fixes are partial. Measurement validation is replaced by a new false-contradiction defect. Missing-mechanism detection is superficial.
3. **Does the engine survive fresh independent blind validation?** No: 10 of 17 bars. It fails on valid identification (72%), CI coverage (75%), false contradiction (28%), violation detection (83%), and confident errors when an experiment's assumptions fail (60%).
4. **Can it challenge supplied assumptions?**
   - Partly: when a violation leaves a detectable trace and a suitable test column is supplied.
   - It cannot challenge the supplied graph itself, and records that graph as verified.
5. **Can it distinguish untestable assumptions from empirically supported ones?**
   - For passing tests, yes: untestable assumptions are never upgraded.
   - For failing tests, no: weakness and low power are labelled as contradiction.
6. **Have vacuous certificates been eliminated?** Not entirely. The graphical checks are substantive, but the Z3 uniqueness proof is the same tautology for every graph.
7. **Can it distinguish uncertainty from negligible effects?** Yes, when identification holds: TOST is correct, with negligible or zero effects found 29/30 and no false negligibility (0/135). But weak identification is mislabelled as contradiction, and the default margin depends on the data.
8. **Is its experiment-selection algorithm mathematically correct?** Essentially yes for its model class. There is an upward EIG bias for near-identical hypotheses, the likelihood ignores noise uncertainty and dependence, and cost does not enter the objective.
9. **Does experiment selection outperform meaningful alternatives?**
   - Yes in-library: +0.35 bits over random, +0.77 over more data, +0.13 over point separation, +0.07 over an uncertainty heuristic, and on par with a true-world oracle.
   - No when the chosen experiment's identifying assumption fails.
10. **Does sequential evidence improve conclusions?**
    - When the truth is in the library and the data are iid: yes, including recovery from a wrong prior.
    - With dependent data, regime change or re-used data: it produces unjustified certainty.
11. **Can it recognise when all hypotheses are inadequate?** It flags gross misfit (10/10), but it also flags adequate mechanisms with wrong noise scales (10/10) and misses a mild omitted mechanism.
12. **Does it distinguish missing mechanisms from other misspecification?** No.
13. **Did the Känzig study genuinely reproduce?** Approximately, and confirmed independently: F 22.8 vs 22.67; peak IP −0.96 vs −1.0; peak CPI +0.42 vs +0.4. It is not exact (current-vintage data, different bootstrap, sample starting 1975).
14. **Which oil-market causal conclusions survive?**
    - Supply-news shocks raise US headline CPI (about +0.4% per 10%) and lower US industrial production, with oil production falling with a lag and inventories rising.
    - The core CPI response, the post-2020 magnitudes and the instrument's freedom from demand information are not established.
15. **Does the fiscal design exercise establish anything substantive?** No. Its result follows from hand-assigned model structure. The narrow 1-day relevance test is reasonable but has not been run.
16. **Has the engine generated any genuinely new economic hypothesis?** No. It compares and averages supplied hypotheses, and the average halves each mechanism.
17. **What is the most consequential remaining scientific obstacle?** The engine cannot reason about the validity of its own model and assumptions. It treats goodness-of-fit failure as missing mechanisms, weakness as contradiction, and supplied graphs and experiment assumptions as true. As a result, more data yields more confidence rather than more correctness once the world departs from the library.
18. **Is dynamic hypothesis generation the right next milestone?** Not as a broad goal. Fix the defects above inside one bounded dynamic oil-market experiment, reusing open-source tools.
19. **What should Milestone 7 accomplish?** See `MILESTONE_7_RECOMMENDATION.md`:
    - repair the auditing defects;
    - build assumption-aware experiment design and nuisance-robust misfit diagnosis;
    - add one constrained hypothesis-extension step;
    - validate all of it on a fresh sealed dynamic suite, in the setting of oil supply versus demand.

## 5. Artefacts

| Path | Content |
|---|---|
| `review_code/reproduction_compare.py` | committed vs regenerated JSON deep diff → `outputs/reproduction_diff_run1.json` |
| `review_code/protocol_crossover.py` | 2×2×2 crossover → `outputs/crossover/` |
| `review_code/adversarial_audits.py` | T1–T12 adversarial tests → `outputs/adversarial_audits.json` |
| `review_code/oil_independent_proxy_svar.py` | independent Känzig re-estimation → `outputs/oil_independent_proxy_svar.json` |
| `review_code/language_fiscal_probes.py` | comparator and fiscal sensitivity → `outputs/language_fiscal_probes.json` |
| `sealed_suite/PREREGISTRATION_COMMITMENT.md` | hash commitment made before the engine run |
| `outputs/sealed_scores_aggregate.json` | aggregate sealed-suite scores (per-instance results and keys withheld) |
