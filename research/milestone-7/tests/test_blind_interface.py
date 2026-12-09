"""End-to-End Tests for Milestone 7 Frozen Independent Blind-Validation CLI (Directive §23)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

M7_DIR = Path(__file__).resolve().parents[1]
CLI = M7_DIR / "scripts" / "run_m7_blind_interface.py"
PY = sys.executable


def _run_cli(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run([PY, str(CLI)] + args, capture_output=True, text=True)


def test_blind_cli_audit_certificate_warrant_check_roundtrip_and_tamper(tmp_path: Path):
    rng = np.random.default_rng(1234)
    n = 300
    w = rng.normal(size=n)
    x = 0.8 * w + rng.normal(scale=0.6, size=n)
    y = 0.35 * x + 0.9 * w + rng.normal(scale=0.5, size=n)
    data_path = tmp_path / "data.csv"
    pd.DataFrame({"w": w, "x": x, "y": y}).to_csv(data_path, index=False)

    spec = {
        "outcome_col": "y",
        "treatment_col": "x",
        "design_regime": "observational_only",
        "adjustment_set": ["w"],
        "sesoi_raw": 0.10,
        "graph": {
            "name": "G_BD",
            "treatment": "x",
            "outcome": "y",
            "observed_nodes": ["w", "x", "y"],
            "unobserved_nodes": [],
            "directed_edges": [["w", "x"], ["w", "y"], ["x", "y"]],
        },
    }
    spec_path = tmp_path / "spec.json"
    spec_path.write_text(json.dumps(spec), encoding="utf-8")

    # 1. Certificate mode
    cert_out = tmp_path / "cert.json"
    cp = _run_cli(["certificate", "--spec", str(spec_path), "--data", str(data_path), "--out", str(cert_out)])
    assert cp.returncode == 0, cp.stderr
    cert_d = json.loads(cert_out.read_text(encoding="utf-8"))
    assert cert_d["five_property_separation"]["conditional_identification"] is True
    assert cert_d["five_property_separation"]["graph_reality_match"] == "ASSUMED_NOT_VERIFIED"
    assert cert_d["symbolic_algebraic_check"]["identifies_target_effect"] is True

    # 2. Audit mode
    aud_out = tmp_path / "audit.json"
    ap = _run_cli(["audit", "--data", str(data_path), "--spec", str(spec_path), "--out", str(aud_out)])
    assert ap.returncode == 0, ap.stderr
    aud_d = json.loads(aud_out.read_text(encoding="utf-8"))
    assert abs(aud_d["estimation"]["beta"] - 0.35) < 0.12
    assert aud_d["verdict"]["verdict_status"] == "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY"

    # 3. Warrant-check passes on valid emitted verdict
    v_file = tmp_path / "verdict.json"
    v_file.write_text(json.dumps(aud_d["verdict"]), encoding="utf-8")
    wc_ok = tmp_path / "wc_ok.json"
    wp = _run_cli(["warrant-check", "--verdict-json", str(v_file), "--out", str(wc_ok)])
    assert wp.returncode == 0
    assert json.loads(wc_ok.read_text(encoding="utf-8"))["valid"] is True

    # 4. Warrant-check REJECTS tampered verdict JSON!
    tampered = dict(aud_d["verdict"])
    tampered["warrant"]["identification"]["graph_reality_verified"] = True
    t_file = tmp_path / "tampered.json"
    t_file.write_text(json.dumps(tampered), encoding="utf-8")
    wc_bad = tmp_path / "wc_bad.json"
    wp2 = _run_cli(["warrant-check", "--verdict-json", str(t_file), "--out", str(wc_bad)])
    assert wp2.returncode == 2
    assert json.loads(wc_bad.read_text(encoding="utf-8"))["valid"] is False


def test_blind_cli_design_update_and_inadequacy(tmp_path: Path):
    spec = {
        "current_observed_vars": ["x", "y"],
        "hypotheses": [
            {
                "hypothesis_id": "H1",
                "treatment": "x",
                "outcome": "y",
                "observable_variables": ["x", "m", "y"],
                "latent_variables": [],
                "scm": {"nodes": ["x", "m", "y"], "edges": {"x->m": 0.75, "m->y": 0.75}, "noise_sd": {"x": 1.0, "m": 0.6, "y": 0.6}},
            },
            {
                "hypothesis_id": "H2",
                "treatment": "x",
                "outcome": "y",
                "observable_variables": ["x", "m", "y"],
                "latent_variables": ["u"],
                "scm": {"nodes": ["u", "x", "m", "y"], "edges": {"u->x": 0.75, "u->y": 0.75}, "noise_sd": {"u": 1.0, "x": 0.6, "m": 0.8, "y": 0.6}},
            },
        ],
        "candidate_experiments": [
            {"experiment_id": "OPT_1", "kind": "MORE_OBSERVATIONAL_DATA", "observed_variables_after": ["x", "y"], "sample_size_n": 80, "feasibility": "HIGH"},
            {"experiment_id": "OPT_2", "kind": "ADDITIONAL_OBSERVABLE", "observed_variables_after": ["x", "y", "m"], "sample_size_n": 80, "feasibility": "HIGH"},
        ],
        "observed_vars": ["x", "m", "y"],
    }
    sp = tmp_path / "dspec.json"
    sp.write_text(json.dumps(spec), encoding="utf-8")

    des_out = tmp_path / "design.json"
    dp = _run_cli(["design", "--spec", str(sp), "--out", str(des_out)])
    assert dp.returncode == 0, dp.stderr
    des_d = json.loads(des_out.read_text(encoding="utf-8"))
    assert des_d["recommended_experiment_id"] == "OPT_2"

    # Simulate H1 data with 1.35x noise SD (nuisance mismatch, NOT missing mechanism!)
    rng = np.random.default_rng(99)
    x = rng.normal(scale=1.35, size=200)
    m = 0.75 * x + rng.normal(scale=0.81, size=200)
    y = 0.75 * m + rng.normal(scale=0.81, size=200)
    ev_path = tmp_path / "ev.csv"
    pd.DataFrame({"x": x, "m": m, "y": y}).to_csv(ev_path, index=False)

    inad_out = tmp_path / "inad.json"
    ip = _run_cli(["inadequacy", "--data", str(ev_path), "--spec", str(sp), "--out", str(inad_out)])
    assert ip.returncode == 0, ip.stderr
    inad_d = json.loads(inad_out.read_text(encoding="utf-8"))
    assert inad_d["structural_mechanism_inadequacy_suspected"] is False

    upd_out = tmp_path / "upd.json"
    up = _run_cli(["update", "--new-data", str(ev_path), "--spec", str(sp), "--prior-report", str(des_out), "--experiment-id", "OPT_2", "--out", str(upd_out)])
    assert up.returncode == 0, up.stderr
    upd_d = json.loads(upd_out.read_text(encoding="utf-8"))
    assert upd_d["top_hypothesis_id"] == "H1"
    assert upd_d["duplicate_evidence_rejected"] is False

    # Re-delivering exact same CSV must reject duplicate!
    upd_out2 = tmp_path / "upd2.json"
    up2 = _run_cli(["update", "--new-data", str(ev_path), "--spec", str(sp), "--prior-report", str(upd_out), "--experiment-id", "OPT_2", "--out", str(upd_out2)])
    assert up2.returncode == 0
    assert json.loads(upd_out2.read_text(encoding="utf-8"))["duplicate_evidence_rejected"] is True
