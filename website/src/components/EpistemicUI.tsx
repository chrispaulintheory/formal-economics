import React, { useEffect, useRef, useState } from 'react';
import {
  BookOpen,
  ChevronLeft,
  ChevronRight,
  Compass,
  FlaskConical,
  HelpCircle,
  Info,
  Layers,
  ShieldCheck,
  Sparkles,
  X,
} from 'lucide-react';
import { EpistemicStatusKind, LESSONS, LESSONS_BY_ID } from '../data/curriculum';
import { GLOSSARY, GLOSSARY_BY_ID, GlossaryEntry } from '../data/glossary';

export type DepthLevel = 'intuitive' | 'scientific' | 'technical';

export const STATUS_META: Record<
  EpistemicStatusKind,
  { label: string; className: string; tooltip: string }
> = {
  illustration: {
    label: 'Educational Illustration',
    className: 'badge-illustration',
    tooltip: 'Simplified interactive model built to teach an intuition — not an empirically validated model of the whole economy.',
  },
  synthetic: {
    label: 'Synthetic Experiment',
    className: 'badge-synthetic',
    tooltip: 'Data generated from a known mathematical rule so you can test whether statistical methods recover the truth.',
  },
  actual: {
    label: 'Actual Project Implementation',
    className: 'badge-actual',
    tooltip: 'Connected directly to Formal Economics code, Lean definitions, or the frozen Milestone 7 Python research engine.',
  },
  historical: {
    label: 'Historical Developer Result',
    className: 'badge-historical',
    tooltip: 'Result reported by the project developer; may await or have been revised by independent review.',
  },
  validated: {
    label: 'Independent Validation Result',
    className: 'badge-validated',
    tooltip: 'Result verified by an independent reviewer using separate code or blind tests.',
  },
  empirical: {
    label: 'Published Empirical Research',
    className: 'badge-empirical',
    tooltip: 'Grounded in real-world economic datasets (e.g., US CPI, FRED/ALFRED, Känzig 2021 oil-supply surprises).',
  },
  future: {
    label: 'Proposed Future Capability',
    className: 'badge-future',
    tooltip: 'Educational demonstration of a future roadmap goal (Milestones 8–10), NOT an existing validated capability.',
  },
};

export function StatusBadge({
  kind,
  customLabel,
}: {
  kind: EpistemicStatusKind;
  customLabel?: string;
}) {
  const meta = STATUS_META[kind];
  return (
    <span className={`status-badge ${meta.className}`} title={meta.tooltip}>
      <span
        aria-hidden="true"
        style={{
          width: 7,
          height: 7,
          borderRadius: '50%',
          background: 'currentColor',
          display: 'inline-block',
        }}
      />
      {customLabel ?? meta.label}
    </span>
  );
}

export function DepthBlock({
  depth,
  intuitive,
  scientific,
  technical,
}: {
  depth: DepthLevel;
  intuitive: React.ReactNode;
  scientific?: React.ReactNode;
  technical?: React.ReactNode;
}) {
  return (
    <div>
      <div>{intuitive}</div>
      {(depth === 'scientific' || depth === 'technical') && scientific && (
        <div
          className="callout"
          style={{ marginTop: '0.85rem', borderLeftColor: 'var(--sci-observation)' }}
        >
          <div
            style={{
              fontSize: '0.74rem',
              fontWeight: 700,
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              color: 'var(--sci-observation)',
              marginBottom: '0.3rem',
            }}
          >
            Scientific Layer — Methods, Assumptions &amp; Limits
          </div>
          <div>{scientific}</div>
        </div>
      )}
      {depth === 'technical' && technical && (
        <div
          className="callout callout-math"
          style={{ marginTop: '0.75rem' }}
        >
          <div
            style={{
              fontSize: '0.74rem',
              fontWeight: 700,
              textTransform: 'uppercase',
              letterSpacing: '0.05em',
              color: 'var(--sci-math)',
              marginBottom: '0.3rem',
            }}
          >
            Technical Layer — Equations, Algorithms &amp; Repo Sources
          </div>
          <div>{technical}</div>
        </div>
      )}
    </div>
  );
}

