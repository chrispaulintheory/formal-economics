import React, { useId, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  GitBranch,
  Layers,
  ShieldCheck,
  Sparkles,
  Wrench,
} from 'lucide-react';
import { DepthLevel, GlossaryTerm, LessonScaffold, StatusBadge } from '../components/EpistemicUI';

interface LessonProps {
  depth: DepthLevel;
  onSelectLesson: (id: number) => void;
  onOpenGlossary: (termId: string) => void;
}

type MutationOp = 'baseline' | 'addition' | 'substitution' | 'crossover';
type FaultKind = 'none' | 'stock_flow' | 'nominal_real' | 'frequency' | 'sfc_imbalance';

interface MutationSpec {
  id: MutationOp;
  label: string;
  formula: string;
  badgeText: string;
  plainSummary: string;
  economicStory: string;
  retainedBlocks: string[];
  changedBlocks: string[];
  donorBlocks: string[];
  wires: Array<{ from: string; to: string; label: string; unit: string; carrier: string }>;
  leanSnippet: string;
  obsEquivNote: string;
  boedWinner: string;
  boedScores: Array<{ exp: string; eig: number; risk: string; verdict: string }>;
}

const MUTATIONS: Record<MutationOp, MutationSpec> = {
  baseline: {
    id: 'baseline',
    label: 'Baseline Parent (M₀)',
    formula: 'g_Phillips ∘ f_Fiscal : FiscalFlow → Inflation',
    badgeText: 'Parent Model',
    plainSummary:
      'A simple two-mechanism chain: net government transfers raise real demand pressure, and a demand-slack Phillips curve maps demand pressure to quarterly inflation.',
    economicStory:
      'Every wire carries an explicit 7-part economic type (concept, dimensions, scale prefix, stock/flow carrier, nominal/real valuation, frequency, and institutional boundary).',
    retainedBlocks: ['M_FISCAL_DEMAND', 'M_DEMAND_SLACK_PHILLIPS'],
    changedBlocks: [],
    donorBlocks: [],
    wires: [
      { from: 'Fiscal Transfer', to: 'M_FISCAL_DEMAND', label: 'gov_spending', unit: 'B_USD/qtr', carrier: 'flow (nominal)' },
      { from: 'M_FISCAL_DEMAND', to: 'M_DEMAND_SLACK_PHILLIPS', label: 'demand_gap', unit: '1/qtr', carrier: 'rate (real)' },
      { from: 'M_DEMAND_SLACK_PHILLIPS', to: 'Headline CPI', label: 'inflation', unit: '1/qtr', carrier: 'rate (index)' },
    ],
    leanSnippet:
      'theorem chain_preserves_domain (p : EconParams) (x : FiscalInput) :\n' +
      '    0 < (map_demand_to_inflation p (map_fiscal_to_demand p x)).inflation_bp :=\n' +
      '  preserves_m1 p (map_fiscal_to_demand p x)  -- zero extra proof search!',
    obsEquivNote:
      'Baseline parent reference. Ready to be mutated via Addition, Substitution, or Crossover without altering retained parent laws.',
    boedWinner: 'Baseline only — apply a mutation tab to compare Parent vs. Child!',
    boedScores: [
      { exp: 'Aggregate (Fiscal, CPI) Quarters', eig: 0.0, risk: '0.0%', verdict: 'Single model (nothing to separate yet)' },
    ],
  },
  addition: {
    id: 'addition',
    label: 'Addition (M₁)',
    formula: 'm ∘ (f × g_MinskyDebt) ∘ Δ_A',
    badgeText: 'Adds Parallel Branch',
    plainSummary:
      'Introduces a parallel Minsky Private-Debt Service Drag mechanism alongside baseline demand, joined by an accounting-consistent assembly map.',
    economicStory:
      'Just as FormalGen added a parallel Maxwell ligament to a bone scaffold (Figure 3a), Addition copies the demand signal into a private-debt branch and sums net spending while updating the 3-sector Transaction-Flow Matrix (Government, Private Non-Bank, Commercial Banks).',
    retainedBlocks: ['M_FISCAL_DEMAND', 'M_DEMAND_SLACK_PHILLIPS'],
    changedBlocks: ['M_MINSKY_DEBT_DRAG', 'M_DEMAND_ASSEMBLY'],
    donorBlocks: [],
    wires: [
      { from: 'M_FISCAL_DEMAND', to: 'M_MINSKY_DEBT_DRAG', label: 'demand_gap (copy Δ)', unit: '1/qtr', carrier: 'rate (real)' },
      { from: 'M_MINSKY_DEBT_DRAG', to: 'M_DEMAND_ASSEMBLY', label: 'debt_drag', unit: '1/qtr', carrier: 'rate (real)' },
      { from: 'M_DEMAND_ASSEMBLY', to: 'M_DEMAND_SLACK_PHILLIPS', label: 'net_demand_gap', unit: '1/qtr', carrier: 'rate (real)' },
    ],
    leanSnippet:
      'theorem sfc_col_commercial_banks : (0 : Int) + 2000 + (-2000) = 0 := by decide\n' +
      'theorem parent_recovery (γ_debt = 0) : net_demand_gap = demand_gap := by rfl',
    obsEquivNote:
      'On aggregate CPI alone, higher debt drag can mimic a flatter Phillips slope κ. Separating them requires household debt-service ratio (DSR) & credit-flow data.',
    boedWinner: 'Household Debt-Service Ratio & Bank Loan Flow Panel',
    boedScores: [
      { exp: 'More Aggregate (Fiscal, CPI) Quarters', eig: 0.08, risk: '0.0%', verdict: 'Weakly informative (slope confounds drag)' },
      { exp: 'Household Debt-Service & Credit Panel', eig: 0.91, risk: '1.8%', verdict: 'Recommended (directly isolates γ_debt)' },
      { exp: 'Fragile Macro Credit IV (p_holds = 0.45)', eig: 0.24, risk: '19.4%', verdict: 'Penalized for fragile exclusion assumption' },
    ],
  },
  substitution: {
    id: 'substitution',
    label: 'Substitution (M₂)',
    formula: 'C[f_Phillips] ↦ C[f_WagePriceConflict]',
    badgeText: 'Replaces Pricing Block',
    plainSummary:
      'Replaces the competitive Demand-Slack Phillips curve with a Wage–Price Conflict pricing mechanism at the exact same input/output boundary.',
    economicStory:
      'FormalGen requires every substitution to match the typed boundary (demand_gap → inflation) AND explicitly list every changed parameter and domain bound in a machine-checked diff receipt.',
    retainedBlocks: ['M_FISCAL_DEMAND'],
    changedBlocks: ['M_WAGE_PRICE_CONFLICT'],
    donorBlocks: [],
    wires: [
      { from: 'Fiscal Transfer', to: 'M_FISCAL_DEMAND', label: 'gov_spending', unit: 'B_USD/qtr', carrier: 'flow (nominal)' },
      { from: 'M_FISCAL_DEMAND', to: 'M_WAGE_PRICE_CONFLICT', label: 'demand_gap', unit: '1/qtr', carrier: 'rate (real)' },
      { from: 'M_WAGE_PRICE_CONFLICT', to: 'Headline CPI', label: 'inflation', unit: '1/qtr', carrier: 'rate (index)' },
    ],
    leanSnippet:
      '-- Boundary preserved: DemandState → InflationOutput (same 7-tuple port types)\n' +
      '-- Explicit diff receipt: new_params = [target_gap, theta_f, theta_w]',
    obsEquivNote:
      'In our developer-supplied hypothetical parameterization (NOT an empirical finding), M₀ and M₂ produce identical aggregate (Fiscal, CPI) moments — so under these supplied models, collecting more aggregate CPI quarters gives 0.00 bits of information.',
    boedWinner: 'Sectoral Wage-Share & Firm-Markup Panel (hypothetical model implication: 1.00 bit)',
    boedScores: [
      { exp: 'Sectoral Wage-Share & Firm-Markup Panel', eig: 1.0, risk: '0.0%', verdict: 'Implied by supplied hypothetical models (T7 only — NOT empirical confirmation)' },
      { exp: 'More Aggregate (Fiscal, CPI) Quarters', eig: 0.0, risk: '0.0%', verdict: 'Observationally equivalent under supplied parameterization (0.00 bits)' },
      { exp: 'Fragile Fiscal IV (p_holds = 0.45)', eig: 0.0, risk: '5.2%', verdict: 'Penalized for fragile exclusion assumption' },
    ],
  },
  crossover: {
    id: 'crossover',
    label: 'Crossover (M₃)',
    formula: 'C[f] ↦ C[b_exit ∘ lift(d_CreditSpread) ∘ a_entry]',
    badgeText: 'Transfers Donor Subdiagram',
    plainSummary:
      'Transfers a Credit-Spread Amplification subdiagram from a separate Financial Instability donor model into the inflation model via explicit entry and exit adapters.',
    economicStory:
      'Adapted directly from FormalGen’s discovery.py product-lift rule: the donor credit-spread law stays byte-immutable while recipient context (demand_gap) rides alongside untouched as an identity wire.',
    retainedBlocks: ['M_FISCAL_DEMAND'],
    changedBlocks: ['A_GAP_TO_LEVERAGE', 'B_SPREAD_TO_INFLATION'],
    donorBlocks: ['D_CREDIT_SPREAD_AMPLIFIER (Product-Lifted)'],
    wires: [
      { from: 'M_FISCAL_DEMAND', to: 'A_GAP_TO_LEVERAGE', label: 'demand_gap', unit: '1/qtr', carrier: 'rate (real)' },
      { from: 'A_GAP_TO_LEVERAGE', to: 'D_CREDIT_SPREAD_AMPLIFIER', label: 'leverage_ratio + ctx_gap', unit: 'ratio', carrier: 'ratio (dimensionless)' },
      { from: 'D_CREDIT_SPREAD_AMPLIFIER', to: 'B_SPREAD_TO_INFLATION', label: 'credit_spread + ctx_gap', unit: '1/qtr', carrier: 'rate (nominal)' },
    ],
    leanSnippet:
      '-- Product lift preserves donor law unchanged: eqs[ctx_gap] := ctx_gap\n' +
      '-- Z3 QF_LRA joint check: leverage ∈ [0, 5] ∧ credit_spread ∈ [0, 2] → SAT',
    obsEquivNote:
      'In calm credit periods, spreads barely move so M₃ mimics M₀. Discrimination requires high-frequency corporate bond spreads during financial-stress episodes.',
    boedWinner: 'Corporate Credit-Spread & Balance-Sheet Leverage Panel',
    boedScores: [
      { exp: 'Corporate Credit-Spread & Leverage Panel', eig: 0.94, risk: '1.2%', verdict: 'Recommended (tests donor credit channel)' },
      { exp: 'More Aggregate (Fiscal, CPI) Quarters', eig: 0.11, risk: '0.0%', verdict: 'Low power during low-volatility regimes' },
      { exp: 'Unvalidated Cross-Country Correlation', eig: 0.18, risk: '22.0%', verdict: 'High confounding risk across regimes' },
    ],
  },
};

