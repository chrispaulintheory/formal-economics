import React, { useState } from 'react';
import { ArrowRight, BookOpen, Compass, FlaskConical, Milestone, Sparkles } from 'lucide-react';
import { ConceptMap, StatusBadge } from '../components/EpistemicUI';
import { LESSONS } from '../data/curriculum';
import { RESEARCH_SNAPSHOT } from '../data/projectData';
import { NavArea } from '../components/Shell';

const DISAGREEMENT_KINDS = [
  {
    id: 'verbal',
    title: '1. Verbal Disagreement',
    color: 'var(--sci-assumption)',
    bg: 'var(--sci-assumption-bg)',
    claim: '“Bank lending creates money!” vs. “Banks only lend out reserves!”',
    resolution:
      'Once we label terms — broad money (bank deposits) vs. base money (central-bank reserves) — a new loan raises broad money and leaves base money unchanged. Both statements are theorems. The verbal fight disappears!',
    lesson: 2,
  },
  {
    id: 'logical',
    title: '2. Logical Disagreement',
    color: 'var(--sci-math)',
    bg: 'var(--sci-math-bg)',
    claim: '“Deficits MUST raise prices!” vs. “Not if real output can expand!”',
    resolution:
      'A computer proof checker (Lean 4) exposes every hidden assumption needed for a conclusion to follow — showing exactly which premises are accounting identities versus behavioral assumptions.',
    lesson: 3,
  },
  {
    id: 'empirical',
    title: '3. Empirical Disagreement',
    color: 'var(--sci-observation)',
    bg: 'var(--sci-observation-bg)',
    claim: '“Did oil supply shocks or global demand booms drive prices up?”',
    resolution:
      'Cannot be settled by definitions or algebra alone — requires causal identification, honest uncertainty intervals, and choosing new evidence that separates the competing stories.',
    lesson: 10,
  },
];

