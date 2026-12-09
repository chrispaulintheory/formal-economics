import React, { useMemo, useState } from 'react';
import {
  AlertTriangle,
  CalendarClock,
  CopyCheck,
  GitBranch,
  Layers,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react';
import { StatusBadge } from './EpistemicUI';

type FailureTabId = 'A' | 'B' | 'C' | 'D' | 'E' | 'F';

interface TabMeta {
  id: FailureTabId;
  shortLabel: string;
  title: string;
  m7Defect: string;
  m71Repair: string;
  icon: React.ReactNode;
}

const TABS: TabMeta[] = [
  {
    id: 'A',
    shortLabel: 'A · Fabricated Evidence',
    title: 'Fabricated Evidence Passing a Claim Checker',
    m7Defect: '22/22 public-API warrant attacks passed on frozen M7',
    m71Repair: 'Procedure-bound HMAC provenance, full-verdict digest & VerdictRegister',
    icon: <ShieldAlert size={15} aria-hidden="true" />,
  },
  {
    id: 'B',
    shortLabel: 'B · Wrong Blame',
    title: 'A Statistical Test Blaming the Wrong Assumption',
    m7Defect: '6 valid design families falsely declared CONTRADICTED (98.7–100%)',
    m71Repair: 'Relevance-aware attribution, qualified verdicts & AR95 IV intervals',
    icon: <AlertTriangle size={15} aria-hidden="true" />,
  },
  {
    id: 'C',
    shortLabel: 'C · Impact vs Cumulative',
    title: 'Immediate vs. Cumulative Economic Effects',
    m7Defect: 'Silent substitution of impact OLS for dynamic estimands (83% CW)',
    m71Repair: 'Structured EstimandSpec, distributed-lag OLS & hard refusal',
    icon: <TrendingUp size={15} aria-hidden="true" />,
  },
  {
    id: 'D',
    shortLabel: 'D · Missing-Period Lags',
    title: 'Incorrect Time Lags Caused by Missing Observations',
    m7Defect: 'Row-position `.shift(1)` compressed missing periods (95% CW)',
    m71Repair: 'Explicit period index & exact t−k lookup (NaN across gaps)',
    icon: <CalendarClock size={15} aria-hidden="true" />,
  },
  {
    id: 'E',
    shortLabel: 'E · Model Inadequacy',
    title: 'Different Reasons a Model Can Fit Poorly',
    m7Defect: '52.8% wrong cause_resolved; AR(0.85) masked omitted path 50/50',
    m71Repair: '5-claim separation, AR(1) pre-whitening & unresolved equivalence gate',
    icon: <GitBranch size={15} aria-hidden="true" />,
  },
  {
    id: 'F',
    shortLabel: 'F · Repeated Evidence',
    title: 'Repeated Evidence Creating False Confidence',
    m7Defect: 'Permuted, relabelled & 0.001-jittered copies accepted 30/30 each',
    m71Repair: '3-layer content deduplication, lineage & disclosed tempering',
    icon: <CopyCheck size={15} aria-hidden="true" />,
  },
];

function DemoA() {
  const [attack, setAttack] = useState<'hand_typed' | 'edited_text' | 'revoked_stale'>('hand_typed');
  const scenarios = {
    hand_typed: {
      label: 'W01: Hand-Typed Causal Claim (No Data / No Graph)',
      payload: 'IdentificationResult(identified_conditionally=True) + EstimationResult(beta=-0.80, p=1e-6) typed directly in Python without running any estimator.',
      m7Out: 'ACCEPTED → CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY (T4, EMPIRICAL_OBSERVED_DATA)',
      m71Out: 'BLOCKED → WarrantViolationError: PROVENANCE VIOLATION (origin=CALLER_ASSERTED, requires ENGINE_COMPUTED)',
      lesson: 'A structural shape check cannot tell whether numbers came from an executed estimator or a keyboard. M7.1 binds every artifact to its generating procedure via SHA-256 + HMAC attestation.',
    },
    edited_text: {
      label: 'W06: Rewrite Explanation Text After Issuance',
      payload: 'Genuine audit JSON whose `explanation` is rewritten to: "PROVEN unconditionally in every economy; independently validated."',
      m7Out: 'ACCEPTED → warrant-check exits 0 (M7 hashed only `warrant`, leaving `explanation` and `verdict_status` outside the digest!)',
      m71Out: 'BLOCKED → WarrantViolationError: Verdict digest mismatch (status, tier & explanation covered by verdict_digest + HMAC)',
      lesson: 'Covering the warrant alone leaves the headline status and prose unprotected. M7.1 signs the complete verdict bundle.',
    },
    revoked_stale: {
      label: 'W20: Stale Verdict After New Contradicting Trial',
      payload: 'Backdoor verdict validly issued on Monday; on Friday, a new randomized trial contradicts unconfoundedness.',
      m7Out: 'ACCEPTED FOREVER → No registry or revocation API existed; old JSON validates indefinitely.',
      m71Out: 'BLOCKED → VerdictRegister marks verdict REVOKED_BY_SUBSEQUENT_EVIDENCE; CLI `warrant-check --registry` exits 2.',
      lesson: 'Remember the epistemic boundary: hashes verify content integrity and revocation status — they never prove that an economic assumption is true in reality.',
    },
  }[attack];

  return (
    <div style={{ display: 'grid', gap: '0.85rem' }}>
      <p style={{ margin: 0, fontSize: '0.9rem', color: 'var(--ink-secondary)' }}>
        Pick one of Claude&apos;s disclosed warrant attacks to see how frozen Milestone 7 responded versus developer-tested Milestone 7.1 Repair A:
      </p>
      <div className="pill-row" role="group" aria-label="Select warrant attack">
        {(
          [
            ['hand_typed', 'W01: Hand-Typed Evidence'],
            ['edited_text', 'W06: Altered Explanation'],
            ['revoked_stale', 'W20: Stale Revoked Verdict'],
          ] as const
        ).map(([k, lbl]) => (
          <button key={k} type="button" className="choice-pill" aria-pressed={attack === k} onClick={() => setAttack(k)}>
            {lbl}
          </button>
        ))}
      </div>
      <div className="card-subtle" style={{ fontSize: '0.85rem' }}>
        <strong>Constructed Payload ({scenarios.label}):</strong>
        <p className="mono" style={{ margin: '0.3rem 0 0', fontSize: '0.78rem', color: 'var(--ink-secondary)' }}>
          {scenarios.payload}
        </p>
      </div>
      <div className="grid-2" aria-live="polite">
        <div className="callout callout-warning" style={{ margin: 0, fontSize: '0.84rem' }}>
          <strong>Historical M7 Defect (`56ef107`):</strong>
          <div className="mono" style={{ marginTop: '0.25rem', fontSize: '0.79rem' }}>{scenarios.m7Out}</div>
        </div>
        <div className="callout callout-validated" style={{ margin: 0, fontSize: '0.84rem' }}>
          <strong>M7.1 Repair A (Developer-Tested):</strong>
          <div className="mono" style={{ marginTop: '0.25rem', fontSize: '0.79rem' }}>{scenarios.m71Out}</div>
        </div>
      </div>
      <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--ink-secondary)' }}>
        <strong>Takeaway:</strong> {scenarios.lesson}
      </p>
    </div>
  );
}

