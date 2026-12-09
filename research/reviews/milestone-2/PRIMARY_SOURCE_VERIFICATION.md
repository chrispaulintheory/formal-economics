# Primary Source Verification — Milestone 2

**Reviewer:** Astra (Independent Scientific & Technical Review)  
**Date:** 8 December 2026  
**Scope:** Independent audit of `research/milestone-2/corpus_quotes.yaml`, `INFLATION_PRIMARY_SOURCE_CORPUS.md`, `claims/*.yaml`, and all primary source texts in `research/milestone-2/sources/` (both `open/` and `private/`), plus `sources/open/kirkby/`.

---

## 1. Executive Summary of Source Verification

1. **Mechanical quotation fidelity is verified (46/46).** Every quotation `FTPL-01`..`FTPL-23` and `MMT-01`..`MMT-23` in [corpus_quotes.yaml](file:///Volumes/projects/formal_economics/research/milestone-2/corpus_quotes.yaml) appears verbatim (modulo whitespace and the documented `di↵er` PDF ligature in `FTPL-05`) in its cited text extraction.
2. **Arithmetic and third-party Lean references are verified.** Cochrane's JEP §10 arithmetic (`$6,350 / $16,924 ≈ 37.5%` and `$2,506 / $16,924 ≈ 14.8%`) matches the JEP footnote table, and all 8 cited theorem names and line numbers in Kirkby's `MonetaryEconomics` at commit `5367db1` match the local files.
3. **Interpretive fidelity and passage selection have High-severity asymmetries and omissions.** The corpus omits crucial passages already present in the downloaded files that directly undermine two headline claims of [MMT_FTPL_DISAGREEMENT_MAP.md](file:///Volumes/projects/formal_economics/research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md):
   - FTPL is framed as explaining only the equilibrium *price level* (`FTPL-01`, `FTPL-02`), omitting Cochrane's multi-period inflation-rate equations (`Book §1.4, §2.5`), sticky-price New Keynesian Phillips Curve models (`JEP §6`, `Hoover §3`), and explicit persistent-inflation warning (`FTPL-17` context).
   - Cochrane's explicit critiques of MMT, Kelton (2020), Chartalism, and the Job Guarantee (`Book §9.6`, `§23.2`), as well as his statement five lines above `FTPL-02` that paying taxes in dollars is *"not essential"*, are omitted—overstating shared foundations (`FTPL-08` vs `MMT-08`).
   - `C-MMT-RETRO` ([levy_op70.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/levy_op70.raw.txt)) explicitly disputes the `$5 trillion` unbacked-check causal narrative for pandemic inflation (`MMT-19`, `MMT-20`), refuting the claim that OP 70 does not engage the same causal question as `C-FTPL-EP`.

---

## 2. Deterministic Checks Reproduced

| Check | Command | Observed Result | Status |
|---|---|---|---|
| Corpus verbatim match | `python3 -I tools/locate_corpus.py` | `46 quotations, 0 failed` | **Verified** |
| JEP footnote arithmetic (`FTPL-11`) | Manual check of JEP p. 19 fn. 2 | `A+B-C`: `$16,924bn` (2020Q1) to `$23,274bn` (2021Q3), diff `$6,350bn`; `6350/16924 = 37.52%`, `2506/16924 = 14.81%` | **Verified** |
| Tymoigne & Wray note 8 (`MMT-16`) | Inspected [levy_wp778_tymoigne_wray_2013.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/levy_wp778_tymoigne_wray_2013.raw.txt) | Printed p. 18 (PDF p. 19), exact wording verified | **Verified** |
| Kirkby `MonetaryEconomics` (`5367db1`) | Inspected all 5 `.lean` files in `sources/open/kirkby/` | `flow_tvc_iff_pv` (L121), `nominal_valuation_iff` (L237), `foreign_default_required` (L264), `cb_purchase_neutral` (L37), `independence_default_vs_inflation` (L78), `recipe` (L466), `oe_both_ways` (L476), `reverse_engineer_leeper` (L277) all match exact names and line numbers; no `sorry`/`axiom` | **Verified (source read; not built)** |
| BLS CPI archive numbers | — | Claude obtained via subagent; BLS archive not re-fetched here | **Unverified** |

---

## 3. Audit of FTPL Primary Sources

### Finding PS-1 [High] — Omission of FTPL's Multi-Period Inflation-Rate and Persistent-Inflation Formulations (`C-FTPL-GEN`, `C-FTPL-EP`)

- **Verified observation:** In [C-FTPL-GEN.yaml](file:///Volumes/projects/formal_economics/research/milestone-2/claims/C-FTPL-GEN.yaml) (L25–30), FTPL's general explanandum is restricted to `phenomenon: price level (a level, not a rate)` and `question_type: [equilibrium_determinant]`. In [MMT_FTPL_DISAGREEMENT_MAP.md](file:///Volumes/projects/formal_economics/research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md) §0.1 (L9), Claude concludes: *"FTPL, in the selected sources, explains what determines the equilibrium **level** of prices. MMT explains what starts and sustains a **continuing rise** in prices... Much of the apparent conflict is type 8, not type 9."*
- **Primary-source evidence omitted from the corpus:**
  1. [cochrane_ftpl_book_2023.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/cochrane_ftpl_book_2023.raw.txt) §1.4 (printed pp. 9–10): Cochrane explicitly derives expected inflation from the interest-rate target via `1/(1 + i₀) = E₀(P₀/P₁)` (eq. 1.9) and summarizes: *"Monetary policy can set a nominal interest rate target and thereby determine expected inflation. Fiscal policy sets unexpected inflation."*
  2. [cochrane_jep_fiscal_theory.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/cochrane_jep_fiscal_theory.raw.txt) §4 (printed pp. 6–7): *"We do not see big price-level jumps that devalue outstanding short-term debt. Fiscal troubles seem to lead to protracted periods of inflation. Long-term debt is a first ingredient that can describe that result. (Sticky prices also draw out dynamics.)"*
  3. [cochrane_hoover_inflation_ppp.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/cochrane_hoover_inflation_ppp.raw.txt) §1 (printed p. 3) & §3 (printed pp. 8–11): Cochrane explicitly writes down a two-equation New Keynesian IS + Phillips Curve model (`x_t = -σ(i_t - r - π_t^e)`, `π_t = π_t^e + κ x_t`) to analyze persistence of the 2021–22 inflation surge, stating: *"I show that with sticky prices, inflation has considerable persistence... even with no additional fiscal or monetary stimulus, we should expect inflation to be relatively persistent."*
- **Impact:** Comparing FTPL's 1-period frictionless toy (`FTPL-01`, `FTPL-02`) against MMT's multi-period textbook dynamics (`MMT-01`..`07`) creates an artificial level-vs-rate separation. In Cochrane's actual intertemporal, long-debt, and sticky-price models, FTPL explicitly explains **multi-period continuous inflation** (`π_t` paths) and **initiating fiscal shocks**, not merely a static price level.

### Finding PS-2 [High] — Omission of Cochrane's Direct Critiques of MMT, Kelton, Chartalism, and the Job Guarantee (`Book §1.2, §9.6, §23.2`)

- **Verified observation:** Claude's [MMT_FTPL_DISAGREEMENT_MAP.md](file:///Volumes/projects/formal_economics/research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md) §3 (L60), §4.2 (L91), and [CMP-01-general.yaml](file:///Volumes/projects/formal_economics/research/milestone-2/claims/CMP-01-general.yaml) (L20) cite `FTPL-08` and `MMT-08` as a shared foundation (*"Fiat money is valued because the state accepts it for taxes"*), and treat MMT's Job Guarantee anchor (`MMT-09`) as merely "out of scope" (`CMP-01 D6`).
- **Primary-source evidence in the downloaded book PDF that Claude did not quote:**
  1. **Five lines above `FTPL-02`** ([cochrane_ftpl_book_2023.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/cochrane_ftpl_book_2023.raw.txt) §1.2, printed p. 5): *"taxes in dollars is not essential. The government could accept goods or foreign currency for tax payments and then sell those to soak up dollars. What matters to price level determination is that the government uses tax revenues in excess of spending to soak up any excess dollars at the end of the day, and thereby maintain their value."* This directly contradicts reading `FTPL-08` as sharing MMT's chartalist requirement that tax obligations *must* be denominated in the state's currency (`MMT-08`).
  2. **Chapter 23, §23.2 ("Precursors", printed pp. 519–520):** Cochrane explicitly distinguishes Knapp's Chartalism (*"devoted to the philosophical question 'what is money?' ... He is not concerned with the value of money, the price level, or inflation"*) from FTPL, characterizes Lerner's Functional Finance as *"basically a static L-shaped aggregate supply curve"*, and explicitly critiques Kelton (2020): *"they mix one good idea—money can be soaked up by taxes to prevent inflation—with a great number of wrong ideas to produce sharply different analysis."*
  3. **Chapter 9, §9.6 (printed pp. 285–286):** Cochrane explicitly analyzes and rejects the MMT federal Job Guarantee (`$15/hr` unskilled labor buffer stock) as a price-level anchor on two grounds: (i) unskilled labor is too small a share of the economy and too weakly linked to the general CPI basket, and (ii) political economy makes governments raise rather than cut or freeze the JG wage during stagflation.
- **Interpretation:** Because these passages appear in the downloaded PDF (`cochrane_ftpl_book_2023.raw.txt`), omitting them understates explicit, head-on FTPL-on-MMT theoretical disagreement over price-level anchors and chartalism.

### Finding PS-3 [High] — Context Mismatch in `C-FTPL-EXANTE` (`FTPL-17`, `FTPL-18`)

- **Verified observation:** [C-FTPL-EXANTE.yaml](file:///Volumes/projects/formal_economics/research/milestone-2/claims/C-FTPL-EXANTE.yaml) (L20) tags the April 27, 2021 Cochrane–Hassett essay ([cochrane_blog_2021-04-27.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/cochrane_blog_2021-04-27.txt)) with `sense_of_inflation: inflation.period_change`.
- **What the source actually says:** The essay opens by citing the Atlanta Fed Q1 growth estimate (`8.3%`, `0.4%` below Fall 2019 peak), Michigan 1-year expectations (`3.7%`), and record small-business hiring difficulties, and asks explicitly: **"Is persistent inflation around the corner?"** (`L5`) and **"Persistent inflation grows suddenly, unexpectedly and intractably, just as it did in the 1970s"** (`L23`, part of `FTPL-17`!). Moreover, paragraphs 10–18 focus almost entirely on the Fed's 2020 framework review, Phillips-curve overheating, expectations anchoring, and `100%` debt-to-GDP fiscal limits on Fed tightening.
- **Impact:** Tagging `C-FTPL-EXANTE` as `inflation.period_change` obscures that both ex ante texts (`C-FTPL-EXANTE` and `C-MMT-EXANTE`) are concerned with *persistent* multi-quarter inflation, and treating `FTPL-17` as merely an "MMT-like" concession overlooks its standard overheating / NK Phillips-curve context.

### Finding PS-4 [Medium] — Unused Downloaded Source (`cochrane_rba_2023.pdf`) and Unquoted Citations in `C-FTPL-GEN`

- **Verified observation:** [cochrane_rba_2023.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/cochrane_rba_2023.raw.txt) (dated July 25, 2023) is on disk and explicitly listed as unused in [MILESTONE_2_HANDOFF_FOR_ASTRA.md](file:///Volumes/projects/formal_economics/research/milestone-2/MILESTONE_2_HANDOFF_FOR_ASTRA.md) §4, even while [INFLATION_PRIMARY_SOURCE_CORPUS.md](file:///Volumes/projects/formal_economics/research/milestone-2/INFLATION_PRIMARY_SOURCE_CORPUS.md) §2 lists post-June-2022 FTPL statements as "Not obtained." While `cochrane_rba_2023` is a theoretical synthesis rather than a COVID empirical retrospective, it explicitly formalizes FTPL + sticky-price NKPC dynamics and restates Cochrane's post-2022 empirical skepticism (*"We also lack robust empirical understanding of the effect of interest rate changes, not accompanied by fiscal tightening, on inflation"*, p. 2).
- Also, [C-FTPL-GEN.yaml](file:///Volumes/projects/formal_economics/research/milestone-2/claims/C-FTPL-GEN.yaml) `P5` (L82) and `PR2` (L130) cite book Ch. 2 and JEP §4 without corresponding entries in `corpus_quotes.yaml`, weakening the Layer 1 -> Layer 2 provenance link.

---

## 4. Audit of MMT Primary Sources

### Finding PS-5 [High] — Under-Diagnosed Semantic Drift Across MMT Definitions of Inflation (`MMT-01`, `MMT-02`, `MMT-03`, `MMT-10`)

- **Verified observation:** In [MMT_FTPL_DISAGREEMENT_MAP.md](file:///Volumes/projects/formal_economics/research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md) §3 (L73), Claude notes that Kelton defines inflation as a continuous rise (`MMT-10`) and then cites monthly indices, calling this *"an ambiguity, not an equivocation, because the argument does not depend on the switch."*
- **Primary-source evidence across both MMT texts:**
  1. [kelton_deficit_myth_2020.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/private/kelton_deficit_myth_2020.raw.txt) PDF pp. 45–47 shifts across **three** distinct operational notions within three pages: (i) **accelerating** prices (*"Since prices weren't accelerating, the deficit couldn't possibly be too big"*, p. 45), (ii) **continuous rise** (*"Inflation means a continuous rise in the price level"*, `MMT-10`, p. 46), and (iii) **month-to-month / year-to-year basket changes** relative to earnings (p. 47).
  2. [mitchell_wray_watts_mmt_practice_2016.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/private/mitchell_wray_watts_mmt_practice_2016.raw.txt) Ch. 11 exhibits a parallel shift: `MMT-01` (§11.2, PDF p. 218) carefully separates a *stable* positive inflation rate (`10%` per month) from an *accelerating* rate (`10%, 11%, 12%`), and excludes a once-off rise; yet `MMT-02` (§11.8, PDF p. 237) defines demand-pull inflation as *"where prices start accelerating continuously"*, and `MMT-03` (§11.8, PDF p. 238) infers from `GDP = PY` that *"the general price level (P) has to rise"* (a single-period level rise!).
- **Why this matters (Interpretation):** Contrary to Claude's dismissal, the ambiguity *does* affect empirical evaluation of `C-MMT-EXANTE` (`MMT-18`: *"handled without inflation"*) and `C-MMT-RETRO` (`MMT-21`: *"inflation is not accelerating and is likely to gradually fall"*). Without fixing whether a temporary 12–18 month price-level jump counts as `inflation` or a "once-off adjustment", `MMT-18` is shielded from falsification by post-hoc redefinition.

### Finding PS-6 [High] — `C-MMT-RETRO` (`OP 70`) Directly Contests the Causal Origin of the 2021–22 Inflation, Not Only Late-2022 Pressure

- **Verified observation:** In [CMP-02-episode.yaml](file:///Volumes/projects/formal_economics/research/milestone-2/claims/CMP-02-episode.yaml) (L10–11) and [MMT_FTPL_DISAGREEMENT_MAP.md](file:///Volumes/projects/formal_economics/research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md) §0.1 (L9) and §7 (`CMP-02`), Claude restricts `C-MMT-RETRO` to *"continuing US inflation pressure in late 2022 (not the 2021 onset)"*, classifying `CMP-02 D1` partly as type 8 (different explananda and dates).
- **What [levy_op70.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/levy_op70.raw.txt) actually says:** Titled *"The Causes of Pandemic Inflation"*, OP 70 explicitly addresses the entire pandemic inflation episode and the `$5 trillion` unbacked fiscal packages (`L52–66`):
  - *"Some falsely claim that Modern Money Theory (MMT) policy guided the Covid relief spending in the US and elsewhere—and that this is what has caused high inflation. It is true that Congress responded with two spending packages that totaled $5 trillion, without 'payfors'—that is, without increasing taxes. Much of it took the form of mailing checks to every household. This was said to be MMT policy."* (`L52–56`)
  - Wray concedes that untargeted demand relief during supply shortages worsened pressure (`MMT-20`), **while denying that the $5T unbacked checks were the primary cause** and attributing pandemic inflation mostly to supply-side disruptions (`Covid` shutdowns, supply chains, China zero-Covid, Ukraine war, weather) concentrated in oil, food, and shelter (`MMT-19` context, `L11–28`).
- **Impact:** `C-FTPL-EP` (`FTPL-19`, `FTPL-20`: *"Our current inflation stemmed from a fiscal shock... $5 trillion fiscal helicopter drop"*; supply shocks only move relative prices) and `C-MMT-RETRO` (`MMT-19`, `MMT-20`) are **making competing causal attributions about the 2021–22 US pandemic inflation**, even though written 7 months apart. Invoking a date/explanandum mismatch (`onset` vs `continuing`) understates a genuine substantive conflict (`type 9`/`12`).

### Finding PS-7 [Medium] — Omission of MWW's Expectations Treatment (§8.5, §11.5) and Kelton's NAIRU Unobservability Critique

- **Verified observation:** [MMT_FTPL_DISAGREEMENT_MAP.md](file:///Volumes/projects/formal_economics/research/milestone-2/MMT_FTPL_DISAGREEMENT_MAP.md) §3 (`expectations`, L68) states: *"The MMT sources use expectations of **inflation** (where at all)."*
- **Primary-source evidence:**
  1. In [mitchell_wray_watts_mmt_practice_2016.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/private/mitchell_wray_watts_mmt_practice_2016.raw.txt) §8.5 (PDF p. 171) and §11.8 (PDF p. 238), firms' **expectations of future costs** (catalogue pricing) and **expectations of whether a demand increase is permanent vs temporary** determine whether firms adjust output, overtime hours, or prices! And §11.5 (PDF pp. 224–226) explicitly analyzes expectations-augmented Phillips curves.
  2. In [kelton_deficit_myth_2020.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/private/kelton_deficit_myth_2020.raw.txt) PDF pp. 51–53, Kelton attacks the NAIRU as unobservable and inferred ex post from inflation—precisely the same **residual-inference trap** that Claude (`Disagreement.lean`: `residual_capacity_always_fits`) rightly identifies in MMT's own "internal speed limit / full-employment wall" (`MMT-11`, `MMT-12`). Citing Kelton's own NAIRU critique would have sharpened Map §4.5 symmetrically.

### Finding PS-8 [Low] — Minor Paraphrase and Unsourced Survey Claim (`MMT-17`)

- **Verified observation:** In [INFLATION_PRIMARY_SOURCE_CORPUS.md](file:///Volumes/projects/formal_economics/research/milestone-2/INFLATION_PRIMARY_SOURCE_CORPUS.md) §4 (L175), Claude writes that OP 65 *"cites survey evidence that 'only 29 percent of the first round of checks was spent on consumption...'"* Reading [levy_op65.raw.txt](file:///Volumes/projects/formal_economics/research/milestone-2/sources/open/levy_op65.raw.txt) in full (74 lines) shows OP 65 gives the `29 percent` / `34 percent` numbers in parentheses **without citing any survey or source**. Claude appropriately flagged the 29% figure as unchecked in Handoff §9, though calling it "survey evidence" slightly over-specifies the text.

---

## 5. Summary Separation: Verified Findings vs Interpretations vs Unresolved Questions

- **Verified (directly observed in files/tools):** All 46 quotes exist verbatim; `FTPL-11` arithmetic and all 8 Kirkby line references are exact; Cochrane's Book (`§1.2, §1.4, §9.6, §23.2`), JEP (`§§4, 6`), Hoover (`§1, §3`), Blog (`FTPL-17`), and unused `cochrane_rba_2023.pdf` contain the multi-period inflation, NKPC, and direct MMT/JG/Kelton passages documented above; Kelton (`pp. 45–47`) and MWW (`§§8.5, 11.2, 11.5, 11.8`) contain the semantic shifts and expectations discussions documented above; Wray's `OP 70` explicitly contests the `$5T` fiscal cause of pandemic inflation.
- **Interpretations (reviewer assessment):** That omitting multi-period FTPL and direct FTPL-on-MMT passages causes the Map to over-attribute disagreement to `type 8` (different questions) and overstate `FTPL-08`/`MMT-08` consensus; that Kelton/MWW's inflation-definition shift poses a real falsifiability hazard for `MMT-18`.
- **Unresolved questions (cannot be settled from files on disk):**
  1. What Cochrane wrote in missing Book Chapter 21 ("The COVID-19 inflation", p. 489) and NBER working papers `w30328`/`w34257`.
  2. What MMT authors wrote *during* March 2021–November 2022 (the missing timing window) and in Fullwiler–Grey–Tankus (2019, FT Alphaville).
  3. Whether the 2021 MWW/Red Globe *Macroeconomics* edition or printed Cochrane (2023) text differs substantively from the 2016 CofFEE PDF and 2021/2023 author manuscript PDF.
  4. Direct verification of the 4 BLS CPI release figures and the underlying source of OP 65's `29%` check-spending statistic.
