/**
 * Deterministic seeded PRNG and statistical helpers for reproducible
 * browser-side educational simulations.
 */

export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function makeNormalRng(seed: number): () => number {
  const rand = mulberry32(seed);
  let spare: number | null = null;
  return () => {
    if (spare !== null) {
      const val = spare;
      spare = null;
      return val;
    }
    let u = 0;
    let v = 0;
    while (u === 0) u = rand();
    while (v === 0) v = rand();
    const mag = Math.sqrt(-2.0 * Math.log(u));
    spare = mag * Math.sin(2.0 * Math.PI * v);
    return mag * Math.cos(2.0 * Math.PI * v);
  };
}

export function mean(xs: number[]): number {
  if (xs.length === 0) return 0;
  let s = 0;
  for (const x of xs) s += x;
  return s / xs.length;
}

export function variance(xs: number[]): number {
  if (xs.length < 2) return 0;
  const m = mean(xs);
  let s = 0;
  for (const x of xs) s += (x - m) * (x - m);
  return s / (xs.length - 1);
}

export function std(xs: number[]): number {
  return Math.sqrt(Math.max(0, variance(xs)));
}

export function covariance(xs: number[], ys: number[]): number {
  const n = Math.min(xs.length, ys.length);
  if (n < 2) return 0;
  const mx = mean(xs);
  const my = mean(ys);
  let s = 0;
  for (let i = 0; i < n; i++) s += (xs[i] - mx) * (ys[i] - my);
  return s / (n - 1);
}

export function correlation(xs: number[], ys: number[]): number {
  const sx = std(xs);
  const sy = std(ys);
  if (sx < 1e-10 || sy < 1e-10) return 0;
  return covariance(xs, ys) / (sx * sy);
}

/** Simple OLS: y = a + b*x */
export function simpleOls(
  xs: number[],
  ys: number[]
): {
  intercept: number;
  slope: number;
  se: number;
  ci95: [number, number];
  tStat: number;
  pValue: number;
  r2: number;
} {
  const n = Math.min(xs.length, ys.length);
  const mx = mean(xs);
  const my = mean(ys);
  let sxx = 0;
  let sxy = 0;
  let syy = 0;
  for (let i = 0; i < n; i++) {
    const dx = xs[i] - mx;
    const dy = ys[i] - my;
    sxx += dx * dx;
    sxy += dx * dy;
    syy += dy * dy;
  }
  const slope = sxx > 1e-12 ? sxy / sxx : 0;
  const intercept = my - slope * mx;
  let sse = 0;
  for (let i = 0; i < n; i++) {
    const e = ys[i] - (intercept + slope * xs[i]);
    sse += e * e;
  }
  const df = Math.max(1, n - 2);
  const s2 = sse / df;
  const se = sxx > 1e-12 ? Math.sqrt(s2 / sxx) : 0;
  const tCrit = n > 60 ? 1.98 : 2.04;
  const tStat = se > 1e-12 ? slope / se : 0;
  const pValue = twoSidedNormalP(tStat);
  const r2 = syy > 1e-12 ? Math.max(0, 1 - sse / syy) : 0;
  return {
    intercept,
    slope,
    se,
    ci95: [slope - tCrit * se, slope + tCrit * se],
    tStat,
    pValue,
    r2,
  };
}

/** Multiple OLS with intercept: y = b0 + b1*x + b2*w */
export function multipleOls2(
  xs: number[],
  ws: number[],
  ys: number[]
): {
  betaX: number;
  betaW: number;
  intercept: number;
  seX: number;
  ci95X: [number, number];
} {
  const n = Math.min(xs.length, ws.length, ys.length);
  // Residualize x and y on w using Frisch-Waugh-Lovell
  const regXW = simpleOls(ws, xs);
  const regYW = simpleOls(ws, ys);
  const xRes = xs.map((x, i) => x - (regXW.intercept + regXW.slope * ws[i]));
  const yRes = ys.map((y, i) => y - (regYW.intercept + regYW.slope * ws[i]));
  let sxx = 0;
  let sxy = 0;
  for (let i = 0; i < n; i++) {
    sxx += xRes[i] * xRes[i];
    sxy += xRes[i] * yRes[i];
  }
  const betaX = sxx > 1e-12 ? sxy / sxx : 0;
  const betaW = regYW.slope - betaX * regXW.slope;
  const intercept = mean(ys) - betaX * mean(xs) - betaW * mean(ws);
  let sse = 0;
  for (let i = 0; i < n; i++) {
    const e = ys[i] - (intercept + betaX * xs[i] + betaW * ws[i]);
    sse += e * e;
  }
  const df = Math.max(1, n - 3);
  const seX = sxx > 1e-12 ? Math.sqrt(sse / df / sxx) : 0;
  const tCrit = n > 60 ? 1.98 : 2.04;
  return {
    betaX,
    betaW,
    intercept,
    seX,
    ci95X: [betaX - tCrit * seX, betaX + tCrit * seX],
  };
}

