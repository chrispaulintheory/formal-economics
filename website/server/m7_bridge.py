#!/usr/bin/env python3
"""
Local read-only HTTP bridge connecting the Formal Economics educational website
to the actual frozen Milestone 7 Python research engine (`research/milestone-7/src/m7`).

Uses ONLY the Python standard library HTTP server + the existing project virtualenv
(`research/milestone-5/.venv/bin/python`). Never modifies any frozen research files
and never accesses any sealed answer keys.
"""
from __future__ import annotations

import json
import math
import mimetypes
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

WEBSITE_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = WEBSITE_DIR / "dist"
REPO_ROOT = WEBSITE_DIR.parent
M7_SRC = REPO_ROOT / "research" / "milestone-7" / "src"
sys.path.insert(0, str(M7_SRC))

import numpy as np
import pandas as pd

from m7.epistemology import (
    Assumption,
    AssumptionCategory,
    AssumptionStatus,
    ClaimType,
    Derivation,
    DiagnosticFailureCause,
    DiscriminationResult,
    EstimationResult,
    Evidence,
    EvidenceKind,
    IdentificationResult,
    KnowledgeTier,
    ScientificClaim,
    Scope,
    VerdictStatus,
    Warrant,
    WarrantViolationError,
    issue_scientific_verdict,
)
from m7.estimation.estimators import estimate_backdoor_ols
from m7.experiments.hypotheses import LinearGaussianSCM
from m7.identification.timing import TimingSpec, VariableTimingEntry, VariableTimingRole
from m7.inadequacy.diagnostics import diagnose_model_inadequacy


def get_git_short() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, text=True
        ).strip()
    except Exception:
        return "unknown"


GIT_COMMIT = get_git_short()


def handle_timing_experiment(payload: Dict[str, Any]) -> Dict[str, Any]:
    seed = int(payload.get("seed", 42))
    n = max(40, min(1200, int(payload.get("n", 300))))
    true_beta = float(payload.get("true_beta", 0.30))
    rho = max(0.0, min(0.95, float(payload.get("rho", 0.0))))
    control_mode = str(payload.get("control_mode", "contemporaneous_m7_fix"))

    rng = np.random.default_rng(seed)
    w = np.zeros(n)
    w[0] = rng.normal(0.0, 1.0)
    innov_sd = math.sqrt(max(1e-6, 1.0 - rho * rho))
    for t in range(1, n):
        w[t] = rho * w[t - 1] + innov_sd * rng.normal(0.0, 1.0)

    # Strong confounding matching the M6 T1 failure design (true beta = 0.30, lagged yields ~1.02)
    x = 1.2 * w + rng.normal(0.0, 0.75, size=n)
    y = true_beta * x + 1.2 * w + rng.normal(0.0, 0.80, size=n)
    df = pd.DataFrame({"w": w, "x": x, "y": y})

    def run_mode(mode: str) -> Dict[str, Any]:
        if mode == "none":
            ts = TimingSpec(is_time_series=(rho > 0.1))
            res = estimate_backdoor_ols(df, "y", "x", [], timing_spec=ts)
        elif mode == "lagged_m6_bug":
            ts = TimingSpec(
                variables={
                    "w": VariableTimingEntry(
                        name="w",
                        role=VariableTimingRole.LAGGED_CONTROL,
                        lag_relative_to_treatment=1,
                    )
                },
                is_time_series=(rho > 0.1),
            )
            res = estimate_backdoor_ols(df, "y", "x", ["w"], timing_spec=ts)
        else:
            ts = TimingSpec(
                variables={
                    "w": VariableTimingEntry(
                        name="w",
                        role=VariableTimingRole.CONTEMPORANEOUS_CONTROL,
                        lag_relative_to_treatment=0,
                    )
                },
                is_time_series=(rho > 0.1),
            )
            res = estimate_backdoor_ols(df, "y", "x", ["w"], timing_spec=ts)

        ci = res.get("ci95", [None, None])
        covers = bool(ci[0] is not None and ci[0] <= true_beta <= ci[1])
        return {
            "mode": mode,
            "beta": round(float(res.get("beta", 0.0)), 4),
            "se": round(float(res.get("se", 0.0)), 4),
            "ci95": [round(float(ci[0]), 4), round(float(ci[1]), 4)] if ci[0] is not None else None,
            "covers_truth": covers,
            "estimator": res.get("estimator", ""),
            "cov_type": res.get("cov_type", ""),
            "n_used": int(res.get("n", n)),
        }

    all_modes = {
        "none": run_mode("none"),
        "lagged_m6_bug": run_mode("lagged_m6_bug"),
        "contemporaneous_m7_fix": run_mode("contemporaneous_m7_fix"),
    }

    sample_idx = np.linspace(0, n - 1, min(90, n), dtype=int)
    points = [
        {"x": round(float(x[i]), 3), "y": round(float(y[i]), 3), "w": round(float(w[i]), 3)}
        for i in sample_idx
    ]

    return {
        "engine": "m7_v7.0.1_live_python",
        "git_commit": GIT_COMMIT,
        "seed": seed,
        "n": n,
        "true_beta": true_beta,
        "rho": rho,
        "selected_mode": control_mode,
        "selected_result": all_modes.get(control_mode, all_modes["contemporaneous_m7_fix"]),
        "comparison": all_modes,
        "points": points,
    }


