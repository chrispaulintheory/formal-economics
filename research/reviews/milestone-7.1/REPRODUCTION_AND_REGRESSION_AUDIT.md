# M7.1: Reproduction and Regression Audit

## 1. Repository and chronology

Branch `claude/project-thread-cks530`, reviewed tip `1aa1a46`. Nothing was pushed during this review.

| Check | Result |
|---|---|
| Commits 64838f7, 3854e62, f0b9399, 3359c87, 9a219a8, 0686c62, a8792d9, 33b3249, f1e6555, 1b28777, 7f91556, 1aa1a46 | All present, in this order; author date = committer date; all on 2026-12-09 |
| Acceptance criteria fixed before repairs | `REPAIR_ACCEPTANCE_CRITERIA.md` committed in `3359c87` (08:18:32) and **unchanged afterwards** |
| Repairs A–F | Committed 08:32–08:56, i.e. six repairs in about 38 minutes after the criteria commit |
| Scaffold | `64838f7`, `3854e62` and `f0b9399` share one timestamp (08:16:20). The scaffold's `src/m7` is byte-identical to M7 `56ef107`. |
| Frozen artifacts | No diff since `713ec72` in `research/milestone-{2..7}` or `research/reviews/milestone-7`. Prospective register files unchanged since `0210958`. `oil_dynamic` and every non-repaired module is byte-identical to M7. |
| Sealed isolation | No M7.1 file references either sealed directory |

**Limitations.**
- The 38-minute window is consistent with code that was prepared before the criteria commit. Git cannot establish authoring order within a session, and I did not read the developer transcript.
- The M7 sealed suite (`/Volumes/projects/formal_economics_m7_sealed`) sat on the same filesystem as the developer's workspace, so it was not access-isolated. For this reason, the M7 suite is used **only as a regression set**. All acceptance evidence comes from the fresh M7.1 suite, which was created after `1aa1a46`.

## 2. Reproduction of the developer results (`verify_all.sh`, unmodified)

| Step | Developer claim | Reproduced |
|---|---|---|
| pytest | 56/56 | **56 passed** (36 s) |
| Dependency-graph audit P1–P8 | pass | pass (P5 now reports intact-path tier T2; the P7 note is unchanged) |
| Certificate audit | 25/27 | **25/27**; same two disagreements (§4) |
| Warrant attacks W01–W22 | 21/22 + W20 through the register | 21/22. The unmodified M7 script still flags W20 as DEFECT; it is handled by `VerdictRegister` only when the consumer opts in (see AA16 and AA27) |
| FormalGen PoC | 7/7 | **7 passed** |
| Website build | not in `verify_all` | **Builds** (`tsc -b && vite build`, exit 0) from a clean worktree at `1aa1a46`; one >500 kB chunk warning |

Exit code of `verify_all.sh`: 0.

**Note on step 6.** It runs `git diff 713ec72 -- research/reviews`, which covers *all* reviews. Any committed M7.1 review file, including this review's pre-execution commitment `abb4d1a`, makes it report "Frozen … modified". The check should exclude `research/reviews/milestone-7.1/`. With that path excluded, the frozen paths are verified unchanged.

## 3. Regression: M7 sealed suite rerun against M7.1

The M7 runners were used unchanged, with `--src research/milestone-7.1/src`. Outputs are in `outputs/regression_m7_suite/` with world codes stripped.

The unmodified M7 scorer maps M7.1's new statuses to ERROR, so I hand-classified the affected families. In the table, "TS-idx" marks the variant in which a time column `t` (the true period) was added to the M7 time-series specs, which is the minimal adaptation to Repair D's new requirement. Without it, M7.1 correctly refuses every such family ("time_index_col required").

### Block A families whose outcome changed

