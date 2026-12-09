"""Smoke and end-to-end tests for the frozen Milestone 6 Blind-Validation CLI (Directive §14)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

M6_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(M6_DIR / "src"))

from m6.synthetic import generate_audit_scenario, generate_design_world


def test_blind_cli_audit_design_and_sequential_update(tmp_path: Path):
    cli = str(M6_DIR / "scripts" / "run_m6_blind_interface.py")

    # 1. Test `audit` mode on detectably invalid overidentified IV (B1)
    inst = generate_audit_scenario("B1_overid_invalid_iv", seed=9901, n=220)
    data_csv = tmp_path / "b1.csv"
    inst.df.to_csv(data_csv, index=False)
    spec_audit = {
        "outcome_col": "y",
        "treatment_col": "x",
        "design_regime": "instrumental_variable",
        "instrument_cols": ["z1", "z2"],
        "graph": {
            "name": "BlindB1",
            "treatment": "x",
            "outcome": "y",
            "observed_nodes": ["z1", "z2", "x", "y"],
            "unobserved_nodes": ["U"],
            "directed_edges": [["z1", "x"], ["z2", "x"], ["U", "x"], ["U", "y"], ["x", "y"]],
            "instruments": ["z1", "z2"],
        },
    }
    spec_p = tmp_path / "b1_spec.json"
    out_p = tmp_path / "b1_out.json"
    spec_p.write_text(json.dumps(spec_audit))
    subprocess.run([sys.executable, cli, "audit", "--data", str(data_csv), "--spec", str(spec_p), "--out", str(out_p)], check=True)
    aud_out = json.loads(out_p.read_text())
    assert aud_out["causal_verdict"]["primary_verdict"] == "IDENTIFICATION_ASSUMPTION_CONTRADICTED"

    # 2. Test `design` -> sequential `update` mode on W1 (neutral IDs, zero truth disclosure!)
    w = generate_design_world("W1_obs_equiv_iv_vs_distractor", seed=9902, n_obs=100, n_exp=90)
    obs_csv = tmp_path / "w1_obs.csv"
    w.observational_df.to_csv(obs_csv, index=False)
    design_spec = {
        "current_observed_vars": w.current_observed_vars,
        "hypotheses": [
            {
                "hypothesis_id": h.hypothesis_id,
                "name": h.name,
                "phenomenon": h.phenomenon,
                "treatment": h.causal_estimand.treatment_node,
                "outcome": h.causal_estimand.outcome_node,
                "observable_variables": h.observable_variables,
                "latent_variables": h.latent_variables,
                "scm": {
                    "nodes": h.scm.nodes,
                    "edges": {f"{u}->{v}": val for (u, v), val in h.scm.edges.items()},
                    "noise_sd": h.scm.noise_sd,
                    "edge_prior_sd": {f"{u}->{v}": val for (u, v), val in h.scm.edge_prior_sd.items()},
                },
            }
            for h in w.hypotheses
        ],
        "candidate_experiments": [e.to_dict() for e in w.candidate_menu],
    }
    dspec_p = tmp_path / "w1_design_spec.json"
    dout_p = tmp_path / "w1_design_out.json"
    dspec_p.write_text(json.dumps(design_spec))
    subprocess.run([sys.executable, cli, "design", "--data", str(obs_csv), "--spec", str(dspec_p), "--out", str(dout_p)], check=True)
    d_out = json.loads(dout_p.read_text())
    assert d_out["recommended_experiment_id"] == "OPT_3"

    # Deliver evidence for OPT_3 sequentially
    import numpy as np
    chosen = [e for e in w.candidate_menu if e.experiment_id == "OPT_3"][0]
    new_df = w.true_scm.simulate(chosen.sample_size_n, np.random.default_rng(9903), observed_vars=chosen.observed_variables_after)
    new_csv = tmp_path / "w1_opt3.csv"
    new_df.to_csv(new_csv, index=False)
    uout_p = tmp_path / "w1_update_out.json"
    subprocess.run(
        [sys.executable, cli, "update", "--new-data", str(new_csv), "--spec", str(dspec_p), "--prior-report", str(dout_p), "--experiment-id", "OPT_3", "--out", str(uout_p)],
        check=True,
    )
    u_out = json.loads(uout_p.read_text())
    assert u_out["top_hypothesis_id"] == w.true_hypothesis_id
    assert u_out["top_hypothesis_posterior"] > 0.85
