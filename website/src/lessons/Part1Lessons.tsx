import React, { useEffect, useMemo, useState } from 'react';
import { Eye, EyeOff, Pause, Play, RotateCcw } from 'lucide-react';
import { DepthLevel, GlossaryTerm, LessonScaffold, StatusBadge } from '../components/EpistemicUI';

interface LessonProps {
  depth: DepthLevel;
  onSelectLesson: (id: number) => void;
  onOpenGlossary: (termId: string) => void;
}

/* ============================================================================
   LESSON 1: WHY CAN'T ECONOMISTS AGREE? (Multi-Channel Inflation Simulator)
   ============================================================================ */

interface InflationChannels {
  spending: number;
  supply: number;
  energy: number;
  wages: number;
  margins: number;
  monetary: number; // positive = tighter rates (lowers inflation)
  deficits: number;
  expectations: number;
}

const DEFAULT_CHANNELS: InflationChannels = {
  spending: 1.5,
  supply: 1.2,
  energy: 1.1,
  wages: 0.9,
  margins: 0.6,
  monetary: 0.8,
  deficits: 1.0,
  expectations: 1.0,
};

const INFLATION_PRESETS: Record<
  string,
  { label: string; desc: string; values: InflationChannels }
> = {
  demandSurge: {
    label: 'World A: Spending & Deficit Boom (~7% CPI)',
    desc: 'Strong household spending, deficits, and expectations drive ~7% inflation even with normal supply chains.',
    values: {
      spending: 2.8,
      supply: 0.2,
      energy: 0.3,
      wages: 1.4,
      margins: 0.6,
      monetary: 0.4,
      deficits: 1.9,
      expectations: 1.2,
    },
  },
  supplyShock: {
    label: 'World B: Supply & Energy Shock (~7% CPI)',
    desc: 'Bottlenecks, energy prices, and profit margins produce the SAME ~7% headline inflation without a deficit boom.',
    values: {
      spending: 0.3,
      supply: 2.5,
      energy: 2.4,
      wages: 0.5,
      margins: 1.4,
      monetary: 0.5,
      deficits: 0.2,
      expectations: 1.0,
    },
  },
  mixed2021: {
    label: 'Mixed Simultaneous Pressures',
    desc: 'Multiple mechanisms operating at once — closer to the genuine ambiguity economists faced in 2021–22.',
    values: DEFAULT_CHANNELS,
  },
  rateHike: {
    label: 'Aggressive Monetary Tightening',
    desc: 'High interest rates dampen spending and expectations, while supply/energy pressures still lag behind.',
    values: {
      spending: 1.2,
      supply: 0.8,
      energy: 1.4,
      wages: 0.9,
      margins: 0.5,
      monetary: 3.0,
      deficits: 0.9,
      expectations: 0.7,
    },
  },
};

const CHANNEL_META: Array<{
  key: keyof InflationChannels;
  label: string;
  color: string;
  sign: number;
  hint: string;
}> = [
  { key: 'spending', label: 'Too much spending', color: '#2563eb', sign: 1, hint: 'Consumers & firms chasing limited goods' },
  { key: 'supply', label: 'Supply shortages', color: '#dc2626', sign: 1, hint: 'Ports, semiconductors, production bottlenecks' },
  { key: 'energy', label: 'Rising energy costs', color: '#ea580c', sign: 1, hint: 'Oil, gas, and freight ripples into prices' },
  { key: 'wages', label: 'Rising wages', color: '#7c3aed', sign: 1, hint: 'Tight labor markets lift labor costs' },
  { key: 'margins', label: 'Profit margin shifts', color: '#ca8a04', sign: 1, hint: 'Firms raising markups over costs' },
  { key: 'deficits', label: 'Government deficits', color: '#0d9488', sign: 1, hint: 'Net fiscal injection / valuation pressure' },
  { key: 'expectations', label: 'Changing expectations', color: '#db2777', sign: 1, hint: 'People pricing in future price hikes today' },
  { key: 'monetary', label: 'Monetary policy tightening', color: '#059669', sign: -1, hint: 'Higher interest rates cool demand (−)' },
];

