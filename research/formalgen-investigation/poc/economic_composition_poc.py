"""Formal Economics — Economic Composition Proof-of-Concept (Historical Exploratory Prototype).

IMPORTANT EPISTEMIC & GOVERNANCE NOTICE:
  - This prototype is an exploratory research artifact — NOT Milestone 9 completion.
  - Its passing tests establish preliminary feasibility on developer-supplied examples only;
    they do NOT establish empirical validity, independent validation, or new economic knowledge.
  - Its live Milestone 7 BOED/warrant integration calls the frozen Milestone 7 implementation
    at commit 56ef107, which received a REVISE verdict from Claude's independent review
    (commit 713ec72) due to six foundational defects including warrant provenance (Failure F1).
    Therefore, warrants emitted by this prototype are explicitly marked as dependent on an
    unrevised implementation requiring Milestone 7.1 repair and are NOT independently trustworthy.
  - Generated Lean 4.36.0 source (`poc_certificate.lean`) is code-generated only; kernel
    compilation with `lean` is tracked separately from generation.

Apache 2.0 Attribution Notice:
  The typed interface screening pattern, exact-rational Z3 QF_LRA joint domain
  check, structural edit immutability checks, and byte-frozen proof-repair
  validation are adapted from FormalGen (https://github.com/lamm-mit/FormalGen,
  upstream commit 84c9d2a565a9c4be022d13d3ca33522b044030e4), licensed under the
  Apache License, Version 2.0. Modified and extended here for economic dimensional
  algebra, stock-flow consistency, Lean 4.36.0 (Mathlib-free) code generation,
  and read-only Milestone 7 BOED integration.

Run standalone:
  /Volumes/projects/formal_economics/research/milestone-5/.venv/bin/python \
      research/formalgen-investigation/poc/economic_composition_poc.py
"""
from __future__ import annotations

import ast
from copy import deepcopy
from dataclasses import dataclass, field
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

import z3

# Read-only import of frozen Milestone 7 engine (zero modifications to M7!)
REPO_ROOT = Path(__file__).resolve().parents[3]
M7_SRC = REPO_ROOT / "research" / "milestone-7" / "src"
if str(M7_SRC) not in sys.path:
    sys.path.insert(0, str(M7_SRC))


def canonical_digest(value: Any) -> str:
    """Deterministic SHA-256 digest over canonical JSON or raw bytes/strings."""
    if not isinstance(value, (str, bytes)):
        value = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


# =============================================================================
# 1. Economic Dimensional & Scale-Prefix Algebra (6-Axis + Exact Prefix Check)
# =============================================================================
# Axes: (CUR, REAL, TIME, LABOR, PRICE, SHARES)
ECON_AXES = ("CUR", "REAL", "TIME", "LABOR", "PRICE", "SHARES")
DimVec = Tuple[Fraction, Fraction, Fraction, Fraction, Fraction, Fraction]

ZERO_DIM: DimVec = (Fraction(0),) * 6

# Unit registry: (dimension_vector, exact_scale_factor_relative_to_base)
# Unlike FormalGen's prefix-blind units.json, scale prefixes are explicit!
ECON_UNITS: Dict[str, Tuple[DimVec, Fraction]] = {
    "1": (ZERO_DIM, Fraction(1)),
    "ratio": (ZERO_DIM, Fraction(1)),
    "USD": ((Fraction(1), Fraction(0), Fraction(0), Fraction(0), Fraction(0), Fraction(0)), Fraction(1)),
    "M_USD": ((Fraction(1), Fraction(0), Fraction(0), Fraction(0), Fraction(0), Fraction(0)), Fraction(10**6)),
    "B_USD": ((Fraction(1), Fraction(0), Fraction(0), Fraction(0), Fraction(0), Fraction(0)), Fraction(10**9)),
    "REAL_GOOD": ((Fraction(0), Fraction(1), Fraction(0), Fraction(0), Fraction(0), Fraction(0)), Fraction(1)),
    "B_REAL_GOOD": ((Fraction(0), Fraction(1), Fraction(0), Fraction(0), Fraction(0), Fraction(0)), Fraction(10**9)),
    "quarter": ((Fraction(0), Fraction(0), Fraction(1), Fraction(0), Fraction(0), Fraction(0)), Fraction(1)),
    "year": ((Fraction(0), Fraction(0), Fraction(1), Fraction(0), Fraction(0), Fraction(0)), Fraction(4)),
    "month": ((Fraction(0), Fraction(0), Fraction(1), Fraction(0), Fraction(0), Fraction(0)), Fraction(1, 3)),
    "labor_hr": ((Fraction(0), Fraction(0), Fraction(0), Fraction(1), Fraction(0), Fraction(0)), Fraction(1)),
    "CPI_index": ((Fraction(1), Fraction(-1), Fraction(0), Fraction(0), Fraction(0), Fraction(0)), Fraction(1)),
    # Compound convenience units
    "B_USD/quarter": ((Fraction(1), Fraction(0), Fraction(-1), Fraction(0), Fraction(0), Fraction(0)), Fraction(10**9)),
    "M_USD/quarter": ((Fraction(1), Fraction(0), Fraction(-1), Fraction(0), Fraction(0), Fraction(0)), Fraction(10**6)),
    "B_USD/year": ((Fraction(1), Fraction(0), Fraction(-1), Fraction(0), Fraction(0), Fraction(0)), Fraction(10**9, 4)),
    "B_REAL_GOOD/quarter": ((Fraction(0), Fraction(1), Fraction(-1), Fraction(0), Fraction(0), Fraction(0)), Fraction(10**9)),
    "1/quarter": ((Fraction(0), Fraction(0), Fraction(-1), Fraction(0), Fraction(0), Fraction(0)), Fraction(1)),
    "1/year": ((Fraction(0), Fraction(0), Fraction(-1), Fraction(0), Fraction(0), Fraction(0)), Fraction(1, 4)),
    "1/month": ((Fraction(0), Fraction(0), Fraction(-1), Fraction(0), Fraction(0), Fraction(0)), Fraction(3)),
}


@dataclass(frozen=True)
class EconPort:
    """7-tuple typed economic interface port."""
    name: str
    concept: str          # Canonical concept (e.g. 'money_broad', 'money_base', 'inflation_rate')
    unit: str             # Key in ECON_UNITS (encodes BOTH dimension vector & scale prefix!)
    carrier: str          # 'stock' | 'flow' | 'rate' | 'ratio' | 'expectation' | 'regime_flag'
    valuation: str        # 'nominal' | 'real' | 'index' | 'dimensionless'
    frequency: str        # 'quarterly' | 'monthly' | 'annual' | 'instantaneous'
    sector_boundary: str  # e.g. 'consolidated_gov_cb' | 'private_nonbank' | 'currency_user' | 'aggregate'

    @property
    def dim_and_scale(self) -> Tuple[DimVec, Fraction]:
        if self.unit not in ECON_UNITS:
            raise ValueError(f"Unknown economic unit: {self.unit}")
        return ECON_UNITS[self.unit]

    def signature(self) -> Tuple[Any, ...]:
        dim, scale = self.dim_and_scale
        return (self.concept, dim, scale, self.carrier, self.valuation, self.frequency, self.sector_boundary)


