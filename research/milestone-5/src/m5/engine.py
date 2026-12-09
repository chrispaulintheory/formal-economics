"""Milestone 5 Economic Identification Engine — 7-Layer Orchestrator.

Runs Layers A through G independently and enforces the non-inheritance invariant:
  A model may pass Measurement (A), Accounting (B), Structure (C), and Prediction (D)
  while remaining CAUSAL_EFFECT_NOT_IDENTIFIED or OBSERVATIONALLY_EQUIVALENT in Layers E–F.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from .layers.layer_b_accounting import audit_accounting
from .layers.layer_c_structure import audit_mathematical_structure
from .layers.layer_f_discrimination import CandidateChannel, DEFAULT_MACRO_CHANNELS, discriminate_mechanisms
from .layers.layer_g_evidence import synthesize_scientific_evidence


def run_identification_engine(
    df: pd.DataFrame,
    outcome_col: str = "pi_cpi",
    channels: Optional[List[CandidateChannel]] = None,
    design_regime: str = "observational_only",
    instrument_map: Optional[Dict[str, List[str]]] = None,
    env_col: Optional[str] = None,
    intervened_family: Optional[str] = None,
    closed_backdoor_families: Optional[List[str]] = None,
    structural_mechanisms: Tuple[str, ...] = ("M1_DEMAND_SLACK", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED"),
    claim: Optional[str] = None,
    alpha: float = 0.05,
    min_gain_pct: float = 1.5,
    collinearity_threshold: float = 0.80,
) -> Dict[str, Any]:
    """Execute the complete 7-layer Milestone 5 Economic Identification Engine on dataset `df`."""
    cand_list = list(channels) if channels is not None else list(DEFAULT_MACRO_CHANNELS)
    claim_str = claim or f"Identify the economic mechanism governing {outcome_col} under design='{design_regime}'."

    # Layers A, D, E, F via multi-mechanism discriminator (each layer evaluated independently!)
    disc = discriminate_mechanisms(
        df=df,
        outcome_col=outcome_col,
        channels=cand_list,
        design_regime=design_regime,
        instrument_map=instrument_map,
        env_col=env_col,
        intervened_family=intervened_family,
        closed_backdoor_families=closed_backdoor_families,
        alpha=alpha,
        min_gain_pct=min_gain_pct,
        collinearity_threshold=collinearity_threshold,
    )

    # Layer B: Accounting audit
    layer_b = audit_accounting(
        df=df,
        outcome_col=outcome_col,
        model_mechanisms=list(structural_mechanisms),
    )

    # Layer C: Repaired mathematical structure & formal verification
    layer_c = audit_mathematical_structure(
        model_id="M5_Unified_Structural_Spec",
        mechanisms=structural_mechanisms,
    )

    # Layer G: Scientific evidence synthesis & identification boundary report
    dossier = synthesize_scientific_evidence(
        claim=claim_str,
        layer_a=disc["verdict_layer_a"],
        layer_b=layer_b,
        layer_c=layer_c,
        layer_d=disc["verdict_layer_d"],
        layer_e=disc["verdict_layer_e"],
        layer_f=disc["verdict_layer_f"],
        certificate=disc["certificate"],
    )
    dossier["design_regime"] = design_regime
    dossier["per_channel_summary"] = disc["per_channel"]
    return dossier