function InflationLab() {
  const [ch, setCh] = useState<InflationChannels>(INFLATION_PRESETS.demandSurge.values);
  const [revealDrivers, setRevealDrivers] = useState(false);
  const [quarter, setQuarter] = useState(12);
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!playing) return;
    const id = window.setInterval(() => {
      setQuarter((q) => (q >= 12 ? 1 : q + 1));
    }, 450);
    return () => window.clearInterval(id);
  }, [playing]);

  // Deterministic 12-quarter illustrative inflation trajectory
  const series = useMemo(() => {
    const out: Array<{ q: number; total: number; contribs: Record<string, number> }> = [];
    for (let t = 1; t <= 12; t++) {
      // Smooth ramp-up curves that differ slightly in timing per mechanism
      const rampFast = Math.min(1, t / 4);
      const rampMed = Math.min(1, Math.max(0, (t - 1) / 5));
      const rampSlow = Math.min(1, Math.max(0, (t - 2) / 6));
      const contribs: Record<string, number> = {
        spending: 0.72 * ch.spending * rampMed,
        supply: 0.85 * ch.supply * rampFast,
        energy: 0.8 * ch.energy * rampFast,
        wages: 0.65 * ch.wages * rampSlow,
        margins: 0.68 * ch.margins * rampFast,
        deficits: 0.72 * ch.deficits * rampMed,
        expectations: 0.6 * ch.expectations * rampSlow,
        monetary: -0.65 * ch.monetary * rampSlow,
      };
      const base = 1.8; // baseline trend
      const rawSum = Object.values(contribs).reduce((a, b) => a + b, base);
      out.push({ q: t, total: Math.max(0, rawSum), contribs });
    }
    return out;
  }, [ch]);

  const current = series[quarter - 1];
  const maxVal = Math.max(10, ...series.map((s) => s.total + 1));

  // SVG chart coordinates
  const W = 540;
  const H = 220;
  const padL = 44;
  const padR = 16;
  const padT = 18;
  const padB = 30;
  const xScale = (q: number) => padL + ((q - 1) / 11) * (W - padL - padR);
  const yScale = (v: number) => H - padB - (v / maxVal) * (H - padT - padB);

  const linePath = series
    .slice(0, quarter)
    .map((pt, i) => `${i === 0 ? 'M' : 'L'} ${xScale(pt.q).toFixed(1)} ${yScale(pt.total).toFixed(1)}`)
    .join(' ');

  return (
    <div className="lab-panel">
      <div className="lab-header">
        <div>
          <h3 style={{ marginBottom: '0.25rem' }}>
            Interactive Inflation Mechanism Lab
          </h3>
          <p style={{ fontSize: '0.86rem', color: 'var(--ink-secondary)', margin: 0 }}>
            Compare <strong>World A</strong> and <strong>World B</strong>, or adjust any of the 8 channels below. Notice how the observable price line can look nearly identical even when the hidden causes are completely different.
          </p>
        </div>
        <StatusBadge
          kind="illustration"
          customLabel="Educational Illustration (Not an Empirical Economy Model)"
        />
      </div>

      {/* Presets */}
      <div style={{ marginBottom: '1.1rem' }}>
        <div className="mono" style={{ fontSize: '0.73rem', color: 'var(--ink-muted)', marginBottom: '0.4rem', fontWeight: 600 }}>
          TRY COMPARING TWO WORLDS THAT PRODUCE THE SAME ~7% INFLATION:
        </div>
        <div className="pill-row">
          {Object.entries(INFLATION_PRESETS).map(([k, preset]) => (
            <button
              key={k}
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setCh(preset.values);
                setQuarter(12);
              }}
            >
              {preset.label}
            </button>
          ))}
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => {
              setCh(DEFAULT_CHANNELS);
              setQuarter(12);
              setPlaying(false);
            }}
          >
            <RotateCcw size={14} aria-hidden="true" /> Reset
          </button>
        </div>
      </div>

      <div className="lab-split">
        {/* Controls */}
        <div className="card-subtle">
          <div style={{ fontSize: '0.8rem', fontWeight: 700, marginBottom: '0.65rem', color: 'var(--ink-primary)' }}>
            Economic Channels (Adjust Forces)
          </div>
          {CHANNEL_META.map((m) => (
            <div key={m.key} className="control-group">
              <div className="control-label-row">
                <label htmlFor={`inf-${m.key}`} className="control-label" style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  <span
                    aria-hidden="true"
                    style={{ width: 9, height: 9, borderRadius: 2, background: m.color, display: 'inline-block' }}
                  />
                  {m.label}
                </label>
                <span className="control-value">{ch[m.key].toFixed(1)}</span>
              </div>
              <input
                id={`inf-${m.key}`}
                type="range"
                min={0}
                max={3}
                step={0.1}
                value={ch[m.key]}
                onChange={(e) => setCh((prev) => ({ ...prev, [m.key]: parseFloat(e.target.value) }))}
              />
            </div>
          ))}
        </div>

        {/* Visualization */}
        <div style={{ display: 'grid', gap: '1rem' }}>
          <div className="grid-3">
            <div className="metric-tile">
              <div className="metric-tile-label">Observed CPI Inflation (Q{quarter})</div>
              <div className="metric-tile-value" style={{ color: 'var(--sci-observation)' }}>
                {current.total.toFixed(1)}%
              </div>
            </div>
            <div className="metric-tile">
              <div className="metric-tile-label">What Economists Observe</div>
              <div style={{ fontSize: '0.84rem', fontWeight: 600, marginTop: '0.25rem' }}>
                One single headline CPI line
              </div>
            </div>
            <div className="metric-tile">
              <div className="metric-tile-label">Hidden Mechanism Visibility</div>
              <button
                type="button"
                className={`btn btn-sm ${revealDrivers ? 'btn-primary' : 'btn-accent'}`}
                style={{ marginTop: '0.25rem', width: '100%' }}
                onClick={() => setRevealDrivers((v) => !v)}
              >
                {revealDrivers ? (
                  <>
                    <EyeOff size={14} aria-hidden="true" /> Hide Underlying Drivers
                  </>
                ) : (
                  <>
                    <Eye size={14} aria-hidden="true" /> Reveal Hidden Drivers
                  </>
                )}
              </button>
            </div>
          </div>

          <figure style={{ margin: 0, background: '#fcfbf9', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-md)', padding: '0.85rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.4rem', flexWrap: 'wrap', gap: '0.5rem' }}>
              <span style={{ fontSize: '0.82rem', fontWeight: 700 }}>
                Observable Headline Inflation Trajectory (Quarters 1–12)
              </span>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => setPlaying((p) => !p)}
                  aria-label={playing ? 'Pause timeline animation' : 'Play timeline animation'}
                >
                  {playing ? <Pause size={13} aria-hidden="true" /> : <Play size={13} aria-hidden="true" />}
                  {playing ? 'Pause' : 'Play'}
                </button>
                <span className="mono" style={{ fontSize: '0.78rem', color: 'var(--ink-muted)' }}>
                  Q{quarter}/12
                </span>
              </div>
            </div>

            <svg
              role="img"
              aria-label={`Observed inflation reaches ${current.total.toFixed(1)} percent by quarter ${quarter}`}
              viewBox={`0 0 ${W} ${H}`}
              style={{ width: '100%', height: 'auto', display: 'block' }}
            >
              <title>Observed headline inflation rate over 12 quarters</title>
              {[0, 2, 4, 6, 8, 10].map((tick) => (
                <g key={tick}>
                  <line
                    x1={padL}
                    x2={W - padR}
                    y1={yScale(tick)}
                    y2={yScale(tick)}
                    stroke="#e5e0d5"
                    strokeDasharray={tick === 2 ? '4 4' : undefined}
                  />
                  <text x={padL - 8} y={yScale(tick) + 4} textAnchor="end" fontSize="10" fill="#64748b" fontFamily="JetBrains Mono, monospace">
                    {tick}%
                  </text>
                </g>
              ))}
              {series.map((s) => (
                <text key={s.q} x={xScale(s.q)} y={H - 8} textAnchor="middle" fontSize="10" fill="#64748b" fontFamily="JetBrains Mono, monospace">
                  Q{s.q}
                </text>
              ))}
              {/* 2% target reference */}
              <text x={W - padR - 4} y={yScale(2) - 5} textAnchor="end" fontSize="9.5" fill="#94a3b8">
                2% typical target
              </text>
              <path d={linePath} fill="none" stroke="#1d4ed8" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" />
              {series.slice(0, quarter).map((pt) => (
                <circle
                  key={pt.q}
                  cx={xScale(pt.q)}
                  cy={yScale(pt.total)}
                  r={pt.q === quarter ? 5.5 : 3}
                  fill={pt.q === quarter ? '#1d4ed8' : '#ffffff'}
                  stroke="#1d4ed8"
                  strokeWidth="2"
                />
              ))}
            </svg>
            <figcaption style={{ fontSize: '0.8rem', color: 'var(--ink-muted)', marginTop: '0.4rem' }}>
              Notice: All public statistics give you is this single blue line. To decide <em>which policy</em> to choose, you have to infer what lies underneath it.
            </figcaption>
          </figure>

          {/* Hidden Decomposition */}
          {revealDrivers ? (
            <div className="card-subtle" style={{ borderColor: 'var(--sci-assumption-border)', background: '#fffdf7' }}>
              <div style={{ fontSize: '0.82rem', fontWeight: 700, marginBottom: '0.6rem', color: 'var(--sci-assumption)' }}>
                Hidden Contribution Breakdown at Q{quarter} (Illustrative Decomposition)
              </div>
              <div style={{ display: 'grid', gap: '0.42rem' }}>
                {CHANNEL_META.map((m) => {
                  const val = current.contribs[m.key];
                  const pct = Math.min(100, (Math.abs(val) / 3.0) * 100);
                  return (
                    <div key={m.key} style={{ display: 'grid', gridTemplateColumns: '165px 1fr 54px', alignItems: 'center', gap: '0.5rem', fontSize: '0.8rem' }}>
                      <span style={{ fontWeight: 550 }}>{m.label}</span>
                      <div style={{ height: 10, background: '#ece7dd', borderRadius: 99, overflow: 'hidden' }}>
                        <div style={{ width: `${pct}%`, height: '100%', background: m.color, borderRadius: 99 }} />
                      </div>
                      <span className="mono" style={{ textAlign: 'right', fontWeight: 600 }}>
                        {val >= 0 ? `+${val.toFixed(1)}` : val.toFixed(1)}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          ) : (
            <div className="callout callout-assumption">
              <strong>The Diagnostic Puzzle:</strong> Right now the drivers are hidden — just like in the real economy. Switch between <em>World A</em> and <em>World B</em> above, watch the blue inflation curve reach ~7% in both, then click <strong>Reveal Hidden Drivers</strong>.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export function Lesson1({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={1}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <>
          <p>
            Open any newspaper when prices jump — as they did in 2021–2023 — and you will see accomplished economists looking at the <em>exact same inflation chart</em> and giving completely opposite diagnoses.
          </p>
          <p style={{ marginBottom: 0 }}>
            One economist blames government stimulus checks. Another blames tangled supply chains and oil spikes. A third points to rising wages, a fourth to corporate profit margins, and a fifth to low interest rates or shifting expectations. Why can&apos;t looking at the inflation numbers settle the fight?
          </p>
        </>
      }
      thinkPrompt={{
        question: 'If inflation jumps from 2% to 7% in a year, what does that 7% number alone tell you about its cause?',
        options: [
          'It proves government spending was too high',
          'It proves businesses raised profit margins unfairly',
          'By itself, the 7% number cannot tell you which mechanism caused it',
          'It proves supply chains broke down',
        ],
        feedback: (idx) =>
          idx === 2 ? (
            <span>
              <strong>Spot on.</strong> A single price index is like a fever on a thermometer: 102°F tells you something is happening, not whether it is a virus, heatstroke, or an infection. Test this yourself in the simulator below!
            </span>
          ) : (
            <span>
              <strong>A very common instinct — and exactly why economists clash!</strong> Notice that in the simulator below, you can produce the exact same ~7% inflation line either from spending &amp; deficits (World A) OR from supply &amp; energy shocks (World B). Try both presets!
            </span>
          ),
      }}
      interactiveLab={<InflationLab />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          An economy is a tangled web where <strong>many distinct mechanisms can push the same observable number (prices) in the same direction</strong> — sometimes one at a time, sometimes all at once. Because we observe the <em>sum</em> of all forces (headline <GlossaryTerm id="inflation" onOpenGlossary={onOpenGlossary}>inflation</GlossaryTerm>), two completely different stories can match the same headline chart equally well.
        </p>
      }
      scientificConcept={{
        name: 'Underidentification & Three Kinds of Disagreement',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            Formal Economics begins with a simple organizing idea: when two economists disagree, their clash is really a mix of three separate problems — <strong>verbal</strong> (using the same word for different things), <strong>logical</strong> (whether a conclusion actually follows from its assumptions), and <strong>empirical</strong> (what the data can and cannot distinguish). Untangling those three layers stops people from talking past one another.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            In macroeconomics, key variables inside rival inflation theories — expected future fiscal surpluses, true productive capacity, and firms&apos; target markups — are unobserved. When multiple structural mechanisms map onto the same reduced-form price trajectory, the data are <em>underidentified</em>.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            In Milestone 2–4, Formal Economics compared 8 inflation channels across 24 structural models over 2020–2025 across 6 economies (<code>research/milestone-4/MODEL_TOURNAMENT_RESULTS.md</code>). No structural model beat simple statistical or professional consensus benchmarks, and 0 of 583 US tests survived multiple-testing correction.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Rather than declaring a winning school, Formal Economics builds separate, checkable stages for <strong>precise definitions</strong>, <strong>logical proofs</strong>, <strong>causal identification</strong>, and <strong>experiment selection</strong> — refusing to leap from an observed price jump to a causal claim.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          Dissected real MMT vs. FTPL inflation arguments across 69 machine-checked quotations (M2), evaluated 24 structural models across 6 countries (M4), and committed 84 immutable prospective inflation forecasts through 2028Q3 (commit <code>b350886</code>).
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          With aggregate historical data alone, the exact causal mix behind the 2021–22 inflation surge remains <strong>not identified</strong> — because there was essentially one modern surge and the decisive internal variables are unobserved.
        </p>
      }
    />
  );
}

/* ============================================================================
   LESSON 2: ARE WE EVEN TALKING ABOUT THE SAME THING? (Debt & Settlement Lab)
   ============================================================================ */

const AMBIGUOUS_TERMS = [
  {
    word: 'Debt',
    senses: [
      'Household mortgage (must earn or borrow dollars to pay)',
      'Sovereign own-currency Treasury bond (payable in issuer’s own currency, subject to statute)',
      'Foreign-currency sovereign bond (requires earning or borrowing foreign reserves)',
    ],
  },
  {
    word: 'Money',
    senses: [
      'Base money (`Money.base`): central bank reserves + physical cash',
      'Broad money (`Money.broad`): bank deposits + currency held by the public',
      'Everyday wealth or income ("she makes good money")',
    ],
  },
  {
    word: 'Capital',
    senses: [
      'Physical productive equipment (factories, trucks, software)',
      'Financial capital (equity buffer on a bank balance sheet)',
      'Investable financial funds looking for a return',
    ],
  },
  {
    word: 'Savings',
    senses: [
      'Macro flow: Income minus Consumption (`S = Y − C`)',
      'Personal balance-sheet stock: money sitting in a savings account',
      'Unspent financial assets accumulated across sectors',
    ],
  },
  {
    word: 'Investment',
    senses: [
      'Macro GDP investment: building new homes, factories, or machines',
      'Financial investment: buying an existing stock or bond from someone else',
    ],
  },
  {
    word: 'Government Spending',
    senses: [
      'Direct purchases of real goods & services (`G` in GDP)',
      'Transfer payments to households (Social Security, stimulus checks)',
      'Interest payments on outstanding Treasury securities',
    ],
  },
  {
    word: 'Inflation',
    senses: [
      'A one-time jump in the price level',
      'A sustained, continuing rate of price increases',
      'An accelerating spiral in the rate of price increases',
    ],
  },
  {
    word: 'Wealth',
    senses: [
      'Real productive wealth (homes, land, infrastructure, skills)',
      'Net financial wealth (cancels out globally because every financial asset is someone else’s liability)',
    ],
  },
];

interface RegimeConfig {
  id: string;
  label: string;
  denomination: 'USD' | 'EUR' | 'ARS';
  settlementAsset: 'USD' | 'EUR' | 'Gold';
  canCreateOwn: boolean;
  legalAuthority: boolean;
  consolidatedWithCB: boolean;
  convertibleToExternal: boolean;
  availableLiquidAssets: number; // $B
  obligationDue: number; // $B
  maturity: 'Due Today' | 'Due in 5 Years';
  note: string;
}

const REGIME_PRESETS: RegimeConfig[] = [
  {
    id: 'household',
    label: 'Household',
    denomination: 'USD',
    settlementAsset: 'USD',
    canCreateOwn: false,
    legalAuthority: true,
    consolidatedWithCB: false,
    convertibleToExternal: false,
    availableLiquidAssets: 12,
    obligationDue: 25,
    maturity: 'Due Today',
    note: 'A household is a currency user: it cannot create US dollars and must earn, sell assets, or borrow to settle.',
  },
  {
    id: 'business',
    label: 'Private Business',
    denomination: 'USD',
    settlementAsset: 'USD',
    canCreateOwn: false,
    legalAuthority: true,
    consolidatedWithCB: false,
    convertibleToExternal: false,
    availableLiquidAssets: 40,
    obligationDue: 55,
    maturity: 'Due Today',
    note: 'A firm can borrow if lenders trust it, but faces insolvency if cash + credit lines fall short of maturing debts.',
  },
  {
    id: 'utah',
    label: 'State Government (Utah)',
    denomination: 'USD',
    settlementAsset: 'USD',
    canCreateOwn: false,
    legalAuthority: true,
    consolidatedWithCB: false,
    convertibleToExternal: false,
    availableLiquidAssets: 18,
    obligationDue: 30,
    maturity: 'Due Today',
    note: 'Encoded in Lean (`utah_*`): Utah uses US dollars it cannot issue and faces balanced-budget/borrowing limits.',
  },
  {
    id: 'us_issuer',
    label: 'US Government (Own-Currency Issuer)',
    denomination: 'USD',
    settlementAsset: 'USD',
    canCreateOwn: true,
    legalAuthority: true,
    consolidatedWithCB: true,
    convertibleToExternal: false,
    availableLiquidAssets: 700,
    obligationDue: 950,
    maturity: 'Due Today',
    note: 'Encoded in Lean (`us_*`): Consolidated US within debt-limit headroom rules out `assetShortage` and `legalBar`, leaving `choice` — while NEVER eliminating inflation or real resource limits!',
  },
  {
    id: 'foreign_fx',
    label: 'Foreign-Currency / Gold Sovereign',
    denomination: 'USD',
    settlementAsset: 'Gold',
    canCreateOwn: true,
    legalAuthority: true,
    consolidatedWithCB: true,
    convertibleToExternal: true,
    availableLiquidAssets: 15,
    obligationDue: 40,
    maturity: 'Due Today',
    note: 'Like pre-1971 Bretton Woods gold convertibility (`us1970_*`) or Argentina USD bonds (`argentina_*`): issuing your own currency does NOT let you create gold or foreign dollars!',
  },
];

function DebtSettlementLab() {
  const [cfg, setCfg] = useState<RegimeConfig>(REGIME_PRESETS[3]);
  const [selectedWord, setSelectedWord] = useState(0);

  // Exact Formal Economics M1 Lean logic mirror (`MonetaryObligations.lean`):
  // requiredAssets = [settlementAsset] + (convertibleToExternal ? ['External Reserve / Gold'] : [])
  const hasCapacity =
    cfg.canCreateOwn &&
    cfg.consolidatedWithCB &&
    cfg.settlementAsset === cfg.denomination &&
    !cfg.convertibleToExternal;
  const hasAuthority = cfg.legalAuthority;
  const canSelfSettle = hasCapacity && hasAuthority;
  const canPayFromCash = cfg.availableLiquidAssets >= cfg.obligationDue;

  const possibleCauses: Array<{ cause: string; admissible: boolean; reason: string }> = [
    {
      cause: 'assetShortage',
      admissible: !hasCapacity,
      reason: hasCapacity
        ? 'Ruled out formally: an entity inside the consolidation boundary can operationally create every required settlement asset.'
        : cfg.convertibleToExternal || cfg.settlementAsset !== cfg.denomination
        ? 'Admissible: creditor can demand an external asset (gold / foreign currency) the boundary cannot create.'
        : !cfg.consolidatedWithCB && cfg.canCreateOwn
        ? 'Admissible under Treasury-alone boundary: central bank creation sits outside the chosen boundary!'
        : 'Admissible: no entity inside the boundary can operationally create the settlement asset.',
    },
    {
      cause: 'legalBar',
      admissible: !hasAuthority,
      reason: hasAuthority
        ? 'Ruled out on this date: statutory authority / debt-limit headroom permits settlement.'
        : 'Admissible: self-imposed legal rule (e.g., statutory debt ceiling) blocks issuing or obtaining settlement funds.',
    },
    {
      cause: 'choice',
      admissible: true,
      reason: 'ALWAYS admissible (`choice_always_admissible` theorem in Lean): formal capacity never guarantees political willingness to pay.',
    },
  ];

  const settlementOutcome = canPayFromCash
    ? 'Paid from existing liquid settlement assets (no new issuance needed — note M1 review defect: Lean v1 did not track cash on hand!)'
    : canSelfSettle
    ? 'Self-settled via domestic currency creation inside the boundary (nominal payment clears; real/inflation effects are separate empirical questions).'
    : !hasAuthority
    ? 'BLOCKED by Legal Bar unless statute changes or surplus/asset sale covers the gap.'
    : cfg.maturity === 'Due in 5 Years'
    ? 'Not yet due: debtor has 5 years to build tax/income surplus, refinance, or renegotiate.'
    : 'SHORTFALL RISK: Liquid assets fall short and the debtor cannot create the required settlement asset.';

  return (
    <div style={{ display: 'grid', gap: '1.2rem' }}>
      {/* Part A: Ambiguous Words */}
      <div className="lab-panel">
        <div className="lab-header">
          <div>
            <h3 style={{ marginBottom: '0.25rem' }}>1. Click Any Everyday Economic Word to See Its Hidden Meanings</h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
              In Formal Economics, writing a bare ambiguous word like <code>Money</code> or <code>Debt</code> without a label is treated as a <strong>type error</strong>.
            </p>
          </div>
          <StatusBadge kind="illustration" customLabel="Semantic Precision Explorer" />
        </div>
        <div className="pill-row" role="group" aria-label="Ambiguous economic words">
          {AMBIGUOUS_TERMS.map((item, idx) => (
            <button
              key={item.word}
              type="button"
              className="choice-pill"
              aria-pressed={selectedWord === idx}
              onClick={() => setSelectedWord(idx)}
            >
              {item.word}
            </button>
          ))}
        </div>
        <div className="card-subtle" style={{ marginTop: '0.85rem' }}>
          <strong style={{ display: 'block', marginBottom: '0.4rem' }}>
            &ldquo;{AMBIGUOUS_TERMS[selectedWord].word}&rdquo; hides {AMBIGUOUS_TERMS[selectedWord].senses.length} distinct concepts:
          </strong>
          <ul style={{ margin: 0, paddingLeft: '1.25rem', color: 'var(--ink-secondary)', fontSize: '0.9rem' }}>
            {AMBIGUOUS_TERMS[selectedWord].senses.map((s) => (
              <li key={s} style={{ marginBottom: '0.25rem' }}>{s}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* Part B: Interactive Balance Sheet & M1 Lean Settlement Lab */}
      <div className="lab-panel">
        <div className="lab-header">
          <div>
            <h3 style={{ marginBottom: '0.25rem' }}>
              2. &ldquo;The United States Is in Debt&rdquo; — Interactive Balance Sheet &amp; Settlement Lab
            </h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
              Compare five debtors and change institutional rules to see exact outputs of Formal Economics Milestone 1&apos;s Lean model (<code>MonetaryObligations.lean</code>).
            </p>
          </div>
          <StatusBadge kind="actual" customLabel="Actual Project Logic (M1 Lean Mirror)" />
        </div>

        <div className="pill-row" style={{ marginBottom: '1.1rem' }} role="group" aria-label="Debtor presets">
          {REGIME_PRESETS.map((p) => (
            <button
              key={p.id}
              type="button"
              className="choice-pill"
              aria-pressed={cfg.id === p.id}
              onClick={() => setCfg(p)}
            >
              {p.label}
            </button>
          ))}
          <button type="button" className="btn btn-sm" onClick={() => setCfg(REGIME_PRESETS[3])}>
            <RotateCcw size={13} aria-hidden="true" /> Reset
          </button>
        </div>

        <div className="lab-split">
          {/* Institutional Controls */}
          <div className="card-subtle" style={{ display: 'grid', gap: '0.7rem' }}>
            <div style={{ fontSize: '0.8rem', fontWeight: 700 }}>Institutional &amp; Contractual Rules (Tier T3)</div>

            <label style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.84rem', gap: '0.5rem' }}>
              <span>Denomination</span>
              <select
                value={cfg.denomination}
                onChange={(e) => setCfg({ ...cfg, denomination: e.target.value as RegimeConfig['denomination'] })}
                style={{ padding: '0.3rem 0.5rem', borderRadius: 6, border: '1px solid var(--border-strong)' }}
              >
                <option value="USD">USD ($)</option>
                <option value="EUR">EUR (€)</option>
                <option value="ARS">ARS (Peso)</option>
              </select>
            </label>

            <label style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.84rem', gap: '0.5rem' }}>
              <span>Settlement Asset Required</span>
              <select
                value={cfg.settlementAsset}
                onChange={(e) => setCfg({ ...cfg, settlementAsset: e.target.value as RegimeConfig['settlementAsset'] })}
                style={{ padding: '0.3rem 0.5rem', borderRadius: 6, border: '1px solid var(--border-strong)' }}
              >
                <option value="USD">USD Reserves</option>
                <option value="EUR">EUR Reserves</option>
                <option value="Gold">Gold / Foreign FX</option>
              </select>
            </label>

            <label style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', fontSize: '0.84rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={cfg.canCreateOwn}
                onChange={(e) => setCfg({ ...cfg, canCreateOwn: e.target.checked })}
              />
              Operational capacity to issue own currency
            </label>

            <label style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', fontSize: '0.84rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={cfg.consolidatedWithCB}
                onChange={(e) => setCfg({ ...cfg, consolidatedWithCB: e.target.checked })}
              />
              Consolidate Treasury + Central Bank boundary
            </label>

            <label style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', fontSize: '0.84rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={cfg.legalAuthority}
                onChange={(e) => setCfg({ ...cfg, legalAuthority: e.target.checked })}
              />
              Legal payment authority (within debt limit)
            </label>

            <label style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', fontSize: '0.84rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={cfg.convertibleToExternal}
                onChange={(e) => setCfg({ ...cfg, convertibleToExternal: e.target.checked })}
              />
              Convertibility right (e.g., pre-1971 gold peg)
            </label>

            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="liq-assets" className="control-label">Available Settlement Assets</label>
                <span className="control-value">${cfg.availableLiquidAssets}B</span>
              </div>
              <input
                id="liq-assets"
                type="range"
                min={0}
                max={1000}
                step={10}
                value={cfg.availableLiquidAssets}
                onChange={(e) => setCfg({ ...cfg, availableLiquidAssets: Number(e.target.value) })}
              />
            </div>

            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="due-amt" className="control-label">Obligation Due</label>
                <span className="control-value">${cfg.obligationDue}B</span>
              </div>
              <input
                id="due-amt"
                type="range"
                min={10}
                max={1000}
                step={10}
                value={cfg.obligationDue}
                onChange={(e) => setCfg({ ...cfg, obligationDue: Number(e.target.value) })}
              />
            </div>

            <div className="pill-row">
              {(['Due Today', 'Due in 5 Years'] as const).map((mat) => (
                <button
                  key={mat}
                  type="button"
                  className="choice-pill"
                  aria-pressed={cfg.maturity === mat}
                  onClick={() => setCfg({ ...cfg, maturity: mat })}
                >
                  {mat}
                </button>
              ))}
            </div>
          </div>

          {/* Balance Sheet + Lean Verdict */}
          <div style={{ display: 'grid', gap: '0.9rem' }}>
            {/* Balance sheet visual */}
            <div className="grid-2">
              <div className="card-subtle" style={{ borderTop: '3px solid var(--sci-observation)' }}>
                <div className="mono" style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--sci-observation)' }}>
                  DEBTOR BALANCE SHEET — ASSETS
                </div>
                <div style={{ marginTop: '0.45rem', fontSize: '0.88rem' }}>
                  <div>Liquid Settlement Assets: <strong className="mono">${cfg.availableLiquidAssets}B</strong></div>
                  <div>Currency Issuance Inside Boundary: <strong>{hasCapacity ? 'Yes' : 'No'}</strong></div>
                  <div>Legal Payment Authority: <strong>{hasAuthority ? 'Permitted' : 'Blocked by Statute'}</strong></div>
                </div>
              </div>
              <div className="card-subtle" style={{ borderTop: '3px solid var(--sci-assumption)' }}>
                <div className="mono" style={{ fontSize: '0.72rem', fontWeight: 700, color: 'var(--sci-assumption)' }}>
                  DEBTOR BALANCE SHEET — OBLIGATION
                </div>
                <div style={{ marginTop: '0.45rem', fontSize: '0.88rem' }}>
                  <div>Principal Due: <strong className="mono">${cfg.obligationDue}B {cfg.denomination}</strong></div>
                  <div>Must Deliver: <strong>{cfg.settlementAsset}{cfg.convertibleToExternal ? ' + External Convertibility' : ''}</strong></div>
                  <div>Maturity: <strong>{cfg.maturity}</strong></div>
                </div>
              </div>
            </div>

            {/* Lean Predicates */}
            <div className="grid-3">
              <div className="metric-tile">
                <div className="metric-tile-label">HasCapacity</div>
                <div className="metric-tile-value" style={{ color: hasCapacity ? 'var(--sci-validated)' : 'var(--sci-uncertain)' }}>
                  {String(hasCapacity)}
                </div>
              </div>
              <div className="metric-tile">
                <div className="metric-tile-label">HasAuthority</div>
                <div className="metric-tile-value" style={{ color: hasAuthority ? 'var(--sci-validated)' : 'var(--sci-uncertain)' }}>
                  {String(hasAuthority)}
                </div>
              </div>
              <div className="metric-tile">
                <div className="metric-tile-label">CanSelfSettle</div>
                <div className="metric-tile-value" style={{ color: canSelfSettle ? 'var(--sci-validated)' : 'var(--sci-assumption)' }}>
                  {String(canSelfSettle)}
                </div>
              </div>
            </div>

            {/* Admissible Default Causes */}
            <div className="card-subtle">
              <div className="mono" style={{ fontSize: '0.74rem', fontWeight: 700, marginBottom: '0.5rem' }}>
                LEAN <code>possibleCauses R o</code> (DEFAULT CAUSES NOT RULED OUT BY INSTITUTIONAL RULES):
              </div>
              <div style={{ display: 'grid', gap: '0.45rem' }}>
                {possibleCauses.map((c) => (
                  <div
                    key={c.cause}
                    style={{
                      display: 'flex',
                      alignItems: 'flex-start',
                      gap: '0.6rem',
                      padding: '0.5rem 0.65rem',
                      borderRadius: 8,
                      background: c.admissible ? '#fff8eb' : '#f1fbf6',
                      border: `1px solid ${c.admissible ? '#f3d49b' : '#b7e7ce'}`,
                      fontSize: '0.84rem',
                    }}
                  >
                    <span className={`status-badge ${c.admissible ? 'badge-warning' : 'badge-validated'}`}>
                      {c.cause}: {c.admissible ? 'Admissible' : 'Ruled Out'}
                    </span>
                    <span style={{ color: 'var(--ink-secondary)' }}>{c.reason}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="callout">
              <strong>Payment Simulation Outcome:</strong> {settlementOutcome}
            </div>

            <div className="callout callout-warning" style={{ fontSize: '0.85rem' }}>
              <strong>Crucial Qualification (Lean <code>SettlementEffect</code>):</strong> Even when <code>CanSelfSettle = true</code>, currency issuance <strong>never</strong> eliminates inflation, real resource scarcity, exchange-rate pressure, interest costs, statutory debt limits, or voluntary political default (<code>choice</code>). Nominal solvency is NOT a free lunch!
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export function Lesson2({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={2}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <>
          <p>
            Consider the everyday headline: <strong>&ldquo;The United States is in debt.&rdquo;</strong>
          </p>
          <p style={{ marginBottom: 0 }}>
            Most people instinctively picture a family maxing out its credit cards. Yet a household, a business, the State of Utah, the US federal government, and a country borrowing in someone else&apos;s currency operate under very different legal and monetary rules. Calling all five &ldquo;debt&rdquo; blurs real institutional differences — and fuels endless arguments where both sides are talking about different constraints.
          </p>
        </>
      }
      thinkPrompt={{
        question: 'If a sovereign government issues its own currency, does that mean it faces ZERO constraints or default risks?',
        options: [
          'Yes — it can spend without any limit or consequence',
          'No — it faces the exact same cash constraints as a household',
          'No — its nominal settlement rules differ from a household, yet it still faces inflation, real resource limits, self-imposed laws, and political choice',
        ],
        feedback: (idx) =>
          idx === 2 ? (
            <span>
              <strong>Exactly right!</strong> Both extremes are traps: treating a currency issuer like a household is a category error, and treating nominal currency creation as removing real-world limits is equally wrong.
            </span>
          ) : (
            <span>
              <strong>Watch out for the binary trap!</strong> Toggle the controls in the balance-sheet simulator below — especially <em>Legal Payment Authority</em> (debt ceiling) and <em>Convertibility</em> (like pre-1971 gold) — to see why five separate institutional properties matter.
            </span>
          ),
      }}
      interactiveLab={<DebtSettlementLab />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          Financial constraints are not laws of nature — they are <strong>institutional arrangements</strong> that change across countries, contracts, and dates (like the US ending dollar-to-gold convertibility in August 1971). Even switching your <GlossaryTerm id="consolidation-boundary" onOpenGlossary={onOpenGlossary}>consolidation boundary</GlossaryTerm> from &ldquo;Treasury alone&rdquo; to &ldquo;Treasury + Central Bank&rdquo; flips whether a statutory debt ceiling looks like a legal bar or an asset shortage.
        </p>
      }
      scientificConcept={{
        name: 'Semantic Precision & Institutional Indexing',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            Instead of debating vague slogans about <GlossaryTerm id="currency-issuer" onOpenGlossary={onOpenGlossary}>currency issuers vs. users</GlossaryTerm>, Formal Economics forces every claim to tag exact definitions and dated institutional rules. Once terms are labelled, purely verbal fights dissolve immediately — leaving only real logical or empirical questions.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            Every institutional fact is tagged as Charter Tier <strong>T3</strong> (dated, able to expire), never an eternal axiom. Real macroeconomic consequences (`inflation`, `exchangeRate`, `realResourceUse`) are kept strictly out of scope of nominal settlement theorems so nominal solvency cannot smuggle in empirical claims.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            In <code>lean/FormalEconomics/MonetaryObligations.lean</code>, <code>Regime</code> is a typed structure indexed by <code>date</code>, <code>canCreate</code>, <code>legallyMay</code>, <code>boundary</code>, and <code>convertsTo</code>. Lean proves 35 theorems including <code>consolidation_changes_conclusion</code>, <code>own_currency_issuer_can_face_assetShortage</code>, and <code>choice_always_admissible</code>.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Milestone 1 started Formal Economics by writing a machine-checked Lean vocabulary for monetary obligations before running a single regression — ensuring bare ambiguous words become compile-time errors.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          35 of 35 theorems verified in Lean 4.36.0 (<code>MonetaryObligations.lean</code>) with zero <code>sorry</code> and standard axioms only, covering US (modern &amp; 1970/1972 gold), Utah, Italy, and Argentina.
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          Independent M1 review found 1 critical and 5 high modeling defects (e.g., <code>CanSelfSettle</code> lacks a funded-payment witness tracking existing cash on hand, and gold conversion lacks exchange-rate units). Recorded candidly in <code>M1_KNOWN_DEFECTS.md</code> for future revision.
        </p>
      }
    />
  );
}

/* ============================================================================
   LESSON 3: WHY MATHEMATICAL PROOF ISN'T ENOUGH (Argument Checker)
   ============================================================================ */

const STATEMENT_QUIZ: Array<{
  text: string;
  answer: string;
  why: string;
}> = [
  {
    text: 'Total nominal spending identically equals Price × Real Output (S ≡ P · Y).',
    answer: 'Accounting Identity',
    why: 'True by bookkeeping definition — tells us zero causal direction.',
  },
  {
    text: 'Suppose real output Y is completely fixed at full capacity and cannot grow.',
    answer: 'Assumption',
    why: 'A behavioral/structural premise that may or may not hold in a given year.',
  },
  {
    text: 'If S = P · Y and Y is fixed, then a +10% rise in S logically implies a +10% rise in P.',
    answer: 'Mathematical Theorem',
    why: 'Follows with 100% logical certainty from the two premises above — even if Y is not actually fixed in reality!',
  },
  {
    text: 'In US quarterly data from 2021–2022, headline CPI rose faster than in 2015–2019.',
    answer: 'Empirical Observation',
    why: 'A measurable historical fact about a dataset — does not yet prove why it happened.',
  },
  {
    text: 'An exogenous +10% OPEC oil-supply shock raised US headline CPI by ~0.4% over 12 months.',
    answer: 'Causal Explanation',
    why: 'A causal claim requiring an explicit identification strategy and unverified exclusion assumptions.',
  },
];

const STATEMENT_TYPES = [
  'Definition',
  'Assumption',
  'Accounting Identity',
  'Mathematical Theorem',
  'Empirical Observation',
  'Causal Explanation',
];

function ArgumentCheckerLab() {
  const [identityIncluded, setIdentityIncluded] = useState(true);
  const [capacityFixed, setCapacityFixed] = useState(true);
  const [spendingRises, setSpendingRises] = useState(true);
  const [matchesReality, setMatchesReality] = useState(false);
  const [quizAnswers, setQuizAnswers] = useState<Record<number, string>>({});

  const logicallyValid = identityIncluded && capacityFixed && spendingRises;
  const empiricallySound = logicallyValid && matchesReality;

  return (
    <div style={{ display: 'grid', gap: '1.2rem' }}>
      <div className="lab-panel">
        <div className="lab-header">
          <div>
            <h3 style={{ marginBottom: '0.25rem' }}>Interactive Economic Argument Checker</h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
              Toggle premises on or off to see what a proof assistant like <strong>Lean 4</strong> checks (logical validity) versus what Lean can <em>never</em> check (whether assumptions match the real world).
            </p>
          </div>
          <StatusBadge kind="illustration" customLabel="Logic vs. Reality Checker" />
        </div>

        <div className="lab-split">
          <div className="card-subtle" style={{ display: 'grid', gap: '0.75rem' }}>
            <div style={{ fontSize: '0.8rem', fontWeight: 700 }}>Premises in the Argument</div>

            <label style={{ display: 'flex', gap: '0.55rem', alignItems: 'flex-start', fontSize: '0.85rem', cursor: 'pointer' }}>
              <input type="checkbox" checked={identityIncluded} onChange={(e) => setIdentityIncluded(e.target.checked)} />
              <span>
                <strong style={{ color: 'var(--sci-math)' }}>[T1 Identity]</strong> Nominal Spending = Price × Real Output (<code>S = P · Y</code>)
              </span>
            </label>

            <label style={{ display: 'flex', gap: '0.55rem', alignItems: 'flex-start', fontSize: '0.85rem', cursor: 'pointer' }}>
              <input type="checkbox" checked={capacityFixed} onChange={(e) => setCapacityFixed(e.target.checked)} />
              <span>
                <strong style={{ color: 'var(--sci-assumption)' }}>[T6 Assumption]</strong> Economy is at rigid full capacity (<code>Y</code> cannot grow)
              </span>
            </label>

            <label style={{ display: 'flex', gap: '0.55rem', alignItems: 'flex-start', fontSize: '0.85rem', cursor: 'pointer' }}>
              <input type="checkbox" checked={spendingRises} onChange={(e) => setSpendingRises(e.target.checked)} />
              <span>
                <strong style={{ color: 'var(--sci-observation)' }}>[T5 Observation]</strong> Nominal spending rises by +10%
              </span>
            </label>

            <hr style={{ border: 'none', borderTop: '1px solid var(--border-subtle)', margin: '0.25rem 0' }} />

            <div style={{ fontSize: '0.8rem', fontWeight: 700 }}>Real-World Check (Outside Pure Logic)</div>
            <label style={{ display: 'flex', gap: '0.55rem', alignItems: 'flex-start', fontSize: '0.85rem', cursor: 'pointer' }}>
              <input type="checkbox" checked={matchesReality} onChange={(e) => setMatchesReality(e.target.checked)} />
              <span>
                In this actual economy, is <code>Y</code> truly rigid with zero spare capacity?
              </span>
            </label>

            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setIdentityIncluded(true);
                setCapacityFixed(true);
                setSpendingRises(true);
                setMatchesReality(false);
              }}
            >
              <RotateCcw size={13} aria-hidden="true" /> Reset Default
            </button>
          </div>

          <div style={{ display: 'grid', gap: '0.9rem' }}>
            {/* Visual Proof Graph */}
            <svg
              role="img"
              aria-label={`Argument diagram: logical validity is ${logicallyValid ? 'valid' : 'invalid'}, empirical soundness is ${empiricallySound ? 'supported' : 'not established'}`}
              viewBox="0 0 540 210"
              style={{ width: '100%', height: 'auto', background: '#fcfbf9', border: '1px solid var(--border-subtle)', borderRadius: 12 }}
            >
              <title>Premise to Conclusion Logical Flow Diagram</title>
              {/* Premise boxes */}
              {[
                { y: 18, label: 'P1: S = P · Y', sub: 'Accounting Identity (T1)', active: identityIncluded, stroke: '#7c3aed' },
                { y: 80, label: 'P2: Output Y is fixed', sub: 'Capacity Assumption (T6)', active: capacityFixed, stroke: '#d97706' },
                { y: 142, label: 'P3: Spending S +10%', sub: 'Input / Observation (T5)', active: spendingRises, stroke: '#2563eb' },
              ].map((p) => (
                <g key={p.label} opacity={p.active ? 1 : 0.32}>
                  <rect x="16" y={p.y} width="198" height="46" rx="9" fill="#ffffff" stroke={p.stroke} strokeWidth="2" />
                  <text x="28" y={p.y + 20} fontSize="11.5" fontWeight="700" fill="#181a1f">{p.label}</text>
                  <text x="28" y={p.y + 36} fontSize="9.5" fill="#64748b">{p.sub}</text>
                  <line
                    x1="214"
                    y1={p.y + 23}
                    x2="310"
                    y2="103"
                    stroke={p.active ? p.stroke : '#cbd5e1'}
                    strokeWidth="2"
                    className={p.active && logicallyValid ? 'causal-flow' : undefined}
                  />
                </g>
              ))}

              {/* Conclusion box */}
              <rect
                x="312"
                y="62"
                width="212"
                height="82"
                rx="12"
                fill={logicallyValid ? '#f5f3ff' : '#fef2f2'}
                stroke={logicallyValid ? '#7c3aed' : '#ef4444'}
                strokeWidth="2.2"
              />
              <text x="326" y="86" fontSize="10" fontWeight="700" fontFamily="JetBrains Mono, monospace" fill={logicallyValid ? '#5b21b6' : '#b91c1c'}>
                CONCLUSION
              </text>
              <text x="326" y="106" fontSize="12.5" fontWeight="700" fill="#181a1f">
                Price Level P rises +10%
              </text>
              <text x="326" y="128" fontSize="10" fill={logicallyValid ? '#047857' : '#b91c1c'} fontWeight="650">
                {logicallyValid ? '✓ Follows logically (Lean checks OK)' : '✗ Missing premise — does NOT follow'}
              </text>
            </svg>

            <div className="grid-2">
              <div className="metric-tile" style={{ borderLeft: `4px solid ${logicallyValid ? 'var(--sci-math)' : 'var(--sci-uncertain)'}` }}>
                <div className="metric-tile-label">Lean 4 Proof Kernel Verdict</div>
                <div style={{ fontWeight: 700, fontSize: '0.98rem', marginTop: '0.2rem', color: logicallyValid ? 'var(--sci-math)' : 'var(--sci-uncertain)' }}>
                  {logicallyValid ? 'VALID DEDUCTION (Capped at Tier T6)' : 'INVALID — Missing Load-Bearing Premise'}
                </div>
              </div>
              <div className="metric-tile" style={{ borderLeft: `4px solid ${empiricallySound ? 'var(--sci-validated)' : 'var(--sci-assumption)'}` }}>
                <div className="metric-tile-label">Does It Describe Reality?</div>
                <div style={{ fontWeight: 700, fontSize: '0.98rem', marginTop: '0.2rem', color: empiricallySound ? 'var(--sci-validated)' : 'var(--sci-assumption)' }}>
                  {empiricallySound
                    ? 'Premises match this economy'
                    : logicallyValid
                    ? 'VALID PROOF, UNREALISTIC PREMISE!'
                    : 'Conclusion does not even follow logically'}
                </div>
              </div>
            </div>

            {logicallyValid && !matchesReality && (
              <div className="callout callout-assumption">
                <strong>Key Discovery:</strong> Lean happily gives a green checkmark to this proof — even though real economies often have unemployed workers and spare factories so <code>Y</code> grows instead of <code>P</code>! Logic guarantees <em>if the premises hold, the conclusion holds</em> — nothing more.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* 6-Statement Classifier */}
      <div className="lab-panel">
        <h3 style={{ marginBottom: '0.35rem' }}>Quick Check: Distinguish the 6 Kinds of Economic Statements</h3>
        <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', marginBottom: '0.85rem' }}>
          Classify each statement below to see how Formal Economics keeps definitions, math, assumptions, and causal claims from bleeding into one another.
        </p>
        <div style={{ display: 'grid', gap: '0.7rem' }}>
          {STATEMENT_QUIZ.map((item, idx) => {
            const picked = quizAnswers[idx];
            const correct = picked === item.answer;
            return (
              <div key={item.text} className="card-subtle">
                <div style={{ fontWeight: 600, fontSize: '0.9rem', marginBottom: '0.45rem' }}>
                  {idx + 1}. &ldquo;{item.text}&rdquo;
                </div>
                <div className="pill-row">
                  {STATEMENT_TYPES.map((t) => (
                    <button
                      key={t}
                      type="button"
                      className="choice-pill"
                      aria-pressed={picked === t}
                      onClick={() => setQuizAnswers((p) => ({ ...p, [idx]: t }))}
                    >
                      {t}
                    </button>
                  ))}
                </div>
                {picked && (
                  <div
                    style={{
                      marginTop: '0.5rem',
                      fontSize: '0.84rem',
                      color: correct ? 'var(--sci-validated)' : 'var(--sci-uncertain)',
                      fontWeight: 550,
                    }}
                  >
                    {correct ? '✓ Correct! ' : `Not quite — this is a(n) ${item.answer}. `}
                    <span style={{ color: 'var(--ink-secondary)', fontWeight: 400 }}>{item.why}</span>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

export function Lesson3({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={3}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          When an economist writes down a sleek mathematical model and proves a theorem, it feels authoritative — like proving the Pythagorean theorem. Yet two economists can each write down an airtight mathematical proof and reach <strong>opposite policy conclusions</strong>. How can two valid proofs disagree?
        </p>
      }
      thinkPrompt={{
        question: 'If a computer proof checker verifies every single mathematical step of an economic theorem, have we proven the economic claim is true in the real world?',
        options: [
          'Yes — once mathematics is verified, it is a settled fact',
          'No — a flawless proof only shows the conclusion follows IF its assumptions hold in reality',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Exactly!</strong> A proof checks the bridge from premises to conclusion. If a premise assumes rigid capacity or passive central banks when reality differs, the bridge is solid — it just starts on the wrong island.
            </span>
          ) : (
            <span>
              <strong>Try the interactive argument checker below!</strong> Turn &ldquo;rigid full capacity&rdquo; ON while keeping &ldquo;matches reality&rdquo; OFF to watch a 100% logically valid proof fail to describe an economy with spare capacity.
            </span>
          ),
      }}
      interactiveLab={<ArgumentCheckerLab />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          Every mathematical argument inherits the weakest link in its chain of premises. An <GlossaryTerm id="accounting-identity" onOpenGlossary={onOpenGlossary}>accounting identity</GlossaryTerm> (<code>S ≡ P · Y</code>) is true by definition, but adding a behavioral assumption (<code>Y</code> is fixed) pulls the conclusion down to the reliability of that assumption. Checking logic with <GlossaryTerm id="lean-proof" onOpenGlossary={onOpenGlossary}>Lean 4</GlossaryTerm> stops people from sneaking in unstated premises — and exposes the exact assumptions that must be tested against data.
        </p>
      }
      scientificConcept={{
        name: 'Logical Validity vs. Empirical Soundness (Lean 4 & Weakest-Link Tiers)',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            <strong>Lean 4</strong> is introduced here because checking logic by hand lets hidden assumptions slip past unnoticed. Lean forces every assumption into the open — and Formal Economics&apos; Charter adds a rule: <em>a conclusion can never be more certain than its weakest load-bearing premise.</em>
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            In Milestone 3, two of Formal Economics&apos; own adversarial controls intentionally failed: the algebra debugger certified a consistent-but-unsupported model and a valid proof from contested premises as &ldquo;successes.&rdquo; That demonstrated empirically why formal proof is necessary yet insufficient without empirical testing.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            See <code>lean/FormalEconomics/Experimental/Disagreement.lean</code> and <code>JointModel.lean</code>, plus Milestone 7&apos;s <code>Warrant.effective_tier()</code> enforcing Charter T1–T8 weakest-link capping in Python.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Every formal derivation in Formal Economics records what was machine-checked by Lean versus what was supplied as an unverified institutional or behavioral input (Charter Rule 8).
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          Built Lean 4 verification suites (M1–M3), an exact-algebra disagreement debugger over 112 model closures (M3), and structural T1–T8 weakest-link enforcement (M7).
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          Connecting Lean proofs directly to empirical statistical warrants remains split between Lean 4 (formal rules) and Python (empirical auditing), rather than a single unified proof kernel.
        </p>
      }
    />
  );
}
