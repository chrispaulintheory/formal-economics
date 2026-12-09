import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Cpu,
  FlaskConical,
  Plus,
  RefreshCw,
  RotateCcw,
  Trash2,
} from 'lucide-react';
import { DepthLevel, GlossaryTerm, LessonScaffold, StatusBadge } from '../components/EpistemicUI';
import { M7HealthStatus, M7InadequacyResponse, runLiveInadequacyDiagnosis } from '../utils/m7Api';
import { RESEARCH_SNAPSHOT } from '../data/projectData';

interface LessonProps {
  depth: DepthLevel;
  onSelectLesson: (id: number) => void;
  onOpenGlossary: (termId: string) => void;
  m7Health?: M7HealthStatus;
}

/* ============================================================================
   LESSON 11: WHAT IF EVERY EXPLANATION IS WRONG? (Model Inadequacy Lab)
   ============================================================================ */

const INADEQUACY_SCENARIOS = [
  {
    id: 'noise_scale_135',
    label: 'Larger Shock Noise (1.45× SD)',
    truthDesc: 'Exact same causal mechanism as Model A — shocks are simply 1.45× noisier!',
    m6Fallback: 'TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY',
    m7Fallback: 'INCORRECT_NOISE_VARIANCE_OR_SCALE',
    m7Explain: 'Scale-invariant correlation structure still matches Model A! This is a noise-scale mismatch, NOT a missing economic mechanism.',
  },
  {
    id: 'heavy_tails_t3',
    label: 'Heavy-Tailed Outliers (Student-t)',
    truthDesc: 'Exact same causal mechanism as Model A — with occasional extreme outlier shocks.',
    m6Fallback: 'TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY',
    m7Fallback: 'INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS',
    m7Explain: 'Student-t likelihood beats Gaussian while causal correlations hold. Do NOT invent a new theory just for fat-tailed shocks!',
  },
  {
    id: 'serial_ar085',
    label: 'Persistent Time-Series Shocks (AR 0.85)',
    truthDesc: 'Same mechanism as Model A — shocks persist across quarters (autocorrelation = 0.85).',
    m6Fallback: 'TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY',
    m7Fallback: 'SERIAL_DEPENDENCE_DETECTED',
    m7Explain: 'Effective sample size N_eff is much smaller than N; once adjusted for autocorrelation, Model A fits cleanly!',
  },
  {
    id: 'omitted_path',
    label: 'Genuine Missing Causal Mechanism',
    truthDesc: 'NEITHER Model A nor Model B contains the true hidden pathway (direct opposite feedback)!',
    m6Fallback: 'TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY',
    m7Fallback: 'OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE',
    m7Explain: 'Even after allowing free noise scales, heavy tails, autocorrelation, AND free parameter refits inside every candidate DAG, all candidate models fail statistically!',
  },
  {
    id: 'adequate',
    label: 'Adequate Fit (Model A Correct)',
    truthDesc: 'Model A accurately matches both the mechanism and the noise level.',
    m6Fallback: 'ADEQUATE_FIT',
    m7Fallback: 'ADEQUATE_FIT',
    m7Explain: 'Candidate Model A fits the data cleanly without requiring nuisance adjustments or new mechanisms.',
  },
];

