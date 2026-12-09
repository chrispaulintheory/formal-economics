export type EpistemicStatusKind =
  | 'illustration'
  | 'synthetic'
  | 'actual'
  | 'historical'
  | 'validated'
  | 'empirical'
  | 'future';

export interface LessonMeta {
  id: number;
  part: 'PART I — THE PROBLEM' | 'PART II — HOW SCIENCE WORKS' | 'PART III — THE FORMAL ECONOMICS ENGINE';
  shortPart: 'Part I' | 'Part II' | 'Part III';
  title: string;
  shortTitle: string;
  question: string;
  flagship: boolean;
  primaryStatus: EpistemicStatusKind;
  mapX: number;
  mapY: number;
  connectsTo: number[];
  keyConcept: string;
}

export const LESSONS: LessonMeta[] = [
  {
    id: 1,
    part: 'PART I — THE PROBLEM',
    shortPart: 'Part I',
    title: "Why Can't Economists Agree?",
    shortTitle: 'Why Economists Disagree',
    question: 'What causes inflation — and why does observing rising prices fail to reveal its cause?',
    flagship: true,
    primaryStatus: 'illustration',
    mapX: 110,
    mapY: 78,
    connectsTo: [2, 4],
    keyConcept: 'Multi-channel ambiguity',
  },
  {
    id: 2,
    part: 'PART I — THE PROBLEM',
    shortPart: 'Part I',
    title: 'Are We Even Talking About the Same Thing?',
    shortTitle: 'Language & Debt Regimes',
    question: 'What does "the United States is in debt" actually mean across different institutional regimes?',
    flagship: true,
    primaryStatus: 'actual',
    mapX: 330,
    mapY: 78,
    connectsTo: [3, 9],
    keyConcept: 'Semantic precision & M1 Lean',
  },
  {
    id: 3,
    part: 'PART I — THE PROBLEM',
    shortPart: 'Part I',
    title: "Why Mathematical Proof Isn't Enough",
    shortTitle: 'Proof vs. Reality',
    question: 'Can an economic argument be 100% logically airtight and still fail to describe the real economy?',
    flagship: false,
    primaryStatus: 'illustration',
    mapX: 550,
    mapY: 78,
    connectsTo: [4, 9],
    keyConcept: 'Logic vs. empirical premises',
  },
  {
    id: 4,
    part: 'PART II — HOW SCIENCE WORKS',
    shortPart: 'Part II',
    title: 'Prediction Is Not Explanation',
    shortTitle: 'Prediction vs. Causation',
    question: 'If two completely different economic mechanisms produce the exact same chart, which one caused it?',
    flagship: true,
    primaryStatus: 'synthetic',
    mapX: 100,
    mapY: 198,
    connectsTo: [5, 10],
    keyConcept: 'Observational equivalence',
  },
  {
    id: 5,
    part: 'PART II — HOW SCIENCE WORKS',
    shortPart: 'Part II',
    title: 'The Hidden Cause',
    shortTitle: 'Confounders & Causal Graphs',
    question: 'How can an invisible third factor create a convincing fake link between two economic variables?',
    flagship: false,
    primaryStatus: 'synthetic',
    mapX: 290,
    mapY: 198,
    connectsTo: [6, 8],
    keyConcept: 'Confounders, mediators, colliders',
  },
  {
    id: 6,
    part: 'PART II — HOW SCIENCE WORKS',
    shortPart: 'Part II',
    title: 'Why Timing Matters',
    shortTitle: 'The M6 Timing Failure',
    question: 'How did lagging a single control variable turn a true effect of 0.30 into an estimate of 1.02?',
    flagship: true,
    primaryStatus: 'actual',
    mapX: 480,
    mapY: 198,
    connectsTo: [7, 9],
    keyConcept: 'M6 bug vs. M7 TimingSpec',
  },
  {
    id: 7,
    part: 'PART II — HOW SCIENCE WORKS',
    shortPart: 'Part II',
    title: 'What Does Uncertainty Mean?',
    shortTitle: 'Uncertainty & TOST',
    question: 'Why does "we failed to detect an effect" NOT mean "the effect is zero"?',
    flagship: false,
    primaryStatus: 'synthetic',
    mapX: 670,
    mapY: 198,
    connectsTo: [8, 9],
    keyConcept: 'Coverage, power & equivalence',
  },
  {
    id: 8,
    part: 'PART II — HOW SCIENCE WORKS',
    shortPart: 'Part II',
    title: 'The Instrumental Variable Problem',
    shortTitle: 'Instruments & Oil Shocks',
    question: 'How do economists use outside shocks like OPEC announcements — and when do those tools fail?',
    flagship: false,
    primaryStatus: 'empirical',
    mapX: 860,
    mapY: 198,
    connectsTo: [9, 10],
    keyConcept: 'Weak vs. invalid IV & AR sets',
  },
  {
    id: 9,
    part: 'PART III — THE FORMAL ECONOMICS ENGINE',
    shortPart: 'Part III',
    title: 'What Can We Actually Claim to Know?',
    shortTitle: 'Scientific Warrants',
    question: 'How does Milestone 7 prevent software from exaggerating a correlation into a causal claim?',
    flagship: true,
    primaryStatus: 'actual',
    mapX: 100,
    mapY: 318,
    connectsTo: [10, 11],
    keyConcept: 'T1–T8 Warrant Architecture',
  },
  {
    id: 10,
    part: 'PART III — THE FORMAL ECONOMICS ENGINE',
    shortPart: 'Part III',
    title: 'What Evidence Would Resolve the Disagreement?',
    shortTitle: 'Experiment Selection Game',
    question: 'With a limited research budget, which new evidence actually separates competing inflation theories?',
    flagship: true,
    primaryStatus: 'actual',
    mapX: 290,
    mapY: 318,
    connectsTo: [11, 12],
    keyConcept: 'Assumption-aware EIG / BOED',
  },
  {
    id: 11,
    part: 'PART III — THE FORMAL ECONOMICS ENGINE',
    shortPart: 'Part III',
    title: 'What If Every Explanation Is Wrong?',
    shortTitle: 'Model Inadequacy',
    question: 'When every candidate theory fits poorly, is a mechanism missing — or is the world just noisier?',
    flagship: false,
    primaryStatus: 'actual',
    mapX: 480,
    mapY: 318,
    connectsTo: [12],
    keyConcept: '5-stage nuisance diagnosis',
  },
  {
    id: 12,
    part: 'PART III — THE FORMAL ECONOMICS ENGINE',
    shortPart: 'Part III',
    title: 'How Could a Computer Discover an Economic Theory?',
    shortTitle: 'Mechanism Builder (Future)',
    question: 'How could a future engine assemble accounting-consistent explanations from elementary building blocks?',
    flagship: true,
    primaryStatus: 'future',
    mapX: 670,
    mapY: 318,
    connectsTo: [13],
    keyConcept: 'M9+ Compositional Discovery',
  },
  {
    id: 13,
    part: 'PART III — THE FORMAL ECONOMICS ENGINE',
    shortPart: 'Part III',
    title: 'FormalGen: Reusable Mechanisms & Economic Mutations',
    shortTitle: 'FormalGen & Mutations',
    question: 'How can typed mechanisms, Lean proof reuse, and mutation operators connect with Formal Economics’ causal & BOED engine?',
    flagship: true,
    primaryStatus: 'future',
    mapX: 860,
    mapY: 318,
    connectsTo: [],
    keyConcept: 'FormalGen + BOED Architecture',
  },
];

export const LESSONS_BY_ID: Record<number, LessonMeta> = Object.fromEntries(
  LESSONS.map((l) => [l.id, l])
);
