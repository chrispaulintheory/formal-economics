# Inflation primary-source corpus (MMT and FTPL)

**Status:** Milestone 2 working corpus, 8 December 2026. Compiled by the primary researcher (Claude) for independent review by Astra.

**What this file is.** It lists the authentic passages used in the case study, with where each comes from, its date, its surrounding context, the author's own qualifications, and my reading of it. It keeps three layers apart:

- **Quotation.** The exact words, machine-checked against the source text.
- **Context and qualifications.** Also from the source. Short paraphrase is marked as paraphrase.
- **Interpretation.** Mine, labelled as such. Readings that could reasonably go another way are listed, not resolved.

**Verification.** Every quotation is stored once, verbatim, in [`corpus_quotes.yaml`](corpus_quotes.yaml). `python3 -I tools/locate_corpus.py` (run from this directory) searches the `pdftotext` output of each source. It ignores only whitespace and reports the PDF page of every quotation. The last run found all 46 quotations: 46 found, 0 failed. Printed page numbers below were read from each PDF's running heads. Where a source has no printed pages (both private ebooks), the PDF page index is given.

**Source files are not in git.** Open sources were downloaded to `sources/open/` and Chris's two purchased books are in `sources/private/`. Both folders are listed in `.gitignore`. This file quotes short passages for scholarly comparison only.

## 1. Timing frame (Chris's addition 2)

Chris asked that each statement be placed in time relative to what was known when it was written. US CPI-U, all items, 12-month change, not seasonally adjusted:

| Data month | 12-month change | Published | Source |
|---|---|---|---|
| February 2021 | 1.7% | March 2021 | BLS release of 13 Apr 2021 (comparison sentence) |
| March 2021 | 2.6% | 13 Apr 2021 | [BLS USDL-21-0651](https://www.bls.gov/news.release/archives/cpi_04132021.htm) |
| April 2021 | 4.2% | 12 May 2021 | [BLS USDL-21-0857](https://www.bls.gov/news.release/archives/cpi_05122021.htm) |
| June 2022 | 9.1% (largest since Nov 1981) | 13 Jul 2022 | [BLS TED](https://www.bls.gov/opub/ted/2022/consumer-prices-up-9-1-percent-over-the-year-ended-june-2022-largest-increase-in-40-years.htm) |

The 2021 figures were confirmed by a subagent reading the two archived BLS releases on 8 Dec 2026. A direct download of the releases was refused by the BLS server, and I did not try to get around that. Astra should check these four figures independently.

Each passage is tagged with one of four timing labels:

- **general:** a statement of theory, not about this episode.
- **ex ante:** about the episode, written before the April 2021 surge (data published 12 May 2021) was known.
- **during:** written after the surge began but before the June 2022 peak was known.
- **retro:** written after the peak was known.

| Timing | FTPL passages | MMT passages |
|---|---|---|
| general | FTPL-01 to 09, 13 to 16, 22, 23 | MMT-01 to 16, 22, 23 |
| ex ante | FTPL-17, 18 (27 Apr 2021; March data at 2.6% already public, and the authors note "Inflation and commodity prices are up sharply") | MMT-17, 18 (17 Feb 2021) |
| during | FTPL-10 to 12 (13 Dec 2021), FTPL-19 to 21 (29 Apr 2022) | none obtained |
| retro | none obtained | MMT-19 to 21 (6 Dec 2022) |

The timing coverage is **asymmetric**. That is a known limitation and affects how the comparison can be read (section 5). The two ex ante passages are not equally "early". Nersisyan and Wray wrote before the March 2021 figure. Cochrane and Hassett wrote after it, when a rise had begun.

## 2. Sources consulted

| Key | Source | Retrieved from | Status |
|---|---|---|---|
| Cochrane book | J. H. Cochrane, *The Fiscal Theory of the Price Level* (Princeton UP, 2023). Author-hosted PDF `fiscal_theory_short_website.pdf`. The front matter reads "c 2021", the preface is dated December 2021, and the PDF was created 21 Jan 2023. | johnhcochrane.com | **Partial copy.** The PDF holds printed pp. 3–51, 240–286, 316–360, 500–514, 517–557 and 560–651. Chapter 21, "The COVID-19 inflation" (p. 489), is **not** in it. The wording may differ from the printed 2023 edition, which I have not seen. |
| Cochrane JEP | "The Fiscal Theory of the Price Level: An Introduction and Overview", dated 13 Dec 2021 | johnhcochrane.com `Fiscal_theory_JEP.pdf` | Read in full. Not checked against the published journal version. |
| Fiscal Roots 2020 | "The Fiscal Roots of Inflation", draft dated 14 Sep 2020 | Squarespace link from search (author's site storage) | Read abstract and introduction |
| Fiscal Roots 2021 | Same paper, revision submitted to *Review of Economic Dynamics* (PDF created 27 May 2021). Published RED 45 (2022): 22–40. | johnhcochrane.com `decomposition-6m3p.pdf` | Abstract compared with the 2020 draft |
| Cochrane and Hassett | "Inflation: The Ingredients Are in the Pot, and the Fire Is On", NRO essay, reposted on the Grumpy Economist blog on 27 Apr 2021 | johnhcochrane.blogspot.com | Post body extracted from HTML. The NRO original's date was not checked. |
| Cochrane Hoover | "Inflation Past, Present and Future: Fiscal Shocks and Fiscal Limits", 29 Apr 2022 | hoover.org | Sections 1–2 read |
| MWW | W. Mitchell, L. R. Wray, M. Watts, *Modern Monetary Theory and Practice: An Introductory Text* (CofFEE, 2016) | Chris's copy (`sources/private`) | Chapters 8 (part), 11, 12.4 and the money chapter's tax subsection read. **Edition:** the front matter reads "First published in 2016". This is not the 2019 Red Globe *Macroeconomics* textbook, whose wording may differ. |
| Kelton | S. Kelton, *The Deficit Myth* (2020) | Chris's copy (calibre-converted ebook, no printed pages) | Chapter 2, the preface passage on COVID-19, a chapter 3 passage, and the chapter 2 notes read |
| Tymoigne and Wray | "Modern Money Theory 101: A Reply to Critics", Levy WP 778 (2013) | levyinstitute.org | Note 8 and surrounding page read. Astra's quotation verified, on printed p. 18 (PDF p. 19). |
| Levy OP 65 | Y. Nersisyan and L. R. Wray, "COVID Relief and the Inflation Warriors", One-Pager 65, 17 Feb 2021 | levyinstitute.org | Read in full |
| Levy OP 70 | L. R. Wray, "The Causes of Pandemic Inflation", One-Pager 70, 6 Dec 2022 | levyinstitute.org | Read in full |
| Kirkby | LeanEconomics/MonetaryEconomics at commit `5367db1` (5 Lean files and one lakefile) | raw.githubusercontent.com | Read. Not built. |

### Not obtained

| Source | Why it would matter | Limitation |
|---|---|---|
| Fullwiler, Grey and Tankus, "An MMT response on what causes inflation", FT Alphaville, 1 Mar 2019 | The most direct MMT statement on the causes of inflation. Kelton's note 32 cites it. | Behind the FT paywall. Secondary summaries exist and were **not** used. Needs FT access. |
| Cochrane (2023), ch. 21 "The COVID-19 inflation" | His fullest retrospective on the episode | Missing from the author-hosted partial PDF. Needs the printed book or a library ebook. |
| Cochrane (2022), "Inflation past, present and future" in the NBER version, and NBER w30328 and w34257 | Later retrospectives | nber.org refused automated download. I did not get around the block. |
| Leeper (1991) *JME*, Sims (1994) *Economic Theory* | The original statements of the active and passive regime conditions | Journal paywalls. Cochrane's manuscript §1.8 states the conditions instead. |
| Wray and Nersisyan, 4 May 2023 Levy presentation | MMT retrospective | The URL returned HTML, not the PDF |
| Any MMT statement dated Mar 2021 to Nov 2022 | Needed for symmetric "during" coverage | Not searched to completion. Candidates: Kelton's Substack, Mitchell's blog. This is a priority for the next step. |
| Any FTPL statement dated after the June 2022 peak, other than the book | Needed for symmetric "retro" coverage | As above. Ch. 21 is the obvious candidate. |

## 3. FTPL passages

Each entry gives the id, location, quotation, context and qualifications, then my interpretation. The PDF page of each quotation is in the locator output.

### General theory

**FTPL-01**, Cochrane book §1.1, p. 4. "Debt B0 is predetermined. The price level P1 adjusts to satisfy (1.1). We just determined the price level. This is the fiscal theory."
*Context.* A one-period model. Bondholders redeem B0 one-period zero-coupon bonds for newly printed cash, and taxes P1 s1 are paid in cash at day's end. "The world ends on day 2, so nobody wants to hold cash or bonds after the end of day 1." Equation (1.1) is B0/P1 = s1.
*Interpretation.* The verb "adjusts" carries the causal claim. The direction (P adjusts, B is given) comes from B0 being predetermined together with an unstated premise about s1 that §1.8 makes explicit (see FTPL-04 and 05). Read alone, the passage could be taken as the "rearranged equation" caricature that Chris warned against. The surrounding text rules that reading out.

**FTPL-02**, §1.2, p. 5. "Equation (1.1) is one equilibrium condition of a model, not a full model on its own, just as price = present value of dividends is one equilibrium condition of a full model."
*Context and qualifications.* The next sentences say the full model is a "representative agent, constant endowment, flexible prices, etc."
*Interpretation.* This is an explicit author-side qualification. In the base model productive capacity is a constant endowment, so it is not a variable at all. That is directly relevant to the comparison with MMT, whose central variable is spending relative to capacity (section 4).

**FTPL-03**, §1.2, p. 5. "The “government” here unites treasury and central bank balance sheets. All debt B is debt in private hands, cancelling out central bank holdings of treasury debt."
*Interpretation.* An explicit system-boundary choice: a consolidated government. It connects to Milestone 1 DD-1 and to Astra's M1 finding 2. The MMT sources also frequently treat "government" as currency issuer in the consolidated sense ("Uncle Sam", Kelton). The boundary is **shared**, which matters because it removes one candidate source of disagreement.

**FTPL-04**, §1.8, p. 15. "B0 /P1 = s1 is an equilibrium condition, not a government budget constraint. The government could leave cash M1 outstanding overnight. People who don’t want to hold cash overnight drive the equilibrium condition."
*Context.* The budget constraint that holds at any price is B0 = P1 s1 + M1 (1.15). Equation (1.14) follows from adding consumer demand M1 = 0.
*Interpretation.* Cochrane separates three things: an accounting relation (1.15), a behavioural premise (no demand for overnight cash), and an equilibrium condition (1.14). That is exactly the separation the claim schema requires.

**FTPL-05**, §1.8, p. 17. "Both active and passive fiscal regimes include the valuation equation (1.14) as an equilibrium condition. They differ on the direction of its causality, the mechanism by which it comes to hold, and how governments behave for a price level away from the equilibrium which we observe."
*Interpretation.* **This is the author stating disagreement type 7**: the same mathematical relationship with different causal readings. It is formalised in `Determinacy` in the Lean module. Determinacy comes from the rule premise (active versus passive), not from the equation.

**FTPL-06**, §1.8, p. 17. "All we see in the data is B0 /P1 = s1 . The two views are observationally equivalent, at least before we add identification or other restrictions."
*Interpretation.* The author states type 11, observational equivalence. The qualification "at least before we add identification or other restrictions" matters, and EMPIRICAL_DISCRIMINATION.md builds on it.

**FTPL-07**, §2.3, p. 27. "The basic intuition is “aggregate demand,” just as in the one-period model. If government bonds are worth more than the present value of surpluses, people try to get rid of government bonds. The only way to do so, in the end, is to try to buy more goods and services, thereby bidding up their prices."
*Context.* This is the section "Equilibrium Formation". It gives three "stories" corresponding to violated consumer optimality conditions. The section heading asks "What force pushes the price level to its equilibrium value?"
*Interpretation.* **The FTPL equilibrating mechanism is described in demand-and-bidding language very close to MMT's** (compare MMT-12, "That bidding process pushes prices higher"). The two differ in what triggers the excess demand (a revaluation of bond wealth versus spending beyond capacity) and in what absorbs it (prices only, given fixed endowment, versus output first, then prices). The mechanism stage is shared. The trigger and the absorption are where they differ.

**FTPL-08**, Part I Introduction, p. 3. "As one simple story, the fiscal theory of the price level answers: Money is valued because the government accepts money for tax payments."
*Interpretation.* A tax-driven account of money's value. MMT-08 says "We can conclude that taxes drive money." **Both schools ground the value of fiat money in tax liabilities.** They differ in what anchors the *level* of that value: the present value of surpluses (FTPL), versus "what must be done to obtain it" under a Job Guarantee (MMT-09). This is one of the clearest cases of a shared foundation that the "MMT versus FTPL" framing hides.

**FTPL-09**, JEP §2, p. 3. "That the present value of surpluses matters, not the immediate surplus or deficit, is important. Fiscal theory does not tie inflation tightly to current deficits and debts, which is fortunate because there is little immediate correlation between debt, deficits and inflation."
*Interpretation.* A scope statement. FTPL does not predict that current deficits cause inflation. Any comparison of "deficits cause inflation" claims misattributes this view to FTPL.

**FTPL-13**, JEP §7, p. 12. "Whether inflation causes surpluses to change or surpluses cause inflation to change leaves no trace in equilibrium dynamics."
*Interpretation.* The author's own statement that time-series data cannot settle the direction of causality in the valuation equation.

**FTPL-14**, JEP §5, p. 9. "This is an identity, not a theory, and holds in all models."
*Context.* This refers to the linearised present-value decomposition of unexpected inflation into surplus news and discount-rate news, used in "Fiscal Roots".
*Interpretation.* **The author labels his own decomposition an identity.** An attribution of inflation to its "fiscal roots" by that decomposition is therefore an accounting of terms, not a causal identification. This is the FTPL parallel to MMT-03 (see section 4, "Identities read causally").

**FTPL-15 and FTPL-16**, "Fiscal Roots" abstracts. Sept 2020: "Discount rates, rather than deficits, account for most inflation variation, and discount rates explain why large deficits often do not cause inflation." May 2021: "Discount rates account for much inflation variation, for the cyclical pattern of inflation, and why persistent deficits often do not cause inflation."
*Interpretation.* Between the two drafts the claim was weakened, from "most" to "much", and its contrast with "deficits" was dropped. I did not find any statement of the reason. The revision falls between the first episode-relevant data and the surge itself. I record the change without attributing a motive. It shows why publication date and version must be kept.

### About the episode

**FTPL-17 and FTPL-18**, Cochrane and Hassett, NRO essay reposted 27 Apr 2021, *ex ante (early)*.
FTPL-17: "When demand soars and supply is constrained, inflation will rise. When people question policy and find it feckless, they expect more inflation, and inflation grows more and becomes entrenched."
FTPL-18: "Inflation comes when people don’t want to hold government bonds, or Fed reserves backed by government bonds, because they don’t trust the government to repay its debts."
*Context.* The essay asks "But will the pot boil?" and does not forecast a magnitude. It names inputs: "Inflation and commodity prices are up sharply", a Michigan survey expectation of 3.7%, and "Shortages of everything from lumber to semiconductors". Its main warning concerns the Fed's slow response and the fiscal difficulty of a disinflation.
*Interpretation.* FTPL-17 states a **demand-relative-to-constrained-supply mechanism** in words an MMT author could have written (compare MMT-11). FTPL-18 states the fiscal-backing mechanism. The FTPL-aligned authors, writing ex ante, invoke both. That is direct evidence for the "compatible mechanisms" possibility (type 10), at least within this essay. It is also a co-authored, op-ed-length piece, and Hassett is not an FTPL theorist. Treat it as Cochrane's public framing, not as the formal theory.

**FTPL-10 to 12**, JEP §10, 13 Dec 2021, *during*. "As I write in December 2021, inflation has suddenly surged." and "If people do not expect that any of that new debt will be repaid, it suggests a 38% price-level rise. If people expect Treasury debt to be repaid by surpluses but not reserves, then we still expect $2,506 / $16,924 = 15% cumulative inflation." The author's own qualification follows: "This is speculation, and I include it only as an indication of how a fiscal theory analysis can, and I hope will, proceed."
*Context.* The section calls the event "a classic fiscal helicopter drop" and then asks "Why do people expect this debt not to be repaid, in full or in part, and apparently they did expect the debt of 2008-2020 to be repaid?" It offers three candidate answers: no mention of repayment, lower discount rates in the earlier era, and debt "directly created as new reserves and sent to people likely to spend it".
*Interpretation.* The 15% and 38% figures are **conditional bounds**, each set by an assumption about which debt people expect to be repaid. They are not estimates of expected backing. The author flags the whole analysis as speculation. The key unobservable, expected repayment, is not measured. The arithmetic is mine to check: (5,076 + 2,506 − 1,232) / 16,924 ≈ 37.5% and 2,506 / 16,924 ≈ 14.8%. Both match the stated rounding.

**FTPL-19 to 21**, Cochrane Hoover, 29 Apr 2022, *during*. FTPL-19: "Our government printed up about $3 trillion in extra money, and sent it out as checks. It borrowed another $2 trillion and sent more checks." FTPL-20: "A supply shock can raise the price of affected goods relative to others, and relative to wages. It does not raise all prices and wages together." FTPL-21: "(At least not directly. One has to work the supply shock into a Phillips curve. It has to become part of the wage and price stickiness part of a model."
*Context.* The abstract begins "Our current inflation stemmed from a fiscal shock." The paper then argues that the Fed's slow response is a separate question from the root cause: "The issue is not root cause, but lack of response."
*Interpretation.* FTPL-20 and 21 are the most important passages for the language question. Cochrane rejects a "supply shock" explanation of **aggregate** inflation on the grounds that supply shocks change **relative** prices. He then qualifies this himself: a supply shock can affect aggregate inflation through wage and price stickiness. MWW's conflict theory (MMT-04, 05) is precisely an account of how a cost shock is "worked into" ongoing inflation through wage and price setting. So "supply shock" means different things in the two literatures, and Cochrane's own parenthesis concedes the channel MMT relies on. Section 4 of the disagreement map develops this.

## 4. MMT passages

### General theory

**MMT-01**, MWW §11.2 (PDF p. 218). "Inflation is the continuous rise in the price level, so, the price level has to be rising for a number of time periods. A once-off price rise is not an inflationary episode."
*Context.* Learning objective 1 for the chapter: "Understand how inflation is defined and the sufficient condition for its persistence." The section also says cyclical price adjustments around normal capacity are not inflation.
*Interpretation.* An **explicit definition that excludes a one-time level jump**, which is the basic FTPL response to a fiscal shock with short debt and flexible prices. "Inflation" is therefore a type 1 term (same word, different meaning) between the two sources (formalised in `Controls.Definitions`).

**MMT-10**, Kelton ch. 2 (PDF p. 46). "Inflation means a continuous rise in the price level."
*Interpretation.* The same definition as MWW. Kelton then measures it with standard indices (CPI-U, PCE and others), which, read month by month, do count one-time jumps. The definition and the measurement she refers to do not match exactly. I flag this as an unresolved ambiguity rather than an inconsistency.

**MMT-02 and MMT-03**, MWW §11.8 (PDF pp. 237–238). MMT-02: "Demand-pull inflation refers to the situation where prices start accelerating continuously because nominal aggregate demand growth outstrips the capacity of the economy to respond by expanding real output." MMT-03: "We have learned from the National Accounts, that aggregate demand is always equal to GDP or PY. It is clear that if there is growth in nominal spending that cannot be met by an increase in real output (Y) then the general price level (P) has to rise."
*Interpretation.* MMT-03 derives a price rise from an accounting identity, nominal spending ≡ PY. The identity guarantees that **if** nominal spending rises **and** Y does not, then P rises. It does not say whether spending drives P or P drives measured spending, and it does not say why Y cannot respond. Those come from MMT-02's causal "because" and from the capacity premise. **This is structurally the same move FTPL is often accused of with B/P = S**, and should get the same scrutiny (Chris's §8). Like Cochrane, MWW surround the identity with behavioural content (mark-up pricing, MMT-06; capacity bottlenecks, MMT-07).

**MMT-04 and MMT-05**, MWW §11.9 and §11.11 (PDF pp. 241, 243). MMT-04: "The problem arises when the sum of the distributional claims (expressed in nominal terms – money wage demands and mark-ups) are greater than the real output available measured at current prices and neither bargaining party desires to concede to the other in real terms." MMT-05: "A cost-push inflation requires certain aggregate demand conditions for it to be sustained. In this regard, it is hard to differentiate between an inflationary process which was initiated from supply-side pressure from one that was initiated by demand pressures."
*Interpretation.* MMT-05 is an author-side admission of **underidentification between initiating causes**, the MMT counterpart of FTPL-06. Both schools, in their own words, say their data cannot easily tell which of their own mechanisms started an inflation.

**MMT-06 and MMT-07**, MWW §8.4 (PDF p. 170). MMT-06: "Firms in aggregate will supply as much real Y* output (goods and services) as is demanded at the current price level set according to the mark-up rule described above." MMT-07: "In reality, bottlenecks in production are likely to occur in some sectors before others and so cost pressures will begin to mount before overall full capacity output is reached."
*Interpretation.* Below capacity, the price level is set by mark-up over unit costs, and demand moves output, not prices (a reverse-L aggregate supply curve). MMT-07 qualifies this with sector-level bottlenecks. This is the **price-adjustment closure** that conflicts with FTPL's frictionless flexible-price closure (`Controls.Closures`). Neither side holds its closure universally: Cochrane adds sticky prices, and MWW add bottlenecks.

**MMT-08 and MMT-09**, MWW (PDF pp. 127, 267). MMT-08: "We can conclude that taxes drive money." MMT-09: "The currency’s value is determined by what must be done to obtain it. The currency will be worth the amount of labour it can buy on the margin, which is the wage paid in the JG program."
*Context.* MMT-09 adds a qualification immediately afterwards: "To be sure, the anchor is not tight."
*Interpretation.* MMT-09 is a **theory of the price level** (the value of the currency) that depends on an institution, a Job Guarantee buffer stock, that did not exist in the US in 2021–23. So the MMT price-level anchor is out of scope for the episode by its own scope condition. The MMT explanation of the episode therefore rests on the inflation (rate) mechanisms (MMT-02 to 07), not on a level anchor. FTPL, by contrast, offers a level theory that it claims applies under current institutions.

**MMT-11 to 13**, Kelton ch. 2 (PDF pp. 49, 70). MMT-11: "But as an economy moves closer to its full employment limit, real resources become increasingly scarce. Rising demand can begin to put pressure on prices, and bottlenecks can develop in industries that are experiencing the greatest strain on capacity. Inflation can heat up. Once the economy hits this full employment wall, any additional spending (not just government spending) will be inflationary." MMT-12: "That bidding process pushes prices higher, giving rise to inflationary pressures. To mitigate that risk, the tax needs to offset enough current spending to free up the real resources the government is trying to hire." MMT-13: "At its core, MMT is about replacing an artificial (revenue) constraint with a real (inflation) constraint."
*Interpretation.* In MMT-12 taxes matter to inflation because they **reduce current private spending**. In FTPL they matter because **expected future surpluses back the debt** (FTPL-08, 09). Both schools say "taxes affect inflation". The mechanism, timing and causal role differ (type 1 for "taxes matter" and type 7 for the causal reading). MMT-11 says "any additional spending (not just government spending)". MMT's inflation constraint is therefore not specifically fiscal, which is another scope difference.

**MMT-14**, Kelton ch. 2 note 32 (PDF p. 252). "MMT recognizes that inflation can increase for reasons that have little or nothing to do with excess demand pressures."
*Interpretation.* An author qualification that the demand-pull mechanism is not the whole MMT account.

**MMT-15**, Kelton ch. 3 (PDF p. 83). "MMT has emphasized that rising interest income can serve as a potential form of fiscal stimulus."
*Interpretation.* Compare Cochrane, JEP §1 (FTPL-23): if the Fed raises rates by 5% at 100% debt to GDP, "The government must tighten fiscal policy by $1 trillion per year, or borrow against credible future tightening. If it does not do so, even higher inflation must result." **Both sources hold that higher interest payments on government debt can be inflationary without a fiscal offset**, through different mechanisms: interest income spent (MMT) or a lower present value of backing (FTPL). This is an authentic example of a partially convergent claim reached by different routes.

**MMT-16**, Tymoigne and Wray (2013), note 8, p. 18. "We recognize that inflation can result before full employment, and that government’s spending (or taxing) policies can contribute to inflation through, for example, creating full employment."
*Context.* As Astra reported, the note qualifies a reply to Palley about whether full employment requires a balanced budget. Verified.

### About the episode

**MMT-17 and MMT-18**, Nersisyan and Wray, 17 Feb 2021, *ex ante*. MMT-17: "The propensity to consume out of these checks will not be high, as most people will use them to pay down debts or replenish savings". MMT-18: "What little boost to consumption they will provide can be handled without inflation, as production around the world has rebounded sufficiently."
*Context.* The piece describes the proposed package (almost $2 trillion) as "relief, not stimulus". It cites survey evidence that "only 29 percent of the first round of checks was spent on consumption, while 34 percent was used to pay down debt and the rest was saved". I have not checked that figure's source. It argues the COVID crisis "hit the supply side of the economy first".
*Interpretation.* MMT-18 is a **dated, conditional, falsifiable forecast**. It depends on two premises: a low propensity to consume and recovered global production. Inflation did rise sharply afterwards. Whether the forecast failed because a premise was wrong (consumption or supply) or because the mechanism is wrong is exactly what the method should separate. The text cannot tell us which, and EMPIRICAL_DISCRIMINATION.md treats it as an open question.

**MMT-19 to 21**, Wray, 6 Dec 2022, *retro*. MMT-19: "While demand has largely recovered, supply has not. The continuing inflation pressures still come mostly from the supply side—which is typical, at least for the United States." MMT-20: "The important point is that relief should have been focused on restoring and improving the supply side of the economy rather than on restoring demand in the face of supply-side shortages." MMT-21: "The evidence in the United States now is that inflation is not accelerating and is likely to gradually fall."
*Context.* The piece names oil, food and shelter as the three components behind all US high-inflation periods since 1970. It says "Some falsely claim that Modern Money Theory (MMT) policy guided the Covid relief spending". It forecasts: "I expect we will (again) suffer stagflation."
*Interpretation.* MMT-19 explains the *continuing* pressure in late 2022. It does not explain the 2021 onset. MMT-20 is partly normative ("should have been"). MMT-20 also concedes implicitly that restoring demand during supply shortages contributed to inflation pressure, which is in tension with MMT-18's forecast and close to FTPL-17's mechanism. MMT-21 and the stagflation forecast are new ex ante predictions, scoreable against 2023 data. Scoring them is outside this milestone's evidence and is listed as a follow-up.

## 5. What the timing frame shows (and does not)

- The two ex ante passages are **conditional** forecasts with **different conditioning variables**. Nersisyan and Wray condition on spending propensities and global supply. Cochrane and Hassett condition on demand, constrained supply, expectations and the Fed's response. Neither states a number.
- The two schools' **retrospective or during** explanations come from different dates (Cochrane April 2022, while inflation was rising; Wray December 2022, after the peak) and explain different objects. Cochrane explains the onset of 2021. Wray explains the "continuing inflation pressures" of late 2022. Treating these as competing answers to one question would be a type 8 error: different aspects of the same phenomenon.
- **A successful retrospective is not predictive evidence** (Chris's point). By this standard the strongest single item in the corpus is MMT-18: it was dated, it was ex ante, and it was followed by an outcome that looks adverse. Its evidential weight depends on which premise failed, and the corpus cannot establish that. FTPL-17 and 18 were too qualitative ("will it boil?") to be scored strictly.
- I did not find, and so did not quote, any FTPL source predicting before 2021 that the 2020–21 transfers would cause inflation. FTPL-15 (Sept 2020) emphasised that "large deficits often do not cause inflation". That is not a failed prediction (it is a statement about the post-war average), but it is part of the information-time record.

## 6. Open source tasks

1. Obtain the FT Alphaville piece and Cochrane ch. 21 (both need access).
2. Search for MMT statements made between Mar 2021 and Nov 2022, and FTPL statements made after Jun 2022, to close the timing asymmetry.
3. Check the 29% survey figure cited in OP 65 against its source.
4. Confirm the NRO publication date of the Cochrane and Hassett essay.

## 7. Passages added for the language analysis

**FTPL-22**, JEP §2, p. 3. "This is an economic model, not just a story. Stories are often wrong, especially in monetary affairs. To believe that this is a coherent story, you should check that objectives, budget constraints and equilibrium conditions are written down and solved correctly." The author states his standard of explanation (map §4.6).

**FTPL-23**, JEP §1, p. 1. "The government must tighten fiscal policy by $1 trillion per year, or borrow against credible future tightening. If it does not do so, even higher inflation must result." Context: the scenario of a 5-point rate rise at 100% debt to GDP. Compare MMT-15.

**MMT-22**, MWW §2.1. "All disciplines have their own language and way of thinking." The authors say directly that their discipline has its own vocabulary.

**MMT-23**, MWW ch. 2 learning objectives. "Note the importance of referring to the stylised facts in analysing theory and policy prescription." The authors state their standard of explanation (map §4.6).

---

## Milestone 3 addendum

- **Correction to the MMT-17 note (review PS-8).** OP65 gives the 29 and 34 percent figures in parentheses without citing a survey or any other source. "Cites survey evidence" over-specified the text. The figure remains unverified.
- **Additions.** Twenty-three quotations were added in Milestone 3 (FTPL-24 to FTPL-32, MMT-24 to MMT-37). Each was located verbatim by `tools/locate_corpus.py`: 69/69. Their context and reasons are in `research/milestone-3/CORPUS_ADDITIONS.md`.