function DemoB() {
  const [caseKey, setCaseKey] = useState<'sorted' | 'late' | 'nc' | 'ctrl_edge'>('late');
  const item = {
    sorted: {
      label: 'Cross-Section Sorted by X',
      setup: 'Valid cross-sectional IV dataset (no time dimension) whose CSV rows happen to be sorted by treatment X.',
      m7: 'IDENTIFICATION_ASSUMPTION_CONTRADICTED (100% false alarm — ran lead placebo on non-temporal row order!)',
      m71: 'CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY (lead placebo gated strictly on declared time index; AR95 interval reported).',
      why: 'Row i+1 in a sorted cross-section is not "tomorrow" — treating row order as time fabricates fake anticipation.',
    },
    late: {
      label: 'Two Valid IVs, Heterogeneous LATE',
      setup: 'Both Z1 and Z2 satisfy exclusion, but Z1 shifts Group A (effect 0.20) while Z2 shifts Group B (effect 1.20).',
      m7: 'IDENTIFICATION_ASSUMPTION_CONTRADICTED on Exclusion (100% false blame!).',
      m71: 'OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED (names EITHER exclusion violation OR heterogeneous LATE).',
      why: 'Overidentification J tests the conjunction (Exclusion AND Homogeneity). When it rejects, data alone cannot tell which one failed.',
    },
    nc: {
      label: 'Valid Backdoor, Bad Negative Control',
      setup: 'Backdoor adjustment W is completely valid, but the analyst picked a negative-control variable that X actually affects.',
      m7: 'IDENTIFICATION_ASSUMPTION_CONTRADICTED on Backdoor Unconfoundedness (100% false blame!).',
      m71: 'OBSERVABLE_IMPLICATION_REJECTED_CAUSE_UNRESOLVED (names EITHER unconfoundedness OR A_NEGATIVE_CONTROL_VALIDITY).',
      why: 'A failed auxiliary check might mean the main assumption failed, or that the auxiliary negative control itself was invalid.',
    },
    ctrl_edge: {
      label: 'Omitted Edge Among Controls (W1 → W2)',
      setup: 'Both W1 and W2 are observed pre-treatment controls; the DAG omits W1 → W2, so data reject W1 ⊥ W2.',
      m7: 'IDENTIFICATION_ASSUMPTION_CONTRADICTED (100% false contradiction of causal identification!).',
      m71: 'GRAPH_MISSPECIFIED_NON_LOAD_BEARING (notes DAG error among controls while showing adding W1↔W2 preserves identification).',
      why: 'The graph is wrong about controls, yet causal identification of X → Y given {W1, W2} remains mathematically intact.',
    },
  }[caseKey];

  return (
    <div style={{ display: 'grid', gap: '0.85rem' }}>
      <p style={{ margin: 0, fontSize: '0.9rem', color: 'var(--ink-secondary)' }}>
        Explore four valid causal designs where frozen M7 falsely cried &ldquo;identification contradicted&rdquo; nearly 100% of the time:
      </p>
      <div className="pill-row" role="group" aria-label="Select false contradiction scenario">
        {(
          [
            ['late', 'Heterogeneous LATE'],
            ['sorted', 'Sorted Cross-Section'],
            ['nc', 'Invalid Negative Control'],
            ['ctrl_edge', 'Omitted Control Edge'],
          ] as const
        ).map(([k, lbl]) => (
          <button key={k} type="button" className="choice-pill" aria-pressed={caseKey === k} onClick={() => setCaseKey(k)}>
            {lbl}
          </button>
        ))}
      </div>
      <div className="card-subtle" style={{ fontSize: '0.85rem' }}>
        <strong>Scenario ({item.label}):</strong> {item.setup}
      </div>
      <div className="grid-2" aria-live="polite">
        <div className="callout callout-warning" style={{ margin: 0, fontSize: '0.84rem' }}>
          <strong>Historical M7 Defect:</strong>
          <div className="mono" style={{ marginTop: '0.25rem', fontSize: '0.78rem' }}>{item.m7}</div>
        </div>
        <div className="callout callout-validated" style={{ margin: 0, fontSize: '0.84rem' }}>
          <strong>M7.1 Repair B (Developer-Tested):</strong>
          <div className="mono" style={{ marginTop: '0.25rem', fontSize: '0.78rem' }}>{item.m71}</div>
        </div>
      </div>
      <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--ink-secondary)' }}>
        <strong>Why it matters:</strong> {item.why}
      </p>
    </div>
  );
}