def handle_warrant_validate(payload: Dict[str, Any]) -> Dict[str, Any]:
    claim_type_str = str(payload.get("claim_type", "CAUSAL_EFFECT"))
    target_status_str = str(payload.get("target_status", "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY"))

    has_ident = bool(payload.get("has_identification", True))
    graph_reality_verified = bool(payload.get("graph_reality_verified", False))
    has_estimation = bool(payload.get("has_estimation", True))
    measurement_valid = bool(payload.get("measurement_valid", True))
    exclusion_contradicted = bool(payload.get("exclusion_contradicted", False))
    weak_iv = bool(payload.get("weak_iv", False))
    stat_sig = bool(payload.get("statistically_significant", True))
    tost_passed = bool(payload.get("tost_passed", False))
    interference = bool(payload.get("interference_detected", False))
    inadequacy_resolved = bool(payload.get("inadequacy_cause_resolved", False))
    is_hypothetical = bool(payload.get("is_hypothetical_only", False))
    is_independent_val = bool(payload.get("is_independent_validation", False))
    claims_novel = bool(payload.get("claims_novel_discovery", False))
    has_derivation = bool(payload.get("has_derivation", True))

    claim_type = ClaimType(claim_type_str)
    target_status = VerdictStatus(target_status_str)

    tier_map = {
        ClaimType.ACCOUNTING_IDENTITY: KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
        ClaimType.DEFINITION_OR_MATH_THEOREM: KnowledgeTier.T1_DEFINITION_OR_IDENTITY,
        ClaimType.INSTITUTIONAL_RULE: KnowledgeTier.T3_INSTITUTIONAL_RULE,
        ClaimType.PREDICTIVE_ASSOCIATION: KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        ClaimType.CAUSAL_EFFECT: KnowledgeTier.T4_CAUSAL_IDENTIFIED,
        ClaimType.MODEL_DISCRIMINATION: KnowledgeTier.T5_EMPIRICAL_REGULARITY,
        ClaimType.HYPOTHETICAL_DESIGN_CALCULATION: KnowledgeTier.T7_PREDICTION_OR_UNTESTED,
        ClaimType.MODEL_INADEQUACY_DIAGNOSIS: KnowledgeTier.T5_EMPIRICAL_REGULARITY,
    }

    scope = Scope(
        population_or_economy="US_macro_demo",
        time_period="1990-2026",
        institutional_regime="sovereign_fiat_us",
        data_provenance="hypothetical_parameterization" if is_hypothetical else "empirical_observed",
        is_hypothetical_only=is_hypothetical,
        is_developer_self_test=bool(payload.get("is_developer_self_test", False)),
        is_independent_validation=is_independent_val,
    )

    claim = ScientificClaim(
        claim_id="LAB_INTERACTIVE_CLAIM",
        claim_type=claim_type,
        statement=str(payload.get("statement", "Fiscal policy intervention and inflation claim")),
        claimed_tier=tier_map[claim_type],
        scope=scope,
    )

    assumptions = []
    if claim_type == ClaimType.CAUSAL_EFFECT:
        a_graph = Assumption(
            assumption_id="A_GRAPH_REALITY",
            statement="Supplied causal graph omits no unmeasured confounders.",
            categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
            tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
            status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
        )
        a_excl = Assumption(
            assumption_id="A_IV_EXCLUSION",
            statement="Instrument affects inflation only through fiscal/oil channel.",
            categories=[AssumptionCategory.CAUSAL, AssumptionCategory.IDENTIFICATION],
            tier=KnowledgeTier.T4_CAUSAL_IDENTIFIED,
            status=AssumptionStatus.NOT_IDENTIFIABLE_FROM_AVAILABLE_EVIDENCE,
        )
        if exclusion_contradicted:
            a_excl.record_evidence(
                Evidence(
                    evidence_id="EV_EXCL_FAIL",
                    test_name="overidentification_j",
                    kind=EvidenceKind.NECESSARY_IMPLICATION,
                    passed=False,
                    p_value=0.0002,
                    possible_failure_causes=[DiagnosticFailureCause.FALSE_ASSUMPTION],
                )
            )
        assumptions.extend([a_graph, a_excl])
        if weak_iv:
            a_rel = Assumption(
                assumption_id="A_IV_RELEVANCE",
                statement="Instrument has sufficient first-stage strength (F >= 10).",
                categories=[AssumptionCategory.IDENTIFICATION],
                tier=KnowledgeTier.T5_EMPIRICAL_REGULARITY,
                status=AssumptionStatus.INSUFFICIENT_IDENTIFYING_VARIATION,
            )
            assumptions.append(a_rel)
    elif claim_type == ClaimType.INSTITUTIONAL_RULE:
        assumptions.append(
            Assumption(
                assumption_id="A_STATUTE_DATED",
                statement="Statutory debt limit rule in force on regime date.",
                categories=[AssumptionCategory.INSTITUTIONAL],
                tier=KnowledgeTier.T3_INSTITUTIONAL_RULE,
                status=AssumptionStatus.OBSERVABLE_IMPLICATIONS_SUPPORTED,
            )
        )

    identification = None
    if has_ident:
        identification = IdentificationResult(
            certificate_id="CERT_LAB_01",
            graph_name="G_FISCAL_INFLATION",
            graph_hash="demo9876543210ab",
            treatment="gov_spending",
            outcome="inflation",
            design_regime="instrumental_variable",
            identification_method="iv",
            identified_conditionally=True,
            graph_validity_holds=True,
            symbolic_check_graph_dependent=True,
            symbolic_check_passed=True,
            graph_reality_verified=graph_reality_verified,
            verified_instruments=("z_instrument",),
            unverified_load_bearing_assumptions=(
                "Exclusion restriction and graph reality are assumed, not empirically verified.",
            ),
        )

    estimation = None
    if has_estimation:
        estimation = EstimationResult(
            ok=True,
            estimator="iv_2sls_HAC" if has_ident else "ols_HC3",
            estimand="tau(gov_spending -> inflation)",
            n=240,
            beta=0.04 if tost_passed else 0.38,
            se=0.03 if tost_passed else 0.11,
            p_value=0.18 if (not stat_sig or tost_passed) else 0.0008,
            ci95=(-0.02, 0.10) if tost_passed else (0.16, 0.60),
            ci90=(-0.01, 0.09) if tost_passed else (0.20, 0.56),
            ar_ci95=(-0.03, 0.11) if tost_passed else (0.14, 0.65),
            ar_bounded=not weak_iv,
            ar_excludes_zero=(stat_sig and not weak_iv and not tost_passed),
            first_stage_f_conv=4.2 if weak_iv else 28.4,
            first_stage_f_robust=3.8 if weak_iv else 21.6,
            weak_identification=weak_iv,
            sesoi_raw=0.12,
            sesoi_source="user_supplied_raw",
            tost_passed=tost_passed,
            statistically_significant=stat_sig,
            measurement_valid_for_estimator=measurement_valid,
            interference_detected=interference,
            timing_valid=True,
        )

    derivation = None
    if has_derivation and claim_type in (
        ClaimType.ACCOUNTING_IDENTITY,
        ClaimType.DEFINITION_OR_MATH_THEOREM,
    ):
        derivation = Derivation(
            derivation_id="DERIV_LAB_01",
            proposition=str(payload.get("statement", "Formal accounting or mathematical proposition")),
            verification_method="accounting_balance" if claim_type == ClaimType.ACCOUNTING_IDENTITY else "lean4_kernel",
            premises=("Explicitly stated formal premises",),
            derivation_valid=True,
            premise_institution_match_verified=True,
        )

    discrimination = None
    if claim_type in (ClaimType.MODEL_DISCRIMINATION, ClaimType.MODEL_INADEQUACY_DIAGNOSIS):
        discrimination = DiscriminationResult(
            hypothesis_ids=("H_Demand", "H_Supply", "H_Fiscal"),
            posteriors=(("H_Demand", 0.62), ("H_Supply", 0.25), ("H_Fiscal", 0.13)),
            top_hypothesis_id="H_Demand",
            top_posterior=0.62,
            library_conditional_only=True,
            claims_novel_discovery=claims_novel,
            inadequacy_cause_resolved=inadequacy_resolved,
            inadequacy_classification=(
                "OMITTED_MECHANISM_OR_STRUCTURAL_PATH_CANDIDATE"
                if inadequacy_resolved
                else "MODEL_INADEQUACY_DETECTED_CAUSE_UNRESOLVED"
            ),
        )

    warrant = Warrant(
        claim=claim,
        assumptions=assumptions,
        identification=identification,
        estimation=estimation,
        derivation=derivation,
        discrimination=discrimination,
    )

    try:
        verdict = issue_scientific_verdict(target_status, warrant)
        vdict = verdict.to_dict()
        return {
            "engine": "m7_v7.0.1_live_python",
            "git_commit": GIT_COMMIT,
            "allowed": True,
            "verdict_status": vdict["verdict_status"],
            "effective_tier": vdict["effective_tier"],
            "warrant_digest": vdict["warrant_digest"],
            "load_bearing_assumptions": vdict.get("load_bearing_assumptions", []),
            "message": "Permitted by Milestone 7 warrant validator.",
        }
    except WarrantViolationError as exc:
        return {
            "engine": "m7_v7.0.1_live_python",
            "git_commit": GIT_COMMIT,
            "allowed": False,
            "error": str(exc),
            "message": "BLOCKED by Milestone 7 warrant architecture.",
        }
    except Exception as exc:
        return {
            "engine": "m7_v7.0.1_live_python",
            "git_commit": GIT_COMMIT,
            "allowed": False,
            "error": f"{type(exc).__name__}: {exc}",
            "message": "Rejected during warrant construction.",
        }


