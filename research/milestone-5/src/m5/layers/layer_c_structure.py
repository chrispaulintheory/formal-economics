"""Layer C: Mathematical Structure & Verified Model Compilation (Milestone 5 §7, §14).

Evaluates model closure, dimensional units algebra, full-symbol Z3 denominator safety,
parameter feasibility, accounting-to-outcome reachability, and dynamic Jacobian stability.

EPISTEMIC BOUNDARY:
  Passing Layer C establishes internal mathematical validity ONLY. It NEVER implies empirical
  fit, predictive superiority, or causal identification.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import sympy as sp

from ..formal.structural_compiler import DimVec, verify_unified_model
from ..ontology import IdentificationVerdict, StructuredVerdict


def audit_mathematical_structure(
    model_id: str,
    mechanisms: Tuple[str, ...],
    extra_eqs: Optional[Dict[str, Tuple[sp.Equality, DimVec]]] = None,
    override_eqs: Optional[Dict[str, Tuple[sp.Equality, DimVec]]] = None,
) -> StructuredVerdict:
    """Layer C: Run the repaired Milestone 5 structural compiler and return a StructuredVerdict."""
    claim = f"Structural model {model_id} (mechanisms={list(mechanisms)}) is dimensionally consistent, closed, denominator-safe, and dynamically stable."
    rep = verify_unified_model(model_id, mechanisms, extra_eqs=extra_eqs, override_eqs=override_eqs)

    if not rep.passed:
        verdict = IdentificationVerdict.STRUCTURAL_MODEL_INVALID
        limits = [f"Mathematical verification FAILED: {'; '.join(rep.errors)}"]
        resolve = ["Repair dimensional, closure, parameter-box, or denominator defects before estimation."]
    else:
        verdict = IdentificationVerdict.STRUCTURAL_MODEL_VALID_CONDITIONALLY
        limits = [
            "LAYER C BOUNDARY: Symbolic/Z3 verification proves internal mathematical consistency on the declared domain box ONLY.",
            "It does NOT establish empirical validity, predictive accuracy, or causal identification.",
        ]
        if not rep.accounting_reaches_inflation:
            limits.append("Accounting variables (b, s_prim) do NOT have a directed path to inflation in this mechanism set (C4).")
        resolve = ["Evaluate out-of-sample prediction in Layer D and causal identification in Layer E."]

    return StructuredVerdict(
        layer="C_MathematicalStructure",
        verdict=verdict,
        claim=claim,
        evidence=rep.to_dict(),
        assumptions_required=[
            "Declared economic domain box for states and parameters.",
            "Linearized local stability evaluated around default steady-state parameter values.",
        ],
        uncertainty={
            "spectral_radius_at_default": rep.spectral_radius_at_default,
            "dynamically_stable_at_default": rep.dynamically_stable_at_default,
            "accounting_reaches_inflation": rep.accounting_reaches_inflation,
        },
        alternatives_considered=["Competing mechanism compositions sharing the same accounting substrate"],
        limits_of_conclusion=limits,
        what_would_resolve=resolve,
    )
