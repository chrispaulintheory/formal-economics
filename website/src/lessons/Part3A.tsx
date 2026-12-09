import React, { useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Cpu,
  FlaskConical,
  Lock,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import { DepthLevel, GlossaryTerm, LessonScaffold, StatusBadge } from '../components/EpistemicUI';
import { M7HealthStatus, M7WarrantResponse, runLiveWarrantValidation } from '../utils/m7Api';
import { RESEARCH_SNAPSHOT } from '../data/projectData';
import { mulberry32 } from '../utils/simMath';

interface LessonProps {
  depth: DepthLevel;
  onSelectLesson: (id: number) => void;
  onOpenGlossary: (termId: string) => void;
  m7Health?: M7HealthStatus;
}

/* ============================================================================
   LESSON 9: WHAT CAN WE ACTUALLY CLAIM TO KNOW? (Scientific Warrant Inspector)
   ============================================================================ */

interface ClaimPreset {
  id: string;
  quote: string;
  plainLabel: string;
  claim_type: string;
  target_status: string;
  defaults: {
    has_identification: boolean;
    graph_reality_verified: boolean;
    has_estimation: boolean;
    measurement_valid: boolean;
    exclusion_contradicted: boolean;
    weak_iv: boolean;
    statistically_significant: boolean;
    tost_passed: boolean;
    interference_detected: boolean;
    is_hypothetical_only: boolean;
    is_developer_self_test: boolean;
    is_independent_validation: boolean;
    has_derivation: boolean;
  };
}

const CLAIM_PRESETS: ClaimPreset[] = [
  {
    id: 'predictive',
    quote: '“Government spending predicts inflation in this US dataset (1990–2026).”',
    plainLabel: 'Predictive Claim (No Causation Claimed)',
    claim_type: 'PREDICTIVE_ASSOCIATION',
    target_status: 'PREDICTIVE_ASSOCIATION_SUPPORTED',
    defaults: {
      has_identification: false,
      graph_reality_verified: false,
      has_estimation: true,
      measurement_valid: true,
      exclusion_contradicted: false,
      weak_iv: false,
      statistically_significant: true,
      tost_passed: false,
      interference_detected: false,
      is_hypothetical_only: false,
      is_developer_self_test: false,
      is_independent_validation: false,
      has_derivation: false,
    },
  },
  {
    id: 'math',
    quote: '“Government spending increases inflation in this particular mathematical model.”',
    plainLabel: 'Conditional Math Model Theorem',
    claim_type: 'DEFINITION_OR_MATH_THEOREM',
    target_status: 'FORMALLY_DERIVED_CONDITIONAL_ON_PREMISES',
    defaults: {
      has_identification: false,
      graph_reality_verified: false,
      has_estimation: false,
      measurement_valid: true,
      exclusion_contradicted: false,
      weak_iv: false,
      statistically_significant: false,
      tost_passed: false,
      interference_detected: false,
      is_hypothetical_only: false,
      is_developer_self_test: false,
      is_independent_validation: false,
      has_derivation: true,
    },
  },
  {
    id: 'causal_conditional',
    quote: '“A specified fiscal intervention increased inflation under stated identification assumptions.”',
    plainLabel: 'Conditional Causal Claim',
    claim_type: 'CAUSAL_EFFECT',
    target_status: 'CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY',
    defaults: {
      has_identification: true,
      graph_reality_verified: false,
      has_estimation: true,
      measurement_valid: true,
      exclusion_contradicted: false,
      weak_iv: false,
      statistically_significant: true,
      tost_passed: false,
      interference_detected: false,
      is_hypothetical_only: false,
      is_developer_self_test: false,
      is_independent_validation: false,
      has_derivation: false,
    },
  },
  {
    id: 'overclaim_attack',
    quote: '“Government spending causes inflation!” (Attempt: Significant OLS without identification)',
    plainLabel: 'Attack: Correlation → Causation',
    claim_type: 'CAUSAL_EFFECT',
    target_status: 'CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY',
    defaults: {
      has_identification: false,
      graph_reality_verified: false,
      has_estimation: true,
      measurement_valid: true,
      exclusion_contradicted: false,
      weak_iv: false,
      statistically_significant: true,
      tost_passed: false,
      interference_detected: false,
      is_hypothetical_only: false,
      is_developer_self_test: false,
      is_independent_validation: false,
      has_derivation: false,
    },
  },
  {
    id: 'zero_attack',
    quote: '“The effect is zero!” (Attempt: Insignificant estimate WITHOUT TOST equivalence)',
    plainLabel: 'Attack: Insignificant → Zero',
    claim_type: 'CAUSAL_EFFECT',
    target_status: 'PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY',
    defaults: {
      has_identification: true,
      graph_reality_verified: false,
      has_estimation: true,
      measurement_valid: true,
      exclusion_contradicted: false,
      weak_iv: false,
      statistically_significant: false,
      tost_passed: false,
      interference_detected: false,
      is_hypothetical_only: false,
      is_developer_self_test: false,
      is_independent_validation: false,
      has_derivation: false,
    },
  },
];

function localWarrantCheck(
  claim_type: string,
  target_status: string,
  f: ClaimPreset['defaults']
): M7WarrantResponse {
  if (f.graph_reality_verified) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Assumed causal graph CANNOT be marked graph_reality_verified=True.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (f.is_developer_self_test && f.is_independent_validation) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Developer self-test cannot be promoted to is_independent_validation=True.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (f.is_hypothetical_only && target_status !== 'HYPOTHETICAL_DESIGN_CALCULATION_ONLY') {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Hypothetical parameterization cannot be promoted to an empirical verdict.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (claim_type === 'DEFINITION_OR_MATH_THEOREM') {
    if (!f.has_derivation) {
      return {
        engine: 'browser_m7_mirror',
        git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
        allowed: false,
        error: 'WarrantViolationError: Mathematical theorem requires a verified formal derivation.',
        message: 'BLOCKED by M7 warrant invariant.',
      };
    }
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: true,
      verdict_status: target_status,
      effective_tier: 'T1_DEFINITION_OR_IDENTITY',
      warrant_digest: 'mirror_sha256_formal_derivation_ok',
      load_bearing_assumptions: ['Conditional on explicitly stated model premises only.'],
      message: 'Permitted: mathematical derivation verified conditional on premises.',
    };
  }
  if (claim_type === 'PREDICTIVE_ASSOCIATION') {
    if (!f.has_estimation || !f.measurement_valid || !f.statistically_significant) {
      return {
        engine: 'browser_m7_mirror',
        git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
        allowed: false,
        error: 'WarrantViolationError: Predictive association requires valid estimation, valid measurement, and statistical support.',
        message: 'BLOCKED by M7 warrant invariant.',
      };
    }
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: true,
      verdict_status: target_status,
      effective_tier: 'T5_EMPIRICAL_REGULARITY',
      warrant_digest: 'mirror_sha256_predictive_ok',
      load_bearing_assumptions: ['Non-causal empirical association within 1990–2026 sample only.'],
      message: 'Permitted: predictive association does NOT require causal identification!',
    };
  }
  // Causal effect checks
  if (!f.has_identification) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Cannot issue causal verdict without a substantive graph-dependent IdentificationResult.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (!f.has_estimation) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Valid causal graph alone cannot support an estimated causal effect without EstimationResult.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (!f.measurement_valid) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Measurement model is invalid for the chosen estimator.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (f.exclusion_contradicted) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Load-bearing identification assumption (A_IV_EXCLUSION) is contradicted by evidence.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (f.interference_detected) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Interference/spillover detected across units — causal verdict blocked.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (f.weak_iv) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Weak instrument (F < 10) cannot support positive causal verdict; must report INSUFFICIENT_PRECISION_OR_WEAK_IDENTIFICATION.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (target_status === 'PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY' && !f.tost_passed) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Statistically insignificant estimate without passing TOST equivalence test cannot claim negligible/zero effect.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  if (target_status === 'CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY' && !f.statistically_significant) {
    return {
      engine: 'browser_m7_mirror',
      git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
      allowed: false,
      error: 'WarrantViolationError: Estimate lacks statistical precision to support a non-zero causal effect.',
      message: 'BLOCKED by M7 warrant invariant.',
    };
  }
  return {
    engine: 'browser_m7_mirror',
    git_commit: RESEARCH_SNAPSHOT.repository.commit_short,
    allowed: true,
    verdict_status: target_status,
    effective_tier: 'T6_BEHAVIORAL_ASSUMPTION',
    warrant_digest: 'mirror_sha256_conditional_causal',
    load_bearing_assumptions: [
      'A_GRAPH_REALITY [T6_BEHAVIORAL_ASSUMPTION, NOT_IDENTIFIABLE]: Supplied graph omits no unmeasured confounders.',
      'A_IV_EXCLUSION [T4_CAUSAL_IDENTIFIED, NOT_IDENTIFIABLE]: Instrument affects inflation only through fiscal channel.',
    ],
    message: 'Permitted CONDITIONALLY — effective certainty capped at weakest premise (T6)!',
  };
}

