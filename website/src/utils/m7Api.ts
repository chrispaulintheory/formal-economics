/**
 * Client for the optional local Milestone 7 Python research engine bridge
 * (`website/server/m7_bridge.py`). Every endpoint fails gracefully so the
 * website works seamlessly both with the live Python M7 engine AND as a
 * standalone static frontend.
 */

export interface M7HealthStatus {
  connected: boolean;
  engine?: string;
  git_commit?: string;
  python?: string;
}

export interface M7TimingResponse {
  engine: string;
  git_commit: string;
  seed: number;
  n: number;
  true_beta: number;
  rho: number;
  selected_mode: string;
  selected_result: {
    mode: string;
    beta: number;
    se: number;
    ci95: [number, number] | null;
    covers_truth: boolean;
    estimator: string;
    cov_type: string;
    n_used: number;
  };
  comparison: Record<
    string,
    {
      mode: string;
      beta: number;
      se: number;
      ci95: [number, number] | null;
      covers_truth: boolean;
      estimator: string;
      cov_type: string;
      n_used: number;
    }
  >;
  points: Array<{ x: number; y: number; w: number }>;
}

export interface M7WarrantResponse {
  engine: string;
  git_commit: string;
  allowed: boolean;
  verdict_status?: string;
  effective_tier?: string;
  warrant_digest?: string;
  load_bearing_assumptions?: string[];
  error?: string;
  message: string;
}

export interface M7InadequacyResponse {
  engine: string;
  git_commit: string;
  scenario: string;
  seed: number;
  n: number;
  m7_classification: string;
  m6_naive_classification: string;
  best_raw_gof_p: number;
  n_eff: number;
  max_abs_rho1: number;
  cause_resolved: boolean;
  explanation: string;
}

export async function checkM7Health(): Promise<M7HealthStatus> {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 1600);
    const res = await fetch('/api/m7/health', { signal: controller.signal });
    clearTimeout(timer);
    if (!res.ok) return { connected: false };
    const data = await res.json();
    return {
      connected: Boolean(data.ok),
      engine: data.engine,
      git_commit: data.git_commit,
      python: data.python,
    };
  } catch {
    return { connected: false };
  }
}

export async function runLiveTimingExperiment(params: {
  seed: number;
  n: number;
  true_beta: number;
  rho: number;
  control_mode: string;
}): Promise<M7TimingResponse | null> {
  try {
    const res = await fetch('/api/m7/timing-experiment', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) return null;
    return (await res.json()) as M7TimingResponse;
  } catch {
    return null;
  }
}

export async function runLiveWarrantValidation(
  payload: Record<string, unknown>
): Promise<M7WarrantResponse | null> {
  try {
    const res = await fetch('/api/m7/warrant-validate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!res.ok) return null;
    return (await res.json()) as M7WarrantResponse;
  } catch {
    return null;
  }
}

export async function runLiveInadequacyDiagnosis(params: {
  scenario: string;
  seed: number;
  n: number;
}): Promise<M7InadequacyResponse | null> {
  try {
    const res = await fetch('/api/m7/inadequacy-diagnose', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(params),
    });
    if (!res.ok) return null;
    return (await res.json()) as M7InadequacyResponse;
  } catch {
    return null;
  }
}
