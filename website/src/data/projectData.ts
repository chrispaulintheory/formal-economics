import snapshot from './generatedResearchSnapshot.json';

export const RESEARCH_SNAPSHOT = snapshot;

export interface MilestoneRecord {
  id: string;
  number: number;
  title: string;
  theme: string;
  statusTag:
    | 'Accepted (with defects recorded)'
    | 'Revise (Resolved in M3)'
    | 'Revise (Retractions Recorded)'
    | 'Revise (Failed Blind Tests)'
    | 'Revise (4/11 Sealed Bars)'
    | 'Revise (10/17 Sealed Bars)'
    | 'Revise (6 Foundational Failures)'
    | 'Built — Awaiting Independent Blind Review'
    | 'Future Roadmap';
  problem: string;
  whyItMattered: string;
  attempted: string;
  developerReported: string;
  reviewerDiscovered: string;
  genuinelyImproved: string;
  failedOrRetracted: string;
  remainsUnresolved: string;
  beforeAfter?: {
    label: string;
    before: string;
    after: string;
    source: string;
  };
  sourcePath: string;
  commitRef?: string;
}

export const MILESTONES: MilestoneRecord[] = [
  {
    id: 'M1',
    number: 1,
    title: 'Machine-Checked Language for Money & Debt',
    theme: 'Semantic Precision',
    statusTag: 'Accepted (with defects recorded)',
    problem:
      'Macro debates constantly argue over bare words like "debt", "money", and "default" while mixing households, states, currency issuers, and foreign-currency borrowers.',
    whyItMattered:
      'If two economists mean different institutions by the same word, no amount of data or algebra can settle a purely verbal dispute.',
    attempted:
      'Formalized obligations, settlement assets, operational capacity, legal authority, convertibility, and consolidation boundaries in Lean 4 (`MonetaryObligations.lean`), encoding 6 real-world regimes (US, US 1970/1972 gold, Utah, Italy, Argentina).',
    developerReported:
      '35 of 35 named theorems verified by the Lean 4.36.0 kernel with zero `sorry`, `admit`, or custom axioms.',
    reviewerDiscovered:
      'Lean proofs are mathematically sound, but the economic model has 1 critical and 5 high-severity modeling gaps: `CanSelfSettle` checks coverage flags without a funded-payment settlement witness, consolidation confers legal authority too easily, and gold/dollar conversions lack exchange-rate units.',
    genuinelyImproved:
      'Replaced the crude binary "currency issuer vs. user" slogan with five distinct, dated institutional fields; proved `consolidation_changes_conclusion`.',
    failedOrRetracted:
      'Recorded 6 modeling defects in `M1_KNOWN_DEFECTS.md`; the 20-slot real-world `ARGUMENT_TEST_SET.md` remained empty.',
    remainsUnresolved:
      'Settlement feasibility witness, separation of accounting boundary from statutory authority, and populating the 20-argument test set.',
    beforeAfter: {
      label: 'Formalization of Default Causes',
      before: 'Informal slogan: "Sovereign issuers can never default."',
      after: 'Lean proves `choice` is always admissible, `legalBar` depends on dated debt limits & consolidation boundary, and `assetShortage` arises under gold/FX obligations.',
      source: 'lean/FormalEconomics/MonetaryObligations.lean',
    },
    sourcePath: 'research/reviews/milestone-1/MILESTONE_1_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'M2',
    number: 2,
    title: 'Anatomy of a Disagreement (MMT vs. FTPL)',
    theme: 'Disagreement Mapping',
    statusTag: 'Revise (Resolved in M3)',
    problem:
      'Modern Monetary Theory (MMT) and the Fiscal Theory of the Price Level (FTPL) both place fiscal policy near the center of 2021–23 inflation yet fiercely disagree.',
    whyItMattered:
      'Needed to test whether Formal Economics could faithfully separate verbal, logical, and empirical disputes across rival schools without ideological bias.',
    attempted:
      'Built a verbatim corpus of 69 machine-checked primary-source quotations, a YAML claim schema separating premise role from epistemic status, mutation tests (8/8 caught), and `Disagreement.lean`.',
    developerReported:
      'Both schools read accounting identities causally via behavioral assumptions; "inflation" itself has three distinct meanings across quotes.',
    reviewerDiscovered:
      'Verdict: Revise. Encoding was asymmetric — FTPL was encoded as a one-period toy while MMT had multi-period dynamics, manufacturing a "talking past each other" verdict. Omitted Cochrane’s multi-period models.',
    genuinelyImproved:
      'Verbatim quotation verification (`locate_corpus.py`), explicit separation of premise role vs. epistemic status, and equal scrutiny applied to both schools.',
    failedOrRetracted:
      'Asymmetric one-period FTPL encoding and unverified "conditionally compatible" assertion.',
    remainsUnresolved:
      'All M2 review findings were addressed and verified in Milestone 3 (`MILESTONE_2_REVIEW_RESOLUTION.md`).',
    sourcePath: 'research/reviews/milestone-2/MILESTONE_2_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'M3',
    number: 3,
    title: 'Combining Explanations & Forecast Scoring',
    theme: 'Logic & Forecasts',
    statusTag: 'Revise (Retractions Recorded)',
    problem:
      'Can competing fiscal and wage-price inflation mechanisms be combined into a single coherent model, and did named economists beat consensus forecasts?',
    whyItMattered:
      'Schools often claim rival theories are logically incompatible or proven right by post-2021 inflation forecasts.',
    attempted:
      'Built an exact-algebra disagreement debugger over 112 model-block combinations, Lean proofs over rationals (`JointModel.lean`), and pre-registered scoring of named forecasts against real-time ALFRED data and SPF.',
    developerReported:
      'Initially claimed automated search found FTPL required forward-looking households and that Cochrane modestly beat the SPF.',
    reviewerDiscovered:
      'Verdict: Revise. Both headline claims were artefacts! "Forward-looking required" was a finite-horizon equation-counting artefact (20 equations, 19 unknowns; 3 counterexamples given). The SPF comparison used a stale February 2022 survey before the Ukraine invasion; against May 2022 there was no win. Also caught a solver soundness bug.',
    genuinelyImproved:
      'Retracted both claims openly while keeping the audit trail intact; proved active and passive fiscal rules can generate identical observables; established that no named forecaster beat an information-matched benchmark.',
    failedOrRetracted:
      'Retracted: "FTPL requires forward-looking households" and "Cochrane modestly beat SPF". Also failed two internal adversarial controls showing logic alone cannot verify contested premises.',
    remainsUnresolved:
      '2021–22 inflation causes remain observationally underidentified because key variables (expected surpluses, capacity, margin targets) are unobserved.',
    beforeAfter: {
      label: 'Forecast Scoring Honesty',
      before: 'Compared April 2022 commentary against stale February 2022 SPF survey → apparent win.',
      after: 'Matched to May 2022 information set → zero forecasters beat information-matched consensus or random walk.',
      source: 'research/milestone-3/FINAL_REPORT.md',
    },
    sourcePath: 'research/reviews/milestone-3/MILESTONE_3_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'M4',
    number: 4,
    title: 'The Empirical Discovery Engine & Forecast Register',
    theme: 'Forecast Tournament',
    statusTag: 'Revise (Failed Blind Tests)',
    problem:
      'Can a structural model tournament over 6 economies (2020–2025) discover which inflation mechanisms actually drive real-world prices?',
    whyItMattered:
      'Testing whether adding economic structure improves out-of-sample inflation forecasts and recovers true causal channels.',
    attempted:
      'Composed 24 structural models from 8 channels across US, EA, UK, Japan, Canada, Australia; froze protocol in git before evaluation; committed 84 immutable prospective forecasts for 2026Q4–2028Q3 (`b350886`).',
    developerReported:
      'No structural model beat simple benchmarks (0/583 US tests survived multiple-testing correction). Every model missed the 2021–22 surge by 1.2–1.8 pp. Committed prospective register.',
    reviewerDiscovered:
      'Verdict: Revise. Engineering and honest negative forecast results praised, BUT failed 104 independent blind synthetic economies! True mechanism recovery was 58% (target ≥75%), false causal identification was 28% (target ≤10%), World F2 (hidden cost shock) declared FTPL in 7/8 runs, and pure noise triggered "missing mechanism" 16/16 times. Cross-country surplus leaked same-quarter inflation.',
    genuinelyImproved:
      'Withdrew leaked cross-country fiscal results; established the immutable 84-forecast prospective register (`0210958` / `b350886`); proved empirically that predictive proxies fool forecast-based discovery.',
    failedOrRetracted:
      'Withdrew cross-country fiscal claims; forecast-based mechanism recovery failed blind tests badly.',
    remainsUnresolved:
      'Led directly to separating causal identification from forecasting in Milestone 5.',
    beforeAfter: {
      label: 'Blind Synthetic World F2 (Hidden Cost Shock)',
      before: 'M4 engine saw deficits forecast inflation and declared FTPL causal in 7 of 8 runs.',
      after: 'Revealed the core lesson: forecasting well is NOT causal identification.',
      source: 'research/reviews/milestone-4/BLIND_SYNTHETIC_CONTROL_RESULTS.md',
    },
    sourcePath: 'research/reviews/milestone-4/MILESTONE_4_INDEPENDENT_REVIEW.md',
    commitRef: 'b350886',
  },
  {
    id: 'M5',
    number: 5,
    title: 'The Identification Engine',
    theme: 'Causal Separation',
    statusTag: 'Revise (4/11 Sealed Bars)',
    problem:
      'How do we stop an engine from calling a predictive proxy a cause, and test causal identification on real oil-shock data?',
    whyItMattered:
      'Without formal causal identification, observational data cannot distinguish a real mechanism from a confounded correlate.',
    attempted:
      'Built a 7-layer evidence framework, formal DoWhy/Z3 certificates, repaired US fiscal measurement, a real oil-supply IV study (1990–2026), and decomposed "Does government spending cause inflation?" into 7 distinct questions.',
    developerReported:
      'Passed 8/11 criteria on developer synthetic worlds; oil supply shocks raise headline CPI ~0.4% per +10% oil; aggregate US fiscal data remain `CAUSAL_EFFECT_NOT_IDENTIFIED`.',
    reviewerDiscovered:
      'Verdict: Revise. Passed only 4 of 11 frozen criteria on Claude’s 800-run fresh sealed suite (lenient false ID 10.5%, 60.5% when handed a false assumption). Developer’s 8/11 depended on a post-hoc scoring-rule change (6/11 under original rule). Certificates were rubber stamps ("PROVEN_UNIQUE" even for invalid IVs), Z3 checks were canned tautologies, insignificant results were mislabeled REFUTED without equivalence tests, and the power gate failed.',
    genuinelyImproved:
      'Clean separation of observational prediction from causation (0 observational false IDs without a supplied design); white-noise false alarms dropped from 100% (M4) to 0–3%; sound fiscal measurement repairs; vintage-aware prospective forecast scorer.',
    failedOrRetracted:
      'Dropped "PROVEN" language for empirical IVs, disclosed failed power gate, retracted core-CPI "zero" and OLS-bias claims in the oil study.',
    remainsUnresolved:
      'Engine still trusted supplied assumptions blindly, lacked assumption-testing, and could not propose discriminating experiments.',
    sourcePath: 'research/reviews/milestone-5/MILESTONE_5_INDEPENDENT_REVIEW.md',
    commitRef: 'bd40b4a',
  },
  {
    id: 'M6',
    number: 6,
    title: 'Assumption Auditing & Experimental Design (BOED)',
    theme: 'Assumptions & EIG',
    statusTag: 'Revise (10/17 Sealed Bars)',
    problem:
      'Can the engine test supplied assumptions, separate uncertainty from zero via TOST, and design experiments that distinguish competing theories?',
    whyItMattered:
      'An identification engine that blindly trusts assumptions or cannot recommend what data to collect next cannot resolve economic disagreements.',
    attempted:
      'Implemented assumption ontology, dependency graph, TOST equivalence testing, Conley–Hansen–Rossi & Cinelli–Hazlett sensitivity, Bayesian Expected Information Gain (BOED), and a Känzig (2021) Proxy-SVAR oil replication.',
    developerReported:
      'Reported 14/16 synthetic criteria passed (up from 11/16 in v6.0.0), Känzig replication, and fiscal design rankings.',
    reviewerDiscovered:
      'Verdict: Revise (10/17 sealed blind bars passed). ONE genuine breakthrough survived blind testing: BOED experiment selection beat random choice (+0.35 bits), more observational data (+0.77 bits), and matched a true-world oracle in-library! However, Claude uncovered severe defects: (1) blanket `.shift(1)` lagged all backdoor controls (turning true 0.30 into 1.02 with 0% CI coverage!); (2) weak IVs & measurement error labeled CONTRADICTED (28% false contradiction); (3) vacuous Z3 tautology persisted; (4) BOED had +0.25-bit identical-hypothesis bias and ignored experiment assumption failures (60% confident errors); (5) raw GoF flagged 1.35× noise scale as "missing mechanism" 100% of the time; (6) 11/16 → 14/16 came mostly from generator changes, not engine fixes.',
    genuinelyImproved:
      'Bayesian experiment selection (BOED) validated in-library on fresh blind worlds; TOST accurately detected negligible effects (29/30) with 0/135 false negligibility; Känzig approximate replication independently confirmed.',
    failedOrRetracted:
      'Errata recorded in `1fffcd3`: withdrew fiscal hypothetical conclusions, qualified Känzig as approximate replication, documented vacuous Z3, lag bug, and generator-driven crossover.',
    remainsUnresolved:
      'Required foundational repairs to epistemic warrants, timing, certificates, BOED robustness, and inadequacy diagnosis — becoming Milestone 7.',
    beforeAfter: {
      label: 'M6 Blind Validation Breakthrough vs. Failure',
      before: 'BOED in-library: +0.77 bits over collecting more observational data (VALIDATED).',
      after: 'Control lag bug & assumption-blind BOED: 0% CI coverage on contemporaneous backdoor & 60% confident errors under failing experiment assumptions.',
      source: 'research/reviews/milestone-6/MILESTONE_6_INDEPENDENT_REVIEW.md',
    },
    sourcePath: 'research/reviews/milestone-6/MILESTONE_6_INDEPENDENT_REVIEW.md',
    commitRef: 'f55e953',
  },
  {
    id: 'M7',
    number: 7,
    title: 'Epistemic Integrity',
    theme: 'Can We Trust What It Claims?',
    statusTag: 'Revise (6 Foundational Failures)',
    problem:
      'Can we make scientific overclaiming structurally impossible in software while repairing the M6 timing, certificate, BOED, and inadequacy defects?',
    whyItMattered:
      'Before attempting dynamic discrimination (M8) or automated discovery (M9), the engine must never promote correlations, weak IVs, or noise-scale mismatches into false discoveries.',
    attempted:
      'Built unified Charter T1–T8 `ScientificVerdict` warrant architecture with SHA-256 digests; explicit `TimingSpec`; SymPy matrix-algebra graph-dependent certificates; exact quadratic Anderson–Rubin sets; revisable assumption auditing; assumption-aware BOED; 5-stage inadequacy diagnosis; and bounded dynamic oil integration (`S01–S10` + Känzig).',
    developerReported:
      'Developer self-tests reported 13/13 adversarial warrant attacks blocked, elimination of the M6 lag bug (1.018 → 0.305) and weak-IV false contradictions (83.3% → 0.0%), 0.000-bit identical-hypothesis EIG, and 15/15 dynamic oil checks in `v7.0.1`.',
    reviewerDiscovered:
      'Verdict: REVISE (at commit `713ec72`). Claude independently confirmed genuine repairs (25/27 graph certificates, weak-IV & measurement-error fixes, contemporaneous backdoor control adjustment, assumption-aware BOED advantage, Känzig replication), BUT uncovered 6 foundational failures: (F1) 22/22 public-API warrant attacks passed via self-reported evidence & unhashed status; (F2) 6 fresh valid design families falsely declared CONTRADICTED (98.7–100%); (F3) silent impact-for-dynamic estimand substitution; (F4) positional `.shift(1)` lag bug corrupting missing-period series; (F5) serial dependence short-circuit masking omitted paths and wrong cause labeled resolved; (F6) reordered, relabelled, or jittered observations accepted as independent fresh evidence.',
    genuinelyImproved:
      'Independently confirmed by Claude: weak-IV & measurement-error handling, contemporaneous control adjustment, 25/27 graph-dependent SymPy certificates, BOED selection & sequential learning under modeled experiment failure, bit-identical reproducibility, and Känzig approximate replication.',
    failedOrRetracted:
      'Warrant guarantee invalidated by 22/22 public-API attacks; false-contradiction rates on fresh valid families; silent dynamic-estimand substitution; positional row-lagging; misattributed inadequacy causes; naive file-hash deduplication. Milestone 8 remained blocked.',
    remainsUnresolved:
      'Addressed via six narrowly scoped, independently testable repairs in Milestone 7.1 (`research/milestone-7.1/`), which now awaits fresh sealed validation.',
    beforeAfter: {
      label: 'Developer Self-Tests vs. Independent Blind Review (713ec72)',
      before: 'Developer tests: 13/13 internal warrant checks blocked, 15/15 developer dynamic scenarios passed.',
      after: 'Claude blind review: 22/22 public-API warrant attacks passed and 6 foundational defects (F1–F6) blocked M8, prompting the M7.1 Bounded Repair Gate.',
      source: 'research/reviews/milestone-7/MILESTONE_7_INDEPENDENT_REVIEW.md',
    },
    sourcePath: 'research/reviews/milestone-7/MILESTONE_7_INDEPENDENT_REVIEW.md',
    commitRef: '713ec72',
  },
  {
    id: 'M7.1',
    number: 7.1,
    title: 'Bounded Repair Gate (Repairs A–F)',
    theme: '6 Targeted Repairs',
    statusTag: 'Built — Awaiting Independent Blind Review',
    problem:
      'Resolve the six foundational defects (F1–F6) identified by Claude’s Milestone 7 review without expanding scope, weakening frozen tests, or gaming disclosed counterexamples.',
    whyItMattered:
      'A trustworthy, explicitly bounded foundation is required before any empirical Milestone 8 discrimination study or Milestone 9 compositional discovery can be believed.',
    attempted:
      'Implemented six isolated repairs in `research/milestone-7.1/` (each in its own commit with pre-registered acceptance criteria): Repair A (procedure-bound HMAC provenance, full-verdict digest, `VerdictRegister`, fixed dependency graph); Repair B (relevance-aware attribution, qualified `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED` verdicts, AR95 intervals); Repair C (structured `EstimandSpec`, horizon/cumulative OLS, hard unsupported-estimand refusals); Repair D (mandatory time index & period-aware lag lookup without row compression); Repair E (5-claim separation, AR(1) prewhitening against masking, no free-DAG resolution); Repair F (3-layer order/label/jitter deduplication, manipulation checks, cross-round correlation & conservative tempering).',
    developerReported:
      'Developer verification (`verify_all.sh`, NOT independent validation): 56/56 pytest pass, 8/8 Claude dependency-graph audit checks pass, 25/27 certificate parity preserved, 21/22 Claude warrant attacks blocked directly + W20 revocation verified via Python/CLI, 7/7 FormalGen PoC tests pass, and 0-byte diff on frozen M5–M7, reviews, and prospective register `0210958`.',
    reviewerDiscovered:
      'Independent fresh sealed review by Claude has NOT yet been performed. Milestone 7.1 has NOT passed its independent gate, and Milestone 8 remains blocked until Claude validates Repairs A–F.',
    genuinelyImproved:
      'Pending independent sealed confirmation. All six repairs target structural root causes rather than disclosed fixtures and preserve frozen Milestone 7 artifacts verbatim.',
    failedOrRetracted:
      'Documented honest scope boundaries: cryptographic HMAC proves computational integrity rather than truth of user-supplied DAGs; external unverified records stay explicitly unverified; arbitrary nonlinear transforms of duplicate data cannot be perfectly detected without lineage.',
    remainsUnresolved:
      'Independent fresh sealed validation by Claude across Repairs A–F; post-validation update of the exploratory FormalGen composition PoC to use repaired warrants; Milestone 8 remains deferred.',
    beforeAfter: {
      label: 'Historical M7 Failures vs. M7.1 Repairs (Developer-Tested Only)',
      before: 'M7: 22/22 warrant attacks passed; 98.7–100% false contradictions on fresh valid designs; silent impact substitution; `.shift(1)` row lag corruption; serial masking of omitted paths; naive hash dedup.',
      after: 'M7.1: 21/22 direct attack blocks + W20 revocation API; qualified verdicts & exact period lags; explicit estimand refusals; prewhitened 5-claim diagnosis; 3-layer content/overlap dedup. (Awaiting sealed review!)',
      source: 'research/milestone-7.1/REGRESSION_RESULTS.md',
    },
    sourcePath: 'research/milestone-7.1/MILESTONE_7_1_HANDOFF_FOR_REVIEW.md',
    commitRef: '7f91556',
  },
  {
    id: 'M8',
    number: 8,
    title: 'Economic Discrimination (Deferred Roadmap)',
    theme: 'Oil Supply vs. Demand',
    statusTag: 'Future Roadmap',
    problem:
      'Can the validated engine perform a bounded empirical discrimination experiment testing whether the Känzig OPEC oil surprise primarily reflects supply disturbances or anticipation of global demand?',
    whyItMattered:
      'Real macroeconomics is dynamic, feedback-laden, and plagued by proxy contamination. Distinguishing oil supply news from demand anticipation tests real economic claims across activity, oil production, inventories, oil prices, and inflation.',
    attempted:
      'Deferred — strictly blocked until Milestone 7.1 passes Claude’s fresh sealed independent validation gate. Preserving Claude’s recommended bounded experiment design without running it prematurely.',
    developerReported: 'Bounded Känzig OPEC discrimination scope preserved for post-M7.1 execution; insufficient discrimination explicitly accepted as a valid outcome.',
    reviewerDiscovered: 'Recommended in Claude’s M7 review; blocked until M7.1 independent validation succeeds.',
    genuinelyImproved: '—',
    failedOrRetracted: '—',
    remainsUnresolved:
      'Independent M7.1 gate passage, dynamic proxy-SVAR assumption testing across activity/production/inventories/prices/inflation, and honest reporting if real data cannot discriminate.',
    sourcePath: 'research/reviews/milestone-7/MILESTONE_7_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'M9',
    number: 9,
    title: 'Compositional Discovery (Roadmap)',
    theme: 'Generating New Explanations',
    statusTag: 'Future Roadmap',
    problem:
      'Can an engine compose genuinely new candidate economic explanations from formal primitives rather than only ranking hypotheses pre-written by developers?',
    whyItMattered:
      'Choosing among 4 pre-written models can never discover a 5th mechanism nobody programmed in advance.',
    attempted:
      'Not yet started. Architectural separation defined in `ROADMAP.md`: developers may specify the grammar of 13 admissible economic primitives, NEVER the held-out explanatory structure.',
    developerReported: 'Future scope only; deliberately not implemented prematurely in Milestone 7.',
    reviewerDiscovered: 'Future scope; M6 confirmed zero novel hypotheses generated to date.',
    genuinelyImproved: '—',
    failedOrRetracted: '—',
    remainsUnresolved:
      'Formalizing stock-flow & accounting-consistent primitive composition, search over admissible mechanisms, and blind synthetic tests where the true mechanism was never pre-written.',
    sourcePath: 'research/milestone-7/ROADMAP.md',
  },
  {
    id: 'M10',
    number: 10,
    title: 'Scientific Discovery (Roadmap)',
    theme: 'Real-World Empirical Survival',
    statusTag: 'Future Roadmap',
    problem:
      'Can engine-generated economic explanations survive independent out-of-sample tests, blind empirical scrutiny, and prospective forecasting against reality?',
    whyItMattered:
      'The ultimate test of science is not fitting past charts or synthetic worlds — it is uncovering durable explanatory mechanisms that predict and survive adversarial scrutiny.',
    attempted:
      'Not yet started. Requires M9 compositional discovery to survive blind synthetic validation first.',
    developerReported: 'Long-term North Star recorded in `ROADMAP.md`.',
    reviewerDiscovered: 'Future scope; no novel empirical economic discovery has yet been achieved.',
    genuinelyImproved: '—',
    failedOrRetracted: '—',
    remainsUnresolved:
      'Independent external econometrician scrutiny, multi-domain expansion beyond inflation (credit, crises, distribution), and prospective real-time validation.',
    sourcePath: 'research/milestone-7/ROADMAP.md',
  },
];

