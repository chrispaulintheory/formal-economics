export interface GlossaryEntry {
  id: string;
  term: string;
  category: 'Economics' | 'Logic & Proofs' | 'Statistics & Causality' | 'Formal Economics';
  plain: string;
  example: string;
  scientificNote: string;
  lessonRef?: number;
}

export const GLOSSARY: GlossaryEntry[] = [
  {
    id: 'inflation',
    term: 'Inflation',
    category: 'Economics',
    plain:
      'A general rise in the prices of goods and services over time. Even this everyday word can mean a one-time jump, a continuing climb, or an accelerating climb.',
    example:
      'If groceries, rent, and fuel all rise 6% over a year, inflation is 6% — but that single number does not tell you whether shortages, energy shocks, or excess spending caused it.',
    scientificNote:
      'Milestone 2 found that MMT and FTPL sources sometimes use "inflation" to mean different temporal patterns (level jump vs. ongoing rate vs. acceleration).',
    lessonRef: 1,
  },
  {
    id: 'accounting-identity',
    term: 'Accounting Identity',
    category: 'Logic & Proofs',
    plain:
      'An equation that is always true by the rules of bookkeeping, no matter how people behave. It never tells you which side caused the other.',
    example:
      'Every dollar spent by a buyer is a dollar received by a seller. Likewise, nominal spending always equals Price × Quantity.',
    scientificNote:
      'Classified as Charter Tier T1 (true by construction). Reading an accounting identity as a one-way causal arrow is one of the most common errors in macroeconomics.',
    lessonRef: 3,
  },
  {
    id: 'currency-issuer',
    term: 'Currency Issuer vs. Currency User',
    category: 'Economics',
    plain:
      'A currency user (like a household or state) must earn or borrow currency before spending it. A sovereign currency issuer can legally and operationally create its own settlement asset — though it still faces inflation, real resource limits, and self-imposed legal rules.',
    example:
      'The State of Utah cannot print US dollars to pay its bonds; the consolidated US government can create dollars, yet still faces Congressional debt-limit statutes and real productive limits.',
    scientificNote:
      'Milestone 1 formalizes this as five separate properties in Lean (denomination, settlement asset, operational capacity, legal authority, and consolidation boundary), not a simple binary.',
    lessonRef: 2,
  },
  {
    id: 'consolidation-boundary',
    term: 'Consolidation Boundary',
    category: 'Formal Economics',
    plain:
      'The modeling choice of whether to treat the Treasury and Central Bank as one combined balance sheet or as two separate legal organizations.',
    example:
      'Under a Treasury-only boundary, a debt ceiling can block bond issuance (legal bar). Under a consolidated boundary, central-bank settlement capacity sits inside the same box.',
    scientificNote:
      'Lean theorem `consolidation_changes_conclusion` proves that changing only the consolidation boundary changes which default causes are formally admissible.',
    lessonRef: 2,
  },
  {
    id: 'lean-proof',
    term: 'Lean 4 (Proof Assistant)',
    category: 'Logic & Proofs',
    plain:
      'A computer program that checks every logical step of a mathematical argument and refuses to accept gaps or hidden assumptions. It verifies logic — never whether your assumptions match the real world.',
    example:
      'Lean can certify that "if A and B are true, then C must be true" with 100% logical rigor, even if A is false in real life.',
    scientificNote:
      'Milestone 1 verified 35 theorems in Lean 4.36.0 with zero `sorry` or custom axioms, while explicitly recording that empirical fit of premises is outside Lean’s kernel.',
    lessonRef: 3,
  },
  {
    id: 'observational-equivalence',
    term: 'Observational Equivalence',
    category: 'Statistics & Causality',
    plain:
      'When two completely different underlying causes produce the exact same visible data, so looking at the data alone can never tell them apart.',
    example:
      'A world where deficits cause inflation and a twin world where a hidden energy shock drives both deficits and inflation can produce identical historical charts.',
    scientificNote:
      'Milestone 4 failed blind tests because it declared a winner in observationally equivalent worlds; Milestone 5–7 treat `OBSERVATIONALLY_EQUIVALENT` / abstention as a first-class scientific verdict.',
    lessonRef: 4,
  },
  {
    id: 'confounder',
    term: 'Confounder (Hidden Common Cause)',
    category: 'Statistics & Causality',
    plain:
      'A third factor that pushes both X and Y at the same time, making X and Y look closely connected even if X does not cause Y at all.',
    example:
      'Hot summer weather boosts both ice-cream sales and swimming accidents. Ice cream does not cause drowning; summer heat is the confounder.',
    scientificNote:
      'Failing to adjust for a confounder (or adjusting at the wrong time lag, as in Milestone 6) produces severely biased causal estimates.',
    lessonRef: 5,
  },
  {
    id: 'mediator',
    term: 'Mediator',
    category: 'Statistics & Causality',
    plain:
      'A stepping-stone variable sitting along the causal chain from cause X to outcome Y (X → M → Y). Holding a mediator fixed blocks part of the very effect you want to measure.',
    example:
      'If higher interest rates reduce inflation by first slowing borrowing, controlling for borrowing hides the total effect of interest rates.',
    scientificNote:
      'Milestone 7’s `TimingSpec` explicitly rejects `MEDIATOR` and `POST_TREATMENT` variables as controls when estimating a total causal effect.',
    lessonRef: 5,
  },
  {
    id: 'collider',
    term: 'Collider',
    category: 'Statistics & Causality',
    plain:
      'A variable caused by two independent things (X → C ← Y). Filtering or adjusting on a collider creates a fake statistical link between X and Y that was never there.',
    example:
      'Among cars that fail inspection (a collider caused by either bad brakes or a broken headlight), having bad brakes looks negatively linked to a broken headlight.',
    scientificNote:
      'M-bias colliders are caught in Milestone 7 via both `networkx` d-separation and SymPy symbolic covariance checks.',
    lessonRef: 5,
  },
  {
    id: 'control-timing',
    term: 'Control Variable Timing',
    category: 'Statistics & Causality',
    plain:
      'Matching the timestamp of a control variable to when the confounder actually acted. Controlling for yesterday’s weather does not remove today’s storm.',
    example:
      'In Milestone 6, a blanket `.shift(1)` lagged contemporaneous controls by one period, turning a true causal effect of 0.30 into an estimate near 1.02.',
    scientificNote:
      'Fixed in Milestone 7 with explicit `TimingSpec` roles (`CONTEMPORANEOUS_CONTROL` vs `LAGGED_CONTROL`), restoring 0.3048 mean estimate and ~97–100% CI coverage.',
    lessonRef: 6,
  },
  {
    id: 'confidence-interval',
    term: 'Confidence Interval',
    category: 'Statistics & Causality',
    plain:
      'A range of plausible values computed from a noisy sample. A 95% confidence interval method is designed so that if you repeat the experiment many times, about 95% of the intervals contain the true number.',
    example:
      'An estimate of +0.40 with a 95% CI of [-0.10, +0.90] means the data are too noisy to rule out zero — not that the true effect is zero.',
    scientificNote:
      'Milestone 7 calibrates intervals using HC3 / debiased HC1 or Newey-West HAC with finite-sample Student-t quantiles, and exact quadratic Anderson-Rubin sets for weak IVs.',
    lessonRef: 7,
  },
  {
    id: 'tost',
    term: 'Equivalence Testing (TOST)',
    category: 'Statistics & Causality',
    plain:
      'A statistical test that checks whether an effect is genuinely tiny (inside a pre-chosen "practically zero" zone), rather than just noisy and inconclusive.',
    example:
      'Absence of evidence is not evidence of absence: TOST requires the entire 90% confidence interval to sit inside [-0.10, +0.10] before calling an effect practically negligible.',
    scientificNote:
      'Introduced in Milestone 6 and enforced structurally in Milestone 7’s `ScientificVerdict` validator so insignificant estimates can never be mislabeled "zero".',
    lessonRef: 7,
  },
  {
    id: 'instrument',
    term: 'Instrumental Variable (IV)',
    category: 'Statistics & Causality',
    plain:
      'An outside nudge that shifts the suspected cause X, without touching outcome Y directly or sharing Y’s hidden confounders.',
    example:
      'Surprise OPEC supply announcements (Känzig 2021) nudge oil prices for reasons separate from US consumer demand booms — if the exclusion assumption holds.',
    scientificNote:
      'Requires both relevance (testable via first-stage F) and exclusion/exogeneity (fundamentally untestable from data alone in just-identified designs).',
    lessonRef: 8,
  },
  {
    id: 'anderson-rubin',
    term: 'Anderson–Rubin (AR) Set',
    category: 'Statistics & Causality',
    plain:
      'An honest uncertainty range for instrumental-variable estimates that stays accurate even when the instrument is weak — widening to "all values possible" when the instrument carries too little signal.',
    example:
      'When first-stage F drops to 4, standard 2SLS intervals become falsely narrow, while the AR set honestly widens to reflect weak identification.',
    scientificNote:
      'Milestone 7 computes exact analytical quadratic AR sets for single-IV designs, reducing weak-IV false contradictions from 83.3% (M6) to 0.0% (M7).',
    lessonRef: 8,
  },
  {
    id: 'warrant',
    term: 'Scientific Warrant',
    category: 'Formal Economics',
    plain:
      'The complete package of definitions, assumptions, checks, and evidence required before a claim is allowed to carry a scientific label.',
    example:
      'A regression line can warrant a predictive claim ("X forecasts Y in this sample"), but cannot warrant a causal claim without a valid identification strategy.',
    scientificNote:
      'Milestone 7’s `issue_scientific_verdict()` enforces 10 non-linear dimensions and Charter Tiers T1–T8 by construction, blocking all 9 prohibited promotions.',
    lessonRef: 9,
  },
  {
    id: 'certainty-tiers',
    term: 'Certainty Tiers (T1–T8)',
    category: 'Formal Economics',
    plain:
      'Formal Economics’ 8-level ranking of knowledge strength — from T1 (definitions/accounting identities) down to T6 (behavioral assumptions) and T8 (value judgments). A conclusion is only as strong as its weakest load-bearing link.',
    example:
      'Even if a calculation uses exact T1 math, relying on a T6 assumption about human expectations caps the final conclusion at T6.',
    scientificNote:
      'Defined in PROJECT_CHARTER.md and computed automatically via `weakest_tier()` inside Milestone 7’s `Warrant` class.',
    lessonRef: 9,
  },
  {
    id: 'eig',
    term: 'Expected Information Gain (EIG)',
    category: 'Statistics & Causality',
    plain:
      'A measure (in bits) of how much an experiment or new measurement is expected to reduce your uncertainty among competing explanations.',
    example:
      'Collecting 100 more price readings might add only 0.1 bits if all theories predict the same prices, while observing inventories might add 0.8 bits because theories disagree on inventories.',
    scientificNote:
      'Milestone 6’s Bayesian EIG beat random choice (+0.35 bits) and more data (+0.77 bits) in independent blind tests; Milestone 7 removed the +0.25-bit identical-hypothesis bias and added assumption-failure risk.',
    lessonRef: 10,
  },
  {
    id: 'model-inadequacy',
    term: 'Model Inadequacy vs. Nuisance',
    category: 'Formal Economics',
    plain:
      'When every candidate explanation fits the data poorly, it might mean a missing economic mechanism — or it might just mean noisier shocks, fat-tailed outliers, or autocorrelated data.',
    example:
      'In Milestone 6, making shock volatility 1.35× larger caused a 100% false "missing mechanism" alarm. Milestone 7’s 5-stage diagnostic separates noise scale, heavy tails, and autocorrelation first.',
    scientificNote:
      'If the cause cannot be cleanly resolved, M7 returns `MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED` rather than claiming a missing mechanism.',
    lessonRef: 11,
  },
  {
    id: 'compositional-discovery',
    term: 'Compositional Discovery',
    category: 'Formal Economics',
    plain:
      'A future research goal (Milestones 9–10): letting a scientific engine assemble new candidate economic explanations from elementary legal and accounting building blocks, rather than only choosing from pre-written options.',
    example:
      'Combining transactions, credit creation, inventories, wage bargaining, and institutional limits into an accounting-consistent system whose predictions can be tested.',
    scientificNote:
      'Explicitly NOT implemented in Milestone 7. Requires passing Milestone 7 (Epistemic Integrity) and Milestone 8 (Economic Discrimination) first.',
    lessonRef: 12,
  },
  {
    id: 'blind-validation',
    term: 'Independent Blind Validation',
    category: 'Formal Economics',
    plain:
      'Testing a scientific system on hidden problems created by an independent reviewer who never shares the answer key with the developer.',
    example:
      'In Formal Economics, Gemini builds the engine and Claude writes sealed synthetic economies to grade it — catching overclaiming and overfitting that self-tests missed.',
    scientificNote:
      'Milestone 4 failed independent blind tests (58% recovery, 28% false causal ID); Milestone 5 passed 4/11 sealed bars; Milestone 6 passed 10/17 sealed bars; Milestone 7 awaits Claude’s sealed review.',
  },
  {
    id: 'pre-registration',
    term: 'Pre-Registration',
    category: 'Formal Economics',
    plain:
      'Committing your exact predictions, models, and grading rules in advance — before seeing the outcomes — so you cannot move the goalposts afterward.',
    example:
      'Formal Economics committed 84 immutable inflation forecasts for 2026Q4–2028Q3 in Git commit b350886, under a strict "no retroactive excuses" scoring policy.',
    scientificNote:
      'Milestone 4, 5, 6, and 7 protocols were each committed in git prior to evaluation so independent reviewers can verify pre-registration against commit timestamps.',
  },
  {
    id: 'formalgen',
    term: 'FormalGen',
    category: 'Formal Economics',
    plain:
      'An MIT multi-agent framework (Marom & Buehler, arXiv:2611.41809) that turns published scientific laws into typed, Lean-verified building blocks and recombines them into new designs.',
    example:
      'FormalGen coupled sunflower phototropism with bamboo graded-wall mechanics, using typed interfaces and Z3 feasibility screening to cut candidate search by 97% and reuse proofs across 59,653 mechanism chains.',
    scientificNote:
      'Architectural precedent for Formal Economics Milestones 9–10. Passing Lean establishes mathematical/accounting coherence (T1–T3), NOT empirical economic truth (which still requires causal identification and BOED).',
    lessonRef: 13,
  },
  {
    id: 'mutation-operators',
    term: 'Mutation Operators (Addition, Substitution, Crossover)',
    category: 'Formal Economics',
    plain:
      'Three structured ways to generate candidate theories from verified mechanisms: Addition attaches a parallel channel, Substitution replaces one block at a fixed interface, and Crossover transfers a mechanism from another model via adapters.',
    example:
      'Substituting a Wage–Price Conflict pricing block for a Demand-Slack Phillips block at the same (demand_gap → inflation) boundary while preserving stock-flow accounting.',
    scientificNote:
      'Adapted from FormalGen discovery.py: retained parent laws stay immutable, substitution side-effects must be explicitly declared, and crossover uses product-lift identity wires for carried context.',
    lessonRef: 13,
  },
];

export const GLOSSARY_BY_ID: Record<string, GlossaryEntry> = Object.fromEntries(
  GLOSSARY.map((g) => [g.id, g])
);
