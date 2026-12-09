import React, { useMemo, useState } from 'react';
import { Play, RefreshCw, RotateCcw } from 'lucide-react';
import { DepthLevel, GlossaryTerm, LessonScaffold, StatusBadge } from '../components/EpistemicUI';
import { formatNum, iv2slsWithAR, makeNormalRng, simpleOls } from '../utils/simMath';
import { RESEARCH_SNAPSHOT } from '../data/projectData';

interface LessonProps {
  depth: DepthLevel;
  onSelectLesson: (id: number) => void;
  onOpenGlossary: (termId: string) => void;
}

/* ============================================================================
   LESSON 7: WHAT DOES UNCERTAINTY MEAN? (Sampling, Coverage, Power & TOST)
   ============================================================================ */

interface SampleRun {
  id: number;
  est: number;
  ci95: [number, number];
  ci90: [number, number];
  covers: boolean;
  significant: boolean;
  tostNegligible: boolean;
}

function drawUncertaintySample(
  runId: number,
  trueBeta: number,
  n: number,
  measError: number,
  sesoi: number
): SampleRun {
  const rng = makeNormalRng(runId * 7919 + Math.round(trueBeta * 1000) + n * 17);
  const xs: number[] = [];
  const ys: number[] = [];
  for (let i = 0; i < n; i++) {
    const xTrue = rng();
    const xObs = xTrue + measError * rng(); // classical measurement error attenuates slope!
    const y = trueBeta * xTrue + 1.15 * rng();
    xs.push(xObs);
    ys.push(y);
  }
  const reg = simpleOls(xs, ys);
  const ci90: [number, number] = [reg.slope - 1.645 * reg.se, reg.slope + 1.645 * reg.se];
  const covers = reg.ci95[0] <= trueBeta && trueBeta <= reg.ci95[1];
  const significant = reg.ci95[0] > 0 || reg.ci95[1] < 0;
  const tostNegligible = ci90[0] >= -sesoi && ci90[1] <= sesoi;
  return {
    id: runId,
    est: reg.slope,
    ci95: reg.ci95,
    ci90,
    covers,
    significant,
    tostNegligible,
  };
}

