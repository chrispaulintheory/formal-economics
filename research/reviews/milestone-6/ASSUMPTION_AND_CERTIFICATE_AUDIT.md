# Assumption Ontology, Dependency Graph, Certificates, Empirical Tests and TOST: Audit

**Headline.**
- The assumption ontology and dependency graph mostly organise labels. They do not reason.
- Certificates now perform real graphical identification checks. But their Z3 "graph-specific" step is a graph-independent tautology, and a supplied graph is recorded as a *verified* assumption whenever it implies identification.
- The empirical test layer can detect real violations. But it conflates *weak evidence* with *contradiction*: one failure out of many α = 0.01 tests is permanent, and three common valid situations are routinely labelled contradicted (a weak instrument, measurement error, feedback).
- TOST is implemented correctly. The equivalence margin defaults to a data-dependent value.

All numbers below come from `review_code/adversarial_audits.py`, written to `outputs/adversarial_audits.json` (60 Monte Carlo replications per cell, seed 6060):

```bash
PYTHONHASHSEED=0 research/milestone-5/.venv/bin/python research/reviews/milestone-6/review_code/adversarial_audits.py --reps 60 --out research/reviews/milestone-6/outputs/adversarial_audits.json
```

## 1. Ontology (§7)

`AssumptionCategory` distinguishes definitions, mathematical, accounting, institutional, behavioural, causal, identification, measurement and statistical assumptions, plus boundary-type categories. An assumption may hold several categories. `EpistemicStatus` distinguishes:
- formally established;
- empirically supported;
- institutionally verified;
- assumed but not verified;
- untestable with available evidence;
- testable but not tested;
- empirically contradicted.

As a vocabulary this is adequate and better than M5. As operational semantics it is weak:

- **Status transitions ignore evidence strength.**
  - Any failed test sets `EMPIRICALLY_CONTRADICTED`, including a failed `sufficient_evidence` check (F < 10) and an "insufficient observations" check (T5).
  - A contradiction can never be revised: one failure followed by 20 passes stays contradicted (T5).
  - There is no state for "evidence against, inconclusive", and none for weak but relevant instruments.
- **Categories carry no inference rules.** Accounting identities are not checked against data. A "definition" can be marked contradicted by an empirical test exactly like a behavioural assumption, because `record_test` treats all categories the same except `MATHEMATICAL` (which can be upgraded to formally established by a logical check).
- **Multiplicity is uncontrolled.** Up to about 12 necessary-implication tests at α = 0.01 can each contradict, giving a familywise false-contradiction probability of 1 − 0.99^k: 0.11 at k = 12. Observed false contradictions on strong valid IVs were 1/60 at each of N = 200, 500 and 2,000 (T2). On sealed valid designs the rate was 28%, driven by the systematic misreadings in §4.

## 2. Dependency graph (§7)

`AssumptionDependencyGraph` is an AND/OR graph with minimal-sufficient-set extraction, single-assumption ablation by fixed-point reachability, and pairwise mutual exclusivity checked with Z3. Constructed tests (T7):

| Case | Result | Assessment |
|---|---|---|
| Two paths {A1, A2}, {A1, A3} | sets correct; essential = {A1}; removing A2 → conclusion survives; removing A1 → collapses | correct |
| A2 contradicted | intact paths = [{A1, A3}] | correct |
| A1 and A3 declared exclusive | intact paths = [] | correct given the declared constraint (only pairwise, caller-declared) |
| Pure cycle C ← D ← C | no sufficient set; conclusion does not survive | correct (circularity not accepted) |
| An assumption that also has an incoming derivation rule | minimal sets report both {A_GRAPH} and {A_TEST}, yet ablation says removing A_TEST collapses the conclusion | **inconsistent**: the two procedures disagree on whether an assumption with a derivation counts as a leaf |
| Six independent OR-pairs ANDed (64 true minimal sets) | returns 32 sets and reports `P0a` as **essential**; truly, nothing is essential | **wrong**: `max_sets = 32` truncation silently corrupts the "essential assumptions" answer |
| Real audit with a wrong graph (an invalid IV the graph omits) | `A_GRAPH_SPEC_VALID` and `A_IV_RELEVANCE` listed as **verified** (T8) | **wrong**: graph correctness is promoted to verified because the certificate succeeded on that graph |

More fundamentally, the causal verdict in `engine.py` is computed **before and independently of** the dependency graph. The graph is then built to describe the verdict. Nothing in the verdict logic consults minimal sets, ablations or exclusivity. Conclusions do not "inherit qualifications" through the graph: the qualification tags come from separate rules in `evaluate_causal_verdict`. The graph is therefore a documentation layer, not a reasoning layer.

## 3. Identification certificates (§8)

What works:
- The certificate checks graph membership, data presence, unbounded d-separation, graphical IV conditions, collider and mediator adjustment, and intervention observability.
- A direct z → y edge, latent z–y confounding, an instrument with no path to x, or an M-bias collider in the supplied graph all lead to `NOT_IDENTIFIED` or contradiction. Sealed not-identified families abstained 60/60; T6 with the true graph containing z → y gave `NOT_IDENTIFIED_UNDER_STATED_GRAPH`.

What does not:

1. **The Z3 step is vacuous** (`formal/certificates.py:275–372`). For IV designs it asserts {π₁ = cov_zx, π₂ = cov_zx, b₁π₁ = cov_zy, b₂π₂ = cov_zy, π ≠ 0, b₁ ≠ b₂} and reports UNSAT. That system is UNSAT for any graph whatever. The backdoor and intervention branches are the same tautology with renamed symbols. In T6, the true graph, a wrong graph and an absurd graph with extra unrelated nodes all produce the same identification proof whenever the graphical check passes. Only the printed structural-equation strings change. This is the M5 world-independent witness defect relabeled as "graph-specific".
2. **The four properties are partly separated but promoted.** The engine keeps (1) graph-conditional validity apart from (3) empirical credibility, through the `UNVERIFIED` tags. But it promotes (2) graph correctness to "verified" (`A_GRAPH_SPEC_VALID` set `FORMALLY_ESTABLISHED`, `engine.py:63`). And it routinely conflates (4) precision with (3) credibility by contradicting weak instruments.
3. **The supplied graph is treated as unquestionable unless a data test happens to fire.** In T6, a wrong graph with a strong but invalid instrument (true β = 0.40) is certified, gets `NONZERO`, an estimate of 1.10 and a CI of [1.03, 1.17], with no failed test.
4. **Rejected instruments are still used for estimation.** The audit estimates with all `instrument_cols`; the certificate identifies through verified instruments only.
5. **Weak instruments make the certificate fail empirically** (`first_stage_failed_empirically`), rather than switching to weak-IV-robust identification.

Classification of the requested cases:

| Case | Behaviour |
|---|---|
| Missing variables, phantom instruments | caught |
| Direct instrument effect stated in the graph | caught |
| Direct instrument effect omitted from the graph | not caught; certified |
| Latent confounding stated in the graph | caught |
| Collider, mediator adjustment | caught |
| Selection bias | not representable |
| Multiple invalid IVs with proportional violations | pass Hansen J; `NONZERO` 14/15 |
| Feedback with a valid shifter | wrongly contradicted |
| Measurement error | wrongly contradicted |
| Weak IV | wrongly contradicted |
| Wrong graph | certified, and the graph is listed as verified |

## 4. Empirical assumption tests (§9)

| Situation | Constructed test | Engine behaviour |
|---|---|---|
| Invalid assumption detectable | sealed families with a second over-identifying IV, contaminated negative control, regime column, anticipation | contradicted 15/15 in 5 of 6 families |
| Invalid assumption undetectable | single invalid IV; false closed backdoor | `NONZERO` with CI excluding truth 44/45, tagged unverified |
| Valid assumption falsely rejected | weak IV, measurement error, feedback; persistent but correctly adjusted confounder (T1: lead placebo fails 60/60) | contradicted |
| Several invalid IVs pass over-identification | proportional direct effects | J passes; `NONZERO` 14/15 |
| Strong IV violating exclusion | T6 wrong graph | certified; estimate 1.10 vs truth 0.40 |
| Valid weak IV | T3 | contradicted 57/60 (F ≈ 3) down to 11/60 (F ≈ 15); AR coverage 0.90–1.00 where reported |
| Underpowered negative control | not separately powered | a passed negative control is recorded only as a necessary implication (correct), but no power is computed or reported |
| Structure changes across regimes | sealed regime family | caught when a regime column is supplied |

**Evidence against an assumption versus failure to find evidence.** For *passes* the engine handles this correctly: a passed necessary test never upgrades an exclusion to supported. For *failures* it does not: low power, weak instruments and small samples are treated as evidence against. No diagnostic reports its power, so a passed placebo and an uninformative placebo look the same.

## 5. TOST and causal verdicts (§10)

`tost_equivalence_test` (T9) checks out:

| Case | 90% CI | TOST result |
|---|---|---|
| β = 0, se 0.02, δ = 0.1 | [−0.033, 0.033] | negligible, correctly |
| β = 0.04, se 0.01 (significant but negligible) | — | negligible, correctly |
| β = 0.08, se 0.02 | [0.047, 0.113] | not negligible (CI crosses δ), correctly |
| β = 0, se 0.08 | — | not negligible, so `INSUFFICIENT_PRECISION`, correctly |
| AR set unbounded | — | not negligible, correctly |

On the sealed suite, negligible or zero effects were found 29/30, and no real effect was called negligible (0/135).

Problems:
1. **The default margin is data-dependent.** When no raw SESOI is supplied, δ = 0.10 · sd(y)/sd(x) from the sample. That makes the margin a function of the data, and it changes across samples of the same population. An equivalence margin is a substantive assumption and must be supplied and justified. The engine records it, but does not require it.
2. **The verdict categories are only partly reachable.**
   - `OBSERVATIONALLY_EQUIVALENT` and `MODEL_MISSPECIFICATION_DETECTED` arise only from caller-supplied flags, which the CLI never passes.
   - `SPECIFIED_EFFECT_SIZE_CONTRADICTED` needs a supplied effect size.
   - Weakly identified effects go to `CONTRADICTED` rather than `INSUFFICIENT_PRECISION` with an AR set.
3. **Heterogeneous and nonlinear effects are summarised by one β.** With heterogeneous complier effects across two valid IVs, Hansen J rejects and the design is contradicted (sealed interface-limit family, 15/15), instead of being reported as a LATE difference.

## 6. What would fix the defects (not threshold changes)

- **Status semantics:**
  - Separate `RELEVANCE_WEAK` from `CONTRADICTED`, and route weak instruments to AR/CLR inference.
  - Make contradiction revisable, using an evidence-accumulation rule (for example a combined test across replications).
  - Apply familywise or FDR control across necessary-implication tests.
  - Report the power of every placebo and negative control.
- **Fix the control-variable lag:** use contemporaneous controls by default, and lag only on declared timing.
- **Delete the Z3 tautology,** or replace it with a real symbolic identification check on the graph, such as a half-trek or instrumental-set criterion or Shpitser–Pearl ID via an existing implementation. Never label the supplied graph verified.
- **Make the dependency graph the source of the verdict:** the conclusion's status should be computed from the statuses of its minimal sets, without truncation (or flagging truncation explicitly).
