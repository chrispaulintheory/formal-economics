"""
schema/ledger_v0_1.py

Layer 3 — Deterministic double-entry Transaction Flow Matrix (TFM) checker.

Stdlib-only. Every transaction (column) sums to zero; every account (row) sums
to zero under ``closed_world``. Under ``open_economy`` an explicit external /
"Rest of World" account carries cross-border flows and rows balance only when
that account is included.

Unit consistency: all entries within a transaction must reference accounts
sharing the same ``Unit``, and that unit must be ``UnitKind.NOMINAL``. ``REAL``
units (hours, kWh, goods) cannot be summed into a nominal cash-flow balance.

Produces a verified :class:`AccountingDerivationArtifact` with a deterministic
content hash.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Dict, Tuple

from schema.epistemology_v0_1 import (
    AccountingDerivationArtifact,
    ExecutionProvenance,
    SystemBoundary,
    TrustOrigin,
    UNIT_KIND,
    Unit,
    UnitKind,
)

def _ledger_canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def _ledger_sha256(obj) -> str:
    return hashlib.sha256(_ledger_canonical(obj).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Ledger model
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Account:
    """A ledger account with a fixed nominal unit."""

    account_id: str
    name: str
    sector: str
    unit: Unit
    unit_kind: UnitKind

    def __post_init__(self) -> None:
        if not self.account_id or not self.account_id.strip():
            raise ValueError("Account.account_id must be non-empty")
        expected_kind = UNIT_KIND.get(self.unit)
        if expected_kind is not None and self.unit_kind is not expected_kind:
            raise ValueError(
                f"Account {self.account_id}: unit_kind {self.unit_kind} does not "
                f"match unit {self.unit} kind {expected_kind}"
            )


@dataclass(frozen=True)
class TransactionEntry:
    """A single signed posting: positive = source/receipt, negative = use/payment."""

    account_id: str
    amount: float

    def __post_init__(self) -> None:
        if not self.account_id or not self.account_id.strip():
            raise ValueError("TransactionEntry.account_id must be non-empty")


@dataclass(frozen=True)
class Transaction:
    """A double-entry transaction postings container.

    The per-transaction zero-sum (column balance) and unit consistency are
    enforced by :func:`check_tfm` so that unbalanced / mixed-unit matrices can
    be constructed and reported rather than rejected at construction time.
    """

    tx_id: str
    description: str
    entries: Tuple[TransactionEntry, ...]

    def __post_init__(self) -> None:
        if not self.tx_id or not self.tx_id.strip():
            raise ValueError("Transaction.tx_id must be non-empty")
        if not self.entries:
            raise ValueError(f"Transaction {self.tx_id}: entries must be non-empty")


@dataclass(frozen=True)
class TransactionFlowMatrix:
    """A set of accounts and transactions forming a TFM."""

    accounts: Tuple[Account, ...]
    transactions: Tuple[Transaction, ...]

    def __post_init__(self) -> None:
        if not self.accounts:
            raise ValueError("TransactionFlowMatrix.accounts must be non-empty")
        if not self.transactions:
            raise ValueError("TransactionFlowMatrix.transactions must be non-empty")
        ids = [a.account_id for a in self.accounts]
        if len(set(ids)) != len(ids):
            raise ValueError("TransactionFlowMatrix: duplicate account_id")
# ---------------------------------------------------------------------------
# Unit consistency (refinement 1)
# ---------------------------------------------------------------------------

def _account_by_id(tfm: TransactionFlowMatrix) -> Dict[str, Account]:
    return {a.account_id: a for a in tfm.accounts}


def _validate_unit_consistency(tfm: TransactionFlowMatrix) -> Tuple[bool, str]:
    """All entries within a transaction share one NOMINAL unit.

    REAL units cannot be summed into a nominal cash-flow balance.
    """
    accounts = _account_by_id(tfm)
    for tx in tfm.transactions:
        units = set()
        for entry in tx.entries:
            acct = accounts.get(entry.account_id)
            if acct is None:
                return False, (
                    f"Transaction {tx.tx_id}: unknown account {entry.account_id}"
                )
            units.add(acct.unit)
        if len(units) != 1:
            return False, (
                f"Transaction {tx.tx_id}: mixed units "
                f"{sorted(u.value for u in units)}; entries must share a single unit"
            )
        unit = next(iter(units))
        if UNIT_KIND.get(unit) is not UnitKind.NOMINAL:
            return False, (
                f"Transaction {tx.tx_id}: unit {unit.value} is not NOMINAL; "
                "REAL units cannot be summed into a nominal cash-flow balance"
            )
    return True, "unit consistency ok"


# ---------------------------------------------------------------------------
# Matrix assembly
# ---------------------------------------------------------------------------

def _matrix(tfm: TransactionFlowMatrix) -> Tuple[Tuple[str, ...], Tuple[Tuple[float, ...], ...]]:
    """Return (account_ids, matrix) where matrix[row][col] is the posting."""
    account_ids = tuple(a.account_id for a in tfm.accounts)
    idx = {aid: i for i, aid in enumerate(account_ids)}
    n_rows = len(account_ids)
    n_cols = len(tfm.transactions)
    matrix = [[0.0] * n_cols for _ in range(n_rows)]
    for c, tx in enumerate(tfm.transactions):
        for entry in tx.entries:
            matrix[idx[entry.account_id]][c] += entry.amount
    return account_ids, tuple(tuple(row) for row in matrix)

# ---------------------------------------------------------------------------
# TFM check
# ---------------------------------------------------------------------------

def _failed_artifact(message: str) -> AccountingDerivationArtifact:
    derivation_hash = _ledger_sha256({"balanced": False, "reason": message})
    return AccountingDerivationArtifact(
        entries=(f"TFM check failed: {message}",),
        balances_check=False,
        derivation_hash=derivation_hash,
        provenance=ExecutionProvenance(
            origin=TrustOrigin.ENGINE_COMPUTED,
            procedure_name="schema.ledger_v0_1.check_tfm",
            content_hash=derivation_hash,
            issued_at_utc="2026-12-12T00:00:00Z",
        ),
    )


def check_tfm(
    tfm: TransactionFlowMatrix,
    boundary: SystemBoundary,
    *,
    external_account_id: str = "external",
) -> AccountingDerivationArtifact:
    """Check the TFM for double-entry balance.

    Parameters
    ----------
    tfm:
        The transaction flow matrix to verify.
    boundary:
        ``closed_world`` requires every account row to net to zero.
        ``open_economy`` requires an external account; rows balance only when
        that account's cross-border flows are included.
    external_account_id:
        Account id treated as the "Rest of World" external account under
        ``open_economy``.

    Returns
    -------
    AccountingDerivationArtifact
        Engine-computed artifact with a deterministic content hash.
    """
    unit_ok, unit_msg = _validate_unit_consistency(tfm)
    if not unit_ok:
        return _failed_artifact(unit_msg)

    account_ids, matrix = _matrix(tfm)
    n_rows = len(account_ids)
    n_cols = len(matrix[0]) if n_rows else 0

    col_balances = tuple(
        sum(matrix[r][c] for r in range(n_rows)) for c in range(n_cols)
    )
    columns_balanced = all(abs(b) < 1e-9 for b in col_balances)

    row_balances = tuple(
        sum(matrix[r][c] for c in range(n_cols)) for r in range(n_rows)
    )

    external_idx = None
    if external_account_id in account_ids:
        external_idx = account_ids.index(external_account_id)

    if boundary == SystemBoundary.CLOSED_WORLD:
        rows_balanced = all(abs(b) < 1e-9 for b in row_balances)
        ok = columns_balanced and rows_balanced
        detail = (
            f"closed_world: {n_rows} accounts x {n_cols} transactions; "
            f"columns balanced={columns_balanced}, rows balanced={rows_balanced}"
        )
    else:
        if external_idx is None:
            return _failed_artifact(
                "open_economy requires an external account "
                f"({external_account_id}) to carry cross-border flows"
            )
        rows_balanced = all(abs(b) < 1e-9 for b in row_balances)
        ok = columns_balanced and rows_balanced
        detail = (
            f"open_economy: {n_rows} accounts x {n_cols} transactions; "
            f"external={external_account_id}; columns balanced={columns_balanced}, "
            f"rows balanced (incl. external)={rows_balanced}"
        )

    entries = _build_entries(
        tfm, account_ids, matrix, col_balances, row_balances, detail
    )
    derivation_hash = _ledger_sha256(
        {
            "boundary": boundary.value,
            "accounts": account_ids,
            "matrix": matrix,
            "col_balances": col_balances,
            "row_balances": row_balances,
            "balanced": ok,
        }
    )

    return AccountingDerivationArtifact(
        entries=entries,
        balances_check=ok,
        derivation_hash=derivation_hash,
        provenance=ExecutionProvenance(
            origin=TrustOrigin.ENGINE_COMPUTED,
            procedure_name="schema.ledger_v0_1.check_tfm",
            content_hash=derivation_hash,
            issued_at_utc="2026-12-12T00:00:00Z",
        ),
    )

def _build_entries(
    tfm: TransactionFlowMatrix,
    account_ids: Tuple[str, ...],
    matrix: Tuple[Tuple[float, ...], ...],
    col_balances: Tuple[float, ...],
    row_balances: Tuple[float, ...],
    detail: str,
) -> Tuple[str, ...]:
    lines = [detail]
    name_by_id = {a.account_id: a.name for a in tfm.accounts}
    for r, aid in enumerate(account_ids):
        postings = [
            f"{tfm.transactions[c].tx_id}={matrix[r][c]:+g}"
            for c in range(len(matrix[r]))
            if abs(matrix[r][c]) > 1e-12
        ]
        lines.append(
            f"  {name_by_id[aid]} ({aid}): net {row_balances[r]:+g} :: "
            + ", ".join(postings)
        )
    for c, tx in enumerate(tfm.transactions):
        lines.append(
            f"  tx {tx.tx_id} ({tx.description}): column sum {col_balances[c]:+g}"
        )
    return tuple(lines)

