import React, { useState } from 'react';
import { ArrowRight, Eye, FlaskConical, RotateCcw, ShieldAlert, ShieldCheck } from 'lucide-react';
import { LESSONS } from '../data/curriculum';
import { StatusBadge } from '../components/EpistemicUI';

/* ============================================================================
   INTERACTIVE BLIND-TEST GENERALIZATION GAME (Section 6)
   Demonstrates why tuning on familiar developer examples fails on hidden worlds!
   ============================================================================ */

interface ModelChoice {
  id: string;
  name: string;
  desc: string;
  familiarScore: number;
  blindValidScore: number;
  blindConfoundedFalseAlarms: number;
  verdict: string;
  passedBlind: boolean;
}

const BLIND_MODELS: ModelChoice[] = [
  {
    id: 'overfit_forecast',
    name: 'Model A: Tuned Forecast Matcher (Like M4)',
    desc: 'Tuned thresholds on familiar training economies: whenever deficits forecast inflation well, declare deficits the causal mechanism!',
    familiarScore: 94,
    blindValidScore: 58,
    blindConfoundedFalseAlarms: 72,
    verdict: 'COLLAPSED ON BLIND TEST: Scored 94% on familiar worlds, but fell for hidden confounders (72% false causal alarms) on unseen economies!',
    passedBlind: false,
  },
  {
    id: 'trust_assumptions',
    name: 'Model B: Blind-Trust Causal Estimator (Like M5/M6)',
    desc: 'Uses IV/backdoor equations whenever handed a design, trusts supplied assumptions, and flags any raw GoF failure as a missing mechanism.',
    familiarScore: 89,
    blindValidScore: 72,
    blindConfoundedFalseAlarms: 60,
    verdict: 'PARTIAL FAILURE ON BLIND TEST: Worked when assumptions held, but made 60% confident errors when hidden experiment assumptions failed!',
    passedBlind: false,
  },
  {
    id: 'disciplined_warrant',
    name: 'Model C: Disciplined Warrant & Abstention Design (M7 Goal)',
    desc: 'Checks timing & graph algebra, requires TOST for zero claims, tempers updates under assumption risk, and abstains when unidentified.',
    familiarScore: 84,
    blindValidScore: 91,
    blindConfoundedFalseAlarms: 4,
    verdict: 'SURVIVED BLIND STRESS TEST: Lower score on familiar worlds because it refused to overclaim — yet dramatically beat tuned models on hidden worlds!',
    passedBlind: true,
  },
];