const FAULTS: Record<
  FaultKind,
  { label: string; gate: string; message: string; caughtBy: string }
> = {
  none: {
    label: 'No Fault (Valid)',
    gate: 'PASS',
    message: 'All 7-tuple port types, Z3 joint domain bounds, and quadruple-entry stock-flow sums pass cleanly.',
    caughtBy: 'Passes Stage 1–2 formal checks → advances to Stage 3–4 causal identification & BOED.',
  },
  stock_flow: {
    label: 'Mix Stock & Flow',
    gate: 'REJECTED (Stage 1)',
    message: 'Wired Debt Stock (B_USD, carrier=stock) directly into Demand Flow port (1/quarter, carrier=rate).',
    caughtBy: 'Caught immediately by 7-tuple EconPort typing (dimension_mismatch + carrier_mismatch) BEFORE proof search!',
  },
  nominal_real: {
    label: 'Nominal as Real',
    gate: 'REJECTED (Stage 1)',
    message: 'Passed Nominal Income (valuation=nominal) into Real Output Gap port (valuation=real) without a Deflate(P) map.',
    caughtBy: 'Caught immediately by EconPort valuation check (valuation_mismatch) — prevents money-illusion errors.',
  },
  frequency: {
    label: 'Annual → Quarterly',
    gate: 'REJECTED (Stage 1)',
    message: 'Connected Annualized Rate (1/year, scale=1/4, freq=annual) directly into Quarterly Equation (1/quarter, scale=1).',
    caughtBy: 'Caught by prefix-aware Economic Dimensional Algebra (scale_prefix_mismatch + frequency_mismatch) — improves on FormalGen’s prefix-blind units.json!',
  },
  sfc_imbalance: {
    label: 'Break Accounting',
    gate: 'REJECTED (Stage 2)',
    message: 'Government pays −$100B while Private sector receives +$120B (+$20B created with no counterparty liability).',
    caughtBy: 'Caught by Quadruple-Entry Transaction-Flow Matrix & Lean sfc_row theorem (sum = 20 ≠ 0)!',
  },
};

