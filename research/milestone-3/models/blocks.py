"""Building blocks for the Milestone 3 dynamic comparison (three periods, perfect foresight).

Every block is a named, separately removable set of equations or inequalities, tagged with
the kind of assumption it is (the debugger's categories) and with the sources that motivate
it. Quantities are exact rationals (sympy.Rational): no floating point, no integer division.

Notation (t = 1, 2, 3; date 0 is history):
  P_t   price level              Y_t  real output         C_t  real consumption
  W_t   nominal wage             s_t  real primary surplus
  B_t   nominal one-period debt issued at t (B_0 given, B_3 = 0 is the TERMINAL block)
  Q_t   price at t of a bond paying 1 dollar at t+1 (Q_t = 1/(1+i_t))
Parameters are in PARAMS; change them only through `instance()`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

import sympy as sp

T = 3
R = sp.Rational

P = sp.symbols("P1:4", positive=True)
Y = sp.symbols("Y1:4", positive=True)
C = sp.symbols("C1:4", positive=True)
W = sp.symbols("W1:4", positive=True)
s = sp.symbols("s1:4", real=True)
B = sp.symbols("B1:3", real=True)          # B1, B2 (B3 = 0)
Q = sp.symbols("Q1:3", positive=True)      # Q1, Q2

ALL_UNKNOWNS = [*P, *Y, *C, *W, *s, *B, *Q]
OBSERVABLE = {"P", "Y", "C", "W", "s", "B", "Q"}   # all are measurable in principle; expectations are not variables here

PARAMS = dict(
    B0=R(96), P0=R(1), W0=R(3, 5), a=R(1),        # history: wage share W0/(a P0) = 0.6
    beta=R(24, 25), Ystar=R(100), g=R(20),
    sbar=(R(10), R(20), R(70)),                   # active surplus path
    qbar=(R(47, 50), R(47, 50)),                  # interest-rate peg, i = 3/47 (about 6.4%)
    omega_f=R(3, 5), omega_w=R(13, 20),           # firms accept wage share 0.60; workers target 0.65
    theta_f=R(1, 2), theta_w=R(1, 2),
    kappa=R(1, 2),                                # demand-pull: price response to utilisation gap
    pc_slope=R(1, 4),                             # sticky-price Phillips slope (FTPL extension)
    alpha1=R(4, 5), alpha2=R(1, 10),              # SFC consumption function
    tau=R(1, 5),
    transfer=(R(0), R(0), R(0)),                  # lump-sum transfer shock (real), lowers s_t one for one
)


@dataclass
class Block:
    name: str
    category: str            # debugger category, see debugger/categories.py
    text: str
    sources: list[str]
    build: callable          # params -> list of sympy relations
    unknowns_introduced: list = field(default_factory=list)


def _omega(Wt, Pt, p):
    return Wt / (p["a"] * Pt)


def make_blocks(p=PARAMS) -> dict[str, Block]:
    b: dict[str, Block] = {}
    Pm = (p["P0"], *P)          # P_{t-1} lookup: Pm[t-1]
    Wm = (p["W0"], *W)

    b["BUDGET"] = Block("BUDGET", "accounting",
        "Consolidated government flow budget at dates 1 and 2: B_{t-1} = P_t s_t + Q_t B_t.",
        ["FTPL-04 (eq. 1.15)", "MWW ch. 5 sectoral balances (accounting, accepted by both)"],
        lambda p: [sp.Eq(p["B0"], P[0] * s[0] + Q[0] * B[0]),
                   sp.Eq(B[0], P[1] * s[1] + Q[1] * B[1])])
    b["TERMINAL"] = Block("TERMINAL", "boundary",
        "No government debt is held after the horizon (B_3 = 0): B_2 = P_3 s_3. Stylized finite-horizon "
        "stand-in for the transversality condition; requires that nobody wants to hold money or "
        "bonds after the last date. Explicitly rejected by MMT (public debt is private net wealth) "
        "and violated in infinite-horizon economies with convenience yield / r < g.",
        ["FTPL-04 (M1 = 0 is demanded)", "C-FTPL-GEN P2/P5"],
        lambda p: [sp.Eq(B[1], P[2] * s[2])])
    b["FISCAL_ACTIVE_EARLY"] = Block("FISCAL_ACTIVE_EARLY", "policy_rule",
        "Real primary surpluses at dates 1 and 2 are set exogenously (do not respond to prices).",
        ["FTPL-05"], lambda p: [sp.Eq(s[0], p["sbar"][0] - p["transfer"][0]), sp.Eq(s[1], p["sbar"][1] - p["transfer"][1])])
    b["FISCAL_ACTIVE_LATE"] = Block("FISCAL_ACTIVE_LATE", "policy_rule",
        "The final surplus is also exogenous (active fiscal policy). Dropping this block is the "
        "passive (Ricardian) regime: s_3 adjusts to whatever repays the debt.",
        ["FTPL-05", "C-FTPL-GEN P4"], lambda p: [sp.Eq(s[2], p["sbar"][2] - p["transfer"][2])])
    b["TAX_RULE"] = Block("TAX_RULE", "policy_rule",
        "Surplus = proportional taxes minus purchases: s_t = tau Y_t - g (automatic stabilisers). "
        "Alternative to the exogenous-surplus blocks.",
        ["MMT-12 (taxes withdraw spending)", "MWW ch. 5"],
        lambda p: [sp.Eq(s[t], p["tau"] * Y[t] - p["g"] - p["transfer"][t]) for t in range(T)])
    b["PEG"] = Block("PEG", "policy_rule",
        "The central bank fixes the nominal interest rate at dates 1 and 2.",
        ["FTPL-25 (interest-rate target sets expected inflation)", "MMT-15 context (rate set by CB)"],
        lambda p: [sp.Eq(Q[0], p["qbar"][0]), sp.Eq(Q[1], p["qbar"][1])])
    b["TAYLOR"] = Block("TAYLOR", "policy_rule",
        "Interest rate responds to inflation: 1 + i_t = (1 + i*)(P_t/P_{t-1})^phi with phi = 3/2, "
        "written polynomially via phi = 2 approximation is avoided: we use the linear rule "
        "1 + i_t = 1 + i* + 3/2 (P_t/P_{t-1} - 1).",
        ["standard New Keynesian rule; not in the MMT or FTPL corpus"],
        lambda p: [sp.Eq(Q[t] * (Pm[t] * (1 / p["qbar"][t] - R(3, 2)) + R(3, 2) * P[t]), Pm[t]) for t in range(2)])
    b["EULER"] = Block("EULER", "behavioural",
        "Representative household, log utility, perfect foresight: Q_t P_{t+1} C_{t+1} = beta P_t C_t.",
        ["FTPL-02 (representative agent)", "Cochrane book ch. 2"],
        lambda p: [sp.Eq(Q[t] * P[t + 1] * C[t + 1], p["beta"] * P[t] * C[t]) for t in range(2)])
    b["CONSFN"] = Block("CONSFN", "behavioural",
        "Stock-flow consumption function (Godley-Lavoie SIM type): C_t = alpha1 ((1 - tau) Y_t + transfer_t) + "
        "alpha2 * real wealth B_{t-1}/P_t for t = 1, 2, 3 (3 equations, leaving terminal wealth B_3 endogenous). "
        "Note: pairing 3-date CONSFN with TERMINAL (B_3 = 0) double-counts the terminal boundary (20 eqs in 19 unknowns).",
        ["MWW ch. 5 sectoral balances; Godley and Lavoie (2007) model SIM (not in corpus)"],
        lambda p: [sp.Eq(C[t] * P[t], p["alpha1"] * ((1 - p["tau"]) * Y[t] + p["transfer"][t]) * P[t] + p["alpha2"] * (p["B0"] if t == 0 else B[t - 1]))
                   for t in range(T)])
    b["GOODS"] = Block("GOODS", "accounting",
        "Goods market: C_t + g = Y_t (closed economy, no investment).",
        ["MMT-03 (AD = PY)", "FTPL-02 (endowment consumed)"],
        lambda p: [sp.Eq(C[t] + p["g"], Y[t]) for t in range(T)])
    b["ENDOWMENT"] = Block("ENDOWMENT", "boundary",
        "Output is a fixed endowment at capacity: Y_t = Y*.",
        ["FTPL-02 (constant endowment)", "C-FTPL-GEN P6"],
        lambda p: [sp.Eq(Y[t], p["Ystar"]) for t in range(T)])
    b["TERMINAL_OUTPUT"] = Block("TERMINAL_OUTPUT", "boundary",
        "Output is back at capacity in the final period (the output gap closes within the horizon).",
        ["common NK finite-horizon closure; not stated in either corpus"],
        lambda p: [sp.Eq(Y[2], p["Ystar"])])
    b["CAPACITY"] = Block("CAPACITY", "scope",
        "Output cannot exceed capacity: Y_t <= Y*.",
        ["MMT-07 (capacity limit)", "MWW 8.4 reverse-L"],
        lambda p: [Y[t] <= p["Ystar"] for t in range(T)])
    b["WAGES_CONFLICT"] = Block("WAGES_CONFLICT", "behavioural",
        "Workers raise nominal wages when last period's wage share is below their target: "
        "W_t = W_{t-1} (1 + theta_w (omega_w - omega_{t-1})).",
        ["MMT-04 (conflicting claims)", "C-MMT-GEN P5/P6", "Rowthorn (1977) (not in corpus)"],
        lambda p: [sp.Eq(W[t], Wm[t] * (1 + p["theta_w"] * (p["omega_w"] - _omega(Wm[t], Pm[t], p))))
                   for t in range(T)])
    b["PRICES_CONFLICT"] = Block("PRICES_CONFLICT", "behavioural",
        "Stylized purely backward-looking mark-up defence: firms raise prices from last period's wage "
        "share and do not respond to current demand: P_t = P_{t-1} (1 + theta_f (omega_{t-1} - omega_f)). "
        "Prices are predetermined at t. Fidelity caveat (M3 revision): this is an unfaithful simplification "
        "of MMT-26 (MWW sec. 11.8), which states firms 'forecast their expected costs over some future period'.",
        ["MMT-04", "MMT-06 (mark-up pricing below capacity)", "MMT-26 (stylized; omits forward-looking cost forecasts)"],
        lambda p: [sp.Eq(P[t], Pm[t] * (1 + p["theta_f"] * (_omega(Wm[t], Pm[t], p) - p["omega_f"])))
                   for t in range(T)])
    b["PRICES_CONFLICT_DEMAND"] = Block("PRICES_CONFLICT_DEMAND", "behavioural",
        "As PRICES_CONFLICT plus a demand-pull term: + kappa (Y_t - Y*)/Y* (prices respond to "
        "utilisation in the same period). Alternative to PRICES_CONFLICT.",
        ["MMT-02 (demand-pull)", "MMT-07 (bottlenecks before Y*)", "FTPL-21 (supply shock via Phillips curve)"],
        lambda p: [sp.Eq(P[t], Pm[t] * (1 + p["theta_f"] * (_omega(Wm[t], Pm[t], p) - p["omega_f"])
                                       + p["kappa"] * (Y[t] - p["Ystar"]) / p["Ystar"]))
                   for t in range(T)])
    b["STICKY_PC"] = Block("STICKY_PC", "behavioural",
        "Price-adjustment (Phillips) relation without conflict: P_t = P_{t-1} (1 + pc_slope (Y_t - Y*)/Y*). "
        "A backward-looking stand-in for Cochrane's sticky-price extension; his own uses a "
        "forward-looking New Keynesian curve (FTPL-30, Hoover sec. 3).",
        ["FTPL-29", "FTPL-30", "FTPL-21"],
        lambda p: [sp.Eq(P[t], Pm[t] * (1 + p["pc_slope"] * (Y[t] - p["Ystar"]) / p["Ystar"])) for t in range(T)])
    b["WAGES_FIXED"] = Block("WAGES_FIXED", "boundary",
        "Nominal wages are fixed at W0 (pins W when the price block does not use wages).",
        ["bookkeeping block"], lambda p: [sp.Eq(W[t], p["W0"]) for t in range(T)])
    for k, v in b.items():
        v.relations = v.build(p)
    return b


# The three models requested in the brief, plus two variants, as sets of block names.
MODELS = {
    "FTPL_FLEX": ["BUDGET", "TERMINAL", "FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE", "PEG",
                  "EULER", "GOODS", "ENDOWMENT", "WAGES_FIXED"],
    "FTPL_STICKY": ["BUDGET", "TERMINAL", "FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE", "PEG",
                    "EULER", "GOODS", "STICKY_PC", "WAGES_FIXED"],
    "MMT_CONFLICT": ["BUDGET", "TERMINAL", "FISCAL_ACTIVE_EARLY", "PEG", "EULER", "GOODS",
                     "PRICES_CONFLICT_DEMAND", "WAGES_CONFLICT", "TERMINAL_OUTPUT", "CAPACITY"],
    "MMT_SFC": ["BUDGET", "TAX_RULE", "PEG", "CONSFN", "GOODS", "PRICES_CONFLICT_DEMAND",
                "WAGES_CONFLICT", "CAPACITY"],
    # Candidate joint models
    "JOINT_PREDET": ["BUDGET", "TERMINAL", "FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE", "PEG",
                     "EULER", "GOODS", "PRICES_CONFLICT", "WAGES_CONFLICT", "TERMINAL_OUTPUT", "CAPACITY"],
    "JOINT_DEMAND": ["BUDGET", "TERMINAL", "FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE", "PEG",
                     "EULER", "GOODS", "PRICES_CONFLICT_DEMAND", "WAGES_CONFLICT", "TERMINAL_OUTPUT", "CAPACITY"],
    "JOINT_DEMAND_OPEN": ["BUDGET", "TERMINAL", "FISCAL_ACTIVE_EARLY", "FISCAL_ACTIVE_LATE", "PEG",
                          "EULER", "GOODS", "PRICES_CONFLICT_DEMAND", "WAGES_CONFLICT", "CAPACITY"],
}


def instance(**overrides):
    p = dict(PARAMS)
    p.update(overrides)
    return p
