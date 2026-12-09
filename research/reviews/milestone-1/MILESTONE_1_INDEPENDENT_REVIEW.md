# Milestone 1 independent scientific review

**Decision, 8 December 2026.** Accept the Lean result. Retain the implementation as a small model of which modeled actors can create instruments and have generic permission to obtain them. Require a different witness before using it to classify an actual payment failure. The strongest result is a counterexample to a universal inference. One can specify an issuer with operational capacity and a binding legal restriction without logical contradiction. The weakest inference is from the absence of two flags to a voluntary default. The project's own US example exposes the gap.

## What was reviewed

Local checkout `/Volumes/projects/formal_economics`, branch `main`, initially clean, HEAD and local `origin/main` both `8b82242d690bb49eb515d0be5507bb753e42efd9`. The Git remote is `https://github.com/chrispaulintheory/formal-economics.git`. The public web viewer did not retrieve that repository. A subsequent GitHub API query independently returned the same commit for remote main. The license is Apache-2.0.

- `lean/FormalEconomics/MonetaryObligations.lean` is the entire model and proof development. `lean/FormalEconomics.lean` imports it. Lake builds that library as the default target. `lean/scripts/PrintAxioms.lean` is a separate, manually enumerated audit. The manifest lists zero packages. Lean 4.36.0 is pinned and both auto-implicit options are disabled.
- `README.md`, `PROJECT_CHARTER.md`, `DESIGN_DECISIONS.md` (DD-1 through DD-12), `OPEN_QUESTIONS.md`, `ARGUMENT_TEST_SET.md`, `FORMAL_ECONOMICS_HANDOFF.md` and `research/MATHECONLIB_NOTES.md` explain goals, objections, cases and provenance. The handoff predates the implementation. The ignored `research/matheconlib/` is a separate source checkout. There is no tracked CI pipeline, regression-test target, transaction ledger or observational dataset.
- **Informational — completion status.** The charter's checklist still has open items, including owner agreement, source validation, authentic argument tests, external review and an upstream discussion. All 20 real argument slots are empty. ARG-000 is explicitly illustrative. Its R1 describes inability to *obtain* an asset, yet it maps to a test for inability to *create* it. It already demonstrates a translation error. Treat “completed” as delivery of the first formal module. This audit does not warrant marking the wider charter complete.

**Independent verification.** The existing checkout built, then a second build from an archive of the exact commit compiled both modules in a fresh directory. Both builds exited 0 and emitted no warnings. There are 35 named theorems and 35 matching axiom reports. Twenty-two use only propositional extensionality, eleven also use soundness of quotient equality, and two use both plus classical choice. These are standard logical foundations. Economic assumptions enter through definitions, Boolean fields and case constructors. The build verifies their consequences. The [theorem inventory](THEOREM_AUDIT.md) gives the exact premises, conclusions, proof dependencies, interpretations and scope of each result.

## Findings in order of consequence

Severity measures the cost of using the result for its stated scientific purpose. **Critical** means a central real-world inference fails even in a supplied example. **High** means a change of interpretation or case construction can reverse the intended inference. **Medium** concerns reproducibility, restricted scope or materially misleading labels. **Low** concerns a local correction. No proof-integrity defect was observed.