def check_port_compatibility(donor: EconPort, recipient: EconPort) -> Tuple[bool, List[str]]:
    """Strict 7-tuple economic compatibility check catching macro category errors."""
    errors: List[str] = []
    if donor.concept != recipient.concept:
        errors.append(f"concept_mismatch: {donor.concept} != {recipient.concept}")
    d_dim, d_scale = donor.dim_and_scale
    r_dim, r_scale = recipient.dim_and_scale
    if d_dim != r_dim:
        errors.append(f"dimension_mismatch: {donor.unit} ({d_dim}) != {recipient.unit} ({r_dim})")
    elif d_scale != r_scale:
        errors.append(f"scale_prefix_mismatch: {donor.unit} (scale={d_scale}) != {recipient.unit} (scale={r_scale})")
    if donor.carrier != recipient.carrier:
        errors.append(f"carrier_mismatch (e.g. stock vs flow): {donor.carrier} != {recipient.carrier}")
    if donor.valuation != recipient.valuation:
        errors.append(f"valuation_mismatch (e.g. nominal vs real): {donor.valuation} != {recipient.valuation}")
    if donor.frequency != recipient.frequency:
        errors.append(f"frequency_mismatch: {donor.frequency} != {recipient.frequency}")
    if donor.sector_boundary != recipient.sector_boundary and "aggregate" not in (donor.sector_boundary, recipient.sector_boundary):
        errors.append(f"sector_boundary_mismatch: {donor.sector_boundary} != {recipient.sector_boundary}")
    return (len(errors) == 0), errors


# =============================================================================
# 2. Quadruple-Entry Stock-Flow Consistency (SFC) Matrix Checker
# =============================================================================
@dataclass(frozen=True)
class TransactionFlowMatrix:
    """Exact rational Transaction-Flow Matrix (TFM).

    Every transaction row must sum to 0 across sectors (every payment has a recipient).
    Every sector column must sum to 0 once net financial asset change (-delta_NFA) is included.
    """
    sectors: Tuple[str, ...]
    rows: Dict[str, Dict[str, Fraction]]  # flow_name -> {sector: exact rational amount}

    def check_sfc(self) -> Tuple[bool, List[str]]:
        errors: List[str] = []
        for row_name, entries in self.rows.items():
            row_sum = sum((entries.get(s, Fraction(0)) for s in self.sectors), Fraction(0))
            if row_sum != 0:
                errors.append(f"sfc_row_imbalance[{row_name}]: sum={row_sum} != 0")
        for sector in self.sectors:
            col_sum = sum((entries.get(sector, Fraction(0)) for entries in self.rows.values()), Fraction(0))
            if col_sum != 0:
                errors.append(f"sfc_col_imbalance[{sector}]: sum={col_sum} != 0")
        return (len(errors) == 0), errors


# =============================================================================
# 3. Z3 Joint Linear Domain Feasibility Screen (Adapted from FormalGen)
# =============================================================================
def _parse_affine(node: ast.AST) -> Optional[Dict[str, Fraction]]:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return {"": Fraction(str(node.value))}
    if isinstance(node, ast.Name):
        return {node.id: Fraction(1)}
    if isinstance(node, ast.UnaryOp):
        inner = _parse_affine(node.operand)
        if inner is None:
            return None
        sign = -1 if isinstance(node.op, ast.USub) else 1
        return {k: sign * v for k, v in inner.items()}
    if isinstance(node, ast.BinOp):
        a, b = _parse_affine(node.left), _parse_affine(node.right)
        if a is None or b is None:
            return None
        if isinstance(node.op, (ast.Add, ast.Sub)):
            sign = -1 if isinstance(node.op, ast.Sub) else 1
            out = {k: a.get(k, Fraction(0)) + sign * b.get(k, Fraction(0)) for k in a.keys() | b.keys()}
            return {k: v for k, v in out.items() if v != 0}
        if isinstance(node.op, ast.Mult):
            a_vars, b_vars = a.keys() - {""}, b.keys() - {""}
            if a_vars and b_vars:
                return None
            var_d, const_d = (a, b) if a_vars else (b, a)
            c = const_d.get("", Fraction(0))
            return {k: v * c for k, v in var_d.items() if v * c != 0}
        if isinstance(node.op, ast.Div):
            if b.keys() - {""} or b.get("", Fraction(0)) == 0:
                return None
            c = b[""]
            return {k: v / c for k, v in a.items()}
    return None


def z3_joint_domain_screen(
    donor_conditions: Sequence[str],
    recipient_conditions: Sequence[str],
    shared_bindings: Sequence[Tuple[str, str]],
) -> Dict[str, Any]:
    """Check joint QF_LRA feasibility of donor and recipient linear domain predicates."""
    solver = z3.SolverFor("QF_LRA")
    omitted_nonlinear: List[str] = []
    vars_map: Dict[str, z3.ArithRef] = {}

    def get_var(prefix: str, name: str) -> z3.ArithRef:
        key = f"{prefix}__{name}"
        if key not in vars_map:
            vars_map[key] = z3.Real(key)
        return vars_map[key]

    def add_conditions(prefix: str, conds: Sequence[str]) -> None:
        for cond in conds:
            tree = ast.parse(cond, mode="eval").body
            if not isinstance(tree, ast.Compare) or len(tree.ops) != 1:
                omitted_nonlinear.append(cond)
                continue
            aff = _parse_affine(ast.BinOp(left=tree.left, op=ast.Sub(), right=tree.comparators[0]))
            if aff is None:
                omitted_nonlinear.append(cond)
                continue
            expr = sum(
                (z3.RealVal(str(coeff)) * (get_var(prefix, v) if v else 1) for v, coeff in aff.items()),
                z3.RealVal(0),
            )
            op_name = type(tree.ops[0]).__name__
            clause = {
                "Eq": expr == 0,
                "NotEq": expr != 0,
                "Lt": expr < 0,
                "LtE": expr <= 0,
                "Gt": expr > 0,
                "GtE": expr >= 0,
            }[op_name]
            solver.add(clause)

    add_conditions("donor", donor_conditions)
    add_conditions("recip", recipient_conditions)
    for d_var, r_var in shared_bindings:
        solver.add(get_var("donor", d_var) == get_var("recip", r_var))

    status = solver.check()
    witness: Optional[Dict[str, str]] = None
    if status == z3.sat:
        model = solver.model()
        witness = {k: str(model.eval(v, model_completion=True)) for k, v in sorted(vars_map.items())}
    return {
        "feasible": status == z3.sat,
        "z3_status": str(status),
        "omitted_nonlinear_constraints": omitted_nonlinear,
        "witness": witness,
    }