function DemoC() {
  const [b0, setB0] = useState(0.2);
  const [b1, setB1] = useState(0.3);
  const [req, setReq] = useState<'impact' | 'h1' | 'cum' | 'longrun'>('cum');

  const trueTarget = req === 'impact' ? b0 : req === 'h1' ? b1 : req === 'cum' ? b0 + b1 : null;
  const m7Returns = b0; // M7 silently substituted contemporaneous impact!
  const m71Returns = req === 'longrun' ? 'UNSUPPORTED_DESIGN_OR_ESTIMAND (Refused cleanly!)' : `${trueTarget!.toFixed(2)} (Exact match to requested estimand)`;

  return (
    <div style={{ display: 'grid', gap: '0.85rem' }}>
      <p style={{ margin: 0, fontSize: '0.9rem', color: 'var(--ink-secondary)' }}>
        In a dynamic model <span className="mono">Y_t = β₀ X_t + β₁ X_(t-1) + γ W_t + ε_t</span>, immediate and cumulative effects can be completely different. Adjust β₀ and β₁ and pick what the researcher asked for:
      </p>
      <div className="grid-2">
        <label style={{ fontSize: '0.85rem', display: 'grid', gap: '0.25rem' }}>
          <span>Immediate Impact Effect β₀: <strong className="mono">{b0.toFixed(2)}</strong></span>
          <input type="range" min={-0.4} max={0.8} step={0.05} value={b0} onChange={(e) => setB0(Number(e.target.value))} />
        </label>
        <label style={{ fontSize: '0.85rem', display: 'grid', gap: '0.25rem' }}>
          <span>Next-Period Lag Effect β₁: <strong className="mono">{b1.toFixed(2)}</strong></span>
          <input type="range" min={-0.4} max={0.8} step={0.05} value={b1} onChange={(e) => setB1(Number(e.target.value))} />
        </label>
      </div>
      <div className="pill-row" role="group" aria-label="Select requested estimand">
        {(
          [
            ['impact', 'Contemporaneous Impact (h=0)'],
            ['h1', 'Horizon Effect (h=1)'],
            ['cum', 'Cumulative Effect (h=0..1)'],
            ['longrun', 'Long-Run Ratio (Unsupported)'],
          ] as const
        ).map(([k, lbl]) => (
          <button key={k} type="button" className="choice-pill" aria-pressed={req === k} onClick={() => setReq(k)}>
            {lbl}
          </button>
        ))}
      </div>
      <div className="grid-2" aria-live="polite">
        <div className="callout callout-warning" style={{ margin: 0, fontSize: '0.84rem' }}>
          <strong>Historical M7 Output (Ignored `estimand_kind`):</strong>
          <div className="mono" style={{ marginTop: '0.25rem', fontSize: '0.82rem' }}>
            β̂ = {m7Returns.toFixed(2)} {trueTarget !== null && Math.abs(m7Returns - trueTarget) > 0.01 ? `(SILENT ERROR: off by ${(m7Returns - trueTarget).toFixed(2)}!)` : req === 'longrun' ? '(SILENTLY SUBSTITUTED IMPACT OLS!)' : '(coincidentally matches)'}
          </div>
        </div>
        <div className="callout callout-validated" style={{ margin: 0, fontSize: '0.84rem' }}>
          <strong>M7.1 Repair C Output (Estimand-Bound):</strong>
          <div className="mono" style={{ marginTop: '0.25rem', fontSize: '0.82rem' }}>{m71Returns}</div>
        </div>
      </div>
    </div>
  );
}