export function GlossaryTerm({
  id,
  children,
  onOpenGlossary,
}: {
  id: string;
  children?: React.ReactNode;
  onOpenGlossary: (termId: string) => void;
}) {
  const entry = GLOSSARY_BY_ID[id];
  if (!entry) return <>{children ?? id}</>;
  return (
    <button
      type="button"
      className="glossary-trigger"
      onClick={() => onOpenGlossary(id)}
      aria-label={`Define ${entry.term}`}
    >
      {children ?? entry.term}
    </button>
  );
}

export function ConceptMap({
  currentLessonId,
  onSelectLesson,
  onNavigateArea,
}: {
  currentLessonId?: number;
  onSelectLesson: (id: number) => void;
  onNavigateArea: (area: 'progress' | 'frontier') => void;
}) {
  const partColors: Record<string, string> = {
    'Part I': '#b45309',
    'Part II': '#1d4ed8',
    'Part III': '#5b21b6',
  };

  return (
    <div className="card" style={{ padding: '1.15rem 1.25rem' }}>
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: '0.75rem',
          flexWrap: 'wrap',
          marginBottom: '0.75rem',
        }}
      >
        <div>
          <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
            <Compass size={18} aria-hidden="true" />
            Concept Map — How Everything Connects
          </h3>
          <p style={{ fontSize: '0.84rem', color: 'var(--ink-secondary)', margin: '0.2rem 0 0' }}>
            Click any node to jump straight to that interactive lesson, or follow the guided path from Lesson 1 to {LESSONS.length}.
          </p>
        </div>
        <div className="pill-row">
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => onNavigateArea('progress')}
          >
            Milestones 1–7 Timeline
          </button>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => onNavigateArea('frontier')}
          >
            M8–M10 Frontier
          </button>
        </div>
      </div>

      <div style={{ overflowX: 'auto', maxWidth: '100%' }}>
        <svg
          role="img"
          aria-label="Interactive concept map connecting Parts I, II, and III of Formal Economics across thirteen lessons"
          viewBox="0 0 960 385"
          style={{ width: '100%', minWidth: 740, height: 'auto', display: 'block' }}
        >
          <title>Formal Economics Concept Map (Lessons 1 to {LESSONS.length})</title>

          {/* Row bands */}
          <rect x="8" y="16" width="944" height="108" rx="12" fill="#fef9ee" stroke="#f3e1b8" />
          <text x="20" y="36" fontSize="11" fontWeight="700" fill="#b45309" letterSpacing="0.06em">
            PART I — THE PROBLEM (WHY ECONOMISTS DISAGREE)
          </text>

          <rect x="8" y="136" width="944" height="108" rx="12" fill="#eff6ff" stroke="#bfdbfe" />
          <text x="20" y="156" fontSize="11" fontWeight="700" fill="#1d4ed8" letterSpacing="0.06em">
            PART II — HOW SCIENCE WORKS (CAUSATION, TIMING &amp; UNCERTAINTY)
          </text>

          <rect x="8" y="258" width="944" height="110" rx="12" fill="#f5f3ff" stroke="#ddd6fe" />
          <text x="20" y="278" fontSize="11" fontWeight="700" fill="#5b21b6" letterSpacing="0.06em">
            PART III — THE FORMAL ECONOMICS ENGINE (WARRANTS, EVIDENCE &amp; FUTURE DISCOVERY)
          </text>

          {/* Connection arrows */}
          <defs>
            <marker
              id="cm-arrow"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#9ca3af" />
            </marker>
          </defs>
          {LESSONS.map((lesson) =>
            lesson.connectsTo.map((targetId) => {
              const target = LESSONS_BY_ID[targetId];
              if (!target) return null;
              return (
                <line
                  key={`${lesson.id}-${targetId}`}
                  x1={lesson.mapX}
                  y1={lesson.mapY}
                  x2={target.mapX}
                  y2={target.mapY}
                  stroke="#94a3b8"
                  strokeWidth="1.5"
                  strokeOpacity="0.65"
                  markerEnd="url(#cm-arrow)"
                />
              );
            })
          )}

          {/* Nodes */}
          {LESSONS.map((lesson) => {
            const active = currentLessonId === lesson.id;
            const color = partColors[lesson.shortPart];
            return (
              <g
                key={lesson.id}
                transform={`translate(${lesson.mapX}, ${lesson.mapY})`}
                style={{ cursor: 'pointer' }}
                onClick={() => onSelectLesson(lesson.id)}
                role="button"
                tabIndex={0}
                aria-label={`Lesson ${lesson.id}: ${lesson.title}`}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    onSelectLesson(lesson.id);
                  }
                }}
              >
                <rect
                  x="-84"
                  y="-25"
                  width="168"
                  height="54"
                  rx="10"
                  fill={active ? '#161922' : '#ffffff'}
                  stroke={active ? '#161922' : color}
                  strokeWidth={active ? 2.5 : 1.5}
                />
                <text
                  x="-74"
                  y="-8"
                  fontSize="9.8"
                  fontWeight="700"
                  fontFamily="JetBrains Mono, monospace"
                  fill={active ? '#93c5fd' : color}
                >
                  LESSON {lesson.id}
                  {lesson.flagship ? ' ★' : ''}
                </text>
                <text
                  x="-74"
                  y="8"
                  fontSize="10.4"
                  fontWeight="650"
                  fill={active ? '#ffffff' : '#181a1f'}
                >
                  {lesson.shortTitle}
                </text>
                <text
                  x="-74"
                  y="21"
                  fontSize="8.8"
                  fill={active ? '#cbd5e1' : '#64748b'}
                >
                  {lesson.keyConcept}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}