def handle_inadequacy_diagnose(payload: Dict[str, Any]) -> Dict[str, Any]:
    scenario = str(payload.get("scenario", "noise_scale_135"))
    seed = int(payload.get("seed", 77))
    n = max(80, min(600, int(payload.get("n", 260))))
    rng = np.random.default_rng(seed)

    # Candidate library of two LinearGaussianSCM models
    scm_demand = LinearGaussianSCM(
        nodes=["w", "x", "y"],
        edges={("w", "x"): 0.65, ("x", "y"): 0.55},
        noise_sd={"w": 1.0, "x": 0.8, "y": 0.8},
        edge_prior_sd={("w", "x"): 0.08, ("x", "y"): 0.08},
    )
    scm_cost = LinearGaussianSCM(
        nodes=["w", "x", "y"],
        edges={("w", "y"): 0.65, ("x", "y"): 0.25},
        noise_sd={"w": 1.0, "x": 1.0, "y": 0.8},
        edge_prior_sd={("w", "y"): 0.08, ("x", "y"): 0.08},
    )

    vars_list = ["w", "x", "y"]
    if scenario == "adequate":
        w = rng.normal(0, 1.0, n)
        x = 0.65 * w + rng.normal(0, 0.8, n)
        y = 0.55 * x + rng.normal(0, 0.8, n)
    elif scenario == "noise_scale_135":
        w = rng.normal(0, 1.45, n)
        x = 0.65 * w + rng.normal(0, 0.8 * 1.45, n)
        y = 0.55 * x + rng.normal(0, 0.8 * 1.45, n)
    elif scenario == "heavy_tails_t3":
        scale = math.sqrt(1.0 / 3.0)
        w = rng.standard_t(3, n) * scale * 1.0
        x = 0.65 * w + rng.standard_t(3, n) * scale * 0.8
        y = 0.55 * x + rng.standard_t(3, n) * scale * 0.8
    elif scenario == "serial_ar085":
        rho = 0.85
        innov = math.sqrt(1 - rho * rho)
        w = np.zeros(n)
        ew = np.zeros(n)
        ey = np.zeros(n)
        for t in range(1, n):
            w[t] = rho * w[t - 1] + innov * rng.normal(0, 1.0)
            ew[t] = rho * ew[t - 1] + innov * rng.normal(0, 0.8)
            ey[t] = rho * ey[t - 1] + innov * rng.normal(0, 0.8)
        x = 0.65 * w + ew
        y = 0.55 * x + ey
    elif scenario == "wrong_params":
        # Same causal graph as H_Demand_Chain (w -> x -> y), just stronger edge weights
        w = rng.normal(0, 1.0, n)
        x = 1.25 * w + rng.normal(0, 0.8, n)
        y = 1.15 * x + rng.normal(0, 0.8, n)
    else:  # omitted_path
        w = rng.normal(0, 1.0, n)
        x = 0.80 * w + rng.normal(0, 0.6, n)
        y = -0.75 * w + 0.85 * x + rng.normal(0, 0.5, n)

    df = pd.DataFrame({"w": w, "x": x, "y": y})
    _, mu1, s1 = scm_demand.moments(observed_vars=vars_list)
    _, mu2, s2 = scm_cost.moments(observed_vars=vars_list)
    candidate_moments = {
        "H_Demand_Chain": [(mu1, s1)],
        "H_Direct_Cost": [(mu2, s2)],
    }

    def make_free_fn(scm: LinearGaussianSCM):
        def _fn(X_mat: np.ndarray):
            R_hat = np.corrcoef(X_mat, rowvar=False)
            R_best = scm.fit_free_dag_correlation(R_hat, vars_list)
            gap = float(np.max(np.abs(R_hat - R_best)))
            return R_best, gap
        return _fn

    diag = diagnose_model_inadequacy(
        df,
        vars_list,
        candidate_moments,
        candidate_free_corr_fn={
            "H_Demand_Chain": make_free_fn(scm_demand),
            "H_Direct_Cost": make_free_fn(scm_cost),
        },
    )

    per_hyp = diag.get("per_hypothesis", {})
    raw_ps = [float(v.get("raw_p", 0.0)) for v in per_hyp.values()]
    raw_p = max(raw_ps) if raw_ps else 0.0
    m6_naive_flag = (
        "TRUE_MECHANISM_LIKELY_OUTSIDE_LIBRARY" if raw_p < 0.01 else "ADEQUATE_FIT"
    )

    return {
        "engine": "m7_v7.0.1_live_python",
        "git_commit": GIT_COMMIT,
        "scenario": scenario,
        "seed": seed,
        "n": n,
        "m7_classification": diag.get("classification"),
        "m6_naive_classification": m6_naive_flag,
        "best_raw_gof_p": round(raw_p, 6),
        "n_eff": diag.get("n_eff"),
        "max_abs_rho1": diag.get("max_abs_lag1_autocorr"),
        "cause_resolved": diag.get("cause_resolved"),
        "explanation": diag.get("note", ""),
    }