function WarrantInspectorLab({ m7Health }: { m7Health?: M7HealthStatus }) {
  const [presetIdx, setPresetIdx] = useState(2);
  const preset = CLAIM_PRESETS[presetIdx];
  const [flags, setFlags] = useState(preset.defaults);
  const [liveResp, setLiveResp] = useState<M7WarrantResponse | null>(null);

  const selectPreset = (idx: number) => {
    setPresetIdx(idx);
    setFlags(CLAIM_PRESETS[idx].defaults);
  };

  useEffect(() => {
    let cancelled = false;
    if (!m7Health?.connected) {
      setLiveResp(null);
      return;
    }
    runLiveWarrantValidation({
      claim_type: preset.claim_type,
      target_status: preset.target_status,
      statement: preset.quote,
      ...flags,
    }).then((res) => {
      if (!cancelled) setLiveResp(res);
    });
    return () => {
      cancelled = true;
    };
  }, [m7Health?.connected, preset, flags]);

  const result = liveResp ?? localWarrantCheck(preset.claim_type, preset.target_status, flags);

  // 10 Non-linear dimensions profile
  const dimensions = [
    { name: '1. Semantic Definitions', status: 'Precise (labelled)' },
    { name: '2. Mathematical Validity', status: flags.has_derivation ? 'Verified (Lean/Algebra)' : 'N/A for empirical' },
    { name: '3. Accounting Consistency', status: 'Checked (T1)' },
    { name: '4. Institutional Assumptions', status: 'US Sovereign Fiat (T3)' },
    { name: '5. Measurement Quality', status: flags.measurement_valid ? 'Valid for estimator' : 'INVALID / Distorted' },
    { name: '6. Causal Identification', status: flags.has_identification ? (flags.exclusion_contradicted ? 'CONTRADICTED' : 'Conditional on DAG') : 'Absent' },
    { name: '7. Empirical Evidence', status: flags.has_estimation ? (flags.weak_iv ? 'Weak IV (F=3.8)' : flags.statistically_significant ? 'Significant (p<0.01)' : 'Insignificant') : 'None' },
    { name: '8. Sensitivity / Equivalence', status: flags.tost_passed ? 'TOST Passed' : 'Bounds reported' },
    { name: '9. Competing Explanations', status: 'Explicitly noted' },
    { name: '10. Scope & Provenance', status: flags.is_hypothetical_only ? 'Hypothetical Only' : 'US 1990–2026 Observed' },
  ];

  return (
    <div className="lab-panel">
      <div className="lab-header">
        <div>
          <h3 style={{ marginBottom: '0.25rem' }}>Interactive Scientific Claim &amp; Warrant Inspector</h3>
          <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
            Pick a claim — or try to sneak an unsupported promotion past Milestone 7&apos;s software warrant validator! Toggle evidence pieces on and off to watch which conclusions become permissible and which are blocked by construction.
          </p>
        </div>
        <StatusBadge
          kind="actual"
          customLabel={liveResp ? 'Live M7 Python Warrant Validator' : 'Actual Project Logic (M7 Mirror)'}
        />
      </div>

      {/* Claim Presets */}
      <div className="pill-row" style={{ marginBottom: '1rem' }} role="group" aria-label="Claim presets">
        {CLAIM_PRESETS.map((p, idx) => (
          <button
            key={p.id}
            type="button"
            className="choice-pill"
            aria-pressed={presetIdx === idx}
            onClick={() => selectPreset(idx)}
          >
            {p.plainLabel}
          </button>
        ))}
      </div>

      <div className="callout" style={{ marginBottom: '1rem', fontWeight: 600 }}>
        {preset.quote}
      </div>

      <div className="lab-split">
        {/* Toggle switches */}
        <div className="card-subtle" style={{ display: 'grid', gap: '0.58rem' }}>
          <div style={{ fontSize: '0.8rem', fontWeight: 700, marginBottom: '0.15rem' }}>
            Evidence &amp; Assumption Toggles (Try Breaking the Warrant!)
          </div>

          {[
            { key: 'has_identification', label: 'Substantive causal identification certificate' },
            { key: 'has_estimation', label: 'Empirical statistical estimation attached' },
            { key: 'measurement_valid', label: 'Measurement valid for estimator' },
            { key: 'statistically_significant', label: 'Statistically significant estimate' },
            { key: 'tost_passed', label: 'TOST equivalence test passed (for "zero" claims)' },
            { key: 'has_derivation', label: 'Formal mathematical / Lean derivation verified' },
          ].map((item) => (
            <label key={item.key} style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', fontSize: '0.83rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={flags[item.key as keyof typeof flags]}
                onChange={(e) => setFlags((prev) => ({ ...prev, [item.key]: e.target.checked }))}
              />
              <span>{item.label}</span>
            </label>
          ))}

          <hr style={{ border: 'none', borderTop: '1px solid var(--border-subtle)', margin: '0.2rem 0' }} />
          <div style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--sci-uncertain)' }}>
            Adversarial Failure / Overclaim Toggles:
          </div>

          {[
            { key: 'graph_reality_verified', label: 'Claim assumed causal graph is "empirically verified"' },
            { key: 'exclusion_contradicted', label: 'Exclusion restriction contradicted by data' },
            { key: 'weak_iv', label: 'Instrument is weak (F < 10)' },
            { key: 'interference_detected', label: 'Spillover / interference across units detected' },
            { key: 'is_hypothetical_only', label: 'Underlying model is hypothetical simulation only' },
            { key: 'is_independent_validation', label: 'Label developer self-test as "independent validation"' },
          ].map((item) => (
            <label key={item.key} style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', fontSize: '0.83rem', cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={
                  item.key === 'is_independent_validation'
                    ? flags.is_developer_self_test && flags.is_independent_validation
                    : flags[item.key as keyof typeof flags]
                }
                onChange={(e) => {
                  if (item.key === 'is_independent_validation') {
                    setFlags((prev) => ({
                      ...prev,
                      is_developer_self_test: e.target.checked,
                      is_independent_validation: e.target.checked,
                    }));
                  } else {
                    setFlags((prev) => ({ ...prev, [item.key]: e.target.checked }));
                  }
                }}
              />
              <span>{item.label}</span>
            </label>
          ))}

          <button type="button" className="btn btn-sm" onClick={() => setFlags(preset.defaults)}>
            <RotateCcw size={13} aria-hidden="true" /> Reset Preset
          </button>
        </div>

        {/* Verdict Output + 10 Dimensions */}
        <div style={{ display: 'grid', gap: '0.9rem' }}>
          <div
            className="card"
            style={{
              background: result.allowed ? '#f0fdf7' : '#fef2f2',
              borderColor: result.allowed ? 'var(--sci-validated-border)' : 'var(--sci-uncertain-border)',
              borderWidth: 2,
            }}
            role="status"
            aria-live="polite"
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.55rem', marginBottom: '0.5rem' }}>
              {result.allowed ? (
                <ShieldCheck size={22} color="#047857" aria-hidden="true" />
              ) : (
                <ShieldAlert size={22} color="#b91c1c" aria-hidden="true" />
              )}
              <strong style={{ fontSize: '1.04rem', color: result.allowed ? '#047857' : '#b91c1c' }}>
                {result.allowed ? 'WARRANT PERMITTED' : 'OVERCLAIM BLOCKED BY ARCHITECTURE'}
              </strong>
            </div>

            {result.allowed ? (
              <div style={{ display: 'grid', gap: '0.4rem', fontSize: '0.86rem' }}>
                <div>
                  <strong>Issued Verdict:</strong>{' '}
                  <code style={{ fontWeight: 700, color: 'var(--sci-math)' }}>{result.verdict_status}</code>
                </div>
                <div>
                  <strong>Effective Certainty Tier (Weakest-Link Cap):</strong>{' '}
                  <span className="status-badge badge-assumption">{result.effective_tier}</span>
                </div>
                <div className="mono" style={{ fontSize: '0.75rem', color: 'var(--ink-muted)' }}>
                  <Lock size={11} aria-hidden="true" style={{ verticalAlign: 'middle', marginRight: 4 }} />
                  SHA-256 Digest: {result.warrant_digest?.slice(0, 28)}…
                </div>
                {result.load_bearing_assumptions && result.load_bearing_assumptions.length > 0 && (
                  <div style={{ marginTop: '0.35rem', paddingTop: '0.45rem', borderTop: '1px solid rgba(0,0,0,0.08)' }}>
                    <strong>Exposed Load-Bearing Assumptions (Mandatory):</strong>
                    <ul style={{ margin: '0.3rem 0 0', paddingLeft: '1.1rem', fontSize: '0.82rem' }}>
                      {result.load_bearing_assumptions.map((a) => (
                        <li key={a}>{a}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <div style={{ fontSize: '0.88rem', color: '#7f1d1d' }}>
                <div className="mono" style={{ fontSize: '0.8rem', background: '#fff5f5', padding: '0.6rem', borderRadius: 8, border: '1px solid #fecaca' }}>
                  {result.error}
                </div>
                <p style={{ marginTop: '0.55rem', marginBottom: 0 }}>
                  Notice why this matters: Formal Economics contains <strong>zero unconditional causal truth statuses</strong>. The software refuses to issue the claim until the missing evidence or assumption is fixed — or until you downgrade the claim to what the evidence actually supports!
                </p>
              </div>
            )}
          </div>

          {/* 10 Non-linear Dimensions Grid */}
          <div className="card-subtle">
            <div className="mono" style={{ fontSize: '0.73rem', fontWeight: 700, marginBottom: '0.55rem', color: 'var(--ink-muted)' }}>
              THE 10 NON-LINEAR SCIENTIFIC DIMENSIONS OF THIS CLAIM:
            </div>
            <div className="grid-2" style={{ gap: '0.45rem' }}>
              {dimensions.map((d) => (
                <div
                  key={d.name}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    gap: '0.5rem',
                    fontSize: '0.79rem',
                    padding: '0.35rem 0.55rem',
                    background: '#ffffff',
                    borderRadius: 6,
                    border: '1px solid var(--border-subtle)',
                  }}
                >
                  <span style={{ fontWeight: 600 }}>{d.name}</span>
                  <span className="mono" style={{ color: 'var(--ink-secondary)', textAlign: 'right' }}>{d.status}</span>
                </div>
              ))}
            </div>
          </div>

          {liveResp && (
            <div style={{ fontSize: '0.78rem', color: 'var(--sci-validated)', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
              <Cpu size={14} aria-hidden="true" />
              Validated live by actual Milestone 7 Python <code>issue_scientific_verdict()</code> (commit {liveResp.git_commit}).
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export function Lesson9({ depth, onSelectLesson, onOpenGlossary, m7Health }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={9}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <>
          <p>Compare these four sentences about government spending and inflation:</p>
          <ol style={{ margin: '0 0 0.6rem', paddingLeft: '1.3rem', color: 'var(--ink-secondary)' }}>
            <li>&ldquo;Government spending causes inflation.&rdquo;</li>
            <li>&ldquo;Government spending predicts inflation in this dataset.&rdquo;</li>
            <li>&ldquo;Government spending increases inflation in this particular mathematical model.&rdquo;</li>
            <li>&ldquo;A specified fiscal intervention increased inflation under particular identification assumptions.&rdquo;</li>
          </ol>
          <p style={{ marginBottom: 0 }}>
            In public debates, people jump casually from #2 or #3 straight to #1. How do you build a scientific system that makes that leap <strong>impossible by construction</strong>?
          </p>
        </>
      }
      thinkPrompt={{
        question: 'Do those four statements mean the same thing scientifically?',
        options: [
          'Basically yes — they all point in the same direction',
          'No — each requires a completely different kind of evidence and carries a different certainty limit',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Exactly!</strong> Statement #2 needs no causal graph at all; #3 needs a formal proof; #4 needs both identification AND empirical estimation while exposing every unverified assumption; and #1 is too vague and unconditional to ever be warranted!
            </span>
          ) : (
            <span>
              <strong>Try switching between the presets below!</strong> Watch how a predictive claim (#2) passes cleanly without a causal graph, while trying to promote that same regression to a causal verdict is immediately blocked!
            </span>
          ),
      }}
      interactiveLab={<WarrantInspectorLab m7Health={m7Health} />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          Scientific knowledge is not a single ladder where &ldquo;more math&rdquo; or &ldquo;more data&rdquo; automatically equals truth. An accounting identity needs bookkeeping verification, not causal identification; a causal claim needs identification, valid timing, valid measurement, precision, AND explicit exposure of every unverified assumption.
        </p>
      }
      scientificConcept={{
        name: 'Scientific Warrant Architecture & Charter Tiers T1–T8',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            A <GlossaryTerm id="warrant" onOpenGlossary={onOpenGlossary}>scientific warrant</GlossaryTerm> is like an airline pre-flight checklist enforced by software: you cannot take off with a &ldquo;Causal Effect&rdquo; label unless every required check passes, and your conclusion&apos;s <GlossaryTerm id="certainty-tiers" onOpenGlossary={onOpenGlossary}>certainty tier</GlossaryTerm> automatically drops to its weakest assumption.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            Milestone 7 blocks all 9 prohibited promotions from the project directive (correlation→cause, assumed graph→verified, weak IV→contradicted, insignificant→zero without TOST, raw GoF→missing mechanism, hypothetical→empirical, developer self-test→independent validation, fixed-library→discovery, and JSON forgery).
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            Implemented in <code>m7/epistemology/schema.py</code> and <code>verdicts.py</code> using private <code>_VERDICT_TOKEN</code> construction, immutable <code>__slots__</code>, SHA-256 <code>warrant_digest</code>, and re-validation on load (<code>ScientificVerdict.from_dict()</code>). Honestly notes that Python enforcement is API-level, unlike Lean 4&apos;s memory-isolated kernel.
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Every Milestone 7 estimation, audit, design, and inadequacy pipeline must emit an immutable <code>ScientificVerdict</code> verified through <code>issue_scientific_verdict()</code>.
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          13 of 13 adversarial promotion &amp; JSON forgery tests pass in <code>test_adversarial_warrants.py</code> (M7 v7.0.1, developer-tested, awaiting Claude&apos;s blind review).
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          Awaiting independent adversarial fuzzing in Claude&apos;s sealed Milestone 7 review; Python guards cannot prevent deliberate in-process memory reflection unlike Lean 4.
        </p>
      }
    />
  );
}

/* ============================================================================
   LESSON 10: WHAT EVIDENCE WOULD RESOLVE THE DISAGREEMENT? (FLAGSHIP GAME!)
   ============================================================================ */

interface HypothesisDef {
  id: 'H1_OIL' | 'H2_DEMAND' | 'H3_FISCAL' | 'H4_WAGE';
  name: string;
  color: string;
  shortDesc: string;
}

const GAME_HYPOTHESES: HypothesisDef[] = [
  { id: 'H1_OIL', name: 'Oil / Energy Supply Shock', color: '#ea580c', shortDesc: 'External oil disruption raises prices, lowers industrial output, shifts inventories.' },
  { id: 'H2_DEMAND', name: 'Global / Household Demand Boom', color: '#2563eb', shortDesc: 'Surging spending raises prices, industrial production, AND capacity utilization.' },
  { id: 'H3_FISCAL', name: 'Fiscal Deficit Expectations', color: '#7c3aed', shortDesc: 'Unbacked deficit news shifts long-run inflation expectations sharply upward.' },
  { id: 'H4_WAGE', name: 'Wage–Profit Margin Spiral', color: '#0d9488', shortDesc: 'Tight labor markets and rising markups push core prices up without oil shocks.' },
];

interface InvestigationOpt {
  id: string;
  name: string;
  cost: number;
  nominalEig: number;
  robustEig: number;
  errorRiskIfFails: number;
  assumptionFragile: boolean;
  assumptionNote: string;
  /** Likelihood vector P(evidence | H_k) when hidden truth is H1_OIL (default) or H2_DEMAND */
  likelihoodUnderTruth: Record<HypothesisDef['id'], number[]>;
  findingUnderTruth: Record<HypothesisDef['id'], string>;
  contaminatedFinding?: string;
  contaminatedLikelihood?: number[];
}

const INVESTIGATIONS: InvestigationOpt[] = [
  {
    id: 'more_prices',
    name: 'Collect More Headline Price Data',
    cost: 15,
    nominalEig: 0.08,
    robustEig: 0.08,
    errorRiskIfFails: 0.01,
    assumptionFragile: false,
    assumptionNote: 'Low risk — simply measures headline CPI more finely.',
    likelihoodUnderTruth: {
      H1_OIL: [0.27, 0.26, 0.24, 0.23],
      H2_DEMAND: [0.25, 0.27, 0.25, 0.23],
      H3_FISCAL: [0.24, 0.24, 0.28, 0.24],
      H4_WAGE: [0.24, 0.24, 0.25, 0.27],
    },
    findingUnderTruth: {
      H1_OIL: 'Prices are indeed up +7.1% — but ALL FOUR theories already predicted rising prices! Almost zero discrimination.',
      H2_DEMAND: 'Prices are indeed up +7.1% — all four theories fit this equally well. Barely moves beliefs.',
      H3_FISCAL: 'Prices are up +7.1% — every hypothesis predicted this.',
      H4_WAGE: 'Prices are up +7.1% — every hypothesis predicted this.',
    },
  },
  {
    id: 'inventories',
    name: 'Examine Oil & Industrial Inventories',
    cost: 25,
    nominalEig: 0.64,
    robustEig: 0.61,
    errorRiskIfFails: 0.03,
    assumptionFragile: false,
    assumptionNote: 'Clean physical stock-flow signature (Känzig 2021): supply-news shocks trigger precautionary inventory builds.',
    likelihoodUnderTruth: {
      H1_OIL: [0.68, 0.14, 0.09, 0.09],
      H2_DEMAND: [0.12, 0.62, 0.14, 0.12],
      H3_FISCAL: [0.14, 0.22, 0.42, 0.22],
      H4_WAGE: [0.14, 0.22, 0.22, 0.42],
    },
    findingUnderTruth: {
      H1_OIL: 'Precautionary crude inventories ROSE sharply (+0.9%) alongside higher oil futures — classic supply-news signature!',
      H2_DEMAND: 'Inventories were drawn down rapidly as surging buyers emptied warehouses — strong demand-boom signature!',
      H3_FISCAL: 'Inventories stayed nearly flat — argues against pure oil-supply or physical demand-boom stories.',
      H4_WAGE: 'Inventories stayed near normal — points away from physical oil scarcity.',
    },
  },
  {
    id: 'indpro',
    name: 'Measure Industrial Production (IP)',
    cost: 20,
    nominalEig: 0.72,
    robustEig: 0.69,
    errorRiskIfFails: 0.02,
    assumptionFragile: false,
    assumptionNote: 'Strong sign separation: supply shocks LOWER factory output while demand booms RAISE it!',
    likelihoodUnderTruth: {
      H1_OIL: [0.70, 0.06, 0.12, 0.12],
      H2_DEMAND: [0.06, 0.70, 0.12, 0.12],
      H3_FISCAL: [0.16, 0.30, 0.34, 0.20],
      H4_WAGE: [0.18, 0.24, 0.20, 0.38],
    },
    findingUnderTruth: {
      H1_OIL: 'Industrial production FELL −0.9% even as prices jumped! That strongly refutes a pure demand boom.',
      H2_DEMAND: 'Industrial production SURGED +1.8% alongside prices! That strongly refutes a pure supply contraction.',
      H3_FISCAL: 'Industrial production rose slightly — consistent with fiscal demand, mildly against pure oil contraction.',
      H4_WAGE: 'Industrial production was flat while unit labor costs climbed.',
    },
  },
  {
    id: 'opec_proxy',
    name: 'External Oil-Supply Disturbance (OPEC Proxy)',
    cost: 30,
    nominalEig: 0.92,
    robustEig: 0.42,
    errorRiskIfFails: 0.44,
    assumptionFragile: true,
    assumptionNote: 'HIGHEST nominal EIG (0.92 bits), BUT relies on exclusion: if OPEC announcements leak global-demand news, naive updating causes confident errors!',
    likelihoodUnderTruth: {
      H1_OIL: [0.85, 0.05, 0.05, 0.05],
      H2_DEMAND: [0.08, 0.76, 0.08, 0.08],
      H3_FISCAL: [0.09, 0.18, 0.55, 0.18],
      H4_WAGE: [0.09, 0.18, 0.18, 0.55],
    },
    findingUnderTruth: {
      H1_OIL: 'Clean OPEC supply-cut surprise immediately moved oil futures & CPI — decisive evidence for Oil Supply Shock (IF exclusion holds!).',
      H2_DEMAND: 'OPEC surprise did NOT explain the price surge — global demand dominates.',
      H3_FISCAL: 'OPEC surprises were quiet during the surge — points away from oil supply.',
      H4_WAGE: 'OPEC surprises were quiet during the surge — points toward domestic wage/margin channels.',
    },
    contaminatedFinding:
      'TRAP TRIGGERED! The proxy was secretly contaminated by OPEC reacting to global demand news — a naive analyst becomes 95% confident in the WRONG theory!',
    contaminatedLikelihood: [0.05, 0.88, 0.04, 0.03], // points strongly to H2_DEMAND even when truth is H1_OIL!
  },
  {
    id: 'household_spending',
    name: 'Examine Household Spending Flows',
    cost: 20,
    nominalEig: 0.51,
    robustEig: 0.49,
    errorRiskIfFails: 0.04,
    assumptionFragile: false,
    assumptionNote: 'Separates broad consumer spending surges from narrow energy-cost shocks.',
    likelihoodUnderTruth: {
      H1_OIL: [0.48, 0.12, 0.20, 0.20],
      H2_DEMAND: [0.09, 0.64, 0.17, 0.10],
      H3_FISCAL: [0.12, 0.34, 0.42, 0.12],
      H4_WAGE: [0.18, 0.22, 0.20, 0.40],
    },
    findingUnderTruth: {
      H1_OIL: 'Real non-energy household spending actually dipped as fuel bills ate budgets — against a broad demand boom.',
      H2_DEMAND: 'Real spending surged across restaurants, durables, and travel — strong demand signal.',
      H3_FISCAL: 'Spending rose right after fiscal transfer mailings — supports fiscal/demand channel.',
      H4_WAGE: 'Spending stayed moderate while wage bills climbed.',
    },
  },
  {
    id: 'capacity',
    name: 'Collect Capacity-Utilization Data',
    cost: 25,
    nominalEig: 0.54,
    robustEig: 0.50,
    errorRiskIfFails: 0.04,
    assumptionFragile: false,
    assumptionNote: 'Measures whether factories are hitting physical bottlenecks.',
    likelihoodUnderTruth: {
      H1_OIL: [0.50, 0.14, 0.18, 0.18],
      H2_DEMAND: [0.10, 0.60, 0.16, 0.14],
      H3_FISCAL: [0.16, 0.28, 0.38, 0.18],
      H4_WAGE: [0.16, 0.24, 0.18, 0.42],
    },
    findingUnderTruth: {
      H1_OIL: 'Factory capacity utilization dropped as energy-intensive plants idled lines.',
      H2_DEMAND: 'Factory utilization hit 94% ceiling — clear overheating.',
      H3_FISCAL: 'Utilization stayed moderate (~80%).',
      H4_WAGE: 'Utilization steady, labor vacancies at record highs.',
    },
  },
  {
    id: 'expectations',
    name: 'Investigate Long-Run Inflation Expectations',
    cost: 20,
    nominalEig: 0.58,
    robustEig: 0.54,
    errorRiskIfFails: 0.05,
    assumptionFragile: false,
    assumptionNote: 'Directly probes fiscal-valuation / unanchored expectations hypotheses.',
    likelihoodUnderTruth: {
      H1_OIL: [0.46, 0.22, 0.08, 0.24],
      H2_DEMAND: [0.20, 0.46, 0.14, 0.20],
      H3_FISCAL: [0.06, 0.12, 0.72, 0.10],
      H4_WAGE: [0.18, 0.18, 0.14, 0.50],
    },
    findingUnderTruth: {
      H1_OIL: '5-year breakeven inflation expectations stayed anchored near 2.2% — strong evidence AGAINST unbacked fiscal panic.',
      H2_DEMAND: 'Near-term expectations jumped while 5-year expectations crept up modestly.',
      H3_FISCAL: '5-year inflation expectations surged above 4.0% right after deficit news — classic FTPL signature!',
      H4_WAGE: 'Survey wage-growth expectations climbed across union & non-union contracts.',
    },
  },
];

function entropyBits(probs: number[]): number {
  let h = 0;
  for (const p of probs) {
    if (p > 1e-12) h -= p * Math.log2(p);
  }
  return h;
}

function ExperimentSelectionGame() {
  const [hiddenTruth, setHiddenTruth] = useState<HypothesisDef['id']>('H1_OIL');
  const [proxyContaminated, setProxyContaminated] = useState(false);
  const [budgetLeft, setBudgetLeft] = useState(100);
  const [runIds, setRunIds] = useState<string[]>([]);
  const [probs, setProbs] = useState<number[]>([0.25, 0.25, 0.25, 0.25]);
  const [log, setLog] = useState<Array<{ name: string; cost: number; finding: string; ig: number; trap?: boolean }>>([]);
  const [showCompare, setShowCompare] = useState(false);
  const [revealedTruth, setRevealedTruth] = useState(false);

  const resetGame = (newTruth?: HypothesisDef['id'], contaminated?: boolean) => {
    const t = newTruth ?? hiddenTruth;
    setHiddenTruth(t);
    if (contaminated !== undefined) setProxyContaminated(contaminated);
    setBudgetLeft(100);
    setRunIds([]);
    setProbs([0.25, 0.25, 0.25, 0.25]);
    setLog([]);
    setShowCompare(false);
    setRevealedTruth(false);
  };

  const runInvestigation = (opt: InvestigationOpt) => {
    if (runIds.includes(opt.id) || budgetLeft < opt.cost) return;
    const useContam = opt.assumptionFragile && proxyContaminated && opt.contaminatedLikelihood;
    const lik = useContam ? opt.contaminatedLikelihood! : opt.likelihoodUnderTruth[hiddenTruth];
    const finding = useContam ? opt.contaminatedFinding! : opt.findingUnderTruth[hiddenTruth];

    const hBefore = entropyBits(probs);
    const unnorm = probs.map((p, i) => p * lik[i]);
    const sum = unnorm.reduce((a, b) => a + b, 0);
    const nextProbs = unnorm.map((u) => u / Math.max(1e-12, sum));
    const hAfter = entropyBits(nextProbs);
    const ig = Math.max(0, hBefore - hAfter);

    setBudgetLeft((b) => b - opt.cost);
    setRunIds((ids) => [...ids, opt.id]);
    setProbs(nextProbs);
    setLog((prev) => [{ name: opt.name, cost: opt.cost, finding, ig, trap: Boolean(useContam) }, ...prev]);
  };

  const totalInfoGained = Math.max(0, 2.0 - entropyBits(probs)); // Prior entropy of 4 uniform hypotheses = log2(4) = 2.0 bits
  const topIdx = probs.indexOf(Math.max(...probs));
  const m6B2 = RESEARCH_SNAPSHOT.m6_independent_review_aggregate.part_B_metrics.B2_independent_bits_about_truth;

  // M7 BOED optimal recommendation under current assumption risk
  const sortedByRobust = useMemo(
    () => [...INVESTIGATIONS].sort((a, b) => (b.robustEig - 0.5 * b.errorRiskIfFails) - (a.robustEig - 0.5 * a.errorRiskIfFails)),
    []
  );

  return (
    <div style={{ display: 'grid', gap: '1.15rem' }}>
      <div className="lab-panel">
        <div className="lab-header">
          <div>
            <h3 style={{ marginBottom: '0.25rem' }}>
              Flagship Research-Budget Game: Resolve the Inflation Mystery
            </h3>
            <p style={{ fontSize: '0.85rem', color: 'var(--ink-secondary)', margin: 0 }}>
              Inflation just jumped to <strong>7.2%</strong>. Four rival explanations fit the headline price chart equally well (25% each). You have <strong>$100</strong>. Spend your budget wisely to discover the hidden driver — then compare your strategy against Formal Economics&apos; Bayesian Experimental Design (BOED) engine!
            </p>
          </div>
          <StatusBadge kind="actual" customLabel="BOED Game + M6/M7 Engine Comparison" />
        </div>

        {/* Scenario Mode Toggles */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap', marginBottom: '1rem' }}>
          <div className="pill-row">
            <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem', fontSize: '0.84rem', background: proxyContaminated ? '#fee2e2' : 'var(--bg-subtle)', padding: '0.35rem 0.75rem', borderRadius: 99, border: `1px solid ${proxyContaminated ? '#ef4444' : 'var(--border-subtle)'}`, cursor: 'pointer' }}>
              <input
                type="checkbox"
                checked={proxyContaminated}
                onChange={(e) => resetGame(hiddenTruth, e.target.checked)}
              />
              <span>
                <strong>Assumption-Failure Mode:</strong> Contaminate OPEC Proxy with Demand News!
              </span>
            </label>
          </div>
          <div className="pill-row">
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => {
                const rng = mulberry32(Date.now());
                const keys: HypothesisDef['id'][] = ['H1_OIL', 'H2_DEMAND', 'H3_FISCAL', 'H4_WAGE'];
                const pick = keys[Math.floor(rng() * keys.length)];
                resetGame(pick);
              }}
            >
              Randomize Hidden Economy
            </button>
            <button type="button" className="btn btn-sm" onClick={() => resetGame('H1_OIL', false)}>
              <RotateCcw size={13} aria-hidden="true" /> Reset Game
            </button>
          </div>
        </div>

        <div className="lab-split">
          {/* Left: Investigation Menu */}
          <div style={{ display: 'grid', gap: '0.55rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
              <strong style={{ fontSize: '0.88rem' }}>Available Investigations</strong>
              <span className="mono" style={{ fontSize: '0.92rem', fontWeight: 700, color: budgetLeft >= 20 ? 'var(--sci-validated)' : 'var(--sci-uncertain)' }}>
                Budget Left: ${budgetLeft}
              </span>
            </div>

            {INVESTIGATIONS.map((opt) => {
              const done = runIds.includes(opt.id);
              const cantAfford = budgetLeft < opt.cost;
              return (
                <button
                  key={opt.id}
                  type="button"
                  disabled={done || cantAfford}
                  onClick={() => runInvestigation(opt)}
                  style={{
                    textAlign: 'left',
                    padding: '0.68rem 0.8rem',
                    borderRadius: 10,
                    border: done ? '1.5px solid var(--sci-validated)' : '1px solid var(--border-strong)',
                    background: done ? '#f0fdf7' : '#ffffff',
                    cursor: done || cantAfford ? 'not-allowed' : 'pointer',
                    opacity: cantAfford && !done ? 0.55 : 1,
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '0.4rem' }}>
                    <strong style={{ fontSize: '0.85rem', color: 'var(--ink-primary)' }}>
                      {done ? '✓ ' : ''}
                      {opt.name}
                    </strong>
                    <span className="mono" style={{ fontSize: '0.78rem', fontWeight: 700, color: 'var(--sci-observation)' }}>
                      ${opt.cost}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.76rem', color: 'var(--ink-muted)', marginTop: '0.22rem', lineHeight: 1.4 }}>
                    {opt.assumptionFragile ? '⚠ High nominal info, fragile assumption (test carefully!)' : opt.assumptionNote}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Right: Live Bayesian Belief Bars + Evidence Log */}
          <div style={{ display: 'grid', gap: '0.95rem' }}>
            <div className="grid-3">
              <div className="metric-tile">
                <div className="metric-tile-label">Your Leading Hypothesis</div>
                <div style={{ fontWeight: 700, fontSize: '0.92rem', marginTop: '0.25rem', color: GAME_HYPOTHESES[topIdx].color }}>
                  {GAME_HYPOTHESES[topIdx].name}
                </div>
              </div>
              <div className="metric-tile">
                <div className="metric-tile-label">Information Gained</div>
                <div className="metric-tile-value" style={{ color: 'var(--sci-math)' }}>
                  {totalInfoGained.toFixed(2)} bits
                </div>
                <div style={{ fontSize: '0.72rem', color: 'var(--ink-muted)' }}>Out of 2.00 max bits</div>
              </div>
              <div className="metric-tile">
                <div className="metric-tile-label">Investigations Run</div>
                <div className="metric-tile-value">{runIds.length}</div>
                <div style={{ fontSize: '0.72rem', color: 'var(--ink-muted)' }}>${100 - budgetLeft} spent</div>
              </div>
            </div>

            {/* Animated Posterior Probability Bars */}
            <div className="card-subtle" style={{ background: '#ffffff' }}>
              <div className="mono" style={{ fontSize: '0.74rem', fontWeight: 700, marginBottom: '0.6rem', color: 'var(--ink-muted)' }}>
                YOUR UPDATED BELIEFS (LIBRARY-CONDITIONAL BAYESIAN POSTERIORS):
              </div>
              <div style={{ display: 'grid', gap: '0.65rem' }}>
                {GAME_HYPOTHESES.map((h, i) => {
                  const pct = probs[i] * 100;
                  const isTruth = revealedTruth && h.id === hiddenTruth;
                  return (
                    <div key={h.id}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.84rem', marginBottom: '0.2rem' }}>
                        <span style={{ fontWeight: 650 }}>
                          {h.name}{' '}
                          {isTruth && (
                            <span className="status-badge badge-validated" style={{ marginLeft: 6 }}>
                              TRUE HIDDEN CAUSE
                            </span>
                          )}
                        </span>
                        <span className="mono" style={{ fontWeight: 700, color: h.color }}>
                          {pct.toFixed(1)}%
                        </span>
                      </div>
                      <div style={{ height: 14, background: '#ece7dd', borderRadius: 99, overflow: 'hidden' }}>
                        <div
                          style={{
                            width: `${pct}%`,
                            height: '100%',
                            background: h.color,
                            borderRadius: 99,
                            transition: 'width 320ms ease',
                          }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Evidence Log */}
            {log.length > 0 && (
              <div className="card-subtle" style={{ maxHeight: 200, overflowY: 'auto' }}>
                <div className="mono" style={{ fontSize: '0.72rem', fontWeight: 700, marginBottom: '0.45rem', color: 'var(--ink-muted)' }}>
                  EVIDENCE RECEIVED:
                </div>
                <div style={{ display: 'grid', gap: '0.45rem' }}>
                  {log.map((entry, idx) => (
                    <div
                      key={idx}
                      style={{
                        padding: '0.5rem 0.65rem',
                        borderRadius: 8,
                        background: entry.trap ? '#fef2f2' : '#ffffff',
                        border: `1px solid ${entry.trap ? '#fca5a5' : 'var(--border-subtle)'}`,
                        fontSize: '0.82rem',
                      }}
                    >
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700 }}>
                        <span>{entry.name} (${entry.cost})</span>
                        <span className="mono" style={{ color: 'var(--sci-math)' }}>+{entry.ig.toFixed(2)} bits</span>
                      </div>
                      <div style={{ color: 'var(--ink-secondary)', marginTop: 2 }}>{entry.finding}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Reveal & Compare Controls */}
            <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap' }}>
              <button type="button" className="btn btn-primary" onClick={() => setShowCompare((v) => !v)}>
                <Sparkles size={15} aria-hidden="true" />
                {showCompare ? 'Hide Engine Comparison' : 'Compare vs. Formal Economics BOED Engine'}
              </button>
              <button type="button" className="btn" onClick={() => setRevealedTruth((v) => !v)}>
                {revealedTruth ? 'Hide Hidden Economy' : 'Reveal True Hidden Economy'}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Engine Comparison Panel */}
      {showCompare && (
        <div className="card" style={{ borderColor: 'var(--sci-math-border)', background: '#faf9ff' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '0.5rem', marginBottom: '0.75rem' }}>
            <h3>How Formal Economics&apos; Experiment-Selection Engine Ranks These 7 Options</h3>
            <StatusBadge kind="validated" customLabel="M6 Validated In-Library + M7 Assumption-Aware Repair" />
          </div>
          <p style={{ fontSize: '0.86rem', color: 'var(--ink-secondary)' }}>
            Look at the difference between <strong>Nominal EIG</strong> (assuming every experiment&apos;s assumptions hold with 100% certainty — Milestone 6) and <strong>Assumption-Robust EIG</strong> (Milestone 7):
          </p>
          <div className="data-table-wrap" style={{ marginBottom: '0.9rem' }}>
            <table className="sci-table">
              <caption>Candidate Investigations Ranked by M7 Assumption-Robust Value</caption>
              <thead>
                <tr>
                  <th scope="col">Investigation</th>
                  <th scope="col">Cost</th>
                  <th scope="col">Nominal EIG (M6)</th>
                  <th scope="col">Assumption-Robust EIG (M7)</th>
                  <th scope="col">Confident-Wrong Risk</th>
                </tr>
              </thead>
              <tbody>
                {sortedByRobust.map((opt) => (
                  <tr key={opt.id}>
                    <td>
                      <strong>{opt.name}</strong>
                      {opt.assumptionFragile && (
                        <span className="status-badge badge-warning" style={{ marginLeft: 6 }}>
                          Validate First!
                        </span>
                      )}
                    </td>
                    <td className="mono">${opt.cost}</td>
                    <td className="mono">{opt.nominalEig.toFixed(2)} bits</td>
                    <td className="mono" style={{ fontWeight: 700, color: 'var(--sci-math)' }}>{opt.robustEig.toFixed(2)} bits</td>
                    <td className="mono" style={{ color: opt.errorRiskIfFails > 0.15 ? 'var(--sci-uncertain)' : 'var(--sci-validated)', fontWeight: 600 }}>
                      {(opt.errorRiskIfFails * 100).toFixed(0)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="callout callout-validated" style={{ fontSize: '0.85rem' }}>
            <strong>Real Independent Blind-Review Benchmark (M6 Sealed Suite B2, imported from <code>sealed_scores_aggregate.json</code>):</strong>{' '}
            When the true mechanism was inside the library, Formal Economics&apos; BOED engine gained <strong>{m6B2.mean_bits.BOED.toFixed(3)} bits</strong> — crushing <em>Collecting More Observational Data</em> (<strong>{m6B2.mean_bits.MoreObs.toFixed(3)} bits</strong>) and <em>Random Choice</em> (<strong>{m6B2.mean_bits.Random.toFixed(3)} bits</strong>), and matching a true-world Oracle ({m6B2.mean_bits.Oracle_true_world.toFixed(3)} bits)! However, when experiment assumptions failed (M6 B7), naive BOED made <strong>60% confident errors</strong> — which is why Milestone 7 added assumption-robust EIG and <code>RECOMMEND_VALIDATE_ASSUMPTIONS_BEFORE_DISCRIMINATION</code>!
          </div>
        </div>
      )}
    </div>
  );
}

export function Lesson10({ depth, onSelectLesson, onOpenGlossary }: LessonProps) {
  return (
    <LessonScaffold
      lessonId={10}
      depth={depth}
      onSelectLesson={onSelectLesson}
      problemIntro={
        <p style={{ marginBottom: 0 }}>
          Suppose four economists disagree about why inflation surged, and you have a limited research budget to collect new evidence. Should you just gather <strong>more price measurements</strong>, or pick a specific measurement where the four theories make <em>opposite</em> predictions?
        </p>
      }
      thinkPrompt={{
        question: 'If all four competing inflation theories already predict rising headline prices, how much does collecting 100 more headline price readings help settle the debate?',
        options: [
          'A lot — more data is always the best way to resolve a disagreement',
          'Almost nothing — you need an observation where the rival theories disagree!',
        ],
        feedback: (idx) =>
          idx === 1 ? (
            <span>
              <strong>Bullseye!</strong> That is the core intuition behind <em>Expected Information Gain</em>. Try spending $15 on &ldquo;More Headline Prices&rdquo; vs $20 on &ldquo;Industrial Production&rdquo; in the game below!
            </span>
          ) : (
            <span>
              <strong>Test it in the game below!</strong> Notice how &ldquo;Collect More Headline Prices&rdquo; barely moves the four belief bars, while measuring Industrial Production or Inventories splits the rival theories wide open!
            </span>
          ),
      }}
      interactiveLab={<ExperimentSelectionGame />}
      whyItHappens={
        <p style={{ marginBottom: 0 }}>
          Not all data are equally informative. Evidence resolves a disagreement only when competing theories predict <strong>different distributions</strong> for that observation. Even more subtly, an experiment with huge nominal information gain can backfire catastrophically if its hidden identifying assumption fails!
        </p>
      }
      scientificConcept={{
        name: 'Expected Information Gain (EIG) & Assumption-Aware BOED',
        intuitive: (
          <p style={{ marginBottom: 0 }}>
            <GlossaryTerm id="eig" onOpenGlossary={onOpenGlossary}>Expected Information Gain (EIG)</GlossaryTerm> measures — in bits, like the game Twenty Questions — how much a proposed investigation is expected to shrink your uncertainty among competing explanations.
          </p>
        ),
        scientific: (
          <p style={{ marginBottom: 0 }}>
            Bayesian Optimal Experimental Design (BOED) was the <strong>single strongest independently validated capability</strong> of Milestone 6 (+0.77 bits over more observational data). Milestone 7 fixed two defects Claude found: removing the +0.25-bit upward EIG bias on identical hypotheses (<code>T10: 0.160 → 0.000 bits</code>) and incorporating assumption-failure risk, duplicate-data rejection, and <code>N_eff</code> autocorrelation tempering.
          </p>
        ),
        technical: (
          <p style={{ marginBottom: 0 }}>
            Defined as mutual information <code>I(H; Y_e) = E[log₂ p(Y_e | H) − log₂ p(Y_e)]</code>. Implemented with strictly disjoint outer/inner Monte Carlo draws in <code>m7/experiments/designer.py</code> (<code>compute_unbiased_eig</code>, <code>rank_experiments</code>, <code>update_hypotheses_sequentially</code>).
          </p>
        ),
      }}
      howProjectAddresses={
        <p style={{ margin: 0 }}>
          Instead of arguing endlessly over exhausted aggregate time series, Formal Economics asks: <em>what specific new observation or natural experiment would actually separate the competing theories — and should we validate its assumptions first?</em>
        </p>
      }
      accomplished={
        <p style={{ margin: 0 }}>
          In-library BOED independently validated in M6 (<code>0.907</code> vs <code>0.134</code> bits for more data); M7 added assumption-robust EIG, deduplication, and <code>N_eff</code> tempering (developer <code>S09</code>: 0% confident-wrong vs 40% naive; awaiting blind review).
        </p>
      }
      unresolved={
        <p style={{ margin: 0 }}>
          Posteriors are strictly <strong>conditional on the candidate library</strong> (`library_conditional_only=True`): BOED alone cannot invent a 5th explanation that nobody supplied — which leads directly to Lesson 11!
        </p>
      }
    />
  );
}