export function GlossaryDialog({
  open,
  activeTermId,
  onClose,
  onJumpLesson,
}: {
  open: boolean;
  activeTermId: string | null;
  onClose: () => void;
  onJumpLesson: (lessonId: number) => void;
}) {
  const ref = useRef<HTMLDialogElement | null>(null);
  const [query, setQuery] = useState('');
  const [selectedId, setSelectedId] = useState<string | null>(activeTermId);

  useEffect(() => {
    setSelectedId(activeTermId);
  }, [activeTermId]);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (open && !el.open) {
      el.showModal();
    } else if (!open && el.open) {
      el.close();
    }
  }, [open]);

  const filtered = GLOSSARY.filter(
    (g) =>
      g.term.toLowerCase().includes(query.toLowerCase()) ||
      g.plain.toLowerCase().includes(query.toLowerCase()) ||
      g.category.toLowerCase().includes(query.toLowerCase())
  );

  const selected: GlossaryEntry | undefined = selectedId ? GLOSSARY_BY_ID[selectedId] : undefined;

  return (
    <dialog
      ref={ref}
      className="sci-dialog"
      aria-labelledby="glossary-dialog-title"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
    >
      <div className="dialog-inner">
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: '0.85rem',
          }}
        >
          <h2 id="glossary-dialog-title" style={{ fontSize: '1.65rem' }}>
            Plain-Language Scientific Glossary
          </h2>
          <button
            type="button"
            className="btn btn-sm"
            onClick={onClose}
            aria-label="Close glossary"
          >
            <X size={16} aria-hidden="true" />
            Close
          </button>
        </div>

        {selected && (
          <div className="callout" style={{ marginBottom: '1rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', gap: '0.5rem' }}>
              <strong style={{ fontSize: '1.05rem' }}>{selected.term}</strong>
              <span className="status-badge badge-historical">{selected.category}</span>
            </div>
            <p style={{ marginTop: '0.45rem', marginBottom: '0.45rem' }}>{selected.plain}</p>
            <p style={{ fontSize: '0.86rem', color: 'var(--ink-secondary)', marginBottom: '0.45rem' }}>
              <strong>Everyday Example:</strong> {selected.example}
            </p>
            <p style={{ fontSize: '0.83rem', color: 'var(--sci-math)', marginBottom: '0.45rem' }}>
              <strong>In Formal Economics:</strong> {selected.scientificNote}
            </p>
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
              {selected.lessonRef && (
                <button
                  type="button"
                  className="btn btn-sm btn-primary"
                  onClick={() => {
                    onClose();
                    onJumpLesson(selected.lessonRef!);
                  }}
                >
                  Open Lesson {selected.lessonRef}
                </button>
              )}
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => setSelectedId(null)}
              >
                Browse All Terms
              </button>
            </div>
          </div>
        )}

        <label htmlFor="glossary-search" className="visually-hidden">
          Filter glossary terms
        </label>
        <input
          id="glossary-search"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search terms (e.g., confounder, TOST, Lean, warrant, inflation)..."
          style={{
            width: '100%',
            padding: '0.55rem 0.85rem',
            borderRadius: 'var(--radius-md)',
            border: '1px solid var(--border-strong)',
            fontSize: '0.9rem',
            marginBottom: '0.85rem',
          }}
        />

        <div style={{ maxHeight: 360, overflowY: 'auto', display: 'grid', gap: '0.55rem' }}>
          {filtered.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setSelectedId(item.id)}
              style={{
                textAlign: 'left',
                padding: '0.68rem 0.85rem',
                borderRadius: 'var(--radius-md)',
                border:
                  selectedId === item.id
                    ? '1.5px solid var(--sci-observation)'
                    : '1px solid var(--border-subtle)',
                background: selectedId === item.id ? 'var(--sci-observation-bg)' : 'var(--bg-subtle)',
                cursor: 'pointer',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.5rem' }}>
                <strong style={{ color: 'var(--ink-primary)' }}>{item.term}</strong>
                <span style={{ fontSize: '0.74rem', color: 'var(--ink-muted)' }}>{item.category}</span>
              </div>
              <div style={{ fontSize: '0.84rem', color: 'var(--ink-secondary)', marginTop: '0.2rem' }}>
                {item.plain}
              </div>
            </button>
          ))}
        </div>
      </div>
    </dialog>
  );
}