function ModelInadequacyLab({ m7Health }: { m7Health?: M7HealthStatus }) {
  const [scIdx, setScIdx] = useState(0);
  const [seed, setSeed] = useState(77);
  const [live, setLive] = useState<M7InadequacyResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const sc = INADEQUACY_SCENARIOS[scIdx];

  useEffect(() => {
    let cancelled = false;
    if (!m7Health?.connected) {
      setLive(null);
      return;
    }
    setLoading(true);
    runLiveInadequacyDiagnosis({ scenario: sc.id, seed, n: 260 }).then((res) => {
      if (!cancelled) {
        setLive(res);
        setLoading(false);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [m7Health?.connected, sc.id, seed]);

  const m6Verdict = live ? live.m6_naive_classification : sc.m6Fallback;
  const m7Verdict = live ? live.m7_classification : sc.m7Fallback;
  const explanation = live?.explanation || sc.m7Explain;
  const histNoise =
    RESEARCH_SNAPSHOT.m7_fixed_regression.counterexamples_m6_vs_m7['nuisance_noise_scale_1.35x'];

  const m6Wrong = sc.id !== 'omitted_path' && m6Verdict === 'TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY';

  return (
    <div style={{ display: 'grid', gap: '1.15rem' }}>
      <div className="lab-panel">
        <div className="lab-header">
          <div>
            <h3 style={{ marginBottom: '0.25rem' }}>5-Stage Model Inadequacy Diagnostic Lab</h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
              Choose a hidden data-generating anomaly below and watch how <strong>Milestone 6&apos;s raw goodness-of-fit test</strong> panics vs. how <strong>Milestone 7&apos;s 5-stage diagnostic</strong> pinpoints whether the failure is nuisance noise or a genuine missing mechanism!
            </p>
          </div>
          <StatusBadge
            kind="actual"
            customLabel={live ? 'Live M7 Python diagnose_model_inadequacy()' : 'Actual M7 5-Stage Logic'}
          />
        </div>

        <div className="pill-row" style={{ marginBottom: '1rem' }} role="group" aria-label="Model inadequacy scenarios">
          {INADEQUACY_SCENARIOS.map((item, idx) => (
            <button
              key={item.id}
              type="button"
              className="choice-pill"
              aria-pressed={scIdx === idx}
              onClick={() => setScIdx(idx)}
            >
              {item.label}
            </button>
          ))}
          <button type="button" className="btn btn-sm" onClick={() => setSeed((s) => s + 1)}>
            <RefreshCw size={13} aria-hidden="true" /> New Seed (#{seed + 1})
          </button>
        </div>

        <div className="callout callout-assumption" style={{ marginBottom: '1rem', fontSize: '0.88rem' }}>
          <strong>Hidden Reality Behind the Data:</strong> {sc.truthDesc}
        </div>

        {/* M6 vs M7 Side-by-Side Comparison */}
        <div className="grid-2" style={{ marginBottom: '1rem' }}>
          <div
            className="card-subtle"
            style={{
              background: m6Wrong ? '#fef2f2' : '#ffffff',
              borderColor: m6Wrong ? 'var(--sci-uncertain-border)' : 'var(--border-subtle)',
              borderWidth: 2,
            }}
          >
            <div className="mono" style={{ fontSize: '0.73rem', fontWeight: 700, color: 'var(--ink-muted)' }}>
              MILESTONE 6 (NAIVE RAW GOF TEST)
            </div>
            <div
              className="mono"
              style={{
                fontSize: '0.84rem',
                fontWeight: 700,
                marginTop: '0.45rem',
                color: m6Wrong ? 'var(--sci-uncertain)' : 'var(--sci-validated)',
              }}
            >
              {m6Verdict}
            </div>
            <p style={{ fontSize: '0.82rem', color: 'var(--ink-secondary)', marginTop: '0.45rem', marginBottom: 0 }}>
              {m6Wrong
                ? 'FALSE ALARM! Raw Gaussian fit rejected (p < 0.001), so M6 blindly claimed a missing economic mechanism!'
                : 'Matches reality in this specific case.'}
            </p>
          </div>

          <div
            className="card-subtle"
            style={{
              background: '#f0fdf7',
              borderColor: 'var(--sci-validated-border)',
              borderWidth: 2,
            }}
          >
            <div className="mono" style={{ fontSize: '0.73rem', fontWeight: 700, color: 'var(--sci-validated)' }}>
              MILESTONE 7 (5-STAGE NUISANCE-ROBUST DIAGNOSTIC)
            </div>
            <div className="mono" style={{ fontSize: '0.84rem', fontWeight: 700, marginTop: '0.45rem', color: 'var(--sci-math)' }}>
              {m7Verdict}
            </div>
            <p style={{ fontSize: '0.82rem', color: 'var(--ink-secondary)', marginTop: '0.45rem', marginBottom: 0 }}>
              {explanation}
            </p>
          </div>
        </div>

        {/* 5-Stage Pipeline Diagram */}
        <div className="card-subtle">
          <div className="mono" style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--ink-muted)', marginBottom: '0.5rem' }}>
            MILESTONE 7 FIVE-STAGE FILTER (MUST CLEAR NUISANCES BEFORE CLAIMING A MISSING MECHANISM):
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '0.5rem' }}>
            {[
              { step: 'Stage 1', title: 'Raw Fit & N_eff', active: m7Verdict === 'ADEQUATE_FIT' || m7Verdict === 'SERIAL_DEPENDENCE_DETECTED' },
              { step: 'Stage 2', title: 'Variance Break vs. Heavy Tails', active: m7Verdict === 'INCORRECT_NOISE_DISTRIBUTION_HEAVY_TAILS' || m7Verdict === 'VARIANCE_REGIME_BREAK' },
              { step: 'Stage 3', title: 'Noise Scale (Free Variance)', active: m7Verdict === 'INCORRECT_NOISE_VARIANCE_OR_SCALE' },
              { step: 'Stage 4', title: 'Free Parameter Refit in DAG', active: m7Verdict === 'INCORRECT_PARAMETER_VALUES' },
              { step: 'Stage 5', title: 'Omitted Path Candidate', active: m7Verdict === 'OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE' },
            ].map((st) => (
              <div
                key={st.step}
                style={{
                  padding: '0.55rem 0.65rem',
                  borderRadius: 8,
                  background: st.active ? '#ede9fe' : '#ffffff',
                  border: st.active ? '2px solid var(--sci-math-border)' : '1px solid var(--border-subtle)',
                }}
              >
                <div className="mono" style={{ fontSize: '0.7rem', color: st.active ? 'var(--sci-math)' : 'var(--ink-muted)', fontWeight: 700 }}>
                  {st.step} {st.active ? '← TRIGGERED' : ''}
                </div>
                <div style={{ fontSize: '0.8rem', fontWeight: 650, marginTop: 2 }}>{st.title}</div>
              </div>
            ))}
          </div>
          {live && (
            <div style={{ marginTop: '0.65rem', fontSize: '0.78rem', color: 'var(--sci-validated)', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <Cpu size={14} aria-hidden="true" />
              Live M7 Python diagnostic: raw p = {live.best_raw_gof_p}, N_eff = {live.n_eff}, max |ρ₁| = {live.max_abs_rho1}. {loading ? 'Updating…' : ''}
            </div>
          )}
        </div>
      </div>

      {/* Historical M6 vs M7 Noise Scale Box */}
      {histNoise && (
        <div className="callout callout-validated" style={{ fontSize: '0.86rem' }}>
          <strong>Fixed-Seed Project Evidence (<code>m7_fixed_regression_comparison.json</code>, 20 reps):</strong>{' '}
          On a correct mechanism with <code>1.35×</code> noise scale, Milestone 6 raised a false &ldquo;missing mechanism&rdquo; alarm <strong>{(histNoise.m6_false_outside_library_rate * 100).toFixed(0)}%</strong> of the time. Milestone 7 reduced false missing-mechanism alarms to <strong>{(histNoise.m7_false_missing_mechanism_rate * 100).toFixed(0)}%</strong>!
        </div>
      )}
    </div>
  );
}

export function Lesson11({ depth, onSelectLesson, onOpenGlossary, m7Health }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={11}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          Bayesian updating always gives 100% of your probability to the explanations on your list — even if <strong>every single explanation on your list is wrong</strong>! Yet if you naively declare &ldquo;a brand-new economic mechanism is missing!&rdquo; whenever models fit poorly, you will fool yourself every time a war or pandemic simply makes economic data noisier.
        </p>
      }
      thinkPrompt={{
        question: 'If every model in your library fails a goodness-of-fit test on real economic data, does that prove you discovered a missing economic mechanism?',
        options: [
          'Yes — poor fit means the true mechanism is outside our library',
          'No — poor fit could be wrong noise variance, fat-tailed outliers, autocorrelation, wrong parameters, OR a missing mechanism',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Exactly right!</strong> Detecting that a model fits poorly is NOT the same as knowing <em>why</em> it failed — nor is it the same as discovering the missing mechanism!
            </span>
          ) : (
            <span>
              <strong>That exact error tripped up Milestone 6!</strong> Click <em>Larger Shock Noise (1.45× SD)</em> below to watch M6 panic while M7 diagnoses the real cause cleanly.
            </span>
          ),
      }}
      interactiveLab={<ModelInadequacyLab m7Health={m7Health} />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          A statistical model bundles a <em>causal structure</em> together with auxiliary assumptions about noise variance, Gaussian tails, independence over time, and measurement accuracy. Breaking any auxiliary assumption ruins goodness-of-fit even when the economic mechanism is 100% right!
        </p>
      }
      scientificConcept={{
        name: 'Nuisance-Robust Model Inadequacy Diagnosis',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            <GlossaryTerm id="model-inadequacy" onOpenGlossary={onOpenGlossary}>Model inadequacy diagnosis</GlossaryTerm> tests nuisance explanations first (bigger volatility, fat tails, serial correlation, refitted parameters) before tentatively flagging a possible omitted structural path — and defaults to <strong>Cause Unresolved</strong> whenever it cannot tell them apart.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            In Milestone 7&apos;s own frozen dynamic oil suite (`v7.0.0`), Stage 6 initially used an overly permissive `OR` condition and missed omitted paths (`5/25`, honestly preserved in `m7_dynamic_oil_results_v7_0_0.json`). Changing that single condition to `AND` (`v7.0.1`) raised omitted-path detection to `25/25` while keeping nuisance false alarms at `0/75`.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            Implemented in <code>m7/inadequacy/diagnostics.py</code> (<code>diagnose_model_inadequacy</code>), combining Bartlett <code>N_eff</code>, multivariate Student-t profile MLE, scale-invariant correlation LRTs, and <code>LinearGaussianSCM.fit_free_dag_correlation()</code>.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Milestone 7&apos;s warrant validator strictly blocks promoting raw goodness-of-fit rejection into a &ldquo;missing mechanism discovery&rdquo; unless every nuisance stage has been evaluated.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          Reduced false missing-mechanism flags on 1.35× noise scale from 100% (M6) to 0% (M7) and achieved 100% omitted-path detection in `v7.0.1` developer integration tests (awaiting Claude&apos;s blind review).
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          In `S06`, a 2-regime Gaussian variance jump was sub-classified as heavy tails rather than a variance break (both properly avoided false missing-mechanism alarms; within-regime kurtosis check is planned for M8). And spotting an omitted mechanism still does NOT automatically tell you <em>what</em> the new mechanism is!
        </p>
      }
    />
  );
}

/* ============================================================================
   LESSON 12: HOW COULD A COMPUTER DISCOVER AN ECONOMIC THEORY?
   Interactive Visual Economic Mechanism Builder (PROPOSED FUTURE CAPABILITY)
   ============================================================================ */

interface BlockDef {
  id: string;
  label: string;
  group: 'Financial' | 'Real Economy' | 'Prices & Beliefs' | 'Rules';
  x: number;
  y: number;
  color: string;
}

const PRIMITIVE_BLOCKS: BlockDef[] = [
  { id: 'credit', label: 'Credit Creation', group: 'Financial', x: 90, y: 55, color: '#7c3aed' },
  { id: 'repayment', label: 'Debt Repayment', group: 'Financial', x: 90, y: 155, color: '#7c3aed' },
  { id: 'transactions', label: 'Transactions', group: 'Financial', x: 245, y: 55, color: '#5b21b6' },
  { id: 'income', label: 'Income', group: 'Financial', x: 245, y: 155, color: '#2563eb' },
  { id: 'expenditure', label: 'Expenditure', group: 'Real Economy', x: 400, y: 55, color: '#2563eb' },
  { id: 'production', label: 'Production', group: 'Real Economy', x: 400, y: 155, color: '#059669' },
  { id: 'inventories', label: 'Inventories', group: 'Real Economy', x: 555, y: 155, color: '#059669' },
  { id: 'prices', label: 'Prices', group: 'Prices & Beliefs', x: 555, y: 55, color: '#dc2626' },
  { id: 'wages', label: 'Wages', group: 'Prices & Beliefs', x: 400, y: 245, color: '#ea580c' },
  { id: 'expectations', label: 'Expectations', group: 'Prices & Beliefs', x: 555, y: 245, color: '#db2777' },
  { id: 'rules', label: 'Institutional Limits', group: 'Rules', x: 165, y: 245, color: '#b45309' },
];

interface MechLink {
  from: string;
  to: string;
  sign: 1 | -1;
}

const MECHANISM_PRESETS: Record<
  string,
  { name: string; desc: string; active: string[]; links: MechLink[] }
> = {
  creditDemand: {
    name: 'Credit-Driven Demand Expansion',
    desc: 'New bank credit boosts expenditure → production & prices; rising wages feed income while institutional limits cap runaway lending.',
    active: ['credit', 'repayment', 'transactions', 'income', 'expenditure', 'production', 'prices', 'wages', 'rules'],
    links: [
      { from: 'credit', to: 'transactions', sign: 1 },
      { from: 'transactions', to: 'expenditure', sign: 1 },
      { from: 'expenditure', to: 'production', sign: 1 },
      { from: 'expenditure', to: 'prices', sign: 1 },
      { from: 'production', to: 'wages', sign: 1 },
      { from: 'wages', to: 'income', sign: 1 },
      { from: 'income', to: 'repayment', sign: 1 },
      { from: 'rules', to: 'credit', sign: -1 },
    ],
  },
  inventoryShock: {
    name: 'Inventory Bottleneck & Expectations Spiral',
    desc: 'Production shortfalls drain inventories, pushing up prices and inflation expectations even while real spending cools.',
    active: ['income', 'expenditure', 'production', 'inventories', 'prices', 'expectations'],
    links: [
      { from: 'income', to: 'expenditure', sign: 1 },
      { from: 'expenditure', to: 'inventories', sign: -1 },
      { from: 'production', to: 'inventories', sign: 1 },
      { from: 'inventories', to: 'prices', sign: -1 },
      { from: 'prices', to: 'expectations', sign: 1 },
      { from: 'expectations', to: 'prices', sign: 1 },
    ],
  },
  brokenAccounting: {
    name: 'Broken Demo (Violates Accounting Rules!)',
    desc: 'Debt repayment without credit creation AND expenditure with no income/credit source — watch the accounting checker catch both errors!',
    active: ['repayment', 'expenditure', 'prices'],
    links: [
      { from: 'repayment', to: 'expenditure', sign: 1 },
      { from: 'expenditure', to: 'prices', sign: 1 },
    ],
  },
};

function MechanismBuilderLab() {
  const [activeBlocks, setActiveBlocks] = useState<string[]>(MECHANISM_PRESETS.creditDemand.active);
  const [links, setLinks] = useState<MechLink[]>(MECHANISM_PRESETS.creditDemand.links);
  const [newFrom, setNewFrom] = useState('expenditure');
  const [newTo, setNewTo] = useState('prices');
  const [newSign, setNewSign] = useState<1 | -1>(1);
  const [shockSize, setShockSize] = useState(1.5);

  const toggleBlock = (id: string) => {
    setActiveBlocks((prev) => {
      if (prev.includes(id)) {
        setLinks((ls) => ls.filter((l) => l.from !== id && l.to !== id));
        return prev.filter((x) => x !== id);
      }
      return [...prev, id];
    });
  };

  const addLink = () => {
    if (newFrom === newTo) return;
    if (!activeBlocks.includes(newFrom) || !activeBlocks.includes(newTo)) return;
    if (links.some((l) => l.from === newFrom && l.to === newTo)) return;
    setLinks((prev) => [...prev, { from: newFrom, to: newTo, sign: newSign }]);
  };

  // Check accounting & structural constraints
  const diagnostics = useMemo(() => {
    const errors: string[] = [];
    const warnings: string[] = [];

    if (activeBlocks.includes('repayment') && !activeBlocks.includes('credit')) {
      errors.push('Accounting Violation: "Debt Repayment" requires "Credit Creation" (you cannot repay debt stocks that were never issued).');
    }
    if (
      activeBlocks.includes('expenditure') &&
      !activeBlocks.includes('income') &&
      !activeBlocks.includes('credit') &&
      !activeBlocks.includes('transactions')
    ) {
      errors.push('Stock-Flow Violation: "Expenditure" has no funding source (add Income, Credit Creation, or Transactions).');
    }
    if (activeBlocks.includes('inventories') && !activeBlocks.includes('production')) {
      errors.push('Physical Consistency Violation: "Inventories" require "Production" (goods cannot accumulate in warehouses without being produced).');
    }
    if (
      links.some((l) => l.from === 'prices' && l.to === 'expectations' && l.sign === 1) &&
      links.some((l) => l.from === 'expectations' && l.to === 'prices' && l.sign === 1) &&
      !activeBlocks.includes('rules')
    ) {
      warnings.push('Unanchored Positive Feedback Loop: Prices ↔ Expectations positive loop without Institutional Limits can explode!');
    }
    if (links.length === 0) {
      warnings.push('No causal links connected yet — add edges to simulate dynamic behavior.');
    }
    return { errors, warnings, valid: errors.length === 0 };
  }, [activeBlocks, links]);

  // Simulate 16-quarter stylized trajectories from assembled graph
  const trajectory = useMemo(() => {
    const T = 16;
    const state: Record<string, number[]> = {};
    for (const b of PRIMITIVE_BLOCKS) state[b.id] = new Array(T).fill(0);

    // Initial impulse at t=1 on first active block (credit, production, or expenditure)
    const entryNode = activeBlocks.includes('credit')
      ? 'credit'
      : activeBlocks.includes('production')
      ? 'production'
      : activeBlocks[0] ?? 'expenditure';

    for (let t = 1; t < T; t++) {
      for (const id of activeBlocks) {
        let val = 0.55 * state[id][t - 1];
        if (t === 1 && id === entryNode) val += shockSize;
        for (const l of links) {
          if (l.to === id) {
            val += l.sign * 0.38 * state[l.from][t - 1];
          }
        }
        state[id][t] = Math.max(-6, Math.min(6, val));
      }
    }
    return state;
  }, [activeBlocks, links, shockSize]);

  const W = 480;
  const H = 165;
  const padL = 38;
  const padR = 14;
  const allVals = [
    ...trajectory.prices,
    ...trajectory.production,
    ...trajectory.expenditure,
    ...trajectory.inventories,
  ];
  const maxAbs = Math.max(0.6, ...allVals.map((v) => Math.abs(v))) * 1.15;
  const xS = (t: number) => padL + (t / 15) * (W - padL - padR);
  const yS = (v: number) => 88 - (v / maxAbs) * 58;
  const mkPath = (arr: number[]) =>
    arr.map((v, t) => `${t === 0 ? 'M' : 'L'} ${xS(t).toFixed(1)} ${yS(v).toFixed(1)}`).join(' ');

  return (
    <div className="lab-panel">
      <div className="lab-header">
        <div>
          <h3 style={{ marginBottom: '0.25rem' }}>Interactive Visual Economic Mechanism Builder</h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
            Snap together building blocks from the future Milestone 9+ compositional grammar, connect causal arrows, test stock-flow &amp; accounting rules, and simulate the resulting macro trajectories!
          </p>
        </div>
        <StatusBadge
          kind="future"
          customLabel="Proposed Future Capability (M9+ Demo — NOT Validated Discovery)"
        />
      </div>

      {/* Explicit Honest Disclosure */}
      <div className="callout callout-assumption" style={{ marginBottom: '1rem', fontSize: '0.84rem' }}>
        <strong>Important Epistemic Disclosure:</strong> This builder is an <strong>educational illustration of Formal Economics&apos; future Milestone 9–10 vision</strong>. Automated compositional discovery is <strong>not</strong> yet implemented in Milestone 7 and has never yet discovered a novel economic theory.
      </div>

      {/* Starter Presets */}
      <div className="pill-row" style={{ marginBottom: '1rem' }}>
        {Object.entries(MECHANISM_PRESETS).map(([k, p]) => (
          <button
            key={k}
            type="button"
            className="btn btn-sm"
            onClick={() => {
              setActiveBlocks(p.active);
              setLinks(p.links);
            }}
          >
            Preset: {p.name}
          </button>
        ))}
      </div>

      <div className="grid-2" style={{ gap: '1.15rem' }}>
        {/* Left: Visual Mechanism Canvas + Block Palette */}
        <div style={{ display: 'grid', gap: '0.8rem' }}>
          <svg
            role="img"
            aria-label="Interactive economic mechanism graph showing active building blocks and causal links"
            viewBox="0 0 650 290"
            style={{ width: '100%', height: 'auto', background: '#fcfbf9', border: '1px solid var(--border-subtle)', borderRadius: 12 }}
          >
            <title>Economic Mechanism Compositional Canvas</title>
            <defs>
              <marker id="mb-pos" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#1d4ed8" />
              </marker>
              <marker id="mb-neg" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#dc2626" />
              </marker>
            </defs>

            {/* Causal Links */}
            {links.map((l, idx) => {
              const a = PRIMITIVE_BLOCKS.find((b) => b.id === l.from);
              const b = PRIMITIVE_BLOCKS.find((b) => b.id === l.to);
              if (!a || !b) return null;
              return (
                <line
                  key={`${l.from}-${l.to}-${idx}`}
                  x1={a.x}
                  y1={a.y}
                  x2={b.x}
                  y2={b.y}
                  stroke={l.sign === 1 ? '#2563eb' : '#dc2626'}
                  strokeWidth="2.3"
                  className="causal-flow"
                  markerEnd={l.sign === 1 ? 'url(#mb-pos)' : 'url(#mb-neg)'}
                />
              );
            })}

            {/* Clickable Primitive Blocks */}
            {PRIMITIVE_BLOCKS.map((b) => {
              const on = activeBlocks.includes(b.id);
              return (
                <g
                  key={b.id}
                  transform={`translate(${b.x}, ${b.y})`}
                  style={{ cursor: 'pointer' }}
                  onClick={() => toggleBlock(b.id)}
                  role="button"
                  tabIndex={0}
                  aria-pressed={on}
                  aria-label={`Toggle block ${b.label}`}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      toggleBlock(b.id);
                    }
                  }}
                >
                  <rect
                    x="-62"
                    y="-20"
                    width="124"
                    height="40"
                    rx="10"
                    fill={on ? '#ffffff' : '#f3f1ec'}
                    stroke={on ? b.color : '#cbd5e1'}
                    strokeWidth={on ? 2.4 : 1.2}
                    opacity={on ? 1 : 0.45}
                  />
                  <text x="0" y="-3" textAnchor="middle" fontSize="8" fontWeight="700" fill={on ? b.color : '#94a3b8'}>
                    {b.group.toUpperCase()}
                  </text>
                  <text x="0" y="11" textAnchor="middle" fontSize="10.5" fontWeight="700" fill={on ? '#181a1f' : '#94a3b8'}>
                    {b.label}
                  </text>
                </g>
              );
            })}
          </svg>
          <div style={{ fontSize: '0.78rem', color: 'var(--ink-muted)' }}>
            Tip: Click any block directly on the canvas to activate or remove it. Blue arrows = positive (+), Red arrows = dampening (−).
          </div>

          {/* Add / Manage Links */}
          <div className="card-subtle" style={{ display: 'grid', gap: '0.6rem' }}>
            <div style={{ fontSize: '0.8rem', fontWeight: 700 }}>Connect Two Active Blocks</div>
            <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap', alignItems: 'center' }}>
              <select
                aria-label="Source block"
                value={newFrom}
                onChange={(e) => setNewFrom(e.target.value)}
                style={{ padding: '0.35rem 0.5rem', borderRadius: 6, border: '1px solid var(--border-strong)', fontSize: '0.82rem' }}
              >
                {PRIMITIVE_BLOCKS.filter((b) => activeBlocks.includes(b.id)).map((b) => (
                  <option key={b.id} value={b.id}>{b.label}</option>
                ))}
              </select>
              <span>→</span>
              <select
                aria-label="Target block"
                value={newTo}
                onChange={(e) => setNewTo(e.target.value)}
                style={{ padding: '0.35rem 0.5rem', borderRadius: 6, border: '1px solid var(--border-strong)', fontSize: '0.82rem' }}
              >
                {PRIMITIVE_BLOCKS.filter((b) => activeBlocks.includes(b.id)).map((b) => (
                  <option key={b.id} value={b.id}>{b.label}</option>
                ))}
              </select>
              <select
                aria-label="Link polarity"
                value={newSign}
                onChange={(e) => setNewSign(Number(e.target.value) as 1 | -1)}
                style={{ padding: '0.35rem 0.5rem', borderRadius: 6, border: '1px solid var(--border-strong)', fontSize: '0.82rem' }}
              >
                <option value={1}>+ Positive</option>
                <option value={-1}>− Dampening</option>
              </select>
              <button type="button" className="btn btn-sm btn-primary" onClick={addLink}>
                <Plus size={13} aria-hidden="true" /> Add Link
              </button>
              <button type="button" className="btn btn-sm" onClick={() => setLinks([])}>
                <Trash2 size={13} aria-hidden="true" /> Clear Links
              </button>
            </div>
          </div>
        </div>

        {/* Right: Accounting Validator + Simulated Economy Output */}
        <div style={{ display: 'grid', gap: '0.85rem' }}>
          {/* Constraint Checker */}
          <div
            className="card-subtle"
            style={{
              background: diagnostics.valid ? '#f0fdf7' : '#fef2f2',
              borderColor: diagnostics.valid ? 'var(--sci-validated-border)' : 'var(--sci-uncertain-border)',
              borderWidth: 1.5,
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontWeight: 700, fontSize: '0.88rem', color: diagnostics.valid ? '#047857' : '#b91c1c' }}>
              {diagnostics.valid ? <CheckCircle2 size={17} aria-hidden="true" /> : <AlertTriangle size={17} aria-hidden="true" />}
              {diagnostics.valid ? 'Accounting & Stock-Flow Constraints Satisfied' : 'Accounting / Structural Constraint Violated!'}
            </div>
            {diagnostics.errors.map((e) => (
              <div key={e} style={{ fontSize: '0.82rem', color: '#991b1b', marginTop: '0.35rem' }}>• {e}</div>
            ))}
            {diagnostics.warnings.map((w) => (
              <div key={w} style={{ fontSize: '0.82rem', color: '#92400e', marginTop: '0.35rem' }}>⚠ {w}</div>
            ))}
          </div>

          {/* Shock slider */}
          <div className="control-group" style={{ marginBottom: 0 }}>
            <div className="control-label-row">
              <label htmlFor="mb-shock" className="control-label">Initial Impulse Shock Size</label>
              <span className="control-value">{shockSize >= 0 ? `+${shockSize.toFixed(1)}` : shockSize.toFixed(1)}</span>
            </div>
            <input id="mb-shock" type="range" min={-3} max={3} step={0.5} value={shockSize} onChange={(e) => setShockSize(parseFloat(e.target.value))} />
          </div>

          {/* Simulated Dynamic Response */}
          <figure style={{ margin: 0, background: '#fcfbf9', border: '1px solid var(--border-subtle)', borderRadius: 12, padding: '0.75rem' }}>
            <div style={{ fontSize: '0.8rem', fontWeight: 700, marginBottom: '0.35rem' }}>
              Simulated System Response (16 Quarters After Impulse)
            </div>
            <svg
              role="img"
              aria-label="Simulated 16-quarter trajectories for prices, production, expenditure, and inventories"
              viewBox={`0 0 ${W} ${H}`}
              style={{ width: '100%', height: 'auto', display: 'block' }}
            >
              <title>Simulated Dynamic Behavior of Composed Mechanism</title>
              <line x1={padL} y1="88" x2={W - padR} y2="88" stroke="#cbd5e1" strokeDasharray="4 4" />
              <text x={padL - 5} y="34" textAnchor="end" fontSize="9" fill="#64748b" fontFamily="JetBrains Mono, monospace">+{maxAbs.toFixed(1)}</text>
              <text x={padL - 5} y="91" textAnchor="end" fontSize="9" fill="#64748b" fontFamily="JetBrains Mono, monospace">0</text>
              <text x={padL - 5} y="148" textAnchor="end" fontSize="9" fill="#64748b" fontFamily="JetBrains Mono, monospace">−{maxAbs.toFixed(1)}</text>
              <path d={mkPath(trajectory.prices)} fill="none" stroke="#dc2626" strokeWidth="2.6" />
              <path d={mkPath(trajectory.production)} fill="none" stroke="#059669" strokeWidth="2.4" />
              <path d={mkPath(trajectory.expenditure)} fill="none" stroke="#2563eb" strokeWidth="2.2" strokeDasharray="5 3" />
              <path d={mkPath(trajectory.inventories)} fill="none" stroke="#d97706" strokeWidth="2" strokeDasharray="2 3" />
              <text x={padL + 6} y="16" fontSize="9.5" fill="#dc2626" fontWeight="700">— Prices</text>
              <text x={padL + 65} y="16" fontSize="9.5" fill="#059669" fontWeight="700">— Production</text>
              <text x={padL + 148} y="16" fontSize="9.5" fill="#2563eb" fontWeight="700">-- Expenditure</text>
              <text x={padL + 238} y="16" fontSize="9.5" fill="#d97706" fontWeight="700">·· Inventories</text>
            </svg>
            <figcaption style={{ fontSize: '0.78rem', color: 'var(--ink-muted)', marginTop: '0.35rem' }}>
              Watch how changing connections — e.g., flipping <em>Inventories → Prices</em> or adding <em>Institutional Limits → Credit</em> — completely reshapes how the economy responds!
            </figcaption>
          </figure>
        </div>
      </div>
    </div>
  );
}

