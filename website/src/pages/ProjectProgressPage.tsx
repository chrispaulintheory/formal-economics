import React, { useMemo, useState } from 'react';
import { AlertTriangle, CheckCircle2, Clock, FileCode2, GitCommitHorizontal, ShieldCheck } from 'lucide-react';
import {
  CAPABILITIES,
  CapabilityStatus,
  MILESTONES,
  RESEARCH_SNAPSHOT,
} from '../data/projectData';
import { StatusBadge } from '../components/EpistemicUI';
import { M71RepairGateLab } from '../components/M71RepairGateLab';
import { BlindTestGame } from './ExperimentPage';

const CAP_STATUS_ORDER: CapabilityStatus[] = [
  'Independently Validated',
  'Developer-Tested (Awaiting Review)',
  'Implemented',
  'Requires Revision',
  'Proposed Future',
  'Not Yet Demonstrated',
];

const CAP_BADGE_MAP: Record<CapabilityStatus, string> = {
  'Independently Validated': 'badge-validated',
  'Developer-Tested (Awaiting Review)': 'badge-actual',
  Implemented: 'badge-historical',
  'Requires Revision': 'badge-warning',
  'Proposed Future': 'badge-future',
  'Not Yet Demonstrated': 'badge-illustration',
};

function ProspectiveForecastExplorer() {
  const reg = RESEARCH_SNAPSHOT.prospective_forecast_register;
  const [economy, setEconomy] = useState<string>('US');
  const [horizon, setHorizon] = useState<number>(4);

  const economies = useMemo(
    () => Array.from(new Set(reg.records.map((r) => r.economy))).filter(Boolean) as string[],
    [reg.records]
  );

  const filtered = useMemo(
    () =>
      reg.records.filter(
        (r) =>
          r.economy === economy &&
          r.horizon_quarters === horizon &&
          r.forecast_type === 'UNCONDITIONAL'
      ),
    [reg.records, economy, horizon]
  );

  return (
    <section className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '0.9rem' }}>
        <div>
          <h2>Immutable Prospective Forecast Register (2026Q4–2028Q3)</h2>
          <p style={{ color: 'var(--ink-secondary)', fontSize: '0.9rem', margin: '0.3rem 0 0', maxWidth: 740 }}>
            Anyone can fit the past. To prevent hindsight excuses, Formal Economics committed <strong>{reg.n_records} unconditional inflation forecasts</strong> to Git commit <code>{reg.repository_commit.slice(0, 7)}</code> <em>before</em> the outcomes exist — imported verbatim from <code>prospective_forecasts.json</code>.
          </p>
        </div>
        <StatusBadge kind="validated" customLabel="Immutable Register (Commit b350886)" />
      </div>

      <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center', marginBottom: '1rem' }}>
        <div className="pill-row" role="group" aria-label="Select economy">
          {economies.map((ec) => (
            <button
              key={ec}
              type="button"
              className="choice-pill"
              aria-pressed={economy === ec}
              onClick={() => setEconomy(ec)}
            >
              {ec}
            </button>
          ))}
        </div>
        <div className="pill-row" role="group" aria-label="Select forecast horizon">
          {[4, 8].map((h) => (
            <button
              key={h}
              type="button"
              className="choice-pill"
              aria-pressed={horizon === h}
              onClick={() => setHorizon(h)}
            >
              {h}-Quarter Horizon ({h === 4 ? '2027' : '2028'})
            </button>
          ))}
        </div>
      </div>

      <div className="data-table-wrap">
        <table className="sci-table">
          <caption>
            {economy} Unconditional {horizon}Q Cumulative Annualized Inflation Forecasts (v{reg.version}, No Retroactive Excuses)
          </caption>
          <thead>
            <tr>
              <th scope="col">Model ID</th>
              <th scope="col">Target End</th>
              <th scope="col">Timing</th>
              <th scope="col">Point (%)</th>
              <th scope="col">80% Interval</th>
              <th scope="col">RW-AO Bench</th>
              <th scope="col">AR(4) Bench</th>
              <th scope="col">Eval Date</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((rec) => (
              <tr key={`${rec.model_id}-${rec.target_end_quarter}`}>
                <td className="mono" style={{ fontSize: '0.8rem', fontWeight: 600 }}>{rec.model_id}</td>
                <td className="mono">{rec.target_end_quarter}</td>
                <td>
                  <span className="status-badge badge-validated" style={{ fontSize: '0.68rem' }}>
                    {rec.epistemic_timing === 'GENUINE_PROSPECTIVE_FUTURE' ? 'GENUINE FUTURE' : 'NOWCAST'}
                  </span>
                </td>
                <td className="mono" style={{ fontWeight: 700, color: 'var(--sci-observation)' }}>
                  {rec.point_cum_infl_pct?.toFixed(2)}%
                </td>
                <td className="mono" style={{ fontSize: '0.8rem' }}>
                  [{rec.pi80_lo_pct?.toFixed(2)}, {rec.pi80_hi_pct?.toFixed(2)}]
                </td>
                <td className="mono">{rec.benchmark_rw_ao_pct?.toFixed(2)}%</td>
                <td className="mono">{rec.benchmark_ar4_pct?.toFixed(2)}%</td>
                <td className="mono">{rec.scheduled_evaluation_date}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function ProjectProgressPage() {
  const defaultM71Idx = Math.max(
    0,
    MILESTONES.findIndex((m) => m.id === 'M7.1')
  );
  const [selectedMs, setSelectedMs] = useState(defaultM71Idx);
  const [capFilter, setCapFilter] = useState<CapabilityStatus | 'ALL'>('ALL');

  const ms = MILESTONES[selectedMs];
  const filteredCaps =
    capFilter === 'ALL' ? CAPABILITIES : CAPABILITIES.filter((c) => c.status === capFilter);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr)', gap: '1.75rem' }}>
      <header className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.5rem' }}>
          <span className="mono" style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--sci-math)' }}>
            PART IV — THE ACTUAL RESEARCH PROJECT
          </span>
          <span className="mono" style={{ fontSize: '0.76rem', color: 'var(--ink-muted)' }}>
            <GitCommitHorizontal size={13} aria-hidden="true" style={{ verticalAlign: 'middle', marginRight: 3 }} />
            Synced from commit {RESEARCH_SNAPSHOT.repository.commit_short} ({RESEARCH_SNAPSHOT.repository.branch})
          </span>
        </div>
        <h1 style={{ marginBottom: '0.5rem' }}>Project Progress, Honest Failures &amp; Capability Dashboard</h1>
        <p style={{ color: 'var(--ink-secondary)', maxWidth: 800, marginBottom: 0 }}>
          Real science is not a straight line of triumphs — it is a history of discovering your own mistakes, retracting what does not survive independent scrutiny, and building tighter instruments. Every milestone below preserves both what succeeded and what failed.
        </p>
      </header>

      {/* SECTION 5: Interactive Milestone Timeline (M1–M7.1–M10) */}
      <section className="card">
        <h2 style={{ marginBottom: '0.35rem' }}>Interactive Milestone Timeline (M1–M7.1–M10)</h2>
        <p style={{ color: 'var(--ink-secondary)', fontSize: '0.9rem', marginBottom: '1rem' }}>
          Select any milestone from M1 through M10 (including the Milestone 7.1 Bounded Repair Gate) to inspect the problem, what the developer reported, what independent reviewers discovered, and what remains unresolved.
        </p>

        {/* Horizontal Timeline Selector */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(98px, 1fr))',
            gap: '0.45rem',
            marginBottom: '1.25rem',
          }}
          role="tablist"
          aria-label="Milestones 1 through 10"
        >
          {MILESTONES.map((m, idx) => {
            const active = idx === selectedMs;
            const isFuture = m.number >= 8;
            return (
              <button
                key={m.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setSelectedMs(idx)}
                style={{
                  padding: '0.6rem 0.55rem',
                  borderRadius: 10,
                  border: active ? '2px solid var(--bg-dark)' : '1px solid var(--border-subtle)',
                  background: active ? 'var(--bg-dark)' : isFuture ? '#f0fdfa' : '#ffffff',
                  color: active ? '#ffffff' : 'var(--ink-primary)',
                  cursor: 'pointer',
                  textAlign: 'left',
                }}
              >
                <div className="mono" style={{ fontSize: '0.75rem', fontWeight: 700, color: active ? '#93c5fd' : isFuture ? '#0f766e' : 'var(--sci-observation)' }}>
                  {m.id}
                </div>
                <div style={{ fontSize: '0.75rem', fontWeight: 600, marginTop: 2, lineHeight: 1.25 }}>
                  {m.theme}
                </div>
              </button>
            );
          })}
        </div>

        {/* Active Milestone Detail Card */}
        <div className="card-subtle" style={{ background: '#ffffff', padding: '1.35rem' }} role="tabpanel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.65rem', marginBottom: '0.9rem' }}>
            <div>
              <span className="mono" style={{ fontSize: '0.76rem', color: 'var(--ink-muted)', fontWeight: 700 }}>
                MILESTONE {ms.number} {ms.commitRef ? `· COMMIT ${ms.commitRef}` : ''}
              </span>
              <h3 style={{ fontSize: '1.35rem', marginTop: '0.15rem' }}>{ms.title}</h3>
            </div>
            <span
              className={`status-badge ${
                ms.number >= 8
                  ? 'badge-future'
                  : ms.id === 'M7.1'
                  ? 'badge-actual'
                  : ms.number === 1
                  ? 'badge-validated'
                  : 'badge-warning'
              }`}
            >
              {ms.statusTag}
            </span>
          </div>

          <div className="grid-2" style={{ gap: '0.95rem', marginBottom: '1rem' }}>
            <div className="card-subtle">
              <strong style={{ fontSize: '0.82rem', color: 'var(--ink-muted)' }}>PROBLEM &amp; WHY IT MATTERED</strong>
              <p style={{ fontSize: '0.88rem', marginTop: '0.35rem', marginBottom: '0.45rem' }}>{ms.problem}</p>
              <p style={{ fontSize: '0.84rem', color: 'var(--ink-secondary)', margin: 0 }}>{ms.whyItMattered}</p>
            </div>
            <div className="card-subtle">
              <strong style={{ fontSize: '0.82rem', color: 'var(--sci-observation)' }}>WHAT WE ATTEMPTED</strong>
              <p style={{ fontSize: '0.88rem', marginTop: '0.35rem', marginBottom: 0 }}>{ms.attempted}</p>
            </div>
            <div className="card-subtle" style={{ borderLeft: '3px solid var(--sci-math)' }}>
              <strong style={{ fontSize: '0.82rem', color: 'var(--sci-math)' }}>WHAT THE DEVELOPER REPORTED</strong>
              <p style={{ fontSize: '0.88rem', marginTop: '0.35rem', marginBottom: 0 }}>{ms.developerReported}</p>
            </div>
            <div className="card-subtle" style={{ borderLeft: '3px solid var(--sci-uncertain)', background: '#fffaf9' }}>
              <strong style={{ fontSize: '0.82rem', color: 'var(--sci-uncertain)' }}>WHAT INDEPENDENT REVIEWERS DISCOVERED</strong>
              <p style={{ fontSize: '0.88rem', marginTop: '0.35rem', marginBottom: 0 }}>{ms.reviewerDiscovered}</p>
            </div>
          </div>

          <div className="grid-3" style={{ gap: '0.85rem', marginBottom: ms.beforeAfter ? '1rem' : 0 }}>
            <div className="card-subtle" style={{ borderTop: '3px solid var(--sci-validated)' }}>
              <strong style={{ fontSize: '0.78rem', color: 'var(--sci-validated)' }}>GENUINELY IMPROVED</strong>
              <p style={{ fontSize: '0.84rem', marginTop: '0.3rem', marginBottom: 0 }}>{ms.genuinelyImproved}</p>
            </div>
            <div className="card-subtle" style={{ borderTop: '3px solid var(--sci-uncertain)' }}>
              <strong style={{ fontSize: '0.78rem', color: 'var(--sci-uncertain)' }}>FAILED / RETRACTED</strong>
              <p style={{ fontSize: '0.84rem', marginTop: '0.3rem', marginBottom: 0 }}>{ms.failedOrRetracted}</p>
            </div>
            <div className="card-subtle" style={{ borderTop: '3px solid var(--sci-assumption)' }}>
              <strong style={{ fontSize: '0.78rem', color: 'var(--sci-assumption)' }}>REMAINS UNRESOLVED</strong>
              <p style={{ fontSize: '0.84rem', marginTop: '0.3rem', marginBottom: 0 }}>{ms.remainsUnresolved}</p>
            </div>
          </div>

          {ms.beforeAfter && (
            <div className="callout callout-math" style={{ fontSize: '0.85rem' }}>
              <strong>Before &amp; After Snapshot — {ms.beforeAfter.label}:</strong>
              <div style={{ marginTop: '0.35rem' }}>
                <div><strong>Before:</strong> {ms.beforeAfter.before}</div>
                <div style={{ marginTop: '0.2rem' }}><strong>After:</strong> {ms.beforeAfter.after}</div>
                <div className="mono" style={{ fontSize: '0.74rem', color: 'var(--ink-muted)', marginTop: '0.3rem' }}>
                  Source: {ms.beforeAfter.source}
                </div>
              </div>
            </div>
          )}

          <div className="mono" style={{ fontSize: '0.75rem', color: 'var(--ink-muted)', marginTop: '0.75rem' }}>
            <FileCode2 size={13} aria-hidden="true" style={{ verticalAlign: 'middle', marginRight: 4 }} />
            Repository Artifact: <code>{ms.sourcePath}</code>
          </div>
        </div>
      </section>

      {/* SECTION 5B: Interactive M7.1 Six-Failure Repair Gate Lab */}
      <M71RepairGateLab />

      {/* SECTION 6: Developer vs. Independent Reviewer */}
      <section className="card">
        <h2 style={{ marginBottom: '0.4rem' }}>Why Formal Economics Separates Developers From Independent Reviewers</h2>
        <p style={{ color: 'var(--ink-secondary)', marginBottom: '1rem' }}>
          In Formal Economics, the AI that builds each milestone <strong>never grades its own work</strong>. A separate independent reviewer (Claude) reproduces every command from scratch, writes fresh adversarial tests, and seals hidden synthetic answer keys before running the frozen engine.
        </p>

        <div className="grid-3" style={{ marginBottom: '1.2rem' }}>
          {[
            {
              title: 'Developer Self-Tests vs. Independent Validation',
              body: 'A developer naturally tests the edge cases they already thought of. Independent reviewers invent unfamiliar worlds that expose blind spots — like M4’s World F2 confounder and M6’s control-lag disaster.',
            },
            {
              title: 'Blind Experiments & Sealed Answer Keys',
              body: 'The reviewer commits a cryptographic hash of the hidden ground truth BEFORE running the engine, feeding only unlabelled CSVs into the frozen CLI. Answer keys are never disclosed to the developer.',
            },
            {
              title: 'Pre-Registration & No Moving Goalposts',
              body: 'Grading bars are frozen in git before running experiments. When M5’s developer changed a scoring rule after seeing results (8/11 vs 6/11), independent review caught it and required disclosing the original frozen score.',
            },
          ].map((card) => (
            <div key={card.title} className="card-subtle">
              <h3 style={{ fontSize: '0.96rem', marginBottom: '0.35rem' }}>{card.title}</h3>
              <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>{card.body}</p>
            </div>
          ))}
        </div>

        <BlindTestGame />
      </section>

      {/* SECTION 7: Project Capability Dashboard (NO single percentage-complete bar!) */}
      <section className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.75rem', marginBottom: '0.85rem' }}>
          <div>
            <h2>Project Capability Dashboard</h2>
            <p style={{ color: 'var(--ink-secondary)', fontSize: '0.9rem', margin: '0.3rem 0 0', maxWidth: 740 }}>
              Notice there is deliberately <strong>no single &ldquo;% complete&rdquo; progress bar</strong> here. Scientific capability is multi-dimensional: an engine can pass BOED blind validation while its causal estimator still requires revision and automated discovery remains undemonstrated.
            </p>
          </div>
        </div>

        {/* Summary count pills by category */}
        <div className="pill-row" style={{ marginBottom: '1rem' }} role="group" aria-label="Filter capabilities by validation status">
          <button
            type="button"
            className="choice-pill"
            aria-pressed={capFilter === 'ALL'}
            onClick={() => setCapFilter('ALL')}
          >
            All Capabilities ({CAPABILITIES.length})
          </button>
          {CAP_STATUS_ORDER.map((st) => {
            const cnt = CAPABILITIES.filter((c) => c.status === st).length;
            return (
              <button
                key={st}
                type="button"
                className="choice-pill"
                aria-pressed={capFilter === st}
                onClick={() => setCapFilter(st)}
              >
                {st} ({cnt})
              </button>
            );
          })}
        </div>

        <div className="grid-2">
          {filteredCaps.map((cap) => (
            <div key={cap.id} className="card-subtle" style={{ background: '#ffffff', display: 'grid', gap: '0.45rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '0.5rem', flexWrap: 'wrap' }}>
                <strong style={{ fontSize: '0.95rem' }}>{cap.name}</strong>
                <span className={`status-badge ${CAP_BADGE_MAP[cap.status]}`}>{cap.status}</span>
              </div>
              <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>{cap.summary}</p>
              <div style={{ fontSize: '0.79rem', color: 'var(--ink-primary)' }}>
                <strong>Supporting Evidence:</strong> {cap.evidence}
              </div>
              <div className="mono" style={{ fontSize: '0.73rem', color: 'var(--ink-muted)' }}>
                Milestone: {cap.milestone} · Ref: <code>{cap.reviewRef}</code>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Prospective Forecast Register */}
      <ProspectiveForecastExplorer />
    </div>
  );
}