function UncertaintyLab() {
  const [trueBeta, setTrueBeta] = useState(0.25);
  const [n, setN] = useState(80);
  const [measError, setMeasError] = useState(0.0);
  const [sesoi, setSesoi] = useState(0.15);
  const [runCount, setRunCount] = useState(20);
  const [seedOffset, setSeedOffset] = useState(1);

  const runs = useMemo(() => {
    const arr: SampleRun[] = [];
    for (let i = 0; i < runCount; i++) {
      arr.push(drawUncertaintySample(seedOffset + i, trueBeta, n, measError, sesoi));
    }
    return arr;
  }, [runCount, seedOffset, trueBeta, n, measError, sesoi]);

  const covRate = runs.filter((r) => r.covers).length / Math.max(1, runs.length);
  const sigRate = runs.filter((r) => r.significant).length / Math.max(1, runs.length);
  const tostRate = runs.filter((r) => r.tostNegligible).length / Math.max(1, runs.length);

  const W = 520;
  const H = Math.max(180, Math.min(340, 44 + runs.length * 9));
  const padL = 36;
  const padR = 18;
  const xS = (v: number) => padL + ((Math.max(-0.8, Math.min(1.2, v)) + 0.8) / 2.0) * (W - padL - padR);

  return (
    <div className="lab-panel">
      <div className="lab-header">
        <div>
          <h3 style={{ marginBottom: '0.25rem' }}>Repeated-Experiments Uncertainty &amp; TOST Equivalence Lab</h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
            Every horizontal bar below is one independent sample drawn from the SAME hidden truth. Watch how estimates bounce around, how often 95% CIs capture truth, and what happens when you add measurement error or shrink sample size!
          </p>
        </div>
        <StatusBadge kind="synthetic" customLabel="Repeated Synthetic Sampling" />
      </div>

      <div className="lab-split">
        <div className="card-subtle" style={{ display: 'grid', gap: '0.7rem' }}>
          <div className="control-group" style={{ marginBottom: 0 }}>
            <div className="control-label-row">
              <label htmlFor="u-beta" className="control-label">Known True Effect (β)</label>
              <span className="control-value">{trueBeta.toFixed(2)}</span>
            </div>
            <input id="u-beta" type="range" min={0} max={0.7} step={0.05} value={trueBeta} onChange={(e) => setTrueBeta(parseFloat(e.target.value))} />
          </div>

          <div className="control-group" style={{ marginBottom: 0 }}>
            <div className="control-label-row">
              <label htmlFor="u-n" className="control-label">Sample Size per Experiment (N)</label>
              <span className="control-value">{n}</span>
            </div>
            <input id="u-n" type="range" min={25} max={400} step={25} value={n} onChange={(e) => setN(Number(e.target.value))} />
          </div>

          <div className="control-group" style={{ marginBottom: 0 }}>
            <div className="control-label-row">
              <label htmlFor="u-me" className="control-label">Measurement Error on X</label>
              <span className="control-value">{measError.toFixed(2)}</span>
            </div>
            <input id="u-me" type="range" min={0} max={1.2} step={0.1} value={measError} onChange={(e) => setMeasError(parseFloat(e.target.value))} />
          </div>

          <div className="control-group" style={{ marginBottom: 0 }}>
            <div className="control-label-row">
              <label htmlFor="u-sesoi" className="control-label">TOST &ldquo;Practically Zero&rdquo; Zone (±)</label>
              <span className="control-value">±{sesoi.toFixed(2)}</span>
            </div>
            <input id="u-sesoi" type="range" min={0.05} max={0.35} step={0.05} value={sesoi} onChange={(e) => setSesoi(parseFloat(e.target.value))} />
          </div>

          <div className="pill-row">
            <button type="button" className="btn btn-sm btn-primary" onClick={() => setRunCount((c) => Math.min(35, c + 1))}>
              <Play size={13} aria-hidden="true" /> +1 Sample
            </button>
            <button type="button" className="btn btn-sm" onClick={() => setRunCount(30)}>
              Show 30 Samples
            </button>
            <button type="button" className="btn btn-sm" onClick={() => setSeedOffset((s) => s + 37)}>
              <RefreshCw size={13} aria-hidden="true" /> Fresh Batch
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                setTrueBeta(0.25);
                setN(80);
                setMeasError(0.0);
                setSesoi(0.15);
                setRunCount(20);
              }}
            >
              <RotateCcw size={13} aria-hidden="true" /> Reset
            </button>
          </div>

          <div style={{ fontSize: '0.8rem', color: 'var(--ink-secondary)' }}>
            <strong>Try this:</strong> Set <em>True Effect = 0.00</em> and <em>N = 25</em> vs <em>N = 350</em>. Only at high N do intervals shrink inside the blue TOST zone so you can honestly call the effect negligible!
          </div>
        </div>

        <div style={{ display: 'grid', gap: '0.85rem' }}>
          <div className="grid-3">
            <div className="metric-tile">
              <div className="metric-tile-label">95% CI Coverage Rate</div>
              <div className="metric-tile-value" style={{ color: covRate >= 0.85 ? 'var(--sci-validated)' : 'var(--sci-uncertain)' }}>
                {(covRate * 100).toFixed(0)}%
              </div>
              <div style={{ fontSize: '0.73rem', color: 'var(--ink-muted)' }}>Target ~95% (drops under meas. error)</div>
            </div>
            <div className="metric-tile">
              <div className="metric-tile-label">Statistically Significant</div>
              <div className="metric-tile-value" style={{ color: 'var(--sci-observation)' }}>
                {(sigRate * 100).toFixed(0)}%
              </div>
              <div style={{ fontSize: '0.73rem', color: 'var(--ink-muted)' }}>{trueBeta > 0 ? 'Empirical Statistical Power' : 'False Positive Rate (~5%)'}</div>
            </div>
            <div className="metric-tile">
              <div className="metric-tile-label">TOST Negligible Confirmed</div>
              <div className="metric-tile-value" style={{ color: 'var(--sci-math)' }}>
                {(tostRate * 100).toFixed(0)}%
              </div>
              <div style={{ fontSize: '0.73rem', color: 'var(--ink-muted)' }}>90% CI fits inside ±{sesoi.toFixed(2)}</div>
            </div>
          </div>

          <svg
            role="img"
            aria-label={`Stack of ${runs.length} 95% confidence intervals around true effect ${trueBeta}`}
            viewBox={`0 0 ${W} ${H}`}
            style={{ width: '100%', height: 'auto', background: '#fcfbf9', border: '1px solid var(--border-subtle)', borderRadius: 12 }}
          >
            <title>Repeated Experiment 95% Confidence Interval Stack</title>
            {/* TOST equivalence band */}
            <rect
              x={xS(-sesoi)}
              y="22"
              width={Math.max(2, xS(sesoi) - xS(-sesoi))}
              height={H - 46}
              fill="#ede9fe"
              opacity="0.7"
            />
            <text x={xS(0)} y="15" textAnchor="middle" fontSize="9.5" fill="#5b21b6" fontWeight="700">
              TOST ±{sesoi.toFixed(2)}
            </text>

            {/* Zero line */}
            <line x1={xS(0)} y1="22" x2={xS(0)} y2={H - 24} stroke="#94a3b8" strokeDasharray="3 3" />

            {/* True beta line */}
            <line x1={xS(trueBeta)} y1="22" x2={xS(trueBeta)} y2={H - 24} stroke="#047857" strokeWidth="2.2" />
            <text x={xS(trueBeta) + 4} y="34" fontSize="9.5" fill="#047857" fontWeight="700">
              Truth = {trueBeta.toFixed(2)}
            </text>

            {[-0.5, 0, 0.5, 1.0].map((tk) => (
              <text key={tk} x={xS(tk)} y={H - 7} textAnchor="middle" fontSize="9.5" fill="#64748b" fontFamily="JetBrains Mono, monospace">
                {tk.toFixed(1)}
              </text>
            ))}

            {runs.map((r, idx) => {
              const y = 40 + idx * ((H - 68) / Math.max(1, runs.length));
              const col = r.covers ? '#059669' : '#dc2626';
              return (
                <g key={r.id}>
                  <line x1={xS(r.ci95[0])} y1={y} x2={xS(r.ci95[1])} y2={y} stroke={col} strokeWidth="2.2" strokeLinecap="round" />
                  <circle cx={xS(r.est)} cy={y} r="2.8" fill={col} />
                </g>
              );
            })}
          </svg>

          <div className="callout callout-math" style={{ fontSize: '0.85rem' }}>
            {measError > 0.25 ? (
              <span>
                <strong>Measurement Error Alert:</strong> Noise in measuring <code>X</code> shrinks your slope toward zero (<em>attenuation bias</em>) — notice how CI coverage plunges below 95%!
              </span>
            ) : trueBeta > 0 && sigRate < 0.7 ? (
              <span>
                <strong>Low Power Warning:</strong> A real effect of +{trueBeta.toFixed(2)} exists, yet {(100 - sigRate * 100).toFixed(0)}% of samples failed to reach statistical significance! Calling those misses &ldquo;zero effect&rdquo; would be a serious mistake.
              </span>
            ) : (
              <span>
                <strong>Green bars</strong> contain the true value; <strong>coral bars</strong> miss by pure sampling chance (expected ~5% of the time for a calibrated 95% CI).
              </span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export function Lesson7({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={7}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          Economists often announce: &ldquo;We found no statistically significant effect of X on Y — therefore X does not cause Y!&rdquo; That leap is one of the most frequent logical errors in science. Failing to see a faint star through a blurry telescope does not prove the sky is empty.
        </p>
      }
      thinkPrompt={{
        question: 'If an estimate is +0.12 with a wide 95% confidence interval of [−0.20, +0.44], what can you truthfully conclude?',
        options: [
          'The true effect is proven to be zero',
          'The data are too noisy to tell whether the effect is zero, small, or fairly large',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Exactly right!</strong> The interval spans both 0 and +0.44. To claim an effect is practically zero, you need a tight interval inside a pre-specified equivalence bound (<GlossaryTerm id="tost" onOpenGlossary={onOpenGlossary}>TOST</GlossaryTerm>).
            </span>
          ) : (
            <span>
              <strong>Classic statistical trap!</strong> Formal Economics Milestone 5 fell into this exact trap (calling core CPI &ldquo;= 0&rdquo; on wide CIs). Explore why in the simulator below.
            </span>
          ),
      }}
      interactiveLab={<UncertaintyLab />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          Every finite dataset contains random <GlossaryTerm id="confidence-interval" onOpenGlossary={onOpenGlossary}>sampling variability</GlossaryTerm>. When sample size <code>N</code> is small (macroeconomics has only ~100–250 quarterly observations!), statistical power is low — so real effects routinely cross zero. Only <GlossaryTerm id="tost" onOpenGlossary={onOpenGlossary}>equivalence testing (TOST)</GlossaryTerm> can positively support a negligible effect.
        </p>
      }
      scientificConcept={{
        name: 'Coverage, Power, Attenuation & TOST Equivalence',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            <strong>Uncertainty</strong> is not a failure — it is honest reporting of what the data can and cannot rule out. Always ask two separate questions: (1) Could the effect be zero? (2) Could the effect still be economically large?
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            In Milestone 5&apos;s review, Claude found that the engine mislabeled small real effects as <code>REFUTED</code> 6/10 times and called wide core-CPI intervals &ldquo;zero.&rdquo; Milestone 6 introduced TOST (validated 29/30 with 0/135 false negligibility), and Milestone 7 made TOST a non-bypassable structural requirement inside <code>ScientificVerdict</code>.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            Milestone 7 computes Student-t calibrated HC3 / Newey–West HAC intervals and requires explicit raw-unit <code>sesoi_raw</code> bounds for <code>PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY</code> (<code>tost_equivalence_test()</code> in <code>estimators.py</code>).
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Attempting to label an insignificant estimate &ldquo;practically negligible&rdquo; without a passing TOST test raises a hard <code>WarrantViolationError</code> in Milestone 7.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          TOST equivalence testing independently validated in M6 (`A2`: 0% false negligible, `A3`: 96.7% true negligible); structurally enforced in M7.
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          Choosing the economic &ldquo;smallest effect size of interest&rdquo; (SESOI) is a domain judgment, and under severe measurement attenuation (`rel=0.3`), finite-sample Wald CIs can still under-cover (disclosed at 83.3% in M7 `T4`).
        </p>
      }
    />
  );
}

/* ============================================================================
   LESSON 8: THE INSTRUMENTAL VARIABLE PROBLEM (Intuitive + Oil Market IV Lab)
   ============================================================================ */

function InstrumentalVariableLab() {
  const [context, setContext] = useState<'oil' | 'intuitive'>('oil');
  const [ivStrength, setIvStrength] = useState(0.55); // first-stage pi
  const [directViolation, setDirectViolation] = useState(0.0); // Z -> Y exclusion break!
  const [confounding, setConfounding] = useState(0.9); // U -> X, Y
  const [measQuality, setMeasQuality] = useState(1.0); // 1.0 = clean, 0.4 = noisy
  const [n, setN] = useState(300);
  const [seed, setSeed] = useState(8);

  const trueBeta = context === 'oil' ? 0.40 : 0.50;

  const sim = useMemo(() => {
    const rng = makeNormalRng(seed * 997 + (context === 'oil' ? 1 : 99));
    const zs: number[] = [];
    const xs: number[] = [];
    const ys: number[] = [];
    const measNoiseSd = Math.sqrt(Math.max(0, 1 / Math.max(0.2, measQuality) - 1));

    for (let i = 0; i < n; i++) {
      const z = rng();
      const u = rng();
      const xTrue = ivStrength * z + confounding * u + 0.7 * rng();
      const xObs = xTrue + measNoiseSd * rng();
      // Notice: directViolation breaks exclusion restriction (Z -> Y directly!)
      const y = trueBeta * xTrue + directViolation * z + confounding * u + 0.85 * rng();
      zs.push(z);
      xs.push(xObs);
      ys.push(y);
    }

    const ols = simpleOls(xs, ys);
    const iv = iv2slsWithAR(zs, xs, ys);
    return { ols, iv };
  }, [seed, context, ivStrength, directViolation, confounding, measQuality, n, trueBeta]);

  const kaenzig = RESEARCH_SNAPSHOT.m7_oil.proxy_svar_specifications.baseline_1974_2017;
  const lpiv = RESEARCH_SNAPSHOT.m7_oil.lp_iv_cpi_12m;

  const isWeak = sim.iv.firstStageF < 10;
  const isInvalid = Math.abs(directViolation) > 0.05;

  const labels =
    context === 'oil'
      ? { z: 'OPEC Supply News (Z)', x: 'Real Oil Price (X)', y: 'US Headline CPI (Y)', u: 'Global Demand Boom (U)' }
      : { z: 'Random Transit Voucher (Z)', x: 'Subway Commuting (X)', y: 'Traffic Delay (Y)', u: 'City Rush-Hour Surge (U)' };

  return (
    <div style={{ display: 'grid', gap: '1.15rem' }}>
      <div className="lab-panel">
        <div className="lab-header">
          <div>
            <h3 style={{ marginBottom: '0.25rem' }}>Interactive Instrumental Variable &amp; Weak vs. Invalid IV Lab</h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
              Adjust instrument strength vs. direct exclusion violations to see why a <strong>weak</strong> instrument causes wide honest uncertainty (Anderson–Rubin sets), whereas an <strong>invalid</strong> instrument silently biases 2SLS!
            </p>
          </div>
          <StatusBadge kind="synthetic" customLabel="Synthetic IV Simulator" />
        </div>

        <div className="pill-row" style={{ marginBottom: '1rem' }}>
          <button type="button" className="choice-pill" aria-pressed={context === 'intuitive'} onClick={() => setContext('intuitive')}>
            Intuitive Example (Transit Voucher)
          </button>
          <button type="button" className="choice-pill" aria-pressed={context === 'oil'} onClick={() => setContext('oil')}>
            Formal Economics Oil-Market Research (OPEC → Oil → CPI)
          </button>
        </div>

        <div className="lab-split">
          <div className="card-subtle" style={{ display: 'grid', gap: '0.68rem' }}>
            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="iv-str" className="control-label">Instrument Strength (Z → X)</label>
                <span className="control-value">{ivStrength.toFixed(2)}</span>
              </div>
              <input id="iv-str" type="range" min={0.05} max={1.0} step={0.05} value={ivStrength} onChange={(e) => setIvStrength(parseFloat(e.target.value))} />
            </div>

            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="iv-viol" className="control-label">Direct Violation (Z → Y Exclusion Break!)</label>
                <span className="control-value" style={{ color: isInvalid ? 'var(--sci-uncertain)' : undefined }}>
                  {directViolation >= 0 ? `+${directViolation.toFixed(2)}` : directViolation.toFixed(2)}
                </span>
              </div>
              <input id="iv-viol" type="range" min={-0.4} max={0.4} step={0.05} value={directViolation} onChange={(e) => setDirectViolation(parseFloat(e.target.value))} />
            </div>

            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="iv-conf" className="control-label">Hidden Confounding (U → X, Y)</label>
                <span className="control-value">{confounding.toFixed(2)}</span>
              </div>
              <input id="iv-conf" type="range" min={0} max={1.5} step={0.1} value={confounding} onChange={(e) => setConfounding(parseFloat(e.target.value))} />
            </div>

            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="iv-meas" className="control-label">Measurement Quality of X</label>
                <span className="control-value">{Math.round(measQuality * 100)}%</span>
              </div>
              <input id="iv-meas" type="range" min={0.35} max={1.0} step={0.05} value={measQuality} onChange={(e) => setMeasQuality(parseFloat(e.target.value))} />
            </div>

            <div className="control-group" style={{ marginBottom: 0 }}>
              <div className="control-label-row">
                <label htmlFor="iv-n" className="control-label">Sample Size (N)</label>
                <span className="control-value">{n}</span>
              </div>
              <input id="iv-n" type="range" min={80} max={600} step={40} value={n} onChange={(e) => setN(Number(e.target.value))} />
            </div>

            <div style={{ display: 'flex', gap: '0.45rem', flexWrap: 'wrap' }}>
              <button type="button" className="btn btn-sm" onClick={() => { setIvStrength(0.14); setDirectViolation(0); }}>
                Demo: Weak Valid IV
              </button>
              <button type="button" className="btn btn-sm" onClick={() => { setIvStrength(0.6); setDirectViolation(0.3); }}>
                Demo: Strong INVALID IV
              </button>
              <button type="button" className="btn btn-sm" onClick={() => setSeed((s) => s + 1)}>
                <RefreshCw size={13} aria-hidden="true" /> Reseed
              </button>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  setIvStrength(0.55);
                  setDirectViolation(0.0);
                  setConfounding(0.9);
                  setMeasQuality(1.0);
                  setN(300);
                }}
              >
                <RotateCcw size={13} aria-hidden="true" /> Reset
              </button>
            </div>
          </div>

          <div style={{ display: 'grid', gap: '0.85rem' }}>
            {/* 4-node IV DAG */}
            <svg
              role="img"
              aria-label={`Instrumental variable diagram: ${labels.z} to ${labels.x} to ${labels.y} with confounder ${labels.u}`}
              viewBox="0 0 480 155"
              style={{ width: '100%', height: 'auto', background: '#fcfbf9', border: '1px solid var(--border-subtle)', borderRadius: 12 }}
            >
              <title>Instrumental Variable Causal Graph</title>
              <defs>
                <marker id="iv-a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569" />
                </marker>
                <marker id="iv-r" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#dc2626" />
                </marker>
              </defs>
              {/* Z -> X */}
              <line x1="128" y1="96" x2="180" y2="96" stroke={isWeak ? '#d97706' : '#059669'} strokeWidth={isWeak ? 1.5 : 3} className="causal-flow" markerEnd="url(#iv-a)" />
              {/* X -> Y */}
              <line x1="300" y1="96" x2="350" y2="96" stroke="#1d4ed8" strokeWidth="2.8" className="causal-flow" markerEnd="url(#iv-a)" />
              {/* U -> X, U -> Y */}
              {confounding > 0.05 && (
                <>
                  <line x1="295" y1="42" x2="255" y2="74" stroke="#d97706" strokeWidth="2" strokeDasharray="4 3" markerEnd="url(#iv-a)" />
                  <line x1="335" y1="42" x2="395" y2="74" stroke="#d97706" strokeWidth="2" strokeDasharray="4 3" markerEnd="url(#iv-a)" />
                </>
              )}
              {/* Direct violation Z -> Y */}
              {isInvalid && (
                <path d="M 75 118 Q 240 162 405 118" fill="none" stroke="#dc2626" strokeWidth="2.8" className="causal-flow" markerEnd="url(#iv-r)" />
              )}

              <g transform="translate(315, 26)">
                <rect x="-78" y="-16" width="156" height="32" rx="16" fill="#fef3c7" stroke="#d97706" strokeWidth="1.6" />
                <text x="0" y="4" textAnchor="middle" fontSize="9.8" fontWeight="700" fill="#181a1f">{labels.u}</text>
              </g>
              <g transform="translate(70, 96)">
                <rect x="-58" y="-20" width="116" height="40" rx="10" fill="#d1fae5" stroke="#059669" strokeWidth="2" />
                <text x="0" y="4" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#047857">{labels.z}</text>
              </g>
              <g transform="translate(240, 96)">
                <rect x="-58" y="-20" width="116" height="40" rx="10" fill="#dbeafe" stroke="#2563eb" strokeWidth="2" />
                <text x="0" y="4" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#1d4ed8">{labels.x}</text>
              </g>
              <g transform="translate(410, 96)">
                <rect x="-58" y="-20" width="116" height="40" rx="10" fill="#ede9fe" stroke="#7c3aed" strokeWidth="2" />
                <text x="0" y="4" textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#5b21b6">{labels.y}</text>
              </g>
            </svg>

            <div className="grid-4">
              <div className="metric-tile">
                <div className="metric-tile-label">True Effect</div>
                <div className="metric-tile-value" style={{ color: 'var(--sci-validated)' }}>+{trueBeta.toFixed(2)}</div>
              </div>
              <div className="metric-tile">
                <div className="metric-tile-label">Naive OLS</div>
                <div className="metric-tile-value" style={{ color: 'var(--sci-assumption)' }}>{formatNum(sim.ols.slope, 2)}</div>
              </div>
              <div className="metric-tile">
                <div className="metric-tile-label">2SLS IV Est.</div>
                <div className="metric-tile-value" style={{ color: isInvalid ? 'var(--sci-uncertain)' : 'var(--sci-observation)' }}>
                  {formatNum(sim.iv.betaIV, 2)}
                </div>
              </div>
              <div className="metric-tile">
                <div className="metric-tile-label">First-Stage F</div>
                <div className="metric-tile-value" style={{ color: isWeak ? 'var(--sci-assumption)' : 'var(--sci-validated)' }}>
                  {formatNum(sim.iv.firstStageF, 1)}
                </div>
              </div>
            </div>

            <div className="card-subtle" style={{ fontSize: '0.86rem' }}>
              <div>
                <strong>2SLS Standard 95% CI:</strong>{' '}
                <span className="mono">[{formatNum(sim.iv.ci95IV[0], 2)}, {formatNum(sim.iv.ci95IV[1], 2)}]</span>
              </div>
              <div style={{ marginTop: '0.3rem' }}>
                <strong>Exact Quadratic Anderson–Rubin (AR) 95% Set:</strong>{' '}
                <span className="mono" style={{ fontWeight: 700, color: sim.iv.arBounded ? 'var(--sci-math)' : 'var(--sci-assumption)' }}>
                  {sim.iv.arBounded && sim.iv.arInterval
                    ? `[${formatNum(sim.iv.arInterval[0], 2)}, ${formatNum(sim.iv.arInterval[1], 2)}]`
                    : 'UNBOUNDED (−∞, +∞) — Weak instrument cannot pin down effect!'}
                </span>
              </div>
            </div>

            <div className={`callout ${isInvalid ? 'callout-warning' : isWeak ? 'callout-assumption' : 'callout-validated'}`} style={{ fontSize: '0.85rem' }}>
              {isInvalid ? (
                <span>
                  <strong>INVALID INSTRUMENT (Silent Danger!):</strong> Notice First-Stage F is strong ({formatNum(sim.iv.firstStageF, 1)}), yet 2SLS is severely biased ({formatNum(sim.iv.betaIV, 2)} vs true +{trueBeta.toFixed(2)}) because <code>Z → Y</code> directly breaks the exclusion restriction — and with a single instrument, <strong>no statistical test on (Z, X, Y) can detect this!</strong>
                </span>
              ) : isWeak ? (
                <span>
                  <strong>WEAK (NOT INVALID!) INSTRUMENT:</strong> First-Stage F = {formatNum(sim.iv.firstStageF, 1)} &lt; 10. Milestone 6 mistakenly called this <code>CONTRADICTED</code>; Milestone 7 honestly reports <code>INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION</code> and hands you the exact Anderson–Rubin set!
                </span>
              ) : (
                <span>
                  <strong>Strong Valid IV (Conditional on Exclusion):</strong> Even with heavy confounding ({confounding.toFixed(1)}) and measurement noise on X, 2SLS isolates the unconfounded variation from Z and recovers the true +{trueBeta.toFixed(2)}!
                </span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Real Empirical Känzig (2021) Oil Study Panel */}
      <div className="card" style={{ background: '#fbfaf7' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.6rem' }}>
          <h3>Actual Project Empirical Oil Research (Imported from Milestone 7 Results)</h3>
          <StatusBadge kind="empirical" customLabel="Published Empirical / Approximate Känzig (2021) Replication" />
        </div>
        <div className="grid-3">
          <div className="metric-tile">
            <div className="metric-tile-label">Proxy-SVAR (1974–2017) CPI h=12M</div>
            <div className="metric-tile-value" style={{ color: 'var(--sci-observation)' }}>
              +{kaenzig.cpi.h12_estimate.toFixed(2)}%
            </div>
            <div style={{ fontSize: '0.77rem', color: 'var(--ink-secondary)' }}>
              Per +10% oil supply shock · Conv F = {kaenzig.f_stat_conventional.toFixed(1)}, HC1 F = {kaenzig.f_stat_hc1_robust.toFixed(1)}
            </div>
          </div>
          <div className="metric-tile">
            <div className="metric-tile-label">Monthly LP-IV 12M Audit (M7)</div>
            <div className="metric-tile-value" style={{ color: 'var(--sci-assumption)' }}>
              F_HAC = {lpiv.estimation.first_stage_f_robust.toFixed(2)}
            </div>
            <div style={{ fontSize: '0.77rem', color: 'var(--ink-secondary)' }}>
              AR 95% set: [{lpiv.estimation.ar_ci95.ar_ci[0].toFixed(3)}, {lpiv.estimation.ar_ci95.ar_ci[1].toFixed(3)}]
            </div>
          </div>
          <div className="metric-tile">
            <div className="metric-tile-label">M7 Warrant Verdict on LP-IV</div>
            <div className="mono" style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--sci-math)', marginTop: '0.25rem' }}>
              {lpiv.verdict_status}
            </div>
            <div style={{ fontSize: '0.76rem', color: 'var(--ink-secondary)', marginTop: '0.2rem' }}>
              Capped at {lpiv.effective_tier}; exposes 7 load-bearing assumptions!
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export function Lesson8({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={8}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          We cannot randomly double world oil prices in a laboratory to see what happens to US inflation. Instead, economists look for an outside &ldquo;nudge&rdquo; — like surprise OPEC oil-supply announcements — that moves oil prices for reasons separate from booming US consumer demand. That nudge is an <strong>instrumental variable</strong>.
        </p>
      }
      thinkPrompt={{
        question: 'Can a computer inspect your dataset alone and PROVE that an OPEC announcement only affects US inflation through oil prices (with zero direct effect on global expectations)?',
        options: [
          'Yes — a strong first-stage F-statistic proves the instrument is valid',
          'No — relevance (F-stat) is testable, but the exclusion restriction is fundamentally untestable in a single-instrument design',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Exactly right!</strong> Click <em>Demo: Strong INVALID IV</em> in the lab below to watch a strong F-statistic coexist with huge bias!
            </span>
          ) : (
            <span>
              <strong>One of the biggest pitfalls in applied economics!</strong> Relevance (<code>Z → X</code>) and exclusion (<code>Z ↛ Y</code> directly) are completely separate. Try both demos in the lab below.
            </span>
          ),
      }}
      interactiveLab={<InstrumentalVariableLab />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          An <GlossaryTerm id="instrument" onOpenGlossary={onOpenGlossary}>instrumental variable</GlossaryTerm> works by isolating the slice of variation in <code>X</code> triggered by <code>Z</code>. If that slice is tiny (<strong>weak IV</strong>), the ratio becomes noisy and requires weak-IV-robust <GlossaryTerm id="anderson-rubin" onOpenGlossary={onOpenGlossary}>Anderson–Rubin sets</GlossaryTerm>. If <code>Z</code> secretly affects <code>Y</code> directly (<strong>invalid IV</strong>), dividing by the first stage actually <em>amplifies</em> the bias!
        </p>
      }
      scientificConcept={{
        name: 'Weak vs. Invalid Instruments & Exact Quadratic AR Sets',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            Weakness means &ldquo;our magnifying glass is blurry&rdquo; — widen your uncertainty range honestly. Invalidity means &ldquo;our magnifying glass is warped&rdquo; — the estimate points to the wrong place even with huge data.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            Milestone 6 falsely labeled weak valid IVs (<code>F ≈ 4</code>) as <code>CONTRADICTED</code> 83.3% of the time. Milestone 7 separates <code>INSUFFICIENT_IDENTIFYING_VARIATION</code> from contradiction, dropping weak-IV false contradictions to 0.0% while reporting exact quadratic AR sets and Conley–Hansen–Rossi breakdown bounds (<code>γ* = 0.084</code> on Känzig LP-IV).
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            Implemented in <code>m7/estimation/estimators.py</code> (`anderson_rubin_confidence_set`, `conley_hansen_rossi_bounds`, `estimate_iv_2sls_and_ar`) and evaluated on Känzig (2021) oil-supply surprises in <code>m7/oil_dynamic/integration.py</code>.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Formal Economics reports BOTH conventional and HAC-robust <code>F</code>, computes exact quadratic AR sets, computes sensitivity breakdown values, and explicitly tags exclusion as unverified in every warrant.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          Independently confirmed Känzig (2021) approximate Proxy-SVAR replication (+0.42% headline CPI per +10% oil; IP −0.86% to −0.96%) and eliminated weak-IV false contradictions in M7 fixed tests (83.3% → 0.0%, awaiting blind review).
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          Whether OPEC announcements are completely free of global demand information remains an untestable exclusion assumption, and core CPI / post-2020 oil magnitudes remain statistically uncertain.
        </p>
      }
    />
  );
}