/** Single-instrument 2SLS + first-stage F + exact quadratic Anderson-Rubin 95% set */
export function iv2slsWithAR(
  zs: number[],
  xs: number[],
  ys: number[]
): {
  betaIV: number;
  seIV: number;
  ci95IV: [number, number];
  firstStageF: number;
  arBounded: boolean;
  arInterval: [number, number] | null;
  arDisjoint: boolean;
} {
  const n = Math.min(zs.length, xs.length, ys.length);
  const mz = mean(zs);
  const mx = mean(xs);
  const my = mean(ys);
  const zc = zs.map((v) => v - mz);
  const xc = xs.map((v) => v - mx);
  const yc = ys.map((v) => v - my);

  let szz = 0;
  let szx = 0;
  let szy = 0;
  for (let i = 0; i < n; i++) {
    szz += zc[i] * zc[i];
    szx += zc[i] * xc[i];
    szy += zc[i] * yc[i];
  }
  const pi = szz > 1e-12 ? szx / szz : 0;
  const rf = szz > 1e-12 ? szy / szz : 0;
  const betaIV = Math.abs(szx) > 1e-12 ? szy / szx : 0;

  // First-stage F
  let ssRes1 = 0;
  for (let i = 0; i < n; i++) {
    const e1 = xc[i] - pi * zc[i];
    ssRes1 += e1 * e1;
  }
  const s2_1 = ssRes1 / Math.max(1, n - 2);
  const sePi = szz > 1e-12 ? Math.sqrt(s2_1 / szz) : 1e6;
  const firstStageF = (pi / Math.max(sePi, 1e-12)) ** 2;

  // 2SLS SE
  let ssRes2 = 0;
  for (let i = 0; i < n; i++) {
    const e2 = yc[i] - betaIV * xc[i];
    ssRes2 += e2 * e2;
  }
  const s2_2 = ssRes2 / Math.max(1, n - 2);
  const xHatVar = pi * pi * szz;
  const seIV = xHatVar > 1e-12 ? Math.sqrt(s2_2 / xHatVar) : 99;
  const ci95IV: [number, number] = [betaIV - 1.96 * seIV, betaIV + 1.96 * seIV];

  // Exact Fieller / Anderson-Rubin quadratic: (rf - b*pi)^2 <= crit * Var(rf - b*pi)
  // Compute residual variance covariance of reduced-form (u_y, u_x)
  let s_yy = 0;
  let s_xx = 0;
  let s_xy = 0;
  for (let i = 0; i < n; i++) {
    const ey = yc[i] - rf * zc[i];
    const ex = xc[i] - pi * zc[i];
    s_yy += ey * ey;
    s_xx += ex * ex;
    s_xy += ey * ex;
  }
  const df = Math.max(1, n - 2);
  const vyy = s_yy / df / Math.max(szz, 1e-12);
  const vxx = s_xx / df / Math.max(szz, 1e-12);
  const vxy = s_xy / df / Math.max(szz, 1e-12);
  const crit = 3.8415; // chi2_1(0.95) ~ F(1, large)

  // A*b^2 + B*b + C <= 0
  const A = pi * pi - crit * vxx;
  const B = -2 * (pi * rf - crit * vxy);
  const C = rf * rf - crit * vyy;
  const disc = B * B - 4 * A * C;

  if (A > 0 && disc >= 0) {
    const r1 = (-B - Math.sqrt(disc)) / (2 * A);
    const r2 = (-B + Math.sqrt(disc)) / (2 * A);
    return {
      betaIV,
      seIV,
      ci95IV,
      firstStageF,
      arBounded: true,
      arInterval: [Math.min(r1, r2), Math.max(r1, r2)],
      arDisjoint: false,
    };
  }
  return {
    betaIV,
    seIV,
    ci95IV,
    firstStageF,
    arBounded: false,
    arInterval: null,
    arDisjoint: disc > 0,
  };
}

/** Approximate two-sided normal p-value using Abramowitz & Stegun erf */
export function erf(x: number): number {
  const sign = x >= 0 ? 1 : -1;
  const ax = Math.abs(x);
  const t = 1 / (1 + 0.3275911 * ax);
  const y =
    1 -
    (((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t +
      0.254829592) *
      t) *
      Math.exp(-ax * ax);
  return sign * y;
}

export function normalCdf(z: number): number {
  return 0.5 * (1 + erf(z / Math.SQRT2));
}

export function twoSidedNormalP(z: number): number {
  return Math.max(0, Math.min(1, 2 * (1 - normalCdf(Math.abs(z)))));
}

export function formatNum(v: number | null | undefined, digits = 2): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return '—';
  return v.toFixed(digits);
}

export function formatPct(v: number | null | undefined, digits = 1): string {
  if (v === null || v === undefined || !Number.isFinite(v)) return '—';
  return `${(v * 100).toFixed(digits)}%`;
}