# =============================================================================
# 4. Economic Mechanisms, Compositions & Mutation Operators
# =============================================================================
@dataclass
class EconMechanism:
    """Reusable typed economic mechanism block with explicit epistemic tier & regime."""
    name: str
    kind: str  # 'identity' | 'institutional_rule' | 'mechanism' | 'equilibrium_condition'
    tier: str  # 'T1'..'T6'
    regime: str
    inputs: Dict[str, EconPort]
    outputs: Dict[str, EconPort]
    params: Dict[str, Tuple[Fraction, str]]  # param_name -> (default_value, unit)
    equations: Dict[str, str]                # output_field -> safe arithmetic expression
    domain_conditions: List[str]
    source_quote_id: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "tier": self.tier,
            "regime": self.regime,
            "inputs": {k: vars(v) for k, v in self.inputs.items()},
            "outputs": {k: vars(v) for k, v in self.outputs.items()},
            "params": {k: [str(v[0]), v[1]] for k, v in self.params.items()},
            "equations": dict(self.equations),
            "domain_conditions": list(self.domain_conditions),
            "source_quote_id": self.source_quote_id,
        }


@dataclass
class EconComposition:
    """Typed composition of economic mechanisms with SFC verification & mutation lineage."""
    name: str
    mechanisms: List[EconMechanism]
    wires: List[Tuple[str, str, str, str]]  # (src_mech, src_port, dst_mech, dst_port)
    tfm: TransactionFlowMatrix
    regime: str
    lineage: List[Dict[str, Any]] = field(default_factory=list)

    def digest(self) -> str:
        payload = {
            "name": self.name,
            "regime": self.regime,
            "mechanisms": [m.to_dict() for m in self.mechanisms],
            "wires": self.wires,
            "tfm": {
                "sectors": list(self.tfm.sectors),
                "rows": {r: {s: str(v) for s, v in cols.items()} for r, cols in self.tfm.rows.items()},
            },
        }
        return canonical_digest(payload)

    def verify_composition(self) -> Dict[str, Any]:
        """Run full T1-T3 compositional check: port typing, Z3 joint feasibility, SFC matrix."""
        mechs = {m.name: m for m in self.mechanisms}
        port_errors: List[str] = []
        z3_reports: List[Dict[str, Any]] = []
        regime_errors: List[str] = []

        for m in self.mechanisms:
            if m.regime != "universal" and m.regime != self.regime:
                regime_errors.append(f"regime_mismatch[{m.name}]: mechanism={m.regime} vs composition={self.regime}")

        for src_m, src_p, dst_m, dst_p in self.wires:
            donor = mechs[src_m].outputs[src_p]
            recip = mechs[dst_m].inputs[dst_p]
            ok, errs = check_port_compatibility(donor, recip)
            if not ok:
                port_errors.extend([f"{src_m}.{src_p} -> {dst_m}.{dst_p}: {e}" for e in errs])
            z3_rep = z3_joint_domain_screen(
                mechs[src_m].domain_conditions,
                mechs[dst_m].domain_conditions,
                [(src_p, dst_p)],
            )
            z3_reports.append({"wire": f"{src_m}.{src_p}->{dst_m}.{dst_p}", **z3_rep})

        sfc_ok, sfc_errors = self.tfm.check_sfc()
        z3_ok = all(r["feasible"] for r in z3_reports)
        tier_order = ["T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"]
        weakest_tier = max((m.tier for m in self.mechanisms), key=lambda t: tier_order.index(t))
        passed = not port_errors and not regime_errors and sfc_ok and z3_ok

        return {
            "passed": passed,
            "composition_name": self.name,
            "composition_sha256": self.digest(),
            "weakest_premise_tier": weakest_tier,
            "port_errors": port_errors,
            "regime_errors": regime_errors,
            "sfc_ok": sfc_ok,
            "sfc_errors": sfc_errors,
            "z3_joint_checks": z3_reports,
            "epistemic_scope": (
                "FORMALLY_CONSISTENT_T1_T3_ONLY: Certifies typed interface compatibility, "
                "stock-flow accounting closure, and joint linear domain feasibility. "
                "Does NOT establish empirical truth or causal identification."
            ),
        }


# --- Mutation Operators (Addition, Substitution, Crossover) ---

def mutate_addition(
    parent: EconComposition,
    new_branch: EconMechanism,
    assembly: EconMechanism,
    new_wires: List[Tuple[str, str, str, str]],
    updated_tfm: TransactionFlowMatrix,
    child_name: str,
) -> Tuple[EconComposition, Dict[str, Any]]:
    """Addition: m o (f x g) o Delta_A, keeping all parent mechanisms byte-immutable."""
    child = EconComposition(
        name=child_name,
        mechanisms=deepcopy(parent.mechanisms) + [deepcopy(new_branch), deepcopy(assembly)],
        wires=list(parent.wires) + list(new_wires),
        tfm=updated_tfm,
        regime=parent.regime,
    )
    # Immutability check (adapted from formalgen/discovery.py)
    parent_by_name = {m.name: m.to_dict() for m in parent.mechanisms}
    child_by_name = {m.name: m.to_dict() for m in child.mechanisms}
    assert all(child_by_name[k] == v for k, v in parent_by_name.items()), "Retained parent mechanism mutated!"
    receipt = {
        "operator": "addition",
        "parent_name": parent.name,
        "parent_sha256": parent.digest(),
        "child_name": child.name,
        "child_sha256": child.digest(),
        "added_mechanisms": [new_branch.name, assembly.name],
        "retained_mechanisms": [m.name for m in parent.mechanisms],
    }
    child.lineage = list(parent.lineage) + [receipt]
    return child, receipt


def mutate_substitution(
    parent: EconComposition,
    replaced_name: str,
    replacement: EconMechanism,
    declared_changes: Dict[str, List[str]],
    child_name: str,
) -> Tuple[EconComposition, Dict[str, Any]]:
    """Substitution: C[f] -> C[f'] at fixed typed boundary with explicit changes diff."""
    idx = next(i for i, m in enumerate(parent.mechanisms) if m.name == replaced_name)
    old_mech = parent.mechanisms[idx]
    # Verify boundary compatibility
    assert set(old_mech.outputs) <= set(replacement.outputs), "Replacement omits parent output ports"
    for port_name, old_port in old_mech.outputs.items():
        ok, errs = check_port_compatibility(replacement.outputs[port_name], old_port)
        assert ok, f"Substitution output boundary incompatible on {port_name}: {errs}"

    new_mechs = deepcopy(parent.mechanisms)
    new_mechs[idx] = deepcopy(replacement)
    new_wires = [
        (replacement.name if sm == replaced_name else sm, sp, replacement.name if dm == replaced_name else dm, dp)
        for sm, sp, dm, dp in parent.wires
    ]
    actual_changes = {
        "replaced_mechanism": [replaced_name],
        "new_mechanism": [replacement.name],
        "new_params": sorted(set(replacement.params) - set(old_mech.params)),
        "new_conditions": sorted(set(replacement.domain_conditions) - set(old_mech.domain_conditions)),
    }
    assert actual_changes == declared_changes, f"Undeclared substitution changes: {actual_changes} != {declared_changes}"

    child = EconComposition(
        name=child_name,
        mechanisms=new_mechs,
        wires=new_wires,
        tfm=parent.tfm,
        regime=parent.regime,
    )
    receipt = {
        "operator": "substitution",
        "parent_name": parent.name,
        "parent_sha256": parent.digest(),
        "child_name": child.name,
        "child_sha256": child.digest(),
        "replaced": replaced_name,
        "replacement": replacement.name,
        "declared_changes": declared_changes,
    }
    child.lineage = list(parent.lineage) + [receipt]
    return child, receipt