const SCALING_POINTS = [
  { mechs: 8, singleLaws: 58, chains2: 175, chainsTotal: 420 },
  { mechs: 16, singleLaws: 118, chains2: 980, chainsTotal: 5400 },
  { mechs: 24, singleLaws: 176, chains2: 2540, chainsTotal: 22800 },
  { mechs: 32, singleLaws: 234, chains2: 4766, chainsTotal: 59653 },
];

function FormalGenMutationLab() {
  const [op, setOp] = useState<MutationOp>('substitution');
  const [fault, setFault] = useState<FaultKind>('none');
  const [registryStep, setRegistryStep] = useState<number>(3); // index 0..3 -> 8, 16, 24, 32
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const baseId = useId();

  const ops: MutationOp[] = ['baseline', 'addition', 'substitution', 'crossover'];
  const current = MUTATIONS[op];
  const faultInfo = FAULTS[fault];
  const formalPassed = fault === 'none';
  const scalePoint = SCALING_POINTS[registryStep];

  const handleTabKeyDown = (e: React.KeyboardEvent<HTMLButtonElement>, idx: number) => {
    let nextIdx: number | null = null;
    if (e.key === 'ArrowRight') nextIdx = (idx + 1) % ops.length;
    else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + ops.length) % ops.length;
    else if (e.key === 'Home') nextIdx = 0;
    else if (e.key === 'End') nextIdx = ops.length - 1;
    if (nextIdx !== null) {
      e.preventDefault();
      setOp(ops[nextIdx]);
      tabRefs.current[nextIdx]?.focus();
    }
  };

  const statusAnnouncement = useMemo(() => {
    if (!formalPassed) {
      return `${current.label}: ${faultInfo.gate} — ${faultInfo.caughtBy}`;
    }
    return `${current.label}: Formal T1 to T3 checks passed. Recommended discriminating evidence: ${current.boedWinner}`;
  }, [current.label, current.boedWinner, formalPassed, faultInfo.gate, faultInfo.caughtBy]);

  return (
    <div style={{ display: 'grid', gap: '1.25rem' }}>
      {/* Part A: Interactive Mutation Operators & Verification Gate */}
      <div className="lab-panel">
        <div className="lab-header">
          <div>
            <h3 style={{ marginBottom: '0.25rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <GitBranch size={18} aria-hidden="true" /> Interactive Economic Mutation &amp; Verification Lab
            </h3>
            <p style={{ fontSize: '0.86rem', color: 'var(--ink-secondary)', margin: 0 }}>
              Select a FormalGen mutation operator below, optionally inject an economic category error, and watch how <strong>Typed Interfaces → Lean 4 Certification → Milestone 7 Experiment Design (BOED)</strong> work together.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
            <StatusBadge kind="illustration" customLabel="Frontend Educational Illustration" />
            <StatusBadge kind="future" customLabel="Full M9 Automation: Proposed" />
          </div>
        </div>

        <div className="callout callout-assumption" style={{ marginBottom: '0.9rem', fontSize: '0.84rem' }}>
          <strong>Important Epistemic Notice (Read First):</strong> This interactive lab is a <strong>frontend educational illustration</strong> using simplified, developer-supplied hypothetical models — NOT a live empirical discovery. Any recommended data source (such as sectoral wage-share and markup panels) follows strictly from the supplied hypothetical parameterizations, NOT from an independently established empirical finding. Furthermore, Claude&apos;s independent Milestone 7 review (verdict: <strong>REVISE</strong>, 6 foundational failures) shows we cannot yet trust every scientific conclusion emitted by the current M7 engine until the <strong>Milestone 7.1 Bounded Repair Gate</strong> passes independent validation.
        </div>

        {/* Accessible ARIA Tablist (Modern Web Guidance: aria-selected, arrow-key roving focus, non-color border indicator) */}
        <div
          role="tablist"
          aria-label="Economic mutation operators"
          className="fg-tablist"
          {...({ focusgroup: 'tablist nomemory' } as Record<string, string>)}
        >
          {ops.map((key, idx) => {
            const selected = op === key;
            return (
              <button
                key={key}
                ref={(el) => {
                  tabRefs.current[idx] = el;
                }}
                id={`${baseId}-tab-${key}`}
                type="button"
                role="tab"
                aria-selected={selected}
                tabIndex={selected ? 0 : -1}
                className="fg-tab"
                onClick={() => setOp(key)}
                onKeyDown={(e) => handleTabKeyDown(e, idx)}
                {...(selected ? ({ focusgroupstart: '' } as Record<string, string>) : {})}
              >
                {MUTATIONS[key].label}
              </button>
            );
          })}
        </div>

        {/* Fault-injection control row */}
        <div style={{ marginTop: '0.9rem', marginBottom: '0.95rem' }}>
          <div className="mono" style={{ fontSize: '0.73rem', fontWeight: 700, color: 'var(--ink-muted)', marginBottom: '0.4rem' }}>
            OPTIONAL ADVERSARIAL TEST — TRY INJECTING AN ECONOMIC ERROR:
          </div>
          <div className="pill-row" role="group" aria-label="Inject an economic composition fault">
            {(Object.keys(FAULTS) as FaultKind[]).map((fk) => (
              <button
                key={fk}
                type="button"
                className="choice-pill"
                aria-pressed={fault === fk}
                onClick={() => setFault(fk)}
              >
                {FAULTS[fk].label}
              </button>
            ))}
          </div>
        </div>

        {/* Live accessible announcement */}
        <div className="visually-hidden" role="status" aria-live="polite" aria-atomic="true">
          {statusAnnouncement}
        </div>

        {/* Tabpanel (inner wrapper styled per Modern Web Guidance) */}
        <div
          role="tabpanel"
          aria-labelledby={`${baseId}-tab-${op}`}
          tabIndex={0}
        >
          <div style={{ display: 'grid', gap: '1rem' }}>
            {/* Top summary & categorical formula */}
            <div className="card-subtle" style={{ background: '#fbfaf7' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.4rem' }}>
                <span className="mono" style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--sci-math)' }}>
                  {current.formula}
                </span>
                <span className="status-badge badge-actual">{current.badgeText}</span>
              </div>
              <p style={{ margin: '0 0 0.45rem', fontSize: '0.92rem' }}>{current.plainSummary}</p>
              <p style={{ margin: 0, fontSize: '0.85rem', color: 'var(--ink-secondary)' }}>{current.economicStory}</p>
            </div>

            {/* Compositional String Diagram (SVG) */}
            <figure style={{ margin: 0, background: '#ffffff', border: '1px solid var(--border-subtle)', borderRadius: 12, padding: '0.85rem' }}>
              <div className="mono" style={{ fontSize: '0.73rem', fontWeight: 700, color: 'var(--ink-muted)', marginBottom: '0.45rem' }}>
                COMPOSITIONAL STRING DIAGRAM (GREEN = RETAINED PARENT · GOLD = ADDED/MODIFIED · PURPLE = DONOR TRANSFER)
              </div>
              <svg
                role="img"
                aria-label={`Compositional diagram for ${current.label}, showing typed wires between economic mechanism blocks`}
                viewBox="0 0 820 190"
                style={{ width: '100%', height: 'auto', display: 'block' }}
              >
                <title>{current.label} — Typed Economic String Diagram</title>
                <defs>
                  <marker id="fg-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                    <path d="M 0 1 L 10 5 L 0 9 z" fill={formalPassed ? '#475569' : '#b91c1c'} />
                  </marker>
                </defs>

                {/* Input Node */}
                <rect x="14" y="64" width="118" height="58" rx="10" fill="#eff6ff" stroke="#3b82f6" strokeWidth="1.8" />
                <text x="73" y="89" textAnchor="middle" fontSize="11.5" fontWeight="700" fill="#1e3a8a">Fiscal Transfer</text>
                <text x="73" y="106" textAnchor="middle" fontSize="9.5" fill="#1d4ed8" fontFamily="JetBrains Mono, monospace">B_USD/qtr · flow</text>

                {/* Wire 1 */}
                <line x1="132" y1="93" x2="178" y2="93" stroke={formalPassed ? '#475569' : '#b91c1c'} strokeWidth="2.2" markerEnd="url(#fg-arrow)" />

                {/* Retained M_FISCAL_DEMAND */}
                <rect x="180" y="56" width="154" height="74" rx="10" fill="#d1fae5" stroke="#047857" strokeWidth="2" />
                <text x="257" y="84" textAnchor="middle" fontSize="11" fontWeight="700" fill="#065f46">M_FISCAL_DEMAND</text>
                <text x="257" y="101" textAnchor="middle" fontSize="9.5" fill="#047857">Retained Parent (T6)</text>
                <text x="257" y="116" textAnchor="middle" fontSize="9" fill="#065f46" fontFamily="JetBrains Mono, monospace">out: 1/qtr · real rate</text>

                {/* Wire 2 (Fault site!) */}
                <line
                  x1="334"
                  y1="93"
                  x2="412"
                  y2="93"
                  stroke={formalPassed ? '#475569' : '#dc2626'}
                  strokeWidth={formalPassed ? '2.2' : '3.2'}
                  strokeDasharray={formalPassed ? undefined : '5 4'}
                  markerEnd="url(#fg-arrow)"
                />
                <text
                  x="373"
                  y="79"
                  textAnchor="middle"
                  fontSize="9.5"
                  fontWeight="700"
                  fill={formalPassed ? '#334155' : '#b91c1c'}
                  fontFamily="JetBrains Mono, monospace"
                >
                  {formalPassed ? 'demand_gap' : 'TYPE / SFC ERR'}
                </text>
                {!formalPassed && (
                  <circle cx="373" cy="93" r="8" fill="#fee2e2" stroke="#dc2626" strokeWidth="2" />
                )}

                {/* Middle / Mutated Region */}
                {op === 'baseline' && (
                  <>
                    <rect x="416" y="56" width="212" height="74" rx="10" fill="#d1fae5" stroke="#047857" strokeWidth="2" />
                    <text x="522" y="84" textAnchor="middle" fontSize="11" fontWeight="700" fill="#065f46">M_DEMAND_SLACK_PHILLIPS</text>
                    <text x="522" y="101" textAnchor="middle" fontSize="9.5" fill="#047857">Retained Parent (T6)</text>
                    <text x="522" y="116" textAnchor="middle" fontSize="9" fill="#065f46" fontFamily="JetBrains Mono, monospace">π = κ · demand_gap</text>
                    <line x1="628" y1="93" x2="676" y2="93" stroke="#475569" strokeWidth="2.2" markerEnd="url(#fg-arrow)" />
                  </>
                )}

                {op === 'addition' && (
                  <>
                    <rect x="416" y="16" width="150" height="58" rx="9" fill="#fef3c7" stroke="#d97706" strokeWidth="2" />
                    <text x="491" y="40" textAnchor="middle" fontSize="10.5" fontWeight="700" fill="#92400e">M_MINSKY_DEBT_DRAG</text>
                    <text x="491" y="57" textAnchor="middle" fontSize="9" fill="#b45309">Added Parallel Branch</text>

                    <rect x="416" y="110" width="150" height="58" rx="9" fill="#d1fae5" stroke="#047857" strokeWidth="2" />
                    <text x="491" y="135" textAnchor="middle" fontSize="10" fontWeight="700" fill="#065f46">M_PHILLIPS (Retained)</text>
                    <text x="491" y="152" textAnchor="middle" fontSize="9" fill="#047857">Receives Assembled Gap</text>

                    <rect x="582" y="56" width="82" height="74" rx="9" fill="#fef3c7" stroke="#d97706" strokeWidth="2" />
                    <text x="623" y="87" textAnchor="middle" fontSize="10" fontWeight="700" fill="#92400e">Assembly</text>
                    <text x="623" y="103" textAnchor="middle" fontSize="9" fill="#b45309" fontFamily="JetBrains Mono, monospace">m (T1)</text>
                    <line x1="566" y1="45" x2="580" y2="78" stroke="#d97706" strokeWidth="1.8" />
                    <line x1="566" y1="139" x2="580" y2="108" stroke="#047857" strokeWidth="1.8" />
                    <line x1="664" y1="93" x2="678" y2="93" stroke="#475569" strokeWidth="2.2" markerEnd="url(#fg-arrow)" />
                  </>
                )}

                {op === 'substitution' && (
                  <>
                    <rect x="416" y="56" width="212" height="74" rx="10" fill="#fef3c7" stroke="#d97706" strokeWidth="2.2" />
                    <text x="522" y="84" textAnchor="middle" fontSize="11" fontWeight="700" fill="#92400e">M_WAGE_PRICE_CONFLICT</text>
                    <text x="522" y="101" textAnchor="middle" fontSize="9.5" fill="#b45309">Substituted Pricing Law (T6)</text>
                    <text x="522" y="116" textAnchor="middle" fontSize="9" fill="#92400e" fontFamily="JetBrains Mono, monospace">π = θ_w·gap + θ_f·(ω_w−ω_f)</text>
                    <line x1="628" y1="93" x2="676" y2="93" stroke="#475569" strokeWidth="2.2" markerEnd="url(#fg-arrow)" />
                  </>
                )}

                {op === 'crossover' && (
                  <>
                    <rect x="414" y="56" width="66" height="74" rx="8" fill="#fef3c7" stroke="#d97706" strokeWidth="1.8" />
                    <text x="447" y="88" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#92400e">Entry</text>
                    <text x="447" y="103" textAnchor="middle" fontSize="8.5" fill="#b45309" fontFamily="JetBrains Mono, monospace">a_entry</text>

                    <rect x="490" y="48" width="106" height="90" rx="9" fill="#ede9fe" stroke="#6d28d9" strokeWidth="2.2" />
                    <text x="543" y="79" textAnchor="middle" fontSize="10" fontWeight="700" fill="#4c1d95">D_CREDIT_SPREAD</text>
                    <text x="543" y="96" textAnchor="middle" fontSize="9" fill="#5b21b6">Donor Subdiagram</text>
                    <text x="543" y="113" textAnchor="middle" fontSize="8.5" fill="#6d28d9" fontFamily="JetBrains Mono, monospace">+ ctx_gap lift</text>

                    <rect x="606" y="56" width="62" height="74" rx="8" fill="#fef3c7" stroke="#d97706" strokeWidth="1.8" />
                    <text x="637" y="88" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#92400e">Exit</text>
                    <text x="637" y="103" textAnchor="middle" fontSize="8.5" fill="#b45309" fontFamily="JetBrains Mono, monospace">b_exit</text>

                    <line x1="480" y1="93" x2="488" y2="93" stroke="#475569" strokeWidth="1.8" />
                    <line x1="596" y1="93" x2="604" y2="93" stroke="#475569" strokeWidth="1.8" />
                    <line x1="668" y1="93" x2="678" y2="93" stroke="#475569" strokeWidth="2.2" markerEnd="url(#fg-arrow)" />
                  </>
                )}

                {/* Output Node */}
                <rect x="682" y="64" width="124" height="58" rx="10" fill="#eff6ff" stroke="#3b82f6" strokeWidth="1.8" />
                <text x="744" y="89" textAnchor="middle" fontSize="11.5" fontWeight="700" fill="#1e3a8a">Headline CPI</text>
                <text x="744" y="106" textAnchor="middle" fontSize="9.5" fill="#1d4ed8" fontFamily="JetBrains Mono, monospace">1/qtr · index rate</text>
              </svg>
              <figcaption style={{ fontSize: '0.8rem', color: 'var(--ink-muted)', marginTop: '0.4rem' }}>
                Wires specify canonical economic concept, dimensional vector, scale prefix, stock/flow carrier, nominal/real valuation, and frequency — blocking category errors before any simulation runs.
              </figcaption>
            </figure>

            {/* 3-Stage Gate Results Grid */}
            <div className="grid-3">
              {/* Gate 1: Typed + Z3 + SFC */}
              <div
                className="card-subtle"
                style={{
                  background: formalPassed ? '#f0fdf7' : '#fef2f2',
                  borderColor: formalPassed ? 'var(--sci-validated-border)' : 'var(--sci-uncertain-border)',
                  borderWidth: 2,
                }}
              >
                <div className="mono" style={{ fontSize: '0.72rem', fontWeight: 700, color: formalPassed ? 'var(--sci-validated)' : 'var(--sci-uncertain)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                  {formalPassed ? <CheckCircle2 size={14} aria-hidden="true" /> : <AlertTriangle size={14} aria-hidden="true" />}
                  GATE 1: TYPED PORTS, Z3 &amp; SFC
                </div>
                <div className="mono" style={{ fontSize: '0.86rem', fontWeight: 700, marginTop: '0.35rem' }}>
                  {faultInfo.gate}
                </div>
                <p style={{ fontSize: '0.82rem', color: 'var(--ink-secondary)', margin: '0.35rem 0 0' }}>
                  {faultInfo.message}
                </p>
                <p style={{ fontSize: '0.8rem', fontWeight: 600, color: formalPassed ? 'var(--sci-validated)' : 'var(--sci-uncertain)', margin: '0.45rem 0 0' }}>
                  {faultInfo.caughtBy}
                </p>
              </div>

              {/* Gate 2: Lean 4 Certificate & Proof Reuse */}
              <div className="card-subtle" style={{ borderColor: 'var(--sci-math-border)', background: '#faf8ff' }}>
                <div className="mono" style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--sci-math)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                  <ShieldCheck size={14} aria-hidden="true" />
                  GATE 2: LEAN 4.36 CERTIFICATE (T1–T3)
                </div>
                {formalPassed ? (
                  <>
                    <pre
                      className="mono"
                      style={{
                        fontSize: '0.72rem',
                        background: '#161922',
                        color: '#e5e7eb',
                        padding: '0.55rem 0.65rem',
                        borderRadius: 8,
                        overflowX: 'auto',
                        margin: '0.45rem 0',
                        lineHeight: 1.45,
                      }}
                    >
                      {current.leanSnippet}
                    </pre>
                    <p style={{ fontSize: '0.79rem', color: 'var(--ink-secondary)', margin: 0 }}>
                      <strong>Warrant ceiling:</strong> <code>FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES</code>. Never proves economic truth!
                    </p>
                  </>
                ) : (
                  <p style={{ fontSize: '0.82rem', color: 'var(--sci-uncertain)', margin: '0.5rem 0 0' }}>
                    <strong>Skipped (pruned early):</strong> Because Gate 1 rejected the broken wiring, no expensive Lean proof search or empirical estimation is wasted.
                  </p>
                )}
              </div>

              {/* Gate 3: Empirical Identification & M7 BOED */}
              <div className="card-subtle" style={{ borderColor: 'var(--sci-observation-border)', background: '#f8fbff' }}>
                <div className="mono" style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--sci-observation)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                  <Wrench size={14} aria-hidden="true" />
                  GATE 3: M7 BOED DISCRIMINATOR (T7)
                </div>
                {formalPassed ? (
                  <>
                    <p style={{ fontSize: '0.81rem', color: 'var(--ink-secondary)', margin: '0.4rem 0' }}>
                      {current.obsEquivNote}
                    </p>
                    <div style={{ display: 'grid', gap: '0.35rem' }}>
                      {current.boedScores.map((row) => (
                        <div
                          key={row.exp}
                          style={{
                            fontSize: '0.77rem',
                            padding: '0.35rem 0.5rem',
                            borderRadius: 6,
                            background: '#ffffff',
                            border: '1px solid var(--border-subtle)',
                          }}
                        >
                          <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.4rem', fontWeight: 700 }}>
                            <span>{row.exp}</span>
                            <span className="mono" style={{ color: row.eig >= 0.8 ? 'var(--sci-validated)' : 'var(--ink-muted)' }}>
                              {row.eig.toFixed(2)} bits
                            </span>
                          </div>
                          <div style={{ color: 'var(--ink-muted)' }}>
                            Error risk: {row.risk} · {row.verdict}
                          </div>
                        </div>
                      ))}
                    </div>
                  </>
                ) : (
                  <p style={{ fontSize: '0.82rem', color: 'var(--ink-muted)', margin: '0.5rem 0 0' }}>
                    Fix the injected fault above to see how Milestone 7&apos;s Experiment-Design Engine identifies what empirical data would distinguish this mutation from the parent.
                  </p>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Part B: FormalGen Scaling & Search-Space Reduction Explorer */}
      <div className="lab-panel">
        <div className="lab-header">
          <div>
            <h3 style={{ marginBottom: '0.25rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
              <Layers size={18} aria-hidden="true" /> Why Compositional Infrastructure Compounds (FormalGen Fig. 5)
            </h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
              Move the registry slider to see FormalGen&apos;s published proof-reuse scaling (Marom &amp; Buehler 2026, Fig. 5d–e) — and remember the critical epistemic warning below.
            </p>
          </div>
          <StatusBadge kind="empirical" customLabel="Reported FormalGen Results (arXiv:2611.41809)" />
        </div>

        <div className="grid-2">
          <div className="card-subtle">
            <div className="control-label-row">
              <label htmlFor="fg-registry-slider" className="control-label">
                Verified Mechanisms in Registry
              </label>
              <span className="control-value">{scalePoint.mechs} mechanisms</span>
            </div>
            <input
              id="fg-registry-slider"
              type="range"
              min={0}
              max={SCALING_POINTS.length - 1}
              step={1}
              value={registryStep}
              onChange={(e) => setRegistryStep(parseInt(e.target.value, 10))}
            />

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.6rem', marginTop: '0.75rem' }}>
              <div style={{ background: '#ffffff', border: '1px solid var(--border-subtle)', borderRadius: 8, padding: '0.6rem' }}>
                <div className="mono" style={{ fontSize: '0.7rem', color: 'var(--ink-muted)' }}>INDIVIDUAL LAW PROOFS</div>
                <div className="mono" style={{ fontSize: '1.35rem', fontWeight: 700, color: 'var(--sci-observation)' }}>
                  {scalePoint.singleLaws.toLocaleString()}
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--ink-secondary)' }}>~4× growth (8 → 32)</div>
              </div>
              <div style={{ background: '#ffffff', border: '1px solid var(--sci-math-border)', borderRadius: 8, padding: '0.6rem' }}>
                <div className="mono" style={{ fontSize: '0.7rem', color: 'var(--sci-math)' }}>CERTIFIED 2-MECHANISM CHAINS</div>
                <div className="mono" style={{ fontSize: '1.35rem', fontWeight: 700, color: 'var(--sci-math)' }}>
                  {scalePoint.chains2.toLocaleString()}
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--ink-secondary)' }}>~27× growth (zero extra proof search!)</div>
              </div>
            </div>
            <p style={{ fontSize: '0.8rem', color: 'var(--ink-secondary)', margin: '0.65rem 0 0' }}>
              At 32 mechanisms, FormalGen mechanically assembled <strong>59,653 certified chains</strong> (2–4 mechanisms). <em>Crucial caveat:</em> these are mathematical domain-preservation guarantees, NOT confirmed discoveries about reality.
            </p>
          </div>

          <div className="card-subtle">
            <div className="mono" style={{ fontSize: '0.73rem', fontWeight: 700, color: 'var(--ink-muted)', marginBottom: '0.5rem' }}>
              CANDIDATES EXAMINED TO FIND 100 VERIFIED CONNECTIONS (LOWER IS BETTER)
            </div>
            <div style={{ display: 'grid', gap: '0.55rem' }}>
              {[
                { label: 'Ordinary Knowledge Graph', count: 15166, pct: 100, color: '#94a3b8' },
                { label: 'Type-Compatible Graph', count: 3148, pct: 20.8, color: '#3b82f6' },
                { label: 'FormalGen Compositional Graph (Z3)', count: 455, pct: 3.0, color: '#047857' },
              ].map((bar) => (
                <div key={bar.label}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.82rem', marginBottom: '0.2rem' }}>
                    <span>{bar.label}</span>
                    <strong className="mono">{bar.count.toLocaleString()}</strong>
                  </div>
                  <div style={{ height: 10, borderRadius: 99, background: 'var(--bg-inset)', overflow: 'hidden' }}>
                    <div style={{ width: `${Math.max(bar.pct, 3)}%`, height: '100%', background: bar.color, borderRadius: 99 }} />
                  </div>
                </div>
              ))}
            </div>
            <p style={{ fontSize: '0.8rem', color: 'var(--sci-validated)', fontWeight: 600, margin: '0.65rem 0 0' }}>
              97% fewer candidates examined — by checking typed interfaces &amp; joint domain bounds before running heavy verification.
            </p>
          </div>
        </div>
      </div>

      {/* Part C: Existing Capabilities vs. Proposed Future Research Table */}
      <div className="card" style={{ padding: '1.15rem 1.25rem' }}>
        <h3 style={{ marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
          <Sparkles size={18} aria-hidden="true" /> Honest Accounting: What Exists Today vs. Future Research
        </h3>
        <div style={{ overflowX: 'auto' }}>
          <table className="fg-table">
            <caption>
              Clear boundary between implemented Formal Economics capabilities (Milestones 1–7 + PoC) and proposed future Milestones 9–10 work
            </caption>
            <thead>
              <tr>
                <th scope="col">Capability</th>
                <th scope="col">FormalGen (Materials Physics)</th>
                <th scope="col">Formal Economics Today (M1–M7 + PoC)</th>
                <th scope="col">Status</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">Formal Lean 4 Verification</th>
                <td>Automated Lean 4.12 + Mathlib (246 theorems in stem design)</td>
                <td>Hand-authored Lean 4.36 (35+ theorems, zero Mathlib) + Mathlib-free PoC emitter</td>
                <td><StatusBadge kind="actual" customLabel="Core Built (M1–M3)" /></td>
              </tr>
              <tr>
                <th scope="row">Causal Identification &amp; Scientific Warrants</th>
                <td>Not needed (FEA continuum oracle)</td>
                <td>7-layer ID, T1–T8 Warrants, AR sets, 5-stage inadequacy — <strong>Claude M7 Review: REVISE (6 foundational failures; Milestone 7.1 repair gate active)</strong></td>
                <td><StatusBadge kind="historical" customLabel="Under M7.1 Repair" /></td>
              </tr>
              <tr>
                <th scope="row">Assumption-Aware Experiment Design (BOED)</th>
                <td>Pre-registered FEA meshes</td>
                <td>Unbiased assumption-robust EIG &amp; error-risk ranking (live M7 bridge proven in PoC)</td>
                <td><StatusBadge kind="actual" customLabel="Built (M7)" /></td>
              </tr>
              <tr>
                <th scope="row">Large Economic Registry &amp; Auto-Mutation Discovery</th>
                <td>32 mechanisms, 59,653 certified chains</td>
                <td>3-mutation prototype PoC only; full 13-primitive automated discovery deferred to M9</td>
                <td><StatusBadge kind="future" customLabel="Proposed Future (M9)" /></td>
              </tr>
              <tr>
                <th scope="row">Blind Empirical Discovery of New Economic Laws</th>
                <td>Prescribed-angle FEA matched (bonded rotation still failed stress limit)</td>
                <td>Zero novel economic laws claimed; requires passing M7.2 → M8 → M9 blind gates first</td>
                <td><StatusBadge kind="future" customLabel="Proposed Future (M10)" /></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export function Lesson13({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={13}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          Economics is usually argued as indivisible &ldquo;schools of thought&rdquo; — MMT vs. New Keynesian vs. Monetarism vs. FTPL. But what if each school mixes sound accounting identities, useful local mechanisms, and shaky behavioral assumptions? In late 2026, MIT researchers released <strong>FormalGen</strong> (<em>arXiv:2611.41809</em>), showing how AI agents can break published science into <strong>reusable, formally verified LEGO bricks</strong>, recombine them with mutation operators, and test what they predict. What can Formal Economics reuse from FormalGen — and where is economics fundamentally harder?
        </p>
      }
      thinkPrompt={{
        question:
          'Suppose an AI mutates an economic model and Lean 4 proves the new composed model is 100% mathematically and accounting consistent. What have we established?',
        options: [
          'We have discovered a true new law of the real economy',
          'We have verified mathematical & accounting coherence (T1–T3) — we STILL need causal identification and discriminating empirical evidence (T4–T7) to know if reality behaves that way',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Exactly right!</strong> Even in FormalGen&apos;s own flagship sunflower–bamboo materials study, a candidate that <em>passed Lean 4</em> failed finite-element simulation by 53.8%. In economics, formal proof is the front door (eliminating nonsensical and accounting-broken models), never the verdict on reality.
            </span>
          ) : (
            <span>
              <strong>Careful — that is the exact trap Formal Economics exists to prevent!</strong> Passing Lean guarantees that conclusions follow from explicit premises without breaking units or accounting. Try the <em>Substitution</em> tab below to see two Lean-consistent economic models that look 100% identical on aggregate inflation data!
            </span>
          ),
      }}
      interactiveLab={<FormalGenMutationLab />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          When mechanisms are encoded with explicit typed interfaces (inputs, outputs, units, stock/flow carriers, institutional boundaries) and domain conditions, a computer can reject <strong>97% of incompatible combinations before running expensive verification</strong>, reuse existing Lean proofs across chains, and compile surviving parent-vs-child pairs directly into Formal Economics&apos; <strong>Bayesian Experimental Design (BOED)</strong> engine to ask: <em>&ldquo;What new data or natural experiment would actually tell these two theories apart?&rdquo;</em>
        </p>
      }
      scientificConcept={{
        name: 'Compositional Formalization (FormalGen → Formal Economics)',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            <GlossaryTerm id="formalgen" onOpenGlossary={onOpenGlossary}>FormalGen</GlossaryTerm> treats scientific laws as category-theoretic arrows between typed interfaces and explores new hypotheses using three <GlossaryTerm id="mutation-operators" onOpenGlossary={onOpenGlossary}>mutation operators</GlossaryTerm>: <strong>Addition</strong> (add a parallel channel), <strong>Substitution</strong> (swap a mechanism at a fixed boundary), and <strong>Crossover</strong> (transfer a donor mechanism via adapters).
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            Our source-code audit of <code>github.com/lamm-mit/FormalGen</code> (Apache 2.0) shows four high-value components to adapt: (1) Z3 <code>QF_LRA</code> joint linear domain screening (<code>connection_screen.py</code>), (2) immutability &amp; product-lift mutation receipts (<code>discovery.py</code>), (3) byte-preserving Lean proof repair (<code>lean_static.py</code>), and (4) SHA-256 manifest &amp; implementation hashing (<code>verification.py</code>). Three physics-only parts are rejected for macroeconomics: continuous ODE Fréchet derivatives (<code>Dyn.lean</code>), CalculiX FEA testing, and live self-modifying supervisor code edits (<code>supervisor.py</code>).
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            Formal Economics upgrades FormalGen&apos;s 3-tuple signature <code>(concept, SI_dim, carrier)</code> to a 7-tuple <code>EconPort</code> adding explicit scale prefixes, nominal/real valuation, time frequency, and institutional sector boundaries, enforces quadruple-entry Stock-Flow Consistency (TFM row/column zero sums) in pure Mathlib-free Lean 4.36.0, and pipes surviving <code>(Parent, Child)</code> pairs into Milestone 7&apos;s <code>design_assumption_aware_experiments()</code> under a strict <code>T7 HYPOTHETICAL_DESIGN_CALCULATION_ONLY</code> warrant.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Rather than copying FormalGen blindly, Formal Economics fuses its upstream compositional verification with our downstream T1–T8 Warrant Architecture, Causal Identification Certificates, and Assumption-Aware BOED — strictly respecting the milestone gate sequence (<code>Milestone 7.1 Bounded Repair Gate → M8 Oil Discrimination → M9 Compositional Discovery → M10 Empirical Discovery</code>).
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          Completed full paper analysis, line-by-line audit of <code>lamm-mit/FormalGen</code> (6,788 LOC), local reproduction of its sunflower–bamboo replay and fault benchmarks, and a working Economic Composition Proof-of-Concept bridging Z3 screening, Addition/Substitution/Crossover, Lean 4.36.0 codegen, and live Milestone 7 BOED (6/6 tests passing).
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          Full automated compositional discovery across the 13-primitive economic grammar remains <strong>proposed future research (Milestones 9–10)</strong> and is gated behind passing the <strong>Milestone 7.1 Bounded Repair Gate</strong> (fixing Claude&apos;s 6 foundational M7 failures) and the Milestone 8 bounded discrimination study under independent blind review.
        </p>
      }
    />
  );
}