export function BlindTestGame() {
  const [selectedId, setSelectedId] = useState<string>('overfit_forecast');
  const [phase, setPhase] = useState<'train' | 'blind'>('train');
  const [movedGoalpost, setMovedGoalpost] = useState(false);

  const model = BLIND_MODELS.find((m) => m.id === selectedId) ?? BLIND_MODELS[0];

  return (
    <div className="lab-panel">
      <div className="lab-header">
        <div>
          <h3 style={{ marginBottom: '0.25rem' }}>
            Interactive Blind-Test Game: Familiar Examples vs. Hidden Worlds
          </h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
            Step 1: Choose a model strategy and check its score on <strong>familiar developer worlds</strong>. Step 2: Hand your frozen model to an independent reviewer with <strong>hidden blind worlds</strong> you have never seen!
          </p>
        </div>
        <StatusBadge kind="illustration" customLabel="Educational Game (Grounded in M4–M6 Blind Results)" />
      </div>

      <div className="grid-3" style={{ marginBottom: '1rem' }}>
        {BLIND_MODELS.map((m) => {
          const active = m.id === selectedId;
          return (
            <button
              key={m.id}
              type="button"
              onClick={() => {
                setSelectedId(m.id);
                setPhase('train');
                setMovedGoalpost(false);
              }}
              style={{
                textAlign: 'left',
                padding: '0.9rem',
                borderRadius: 12,
                border: active ? '2px solid var(--bg-dark)' : '1px solid var(--border-subtle)',
                background: active ? '#f8f6f0' : '#ffffff',
                cursor: 'pointer',
              }}
            >
              <strong style={{ display: 'block', fontSize: '0.9rem', marginBottom: '0.35rem', color: 'var(--ink-primary)' }}>
                {m.name}
              </strong>
              <span style={{ fontSize: '0.8rem', color: 'var(--ink-secondary)', lineHeight: 1.45, display: 'block' }}>
                {m.desc}
              </span>
            </button>
          );
        })}
      </div>

      {/* Stage 1: Familiar Training Score */}
      <div className="grid-2" style={{ marginBottom: '1rem' }}>
        <div className="metric-tile">
          <div className="metric-tile-label">Score on Familiar Developer Worlds (Seen During Tuning)</div>
          <div className="metric-tile-value" style={{ color: 'var(--sci-observation)' }}>
            {model.familiarScore}%
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--ink-muted)' }}>
            Looks impressive! Notice Model A scores highest here (94%)!
          </div>
        </div>

        <div className="metric-tile" style={{ background: phase === 'blind' ? (model.passedBlind ? '#f0fdf7' : '#fef2f2') : 'var(--bg-subtle)' }}>
          <div className="metric-tile-label">Independent Reviewer&apos;s Hidden Blind Suite</div>
          {phase === 'train' ? (
            <div style={{ marginTop: '0.4rem' }}>
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setPhase('blind')}>
                <Eye size={14} aria-hidden="true" /> Submit Frozen Model to Blind Reviewer
              </button>
            </div>
          ) : (
            <>
              <div className="metric-tile-value" style={{ color: model.passedBlind ? 'var(--sci-validated)' : 'var(--sci-uncertain)' }}>
                {model.blindValidScore}% recovery · {model.blindConfoundedFalseAlarms}% false alarms
              </div>
              <div style={{ fontSize: '0.77rem', color: 'var(--ink-secondary)' }}>
                {movedGoalpost
                  ? '⚠ Post-hoc rule edit detected! Changing grading bars after seeing blind results invalidates the test!'
                  : model.passedBlind
                  ? 'Passed pre-registered blind bar!'
                  : 'Failed pre-registered blind bar!'}
              </div>
            </>
          )}
        </div>
      </div>

      {phase === 'blind' && (
        <div className={`callout ${model.passedBlind ? 'callout-validated' : 'callout-warning'}`} style={{ marginBottom: '0.85rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', fontWeight: 700, marginBottom: '0.25rem' }}>
            {model.passedBlind ? <ShieldCheck size={18} aria-hidden="true" /> : <ShieldAlert size={18} aria-hidden="true" />}
            Independent Blind Verdict
          </div>
          <p style={{ margin: 0, fontSize: '0.88rem' }}>{model.verdict}</p>
        </div>
      )}

      <div style={{ display: 'flex', gap: '0.55rem', flexWrap: 'wrap' }}>
        {phase === 'blind' && !model.passedBlind && (
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => setMovedGoalpost((v) => !v)}
          >
            {movedGoalpost ? 'Restore Pre-Registered Bar' : 'Temptation: Change Grading Rule After Seeing Results'}
          </button>
        )}
        <button
          type="button"
          className="btn btn-sm"
          onClick={() => {
            setSelectedId('overfit_forecast');
            setPhase('train');
            setMovedGoalpost(false);
          }}
        >
          <RotateCcw size={13} aria-hidden="true" /> Reset Game
        </button>
      </div>
    </div>
  );
}

export function ExperimentPage({
  onOpenLesson,
}: {
  onOpenLesson: (id: number) => void;
}) {
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '1.5rem' }}>
      <header className="card">
        <div className="mono" style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--sci-observation)', marginBottom: '0.35rem' }}>
          INTERACTIVE SANDBOX DIRECTORY
        </div>
        <h1 style={{ marginBottom: '0.5rem' }}>Experiment &amp; Test Your Intuition</h1>
        <p style={{ color: 'var(--ink-secondary)', maxWidth: 760, marginBottom: 0 }}>
          Want to skip straight to the simulations? Test your generalization intuition in the <strong>Blind-Test Game</strong> right here, or launch any of the 12 interactive laboratories directly.
        </p>
      </header>

      <BlindTestGame />

      <section className="card">
        <h2 style={{ marginBottom: '0.35rem' }}>All 12 Interactive Laboratories</h2>
        <p style={{ color: 'var(--ink-secondary)', fontSize: '0.9rem', marginBottom: '1rem' }}>
          Labs marked <strong>Flagship</strong> feature full multi-stage simulations or direct integration with the Milestone 7 Python research engine.
        </p>
        <div className="grid-3">
          {LESSONS.map((l) => (
            <div
              key={l.id}
              className="card-subtle"
              style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between', gap: '0.65rem', background: '#ffffff' }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem' }}>
                  <span className="mono" style={{ fontSize: '0.73rem', fontWeight: 700, color: 'var(--ink-muted)' }}>
                    LAB {l.id} · {l.shortPart}
                  </span>
                  <StatusBadge kind={l.primaryStatus} />
                </div>
                <h3 style={{ fontSize: '1rem', marginBottom: '0.3rem' }}>{l.title}</h3>
                <p style={{ fontSize: '0.84rem', color: 'var(--ink-secondary)', margin: 0 }}>{l.question}</p>
              </div>
              <button type="button" className="btn btn-sm btn-primary" onClick={() => onOpenLesson(l.id)}>
                <FlaskConical size={14} aria-hidden="true" />
                Open Lab {l.id}
                <ArrowRight size={14} aria-hidden="true" />
              </button>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