/**
 * Structured 9-step Educational Lesson Container enforcing the assignment's
 * progressive pedagogical sequence across all 12 lessons.
 */
export function LessonScaffold({
  lessonId,
  depth,
  problemIntro,
  thinkPrompt,
  interactiveLab,
  whyItHappens,
  scientificConcept,
  howProjectAddresses,
  accomplished,
  unresolved,
  onSelectLesson,
}: {
  lessonId: number;
  depth: DepthLevel;
  problemIntro: React.ReactNode;
  thinkPrompt: {
    question: string;
    options: string[];
    feedback: (choiceIdx: number) => React.ReactNode;
  };
  interactiveLab: React.ReactNode;
  whyItHappens: React.ReactNode;
  scientificConcept: {
    name: string;
    intuitive: React.ReactNode;
    scientific?: React.ReactNode;
    technical?: React.ReactNode;
  };
  howProjectAddresses: React.ReactNode;
  accomplished: React.ReactNode;
  unresolved: React.ReactNode;
  onSelectLesson: (id: number) => void;
}) {
  const meta = LESSONS_BY_ID[lessonId];
  const [guessIdx, setGuessIdx] = useState<number | null>(null);

  useEffect(() => {
    setGuessIdx(null);
  }, [lessonId]);

  return (
    <article style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '1.35rem' }}>
      {/* Header Banner */}
      <header className="card" style={{ borderTop: '4px solid var(--bg-dark)' }}>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: '0.6rem',
            flexWrap: 'wrap',
            marginBottom: '0.6rem',
          }}
        >
          <span className="mono" style={{ fontSize: '0.78rem', color: 'var(--ink-muted)', fontWeight: 600 }}>
            {meta.part} · LESSON {meta.id} OF {LESSONS.length}
          </span>
          <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
            {meta.flagship && (
              <span className="status-badge badge-validated">
                <Sparkles size={12} aria-hidden="true" /> Flagship Lab
              </span>
            )}
            <StatusBadge kind={meta.primaryStatus} />
          </div>
        </div>
        <h1 style={{ marginBottom: '0.5rem' }}>{meta.title}</h1>
        <p style={{ fontSize: '1.08rem', color: 'var(--ink-secondary)', marginBottom: 0 }}>
          {meta.question}
        </p>
      </header>

      {/* Step 1: Intuitive Problem */}
      <section className="card">
        <div className="mono" style={{ fontSize: '0.74rem', color: 'var(--sci-assumption)', fontWeight: 700, marginBottom: '0.35rem' }}>
          1. THE INTUITIVE PROBLEM
        </div>
        {problemIntro}
      </section>

      {/* Step 2: Ask the Visitor What They Think */}
      <section className="card" style={{ background: '#fffdf8', borderColor: '#eadbc0' }}>
        <div className="mono" style={{ fontSize: '0.74rem', color: 'var(--sci-assumption)', fontWeight: 700, marginBottom: '0.35rem', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
          <HelpCircle size={14} aria-hidden="true" /> 2. WHAT DO YOU THINK? (BEFORE WE TEST)
        </div>
        <h3 style={{ marginBottom: '0.7rem' }}>{thinkPrompt.question}</h3>
        <div className="pill-row" role="group" aria-label="Initial prediction choices">
          {thinkPrompt.options.map((opt, idx) => (
            <button
              key={opt}
              type="button"
              className="choice-pill"
              aria-pressed={guessIdx === idx}
              onClick={() => setGuessIdx(idx)}
            >
              {opt}
            </button>
          ))}
        </div>
        {guessIdx !== null && (
          <div className="callout callout-assumption" style={{ marginTop: '0.9rem' }} role="status" aria-live="polite">
            {thinkPrompt.feedback(guessIdx)}
          </div>
        )}
      </section>

      {/* Steps 3 & 4: Interact & Reveal */}
      <section aria-label="Interactive simulation">
        <div className="mono" style={{ fontSize: '0.74rem', color: 'var(--sci-observation)', fontWeight: 700, marginBottom: '0.45rem', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
          <FlaskConical size={14} aria-hidden="true" /> 3–4. INTERACT, EXPERIMENT &amp; OBSERVE WHAT HAPPENS
        </div>
        {interactiveLab}
      </section>

      {/* Step 5: Why It Happens */}
      <section className="card">
        <div className="mono" style={{ fontSize: '0.74rem', color: 'var(--sci-observation)', fontWeight: 700, marginBottom: '0.35rem', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
          <Info size={14} aria-hidden="true" /> 5. WHY THIS HAPPENS
        </div>
        {whyItHappens}
      </section>

      {/* Step 6: Introduce the Scientific Concept (ONLY after the intuition!) */}
      <section className="card">
        <div className="mono" style={{ fontSize: '0.74rem', color: 'var(--sci-math)', fontWeight: 700, marginBottom: '0.35rem', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
          <Layers size={14} aria-hidden="true" /> 6. THE SCIENTIFIC CONCEPT — {scientificConcept.name.toUpperCase()}
        </div>
        <DepthBlock
          depth={depth}
          intuitive={scientificConcept.intuitive}
          scientific={scientificConcept.scientific}
          technical={scientificConcept.technical}
        />
      </section>

      {/* Steps 7, 8, 9: Formal Economics Connection, Accomplished, Unresolved */}
      <section className="grid-3">
        <div className="card" style={{ borderTop: '3px solid var(--sci-math)' }}>
          <div className="mono" style={{ fontSize: '0.72rem', color: 'var(--sci-math)', fontWeight: 700, marginBottom: '0.4rem', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
            <BookOpen size={13} aria-hidden="true" /> 7. HOW FORMAL ECONOMICS ADDRESSES IT
          </div>
          <div style={{ fontSize: '0.9rem', color: 'var(--ink-secondary)' }}>{howProjectAddresses}</div>
        </div>

        <div className="card" style={{ borderTop: '3px solid var(--sci-validated)' }}>
          <div className="mono" style={{ fontSize: '0.72rem', color: 'var(--sci-validated)', fontWeight: 700, marginBottom: '0.4rem', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
            <ShieldCheck size={13} aria-hidden="true" /> 8. WHAT HAS BEEN ACCOMPLISHED
          </div>
          <div style={{ fontSize: '0.9rem', color: 'var(--ink-secondary)' }}>{accomplished}</div>
        </div>

        <div className="card" style={{ borderTop: '3px solid var(--sci-uncertain)' }}>
          <div className="mono" style={{ fontSize: '0.72rem', color: 'var(--sci-uncertain)', fontWeight: 700, marginBottom: '0.4rem' }}>
            9. WHAT REMAINS UNRESOLVED
          </div>
          <div style={{ fontSize: '0.9rem', color: 'var(--ink-secondary)' }}>{unresolved}</div>
        </div>
      </section>

      {/* Prev / Next Lesson Footer */}
      <nav
        aria-label="Lesson sequence"
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          gap: '0.75rem',
          flexWrap: 'wrap',
          paddingTop: '0.5rem',
        }}
      >
        {lessonId > 1 ? (
          <button type="button" className="btn" onClick={() => onSelectLesson(lessonId - 1)}>
            <ChevronLeft size={16} aria-hidden="true" />
            Lesson {lessonId - 1}: {LESSONS_BY_ID[lessonId - 1].shortTitle}
          </button>
        ) : (
          <span />
        )}
        {lessonId < LESSONS.length && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => onSelectLesson(lessonId + 1)}
          >
            Next: Lesson {lessonId + 1} — {LESSONS_BY_ID[lessonId + 1].shortTitle}
            <ChevronRight size={16} aria-hidden="true" />
          </button>
        )}
      </nav>
    </article>
  );
}