export type CapabilityStatus =
  | 'Independently Validated'
  | 'Developer-Tested (Awaiting Review)'
  | 'Implemented'
  | 'Requires Revision'
  | 'Proposed Future'
  | 'Not Yet Demonstrated';

export interface CapabilityItem {
  id: string;
  name: string;
  status: CapabilityStatus;
  milestone: string;
  summary: string;
  evidence: string;
  reviewRef: string;
}

export const CAPABILITIES: CapabilityItem[] = [
  {
    id: 'cap-boed',
    name: 'Bayesian Experimental Design (In-Library EIG)',
    status: 'Independently Validated',
    milestone: 'M6 (Repaired in M7)',
    summary:
      'Computes expected information gain and selects experiments that beat random choice (+0.35 bits) and collecting more observational data (+0.77 bits) when the true mechanism is inside the candidate library.',
    evidence: 'M6 Sealed Suite B2: BOED 0.907 bits vs MoreObs 0.134 bits (matched Oracle 0.888).',
    reviewRef: 'research/reviews/milestone-6/MILESTONE_6_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'cap-tost',
    name: 'TOST Equivalence Testing (Negligible vs. Uncertain)',
    status: 'Independently Validated',
    milestone: 'M6 (Enforced in M7)',
    summary:
      'Correctly distinguishes practically negligible effects from noisy inconclusive estimates when identification holds (29/30 detected, 0/135 false negligibility).',
    evidence: 'M6 Sealed Suite A2 (0.0% false negligible) & A3 (96.7% true negligible).',
    reviewRef: 'research/reviews/milestone-6/outputs/sealed_scores_aggregate.json',
  },
  {
    id: 'cap-obs-abstention',
    name: 'Abstaining When Observational Data Lack a Causal Design',
    status: 'Independently Validated',
    milestone: 'M5–M6',
    summary:
      'Never promotes an un-identified observational correlation into a causal verdict when no identification strategy is supplied (60/60 in M6; 150/150 in M5).',
    evidence: 'M6 Sealed Suite A7 (100% abstention on un-identified designs).',
    reviewRef: 'research/reviews/milestone-6/MILESTONE_6_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'cap-kaenzig',
    name: 'Känzig (2021) Oil Supply Proxy-SVAR Approximate Replication',
    status: 'Independently Validated',
    milestone: 'M6–M7',
    summary:
      'Independently confirmed approximate replication of headline oil-supply shock responses (+0.42% CPI, -0.86% to -0.96% IP per +10% oil; conventional F ≈ 22.7, HC1 robust F ≈ 11.8).',
    evidence: 'Confirmed by Claude’s independent proxy-SVAR audit.',
    reviewRef: 'research/reviews/milestone-6/OIL_SHOCK_REPLICATION_AUDIT.md',
  },
  {
    id: 'cap-prospective',
    name: 'Immutable Prospective Forecast Register & Vintage Scorer',
    status: 'Independently Validated',
    milestone: 'M4–M5',
    summary:
      '84 committed forecasts through 2028Q3 preserved byte-identically (`0210958`/`b350886`), with tamper-checked vintage scoring.',
    evidence: 'Verified untouched across M5, M6, and M7.',
    reviewRef: 'research/milestone-4/PROSPECTIVE_FORECAST_REGISTER.md',
  },
  {
    id: 'cap-sympy-cert',
    name: 'Graph-Dependent SymPy Algebraic Identification Certificates',
    status: 'Independently Validated',
    milestone: 'M7 (Preserved in M7.1)',
    summary:
      'Replaces M6’s vacuous Z3 tautology with symbolic reduced-form covariance checks directly built from the supplied DAG edges.',
    evidence: 'Claude’s independent certificate audit confirmed 25/27 agreement (2 conservative/generic edge cases documented).',
    reviewRef: 'research/reviews/milestone-7/MILESTONE_7_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'cap-weak-iv-me',
    name: 'Weak-IV, Measurement-Error & Contemporaneous Control Repairs',
    status: 'Independently Validated',
    milestone: 'M7 (Preserved in M7.1)',
    summary:
      'Repaired M6’s blanket control-lag distortion, weak-instrument false contradictions, and classical measurement-error mislabeling while preserving assumption-aware BOED gains.',
    evidence: 'Confirmed by Claude’s M7 independent review (`713ec72`) and preserved in M7.1 regressions.',
    reviewRef: 'research/reviews/milestone-7/MILESTONE_7_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'cap-warrant',
    name: 'Repair A: Evidence Provenance, Full-Verdict Digests & VerdictRegister',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7.1 (Historical M7 Failed 22/22)',
    summary:
      'Establishes a trust boundary separating user assertions from procedure-bound HMAC-attested evidence, hashes the full verdict including status, supports revocation via VerdictRegister, and fixes 5 dependency-graph bugs.',
    evidence: 'Blocks 21/22 Claude warrant attacks directly + W20 revocation API & 8/8 dependency-graph audit; awaits Claude’s fresh sealed M7.1 review.',
    reviewRef: 'research/milestone-7.1/A_EVIDENCE_PROVENANCE.md',
  },
  {
    id: 'cap-false-contra',
    name: 'Repair B: Relevance-Aware Diagnostics, Qualified Verdicts & AR95 Intervals',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7.1 (Historical M7 Failed 6 Families)',
    summary:
      'Prevents irrelevant or unattributed diagnostic failures from falsely declaring valid designs CONTRADICTED, introducing `OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED`, load-bearing graph checks, and AR95 IV intervals.',
    evidence: 'Developer tests pass across valid and genuinely violated families; awaits Claude’s fresh sealed M7.1 review.',
    reviewRef: 'research/milestone-7.1/B_FALSE_CONTRADICTIONS.md',
  },
  {
    id: 'cap-estimand-fidelity',
    name: 'Repair C: Estimand Fidelity & Explicit Unsupported-Estimand Refusals',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7.1 (Historical M7 Substituted Impact)',
    summary:
      'Requires structured `EstimandSpec` (impact, horizon-h, cumulative, long-run, direct, total), computes HAC distributed-lag OLS where supported, and refuses unsupported estimands rather than silently returning impact.',
    evidence: 'Analytically solved dynamic DGP checks pass; awaits Claude’s fresh sealed M7.1 review.',
    reviewRef: 'research/milestone-7.1/C_ESTIMAND_FIDELITY.md',
  },
  {
    id: 'cap-timing',
    name: 'Repair D: Explicit Period-Aware Time Indexing & Missing-Period Handling',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7.1 (Historical M7 Used Positional Shift)',
    summary:
      'Constructs lags by exact calendar/period lookup (`t - k`) instead of positional `.shift(1)`, inserting NaN across missing periods and refusing undeclared, duplicate, or irregular grids.',
    evidence: 'Matches exact period-indexed OLS across monthly/quarterly/annual frequencies with gaps & shuffled rows; awaits sealed review.',
    reviewRef: 'research/milestone-7.1/D_TIME_INDEXING.md',
  },
  {
    id: 'cap-inadequacy',
    name: 'Repair E: Non-Short-Circuiting 5-Claim Model Inadequacy Attribution',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7.1 (Historical M7 Masked Omitted Paths)',
    summary:
      'Separates inadequate fit, nuisance flags, structural omissions, discriminating tests, and resolved causes; prewhitens AR(1) residuals so serial dependence no longer masks omitted causal paths.',
    evidence: 'Detects simultaneous serial + omitted-path worlds and blocks free-DAG refit from claiming resolved cause; awaits sealed review.',
    reviewRef: 'research/milestone-7.1/E_MODEL_INADEQUACY.md',
  },
  {
    id: 'cap-assumption-boed',
    name: 'Repair F: 3-Layer Content Deduplication, Lineage & Sequential Integrity',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7.1 (Historical M7 Fooled by Reordering/Jitter)',
    summary:
      'Detects permuted, relabelled, jittered, 50%-overlapping, and within-dataset duplicated observations across rounds, verifies intervention manipulation, and applies conservative tempering with explicit disclosure.',
    evidence: 'Blocks duplicate/overlap attacks while accepting genuinely fresh independent samples; awaits sealed review.',
    reviewRef: 'research/milestone-7.1/F_EVIDENCE_DEPENDENCE.md',
  },
  {
    id: 'cap-lean-m1',
    name: 'Lean 4 Monetary Obligation Proof Kernel',
    status: 'Requires Revision',
    milestone: 'M1',
    summary:
      '35 Lean theorems compile cleanly with standard axioms only, but the economic definitions need a funded-payment settlement witness, statutory separation from consolidation, and currency-conversion units.',
    evidence: 'Lean kernel accepted; 1 critical + 5 high modeling defects recorded in `M1_KNOWN_DEFECTS.md`.',
    reviewRef: 'research/reviews/milestone-1/MILESTONE_1_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'cap-arg-set',
    name: '20-Argument Real-World Bilingual Test Corpus',
    status: 'Implemented',
    milestone: 'M1–M2',
    summary:
      '69 verbatim quotes encoded for MMT/FTPL in M2, but the broader 20-slot cross-school `ARGUMENT_TEST_SET.md` template remains unpopulated.',
    evidence: 'M2 corpus verified (`locate_corpus.py`), M1 argument test set still empty.',
    reviewRef: 'ARGUMENT_TEST_SET.md',
  },
  {
    id: 'cap-var-break',
    name: 'Variance Regime Break vs. Stationary Heavy-Tail Separation',
    status: 'Requires Revision',
    milestone: 'M7 → M8',
    summary:
      'M7 correctly keeps both out of missing-mechanism claims (0% false alarm), but pooled Student-t mislabels a 2-regime Gaussian variance jump as heavy tails (`S06`).',
    evidence: 'Disclosed in `DYNAMIC_OIL_EXPERIMENT_RESULTS.md` §2; scheduled for M8.',
    reviewRef: 'research/milestone-7/DYNAMIC_OIL_EXPERIMENT_RESULTS.md',
  },
  {
    id: 'cap-m8-dynamic',
    name: 'Bounded Känzig OPEC Oil Discrimination (Supply vs. Demand Anticipation)',
    status: 'Proposed Future',
    milestone: 'M8 (Blocked on M7.1)',
    summary:
      'Bounded empirical discrimination experiment testing whether OPEC surprises reflect supply disturbances or demand anticipation across economic activity, oil production, inventories, oil prices, and inflation.',
    evidence: 'Recommended by Claude’s M7 review; deferred until M7.1 passes independent validation.',
    reviewRef: 'research/reviews/milestone-7/MILESTONE_7_INDEPENDENT_REVIEW.md',
  },
  {
    id: 'cap-m9-comp',
    name: 'Compositional Automated Hypothesis Generation',
    status: 'Not Yet Demonstrated',
    milestone: 'M9',
    summary:
      'Assembling novel, accounting-consistent candidate explanations from elementary economic primitives without pre-writing the target explanation.',
    evidence: 'Zero novel hypotheses generated through M7; strictly future scope.',
    reviewRef: 'research/milestone-7/ROADMAP.md',
  },
  {
    id: 'cap-m10-disc',
    name: 'Independently Validated New Empirical Economic Discovery',
    status: 'Not Yet Demonstrated',
    milestone: 'M10',
    summary:
      'Discovering a previously unknown economic explanation that survives blind validation, external econometrician scrutiny, and real-world out-of-sample tests.',
    evidence: 'Not yet achieved; M5/M6 reviews explicitly record zero novel empirical discoveries to date.',
    reviewRef: 'research/reviews/milestone-6/MILESTONE_6_INDEPENDENT_REVIEW.md',
  },
];