def mutate_crossover(
    recipient: EconComposition,
    donor: EconComposition,
    donor_block_name: str,
    entry_adapter: EconMechanism,
    exit_adapter: EconMechanism,
    context_ports: Dict[str, EconPort],
    rewired_edges: List[Tuple[str, str, str, str]],
    updated_tfm: TransactionFlowMatrix,
    child_name: str,
) -> Tuple[EconComposition, Dict[str, Any]]:
    """Crossover: C[f] -> C[b o lift(d) o a] with product-lift context carry."""
    donor_mech = deepcopy(next(m for m in donor.mechanisms if m.name == donor_block_name))
    # Product-lift context carry (adapted from formalgen/discovery.py:131-142)
    for cname, cport in context_ports.items():
        assert cname not in donor_mech.inputs and cname not in donor_mech.outputs, "Context collides with donor port"
        donor_mech.inputs[cname] = cport
        donor_mech.outputs[cname] = cport
        donor_mech.equations[cname] = cname  # identity carry preserves donor law intact!

    child = EconComposition(
        name=child_name,
        mechanisms=deepcopy(recipient.mechanisms) + [deepcopy(entry_adapter), donor_mech, deepcopy(exit_adapter)],
        wires=list(recipient.wires) + list(rewired_edges),
        tfm=updated_tfm,
        regime=recipient.regime,
    )
    receipt = {
        "operator": "crossover",
        "recipient_name": recipient.name,
        "recipient_sha256": recipient.digest(),
        "donor_name": donor.name,
        "donor_sha256": donor.digest(),
        "child_name": child.name,
        "child_sha256": child.digest(),
        "inherited_donor_block": donor_block_name,
        "product_lift_context": sorted(context_ports.keys()),
        "adapters": [entry_adapter.name, exit_adapter.name],
    }
    child.lineage = list(recipient.lineage) + [receipt]
    return child, receipt


# =============================================================================
# 5. Mathlib-Free Lean 4.36.0 Certificate Emitter + Proof Reuse Chain
# =============================================================================
def emit_econ_lean436_certificate(comp: EconComposition) -> str:
    """Emit a self-contained, zero-dependency Lean 4.36.0 certificate.

    Proves:
      1. Pure Lean 4.36.0 `EconStaticFamily` categorical identity & associativity (`rfl`).
      2. Exact-integer (basis-point scaled) Stock-Flow Consistency (TFM row & column zero sums).
      3. Per-mechanism domain preservation theorems (`preserves_m0`, `preserves_m1`).
      4. Mechanical proof-reuse chain theorem (`chain_preserves_domain`) assembled directly
         from constituent proofs with zero proof search (`exact preserves_m1 ... (preserves_m0 ...)`).
    """
    tfm_row_theorems: List[str] = []
    for rname, entries in comp.tfm.rows.items():
        safe = re.sub(r"\W+", "_", rname)
        vals = [int(entries.get(s, Fraction(0)) * 100) for s in comp.tfm.sectors]
        sum_expr = " + ".join(f"({v} : Int)" for v in vals)
        tfm_row_theorems.append(f"theorem sfc_row_{safe} : {sum_expr} = 0 := by decide")

    tfm_col_theorems: List[str] = []
    for s in comp.tfm.sectors:
        safe = re.sub(r"\W+", "_", s)
        vals = [int(entries.get(s, Fraction(0)) * 100) for entries in comp.tfm.rows.values()]
        sum_expr = " + ".join(f"({v} : Int)" for v in vals)
        tfm_col_theorems.append(f"theorem sfc_col_{safe} : {sum_expr} = 0 := by decide")

    lines = [
        "/-!",
        f"  Auto-generated Formal Economics Compositional Certificate ({comp.name})",
        f"  Composition SHA-256: {comp.digest()}",
        "  Toolchain target: Lean 4.36.0 (ZERO external / Mathlib dependencies)",
        "  Epistemic scope: T1–T3 mathematical/accounting/domain consistency ONLY.",
        "-/",
        "namespace FormalEconomics.CompositionalPoC",
        "",
        "/-- Parameter-indexed admissible family (Mathlib-free analogue of FormalGen.StaticFamily). -/",
        "structure EconMor {P : Type} (A B : P → Type) where",
        "  run : ∀ p, A p → B p",
        "",
        "def EconMor.id {P : Type} (A : P → Type) : EconMor A A :=",
        "  ⟨fun _ x => x⟩",
        "",
        "def EconMor.comp {P : Type} {A B C : P → Type}",
        "    (f : EconMor A B) (g : EconMor B C) : EconMor A C :=",
        "  ⟨fun p x => g.run p (f.run p x)⟩",
        "",
        "theorem econ_id_comp {P : Type} {A B : P → Type} (f : EconMor A B) :",
        "    EconMor.comp (EconMor.id A) f = f := rfl",
        "",
        "theorem econ_comp_id {P : Type} {A B : P → Type} (f : EconMor A B) :",
        "    EconMor.comp f (EconMor.id B) = f := rfl",
        "",
        "theorem econ_assoc {P : Type} {A B C D : P → Type}",
        "    (f : EconMor A B) (g : EconMor B C) (h : EconMor C D) :",
        "    EconMor.comp (EconMor.comp f g) h = EconMor.comp f (EconMor.comp g h) := rfl",
        "",
        "/-- Exact Quadruple-Entry Stock-Flow Consistency (scaled x100 exact integers). -/",
        *tfm_row_theorems,
        *tfm_col_theorems,
        "",
        "/-- Domain-preservation proof reuse across a 2-mechanism economic chain. -/",
        "structure EconParams where",
        "  mpc_bp : Nat        -- marginal propensity to spend (basis points, 1..10000)",
        "  kappa_bp : Nat      -- price-response slope (basis points, > 0)",
        "  valid : 0 < mpc_bp ∧ mpc_bp ≤ 10000 ∧ 0 < kappa_bp",
        "",
        "structure FiscalInput where",
        "  net_spending_bp : Nat",
        "  valid : 0 < net_spending_bp",
        "",
        "structure DemandState where",
        "  demand_gap_bp : Nat",
        "  valid : 0 < demand_gap_bp",
        "",
        "structure InflationOutput where",
        "  inflation_bp : Nat",
        "  valid : 0 < inflation_bp",
        "",
        "def map_fiscal_to_demand (p : EconParams) (x : FiscalInput) : DemandState :=",
        "  ⟨p.mpc_bp * x.net_spending_bp, Nat.mul_pos p.valid.1 x.valid⟩",
        "",
        "def map_demand_to_inflation (p : EconParams) (y : DemandState) : InflationOutput :=",
        "  ⟨p.kappa_bp * y.demand_gap_bp, Nat.mul_pos p.valid.2.2 y.valid⟩",
        "",
        "theorem preserves_m0 (p : EconParams) (x : FiscalInput) :",
        "    0 < (map_fiscal_to_demand p x).demand_gap_bp :=",
        "  (map_fiscal_to_demand p x).valid",
        "",
        "theorem preserves_m1 (p : EconParams) (y : DemandState) :",
        "    0 < (map_demand_to_inflation p y).inflation_bp :=",
        "  (map_demand_to_inflation p y).valid",
        "",
        "/-- Mechanical proof reuse: zero additional proof search needed for the chain. -/",
        "theorem chain_preserves_domain (p : EconParams) (x : FiscalInput) :",
        "    0 < (map_demand_to_inflation p (map_fiscal_to_demand p x)).inflation_bp :=",
        "  preserves_m1 p (map_fiscal_to_demand p x)",
        "",
        "end FormalEconomics.CompositionalPoC",
        "",
    ]
    return "\n".join(lines)


