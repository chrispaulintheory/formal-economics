import React, { useEffect, useMemo, useState } from 'react';
import { Cpu, Eye, EyeOff, RefreshCw, RotateCcw, Zap } from 'lucide-react';
import { DepthLevel, GlossaryTerm, LessonScaffold, StatusBadge } from '../components/EpistemicUI';
import {
  correlation,
  formatNum,
  formatPct,
  makeNormalRng,
  multipleOls2,
  simpleOls,
} from '../utils/simMath';
import { M7HealthStatus, M7TimingResponse, runLiveTimingExperiment } from '../utils/m7Api';
import { RESEARCH_SNAPSHOT } from '../data/projectData';

interface LessonProps {
  depth: DepthLevel;
  onSelectLesson: (id: number) => void;
  onOpenGlossary: (termId: string) => void;
  m7Health?: M7HealthStatus;
}

/* ============================================================================
   LESSON 4: PREDICTION IS NOT EXPLANATION (Twin Economies Challenge)
   ============================================================================ */

function generateTwinEconomies(seed: number) {
  const rngA = makeNormalRng(seed * 97 + 11);
  const rngB = makeNormalRng(seed * 97 + 11); // Same shock stream so observables mirror closely!
  const T = 36;
  const swap = seed % 2 === 1;

  // World "Direct": Deficits D directly cause Inflation I (beta = 0.72)
  const directD: number[] = [];
  const directI: number[] = [];
  let dPrev = 0;
  for (let t = 0; t < T; t++) {
    const shock = rngA();
    const d = 0.65 * dPrev + 0.9 * shock;
    const i = 2.0 + 0.72 * d + 0.55 * rngA();
    directD.push(d);
    directI.push(i);
    dPrev = d;
  }

  // World "Confounded" (M4 World F2): Hidden energy/war shock U drives BOTH D and I; D has ZERO causal effect on I!
  const confD: number[] = [];
  const confI: number[] = [];
  let uPrev = 0;
  for (let t = 0; t < T; t++) {
    const shock = rngB();
    const u = 0.65 * uPrev + 0.9 * shock;
    const epsD = rngB();
    const d = 0.95 * u + 0.35 * epsD;
    const i = 2.0 + 0.74 * u + 0.45 * rngB(); // D does NOT enter I!
    confD.push(d);
    confI.push(i);
    uPrev = u;
  }

  const econA = swap
    ? { name: 'Economy Alpha', mechanism: 'confounded' as const, D: confD, I: confI }
    : { name: 'Economy Alpha', mechanism: 'direct' as const, D: directD, I: directI };
  const econB = swap
    ? { name: 'Economy Beta', mechanism: 'direct' as const, D: directD, I: directI }
    : { name: 'Economy Beta', mechanism: 'confounded' as const, D: confD, I: confI };

  return { econA, econB };
}

