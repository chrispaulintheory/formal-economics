import React from 'react';
import { ArrowRight, Compass, Layers, RefreshCw, Sparkles } from 'lucide-react';
import { FRONTIER_MILESTONES, RESEARCH_SNAPSHOT } from '../data/projectData';
import { StatusBadge } from '../components/EpistemicUI';

const GRAMMAR_PRIMITIVES = [
  '1. Transactions',
  '2. Settlement',
  '3. Credit creation & repayment',
  '4. Stock-flow accumulation',
  '5. Income & expenditure',
  '6. Production constraints',
  '7. Inventory adjustment',
  '8. Price setting',
  '9. Wage bargaining',
  '10. Expectations',
  '11. Portfolio allocation',
  '12. Institutional restrictions',
  '13. Feedback relationships',
];

export function ResearchFrontierPage({
  onOpenLesson,
}: {
  onOpenLesson: (id: number) => void;
}) {
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '1.6rem' }}>
      <header className="card" style={{ borderTop: '4px solid var(--sci-frontier)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.55rem' }}>
          <span className="mono" style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--sci-frontier)' }}>
            LONG-TERM SCIENTIFIC ROADMAP (MILESTONES 7–10, INCLUDING M7.1 REPAIR GATE)
          </span>
          <StatusBadge kind="future" customLabel="Roadmap from research/milestone-7/ROADMAP.md" />
        </div>
        <h1 style={{ marginBottom: '0.5rem' }}>The Research Frontier: What Comes Next</h1>
        <p style={{ color: 'var(--ink-secondary)', maxWidth: 800, marginBottom: 0 }}>
          Formal Economics advances one strict gate at a time. We do not build automated theory discovery on top of an untrustworthy statistical engine — each milestone unlocks the next only after surviving independent blind validation.
        </p>
      </header>

      {/* Milestones 7–10 Concrete Examples */}
      <section style={{ display: 'grid', gap: '1.15rem' }}>
        {FRONTIER_MILESTONES.map((fm) => {
          const borderColor =
            fm.id === 'M7'
              ? 'var(--sci-assumption)'
              : fm.id === 'M7.1'
              ? 'var(--sci-math)'
              : 'var(--sci-frontier)';
          const badgeClass =
            fm.id === 'M7'
              ? 'badge-warning'
              : fm.id === 'M7.1'
              ? 'badge-actual'
              : 'badge-future';
          return (
            <div
              key={fm.id}
              className="card"
              style={{
                borderLeft: `5px solid ${borderColor}`,
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.6rem', marginBottom: '0.6rem' }}>
                <div>
                  <h2 style={{ fontSize: '1.65rem' }}>{fm.name}</h2>
                  <p style={{ fontSize: '1.04rem', fontWeight: 650, color: 'var(--sci-observation)', margin: '0.25rem 0 0' }}>
                    Central Question: &ldquo;{fm.question}&rdquo;
                  </p>
                </div>
                <span className={`status-badge ${badgeClass}`}>
                  {fm.status}
                </span>
              </div>
              <p style={{ color: 'var(--ink-secondary)', marginBottom: '0.85rem' }}>{fm.plain}</p>
              <div className="callout callout-validated" style={{ fontSize: '0.88rem' }}>
                <strong>What Success Would Look Like (Concrete Example):</strong> {fm.successExample}
              </div>
            </div>
          );
        })}
      </section>

      {/* Compositional Discovery Principle */}
      <section className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.65rem' }}>
          <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
            <Layers size={22} aria-hidden="true" /> The 13-Primitive Compositional Grammar (Future M9+)
          </h2>
          <div className="pill-row">
            <button type="button" className="btn btn-sm" onClick={() => onOpenLesson(12)}>
              <Sparkles size={14} aria-hidden="true" /> Mechanism Builder (Lesson 12)
            </button>
            <button type="button" className="btn btn-sm btn-primary" onClick={() => onOpenLesson(13)}>
              <Sparkles size={14} aria-hidden="true" /> FormalGen &amp; Mutations Lab (Lesson 13)
              <ArrowRight size={14} aria-hidden="true" />
            </button>
          </div>
        </div>
        <p style={{ color: 'var(--ink-secondary)', marginBottom: '0.9rem' }}>
          To ensure future automated discovery is genuine rather than staged, <code>ROADMAP.md</code> enforces one strict rule: <em>developers may supply the grammar of admissible economic primitives below, NEVER the held-out explanatory structure!</em>
        </p>
        <div className="pill-row">
          {GRAMMAR_PRIMITIVES.map((p) => (
            <span
              key={p}
              className="mono"
              style={{
                fontSize: '0.8rem',
                padding: '0.4rem 0.72rem',
                borderRadius: 99,
                background: 'var(--bg-subtle)',
                border: '1px solid var(--border-subtle)',
                fontWeight: 600,
              }}
            >
              {p}
            </span>
          ))}
        </div>
      </section>

      {/* Maintainer Process for Future Milestones */}
      <section className="card" style={{ background: '#fbfaf7' }}>
        <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.45rem', marginBottom: '0.5rem' }}>
          <RefreshCw size={17} aria-hidden="true" /> How This Educational Lab Evolves With Future Milestones
        </h3>
        <p style={{ fontSize: '0.89rem', color: 'var(--ink-secondary)' }}>
          This website is designed as a permanent companion separated from the frozen research code (current snapshot commit <code>{RESEARCH_SNAPSHOT.repository.commit_short}</code>). Incorporating Milestone 7&apos;s independent review or future Milestones 8–10 takes three reproducible steps:
        </p>
        <ol style={{ margin: 0, paddingLeft: '1.35rem', color: 'var(--ink-secondary)', fontSize: '0.88rem', display: 'grid', gap: '0.4rem' }}>
          <li>
            <strong>Sync machine-readable artifacts:</strong> Run <code>python3 website/scripts/sync_research_data.py</code> (or <code>pnpm run sync-data</code>) to regenerate <code>src/data/generatedResearchSnapshot.json</code> directly from new result JSONs and public review aggregates without hand-copying numbers.
          </li>
          <li>
            <strong>Update milestone &amp; capability records:</strong> Append the independent review verdict and new capabilities to <code>website/src/data/projectData.ts</code>, strictly distinguishing developer-reported vs. independently validated statuses.
          </li>
          <li>
            <strong>Wire new live engine endpoints (optional):</strong> Add read-only handlers in <code>website/server/m7_bridge.py</code> pointing to frozen <code>research/milestone-8/src</code> modules while keeping browser fallbacks intact.
          </li>
        </ol>
      </section>
    </div>
  );
}