# =============================================================================
# 6. Build Worked Economic Library, Mutations & Live M7 BOED Integration
# =============================================================================
def build_baseline_and_mutations() -> Dict[str, Any]:
    """Construct baseline inflation composition + Addition, Substitution, and Crossover."""
    # Typed ports
    p_fiscal_out = EconPort("fiscal_transfer", "gov_net_transfer", "B_USD/quarter", "flow", "nominal", "quarterly", "consolidated_gov_cb")
    p_demand_in = EconPort("fiscal_transfer", "gov_net_transfer", "B_USD/quarter", "flow", "nominal", "quarterly", "aggregate")
    p_gap_out = EconPort("demand_gap", "real_output_gap", "1/quarter", "rate", "real", "quarterly", "aggregate")
    p_gap_in = EconPort("demand_gap", "real_output_gap", "1/quarter", "rate", "real", "quarterly", "aggregate")
    p_inf_out = EconPort("inflation", "headline_cpi_inflation", "1/quarter", "rate", "index", "quarterly", "aggregate")

    m_fiscal = EconMechanism(
        name="M_FISCAL_DEMAND",
        kind="mechanism",
        tier="T6",
        regime="sovereign_fiat_us",
        inputs={"gov_spending": p_fiscal_out},
        outputs={"demand_gap": p_gap_out},
        params={"mpc": (Fraction(6, 10), "1")},
        equations={"demand_gap": "mpc * gov_spending"},
        domain_conditions=["demand_gap >= -5", "demand_gap <= 15"],
        source_quote_id="MMT-12",
    )
    m_phillips = EconMechanism(
        name="M_DEMAND_SLACK_PHILLIPS",
        kind="mechanism",
        tier="T6",
        regime="sovereign_fiat_us",
        inputs={"demand_gap": p_gap_in},
        outputs={"inflation": p_inf_out},
        params={"kappa": (Fraction(4, 10), "1")},
        equations={"inflation": "kappa * demand_gap"},
        domain_conditions=["demand_gap >= -10", "demand_gap <= 20", "inflation >= -5", "inflation <= 25"],
        source_quote_id="NK-01",
    )

    # Quadruple-entry TFM for baseline (Government, Private Non-Bank)
    tfm_base = TransactionFlowMatrix(
        sectors=("government", "private_nonbank"),
        rows={
            "net_fiscal_transfer": {"government": Fraction(-100), "private_nonbank": Fraction(100)},
            "change_in_net_financial_assets": {"government": Fraction(100), "private_nonbank": Fraction(-100)},
        },
    )

    parent = EconComposition(
        name="M0_baseline_demand_inflation",
        mechanisms=[m_fiscal, m_phillips],
        wires=[("M_FISCAL_DEMAND", "demand_gap", "M_DEMAND_SLACK_PHILLIPS", "demand_gap")],
        tfm=tfm_base,
        regime="sovereign_fiat_us",
    )

    # --- Mutation 1: ADDITION (Add Minsky Private-Debt Service Drag Branch) ---
    p_debt_drag = EconPort("debt_drag", "private_debt_service_drag", "1/quarter", "rate", "real", "quarterly", "aggregate")
    p_adj_gap = EconPort("net_demand_gap", "real_output_gap", "1/quarter", "rate", "real", "quarterly", "aggregate")
    m_minsky_drag = EconMechanism(
        name="M_MINSKY_DEBT_DRAG",
        kind="mechanism",
        tier="T6",
        regime="sovereign_fiat_us",
        inputs={"demand_gap": p_gap_in},
        outputs={"debt_drag": p_debt_drag},
        params={"gamma_debt": (Fraction(2, 10), "1")},
        equations={"debt_drag": "gamma_debt * demand_gap"},
        domain_conditions=["demand_gap >= -10", "demand_gap <= 20", "debt_drag >= -5", "debt_drag <= 10"],
        source_quote_id="MINSKY-01",
    )
    m_assembly = EconMechanism(
        name="M_DEMAND_ASSEMBLY",
        kind="identity",
        tier="T1",
        regime="universal",
        inputs={"demand_gap": p_gap_in, "debt_drag": p_debt_drag},
        outputs={"net_demand_gap": p_adj_gap},
        params={},
        equations={"net_demand_gap": "demand_gap - debt_drag"},
        domain_conditions=["demand_gap >= -10", "demand_gap <= 20", "debt_drag >= -5", "debt_drag <= 10"],
        source_quote_id="SFC-ID-02",
    )
    tfm_add = TransactionFlowMatrix(
        sectors=("government", "private_nonbank", "commercial_banks"),
        rows={
            "net_fiscal_transfer": {"government": Fraction(-100), "private_nonbank": Fraction(100), "commercial_banks": Fraction(0)},
            "bank_loan_interest": {"government": Fraction(0), "private_nonbank": Fraction(-20), "commercial_banks": Fraction(20)},
            "change_in_net_financial_assets": {"government": Fraction(100), "private_nonbank": Fraction(-80), "commercial_banks": Fraction(-20)},
        },
    )
    child_add, rec_add = mutate_addition(
        parent,
        new_branch=m_minsky_drag,
        assembly=m_assembly,
        new_wires=[
            ("M_FISCAL_DEMAND", "demand_gap", "M_MINSKY_DEBT_DRAG", "demand_gap"),
            ("M_FISCAL_DEMAND", "demand_gap", "M_DEMAND_ASSEMBLY", "demand_gap"),
            ("M_MINSKY_DEBT_DRAG", "debt_drag", "M_DEMAND_ASSEMBLY", "debt_drag"),
        ],
        updated_tfm=tfm_add,
        child_name="M1_add_minsky_debt_feedback",
    )

    # --- Mutation 2: SUBSTITUTION (Replace Phillips with Wage-Price Conflict Pricing) ---
    m_conflict = EconMechanism(
        name="M_WAGE_PRICE_CONFLICT",
        kind="mechanism",
        tier="T6",
        regime="sovereign_fiat_us",
        inputs={"demand_gap": p_gap_in},
        outputs={"inflation": p_inf_out},
        params={
            "theta_w": (Fraction(3, 10), "1"),
            "theta_f": (Fraction(3, 10), "1"),
            "target_gap": (Fraction(2, 100), "1"),
        },
        equations={"inflation": "theta_w * demand_gap + theta_f * target_gap"},
        domain_conditions=["demand_gap >= -10", "demand_gap <= 20", "inflation >= -5", "inflation <= 30"],
        source_quote_id="MMT-04",
    )
    child_sub, rec_sub = mutate_substitution(
        parent,
        replaced_name="M_DEMAND_SLACK_PHILLIPS",
        replacement=m_conflict,
        declared_changes={
            "replaced_mechanism": ["M_DEMAND_SLACK_PHILLIPS"],
            "new_mechanism": ["M_WAGE_PRICE_CONFLICT"],
            "new_params": ["target_gap", "theta_f", "theta_w"],
            "new_conditions": ["inflation <= 30"],
        },
        child_name="M2_sub_wage_price_conflict",
    )

    # --- Mutation 3: CROSSOVER (Transfer Credit-Spread Block via Product-Lift Context) ---
    p_lev = EconPort("leverage_ratio", "private_leverage", "ratio", "ratio", "dimensionless", "quarterly", "aggregate")
    p_spread = EconPort("credit_spread", "credit_spread_rate", "1/quarter", "rate", "nominal", "quarterly", "aggregate")
    donor_spread = EconMechanism(
        name="D_CREDIT_SPREAD_AMPLIFIER",
        kind="mechanism",
        tier="T6",
        regime="sovereign_fiat_us",
        inputs={"leverage_ratio": p_lev},
        outputs={"credit_spread": p_spread},
        params={"phi_spread": (Fraction(25, 100), "1")},
        equations={"credit_spread": "phi_spread * leverage_ratio"},
        domain_conditions=["leverage_ratio >= 0", "leverage_ratio <= 5", "credit_spread >= 0", "credit_spread <= 2"],
        source_quote_id="MINSKY-04",
    )
    donor_comp = EconComposition(
        name="D0_financial_instability_donor",
        mechanisms=[donor_spread],
        wires=[],
        tfm=tfm_base,
        regime="sovereign_fiat_us",
    )
    entry_adapter = EconMechanism(
        name="A_GAP_TO_LEVERAGE",
        kind="mechanism",
        tier="T6",
        regime="sovereign_fiat_us",
        inputs={"demand_gap": p_gap_in},
        outputs={"leverage_ratio": p_lev, "ctx_gap": p_gap_out},
        params={"alpha_lev": (Fraction(1, 10), "1")},
        equations={"leverage_ratio": "1 + alpha_lev * demand_gap", "ctx_gap": "demand_gap"},
        domain_conditions=["demand_gap >= -5", "demand_gap <= 15", "leverage_ratio >= 0", "leverage_ratio <= 5"],
        source_quote_id="ADAPTER-01",
    )
    exit_adapter = EconMechanism(
        name="B_SPREAD_TO_INFLATION",
        kind="mechanism",
        tier="T6",
        regime="sovereign_fiat_us",
        inputs={"credit_spread": p_spread, "ctx_gap": p_gap_in},
        outputs={"inflation": p_inf_out},
        params={"beta_cost": (Fraction(5, 10), "1")},
        equations={"inflation": "beta_cost * credit_spread + 0.3 * ctx_gap"},
        domain_conditions=["credit_spread >= 0", "credit_spread <= 2", "ctx_gap >= -5", "ctx_gap <= 15"],
        source_quote_id="ADAPTER-02",
    )
    child_cross, rec_cross = mutate_crossover(
        recipient=parent,
        donor=donor_comp,
        donor_block_name="D_CREDIT_SPREAD_AMPLIFIER",
        entry_adapter=entry_adapter,
        exit_adapter=exit_adapter,
        context_ports={"ctx_gap": p_gap_out},
        rewired_edges=[
            ("M_FISCAL_DEMAND", "demand_gap", "A_GAP_TO_LEVERAGE", "demand_gap"),
            ("A_GAP_TO_LEVERAGE", "leverage_ratio", "D_CREDIT_SPREAD_AMPLIFIER", "leverage_ratio"),
            ("A_GAP_TO_LEVERAGE", "ctx_gap", "D_CREDIT_SPREAD_AMPLIFIER", "ctx_gap"),
            ("D_CREDIT_SPREAD_AMPLIFIER", "credit_spread", "B_SPREAD_TO_INFLATION", "credit_spread"),
            ("D_CREDIT_SPREAD_AMPLIFIER", "ctx_gap", "B_SPREAD_TO_INFLATION", "ctx_gap"),
        ],
        updated_tfm=tfm_add,
        child_name="M3_cross_credit_spread_inflation",
    )

    return {
        "parent": parent,
        "addition": (child_add, rec_add),
        "substitution": (child_sub, rec_sub),
        "crossover": (child_cross, rec_cross),
    }