1. **Critical — there is no settlement witness.** At lines 150–180, `HasCapacity` means every required asset has an issuer somewhere inside a list. `HasAuthority` allows a different actor with permission to create **or obtain** that amount. `CanSelfSettle` requires both flags on the same actor *for each asset*. For `usMemberwise 770` and `usBond 500`, Lean checked the tuple **(true, true, false, [choice])**. Neither negative flag fires. Line 95 describes choice as being able to pay and declining. Neither prerequisite is established. Conversely a Treasury with available cash, an authorized instruction and a functioning fiscal agent can pay without issuing reserves. Giving it zero available cash and blocking all receipts until tomorrow changes the answer for a payment due today, with identical M1 inputs. No function of those inputs can distinguish these worlds. Name the flags as tests of coverage and require a funded, permitted action by the deadline to claim feasibility.
2. **High — accounting consolidation is being asked to confer power.** Lines 359–381 already grant `usConsolidated` both flags before `boundary` selects it. `consolidation_changes_conclusion` (602) genuinely changes only the boundary, holding the obligation and the fields fixed. It establishes sensitivity to including a synthetic actor. `consolidation_convention_matters` (613) shows that listing the actual members separately produces a different answer. There is no accounting identity, novation, delegation, instruction, fiscal-agent operation or transfer in either proof. Individual authority, collective coverage, legal identity, accounting perimeter and feasible coordination require different evidence. Accounting practice eliminates reciprocal positions and flows when presenting a group. It supplies no signatory. [IMF, Government Finance Statistics Manual 2014, ch. 3](https://www.imf.org/external/pubs/ft/gfs/manual/2014/gfsfinal.pdf)
3. **High — the surplus condition collapses to a permission bit.** From lines 188–205 and 229–235, Lean checked `SurplusRequired R o = !HasAuthority R o` for every regime and obligation over the case types (the proof is type-independent). Even consent to obtain funds by creation counts as borrowing permission. No lender, refinancing, existing asset stock, feasible tax collection, or time interval is required. Selling an asset can fund a payment without increasing the fiscal primary surplus. An actor with ten dollars on deposit, ten due, and zero new borrowing permission can pay with a balanced current budget. The model would still set the surplus flag. Publish the theorem under its exact route convention. An actual necessary-surplus claim needs an exhaustive financing identity, initial stocks, timing, asset sales and constrained alternatives.
4. **High — default labels conflate scope, causation and willingness.** Lines 89–101 and 171–180 admit multiple labels simultaneously (`us_treasury_alone_beyond_headroom`, 499). The enumeration does **not** force mutually exclusive lists. It also lacks a payment event, grace period, partial payment, actor responsible, and a relation between layers of explanation. With a due payment of ten and cash of six, the immediate four-unit gap may stem from a binding financing rule that lawmakers declined to change. The gap is necessary for failure *through that cash-only path*, not sufficient if another path exists. The legal limit contributes if the counterfactual authorized issue would succeed in time. Political inaction is a cause only relative to a specified feasible intervention and votes. An outage can prevent payment with cash in hand. Keep separate observations of balances, disabled actions, and decisions. An enumeration of tags is adequate for reporting multiple checks, inadequate for assigning causes.
5. **High — the amount has no contractual conversion.** Lines 103–112, 148–162 and 339–345 distinguish two field names but give them the same `Asset` type. Authority is tested at the *same natural number* for dollars and gold. A USD 35 promise convertible at USD 35 per troy ounce exposes one ounce, not 35 ounces. Even an internal convention measuring every asset in billions of dollar-equivalent would require a price, valuation date and conversion rule. A USD-indexed peso-payable bond needs the fixing, payer and units. Changing denomination alone leaves every classification unchanged. Split unit of account from instrument and supply a delivery quantity for each exercise branch.
6. **High — several case outputs load institutional conclusions into their inputs.** Lines 359–372, 402–415 and 445–457 hard-code, respectively, US payment access as borrowing headroom, an all-false gold permission, and unlimited ECB access under a switch. The gold permission alone introduces `.legalBar` even though the fixture grants an official conversion right. An obligation to deliver and a prohibition on obtaining new gold might coexist, but there is no sourced prohibition on delivery from inventory here. The Italy switch makes an open-ended commitment to any amount by construction. Reclassify these as fictional variations until action-specific institutional evidence supports them.
7. **Medium — dates are labels and the quantifier order differs from some prose.** `Regime.date` (126), `Obligation.due` (112) and denomination do not participate in the checks. `selfSettlement_depends_on_date` (621) compares the shortage flag in two records differing in conversion policy. Merely changing the date is provably inert. Lines 155 and 245–247 can be read as requiring one actor for all assets. Lines 167–169 actually say “for every asset there exists an actor.” A test with two assets and disjoint issuers passes self-settlement with no actor able to create both. Positive amounts, valid dates and nonempty boundaries are not required. Even `utahBond 0` admits shortage. Scope descriptions should follow the quantifiers and the unit of observation.
8. **Medium — the charter's certainty ladder obscures distinct validation questions.** In `PROJECT_CHARTER.md` the different kinds of justification are valuable, but a theory-laden definition can be precise and inadequate. A source can be authoritative but inapplicable to this instrument or expired. A conditional inference can be deductively valid under an empirically false hypothesis. Preserve separate records for derivation, interpretation, time-scoped authority, identification and predictive performance. ARG-000's treatment of future support as an institutional premise should distinguish legal eligibility from discretionary future exercise.
9. **Low — numerical fixture and documentation precision.** Line 395 sets 770, a difference of rounded headline figures from October. The official October 30 margin is 776.921 billion. The 500/1000 examples fall on the same sides of both thresholds. A 775 example changes outcome under the more accurate figure. Neither figure measures spending authority on December 8 or at a March maturity.

## Ontology and adequacy

| Code or missing concept | What the representation admits | Limit on interpretation |
|---|---|---|
| `E`, `Cases.Entity` (326–337) | Generic participant type. Named treasuries, authorities, jurisdictions, an aggregate, domestic private and foreign official sectors share one enumeration. | A government sector, a legal obligor, an account holder and a representative creditor are different roles. A new generic E can include a commercial bank. The existing cases cannot distinguish a commercial-bank depositor from its settlement bank. |
| `A`, `Cases.Asset` (340–345) | Named currencies and gold may be delivered or used as units. | An issuer creates a *particular liability*. Dollars include bank deposits, reserve balances, notes and other dollar claims with different issuers and access rules. Gold is a real asset. Reserve issuance and Treasury coinage are different operations. Commercial-bank loan origination creates a deposit. [Bank of England, Money creation in the modern economy](https://www.bankofengland.co.uk/quarterly-bulletin/2014/q1/money-creation-in-the-modern-economy) |
| `Obligation`, `usBond`, `btp`, `argentinaBond` | Directed nominal promise with a single amount and date. “Debt” has no additional definition. | No coupon schedule, due-and-unpaid status, market price, holder class transfer, governing law or payoff conversion. A stock of debt needs decisions about valuation and which claims cancel on consolidation. |
| `Date`, `Amount` (83–87) | Discrete snapshots and nonnegative quantities. Good for finite examples. | A zero or invalid calendar date can be entered. A due date cannot select a rule. The integer restriction is secondary to the absence of units, stocks and flow intervals. |
| `canCreate`, `legallyMay` (127–128) | Independent operational and legal Boolean inputs. | No amount or deadline for creation. Permission has amount but no action, purpose, beneficiary, statutory basis or jurisdiction field. A legal permission to borrow is neither spending authorization nor a willing lender. The fixtures default unlisted combinations to false, with no separate encoding of missing evidence. |
| `boundary`, `usMemberwise` | Select one or more actors whose flags count. Lists can be empty, duplicated or omit the debtor. | No operation consolidates accounts, preserves assets, delegates authority or resolves competing obligations. Two individually successful queries can reuse the same borrowing headroom. |
| `convertsTo`, `requiredAssets` | One optional alternative depends on holder and original asset. The list checks preparedness for either demand. | A right to redeem dollar balances after a bond pays differs from a gold clause in a bond. No exercise election, exchange rate, quantity, time window, multiple options or inventory. Requiring ability to cover every option differs from delivering both at once. |
| `HasCapacity`, `HasAuthority`, `CanSelfSettle` | Separate and joint coverage over assets. A useful comparison of capability vectors. | There is no predicate for legal payment authority independently of funding, funded settlement, institutional insolvency, bankruptcy proceedings or present-value solvency. Monetary sovereignty is unnamed. A dated vector of issuance, redemption, access and legal constraints is more informative than a country Boolean. |
| `DefaultCause`, `admissible`, `possibleCauses` | A computable filter over three labels. | Absence of a creator can be assessed even before the due date. It supplies no evidence of default or a counterfactual explanation. |
| `SettlementRoute`, `routeAvailable`, `SurplusRequired` | Three mutually named routes with Boolean availability. | Ignores mixtures, cash balances and timing. A surplus is a flow over a period, borrowing is a financing transaction, and asset sales are a distinct operation. |
| `SettlementEffect` (136–142) | Names five possible subjects of empirical study. | No functions use it. No inflation, price-level, distributional, interest-cost or real-resource theorem follows. |

The generic types and the ability to change fixtures accommodate competing *assumptions about coverage*. Rival causal explanations cannot yet be expressed in this vocabulary. Useful strengths are the explicit holder field, the separation of legal and operational flags, public provenance discussions, executable negative examples, and the absence of empirical claims in the proof kernel. Preserve these.

## Institutional evidence

| Jurisdiction and model | Checked evidence | Modeling decision or missing evidence |
|---|---|---|
| US Treasury and Fed, lines 349–395 | The Fed describes a Treasury payment as a debit to the TGA and a credit to a depository institution. The debt ceiling limits outstanding covered debt. Payment of public-debt principal and interest has its own statutory pledge. Open-market purchases are subject to a separate authority. [Fed account operations](https://www.federalreserve.gov/monetarypolicy/bsd-background-202008.htm) · [31 USC §3101](https://uscode.house.gov/us/usc/119-134/t31/s3101/) · [§3123](https://uscode.house.gov/us/usc/t31/s3123/) · [Fed Act §14](https://www.federalreserve.gov/aboutthefed/section14.htm) · [Fed on Treasury purchases](https://www.federalreserve.gov/faqs/how-does-the-federal-reserve-buying-and-selling-of-securities-relate-to-the-borrowing-decisions-of-the-federal-government.htm) | A funded instruction can be processed with zero net borrowing headroom. A new auction needs legal room, demand and settlement before the deadline. Rollover can replace retiring debt without the same net increase. `usBond` calls its amount net new issuance in a comment, but the record holds one payment amount. Construe the 500/1000 cases as hypothetical *net financing* needs. No separate appropriation or expenditure permission was verified for them. |
| Headroom, 30 Oct 2026 | Table IIIC reports 41,103,996 minus 40,327,075 = 776,921 million. Table I reports TGA closing balance 951,593 million. Figures are published rounded to millions. [Treasury Daily Statement, pp. 1 and 3](https://fiscaldata.treasury.gov/static-data/published-reports/dts/DailyTreasuryStatement_20261030.pdf) | Distinct stocks with different constraints. They do not establish cash available for a particular future payment. No Dec 8 observation is needed to evaluate these illustrative comparisons. |
| US, 1970 and 1972, lines 397–415 | The Bretton Woods dollar-gold commitment applied at the official window for eligible foreign monetary authorities at USD 35/ounce. The US suspended convertibility on August 15, 1971. Contemporary Fed records also document limited direct Treasury certificate purchases, a lapse in 1970 and renewal. [US State Department historical account](https://history.state.gov/milestones/1969-1976/nixon-shock) · [Federal Reserve History](https://www.federalreservehistory.org/essays/gold-convertibility-ends) · [FOMC July 1970, p. 10](https://www.federalreserve.gov/monetarypolicy/files/fomcropa19700721.pdf) · [FOMC 1983 memorandum on expiration](https://www.federalreserve.gov/monetarypolicy/files/FOMC19830322Memo01.pdf) | Creditor class is an improvement over universal convertibility. Gold inventories and the two successive redemptions are missing. `us1970` and `us1972` inherit modern financing flags and October 2026 headroom in the tested examples. The foreign bond matured March 1971, before the 1972 snapshot. The domestic 1970 case uses a 2027 maturity. Isolate the historical window switch from claims about the whole regime. |
| Utah, lines 419–436 | Art. XIV §1 generally caps aggregate state indebtedness for specified purposes at 1.5% of assessed taxable property, subject to §2 defense exceptions. Subdivisions have distinct rules. [Utah Constitution, art. XIV](https://le.utah.gov/xcode/ArticleXIV/UC_AXIV_1800010118000101.pdf) | `limit` is a supplied amount, with no outstanding stock, valuation base or bond type. Authority to issue and available resources to service an outstanding bond need distinct evidence. |
| Italy/Eurosystem, lines 440–465 | TFEU art. 123 restricts overdrafts, credit facilities and direct acquisition of public debt. TPI is a discretionary secondary-market instrument tied to transmission risk and eligibility. [Treaty, art. 123](https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX%3A12016E123) · [ECB TPI decision, 21 July 2022](https://www.ecb.europa.eu/press/pr/date/2022/html/ecb.pr220721~973e6e7273.en.html) | Market support can lower financing costs. Its activation neither places the ECB under Italy's direction nor credits the Treasury with each maturing BTP's face value. Banca d'Italia's ability to execute operations under Eurosystem authority must be distinguished from unilateral Italian authority. No particular TPI activation, BTP contract or 2026 limit verified. |
| Argentina, lines 469–489 | The BCRA charter identifies the issuer of national notes and coins. Argentina's 2020 exchange prospectus specifies currency, paying-agent delivery and timing for new bonds. [Argentina, Law 24.144, charter art. 30](https://www.argentina.gob.ar/normativa/nacional/ley-24144-542/texto) · [Republic's SEC-filed prospectus, form of bond](https://www.sec.gov/Archives/edgar/data/914021/000119312520188103/d935251d424b5.htm) | A dollar bond demands a different asset from a peso issue. Nonissuers may acquire dollar deposits. Neither source verifies equal borrowing limits in both units, a 2027 maturity for these fixtures, or unrestricted access to BCRA financing. The peso case is hypothetical. |

## Recommendation and open questions

Prioritize a funded Treasury payment in which the actor issuing an instruction differs from the settlement agent. Observe whether changing one independently evidenced fact changes the feasible path. Preserve this module as the baseline for that comparison. The [two-week proposal](MILESTONE_2_PROPOSAL.md) names specific tests. Open research questions include which event discharges the contract, which account can be debited and by whom, whether time to process is binding, and when an assumption about market participation can be measured independently. External review of the legal sources and two-sided testing on real arguments remain outstanding.

## Reproducing the verification

The consequential commands and outcomes below distinguish a cache hit from compiling committed sources. Initial directory was the repository root. No dependency installation, source edit, push, issue or external submission was part of the audit.

```sh
git status --short --branch
git rev-parse HEAD
git rev-parse origin/main
git remote -v
git ls-files
cd lean
lean --version
lake --version
lake build
lake env lean scripts/PrintAxioms.lean
```

Initial status was `## main...origin/main`. Lean 4.36.0 release, arm64 Darwin, compiler commit `611c117bfaf7b7ae1cfcf246ce6fba31e8f509e9`. Lake 5.0.0-src+611c117. Default build succeeded (6 jobs). In a fresh shell at the root:

```sh
mktemp -d /tmp/fe-m1.XXXXXX
git archive HEAD lean | tar -x -C /tmp/fe-m1.vUolpr
cd /tmp/fe-m1.vUolpr/lean
lake build
lake env lean scripts/PrintAxioms.lean > ../axioms.txt
wc -l ../axioms.txt
```

The first command allocated the named temporary directory. Fresh build explicitly reported compiling `FormalEconomics.MonetaryObligations` and `FormalEconomics` (6 jobs). Axiom output had 39 lines because two dependency lists wrap. The following script was run as `cd /tmp/fe-m1.vUolpr && python3 check.py`. It compares the actual name sets and cardinalities and scans the committed Lean files with comments removed. Inspection of the full proof bodies complements this lexical check.

```python
from collections import Counter
from pathlib import Path
import re
p = Path('lean')
source = (p/'FormalEconomics/MonetaryObligations.lean').read_text()
def code(s):
    # The project uses nested block comments and line comments.
    depth = 0
    for t in re.split(r'(/-|-/|--[^\n]*)', s):
        if t == '/-': depth += 1
        elif t == '-/': depth -= 1
        elif depth == 0 and not t.startswith('--'): yield t
names = re.findall(r'^theorem (\w+)', ''.join(code(source)), re.M)
listed = re.findall(r'^#print axioms (\w+)', (p/'scripts/PrintAxioms.lean').read_text(), re.M)
out = re.findall(r"'([^']+)' depends on axioms: \[([^\]]+)\]", Path('axioms.txt').read_text())
assert len(names) == len(listed) == len(out) == len(set(names))
assert set(names) == set(listed) == {n.split('.')[-1] for n,_ in out}
print('theorems',len(names),Counter(' '.join(a.split()) for _,a in out))
for f in [p/'FormalEconomics.lean',p/'FormalEconomics/MonetaryObligations.lean',p/'scripts/PrintAxioms.lean']:
    print(f, re.findall(r'\b(sorry|admit|axiom|axioms|unsafe|opaque|native_decide|implemented_by|extern)\b',''.join(code(f.read_text())).replace('#print axioms','')))
print('headroom (millions)',41103996-40327075)
```

All three code scans returned empty lists. The name comparison and counts above passed. The two proofs using classical choice are `assetShortage_of_cannot_create_settlementAsset` and `assetShortage_of_convertible_into_uncreatable`. No project-specific axiom, placeholder or unsafe shortcut appeared. The general lemmas allow arbitrary types, including empty types, but an obligation already supplies values of both types. Concrete fixtures inhabit both. A boundary may be empty, in which case its existential scan fails. The required asset list is always inhabited. Both amount inequalities have witnesses, and the 1970 fixture exercises a conversion premise. No contradictory antecedent was found in the inventory. Logical soundness here assumes the standard Lean kernel and foundations.

Eight additional statements in the following temporary file were checked by `cd /tmp/fe-m1.vUolpr/lean && lake env lean Probe.lean` (exit 0, no messages). The invented `splitGold` actors are a logical test of quantifier order. No historical claim about gold production is intended.

```lean
import FormalEconomics
open FormalEconomics.MonetaryObligations
open FormalEconomics.MonetaryObligations.Cases
open Entity Asset
example : HasCapacity (usMemberwise 770) (usBond 500) = true ∧
    HasAuthority (usMemberwise 770) (usBond 500) = true ∧
    CanSelfSettle (usMemberwise 770) (usBond 500) = false ∧
    possibleCauses (usMemberwise 770) (usBond 500) = [.choice] := by decide
example : possibleCauses (utahRegime 0) (utahBond 0) = [.assetShortage, .choice] := by decide
example : admissible (us1970 770) (usBondForeignOfficial 500) .legalBar = true := by decide
example (R : Regime Entity Asset) (o : Obligation Entity Asset) (d : Date) :
    CanSelfSettle {R with date := d} o = CanSelfSettle R o := rfl
example (R : Regime Entity Asset) (o : Obligation Entity Asset) (a : Asset) (d : Date) :
    possibleCauses R {o with denomination := a, due := d} = possibleCauses R o := rfl
example (R : Regime Entity Asset) (o : Obligation Entity Asset) :
    SurplusRequired R o = !HasAuthority R o := by
  cases h : HasAuthority R o with
  | false => simpa using surplus_required_of_no_authority h
  | true => simp [SurplusRequired, routeAvailable, h]
def splitGold : Regime Entity Asset :=
  { us1970 770 with
    boundary := fun _ => [usTreasury, federalReserve]
    canCreate := fun e a => decide ((e = usTreasury ∧ a = usd) ∨ (e = federalReserve ∧ a = gold))
    legallyMay := fun e a _ => decide ((e = usTreasury ∧ a = usd) ∨ (e = federalReserve ∧ a = gold)) }
example : CanSelfSettle splitGold (usBondForeignOfficial 1) = true := by decide
example : (splitGold.boundary usTreasury).any (fun g =>
    (requiredAssets splitGold (usBondForeignOfficial 1)).all (fun a => splitGold.canCreate g a)) = false := by decide
```

### External checks and retrieval failures

```sh
git -C research/matheconlib status -sb
git -C research/matheconlib rev-parse HEAD
git clone --depth 1 https://github.com/LeanEconomics/MonetaryEconomics.git /tmp/fe-audit-kirkby
git -C /tmp/fe-audit-kirkby rev-parse HEAD
gh api repos/chrispaulintheory/formal-economics/commits/main --jq .sha
gh api repos/matheconlib/matheconlib/commits/main --jq .sha
```

The first clone attempt exited 128 because sandbox DNS could not resolve GitHub. The same read-only clone to the temporary directory succeeded with network permission. The local MathEconLib revision matched the remote API response. Both third-party revisions are recorded in the [comparison](MONETARY_ECONOMICS_COMPARISON.md). To inspect the six current issue bodies, the command below was executed separately for each literal issue number (442, 539, 540, 518, 547 and 548). All returned 0.

```sh
gh api repos/matheconlib/matheconlib/issues/442 --jq '[.state,.title,.body] | .[]'
```

Local file inventories used `git ls-files`, `rg --files`, `nl -ba`, `cat` and `sed -n` on the source paths identified above and in the comparison. An exploratory `wc -l *.md research/* lean/**/*.lean` included a directory and returned 1. The files were read directly afterwards. An `rg --files -g AGENTS.md` check returned no matching file. The legacy Fed FAQ URL and some central-bank PDF URLs failed in the web viewer. The current Fed FAQ and Argentina's statute and prospectus provide alternate evidence. None of those retrieval failures affected Lean compilation. The source links in the case table identify the evidence for each modeling judgment.

**Deliverable check.** `python3 /tmp/fe-m1.vUolpr/validate_review.py` checked the five Markdown files, their local file targets, the pinned Kirkby source paths, and 35 theorem signatures against their indicated source lines. It generated a scratch file in which each published signature was restated as a Lean example and proved by applying its named theorem. `cd /tmp/fe-m1.vUolpr/lean && lake env lean Signatures.lean` exited 0 without diagnostics. Final `git status --short --branch` showed only the new review directory.