| M7 family (valid?) | M7 | M7.1 | Assessment |
|---|---|---|---|
| TS_IRREGULAR_MISSING_ROWS_LAGGED (invalid premise; M7 foundational) | SUP 97%, CW 95% | refused without an index; TS-idx: β 0.402, cov 0.97, CW 3% | **resolved** |
| BD_DISTRIBUTED_CUMULATIVE_ESTIMAND (M7 foundational) | SUP 99%, CW 83% | refused 100% | **resolved by refusal** |
| POLICY_FEEDBACK_OUTCOME_LAG (valid) | CONTRA 100% | TS-idx: SUP 100%, cov 0.915 | **resolved** |
| IV_XSEC_SORTED_BY_TREATMENT (valid) | CONTRA 100% | SUP 96%, cov 0.99 | **resolved** |
| BD_INVALID_NEGATIVE_CONTROL (valid) | CONTRA 100% | OBS_IMPL_REJECTED 100% | false contradiction resolved; no estimate |
| IV_TWO_VALID_HETEROGENEOUS_LATE (valid) | CONTRA 100% | OBS_IMPL_REJECTED 100% | resolved (joint-ambiguous) |
| IV_REGIME_HETEROGENEOUS_EFFECT (valid) | CONTRA 99% | TS-idx: OBS_IMPL_REJECTED 97% | resolved (joint-ambiguous) |
| BD_IRRELEVANT_OMITTED_EDGE_AMONG_CONTROLS (valid) | CONTRA 100% | NON_LOAD_BEARING 100%, cov 0.93 | resolved |
| BD_VALID_NEGATIVE_CONTROL_HIDDEN_CONFOUNDER (invalid) | CONTRA 100% | OBS_IMPL_REJECTED 100% | still detected |
| IV_TWO_ONE_INVALID (invalid) | CONTRA 100% | OBS_IMPL_REJECTED 100% | still detected |
| **BD_MEDIATOR_GRAPH_MISLABELS_AS_CONFOUNDER** (invalid) | CONTRA 100% | **NON_LOAD_BEARING 100%, β 0.26 vs 0.5, cov 0%** | **regression**: false reassurance (Repair B) |
| BD_LAGGED_CONF_DECLARED / BD_PERSISTENT_TS / IV_SERIAL_TS / BD_DISTRIBUTED_IMPACT_WITH_LAG_CONTROL (valid) | SUP | TS-idx: identical verdict counts to M7; cov 0.975 / 0.905 / 0.91 / 0.95 | preserved |
| BD_LAGGED_CONF_MISDECLARED (undetectable) | CW 98% | TS-idx: CW 98% | unchanged (undetectable by design) |

The remaining 26 families have identical or near-identical verdict distributions, including weak IV, heavy tails, heteroskedasticity, measurement error, small n, M-bias and the colliders. Undetectable-premise families such as nonlinear confounding, selection on outcome, and proportional invalid IVs remain confidently wrong, as expected.

### Sequential learning (M7 Block C) and inadequacy (M7 Block E)

| Family | M7 final CW / outcome | M7.1 |
|---|---|---|
| Permuted duplicate | updated in 21/30 | ignored 30/30 |
| Relabelled duplicate | updated in 18/30 | ignored 30/30 |
| Out-of-library | CW 22.5% | CW 0% (inadequacy 40/40) |
| Invalid intervention | CW 30% | CW 10% |
| Regime switch / measurement changed / near-duplicate / rows doubled | — | unchanged or lower CW |
| E: wrong cause_resolved (M7 scorer) | 52.8% | 26.5% |
| E: measurement error in one variable | — | resolved as noise scale 49/50 |

### Experiment design (M7 Block B, BOED)

Preserved. B1–B5 all pass under M7.1:
- Engine minus random log score: +0.199 [0.128, 0.270]; under M7 it was +0.237.
- Confident accuracy: 98.2%.
- E4 confident when the IV fails: 0/111.
- Out-of-library confident rate falls from 22.5% to 12.5%.
- Abstention falls from 25% to 0%: M7.1 now always ranks.

## 4. Preservation of validated capabilities

| Capability | Evidence | Status |
|---|---|---|
| Contemporaneous control adjustment | Sealed D: exact match with an independent OLS reference (13/13 families). BD_IID_CONTEMP: cov 0.98. | preserved |
| Weak-IV handling | B02: AR boundedness agrees 40/40; exploratory sweep: 0/1,891 unbounded sets mislabelled. IV_WEAK_F4 and IV_VERYWEAK_NULL unchanged. | preserved |
| Measurement-error handling | B04: bias +0.007, cov 0.925. IV_MEAS_ERROR_REL03 unchanged. | preserved |
| Graph-dependent certificates | 25/27 reproduced | preserved |
| BOED experiment selection | M7 Block B criteria all pass | preserved |
| Sequential learning under failed experiment assumptions | Invalid intervention CW 30% → 10% | improved |
| Reproducibility | Deterministic reruns; 0 runtime errors in 4,948 sealed runs plus ~10,000 regression runs | preserved |
| Historical empirical outputs (Känzig/oil) | `oil_dynamic` and the other non-repaired modules are byte-identical to M7 | preserved by identity |

**The two certificate disagreements** (reproduced from `certificate_audit.py`).
1. `BD_adjust_pure_child_of_x`. The analyst adjusts for d, a descendant of x with no path to y.
   - The backdoor criterion forbids this, but the linear plim is unbiased.
   - The engine returns INVALID_OR_INCONSISTENT_SPECIFICATION. That is **conservative**: it refuses a design that happens to be harmless in the linear case.