def run_economic_fault_benchmark(parent: EconComposition) -> Dict[str, Any]:
    """Adversarial economic fault-detection suite (adapted from FormalGen mutation_benchmark.py)."""
    cases: Dict[str, EconComposition] = {}

    # 1. Valid baseline
    cases["valid_baseline"] = deepcopy(parent)

    # 2. Fault: Stock-Flow conflation (wiring Debt Stock into Flow port)
    bad_sf = deepcopy(parent)
    bad_sf.mechanisms[0].outputs["demand_gap"] = EconPort(
        "demand_gap", "real_output_gap", "B_USD", "stock", "real", "quarterly", "aggregate"
    )
    cases["fault_stock_flow_conflation"] = bad_sf

    # 3. Fault: Nominal-Real confusion
    bad_nr = deepcopy(parent)
    bad_nr.mechanisms[0].outputs["demand_gap"] = EconPort(
        "demand_gap", "real_output_gap", "1/quarter", "rate", "nominal", "quarterly", "aggregate"
    )
    cases["fault_nominal_real_mismatch"] = bad_nr

    # 4. Fault: Frequency mismatch (annual wired into quarterly)
    bad_freq = deepcopy(parent)
    bad_freq.mechanisms[0].outputs["demand_gap"] = EconPort(
        "demand_gap", "real_output_gap", "1/year", "rate", "real", "annual", "aggregate"
    )
    cases["fault_frequency_mismatch"] = bad_freq

    # 5. Fault: Currency-user boundary applied to currency-issuer
    bad_reg = deepcopy(parent)
    bad_reg.mechanisms[0].regime = "currency_user_state"
    cases["fault_currency_boundary"] = bad_reg

    # 6. Fault: Z3 disjoint domain bounds (donor outputs [25, 30] while recipient requires <= 20)
    bad_z3 = deepcopy(parent)
    bad_z3.mechanisms[0].domain_conditions = ["demand_gap >= 25", "demand_gap <= 30"]
    cases["fault_z3_disjoint_domain"] = bad_z3

    # 7. Fault: Quadruple-entry Stock-Flow imbalance (money created out of thin air without counterpart)
    bad_sfc = deepcopy(parent)
    bad_sfc.tfm = TransactionFlowMatrix(
        sectors=("government", "private_nonbank"),
        rows={
            "net_fiscal_transfer": {"government": Fraction(-100), "private_nonbank": Fraction(120)},
            "change_in_net_financial_assets": {"government": Fraction(100), "private_nonbank": Fraction(-100)},
        },
    )
    cases["fault_sfc_imbalance"] = bad_sfc

    outcomes = {name: comp.verify_composition() for name, comp in cases.items()}
    fault_names = [k for k in cases if k.startswith("fault_")]
    caught = sum(not outcomes[k]["passed"] for k in fault_names)
    return {
        "valid_baseline_passed": outcomes["valid_baseline"]["passed"],
        "faults_tested": len(fault_names),
        "faults_caught": caught,
        "detection_rate": caught / len(fault_names),
        "details": {
            k: {
                "passed": v["passed"],
                "port_errors": v["port_errors"],
                "regime_errors": v["regime_errors"],
                "sfc_errors": v["sfc_errors"],
                "z3_feasible": all(r["feasible"] for r in v["z3_joint_checks"]),
            }
            for k, v in outcomes.items()
        },
    }