function TwinEconomiesLab() {
  const [seed, setSeed] = useState(2);
  const [guess, setGuess] = useState<'alpha' | 'beta' | 'impossible' | null>(null);
  const [revealed, setRevealed] = useState(false);
  const [intervened, setIntervened] = useState(false);

  const { econA, econB } = useMemo(() => generateTwinEconomies(seed), [seed]);

  const renderChart = (
    econ: { name: string; mechanism: 'direct' | 'confounded'; D: number[]; I: number[] },
    color: string
  ) => {
    const reg = simpleOls(econ.D, econ.I);
    const W = 380;
    const H = 170;
    const padL = 34;
    const padR = 12;
    const padT = 16;
    const padB = 26;
    const T = econ.D.length;
    const xS = (t: number) => padL + (t / (T - 1)) * (W - padL - padR);
    const yS = (v: number) => H - padB - ((v + 3) / 9) * (H - padT - padB);

    const pathD = econ.D.map((v, t) => `${t === 0 ? 'M' : 'L'} ${xS(t).toFixed(1)} ${yS(v).toFixed(1)}`).join(' ');
    const pathI = econ.I.map((v, t) => `${t === 0 ? 'M' : 'L'} ${xS(t).toFixed(1)} ${yS(v).toFixed(1)}`).join(' ');

    const interventionEffect = econ.mechanism === 'direct' ? '+1.44 pp inflation jump' : '0.00 pp change (flat!)';

    return (
      <div className="card-subtle" style={{ background: '#ffffff' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.45rem' }}>
          <strong style={{ fontSize: '0.96rem' }}>{econ.name}</strong>
          <span className="mono" style={{ fontSize: '0.76rem', color: 'var(--sci-observation)' }}>
            Predicts CPI: R² = {reg.r2.toFixed(2)}, slope = +{reg.slope.toFixed(2)}
          </span>
        </div>
        <svg
          role="img"
          aria-label={`${econ.name} time series of government deficit and inflation`}
          viewBox={`0 0 ${W} ${H}`}
          style={{ width: '100%', height: 'auto', display: 'block', background: '#faf8f4', borderRadius: 8 }}
        >
          <title>{econ.name} Deficit vs Inflation Observations</title>
          <path d={pathD} fill="none" stroke="#d97706" strokeWidth="2" strokeDasharray="5 3" />
          <path d={pathI} fill="none" stroke={color} strokeWidth="2.5" />
          <text x={padL + 6} y="16" fontSize="9.5" fill={color} fontWeight="700">— Observed Inflation</text>
          <text x={padL + 135} y="16" fontSize="9.5" fill="#b45309" fontWeight="700">-- Observed Deficit</text>
        </svg>

        {revealed && (
          <div
            className={`callout ${econ.mechanism === 'direct' ? 'callout-validated' : 'callout-warning'}`}
            style={{ marginTop: '0.65rem', fontSize: '0.84rem' }}
          >
            {econ.mechanism === 'direct' ? (
              <>
                <strong>Hidden Mechanism: Direct Fiscal Cause</strong>
                <div className="mono" style={{ fontSize: '0.78rem', marginTop: 3 }}>
                  Deficit ──(+0.72)──▶ Inflation
                </div>
              </>
            ) : (
              <>
                <strong>Hidden Mechanism: Hidden Cost-Shock Confounder (Zero Fiscal Cause!)</strong>
                <div className="mono" style={{ fontSize: '0.78rem', marginTop: 3 }}>
                  Hidden Shock U ──▶ Deficit &amp; Inflation (Deficit ↛ Inflation)
                </div>
              </>
            )}
            {intervened && (
              <div style={{ marginTop: '0.45rem', paddingTop: '0.4rem', borderTop: '1px solid rgba(0,0,0,0.1)' }}>
                <strong>Experiment do(Deficit +2%):</strong> {interventionEffect}
              </div>
            )}
          </div>
        )}
      </div>
    );
  };

  return (
    <div className="lab-panel">
      <div className="lab-header">
        <div>
          <h3 style={{ marginBottom: '0.25rem' }}>The Twin Economies Blind Challenge</h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
            In ONE of these two economies, government deficits directly cause inflation. In the OTHER, deficits have <strong>zero causal effect</strong> — a hidden supply/energy shock pushes both up together. Examine the charts and decide!
          </p>
        </div>
        <StatusBadge kind="synthetic" customLabel="Synthetic Experiment (Seeded)" />
      </div>

      <div className="grid-2" style={{ marginBottom: '1rem' }}>
        {renderChart(econA, '#1d4ed8')}
        {renderChart(econB, '#5b21b6')}
      </div>

      <div className="card-subtle" style={{ marginBottom: '0.85rem' }}>
        <div style={{ fontWeight: 650, fontSize: '0.88rem', marginBottom: '0.5rem' }}>
          Which economy has deficits actually CAUSING inflation?
        </div>
        <div className="pill-row">
          <button type="button" className="choice-pill" aria-pressed={guess === 'alpha'} onClick={() => setGuess('alpha')}>
            Economy Alpha
          </button>
          <button type="button" className="choice-pill" aria-pressed={guess === 'beta'} onClick={() => setGuess('beta')}>
            Economy Beta
          </button>
          <button type="button" className="choice-pill" aria-pressed={guess === 'impossible'} onClick={() => setGuess('impossible')}>
            Cannot tell from these charts alone!
          </button>
        </div>
        {guess && (
          <p style={{ fontSize: '0.86rem', marginTop: '0.65rem', marginBottom: 0, color: 'var(--ink-secondary)' }}>
            {guess === 'impossible'
              ? '✓ Exact scientific honesty! Both charts have nearly identical correlation and forecasting accuracy. Now reveal the hidden structures — and see what happens when we run an intervention!'
              : 'Look closely at both R² and regression slopes — they are nearly indistinguishable! Click Reveal Hidden Structures below to see whether your guess matched or if it was a coin flip.'}
          </p>
        )}
      </div>

      <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
        <button type="button" className="btn btn-primary" onClick={() => setRevealed((r) => !r)}>
          {revealed ? <EyeOff size={15} aria-hidden="true" /> : <Eye size={15} aria-hidden="true" />}
          {revealed ? 'Hide Hidden Structures' : 'Reveal Hidden Structures'}
        </button>
        <button
          type="button"
          className="btn btn-accent"
          onClick={() => {
            setRevealed(true);
            setIntervened(true);
          }}
        >
          <Zap size={15} aria-hidden="true" /> Run Intervention: do(Deficit +2%)
        </button>
        <button
          type="button"
          className="btn"
          onClick={() => {
            setSeed((s) => s + 1);
            setGuess(null);
            setRevealed(false);
            setIntervened(false);
          }}
        >
          <RefreshCw size={15} aria-hidden="true" /> New Seeded Pair (Seed #{seed + 1})
        </button>
      </div>
    </div>
  );
}

export function Lesson4({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={4}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          Suppose a computer model notices that whenever government deficits climb, inflation rises a few quarters later — and uses deficits to forecast inflation accurately. Does a great forecast prove that deficits <em>caused</em> inflation?
        </p>
      }
      thinkPrompt={{
        question: 'If variable X reliably forecasts variable Y before Y happens, does that prove changing X will change Y?',
        options: [
          'Yes — forecasting before the fact proves causation',
          'No — X might just be an early symptom of a hidden third cause',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Exactly!</strong> Dropping barometers reliably forecast hurricanes, yet taping a barometer needle upward never stops a storm. Test this on the Twin Economies below!
            </span>
          ) : (
            <span>
              <strong>That exact mistake fooled Formal Economics Milestone 4!</strong> Try the Twin Economies lab below to see how an early-warning proxy looks identical to a true cause until you intervene.
            </span>
          ),
      }}
      interactiveLab={<TwinEconomiesLab />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          <strong>Prediction</strong> asks what two variables tend to do together when we passively watch the world. <strong>Explanation (causation)</strong> asks what happens when we actively <em>change</em> one variable. Because two different hidden causal structures can generate identical observational statistics — a phenomenon called <GlossaryTerm id="observational-equivalence" onOpenGlossary={onOpenGlossary}>observational equivalence</GlossaryTerm> — forecasting accuracy can never distinguish them on its own.
        </p>
      }
      scientificConcept={{
        name: 'Observational Equivalence: Prediction vs. Causation',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            <strong>Correlation</strong> measures whether two series move together. <strong>Prediction</strong> uses one to forecast another. <strong>Causation</strong> requires knowing what would happen under a counterfactual intervention. Two worlds can be 100% identical in correlation and prediction while disagreeing completely on causation.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            In Milestone 4&apos;s independent blind test (Claude&apos;s World F2), a hidden cost shock drove both deficits and inflation. Because deficits forecasted inflation cleanly, the M4 engine falsely declared FTPL fiscal valuation causal in <strong>7 of 8 blind runs</strong>.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            In linear-Gaussian SCMs, distinct DAGs in the same Markov equivalence class or with latent confounders <code>U</code> induce identical reduced-form covariance matrices <code>Σ = (I − B)⁻¹ Ω (I − B)⁻ᵀ</code>, requiring interventional data <code>P(Y | do(X))</code> or valid exclusion restrictions to identify <code>τ(X → Y)</code>.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          After M4&apos;s blind-test failure, Milestones 5–7 built a hard architectural wall between predictive accuracy (Tier T5) and causal identification (Tier T4), making <code>CAUSAL_EFFECT_NOT_IDENTIFIED</code> a mandatory verdict when data are observational.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          Independently validated in M5 &amp; M6 sealed reviews: <strong>0% false causal promotion</strong> (60/60 abstentions in M6 A7; 150/150 in M5) when given observational data without a causal design.
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          When a researcher supplies a <em>wrong</em> causal graph or unverified assumption, observational data alone still cannot detect every kind of hidden confounding.
        </p>
      }
    />
  );
}

/* ============================================================================
   LESSON 5: THE HIDDEN CAUSE (Interactive Causal Inference Playground)
   ============================================================================ */

interface CausalScenario {
  id: string;
  label: string;
  xName: string;
  yName: string;
  uName: string;
  mName: string;
  cName: string;
  trueBeta: number;
  summary: string;
}

const CAUSAL_SCENARIOS: CausalScenario[] = [
  {
    id: 'icecream',
    label: 'Intuitive: Ice Cream & Drowning',
    xName: 'Ice Cream Sales',
    yName: 'Swimming Accidents',
    uName: 'Summer Heat',
    mName: 'Beach Visits',
    cName: 'Hospital Visits',
    trueBeta: 0.0,
    summary: 'Ice cream does NOT cause drowning (true effect = 0.0). Summer heat boosts both!',
  },
  {
    id: 'gov_inf',
    label: 'Gov Spending → Inflation',
    xName: 'Gov Spending',
    yName: 'Inflation',
    uName: 'War / Supply Crisis',
    mName: 'Aggregate Demand',
    cName: 'Media Coverage',
    trueBeta: 0.25,
    summary: 'A major crisis drives both emergency spending and supply-driven inflation, inflating the naive slope.',
  },
  {
    id: 'rates_act',
    label: 'Interest Rates → Activity',
    xName: 'Policy Rate',
    yName: 'Economic Activity',
    uName: 'Overheating Boom',
    mName: 'Credit Volume',
    cName: 'Bank Profits',
    trueBeta: -0.45,
    summary: 'Central banks hike rates BECAUSE the economy is booming — making naive data look like higher rates boost growth!',
  },
  {
    id: 'oil_ip',
    label: 'Oil Prices → Industrial Prod.',
    xName: 'Oil Price',
    yName: 'Industrial Prod.',
    uName: 'Global Demand Boom',
    mName: 'Factory Energy Cost',
    cName: 'Freight Revenue',
    trueBeta: -0.35,
    summary: 'The real M5/M6 oil puzzle: higher oil hurts factories (−0.35), yet global booms raise BOTH oil and output, flipping the naive sign positive!',
  },
];

function CausalPlaygroundLab() {
  const [scIdx, setScIdx] = useState(0);
  const [confStrength, setConfStrength] = useState(1.2);
  const [adjustU, setAdjustU] = useState(false);
  const [adjustMediator, setAdjustMediator] = useState(false);
  const [adjustCollider, setAdjustCollider] = useState(false);

  const sc = CAUSAL_SCENARIOS[scIdx];

  const sim = useMemo(() => {
    const rng = makeNormalRng(501 + scIdx * 31);
    const n = 140;
    const u: number[] = [];
    const x: number[] = [];
    const m: number[] = [];
    const y: number[] = [];
    const col: number[] = [];

    for (let i = 0; i < n; i++) {
      const ui = rng();
      const xi = confStrength * ui + 0.85 * rng();
      // Mediator carries 60% of trueBeta
      const directPart = sc.trueBeta * 0.4;
      const medPart = sc.trueBeta * 0.6;
      const mi = 0.8 * xi + 0.5 * rng();
      const yi = directPart * xi + (medPart / 0.8) * mi + confStrength * ui + 0.7 * rng();
      const ci = 0.9 * xi + 0.9 * yi + 0.4 * rng(); // collider caused by X and Y
      u.push(ui);
      x.push(xi);
      m.push(mi);
      y.push(yi);
      col.push(ci);
    }

    // Choose estimation based on active adjustments (keeping scatter points visually aligned)
    let estSlope = simpleOls(x, y).slope;
    let dispX = x;
    let dispY = y;
    let warning = '';

    if (adjustCollider) {
      // Conditioning on collider C induces negative spurious correlation
      const rx = simpleOls(col, x);
      const ry = simpleOls(col, y);
      dispX = x.map((v, i) => v - (rx.intercept + rx.slope * col[i]));
      dispY = y.map((v, i) => v - (ry.intercept + ry.slope * col[i]));
      estSlope = simpleOls(dispX, dispY).slope;
      warning = `COLLIDER BIAS: Adjusting for "${sc.cName}" (caused by both X and Y) opens a fake backdoor path and distorts the slope!`;
    } else if (adjustMediator) {
      const rx = simpleOls(m, x);
      const ry = simpleOls(m, y);
      dispX = x.map((v, i) => v - (rx.intercept + rx.slope * m[i]));
      dispY = y.map((v, i) => v - (ry.intercept + ry.slope * m[i]));
      estSlope = multipleOls2(x, m, y).betaX;
      warning = `OVERCONTROL / MEDIATOR TRAP: Holding "${sc.mName}" fixed blocks the causal chain X → M → Y, erasing part of the total effect!`;
    } else if (adjustU) {
      const rx = simpleOls(u, x);
      const ry = simpleOls(u, y);
      dispX = x.map((v, i) => v - (rx.intercept + rx.slope * u[i]));
      dispY = y.map((v, i) => v - (ry.intercept + ry.slope * u[i]));
      estSlope = multipleOls2(x, u, y).betaX;
      warning = `BACKDOOR ADJUSTMENT: Controlling for "${sc.uName}" blocks the confounding path and recovers the true effect (~${sc.trueBeta.toFixed(2)})!`;
    } else if (confStrength > 0.1) {
      warning = `CONFOUNDING BIAS: Unobserved "${sc.uName}" pulls both X and Y together, distorting the naive slope away from ${sc.trueBeta.toFixed(2)}.`;
    }

    const r = correlation(dispX, dispY);
    return { dispX, dispY, estSlope, r, warning };
  }, [sc, scIdx, confStrength, adjustU, adjustMediator, adjustCollider]);

  // Scatter SVG coords
  const W = 380;
  const H = 220;
  const pad = 34;
  const mapX = (v: number) => pad + ((Math.max(-3.5, Math.min(3.5, v)) + 3.5) / 7) * (W - pad * 2);
  const mapY = (v: number) => H - pad - ((Math.max(-4, Math.min(4, v)) + 4) / 8) * (H - pad * 2);

  return (
    <div className="lab-panel">
      <div className="lab-header">
        <div>
          <h3 style={{ marginBottom: '0.25rem' }}>Interactive Causal Graph &amp; Live Scatterplot Playground</h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
            Start with Ice Cream &amp; Drowning, then switch to the three economic examples. Toggle the hidden cause, adjustment, mediator, and collider traps!
          </p>
        </div>
        <StatusBadge kind="synthetic" customLabel="Synthetic Causal Playground" />
      </div>

      <div className="pill-row" style={{ marginBottom: '1rem' }} role="group" aria-label="Causal graph scenarios">
        {CAUSAL_SCENARIOS.map((item, idx) => (
          <button
            key={item.id}
            type="button"
            className="choice-pill"
            aria-pressed={scIdx === idx}
            onClick={() => {
              setScIdx(idx);
              setAdjustU(false);
              setAdjustMediator(false);
              setAdjustCollider(false);
            }}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="grid-2">
        {/* Left: Animated Causal Graph + Controls */}
        <div style={{ display: 'grid', gap: '0.85rem' }}>
          <svg
            role="img"
            aria-label={`Causal graph for ${sc.xName} and ${sc.yName} with common cause ${sc.uName}`}
            viewBox="0 0 420 225"
            style={{ width: '100%', height: 'auto', background: '#fcfbf9', border: '1px solid var(--border-subtle)', borderRadius: 12 }}
          >
            <title>Interactive Causal DAG</title>
            <defs>
              <marker id="cg-arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569" />
              </marker>
              <marker id="cg-arr-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="#dc2626" />
              </marker>
            </defs>

            {/* Confounder arrows */}
            {confStrength > 0.05 && (
              <>
                <line
                  x1="190"
                  y1="52"
                  x2="96"
                  y2="108"
                  stroke={adjustU ? '#94a3b8' : '#dc2626'}
                  strokeWidth={adjustU ? 1.5 : 2.6}
                  className={adjustU ? undefined : 'causal-flow'}
                  markerEnd={adjustU ? 'url(#cg-arr)' : 'url(#cg-arr-red)'}
                />
                <line
                  x1="230"
                  y1="52"
                  x2="324"
                  y2="108"
                  stroke={adjustU ? '#94a3b8' : '#dc2626'}
                  strokeWidth={adjustU ? 1.5 : 2.6}
                  className={adjustU ? undefined : 'causal-flow'}
                  markerEnd={adjustU ? 'url(#cg-arr)' : 'url(#cg-arr-red)'}
                />
              </>
            )}

            {/* Direct & Mediator path X -> M -> Y */}
            <line x1="138" y1="126" x2="178" y2="126" stroke="#1d4ed8" strokeWidth="2.4" className="causal-flow" markerEnd="url(#cg-arr)" />
            <line x1="242" y1="126" x2="282" y2="126" stroke={adjustMediator ? '#94a3b8' : '#1d4ed8'} strokeWidth="2.4" className={adjustMediator ? undefined : 'causal-flow'} markerEnd="url(#cg-arr)" />

            {/* Collider paths X -> C <- Y */}
            <line x1="102" y1="146" x2="184" y2="184" stroke={adjustCollider ? '#dc2626' : '#cbd5e1'} strokeWidth={adjustCollider ? 2.5 : 1.5} markerEnd="url(#cg-arr)" />
            <line x1="318" y1="146" x2="236" y2="184" stroke={adjustCollider ? '#dc2626' : '#cbd5e1'} strokeWidth={adjustCollider ? 2.5 : 1.5} markerEnd="url(#cg-arr)" />

            {/* Node U: Confounder */}
            <g transform="translate(210, 34)">
              <rect x="-74" y="-18" width="148" height="36" rx="18" fill={adjustU ? '#d1fae5' : '#fef3c7'} stroke={adjustU ? '#059669' : '#d97706'} strokeWidth={adjustU ? 2.5 : 1.8} />
              <text x="0" y="-2" textAnchor="middle" fontSize="9" fontWeight="700" fill="#64748b">COMMON CAUSE (U)</text>
              <text x="0" y="11" textAnchor="middle" fontSize="11" fontWeight="700" fill="#181a1f">{sc.uName}</text>
            </g>

            {/* Node X */}
            <g transform="translate(76, 126)">
              <rect x="-62" y="-20" width="124" height="40" rx="10" fill="#dbeafe" stroke="#2563eb" strokeWidth="2" />
              <text x="0" y="-4" textAnchor="middle" fontSize="9" fontWeight="700" fill="#1d4ed8">TREATMENT (X)</text>
              <text x="0" y="10" textAnchor="middle" fontSize="10.5" fontWeight="700" fill="#181a1f">{sc.xName}</text>
            </g>

            {/* Node M */}
            <g transform="translate(210, 126)">
              <rect x="-48" y="-18" width="96" height="36" rx="8" fill={adjustMediator ? '#fee2e2' : '#f8fafc'} stroke={adjustMediator ? '#dc2626' : '#94a3b8'} strokeWidth={adjustMediator ? 2.4 : 1.4} />
              <text x="0" y="-3" textAnchor="middle" fontSize="8.5" fontWeight="700" fill="#64748b">MEDIATOR (M)</text>
              <text x="0" y="10" textAnchor="middle" fontSize="9.5" fontWeight="650" fill="#181a1f">{sc.mName}</text>
            </g>

            {/* Node Y */}
            <g transform="translate(344, 126)">
              <rect x="-62" y="-20" width="124" height="40" rx="10" fill="#ede9fe" stroke="#7c3aed" strokeWidth="2" />
              <text x="0" y="-4" textAnchor="middle" fontSize="9" fontWeight="700" fill="#5b21b6">OUTCOME (Y)</text>
              <text x="0" y="10" textAnchor="middle" fontSize="10.5" fontWeight="700" fill="#181a1f">{sc.yName}</text>
            </g>

            {/* Node C: Collider */}
            <g transform="translate(210, 194)">
              <rect x="-68" y="-16" width="136" height="32" rx="8" fill={adjustCollider ? '#fee2e2' : '#f8fafc'} stroke={adjustCollider ? '#dc2626' : '#cbd5e1'} strokeWidth={adjustCollider ? 2.4 : 1.3} />
              <text x="0" y="-2" textAnchor="middle" fontSize="8.5" fontWeight="700" fill="#64748b">COLLIDER (C)</text>
              <text x="0" y="10" textAnchor="middle" fontSize="10" fontWeight="650" fill="#181a1f">{sc.cName}</text>
            </g>
          </svg>

          <div className="card-subtle" style={{ display: 'grid', gap: '0.6rem' }}>
            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="conf-slider" className="control-label">Hidden Common Cause Strength ({sc.uName})</label>
                <span className="control-value">{confStrength.toFixed(1)}</span>
              </div>
              <input
                id="conf-slider"
                type="range"
                min={0}
                max={2.2}
                step={0.1}
                value={confStrength}
                onChange={(e) => setConfStrength(parseFloat(e.target.value))}
              />
            </div>

            <div className="pill-row">
              <button
                type="button"
                className="choice-pill"
                aria-pressed={adjustU}
                onClick={() => {
                  setAdjustU((v) => !v);
                  setAdjustMediator(false);
                  setAdjustCollider(false);
                }}
              >
                Adjust for Confounder ({sc.uName})
              </button>
              <button
                type="button"
                className="choice-pill"
                aria-pressed={adjustMediator}
                onClick={() => {
                  setAdjustMediator((v) => !v);
                  setAdjustU(false);
                  setAdjustCollider(false);
                }}
              >
                Trap: Adjust for Mediator ({sc.mName})
              </button>
              <button
                type="button"
                className="choice-pill"
                aria-pressed={adjustCollider}
                onClick={() => {
                  setAdjustCollider((v) => !v);
                  setAdjustU(false);
                  setAdjustMediator(false);
                }}
              >
                Trap: Adjust for Collider ({sc.cName})
              </button>
            </div>
          </div>
        </div>

        {/* Right: Live Scatterplot & Slope */}
        <div style={{ display: 'grid', gap: '0.8rem' }}>
          <div className="grid-2">
            <div className="metric-tile">
              <div className="metric-tile-label">True Causal Effect</div>
              <div className="metric-tile-value" style={{ color: 'var(--sci-validated)' }}>
                {sc.trueBeta >= 0 ? `+${sc.trueBeta.toFixed(2)}` : sc.trueBeta.toFixed(2)}
              </div>
            </div>
            <div className="metric-tile">
              <div className="metric-tile-label">Apparent Slope (Current Model)</div>
              <div
                className="metric-tile-value"
                style={{
                  color:
                    Math.abs(sim.estSlope - sc.trueBeta) < 0.14
                      ? 'var(--sci-validated)'
                      : 'var(--sci-uncertain)',
                }}
              >
                {sim.estSlope >= 0 ? `+${sim.estSlope.toFixed(2)}` : sim.estSlope.toFixed(2)}
              </div>
            </div>
          </div>

          <svg
            role="img"
            aria-label={`Scatterplot of ${sc.xName} vs ${sc.yName} with apparent slope ${sim.estSlope.toFixed(2)}`}
            viewBox={`0 0 ${W} ${H}`}
            style={{ width: '100%', height: 'auto', background: '#fcfbf9', border: '1px solid var(--border-subtle)', borderRadius: 12 }}
          >
            <title>Live Scatterplot of X versus Y</title>
            <line x1={pad} y1={mapY(0)} x2={W - pad} y2={mapY(0)} stroke="#e2ddd2" />
            <line x1={mapX(0)} y1={pad} x2={mapX(0)} y2={H - pad} stroke="#e2ddd2" />
            {sim.dispX.map((xv, i) => (
              <circle
                key={i}
                cx={mapX(xv)}
                cy={mapY(sim.dispY[i])}
                r="3.2"
                fill="#2563eb"
                fillOpacity="0.45"
              />
            ))}
            {/* True slope reference line */}
            <line
              x1={mapX(-3)}
              y1={mapY(-3 * sc.trueBeta)}
              x2={mapX(3)}
              y2={mapY(3 * sc.trueBeta)}
              stroke="#059669"
              strokeWidth="2"
              strokeDasharray="6 4"
            />
            {/* Estimated slope line */}
            <line
              x1={mapX(-3)}
              y1={mapY(-3 * sim.estSlope)}
              x2={mapX(3)}
              y2={mapY(3 * sim.estSlope)}
              stroke="#dc2626"
              strokeWidth="2.8"
            />
            <text x={pad + 4} y="18" fontSize="9.5" fill="#dc2626" fontWeight="700">— Estimated slope ({sim.estSlope.toFixed(2)})</text>
            <text x={pad + 150} y="18" fontSize="9.5" fill="#047857" fontWeight="700">-- True causal ({sc.trueBeta.toFixed(2)})</text>
            <text x={W / 2} y={H - 8} textAnchor="middle" fontSize="10" fill="#64748b">{sc.xName}</text>
          </svg>

          <div className={`callout ${adjustU ? 'callout-validated' : 'callout-warning'}`} style={{ fontSize: '0.85rem' }}>
            {sim.warning || sc.summary}
          </div>
        </div>
      </div>
    </div>
  );
}

export function Lesson5({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={5}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          In real data, when oil prices rise, US factory output often rises right alongside them! Does expensive oil somehow <em>help</em> factories produce more? Of course not — a global economic boom pushes up BOTH factory production and demand for oil. How do scientists untangle hidden common causes without accidentally breaking their analysis by controlling for the wrong variables?
        </p>
      }
      thinkPrompt={{
        question: 'To estimate the causal effect of X on Y, is it always safer to throw EVERY available control variable into your regression?',
        options: [
          'Yes — more control variables always reduce bias',
          'No — controlling for the wrong variable (a mediator or collider) can actually CREATE bias',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Spot on!</strong> Adjusting for a confounder removes bias, adjusting for a mediator blocks the effect you want to measure, and adjusting for a collider invents fake correlation out of thin air. Try all three below!
            </span>
          ) : (
            <span>
              <strong>Surprise!</strong> &ldquo;Kitchen-sink&rdquo; regressions often make bias <em>worse</em>. Toggle the <strong>Mediator</strong> and <strong>Collider</strong> traps in the playground below to see the slope jump off target.
            </span>
          ),
      }}
      interactiveLab={<CausalPlaygroundLab />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          Three structures govern what happens when you hold a variable constant: adjusting for a <GlossaryTerm id="confounder" onOpenGlossary={onOpenGlossary}>confounder</GlossaryTerm> closes a spurious backdoor path; adjusting for a <GlossaryTerm id="mediator" onOpenGlossary={onOpenGlossary}>mediator</GlossaryTerm> blocks part of the true causal chain; and adjusting for a <GlossaryTerm id="collider" onOpenGlossary={onOpenGlossary}>collider</GlossaryTerm> opens a brand-new spurious path!
        </p>
      }
      scientificConcept={{
        name: 'Causal Graphs (DAGs), Backdoor Paths, Mediators & Colliders',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            A causal graph draws arrows from causes to effects so you can see — before touching data — which variables should be adjusted for and which ones are traps.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            In Milestone 5&apos;s empirical oil study, naive OLS falsely suggested oil shocks raised industrial production — the classic signature of global-demand confounding.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            Milestone 7&apos;s <code>build_graph_dependent_certificate()</code> combines unbounded <code>networkx</code> d-separation with SymPy symbolic reduced-form covariance algebra <code>Σ(G) = (I − B(G))⁻¹ Ω(G) (I − B(G))⁻ᵀ</code> to catch M-bias colliders, mediators, and direct violations directly from the supplied graph.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Milestone 7 replaced M6&apos;s vacuous Z3 check with genuinely graph-dependent symbolic certificates and explicit <code>TimingSpec</code> rules that automatically reject <code>MEDIATOR</code>, <code>POST_TREATMENT</code>, and <code>COLLIDER</code> controls.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          Graph-dependent SymPy certificates + canonical SHA-256 graph hashes implemented and unit-tested across M-bias, direct $Z\to Y$, and simultaneous feedback $X \leftrightarrow Y$ (M7, awaiting blind review).
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          A certificate proves identification <em>only if the supplied graph matches reality</em>. Milestone 7 enforces <code>graph_reality_verified = False</code> permanently because unobserved confounders can never be ruled out from observational data alone.
        </p>
      }
    />
  );
}

/* ============================================================================
   LESSON 6: WHY TIMING MATTERS (The Milestone 6 Control-Lag Bug: 0.30 vs 1.02)
   ============================================================================ */

type TimingMode = 'none' | 'lagged_m6_bug' | 'contemporaneous_m7_fix';

function runBrowserTimingSim(seed: number, n: number, trueBeta: number, rho: number) {
  const rng = makeNormalRng(seed * 131 + 7);
  const w: number[] = new Array(n);
  const x: number[] = new Array(n);
  const y: number[] = new Array(n);
  w[0] = rng();
  const innov = Math.sqrt(Math.max(1e-6, 1 - rho * rho));
  for (let t = 1; t < n; t++) {
    w[t] = rho * w[t - 1] + innov * rng();
  }
  for (let t = 0; t < n; t++) {
    x[t] = 1.2 * w[t] + 0.75 * rng();
    y[t] = trueBeta * x[t] + 1.2 * w[t] + 0.8 * rng();
  }

  // Align for t = 1..n-1 so all three models run on identical rows
  const xSub = x.slice(1);
  const ySub = y.slice(1);
  const wNow = w.slice(1);
  const wLag = w.slice(0, n - 1);

  const rNone = simpleOls(xSub, ySub);
  const rLag = multipleOls2(xSub, wLag, ySub);
  const rNow = multipleOls2(xSub, wNow, ySub);

  const mk = (mode: TimingMode, beta: number, se: number, ci95: [number, number]) => ({
    mode,
    beta,
    se,
    ci95,
    covers_truth: ci95[0] <= trueBeta && trueBeta <= ci95[1],
    estimator: mode === 'contemporaneous_m7_fix' ? 'ols_HC3_contemporaneous' : mode === 'lagged_m6_bug' ? 'm6_bug_lagged_shift1' : 'naive_unadjusted_ols',
  });

  return {
    comparison: {
      none: mk('none', rNone.slope, rNone.se, rNone.ci95),
      lagged_m6_bug: mk('lagged_m6_bug', rLag.betaX, rLag.seX, rLag.ci95X),
      contemporaneous_m7_fix: mk('contemporaneous_m7_fix', rNow.betaX, rNow.seX, rNow.ci95X),
    },
    points: xSub.slice(0, 75).map((xv, i) => ({ x: xv, y: ySub[i], w: wNow[i] })),
  };
}

function TimingFailureLab({ m7Health }: { m7Health?: M7HealthStatus }) {
  const [seed, setSeed] = useState(42);
  const [n, setN] = useState(320);
  const [rho, setRho] = useState(0.0);
  const [mode, setMode] = useState<TimingMode>('lagged_m6_bug');
  const [showTruth, setShowTruth] = useState(true);
  const [liveData, setLiveData] = useState<M7TimingResponse | null>(null);
  const [loadingLive, setLoadingLive] = useState(false);

  const trueBeta = 0.3;

  const browserSim = useMemo(() => runBrowserTimingSim(seed, n, trueBeta, rho), [seed, n, rho]);

  useEffect(() => {
    let cancelled = false;
    if (!m7Health?.connected) {
      setLiveData(null);
      return;
    }
    setLoadingLive(true);
    runLiveTimingExperiment({ seed, n, true_beta: trueBeta, rho, control_mode: mode }).then((res) => {
      if (!cancelled) {
        setLiveData(res);
        setLoadingLive(false);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [m7Health?.connected, seed, n, rho, mode]);

  const comp = liveData ? liveData.comparison : browserSim.comparison;
  const active = comp[mode];
  const hist = RESEARCH_SNAPSHOT.m7_fixed_regression.counterexamples_m6_vs_m7.T1_backdoor_lag;

  // Bar/CI chart scale [-0.1, 1.35]
  const W = 520;
  const H = 175;
  const padL = 160;
  const padR = 24;
  const xS = (v: number) => padL + ((Math.max(-0.1, Math.min(1.35, v)) + 0.1) / 1.45) * (W - padL - padR);

  const rows: Array<{ key: TimingMode; label: string; color: string }> = [
    { key: 'none', label: 'No Control (Naive OLS)', color: '#d97706' },
    { key: 'lagged_m6_bug', label: 'Lagged W_{t-1} (M6 Bug)', color: '#dc2626' },
    { key: 'contemporaneous_m7_fix', label: 'Contemporaneous W_t (M7)', color: '#059669' },
  ];

  return (
    <div style={{ display: 'grid', gap: '1.15rem' }}>
      <div className="lab-panel">
        <div className="lab-header">
          <div>
            <h3 style={{ marginBottom: '0.25rem' }}>
              Interactive Timing Lab: Recreating the Milestone 6 Lag Defect
            </h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
              A confounder <code>W_t</code> acts at the <strong>same time</strong> as treatment <code>X_t</code> and outcome <code>Y_t</code>. Compare controlling for today&apos;s <code>W_t</code> (M7 fix) vs. yesterday&apos;s <code>W_{'{t-1}'}</code> (M6 blanket <code>.shift(1)</code> bug).
            </p>
          </div>
          <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
            {liveData ? (
              <StatusBadge kind="actual" customLabel="Live M7 Python Engine (v7.0.1)" />
            ) : (
              <StatusBadge kind="synthetic" customLabel="Newly Generated Synthetic Experiment" />
            )}
          </div>
        </div>

        <div className="lab-split">
          <div className="card-subtle" style={{ display: 'grid', gap: '0.75rem' }}>
            <div style={{ fontSize: '0.8rem', fontWeight: 700 }}>Experiment Controls</div>

            <div>
              <div style={{ fontSize: '0.78rem', fontWeight: 650, marginBottom: '0.35rem' }}>
                Control Variable Timing
              </div>
              <div className="pill-row">
                {rows.map((r) => (
                  <button
                    key={r.key}
                    type="button"
                    className="choice-pill"
                    aria-pressed={mode === r.key}
                    onClick={() => setMode(r.key)}
                  >
                    {r.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="t6-rho" className="control-label">Confounder Persistence (ρ)</label>
                <span className="control-value">{rho.toFixed(2)} {rho === 0 ? '(iid)' : '(persistent)'}</span>
              </div>
              <input
                id="t6-rho"
                type="range"
                min={0}
                max={0.9}
                step={0.1}
                value={rho}
                onChange={(e) => setRho(parseFloat(e.target.value))}
              />
            </div>

            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="t6-n" className="control-label">Sample Size (N)</label>
                <span className="control-value">{n}</span>
              </div>
              <input
                id="t6-n"
                type="range"
                min={80}
                max={600}
                step={40}
                value={n}
                onChange={(e) => setN(Number(e.target.value))}
              />
            </div>

            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              <button type="button" className="btn btn-sm btn-primary" onClick={() => setSeed((s) => s + 1)}>
                <RefreshCw size={13} aria-hidden="true" /> New Sample (Seed #{seed + 1})
              </button>
              <button type="button" className="btn btn-sm" onClick={() => setShowTruth((v) => !v)}>
                {showTruth ? <EyeOff size={13} aria-hidden="true" /> : <Eye size={13} aria-hidden="true" />}
                {showTruth ? 'Hide Truth' : 'Reveal Truth (0.30)'}
              </button>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setSeed(42);
                  setN(320);
                  setRho(0.0);
                  setMode('lagged_m6_bug');
                  setShowTruth(true);
                }}
              >
                <RotateCcw size={13} aria-hidden="true" /> Reset
              </button>
            </div>
          </div>

          <div style={{ display: 'grid', gap: '0.9rem' }}>
            <div className="grid-3">
              <div className="metric-tile">
                <div className="metric-tile-label">Selected Estimate (β̂)</div>
                <div
                  className="metric-tile-value"
                  style={{ color: active.covers_truth ? 'var(--sci-validated)' : 'var(--sci-uncertain)' }}
                >
                  {formatNum(active.beta, 3)}
                </div>
              </div>
              <div className="metric-tile">
                <div className="metric-tile-label">95% Confidence Interval</div>
                <div className="mono" style={{ fontSize: '0.95rem', fontWeight: 700, marginTop: '0.35rem' }}>
                  {active.ci95 ? `[${formatNum(active.ci95[0], 2)}, ${formatNum(active.ci95[1], 2)}]` : '—'}
                </div>
              </div>
              <div className="metric-tile">
                <div className="metric-tile-label">Covers True Effect (0.30)?</div>
                <div
                  style={{
                    fontWeight: 700,
                    fontSize: '0.98rem',
                    marginTop: '0.3rem',
                    color: !showTruth ? 'var(--ink-muted)' : active.covers_truth ? 'var(--sci-validated)' : 'var(--sci-uncertain)',
                  }}
                >
                  {!showTruth ? 'Hidden' : active.covers_truth ? '✓ YES — Accurate!' : '✗ NO — Severely Biased!'}
                </div>
              </div>
            </div>

            <svg
              role="img"
              aria-label="Comparison of estimated causal effects across no control, lagged control, and contemporaneous control"
              viewBox={`0 0 ${W} ${H}`}
              style={{ width: '100%', height: 'auto', background: '#fcfbf9', border: '1px solid var(--border-subtle)', borderRadius: 12 }}
            >
              <title>Control Timing Comparison Chart</title>
              {[0.0, 0.3, 0.6, 0.9, 1.2].map((tk) => (
                <g key={tk}>
                  <line x1={xS(tk)} y1="18" x2={xS(tk)} y2={H - 26} stroke="#e5e0d5" />
                  <text x={xS(tk)} y={H - 9} textAnchor="middle" fontSize="10" fill="#64748b" fontFamily="JetBrains Mono, monospace">
                    {tk.toFixed(1)}
                  </text>
                </g>
              ))}
              {showTruth && (
                <>
                  <line x1={xS(0.3)} y1="12" x2={xS(0.3)} y2={H - 24} stroke="#059669" strokeWidth="2.4" strokeDasharray="5 3" />
                  <text x={xS(0.3) + 4} y="16" fontSize="10" fontWeight="700" fill="#047857">
                    True Causal Effect = 0.30
                  </text>
                </>
              )}
              {rows.map((r, idx) => {
                const res = comp[r.key];
                const y = 48 + idx * 42;
                const isSel = mode === r.key;
                return (
                  <g key={r.key}>
                    <text x={padL - 10} y={y + 4} textAnchor="end" fontSize="11" fontWeight={isSel ? '700' : '500'} fill="#181a1f">
                      {r.label}
                    </text>
                    {res.ci95 && (
                      <line
                        x1={xS(res.ci95[0])}
                        y1={y}
                        x2={xS(res.ci95[1])}
                        y2={y}
                        stroke={r.color}
                        strokeWidth={isSel ? 5 : 3}
                        strokeLinecap="round"
                        opacity={isSel ? 1 : 0.65}
                      />
                    )}
                    <circle cx={xS(res.beta)} cy={y} r={isSel ? 6.5 : 5} fill={r.color} stroke="#ffffff" strokeWidth="2" />
                    <text x={xS(res.beta) + 10} y={y + 4} fontSize="10.5" fontFamily="JetBrains Mono, monospace" fontWeight="700" fill={r.color}>
                      {res.beta.toFixed(2)}
                    </text>
                  </g>
                );
              })}
            </svg>

            {liveData && (
              <div style={{ fontSize: '0.78rem', color: 'var(--sci-validated)', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <Cpu size={14} aria-hidden="true" />
                Computed live by actual Milestone 7 Python <code>estimate_backdoor_ols()</code> (commit {liveData.git_commit}, {active.estimator}).
                {loadingLive ? ' Updating...' : ''}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Clearly Separated Historical Fixed-Seed Report */}
      <div className="card" style={{ background: '#fbfaf7' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.65rem' }}>
          <h3>Historical Fixed-Seed Project Evidence (Imported Directly from Repository)</h3>
          <StatusBadge kind="historical" customLabel="Historical Developer Regression (m7_fixed_regression_comparison.json)" />
        </div>
        <p style={{ fontSize: '0.86rem', color: 'var(--ink-secondary)', marginBottom: '0.75rem' }}>
          The interactive lab above generates fresh samples for learning. Below are the <strong>exact historical numbers</strong> recorded in the Formal Economics repository (30 replications per cell, identical seeds, true β = 0.30, commit <code>{RESEARCH_SNAPSHOT.repository.commit_short}</code>):
        </p>
        <div className="data-table-wrap">
          <table className="sci-table">
            <caption>Milestone 6 (v6.1.0) vs. Milestone 7 (v7.0.1) Backdoor Control-Timing Comparison</caption>
            <thead>
              <tr>
                <th scope="col">Confounder Regime</th>
                <th scope="col">True β</th>
                <th scope="col">M6 Mean β̂ (Lag Bug)</th>
                <th scope="col">M6 95% CI Coverage</th>
                <th scope="col">M7 Mean β̂ (TimingSpec Fix)</th>
                <th scope="col">M7 95% CI Coverage</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>iid Confounder (ρ = 0.0)</td>
                <td className="mono">{hist.iid_confounder.true_beta.toFixed(2)}</td>
                <td className="mono" style={{ color: 'var(--sci-uncertain)', fontWeight: 700 }}>{hist.iid_confounder.m6.mean_beta.toFixed(4)}</td>
                <td className="mono" style={{ color: 'var(--sci-uncertain)', fontWeight: 700 }}>{formatPct(hist.iid_confounder.m6.ci95_coverage)}</td>
                <td className="mono" style={{ color: 'var(--sci-validated)', fontWeight: 700 }}>{hist.iid_confounder.m7.mean_beta.toFixed(4)}</td>
                <td className="mono" style={{ color: 'var(--sci-validated)', fontWeight: 700 }}>{formatPct(hist.iid_confounder.m7.ci95_coverage)}</td>
              </tr>
              <tr>
                <td>Persistent Confounder (ρ = 0.9)</td>
                <td className="mono">{hist['persistent_rho0.9'].true_beta.toFixed(2)}</td>
                <td className="mono" style={{ color: 'var(--sci-uncertain)', fontWeight: 700 }}>{hist['persistent_rho0.9'].m6.mean_beta.toFixed(4)}</td>
                <td className="mono" style={{ color: 'var(--sci-uncertain)', fontWeight: 700 }}>{formatPct(hist['persistent_rho0.9'].m6.ci95_coverage)}</td>
                <td className="mono" style={{ color: 'var(--sci-validated)', fontWeight: 700 }}>{hist['persistent_rho0.9'].m7.mean_beta.toFixed(4)}</td>
                <td className="mono" style={{ color: 'var(--sci-validated)', fontWeight: 700 }}>{formatPct(hist['persistent_rho0.9'].m7.ci95_coverage)}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export function Lesson6({ depth, onSelectLesson, onOpenGlossary, m7Health }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={6}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          In Milestone 6, Formal Economics had sophisticated causal graphs, robust standard errors, and assumption tests — yet on a textbook problem where the true causal effect was <strong>0.30</strong>, the engine estimated <strong>1.02</strong> and missed the true answer in <strong>100% of runs</strong>! What went wrong? A single line of code applied <code>.shift(1)</code> to every control variable, accidentally controlling for <em>yesterday&apos;s</em> confounder instead of <em>today&apos;s</em>.
        </p>
      }
      thinkPrompt={{
        question: 'If today’s storm (W_t) affects both umbrella sales (X_t) and traffic delays (Y_t), what happens if you control for YESTERDAY’s weather (W_{t-1}) instead of today’s?',
        options: [
          'Yesterday’s weather works just as well as today’s',
          'Today’s storm stays completely unadjusted (when storms are independent), leaving full bias!',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Exactly!</strong> When weather is independent day to day (ρ = 0), controlling for yesterday&apos;s weather does zero adjustment — leaving the exact same massive bias as having no control at all! Test both ρ = 0 and ρ = 0.9 below.
            </span>
          ) : (
            <span>
              <strong>Try it in the lab below!</strong> Notice that with ρ = 0, the red <em>Lagged Control (M6 Bug)</em> bar lands right on top of the orange <em>No Control</em> bar — nowhere near the true 0.30!
            </span>
          ),
      }}
      interactiveLab={<TimingFailureLab m7Health={m7Health} />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          In econometrics, people often lag controls out of habit to avoid &ldquo;reverse causation.&rdquo; But if a <GlossaryTerm id="confounder" onOpenGlossary={onOpenGlossary}>confounder</GlossaryTerm> operates contemporaneously (<code>W_t → X_t</code> and <code>W_t → Y_t</code>), a blanket 1-period lag leaves the contemporaneous shock <code>W_t</code> completely unblocked. Even when <code>W_t</code> is persistent (<code>ρ = 0.9</code>), the innovation <code>W_t − 0.9·W_(t-1)</code> still leaks through and biases the estimate from 0.30 to ~0.57 while triggering 93% false placebo alarms!
        </p>
      }
      scientificConcept={{
        name: 'Explicit Variable Timing Specification (`TimingSpec`)',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            Every variable in a causal model has a timestamp role: <strong>contemporaneous</strong> (happens at the same time), <strong>lagged</strong> (happened earlier), <strong>post-treatment/mediator</strong> (happens after the cause), or <strong>feedback</strong>. Guessing timestamps with a blanket shortcut breaks even the fanciest statistics.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            Claude&apos;s independent Milestone 6 sealed review caught this defect (`A8` CI coverage dropped to 74.8% and `A9` false contradiction hit 27.9%). Milestone 7 replaced blanket lagging with <code>TimingSpec</code>&apos;s 11 explicit roles — and explicitly returns <code>UNSUPPORTED_DESIGN_OR_ESTIMAND</code> for time-varying treatment-confounder feedback rather than silently running biased static OLS.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            See <code>research/milestone-7/src/m7/identification/timing.py</code> and <code>m7/estimation/estimators.py</code>. Verified to match <code>statsmodels.OLS(..., cov_type=&quot;HC3&quot;)</code> and <code>linearmodels.IV2SLS</code> within <code>&lt; 10⁻³</code>.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Milestone 7&apos;s <code>TimingSpec</code> forces every control column to declare its exact lag and rejects <code>POST_TREATMENT</code>, <code>MEDIATOR</code>, and <code>COLLIDER</code> variables before estimation even runs.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          On the fixed M6-vs-M7 regression comparison (`m7_fixed_regression_comparison.json`), mean β̂ improved from <code>1.0181</code> (0% coverage) to <code>0.3048</code> (100% coverage) for iid confounders, and from <code>0.5719</code> (93.3% false contradiction) to <code>0.2994</code> (0% false contradiction) for ρ = 0.9.
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          Awaiting Claude&apos;s independent Milestone 7 blind suite. Also, dynamic time-varying treatment-confounder feedback (g-methods / MSMs) is honestly flagged <code>UNSUPPORTED_DESIGN</code> rather than yet estimated.
        </p>
      }
    />
  );
}