export const FRONTIER_MILESTONES = [
  {
    id: 'M7',
    name: 'Milestone 7 — Epistemic Integrity',
    status: 'Reviewed — REVISE (6 Foundational Failures)',
    question: 'Can we trust what the engine claims to know?',
    plain:
      'Claude’s independent review at `713ec72` validated genuine fixes (25/27 graph certificates, weak-IV & measurement-error repairs, contemporaneous control adjustment, BOED advantage, Känzig replication) but issued REVISE after exposing 6 foundational defects: 22/22 warrant attacks passing, universal false contradictions on fresh valid designs, silent dynamic-estimand substitution, positional row lagging, serial masking of omitted paths, and naive duplicate-data hashing.',
    successExample:
      'Every failure was preserved openly in `research/reviews/milestone-7/` rather than hidden, directly motivating the narrowly scoped Milestone 7.1 Bounded Repair Gate.',
  },
  {
    id: 'M7.1',
    name: 'Milestone 7.1 — Bounded Repair Gate (Repairs A–F)',
    status: 'Current (Developer-Tested — Awaiting Sealed Review)',
    question: 'Can six narrowly scoped repairs eliminate M7’s foundational failures without regressing validated strengths?',
    plain:
      'Milestone 7.1 freezes feature expansion and resolves each of Claude’s six findings in an isolated, testable commit: procedure-bound provenance & VerdictRegister (A), relevance-aware qualified verdicts (B), strict estimand fidelity (C), period-aware time indexing (D), non-short-circuiting 5-claim inadequacy diagnosis (E), and 3-layer duplicate/overlap detection (F).',
    successExample:
      'Claude runs fresh, unshared sealed suites against `research/milestone-7.1/` without touching frozen M7 artifacts, verifying that each repair gate passes on its own merits before unblocking Milestone 8.',
  },
  {
    id: 'M8',
    name: 'Milestone 8 — Bounded Economic Discrimination',
    status: 'Deferred (Gated on M7.1 Validation)',
    question: 'Does the Känzig OPEC oil surprise primarily reflect oil supply disturbances or anticipation of global demand?',
    plain:
      'Following Claude’s recommendation, Milestone 8 stays tightly bounded to one real empirical disagreement rather than claiming general macro discrimination. It will examine distinguishing implications across economic activity, oil production, inventories, oil prices, and inflation — explicitly accepting insufficient discrimination if real data cannot decide.',
    successExample:
      'Only AFTER Milestone 7.1 clears independent review, the validated engine tests supply-shock vs. demand-anticipation hypotheses on real oil-market variables with explicit temporal indexing, dynamic estimands, and audited provenance — reporting either a qualified discrimination or honest underidentification.',
  },
  {
    id: 'M9',
    name: 'Milestone 9 — Compositional Discovery',
    status: 'Future Research',
    question: 'Can the engine compose genuinely new explanations that were never explicitly supplied by its developers?',
    plain:
      'Right now, Formal Economics only compares candidate explanations that humans wrote in advance. Milestone 9 gives the engine a strict grammar of 13 elementary building blocks (transactions, settlement, credit, inventories, wages, institutional rules) and asks it to synthesize accounting-valid candidate theories on its own.',
    successExample:
      'A reviewer creates a hidden synthetic economy driven by an inventory-hoarding plus credit-tightening loop that was NEVER given to the engine as a pre-written candidate. Detecting that existing explanations fail, the engine composes admissible building blocks into a new accounting-consistent structure that predicts an unseen intervention.',
  },
  {
    id: 'M10',
    name: 'Milestone 10 — Scientific Discovery',
    status: 'Long-Term North Star',
    question: 'Can engine-generated explanations survive independent testing and explain real economic phenomena?',
    plain:
      'Synthetic worlds are training grounds. Genuine scientific discovery happens only when a composed explanation explains real historical economies, survives hostile attempts to break it by outside economists, and makes falsifiable predictions about future data that hold up in real time.',
    successExample:
      'An explanation composed from formal primitives makes a pre-registered, falsifiable prediction distinguishing it from standard models on upcoming quarterly macro or credit-crisis data — and external economists independently replicate both the logic and the empirical survival.',
  },
];
