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
    statusTag: 'Built — Awaiting Independent Blind Review',
    problem:
      'Can we make scientific overclaiming structurally impossible in software while repairing the M6 timing, certificate, BOED, and inadequacy defects?',
    whyItMattered:
      'Before attempting dynamic discrimination (M8) or automated discovery (M9), the engine must never promote correlations, weak IVs, or noise-scale mismatches into false discoveries.',
    attempted:
      'Built unified Charter T1–T8 `ScientificVerdict` warrant architecture blocking all 9 prohibited promotions with SHA-256 digests; explicit `TimingSpec`; SymPy matrix-algebra graph-dependent certificates; exact quadratic Anderson–Rubin sets; FDR-controlled revisable assumption auditing; unbiased assumption-aware BOED; 5-stage nuisance-robust inadequacy diagnosis; and bounded dynamic oil integration (`S01–S10` + Känzig).',
    developerReported:
      'Developer self-tests (NOT independent validation): 13/13 adversarial warrant attacks blocked; fixed M6-vs-M7 regression eliminates lag bug (1.018 → 0.305), weak-IV false contradiction (83.3% → 0.0%), identical-hypothesis EIG bias (0.160 → 0.000), and noise-scale false missing-mechanism alarms (100% → 0%); dynamic oil integration 14/15 (`v7.0.0`) → 15/15 (`v7.0.1` single-line Stage 6 `or→and` fix on frozen seeds).',
    reviewerDiscovered:
      'Independent blind review by Claude has NOT yet been completed. All M7 numbers are developer-side claims awaiting fresh sealed validation via `run_m7_blind_interface.py`.',
    genuinelyImproved:
      'Pending independent confirmation. Architectural invariants, bit-identical reproducibility across `PYTHONHASHSEED=0` & `42`, and candid disclosure of `S01`, `S06`, and `T4` finite-sample caveats.',
    failedOrRetracted:
      'Candidly preserved `v7.0.0` failure on `s10_omitted_path_detection` (20% vs 80%) alongside the `v7.0.1` fix; disclosed `T4` rel=0.3 Wald CI undercoverage (83.3%) and `S06` variance-break vs heavy-tail sub-labeling.',
    remainsUnresolved:
      'Independent sealed blind validation by Claude; Python runtime guards are API-level (unlike Lean’s memory-isolated kernel); empirical post-2000 oil discrimination remains uncertain.',
    beforeAfter: {
      label: 'Fixed-Seed Regression: M6 vs. M7 (Developer-Reported)',
      before: 'M6: Backdoor β̂ = 1.018 (0% CI cov), Weak IV false contra = 83.3%, Noise-scale false missing mech = 100%, Identical EIG = +0.160 bits.',
      after: 'M7 (v7.0.1): Backdoor β̂ = 0.305 (100% CI cov), Weak IV false contra = 0.0% (AR 93.3%), Noise-scale false missing mech = 0.0%, Identical EIG = 0.000 bits. (Awaiting blind review!)',
      source: 'research/milestone-7/results/m7_fixed_regression_comparison.json',
    },
    sourcePath: 'research/milestone-7/MILESTONE_7_HANDOFF_FOR_REVIEW.md',
    commitRef: '56ef107',
  },
  {
    id: 'M8',
    number: 8,
    title: 'Economic Discrimination (Roadmap)',
    theme: 'Dynamic Discrimination',
    statusTag: 'Future Roadmap',
    problem:
      'Can the engine reliably discriminate among competing dynamic economic explanations under realistic institutional shifts, serial correlation, and measurement noise?',
    whyItMattered:
      'Real macroeconomics is dynamic, feedback-laden, and plagued by regime breaks and proxy contamination.',
    attempted:
      'Not yet started — strictly gated on Milestone 7 passing independent blind review without foundational epistemic or estimation defects.',
    developerReported: 'Recorded in `ROADMAP.md` as next research milestone after M7 review.',
    reviewerDiscovered: 'Future scope; no claims made.',
    genuinelyImproved: '—',
    failedOrRetracted: '—',
    remainsUnresolved:
      'Within-regime Student-t vs. variance-break separation, dynamic proxy-SVAR assumption validation, and real-world discrimination beyond stylized static SCMs.',
    sourcePath: 'research/milestone-7/ROADMAP.md',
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
    id: 'cap-warrant',
    name: 'Unified Charter T1–T8 Scientific Warrant Validator',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7 (v7.0.1)',
    summary:
      'Structural Python enforcement blocking all 9 prohibited promotions (correlation→cause, weak IV→contradicted, insignificant→zero, GoF failure→missing mechanism, etc.) with SHA-256 digests.',
    evidence: '13/13 adversarial warrant tests pass; awaiting Claude’s sealed M7 review.',
    reviewRef: 'research/milestone-7/EPISTEMIC_INTEGRITY_VALIDATION.md',
  },
  {
    id: 'cap-timing',
    name: 'Explicit Variable Timing (`TimingSpec`) & Repaired Estimators',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7 (v7.0.1)',
    summary:
      'Eliminates M6’s blanket `.shift(1)` control lag bug (mean β̂ 1.018 → 0.305), rejects mediators/colliders, and computes exact quadratic Anderson–Rubin sets.',
    evidence: 'Fixed M6-vs-M7 regression (`m7_fixed_regression_comparison.json`); awaiting blind review.',
    reviewRef: 'research/milestone-7/ESTIMATION_AND_IDENTIFICATION_REPAIRS.md',
  },
  {
    id: 'cap-sympy-cert',
    name: 'Graph-Dependent SymPy Algebraic Identification Certificates',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7 (v7.0.1)',
    summary:
      'Replaces M6’s vacuous Z3 tautology with symbolic reduced-form covariance checks directly built from the supplied DAG edges.',
    evidence: 'Distinguishes valid IV, direct Z→Y, M-bias, and simultaneous feedback in unit tests; awaiting blind graph-pair suite.',
    reviewRef: 'research/milestone-7/ESTIMATION_AND_IDENTIFICATION_REPAIRS.md',
  },
  {
    id: 'cap-inadequacy',
    name: '5-Stage Nuisance-Robust Model Inadequacy Diagnosis',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7 (v7.0.1)',
    summary:
      'Separates noise scale, heavy tails, and autocorrelation before attributing failure to an omitted mechanism (0% false missing-mechanism alarms on 1.35× scale vs M6’s 100%).',
    evidence: 'Developer dynamic oil integration (15/15 in v7.0.1); awaiting blind suite.',
    reviewRef: 'research/milestone-7/ROBUST_EXPERIMENT_DESIGN.md',
  },
  {
    id: 'cap-assumption-boed',
    name: 'Unbiased, Assumption-Aware BOED & Sequential Tempering',
    status: 'Developer-Tested (Awaiting Review)',
    milestone: 'M7 (v7.0.1)',
    summary:
      'Removes +0.25-bit identical-hypothesis EIG bias, accounts for experiment assumption failure risk, deduplicates reused datasets, and tempers updates by effective sample size N_eff.',
    evidence: 'T10 identical EIG = 0.000 bits; S09 confident-wrong 0% vs 40% naive; awaiting blind review.',
    reviewRef: 'research/milestone-7/ROBUST_EXPERIMENT_DESIGN.md',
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
    name: 'General Dynamic Macroeconomic Discrimination',
    status: 'Proposed Future',
    milestone: 'M8',
    summary:
      'Reliably separating competing dynamic macro mechanisms under realistic institutional changes, unobserved expectations, and time-varying confounding.',
    evidence: 'Planned for Milestone 8 pending M7 independent review.',
    reviewRef: 'research/milestone-7/ROADMAP.md',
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
    status: 'Current (Awaiting Blind Review)',
    question: 'Can we trust what the engine claims to know?',
    plain:
      'Before a scientific instrument can discover anything new, it must stop fooling itself. Milestone 7 focuses entirely on epistemic honesty: making software refuse to exaggerate correlations into causes, weak instruments into disproofs, or extra noise into "new mechanisms."',
    successExample:
      'An independent reviewer feeds the frozen engine a fresh batch of hidden economies — including weak instruments, lagged confounders, contaminated experiments, and tampered JSON verdicts. The engine recovers valid effects with ~95% CI coverage, blocks every forged overclaim, and says "unidentified" or "unresolved" whenever the data cannot decide.',
  },
  {
    id: 'M8',
    name: 'Milestone 8 — Economic Discrimination',
    status: 'Next (Gated on M7 Review)',
    question: 'Can the engine determine what evidence would distinguish competing dynamic economic explanations?',
    plain:
      'Real economies evolve over time with feedback loops, shifting policy regimes, and messy measurements. Milestone 8 extends assumption-aware experimental design and diagnostics from static snapshots into dynamic, real-world macroeconomic disputes.',
    successExample:
      'Faced with rival dynamic stories of an inflation surge (oil supply news vs. global demand vs. fiscal expectations), the engine evaluates which real-world measurements — such as high-frequency OPEC surprises, inventory dynamics, or one-day bond yield reactions — actually separate the theories while accounting for proxy contamination and serial dependence.',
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
