"""
tests/test_cli_audit.py

Pytest suite for the CLI audit reporter (cli/audit.py).

Covers:
  * single-claim text output (banks_lend_deposits)
  * single-claim --json output
  * --all text output (all three registered claims)
  * --all --json output
  * clean error handling for unknown claim names (exit code 2)
  * gate-FAIL rendering (verdict FAIL + gate errors shown)
  * FALSIFIED claim (romney_2011_greece) shows falsified status + falsification details
  * claim discovery returns the three registered names
"""

from __future__ import annotations

import json
import sys
from io import StringIO

import pytest

from cli.audit import (
    main,
    audit_claim,
    render_text,
    render_json,
    discover_claims,
)
from claims import REGISTERED_CLAIMS

CLAIM_NAMES = ("banks_lend_deposits", "romney_2011_greece", "ai_profit_paradox")


def _run(args: list[str]):
    """Run main(args) and return (returncode, stdout, stderr)."""
    old_stdout, old_stderr = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = StringIO(), StringIO()
    try:
        rc = main(args)
        out, err = sys.stdout.getvalue(), sys.stderr.getvalue()
    finally:
        sys.stdout, sys.stderr = old_stdout, old_stderr
    return rc, out, err


def test_discover_claims_returns_registered_names():
    names = discover_claims()
    assert sorted(names) == sorted(CLAIM_NAMES)
    assert set(REGISTERED_CLAIMS) == set(CLAIM_NAMES)


def test_single_claim_text_output():
    rc, out, err = _run(["banks_lend_deposits"])
    assert rc == 0
    assert err == ""
    assert "AUDIT SCORECARD" in out
    assert "claim.banks_lend_deposits.v0.1" in out
    assert "causal_mechanism" in out
    assert "pending_review" in out
    assert "T4_CAUSAL_IDENTIFIED" in out
    assert "Verdict     : PASS" in out
    assert "Structure   : OK" in out
    assert "Gate        : OK" in out
    assert "Banks lend out their customers' deposits" in out
    assert "term.bank_deposit" in out
    assert "rule.loan_origination_double_entry" in out
    assert "Bank of England" in out
    assert "CONTESTED OR UNVERIFIED PREMISES" in out
    assert "display heuristic" in out.lower()
    assert "FALSIFICATION CONDITIONS" in out
    assert "none — not a prediction-category claim" in out



def test_single_claim_json_output():
    rc, out, err = _run(["banks_lend_deposits", "--json"])
    assert rc == 0
    assert err == ""
    data = json.loads(out)
    assert data["mode"] == "single"
    assert data["all_passed"] is True
    claim = data["claim"]
    assert claim["claim_id"] == "claim.banks_lend_deposits.v0.1"
    assert claim["category"] == "causal_mechanism"
    assert claim["status"] == "pending_review"
    assert claim["tier"] == "T4_CAUSAL_IDENTIFIED"
    assert claim["structure_ok"] is True
    assert claim["gate_ok"] is True
    assert claim["verdict"] == "PASS"
    assert set(claim) >= {
        "section1_claim_summary",
        "section2_gatekeeper_verdict",
        "section3_verified_foundations",
        "section4_contested_premises",
        "section5_falsification_conditions",
    }



def test_all_text_output():
    rc, out, err = _run(["all"])
    assert rc == 0
    assert err == ""
    for name in CLAIM_NAMES:
        assert name in out
    assert out.count("Verdict     : PASS") == 3


def test_all_json_output():
    rc, out, err = _run(["all", "--json"])
    assert rc == 0
    assert err == ""
    data = json.loads(out)
    assert data["mode"] == "all"
    assert data["all_passed"] is True
    assert len(data["claims"]) == 3
    ids = [c["claim_id"] for c in data["claims"]]
    assert "claim.banks_lend_deposits.v0.1" in ids
    assert "claim.romney_2011_greece.v0.1" in ids
    assert "claim.ai_profit_paradox.v0.1" in ids
    for c in data["claims"]:
        assert c["gate_ok"] is True
        assert c["verdict"] == "PASS"



def test_unknown_claim_name():
    rc, out, err = _run(["nosuchclaim"])
    assert rc == 2
    assert out == ""
    assert "unknown claim" in err.lower()
    assert "nosuchclaim" in err
    assert "Registered claims" in err


def test_render_text_shows_fail():
    scorecard = audit_claim("banks_lend_deposits")
    scorecard["gate_ok"] = False
    scorecard["verdict"] = "FAIL"
    scorecard["section2_gatekeeper_verdict"]["gate_ok"] = False
    scorecard["section2_gatekeeper_verdict"]["verdict"] = "FAIL"
    scorecard["section2_gatekeeper_verdict"]["gate_errors"] = (
        "ACCEPTED claim cannot rest on caller-asserted evidence alone",
    )
    text = render_text(scorecard)
    assert "Verdict     : FAIL" in text
    assert "Gate        : FAIL" in text
    assert "caller-asserted" in text


def test_render_json_gate_false():
    scorecard = audit_claim("banks_lend_deposits")
    scorecard["gate_ok"] = False
    scorecard["verdict"] = "FAIL"
    payload = {"mode": "single", "all_passed": False, "claim": scorecard}
    js = render_json(payload)
    data = json.loads(js)
    assert data["claim"]["gate_ok"] is False
    assert data["claim"]["verdict"] == "FAIL"
    assert data["all_passed"] is False



def test_falsified_claim_shows_status_and_falsification():
    rc, out, err = _run(["romney_2011_greece"])
    assert rc == 0
    assert "Status   : falsified" in out
    assert "FALSIFIED" in out
    assert "Verdict     : PASS" in out
    assert "FALSIFICATION CONDITIONS" in out
    assert "Falsifying condition:" in out
    assert "Data required       :" in out
    assert "The claim is FALSIFIED; the gate still reports PASS" in out


def test_falsified_claim_json():
    rc, out, err = _run(["romney_2011_greece", "--json"])
    assert rc == 0
    data = json.loads(out)
    assert data["claim"]["status"] == "falsified"
    assert data["claim"]["gate_ok"] is True
    assert data["claim"]["verdict"] == "PASS"
    spec = data["claim"]["section5_falsification_conditions"]["falsification_spec"]
    assert spec is not None
    assert "2016" in spec["falsifying_condition"]

