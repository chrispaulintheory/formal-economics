# Argument test set

A collection of about 20 **real, sourced** arguments about money, debt and deficits, taken from **both** directions, to test whether the formal language separates verbal, logical and empirical disagreements.

## Rules for entries

- **Authentic only.** Quote the original wording verbatim, keep the quote short, and give the source, URL and date. No invented or reconstructed quotes. The worked example below is the only exception, and it is clearly marked.
- **Balance.** Aim for about 10 arguments of the "debt is dangerous" kind (e.g. "the US will go bankrupt") and about 10 of the "debt is harmless" kind (e.g. "deficits never matter"). Include arguments from economists, officials, politicians and the press.
- **Steelman.** List every plausible reading, including the strongest one, before assessing any of them.
- **Tiers.** Label every premise T1–T8 (see `PROJECT_CHARTER.md`).
- **Failure types.** Use only the seven in the charter: ambiguity, equivocation, invalid deduction, false premise, unsupported causal claim, unfalsifiable claim, category error.

## Template

```markdown
### ARG-NNN: <short title>

- **Direction:** debt-is-dangerous / debt-is-harmless / other
- **Original wording (verbatim, short):** "…"
- **Source:** <publication or speech>, <URL>, <date>
- **Speaker and context:** <who, in what role, responding to what>
- **Possible interpretations:**
  - R1 `<label>`: …
  - R2 `<label>`: …
- **Premises (explicit and hidden):**
  | # | Premise | Explicit/hidden | Tier |
  |---|---|---|---|
  | P1 | … | explicit | T? |
- **Proposed formalization:** which definitions and theorems in `lean/FormalEconomics/` apply to each reading, and what is missing
- **Logical assessment:** per reading, which (if any) of the seven failure types applies, and why
- **What remains empirical:** the questions handed to the data, with the evidence that would decide them
- **Reviewer notes:** <reviewer, date, comment>
```

---

## Worked example (illustrative paraphrase, NOT a real quote)

> **This entry is an illustrative paraphrase written to show the format. It is not attributed to anyone and is not part of the 20.**

### ARG-000: "Keep borrowing and the government runs out of money"

- **Direction:** debt-is-dangerous
- **Original wording:** *(illustrative paraphrase)* "If the government keeps borrowing like this, one day it will run out of money and default on its debts, just like a family that maxes out its credit cards."
- **Source:** none (illustrative)
- **Speaker and context:** none (illustrative)
- **Possible interpretations:**
  - R1 `assetShortage`: the government will become operationally unable to obtain the asset its bonds must be paid in.
  - R2 `legalBar`: a legal limit (e.g. the debt ceiling) will stop it paying.
  - R3 `choice`: politicians will decide not to pay.
  - R4 `realEffects`: paying will need so much money creation, or taxes, that inflation or a crisis follows. "Run out of money" here is a figure of speech.
  - R5 `PV-insolvency`: debt will exceed the present value of the surpluses the government can feasibly run.
- **Premises (explicit and hidden):**
  | # | Premise | Explicit/hidden | Tier |
  |---|---|---|---|
  | P1 | Government debt keeps rising. | explicit | T5 (data) |
  | P2 | The government's budget works like a household's. | hidden | T6/T7 |
  | P3 | The government cannot create the asset its debt is settled in. | hidden | T3 (depends on regime and boundary) |
  | P4 | No central bank inside the boundary will supply that asset. | hidden | T3 (DD-1) |
  | P5 | Lenders will eventually refuse to roll the debt over. | hidden | T6 |
- **Proposed formalization:**
  - R1: `possibleCauses R o` for the relevant regime. For own-currency debt under the aggregate convention (`usRegime true`), `assetShortage` is ruled out (`no_assetShortage_of_hasCapacity`). For the Treasury alone (`usRegime false`), for Utah, for Italy without a backstop, and for foreign-currency debt (`own_currency_issuer_can_face_assetShortage`), it is admissible.
  - R2: `capacity_not_imply_authority`. A legal bar is admissible beyond the headroom whatever the capacity.
  - R3: `choice_always_admissible`.
  - R4: out of scope (`SettlementEffect`, DD-7).
  - R5: not formalized. Needs a present-value model (cf. MathEconLib #442 and the LeanEconomics FTPL work).
- **Logical assessment:**
  - *Ambiguity:* "run out of money" supports at least five readings, and the sentence does not say which.
  - *Category error* (R1 with P2): it applies a household's constraint (it cannot create the asset it owes) to an entity whose boundary may include an issuer of that asset. This is only an error **under a consolidation convention that includes the issuer**. For a US state, a euro-area country or dollar debt it is not an error (theorem (e)).
  - *Equivocation risk:* sliding from R1 to R4 within one argument.
  - R2 and R3 are valid concerns, and the formal layer cannot rule them out.
- **What remains empirical:** for R4, when and how nominal settlement causes inflation. For R5, the size of feasible future surpluses and interest-growth differentials. For P5, market behaviour under stress. For R2 and R3, political behaviour.
- **Reviewer notes:** —

---

## Real entries (to be filled by the owner)

| ID | Direction | Short title | Source | Status |
|---|---|---|---|---|
| ARG-001 | | | | empty |
| ARG-002 | | | | empty |
| ARG-003 | | | | empty |
| ARG-004 | | | | empty |
| ARG-005 | | | | empty |
| ARG-006 | | | | empty |
| ARG-007 | | | | empty |
| ARG-008 | | | | empty |
| ARG-009 | | | | empty |
| ARG-010 | | | | empty |
| ARG-011 | | | | empty |
| ARG-012 | | | | empty |
| ARG-013 | | | | empty |
| ARG-014 | | | | empty |
| ARG-015 | | | | empty |
| ARG-016 | | | | empty |
| ARG-017 | | | | empty |
| ARG-018 | | | | empty |
| ARG-019 | | | | empty |
| ARG-020 | | | | empty |
