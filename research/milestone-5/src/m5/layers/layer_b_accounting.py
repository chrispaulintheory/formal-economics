"""Layer B: Accounting & Stock-Flow Consistency Audit (Milestone 5 §7, §14).

Verifies empirical accounting identities and stock-flow relationships independently of
behavioral or causal claims, and explicitly audits whether accounting identities are
non-circular and causally connected to the target variable (resolving M4 C4).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ..ontology import IdentificationVerdict, StructuredVerdict


def audit_accounting(
    df: pd.DataFrame,
    treatment_col: str = "",
    outcome_col: str = "pi_cpi",
    model_mechanisms: Optional[List[str]] = None,
) -> StructuredVerdict:
    """Audit empirical accounting identities present in df without conflating identities with causation.

    Checks (when columns are present):
      1. Nominal GDP identity: nom_gdp_g ≈ real_gdp_g + pi_gdpdef (non-circular check on BEA levels)
      2. Debt stock-flow reconciliation: compare realized d_debt_gdp with debt-law-implied change
         (reports stock-flow adjustment SFA transparently rather than hiding it)
      3. Fiscal accounting reachability to inflation (fixes M4 C4 transparency gap):
         explicitly reports whether the active mechanism set actually connects debt/fiscal accounting to pi.
    """
    claim = "Dataset and model satisfy relevant stock-flow and national accounting constraints."
    checks: Dict[str, Any] = {}
    violations: List[str] = []
    notes: List[str] = []

    # 1. Nominal GDP identity (non-circular if nom_gdp, real_gdp, gdp_deflator exist)
    if {"nom_gdp_g", "real_gdp_g", "pi_gdpdef"}.issubset(df.columns):
        diff = (df["nom_gdp_g"] - (df["real_gdp_g"] + df["pi_gdpdef"])).dropna()
        if len(diff) > 5:
            max_err = float(diff.abs().max())
            rms_err = float(np.sqrt(np.mean(diff ** 2)))
            checks["nominal_gdp_identity"] = {
                "max_abs_err_pp": round(max_err, 4),
                "rms_err_pp": round(rms_err, 4),
                "passed": max_err < 0.5,
            }
            if max_err >= 0.5:
                violations.append(f"Nominal GDP growth identity violated (max err {max_err:.3f} pp).")

    # 2. Stock-flow debt law of motion audit (if gov_debt_gdp, primary_surplus_gdp, policy_rate, yield_10y, real_gdp_g, pi_cpi exist)
    req_debt = {"gov_debt_gdp", "primary_surplus_gdp", "real_gdp_g", outcome_col}
    if req_debt.issubset(df.columns):
        b = pd.to_numeric(df["gov_debt_gdp"], errors="coerce")
        s = pd.to_numeric(df["primary_surplus_gdp"], errors="coerce")
        g = pd.to_numeric(df["real_gdp_g"], errors="coerce")
        pi = pd.to_numeric(df[outcome_col], errors="coerce")
        if "policy_rate" in df.columns and "yield_10y" in df.columns:
            i_eff = 0.35 * pd.to_numeric(df["policy_rate"], errors="coerce").shift(1) + 0.65 * pd.to_numeric(df["yield_10y"], errors="coerce").shift(1)
        elif "policy_rate" in df.columns:
            i_eff = pd.to_numeric(df["policy_rate"], errors="coerce").shift(1)
        else:
            i_eff = pd.Series(2.0, index=df.index)
        denom = (1.0 + g / 400.0) * (1.0 + pi / 400.0)
        denom_min = float(denom.dropna().min()) if denom.notna().any() else 1.0
        b_pred = ((1.0 + i_eff / 400.0) / denom) * b.shift(1) - s / 4.0
        sfa = (b - b_pred).dropna()
        if len(sfa) > 5:
            sfa_std = float(sfa.std())
            sfa_max = float(sfa.abs().max())
            checks["debt_stock_flow_reconciliation"] = {
                "denom_min": round(denom_min, 5),
                "sfa_std_pp_gdp": round(sfa_std, 4),
                "sfa_max_abs_pp_gdp": round(sfa_max, 4),
                "denom_positive": denom_min > 0.0,
            }
            if denom_min <= 0.0:
                violations.append(f"Debt-law denominator non-positive (min={denom_min:.4f}).")
            if sfa_std > 10.0:
                notes.append(f"Large stock-flow adjustment SD ({sfa_std:.2f}% GDP): indicates Treasury cash balance, valuation, or NIPA-vs-debt scope gap.")

    # 3. Check for accounting-to-inflation reachability (resolving M4 C4!)
    mechs = set(model_mechanisms or [])
    if mechs:
        fiscal_linked = bool(mechs & {"M6_FISCAL_TRANSFER_DEMAND", "M7_FISCAL_VALUATION_FTPL"})
        checks["accounting_reaches_outcome"] = fiscal_linked
        if not fiscal_linked:
            notes.append(
                "Transparency (M4 C4): Government debt/fiscal accounting identities do NOT have a directed path to inflation in this mechanism subset; stock-flow accounting is tracked alongside inflation rather than constraining it."
            )

    if not checks:
        notes.append("Minimal synthetic or bivariate dataset: full national-accounts stock-flow columns not present; no accounting identity violated.")

    passed = len(violations) == 0
    return StructuredVerdict(
        layer="B_Accounting",
        verdict=IdentificationVerdict.ACCOUNTING_CONSISTENT if passed else IdentificationVerdict.ACCOUNTING_INCONSISTENT,
        claim=claim,
        evidence={"checks": checks, "violations": violations, "notes": notes},
        assumptions_required=["Double-entry stock-flow and national accounting definitions."],
        uncertainty={"sfa_tracked": "debt_stock_flow_reconciliation" in checks},
        alternatives_considered=["NIPA flow balances vs debt-stock-flow accounting"],
        limits_of_conclusion=[
            "Accounting consistency NEVER identifies causal direction: an identity constrains ex-post balances without specifying which behavioral variable adjusts.",
        ],
        what_would_resolve=(
            ["Fix stock-flow / national-accounts discrepancy before structural estimation."] if violations else
            ["Behavioral and causal identification must be evaluated independently in Layers D–F."]
        ),
    )