2. `IV_valid_but_zero_first_stage`. The engine returns IDENTIFIED_CONDITIONALLY_UNDER_STATED_GRAPH, i.e. *generic* graphical identification, while parameter-specific identification fails (π = 0).
   - This is not foundational. The certificate is explicitly graph-level and conditional, and the data-level first-stage diagnostics and the weak-IV-robust AR set refuse to support an effect: weak/zero-relevance families end INSUFFICIENT_PRECISION, IV_VERYWEAK_NULL has SUPPORT in only 3.5% of runs (the nominal rate), and B02 is 38/40 imprecise.
   - It should still be documented as generic identification.

Neither disagreement is a foundational error. Both are scope or labelling limitations.

## 5. FormalGen (brief)

`research/formalgen-investigation/` is preserved as a separate exploratory artifact, and the documentation separates:
- published FormalGen claims (`FORMALGEN_PAPER_ANALYSIS.md`)
- locally reproduced results and archived CalculiX replay ("Yes")
- freshly executed FEA ("No")
- generated Lean certificates ("Yes")
- **kernel-verified certificates ("No (sandbox boundary)")**
- developer-supplied compositions
- `HYPOTHETICAL_DESIGN_CALCULATION_ONLY` design calculations
- future M9 phases

It states explicitly that it is not Milestone 9 completion. The PoC test guards against promoting hypothetical compositions to empirical verdicts.

Two consequential items:
1. **Integration risk.** `verify_formal_derivation` would accept an *uncompiled* `.lean` file (any string of 16 characters or more) as a valid derivation (AA04). Until this is fixed, any future M9 route that passes PoC certificates through it would turn "generated" into "established".
2. **Minor.** `poc/outputs/formalgen_reproduction_summary.json` records a personal home-directory path (`/Users/…/.gemini/antigravity/…`). It is harmless, but can be scrubbed.

## 6. Website (limited accuracy review at `1aa1a46`)

**Accurate:**
- M7 shown as REVISE.
- M7.1 repairs labelled "Developer-Tested (Awaiting Review)".
- M8 shown as "Blocked on M7.1".
- FormalGen gated behind M7.1 and shown as future M9–M10 work.
- The interactive labs are labelled as frontend illustrations.

**Inaccurate or needing an update after this review:**
1. `projectData.ts:235` says "22/22 public-API warrant attacks **passed**". The attacks *succeeded*, i.e. the engine failed them. Suggested wording: "22/22 attacks succeeded against M7".
2. `M71RepairGateLab.tsx:83`: "M7.1 binds every artifact to its generating procedure via SHA-256 + HMAC attestation" is contradicted by AA01 and AA04–AA06. In `M71RepairGateLab.tsx`, the W06 demo says explanation rewriting is blocked; that is true after issuance, but AA09 succeeds at issuance and AA01 succeeds with the default key.
3. The developer-tested evidence strings for Repair F ("Blocks duplicate/overlap attacks while accepting genuinely fresh independent samples") and Repair A ("Blocks 21/22 …") are contradicted by the sealed results: F09, F17 and F18, and AA01, AA04–AA09, AA11, AA14–AA16, AA19 and AA22.
4. The status of every M7.1 repair should move from "Awaiting Review" to this review's gate verdicts.
5. `generatedResearchSnapshot.json` at `1aa1a46` records commit `7f91556`. The build's sync step regenerates it, which is a cosmetic drift. `m7_engine_version` still reads "7.0.1-frozen" on the M7.1 page.

## 7. Reproduction commands

```bash
PY=research/milestone-5/.venv/bin/python
bash research/milestone-7.1/verify_all.sh                    # developer suite (step 6 caveat above)
# M7 regression (requires access to the M7 sealed suite)
M7S_ROOT=<regression_root> $PY -I /Volumes/projects/formal_economics_m7_sealed/suite_code/run_block_a.py --src research/milestone-7.1/src --out <regression_root>/runs/A --workers 9
M7S_ROOT=<regression_root> $PY -I /Volumes/projects/formal_economics_m7_sealed/suite_code/run_block_bce.py --block {B,C,E} --src research/milestone-7.1/src --out <regression_root>/runs/{B,C,E}
#   score with a COPY of the M7 scorers placed one directory below <regression_root> (the scorers hardcode ROOT)
# website
git worktree add --detach <tmp> 1aa1a46 && ln -s $PWD/website/node_modules <tmp>/website/node_modules && (cd <tmp>/website && npm run build)
```

`<regression_root>` contains symlinks `data`, `keys`, `suite_code` and `PREREGISTRATION.md` pointing to the M7 sealed suite, plus its own `runs/` and `scores/`.