def run_m7_boed_discrimination_bridge() -> Dict[str, Any]:
    """Compile Parent (Demand-Slack) vs. Mutated Child (Wage-Price Conflict) into M7 BOED!

    Shows how Formal Economics bridges FormalGen's mutation stage directly into
    Milestone 7's Assumption-Aware Experiment Design & T1-T8 Scientific Warrant engine.
    """
    from m7.epistemology import Assumption, AssumptionCategory, KnowledgeTier, Scope
    from m7.experiments.designer import (
        CandidateExperiment,
        ExperimentAssumptionItem,
        ExperimentFeasibility,
        ExperimentKind,
        design_assumption_aware_experiments,
    )
    from m7.experiments.hypotheses import CausalEstimand, EconomicHypothesis, LinearGaussianSCM
    from m7.identification.certificates import CausalGraphSpec

    est = CausalEstimand.from_flexible(
        estimand_id="est_fiscal_to_cpi",
        informal_claim="Effect of fiscal demand shock on quarterly inflation",
        estimand_type="total_causal_effect",
        treatment_node="fiscal_shock",
        outcome_node="inflation",
        intervention_text="+1 sd",
        horizon=(0, 4),
    )

    # Both hypotheses predict the EXACT SAME reduced-form covariance on (fiscal_shock, inflation)!
    # They diverge ONLY when we also observe `wage_share` & `firm_markup`!
    nodes = ["fiscal_shock", "demand_gap", "wage_share", "firm_markup", "inflation"]

    h_parent = EconomicHypothesis(
        hypothesis_id="H_PARENT_DEMAND_SLACK",
        name="M0 Parent: Demand-Slack Phillips Curve",
        phenomenon="Inflation transmission following fiscal expansion",
        causal_estimand=est,
        mechanism="Fiscal shock raises demand gap -> raises inflation; wage share & markups stay flat",
        actors_and_institutions=["Treasury", "Households", "Competitive Firms"],
        graph=CausalGraphSpec(
            name="G_PARENT_DEMAND_SLACK",
            treatment="fiscal_shock",
            outcome="inflation",
            observed_nodes=nodes,
            directed_edges=[("fiscal_shock", "demand_gap"), ("demand_gap", "inflation")],
        ),
        scm=LinearGaussianSCM(
            nodes=nodes,
            edges={
                ("fiscal_shock", "demand_gap"): 0.70,
                ("demand_gap", "inflation"): 0.60,
                ("demand_gap", "wage_share"): 0.0,
                ("wage_share", "firm_markup"): 0.0,
                ("firm_markup", "inflation"): 0.0,
            },
            noise_sd={"fiscal_shock": 1.0, "demand_gap": 0.6, "wage_share": 0.5, "firm_markup": 0.5, "inflation": 0.5},
            edge_prior_sd={("demand_gap", "inflation"): 0.05},
        ),
        observable_variables=["fiscal_shock", "inflation"],
        latent_variables=["potential_output"],
        necessary_assumptions=[
            Assumption(
                assumption_id="A_PHILLIPS_GRAPH",
                statement="Competitive demand-slack pricing channel governs inflation",
                categories=[AssumptionCategory.BEHAVIORAL],
                tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
            )
        ],
    )

    h_mutated = EconomicHypothesis(
        hypothesis_id="H_CHILD_WAGE_PRICE_CONFLICT",
        name="M2 Substituted Child: Wage-Price Conflict Pricing",
        phenomenon="Inflation transmission following fiscal expansion",
        causal_estimand=est,
        mechanism="Fiscal shock raises demand -> triggers wage-share push -> firm markup defense -> inflation",
        actors_and_institutions=["Treasury", "Workers", "Markup-Setting Firms"],
        graph=CausalGraphSpec(
            name="G_CHILD_WAGE_PRICE_CONFLICT",
            treatment="fiscal_shock",
            outcome="inflation",
            observed_nodes=nodes,
            directed_edges=[
                ("fiscal_shock", "demand_gap"),
                ("demand_gap", "wage_share"),
                ("wage_share", "firm_markup"),
                ("firm_markup", "inflation"),
            ],
        ),
        scm=LinearGaussianSCM(
            nodes=nodes,
            edges={
                ("fiscal_shock", "demand_gap"): 0.70,
                ("demand_gap", "wage_share"): 0.80,
                ("wage_share", "firm_markup"): -0.75,
                ("firm_markup", "inflation"): -1.00,
                ("demand_gap", "inflation"): 0.0,
            },
            noise_sd={"fiscal_shock": 1.0, "demand_gap": 0.6, "wage_share": 0.35, "firm_markup": 0.35, "inflation": 0.242},
            edge_prior_sd={("firm_markup", "inflation"): 0.05},
        ),
        observable_variables=["fiscal_shock", "inflation"],
        latent_variables=["worker_target_share", "firm_target_margin"],
        necessary_assumptions=[
            Assumption(
                assumption_id="A_CONFLICT_GRAPH",
                statement="Distributional conflict between worker wage targets and firm markup targets governs inflation",
                categories=[AssumptionCategory.BEHAVIORAL],
                tier=KnowledgeTier.T6_BEHAVIORAL_ASSUMPTION,
            )
        ],
    )

    # Candidate evidence sources evaluated by M7's Assumption-Aware BOED
    candidates = [
        CandidateExperiment(
            experiment_id="EXP_MORE_AGGREGATE_MACRO",
            name="Collect more aggregate (Fiscal, CPI) quarters",
            kind=ExperimentKind.MORE_OBSERVATIONAL_DATA,
            description="Only observes fiscal_shock and inflation — both models produce nearly identical aggregate link.",
            observed_variables_after=["fiscal_shock", "inflation"],
            sample_size_n=120,
            feasibility=ExperimentFeasibility.HIGH,
            cost_score=0.20,
        ),
        CandidateExperiment(
            experiment_id="EXP_FRAGILE_FISCAL_IV",
            name="Aggregate Fiscal IV with Fragile Exclusion Restriction",
            kind=ExperimentKind.NATURAL_EXPERIMENT_IV,
            description="High nominal precision, but exclusion may fail due to direct supply/expectation spillovers.",
            observed_variables_after=["fiscal_shock", "demand_gap", "inflation"],
            sample_size_n=100,
            feasibility=ExperimentFeasibility.MEDIUM,
            cost_score=0.55,
            assumption_items=[
                ExperimentAssumptionItem(
                    assumption_id="IV_EXCLUSION_FRAGILE",
                    description="Fiscal shock affects inflation only through the modeled channel",
                    category="IDENTIFICATION",
                    prior_prob_holds=0.45,
                    failure_mode="direct_expectation_or_supply_confounding",
                    violation_edge_sd={("fiscal_shock", "inflation"): 0.60},
                )
            ],
        ),
        CandidateExperiment(
            experiment_id="EXP_WAGE_MARKUP_PANEL",
            name="Sectoral Wage-Share & Firm-Markup Panel Measurement",
            kind=ExperimentKind.ADDITIONAL_OBSERVABLE,
            description="Adds joint quarterly measurements of labor wage share and corporate markups alongside demand gap & CPI.",
            observed_variables_after=["fiscal_shock", "demand_gap", "wage_share", "firm_markup", "inflation"],
            sample_size_n=100,
            feasibility=ExperimentFeasibility.HIGH,
            cost_score=0.35,
            assumption_items=[
                ExperimentAssumptionItem(
                    assumption_id="PANEL_MEASUREMENT_VALID",
                    description="Sectoral markup and wage-share indices accurately measure distributional margins",
                    category="MEASUREMENT",
                    prior_prob_holds=0.90,
                    failure_mode="accounting_measurement_noise",
                    violation_distortion_sd=0.20,
                )
            ],
        ),
    ]

    design_report = design_assumption_aware_experiments(
        hypotheses=[h_parent, h_mutated],
        current_observed_vars=["fiscal_shock", "inflation"],
        candidate_experiments=candidates,
        n_mc_outer=32,
        n_param_inner=24,
        seed=2026,
        is_hypothetical_parameterization=True,
        scope=Scope(
            population_or_economy="Synthetic M9 PoC comparison: Parent Demand-Slack vs. Substituted Wage-Price Conflict",
            time_period="Hypothetical pre-empirical design calculation",
            institutional_regime="sovereign_fiat_us",
            data_provenance="hypothetical_parameterization",
            is_hypothetical_only=True,
            limitations=(
                "Hypothetical parameterization only; does not constitute empirical confirmation of either school.",
                "Demonstrates closed-loop FormalGen-mutation -> M7-BOED integration.",
            ),
        ),
    )

    verdict = design_report["verdict"]
    ranked = [
        {
            "experiment_id": r["experiment"]["experiment_id"],
            "nominal_eig_bits": r["nominal_eig_bits"],
            "assumption_robust_eig_bits": r["assumption_robust_eig_bits"],
            "confident_wrong_error_risk": r["confident_wrong_error_risk"],
            "utility": r["assumption_robust_utility"],
        }
        for r in design_report["evaluated_experiments"]
    ]
    return {
        "top_recommended_experiment": design_report["recommended_experiment_id"],
        "recommendation_status": design_report["recommendation_status"],
        "verdict_status": verdict["verdict_status"],
        "verdict_effective_tier": verdict["effective_tier"],
        "verdict_warrant_digest": verdict["warrant_digest"],
        "warrant_dependency_warning": (
            "UNREVISED_M7_WARRANT_DEPENDENCY: Emitted via frozen M7 (commit 56ef107), "
            "which received REVISE in Claude's independent review (713ec72, Failure F1). "
            "Not independently trustworthy until re-integrated with validated Milestone 7.1."
        ),
        "ranked_experiments": ranked,
    }