export function Lesson12({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={12}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          Up to now, every explanation our engine tested was written in advance by humans. That raises the founding dream behind Formal Economics: <strong>could a scientific system ever assemble a brand-new economic explanation on its own — without simply guessing blindly or violating accounting laws?</strong>
        </p>
      }
      thinkPrompt={{
        question: 'If you want a computer to search for new economic theories, what stops it from inventing thousands of nonsensical formulas that merely overfit past numbers?',
        options: [
          'Just give it a bigger neural network and more data',
          'Restrict its search to accounting-consistent building blocks, derive falsifiable predictions, and test them on unseen interventions & blind data',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>That is the core principle of Compositional Discovery!</strong> Build from formal economic primitives (transactions, credit, inventories, legal limits), prune accounting violations automatically, and force every composed candidate to survive empirical tests.
            </span>
          ) : (
            <span>
              <strong>Curve-fitting alone never explains causation!</strong> Try the visual mechanism builder below — including the <em>Broken Accounting</em> preset — to see why formal primitive constraints narrow the search to meaningful economic systems.
            </span>
          ),
      }}
      interactiveLab={<MechanismBuilderLab />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          Just as chemistry builds millions of molecules from a small periodic table obeying conservation of mass, macroeconomics can be expressed from a compact grammar of stock-flow, legal, and behavioral primitives. Any combination that breaks bookkeeping identities is eliminated before touching data; surviving combinations yield distinct testable predictions.
        </p>
      }
      scientificConcept={{
        name: 'Compositional Scientific Discovery (Milestones 9–10 Vision)',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            <GlossaryTerm id="compositional-discovery" onOpenGlossary={onOpenGlossary}>Compositional discovery</GlossaryTerm> separates the <em>alphabet</em> (13 elementary economic primitives) from the <em>sentences</em> (complete economic theories). A future discovery engine gets only the alphabet — never the held-out target theory — and must compose candidate mechanisms that survive blind empirical testing.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            Recorded in <code>research/milestone-7/ROADMAP.md</code> as the strict architectural principle for Milestones 9–10: developers specify the grammar of admissible primitives, NEVER the held-out explanatory structure. Strictly deferred until Milestone 7 (Epistemic Integrity) and Milestone 8 (Dynamic Discrimination) pass independent blind review.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            The 13 candidate primitives in <code>ROADMAP.md</code> are: Transactions, Settlement, Credit creation/repayment, Stock-flow accumulation, Income &amp; expenditure, Production constraints, Inventory adjustment, Price setting, Wage bargaining, Expectations, Portfolio allocation, Institutional restrictions, and Feedback relationships.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Formal Economics deliberately refused to rush into automated discovery before building semantic precision (M1–M3), causal identification (M5–M6), and epistemic warrants (M7) — because an untrustworthy discovery engine would merely automate false discoveries.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          Built the foundational primitives (M1 Lean obligations, M3 composable model blocks, M4 8-channel compiler, M7 warrant + BOED + inadequacy infrastructure) and formally recorded the M9–M10 roadmap.
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          <strong>Everything in automated compositional discovery remains future research!</strong> Zero novel economic hypotheses have been generated by the engine to date. See the <strong>Research Frontier</strong> tab for Milestones 7–10.
        </p>
      }
    />
  );
}