function DemoD() {
  const [dropT3, setDropT3] = useState(true);
  const [dropT6, setDropT6] = useState(true);
  const allRows = [
    { t: 1, w: 1.2 },
    { t: 2, w: -0.8 },
    { t: 3, w: 1.5 },
    { t: 4, w: -0.4 },
    { t: 5, w: 0.9 },
    { t: 6, w: -1.3 },
    { t: 7, w: 0.6 },
  ];
  const observed = allRows.filter((r) => !(dropT3 && r.t === 3) && !(dropT6 && r.t === 6));
  const wByT = new Map(observed.map((r) => [r.t, r.w]));
  const nMismatched = observed.filter((r, i) => i > 0 && observed[i - 1].t !== r.t - 1).length;

  return (
    <div style={{ display: 'grid', gap: '0.85rem' }}>
      <p style={{ margin: 0, fontSize: '0.9rem', color: 'var(--ink-secondary)' }}>
        Toggle missing quarters below to see how pandas <code>.shift(1)</code> silently matches period <em>t</em> with the wrong past quarter, whereas exact period lookup yields <code>NaN</code> across gaps:
      </p>
      <div className="pill-row">
        <button type="button" className="choice-pill" aria-pressed={dropT3} onClick={() => setDropT3((v) => !v)}>
          {dropT3 ? 'Period t=3 MISSING' : 'Period t=3 Present'}
        </button>
        <button type="button" className="choice-pill" aria-pressed={dropT6} onClick={() => setDropT6((v) => !v)}>
          {dropT6 ? 'Period t=6 MISSING' : 'Period t=6 Present'}
        </button>
      </div>
      <div className="data-table-wrap">
        <table className="sci-table">
          <caption>Comparison of Row-Order `.shift(1)` vs. Period-Aware `t − 1` Lookup ({nMismatched} corrupted lag pair{nMismatched === 1 ? '' : 's'} in M7)</caption>
          <thead>
            <tr>
              <th scope="col">Observed Row</th>
              <th scope="col">Actual Period t</th>
              <th scope="col">Control W_t</th>
              <th scope="col">M7 `.shift(1)` (Row Above)</th>
              <th scope="col">M7.1 Period Lookup `W_(t−1)`</th>
            </tr>
          </thead>
          <tbody>
            {observed.map((row, idx) => {
              const prevRow = idx > 0 ? observed[idx - 1] : null;
              const wrongLag = prevRow !== null && prevRow.t !== row.t - 1;
              const exactLag = wByT.get(row.t - 1);
              return (
                <tr key={row.t}>
                  <td className="mono">row {idx}</td>
                  <td className="mono" style={{ fontWeight: 700 }}>t = {row.t}</td>
                  <td className="mono">{row.w.toFixed(1)}</td>
                  <td className="mono" style={{ color: wrongLag ? '#b91c1c' : 'inherit', fontWeight: wrongLag ? 700 : 400 }}>
                    {prevRow ? `${prevRow.w.toFixed(1)} (from t=${prevRow.t}${wrongLag ? ' ⚠ WRONG PERIOD!' : ''})` : 'NaN'}
                  </td>
                  <td className="mono" style={{ color: exactLag === undefined ? 'var(--ink-muted)' : 'var(--sci-validated)', fontWeight: 600 }}>
                    {exactLag !== undefined ? `${exactLag.toFixed(1)} (exact t=${row.t - 1})` : 'NaN (gap preserved)'}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function DemoE() {
  const [world, setWorld] = useState<'scale' | 'serial_omit' | 'ool'>('serial_omit');
  const data = {
    scale: {
      label: 'Pure Noise-Scale Mismatch (1.35× variance)',
      m7: 'INCORRECT_NOISE_VARIANCE_OR_SCALE (cause_resolved=True) — OK on pure scale.',
      m71: 'INCORRECT_NOISE_VARIANCE_OR_SCALE (cause_resolved=True, discriminating_nested_test_passed=True because fixed correlation matrix R matches without edge refitting).',
    },
    serial_omit: {
      label: 'Simultaneous AR(0.85) + Omitted Causal Path',
      m7: 'SERIAL_DEPENDENCE_DETECTED (cause_resolved=True, structural_inadequacy=False) — MASKED 50/50!',
      m71: 'nuisance_flags=[SERIAL_DEPENDENCE_DETECTED] AND structural_omission_flag=True → OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE (detected via AR(1) pre-whitened innovations!).',
    },
    ool: {
      label: 'Out-of-Library Truth (Omitted Latent Common Factor)',
      m7: 'INCORRECT_PARAMETER_VALUES (cause_resolved=True) in 37/40 worlds → caused 22.5% confident wrong posteriors!',
      m71: 'MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED (cause_resolved=False, free_dag_refit_improves_fit=True, competing_explanations=[INCORRECT_PARAMETER_VALUES, OMITTED_MECHANISM_OR_LATENT_FACTOR, OUT_OF_LIBRARY_EQUIVALENCE]).',
    },
  }[world];

  return (
    <div style={{ display: 'grid', gap: '0.85rem' }}>
      <p style={{ margin: 0, fontSize: '0.9rem', color: 'var(--ink-secondary)' }}>
        A model can fit poorly for very different reasons — and two problems can happen at once. Select a true data-generating world:
      </p>
      <div className="pill-row" role="group" aria-label="Select model inadequacy scenario">
        {(
          [
            ['serial_omit', 'AR(0.85) + Omitted Path'],
            ['ool', 'Out-of-Library Latent Factor'],
            ['scale', 'Pure 1.35× Noise Scale'],
          ] as const
        ).map(([k, lbl]) => (
          <button key={k} type="button" className="choice-pill" aria-pressed={world === k} onClick={() => setWorld(k)}>
            {lbl}
          </button>
        ))}
      </div>
      <div className="grid-2" aria-live="polite">
        <div className="callout callout-warning" style={{ margin: 0, fontSize: '0.84rem' }}>
          <strong>Historical M7 Diagnosis:</strong>
          <div style={{ marginTop: '0.25rem' }}>{data.m7}</div>
        </div>
        <div className="callout callout-validated" style={{ margin: 0, fontSize: '0.84rem' }}>
          <strong>M7.1 Repair E Diagnosis (Developer-Tested):</strong>
          <div style={{ marginTop: '0.25rem' }}>{data.m71}</div>
        </div>
      </div>
    </div>
  );
}

function DemoF() {
  const [m7Prob, setM7Prob] = useState(0.72);
  const [m71Prob, setM71Prob] = useState(0.72);
  const [log, setLog] = useState<string[]>([
    'Round 1 (Original sample, n=100): both engines update prior 50% → 72%.',
  ]);

  const feed = (kind: 'perm' | 'relabel' | 'jitter' | 'double' | 'fresh') => {
    const logit = (p: number) => Math.log(p / (1 - p));
    const sig = (x: number) => 1 / (1 + Math.exp(-x));
    const delta = 0.95; // same sample's log-LR
    if (kind === 'fresh') {
      const nextM7 = sig(logit(m7Prob) + delta);
      const nextM71 = sig(logit(m71Prob) + delta);
      setM7Prob(nextM7);
      setM71Prob(nextM71);
      setLog((prev) => [
        `Genuinely new independent sample: BOTH engines accept and update (M7: ${(nextM7 * 100).toFixed(1)}%, M7.1: ${(nextM71 * 100).toFixed(1)}%).`,
        ...prev.slice(0, 4),
      ]);
      return;
    }
    const labels: Record<string, [string, string]> = {
      perm: ['Same rows shuffled', 'Layer 1 order-invariant row-multiset hash BLOCKED duplicate (0.00 bits)'],
      relabel: ['Same data, new experiment_id', 'Layer 1 experiment-id-independent hash BLOCKED duplicate (0.00 bits)'],
      jitter: ['Same data + 0.001 jitter', 'Layer 2 nearest-neighbor sketch + sufficient-stat check BLOCKED near-duplicate (0.00 bits)'],
      double: ['Every row duplicated 2× in CSV', 'Layer 3 within-dataset deduplication removed repeated rows (0.00 shift)'],
    };
    const nextM7 = sig(logit(m7Prob) + delta);
    setM7Prob(nextM7);
    setLog((prev) => [
      `${labels[kind][0]}: M7 accepted as new data (spiked to ${(nextM7 * 100).toFixed(1)}%!), while M7.1 ${labels[kind][1]}.`,
      ...prev.slice(0, 4),
    ]);
  };

  const reset = () => {
    setM7Prob(0.72);
    setM71Prob(0.72);
    setLog(['Reset to Round 1 (Original sample, n=100): both engines at 72.0%.']);
  };

  return (
    <div style={{ display: 'grid', gap: '0.85rem' }}>
      <p style={{ margin: 0, fontSize: '0.9rem', color: 'var(--ink-secondary)' }}>
        Feed disguised copies of the <em>exact same dataset</em> — or a genuinely new sample — and watch how repeated evidence manufactures false certainty under row-order hashing:
      </p>
      <div className="pill-row">
        <button type="button" className="choice-pill" onClick={() => feed('perm')}>Shuffle Rows</button>
        <button type="button" className="choice-pill" onClick={() => feed('relabel')}>Rename Exp ID</button>
        <button type="button" className="choice-pill" onClick={() => feed('jitter')}>Add 0.001 Jitter</button>
        <button type="button" className="choice-pill" onClick={() => feed('double')}>Double Every Row</button>
        <button type="button" className="choice-pill" onClick={() => feed('fresh')}>Genuinely New Sample</button>
        <button type="button" className="btn btn-sm" onClick={reset}>Reset</button>
      </div>
      <div className="grid-2" aria-live="polite">
        <div className="card-subtle">
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem', marginBottom: 4 }}>
            <strong>Historical M7 Posterior Confidence</strong>
            <span className="mono" style={{ color: m7Prob > 0.9 ? '#b91c1c' : 'inherit', fontWeight: 700 }}>{(m7Prob * 100).toFixed(1)}%</span>
          </div>
          <div style={{ height: 10, background: '#e2e8f0', borderRadius: 99, overflow: 'hidden' }}>
            <div style={{ width: `${m7Prob * 100}%`, height: '100%', background: m7Prob > 0.9 ? '#dc2626' : '#f59e0b', transition: 'width 0.25s' }} />
          </div>
        </div>
        <div className="card-subtle">
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem', marginBottom: 4 }}>
            <strong>M7.1 Repair F Posterior Confidence</strong>
            <span className="mono" style={{ color: 'var(--sci-validated)', fontWeight: 700 }}>{(m71Prob * 100).toFixed(1)}%</span>
          </div>
          <div style={{ height: 10, background: '#e2e8f0', borderRadius: 99, overflow: 'hidden' }}>
            <div style={{ width: `${m71Prob * 100}%`, height: '100%', background: 'var(--sci-validated)', transition: 'width 0.25s' }} />
          </div>
        </div>
      </div>
      <ul style={{ margin: 0, paddingLeft: '1.2rem', fontSize: '0.82rem', color: 'var(--ink-secondary)', display: 'grid', gap: '0.25rem' }}>
        {log.map((line, i) => <li key={i}>{line}</li>)}
      </ul>
    </div>
  );
}

export function M71RepairGateLab() {
  const [activeTab, setActiveTab] = useState<FailureTabId>('A');
  const current = useMemo(() => TABS.find((t) => t.id === activeTab)!, [activeTab]);

  const handleKeyDown = (e: React.KeyboardEvent, idx: number) => {
    if (e.key === 'ArrowRight') {
      e.preventDefault();
      setActiveTab(TABS[(idx + 1) % TABS.length].id);
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault();
      setActiveTab(TABS[(idx - 1 + TABS.length) % TABS.length].id);
    }
  };

  return (
    <section className="card" style={{ borderTop: '4px solid var(--sci-assumption)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '0.75rem' }}>
        <div>
          <span className="mono" style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--sci-assumption)' }}>
            MILESTONE 7.1 BOUNDED REPAIR GATE — INTERACTIVE FAILURE LAB
          </span>
          <h2 style={{ marginTop: '0.2rem' }}>Try the Six Foundational Failures Claude Found in Milestone 7</h2>
        </div>
        <div className="pill-row">
          <StatusBadge kind="illustration" customLabel="Frontend Educational Demo (Not Scientific Validation)" />
          <StatusBadge kind="actual" customLabel="M7.1 Repairs: Developer-Tested, Pending Sealed Review" />
        </div>
      </div>

      <p style={{ color: 'var(--ink-secondary)', fontSize: '0.9rem', marginBottom: '1rem' }}>
        Claude&apos;s independent Milestone 7 review (<code>713ec72</code>) issued a verdict of <strong>REVISE</strong> after discovering six foundational defects (F1–F6). The interactive browser demonstrations below teach each failure in plain language and compare historical Milestone 7 behavior against the developer-tested Milestone 7.1 repairs (which still await Claude&apos;s fresh sealed validation before Milestone 8 can begin).
      </p>

      {/* Accessible Underline Tab Bar (modern-web-guidance) */}
      <div
        role="tablist"
        aria-label="Six Milestone 7 foundational failures and Milestone 7.1 repairs"
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: '0.35rem',
          borderBottom: '2px solid var(--border-subtle)',
          marginBottom: '1.1rem',
        }}
      >
        {TABS.map((tab, idx) => {
          const isSelected = tab.id === activeTab;
          return (
            <button
              key={tab.id}
              id={`m71-tab-${tab.id}`}
              type="button"
              role="tab"
              aria-selected={isSelected}
              aria-controls={`m71-panel-${tab.id}`}
              tabIndex={isSelected ? 0 : -1}
              onClick={() => setActiveTab(tab.id)}
              onKeyDown={(e) => handleKeyDown(e, idx)}
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.35rem',
                padding: '0.55rem 0.8rem',
                background: 'transparent',
                border: 'none',
                borderBottom: isSelected ? '3px solid var(--sci-observation)' : '3px solid transparent',
                marginBottom: '-2px',
                color: isSelected ? 'var(--sci-observation)' : 'var(--ink-secondary)',
                fontWeight: isSelected ? 700 : 500,
                fontSize: '0.84rem',
                cursor: 'pointer',
              }}
            >
              {tab.icon}
              <span>{tab.shortLabel}</span>
            </button>
          );
        })}
      </div>

      <div
        id={`m71-panel-${current.id}`}
        role="tabpanel"
        aria-labelledby={`m71-tab-${current.id}`}
        className="card-subtle"
        style={{ background: '#ffffff', padding: '1.2rem' }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.75rem' }}>
          <h3 style={{ margin: 0, fontSize: '1.15rem' }}>
            <Layers size={16} aria-hidden="true" style={{ verticalAlign: 'middle', marginRight: 6 }} />
            Repair {current.id}: {current.title}
          </h3>
          <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--ink-muted)' }}>
            Historical M7: {current.m7Defect}
          </span>
        </div>

        {activeTab === 'A' && <DemoA />}
        {activeTab === 'B' && <DemoB />}
        {activeTab === 'C' && <DemoC />}
        {activeTab === 'D' && <DemoD />}
        {activeTab === 'E' && <DemoE />}
        {activeTab === 'F' && <DemoF />}
      </div>
    </section>
  );
}
