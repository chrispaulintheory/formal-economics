"""Frozen catalog of 24 structurally composed candidate models for the Milestone 4 tournament.

No simplified model is labeled as a definitive representation of an entire economic school;
each model explicitly states the exact mechanism combination and testable hypothesis it represents.
"""
from __future__ import annotations

from typing import Dict, List

from .structural import ModelSpec


CANDIDATE_MODELS: List[ModelSpec] = [
    # ---- Group A: Single-mechanism baselines embedded in the shared accounting substrate (6) ----
    ModelSpec(
        id="S01_Core_Accounting_Inertial",
        name="Core Accounting Substrate + Inertial Pricing",
        family="single_mechanism",
        mechanisms=(),
        hypothesis="Null structural baseline: inflation follows target-reverting inertia within the shared debt/fiscal/monetary accounting substrate, with zero behavioral demand, supply, conflict, or fiscal-valuation channels.",
    ),
    ModelSpec(
        id="S02_Demand_Linear_PC",
        name="Linear Demand Slack (Phillips Curve)",
        family="single_mechanism",
        mechanisms=("M1_DEMAND_SLACK", "M8_MONETARY_CREDIT"),
        hypothesis="Linear labor/output slack (Phillips curve) with standard monetary transmission suffices to predict inflation dynamics.",
    ),
    ModelSpec(
        id="S03_Capacity_Nonlinear",
        name="Nonlinear Capacity Bottleneck (Reverse-L)",
        family="single_mechanism",
        mechanisms=("M2_CAPACITY_NONLINEAR", "M8_MONETARY_CREDIT"),
        hypothesis="Inflation accelerates only convexly when activity breaches productive capacity (slack > 0), rather than linearly across slack regimes.",
    ),
    ModelSpec(
        id="S04_Supply_Energy_Import",
        name="Energy & Import Cost-Push Only",
        family="single_mechanism",
        mechanisms=("M3_ENERGY_IMPORT_SUPPLY", "M8_MONETARY_CREDIT"),
        hypothesis="External energy (Brent oil) and import/exchange-rate cost-push shocks drive inflation independently of domestic slack or fiscal channels.",
    ),
    ModelSpec(
        id="S05_Wage_Conflict",
        name="Wage-Price Distributional Conflict Only",
        family="single_mechanism",
        mechanisms=("M4_WAGE_CONFLICT", "M8_MONETARY_CREDIT"),
        hypothesis="Nominal wage bargaining and firm mark-up defence around labor-share targets drive inflation dynamics.",
    ),
    ModelSpec(
        id="S06_Fiscal_Valuation_FTPL",
        name="Fiscal Backing / Unfunded Deficit Valuation Only",
        family="single_mechanism",
        mechanisms=("M7_FISCAL_VALUATION_FTPL",),
        hypothesis="Direct unfunded-deficit / debt-valuation pressure drives inflation independently of output slack or supply shocks (sovereign-fiat scope).",
    ),

    # ---- Group B: Tradition-inspired composed structural models (8) ----
    ModelSpec(
        id="T01_Conventional_NK_Lite",
        name="Conventional Monetary + Anchored Expectations + Linear PC",
        family="tradition_inspired",
        mechanisms=("M1_DEMAND_SLACK", "M5_EXPECTATIONS_ANCHORED", "M8_MONETARY_CREDIT"),
        hypothesis="Standard 3-equation New Keynesian structure: linear slack, anchored expectations, and Taylor-rule real-rate transmission (passive fiscal).",
        enforce_passive_fiscal=True,
    ),
    ModelSpec(
        id="T02_Conventional_NK_Supply",
        name="Conventional Monetary + Supply Shocks + Anchored Expectations",
        family="tradition_inspired",
        mechanisms=("M1_DEMAND_SLACK", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED", "M8_MONETARY_CREDIT"),
        hypothesis="Standard open-economy NK inflation model adding energy and import cost-push shocks to slack and anchored expectations.",
        enforce_passive_fiscal=True,
    ),
    ModelSpec(
        id="T03_MMT_Inspired_SFC_Capacity",
        name="MMT-Inspired SFC Demand + Nonlinear Capacity + Conflict",
        family="tradition_inspired",
        mechanisms=("M2_CAPACITY_NONLINEAR", "M4_WAGE_CONFLICT", "M6_FISCAL_TRANSFER_DEMAND"),
        hypothesis="Stylized MMT-inspired composition: fiscal deficits/transfers enter aggregate demand (SFC), triggering inflation only via nonlinear capacity bottlenecks and wage-price conflict.",
    ),
    ModelSpec(
        id="T04_MMT_Inspired_SFC_Full",
        name="MMT-Inspired SFC + Capacity + Conflict + Supply Shocks",
        family="tradition_inspired",
        mechanisms=("M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY", "M4_WAGE_CONFLICT", "M6_FISCAL_TRANSFER_DEMAND"),
        hypothesis="Stylized MMT-inspired open-economy composition combining SFC fiscal demand, nonlinear bottlenecks, distributional conflict, and external energy/import supply shocks.",
    ),
    ModelSpec(
        id="T05_FTPL_Inspired_Core",
        name="FTPL-Inspired Fiscal Valuation + Anchored Expectations + Slack",
        family="tradition_inspired",
        mechanisms=("M1_DEMAND_SLACK", "M5_EXPECTATIONS_ANCHORED", "M7_FISCAL_VALUATION_FTPL"),
        hypothesis="Stylized FTPL-inspired composition: direct unfunded fiscal valuation combined with expectations and slack, without forced passive fiscal feedback.",
    ),
    ModelSpec(
        id="T06_FTPL_Inspired_Sticky_Supply",
        name="FTPL-Inspired Valuation + Supply + Expectations + Monetary",
        family="tradition_inspired",
        mechanisms=("M1_DEMAND_SLACK", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED", "M7_FISCAL_VALUATION_FTPL", "M8_MONETARY_CREDIT"),
        hypothesis="Stylized sticky-price FTPL open-economy composition adding energy/import supply shocks and monetary policy interaction to fiscal valuation.",
    ),
    ModelSpec(
        id="T07_Private_Credit_Monetary",
        name="Private Credit Expansion + Debt-Service Monetary Model",
        family="tradition_inspired",
        mechanisms=("M1_DEMAND_SLACK", "M5_EXPECTATIONS_ANCHORED", "M8_MONETARY_CREDIT"),
        hypothesis="Credit-cycle / Minsky-Borio inspired composition: private credit expansion boosts demand while rising private debt-service costs restrain demand.",
        use_credit_channel=True,
    ),
    ModelSpec(
        id="T08_Cost_Push_Conflict_Exp",
        name="Cost-Push Supply + Wage Conflict + Expectations",
        family="tradition_inspired",
        mechanisms=("M3_ENERGY_IMPORT_SUPPLY", "M4_WAGE_CONFLICT", "M5_EXPECTATIONS_ANCHORED"),
        hypothesis="Supply-and-bargaining inflation model: external cost shocks propagate into domestic prices via wage-price conflict and expectations without direct fiscal valuation.",
    ),

    # ---- Group C: Cross-tradition hybrids & nested structural comparisons (10) ----
    ModelSpec(
        id="H01_Supply_Expectations_Only",
        name="Supply + Anchored Expectations (No Slack, No Fiscal)",
        family="hybrid_ablation",
        mechanisms=("M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED"),
        hypothesis="Pure anchored-expectations + external cost-push baseline isolating whether domestic slack or fiscal mechanisms add value beyond oil/import shocks and anchoring.",
    ),
    ModelSpec(
        id="H02_Nonlinear_PC_Supply_Exp",
        name="Linear + Nonlinear Capacity + Supply + Expectations + Monetary",
        family="hybrid_ablation",
        mechanisms=("M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED", "M8_MONETARY_CREDIT"),
        hypothesis="Tests whether adding nonlinear capacity convexity (M2) to the open-economy NK model (T02) improves out-of-sample surge forecasting.",
    ),
    ModelSpec(
        id="H03_SFC_Fiscal_Supply_Exp",
        name="SFC Fiscal Demand + Linear Slack + Supply + Expectations + Monetary",
        family="hybrid_ablation",
        mechanisms=("M1_DEMAND_SLACK", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED", "M6_FISCAL_TRANSFER_DEMAND", "M8_MONETARY_CREDIT"),
        hypothesis="Tests whether adding SFC fiscal demand injection (M6) to T02 improves inflation and slack forecasts via indirect demand transmission.",
    ),
    ModelSpec(
        id="H04_FTPL_Capacity_Supply",
        name="FTPL Valuation + Nonlinear Capacity + Supply + Monetary",
        family="hybrid_ablation",
        mechanisms=("M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY", "M7_FISCAL_VALUATION_FTPL", "M8_MONETARY_CREDIT"),
        hypothesis="Cross-tradition hybrid combining FTPL fiscal valuation with MMT-style nonlinear capacity constraints and energy/import shocks.",
    ),
    ModelSpec(
        id="H05_Dual_Fiscal_Demand_Valuation",
        name="Dual Fiscal (SFC Demand + FTPL Valuation) + Supply + Exp + Monetary",
        family="hybrid_ablation",
        mechanisms=("M1_DEMAND_SLACK", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED", "M6_FISCAL_TRANSFER_DEMAND", "M7_FISCAL_VALUATION_FTPL", "M8_MONETARY_CREDIT"),
        hypothesis="Nests both SFC indirect fiscal demand (M6) and FTPL direct fiscal valuation (M7) simultaneously to test which channel dominates empirically.",
    ),
    ModelSpec(
        id="H06_Conflict_Capacity_Supply_Exp",
        name="Conflict + Nonlinear Capacity + Supply + Expectations + Monetary",
        family="hybrid_ablation",
        mechanisms=("M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY", "M4_WAGE_CONFLICT", "M5_EXPECTATIONS_ANCHORED", "M8_MONETARY_CREDIT"),
        hypothesis="Tests whether wage-price conflict (M4) adds predictive value on top of nonlinear capacity, supply shocks, and anchored expectations.",
    ),
    ModelSpec(
        id="H07_Credit_Fiscal_Supply_Exp",
        name="Private Credit + SFC Fiscal + Supply + Expectations + Monetary",
        family="hybrid_ablation",
        mechanisms=("M1_DEMAND_SLACK", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED", "M6_FISCAL_TRANSFER_DEMAND", "M8_MONETARY_CREDIT"),
        hypothesis="Financial-fiscal hybrid combining private credit/debt-service dynamics with SFC public fiscal demand and supply shocks.",
        use_credit_channel=True,
    ),
    ModelSpec(
        id="H08_Full_Composite_8Mech",
        name="Full 8-Mechanism Structural Composite (Regularized)",
        family="hybrid_ablation",
        mechanisms=(
            "M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY",
            "M4_WAGE_CONFLICT", "M5_EXPECTATIONS_ANCHORED", "M6_FISCAL_TRANSFER_DEMAND",
            "M7_FISCAL_VALUATION_FTPL", "M8_MONETARY_CREDIT",
        ),
        hypothesis="Full encompassing structural model nesting all 8 mechanisms under L2 regularization; primary reference model for Leave-One-Mechanism-Out (LOMO) ablation.",
        use_credit_channel=True,
    ),
    ModelSpec(
        id="H09_US_Survey_Exp_NK_Supply",
        name="Survey Expectations (MICH) + Slack + Supply + Monetary",
        family="hybrid_ablation",
        mechanisms=("M1_DEMAND_SLACK", "M3_ENERGY_IMPORT_SUPPLY", "M5_EXPECTATIONS_ANCHORED", "M8_MONETARY_CREDIT"),
        hypothesis="Tests direct household survey expectations (MICH, US) vs adaptive anchored expectations inside the open-economy NK model (T02).",
        use_survey_expectations=True,
    ),
    ModelSpec(
        id="H10_US_Survey_Exp_Dual_Fiscal",
        name="Survey Expectations + Dual Fiscal + Nonlinear Capacity + Supply",
        family="hybrid_ablation",
        mechanisms=(
            "M1_DEMAND_SLACK", "M2_CAPACITY_NONLINEAR", "M3_ENERGY_IMPORT_SUPPLY",
            "M5_EXPECTATIONS_ANCHORED", "M6_FISCAL_TRANSFER_DEMAND", "M7_FISCAL_VALUATION_FTPL",
            "M8_MONETARY_CREDIT",
        ),
        hypothesis="Tests direct survey expectations combined with dual fiscal channels and nonlinear capacity constraints.",
        use_survey_expectations=True,
    ),
]

MODEL_BY_ID: Dict[str, ModelSpec] = {m.id: m for m in CANDIDATE_MODELS}