def main() -> None:
    out_dir = Path(__file__).resolve().parent / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    models = build_baseline_and_mutations()
    verifications = {
        "parent": models["parent"].verify_composition(),
        "addition": models["addition"][0].verify_composition(),
        "substitution": models["substitution"][0].verify_composition(),
        "crossover": models["crossover"][0].verify_composition(),
    }
    assert all(v["passed"] for v in verifications.values()), f"Unexpected failure: {verifications}"

    fault_bench = run_economic_fault_benchmark(models["parent"])
    assert fault_bench["valid_baseline_passed"] and fault_bench["detection_rate"] == 1.0

    lean_cert = emit_econ_lean436_certificate(models["parent"])
    cert_path = out_dir / "poc_certificate.lean"
    cert_path.write_text(lean_cert, encoding="utf-8")

    boed_result = run_m7_boed_discrimination_bridge()

    summary = {
        "verifications": {
            k: {
                "passed": v["passed"],
                "weakest_premise_tier": v["weakest_premise_tier"],
                "sfc_ok": v["sfc_ok"],
                "z3_all_feasible": all(r["feasible"] for r in v["z3_joint_checks"]),
                "sha256": v["composition_sha256"],
            }
            for k, v in verifications.items()
        },
        "mutation_receipts": {
            "addition": models["addition"][1],
            "substitution": models["substitution"][1],
            "crossover": models["crossover"][1],
        },
        "fault_benchmark": fault_bench,
        "lean_certificate": {
            "path": str(cert_path),
            "lines": len(lean_cert.splitlines()),
            "theorems": lean_cert.count("\ntheorem "),
            "sha256": canonical_digest(lean_cert),
        },
        "m7_boed_bridge": boed_result,
    }
    (out_dir / "poc_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