class M7BridgeHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, obj: Dict[str, Any]) -> None:
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self) -> None:
        self._send_json(200, {"ok": True})

    def do_GET(self) -> None:
        clean_path = self.path.split("?", 1)[0]
        if clean_path.rstrip("/") == "/api/m7/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "engine": "Formal Economics Milestone 7 (v7.0.1-frozen)",
                    "git_commit": GIT_COMMIT,
                    "python": sys.version.split()[0],
                },
            )
            return

        if clean_path.startswith("/api/"):
            self._send_json(404, {"ok": False, "error": "Not found"})
            return

        # Serve built static website from website/dist/ when available so a single
        # local server hosts BOTH the UI and the live Milestone 7 Python engine!
        if DIST_DIR.exists():
            rel = clean_path.lstrip("/") or "index.html"
            candidate = (DIST_DIR / rel).resolve()
            if not str(candidate).startswith(str(DIST_DIR.resolve())) or not candidate.is_file():
                candidate = DIST_DIR / "index.html"
            if candidate.is_file():
                data = candidate.read_bytes()
                ctype, _ = mimetypes.guess_type(str(candidate))
                self.send_response(200)
                self.send_header("Content-Type", ctype or "application/octet-stream")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

        self._send_json(404, {"ok": False, "error": "Frontend dist/ not built yet. Run pnpm run build."})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            payload = json.loads(body.decode("utf-8"))
        except Exception:
            self._send_json(400, {"ok": False, "error": "Invalid JSON body"})
            return

        path = self.path.rstrip("/")
        try:
            if path == "/api/m7/timing-experiment":
                self._send_json(200, handle_timing_experiment(payload))
            elif path == "/api/m7/warrant-validate":
                self._send_json(200, handle_warrant_validate(payload))
            elif path == "/api/m7/inadequacy-diagnose":
                self._send_json(200, handle_inadequacy_diagnose(payload))
            else:
                self._send_json(404, {"ok": False, "error": f"Unknown endpoint {path}"})
        except Exception as exc:
            self._send_json(500, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    def log_message(self, format: str, *args: Any) -> None:
        # Quiet clean logging
        pass


def main() -> None:
    port = int(os.environ.get("M7_BRIDGE_PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), M7BridgeHandler)
    print(f"M7 Bridge listening on http://127.0.0.1:{port} (commit {GIT_COMMIT})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
