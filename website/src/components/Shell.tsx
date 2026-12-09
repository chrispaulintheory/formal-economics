import React from 'react';
import { BookMarked, Compass, Cpu } from 'lucide-react';
import { DepthLevel } from './EpistemicUI';
import { M7HealthStatus } from '../utils/m7Api';
import { RESEARCH_SNAPSHOT } from '../data/projectData';

export type NavArea = 'start' | 'learn' | 'experiment' | 'progress' | 'frontier';

const NAV_ITEMS: Array<{ id: NavArea; label: string }> = [
  { id: 'start', label: 'Start Here' },
  { id: 'learn', label: 'Learn' },
  { id: 'experiment', label: 'Experiment' },
  { id: 'progress', label: 'Project Progress' },
  { id: 'frontier', label: 'Research Frontier' },
];

export function SiteHeader({
  activeArea,
  onSelectArea,
  depth,
  onChangeDepth,
  showMap,
  onToggleMap,
  onOpenGlossary,
  m7Health,
}: {
  activeArea: NavArea;
  onSelectArea: (area: NavArea) => void;
  depth: DepthLevel;
  onChangeDepth: (d: DepthLevel) => void;
  showMap: boolean;
  onToggleMap: () => void;
  onOpenGlossary: () => void;
  m7Health: M7HealthStatus;
}) {
  return (
    <header className="site-header">
      <a href="#main-content" className="skip-link visually-hidden">
        Skip to main content
      </a>
      <div className="header-inner">
        <button
          type="button"
          className="brand-btn"
          onClick={() => onSelectArea('start')}
          aria-label="Formal Economics — The Economic Discovery Lab, go to Start Here"
        >
          <span className="brand-mark" aria-hidden="true">
            FE
          </span>
          <span>
            <span className="brand-text-title">Formal Economics</span>
            <span className="brand-text-sub">The Economic Discovery Lab</span>
          </span>
        </button>

        <nav className="primary-nav" aria-label="Primary">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className="nav-btn"
              aria-current={activeArea === item.id ? 'page' : undefined}
              onClick={() => onSelectArea(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="header-controls">
          <div className="depth-switch" role="group" aria-label="Explanation depth">
            {(['intuitive', 'scientific', 'technical'] as DepthLevel[]).map((lvl) => (
              <button
                key={lvl}
                type="button"
                className="depth-btn"
                aria-pressed={depth === lvl}
                onClick={() => onChangeDepth(lvl)}
                title={
                  lvl === 'intuitive'
                    ? 'Plain language, visual examples (default)'
                    : lvl === 'scientific'
                    ? 'Adds research methods, assumptions, and limitations'
                    : 'Adds equations, algorithms, Lean/Python details'
                }
              >
                {lvl.charAt(0).toUpperCase() + lvl.slice(1)}
              </button>
            ))}
          </div>

          <button
            type="button"
            className="icon-pill-btn"
            aria-pressed={showMap}
            onClick={onToggleMap}
            title="Toggle persistent concept map"
          >
            <Compass size={15} aria-hidden="true" />
            Map
          </button>

          <button
            type="button"
            className="icon-pill-btn"
            onClick={onOpenGlossary}
            title="Open plain-language glossary"
          >
            <BookMarked size={15} aria-hidden="true" />
            Glossary
          </button>

          <span
            className={`status-badge ${m7Health.connected ? 'badge-validated' : 'badge-historical'}`}
            title={
              m7Health.connected
                ? `Connected to live local Milestone 7 Python research engine (${m7Health.engine})`
                : 'Standalone browser-simulation mode. Launch via ./launch.sh to connect the live local M7 Python engine.'
            }
          >
            <Cpu size={12} aria-hidden="true" />
            {m7Health.connected ? 'Live M7 Engine' : 'Browser Mode'}
          </span>
        </div>
      </div>
    </header>
  );
}

export function SiteFooter() {
  const repo = RESEARCH_SNAPSHOT.repository;
  return (
    <footer className="site-footer">
      <div className="footer-inner">
        <div style={{ maxWidth: 520 }}>
          <strong style={{ color: 'var(--ink-primary)' }}>
            Formal Economics — The Economic Discovery Lab
          </strong>
          <p style={{ margin: '0.35rem 0 0' }}>
            Educational companion to the Formal Economics research project. Every interactive exhibit
            is explicitly labeled by epistemic status. No AI is an authority on economic truth.
          </p>
        </div>
        <div className="mono" style={{ fontSize: '0.78rem', lineHeight: 1.7 }}>
          <div>
            Repo Snapshot: <strong>{repo.commit_short}</strong> ({repo.branch})
          </div>
          <div>
            M7 Engine: <strong>{repo.m7_engine_version}</strong> · Lean M1:{' '}
            <strong>{RESEARCH_SNAPSHOT.lean_m1.theorem_count} theorems</strong>
          </div>
          <div>
            Forecast Register Commit: <strong>{repo.prospective_register_commit.slice(0, 7)}</strong> (
            {RESEARCH_SNAPSHOT.prospective_forecast_register.n_records} immutable forecasts)
          </div>
        </div>
      </div>
    </footer>
  );
}
