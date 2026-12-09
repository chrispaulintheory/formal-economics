# Economic Disagreement and Experiment-Design Audit — Milestone 5 Independent Review

**Reviewer:** Claude · **Date:** 2026-12-08 · **Reviewed head:** `54f137f`

## 1. Summary

- **Disagreement analysis.** The "0/21 interchangeable pairs" result is true by construction. The seven estimands were written by hand to differ, and the comparison is **byte-equality on eight string fields**. On five adversarial pairs the comparator was right **once**.
- **Questions versus decisions.** The written disambiguation of "Does government spending cause inflation?" is useful as a teaching document. It categorises disagreements; it does not resolve any.
- **Experiment design.** The engine does not design experiments. Across 800 sealed dossiers, every one of its 1,124 "what would resolve" recommendations comes from a fixed template, with 15 distinct strings once column names are removed. None of them names an observation that would distinguish the two structures actually in competition in that world.

## 2. Disagreement analysis (`compare_estimands`)

Script: `review_code/disagreement_audit.py` → `outputs/disagreement_audit.json`. The variants are built in memory; the developer's module on disk is untouched.

**The rule:** two estimands are interchangeable if and only if `estimand_type`, `treatment_operational_var`, `outcome_operational_var`, `intervention_definition`, `horizon_quarters`, `aggregation_level`, `institutional_boundary` and `counterfactual_baseline` are byte-identical. The conditioning set, treatment concept, outcome concept and minimum identifying evidence are **not compared**.

| Pair (built from Q_FISC_02) | Should be interchangeable? | Engine | Correct? |
|---|---|---|---|
| P1 "+1% GDP" rewritten as "+1 percent of GDP" | yes | **no** (intervention_definition differs) | ✗ |
| P2 horizon "0-12Q" written as "0–12 quarters" | yes | **no** | ✗ |
| P3 conditioning on a **post-shock mediator** (total → controlled direct effect) | no | **yes** | ✗ |
| P4 unanticipated shock → anticipated legislated news | no | **yes** | ✗ |
| P5 +1 % → −1 % intervention | no | no | ✓ |

**What the framework can and cannot recognise:**

| Situation (directive §16) | Recognised? |
|---|---|
| Differently worded but equivalent claims | **No**: any wording change counts as a divergence |
| Equivalent estimands under alternative notation | **No** |
| Genuinely incompatible claims | Only when the incompatibility shows up as a string difference in one of the 8 fields |
| Different horizons, institutions, interventions, counterfactuals, aggregation | Yes, but only as string differences, with no notion of *how much* they differ or whether evidence transfers |
| Different mechanisms explaining the same outcome | **No**: mechanisms are not a compared field |

The table in `ECONOMIC_DISAGREEMENT_AND_IDENTIFICATION.md` that maps disagreements to estimands is careful writing by a person, not engine output. It improves *clarity*. Resolving a disagreement needs something further: a statement of which observation would move each side, and that is absent.

**What a working version needs.** Estimands should be represented as structured objects: a treatment node, an outcome node, an intervention as a function, an adjustment set as a graph object, and a horizon as an integer range. Equivalence should be decided by graphical criteria, for example the same identifying functional under the stated DAG. String comparison cannot do this.

## 3. Can the engine design discriminating experiments? (directive §18)

**Test.** For each sealed world, the competing structures are known. Does the engine's output name the competing structures, explain why the data cannot separate them, and propose an observation, intervention or assumption that *would* separate them, without being told the answer?

**Evidence from the sealed suite** (`outputs/sealed_suite_scores.json` → `what_would_resolve_audit`, and the individual dossiers):

| World | Truly competing structures | Discriminating evidence (ground truth) | Engine's output |
|---|---|---|---|
| C02 persistent confounder + false backdoor claim | causal fiscal → π vs common persistent factor | a variable that shifts the deficit but not the factor (an instrument), or a measured proxy for the factor | Layer E: "Verify with an explicit external instrument or controlled intervention." Layer A: "Cross-check … Core PCE, TCU, public debt FYGFDPUN." It **identified the effect** (false) and attached a Cinelli–Hazlett robustness value of 41.8 % |
| E03 instrument with a direct effect | Z → X → Y vs Z → Y directly | a second, independent instrument (overidentification), or an outcome that Z cannot affect directly | the same templates; **identified** (false) |
| IR2 non-causal fiscal, observational | fiscal → π vs reverse or common cause | intervention on the deficit, or an anticipated-vs-unanticipated split | the same templates; correctly abstained, but proposed nothing specific |
| F01 imperfect compliance | intention-to-treat vs effect on compliers vs confounded take-up | a compliance measure, or treat the assignment as an IV for take-up | the same templates; **identified** (false) |

The templates are always the same few: "cross-check alternative proxies", "evaluate in Layers D–F", "use an instrument or intervention". Their content is identical whatever the competing structures are. That is a **generic recommendation to collect more data or run an experiment**, which the directive explicitly distinguishes from experimental-design capability.

**One genuinely informative output** deserves credit: the Cinelli–Hazlett robustness value is computed per run and is accurate. It tells the user *how strong* an omitted confounder would have to be. But the engine does not act on it. C02 was identified with RV = 41.8 %, which a persistent fiscal-cycle confounder easily exceeds.

**Verdict:** no experiment-design capability exists yet. The directive calls this the priority for the next stage; see `MILESTONE_6_RECOMMENDATION.md`.

## 4. Reproduce

```bash
cd /Volumes/projects/formal_economics
research/milestone-5/.venv/bin/python research/reviews/milestone-5/review_code/disagreement_audit.py
```