export function StartHerePage({
  onStartLesson,
  onNavigate,
}: {
  onStartLesson: (id: number) => void;
  onNavigate: (area: NavArea) => void;
}) {
  const [selectedKind, setSelectedKind] = useState(0);
  const activeKind = DISAGREEMENT_KINDS[selectedKind];

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '1.6rem' }}>
      {/* Hero */}
      <section
        className="card"
        style={{
          padding: '2.3rem 2rem',
          background: 'linear-gradient(135deg, #ffffff 0%, #f7f3ea 100%)',
          borderColor: 'var(--border-strong)',
        }}
      >
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '0.9rem' }}>
          <StatusBadge kind="actual" customLabel={`Live Companion · Repo ${RESEARCH_SNAPSHOT.repository.commit_short}`} />
          <StatusBadge kind="illustration" customLabel="Zero Prerequisites Required" />
        </div>
        <h1 style={{ maxWidth: 820, marginBottom: '0.9rem' }}>
          Why do economists disagree so profoundly — and could we build a scientific system that resolves those disagreements?
        </h1>
        <p style={{ fontSize: '1.1rem', color: 'var(--ink-secondary)', maxWidth: 780, marginBottom: '1.35rem' }}>
          Welcome to <strong>Formal Economics — The Economic Discovery Lab</strong>. You do not need to know a single thing about economics, statistics, mathematical proofs, or computer programming. Through hands-on simulations, blind tests, and real project evidence, you will explore why economic debates get stuck, how scientific causal reasoning works, what this project has genuinely achieved — and where it has failed and corrected itself.
        </p>
        <div style={{ display: 'flex', gap: '0.7rem', flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-primary" onClick={() => onStartLesson(1)}>
            <BookOpen size={16} aria-hidden="true" />
            Begin Guided Journey (Lesson 1)
            <ArrowRight size={16} aria-hidden="true" />
          </button>
          <button type="button" className="btn" onClick={() => onNavigate('experiment')}>
            <FlaskConical size={16} aria-hidden="true" />
            Jump Into Interactive Labs
          </button>
          <button type="button" className="btn" onClick={() => onNavigate('progress')}>
            <Milestone size={16} aria-hidden="true" />
            Explore Milestones 1–7 History
          </button>
        </div>
      </section>

      {/* Interactive Core Insight: 3 Kinds of Disagreement */}
      <section className="card">
        <div style={{ marginBottom: '0.85rem' }}>
          <div className="mono" style={{ fontSize: '0.74rem', fontWeight: 700, color: 'var(--ink-muted)', marginBottom: '0.25rem' }}>
            THE CORE IDEA IN 60 SECONDS
          </div>
          <h2>Every Economic Disagreement Splits Into Three Separate Kinds</h2>
          <p style={{ color: 'var(--ink-secondary)', marginTop: '0.35rem', marginBottom: 0 }}>
            Click each kind below to see how Formal Economics sorts real economic fights instead of declaring any school &ldquo;right.&rdquo;
          </p>
        </div>

        <div className="pill-row" style={{ marginBottom: '1rem' }} role="group" aria-label="Three kinds of economic disagreement">
          {DISAGREEMENT_KINDS.map((k, idx) => (
            <button
              key={k.id}
              type="button"
              className="choice-pill"
              aria-pressed={selectedKind === idx}
              onClick={() => setSelectedKind(idx)}
            >
              {k.title}
            </button>
          ))}
        </div>

        <div
          className="card-subtle"
          style={{
            background: activeKind.bg,
            borderColor: activeKind.color,
            borderLeftWidth: 4,
          }}
        >
          <div style={{ fontWeight: 700, fontSize: '1rem', marginBottom: '0.4rem' }}>{activeKind.claim}</div>
          <p style={{ color: 'var(--ink-primary)', marginBottom: '0.75rem' }}>{activeKind.resolution}</p>
          <button type="button" className="btn btn-sm btn-primary" onClick={() => onStartLesson(activeKind.lesson)}>
            Explore This in Lesson {activeKind.lesson} <ArrowRight size={14} aria-hidden="true" />
          </button>
        </div>
      </section>

      {/* Persistent Interactive Concept Map */}
      <ConceptMap
        onSelectLesson={onStartLesson}
        onNavigateArea={(area) => onNavigate(area)}
      />

      {/* Flagship Highlights */}
      <section className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.9rem' }}>
          <div>
            <h2>Eight Flagship Interactive Exhibits</h2>
            <p style={{ color: 'var(--ink-secondary)', margin: '0.25rem 0 0', fontSize: '0.92rem' }}>
              Change sliders, break assumptions, run blind experiments, and inspect real Milestone 7 software validators.
            </p>
          </div>
          <button type="button" className="btn btn-sm" onClick={() => onStartLesson(1)}>
            See All 12 Lessons
          </button>
        </div>
        <div className="grid-4">
          {LESSONS.filter((l) => l.flagship).map((l) => (
            <button
              key={l.id}
              type="button"
              onClick={() => onStartLesson(l.id)}
              style={{
                textAlign: 'left',
                padding: '1rem',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--border-subtle)',
                background: 'var(--bg-subtle)',
                cursor: 'pointer',
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                gap: '0.5rem',
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem' }}>
                  <span className="mono" style={{ fontSize: '0.73rem', fontWeight: 700, color: 'var(--sci-observation)' }}>
                    LESSON {l.id}
                  </span>
                  <Sparkles size={13} color="#059669" aria-hidden="true" />
                </div>
                <strong style={{ display: 'block', fontSize: '0.94rem', color: 'var(--ink-primary)', marginBottom: '0.3rem' }}>
                  {l.shortTitle}
                </strong>
                <span style={{ fontSize: '0.8rem', color: 'var(--ink-secondary)', lineHeight: 1.45, display: 'block' }}>
                  {l.question}
                </span>
              </div>
              <div style={{ marginTop: '0.25rem' }}>
                <StatusBadge kind={l.primaryStatus} />
              </div>
            </button>
          ))}
        </div>
      </section>

      {/* Color & Epistemic Honesty Legend */}
      <section className="card" style={{ background: '#fbfaf7' }}>
        <h3 style={{ marginBottom: '0.5rem', display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
          <Compass size={17} aria-hidden="true" /> How to Read This Lab: Our Color &amp; Honesty Code
        </h3>
        <p style={{ fontSize: '0.88rem', color: 'var(--ink-secondary)', marginBottom: '0.85rem' }}>
          Formal Economics applies its own epistemic rules to this website. Every interactive lab explicitly distinguishes simplified teaching illustrations from actual project code, developer self-tests, and independently validated findings:
        </p>
        <div className="pill-row">
          <StatusBadge kind="illustration" />
          <StatusBadge kind="synthetic" />
          <StatusBadge kind="actual" />
          <StatusBadge kind="historical" />
          <StatusBadge kind="validated" />
          <StatusBadge kind="empirical" />
          <StatusBadge kind="future" />
        </div>
      </section>
    </div>
  );
}
