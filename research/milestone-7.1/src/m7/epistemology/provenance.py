"""Evidence Provenance, Execution Attestation & Revocable Verdict Register (Milestone 7.1 — Repair A).

Establishes an explicit trust boundary between:
  - CALLER_ASSERTED: manually typed dataclass fields from an external caller
  - EXTERNALLY_IMPORTED_UNVERIFIED: imported JSON/data whose execution provenance cannot be verified
  - ENGINE_COMPUTED: evidence, certificates, estimates, derivations, and audits directly produced
    by a sanctioned M7.1 computational procedure and bound via SHA-256 + HMAC-SHA256 attestation.

Epistemic Boundary Notice:
  Cryptographic digests and HMACs establish *content integrity* and *procedure binding*
  (that a computational record was produced by a specific version of an M7.1 procedure on a
  specific dataset/graph and has not been altered since issuance). They do NOT establish that
  the supplied causal graph, institutional premises, or statistical assumptions are true in reality.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


class TrustOrigin(str, Enum):
    """Explicit trust classification for every warrant component."""
    ENGINE_COMPUTED = "ENGINE_COMPUTED"
    EXTERNALLY_IMPORTED_UNVERIFIED = "EXTERNALLY_IMPORTED_UNVERIFIED"
    CALLER_ASSERTED = "CALLER_ASSERTED"


# Internal engine token required to mint ENGINE_COMPUTED provenance records via public helpers.
_ENGINE_PROVENANCE_TOKEN = object()

# Deterministic process-stable fallback HMAC key (or external key file via env var for sealed review).
_DEFAULT_ENGINE_HMAC_KEY = b"m7.1-bounded-repair-gate-engine-provenance-hmac-v1"
_CODE_VERSION_DIGEST_CACHE: Optional[str] = None


def _get_engine_hmac_key() -> bytes:
    key_file = os.environ.get("M7_ATTESTATION_KEY_FILE")
    if key_file:
        p = Path(key_file)
        if p.is_file():
            return p.read_bytes().strip()
    key_env = os.environ.get("M7_ATTESTATION_KEY")
    if key_env:
        return key_env.encode("utf-8")
    return _DEFAULT_ENGINE_HMAC_KEY


def _get_reviewer_hmac_key() -> Optional[bytes]:
    """External reviewer key for attesting INDEPENDENT_BLIND_VALIDATION (never defaults to engine key)."""
    key_file = os.environ.get("M7_REVIEWER_ATTESTATION_KEY_FILE")
    if key_file:
        p = Path(key_file)
        if p.is_file():
            return p.read_bytes().strip()
    key_env = os.environ.get("M7_REVIEWER_ATTESTATION_KEY")
    if key_env:
        return key_env.encode("utf-8")
    return None


def canonical_json(obj: Any) -> str:
    """Canonical deterministic JSON serialization for hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def sha256_canonical(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def compute_code_version_digest() -> str:
    """Compute a deterministic SHA-256 digest over all M7.1 Python source files under src/m7/."""
    global _CODE_VERSION_DIGEST_CACHE
    if _CODE_VERSION_DIGEST_CACHE is not None:
        return _CODE_VERSION_DIGEST_CACHE
    m7_pkg_root = Path(__file__).resolve().parents[1]
    h = hashlib.sha256()
    for py_file in sorted(m7_pkg_root.rglob("*.py")):
        rel = py_file.relative_to(m7_pkg_root).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(py_file.read_bytes())
        h.update(b"\0")
    _CODE_VERSION_DIGEST_CACHE = h.hexdigest()[:24]
    return _CODE_VERSION_DIGEST_CACHE


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


@dataclass(frozen=True)
class ExecutionProvenance:
    """Cryptographically bound provenance metadata for a single computational artifact."""
    origin: TrustOrigin = TrustOrigin.CALLER_ASSERTED
    procedure_name: str = "caller_supplied"
    code_version_digest: str = ""
    dataset_fingerprint: Optional[str] = None
    model_or_graph_hash: Optional[str] = None
    estimand_summary: Optional[str] = None
    config_digest: str = ""
    assumptions_digest: Optional[str] = None
    result_digest: str = ""
    issued_at_utc: str = ""
    attestation_mac: str = ""
    note: str = (
        "Content integrity & procedure binding only; does NOT verify that supplied causal graphs "
        "or identifying assumptions hold in reality."
    )

    def __post_init__(self) -> None:
        if not isinstance(self.origin, TrustOrigin):
            object.__setattr__(self, "origin", TrustOrigin(self.origin))

    def _mac_material(self) -> Dict[str, Any]:
        return {
            "origin": self.origin.value,
            "procedure_name": self.procedure_name,
            "code_version_digest": self.code_version_digest,
            "dataset_fingerprint": self.dataset_fingerprint,
            "model_or_graph_hash": self.model_or_graph_hash,
            "estimand_summary": self.estimand_summary,
            "config_digest": self.config_digest,
            "assumptions_digest": self.assumptions_digest,
            "result_digest": self.result_digest,
            "issued_at_utc": self.issued_at_utc,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "origin": self.origin.value,
            "procedure_name": self.procedure_name,
            "code_version_digest": self.code_version_digest,
            "dataset_fingerprint": self.dataset_fingerprint,
            "model_or_graph_hash": self.model_or_graph_hash,
            "estimand_summary": self.estimand_summary,
            "config_digest": self.config_digest,
            "assumptions_digest": self.assumptions_digest,
            "result_digest": self.result_digest,
            "issued_at_utc": self.issued_at_utc,
            "attestation_mac": self.attestation_mac,
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, d: Optional[Dict[str, Any]]) -> "ExecutionProvenance":
        if not d:
            return cls(origin=TrustOrigin.EXTERNALLY_IMPORTED_UNVERIFIED, procedure_name="missing_provenance")
        return cls(
            origin=TrustOrigin(d.get("origin", TrustOrigin.EXTERNALLY_IMPORTED_UNVERIFIED.value)),
            procedure_name=str(d.get("procedure_name", "unknown")),
            code_version_digest=str(d.get("code_version_digest", "")),
            dataset_fingerprint=d.get("dataset_fingerprint"),
            model_or_graph_hash=d.get("model_or_graph_hash"),
            estimand_summary=d.get("estimand_summary"),
            config_digest=str(d.get("config_digest", "")),
            assumptions_digest=d.get("assumptions_digest"),
            result_digest=str(d.get("result_digest", "")),
            issued_at_utc=str(d.get("issued_at_utc", "")),
            attestation_mac=str(d.get("attestation_mac", "")),
            note=str(d.get("note", "")),
        )


def _compute_hmac(material: Dict[str, Any], key: Optional[bytes] = None) -> str:
    k = key if key is not None else _get_engine_hmac_key()
    return hmac.new(k, canonical_json(material).encode("utf-8"), hashlib.sha256).hexdigest()


def stamp_engine_provenance(
    *,
    procedure_name: str,
    result_payload: Dict[str, Any],
    dataset_fingerprint: Optional[str] = None,
    model_or_graph_hash: Optional[str] = None,
    estimand_summary: Optional[str] = None,
    config: Optional[Dict[str, Any]] = None,
    assumptions_payload: Optional[Any] = None,
    _token: Any = None,
) -> ExecutionProvenance:
    """Mint an ENGINE_COMPUTED ExecutionProvenance bound to the exact computational result.

    Requires the internal `_ENGINE_PROVENANCE_TOKEN` so external callers cannot directly mint
    ENGINE_COMPUTED provenance without executing an engine computational procedure.
    """
    if _token is not _ENGINE_PROVENANCE_TOKEN:
        raise PermissionError(
            "Direct minting of ENGINE_COMPUTED provenance is restricted to M7.1 computational procedures."
        )
    # Strip any pre-existing provenance key before hashing the payload itself.
    clean_payload = {k: v for k, v in result_payload.items() if k != "provenance"}
    result_digest = sha256_canonical(clean_payload)
    config_digest = sha256_canonical(config or {})
    assumptions_digest = sha256_canonical(assumptions_payload) if assumptions_payload is not None else None
    code_digest = compute_code_version_digest()
    issued = utc_now_iso()
    prelim = ExecutionProvenance(
        origin=TrustOrigin.ENGINE_COMPUTED,
        procedure_name=procedure_name,
        code_version_digest=code_digest,
        dataset_fingerprint=dataset_fingerprint,
        model_or_graph_hash=model_or_graph_hash,
        estimand_summary=estimand_summary,
        config_digest=config_digest,
        assumptions_digest=assumptions_digest,
        result_digest=result_digest,
        issued_at_utc=issued,
        attestation_mac="",
    )
    mac = _compute_hmac(prelim._mac_material())
    return ExecutionProvenance(
        origin=prelim.origin,
        procedure_name=prelim.procedure_name,
        code_version_digest=prelim.code_version_digest,
        dataset_fingerprint=prelim.dataset_fingerprint,
        model_or_graph_hash=prelim.model_or_graph_hash,
        estimand_summary=prelim.estimand_summary,
        config_digest=prelim.config_digest,
        assumptions_digest=prelim.assumptions_digest,
        result_digest=prelim.result_digest,
        issued_at_utc=prelim.issued_at_utc,
        attestation_mac=mac,
    )


def verify_engine_provenance(
    provenance: Optional[ExecutionProvenance],
    result_payload: Dict[str, Any],
    allowed_procedure_prefixes: Optional[Sequence[str]] = None,
) -> Tuple[bool, str]:
    """Verify that an artifact carries intact ENGINE_COMPUTED provenance matching its exact payload."""
    if provenance is None:
        return False, "Missing ExecutionProvenance (caller-asserted or unverified import)."
    if provenance.origin != TrustOrigin.ENGINE_COMPUTED:
        return False, f"Untrusted provenance origin: {provenance.origin.value} (requires ENGINE_COMPUTED)."
    if not provenance.attestation_mac or not provenance.result_digest:
        return False, "Incomplete ExecutionProvenance: missing attestation_mac or result_digest."
    if allowed_procedure_prefixes:
        if not any(provenance.procedure_name.startswith(pref) for pref in allowed_procedure_prefixes):
            return (
                False,
                f"Procedure '{provenance.procedure_name}' is not authorized for this artifact "
                f"(expected prefix in {list(allowed_procedure_prefixes)}).",
            )
    clean_payload = {k: v for k, v in result_payload.items() if k != "provenance"}
    actual_digest = sha256_canonical(clean_payload)
    if not hmac.compare_digest(actual_digest, provenance.result_digest):
        return (
            False,
            f"Artifact payload modified after engine execution (result_digest mismatch: "
            f"expected={provenance.result_digest[:12]}, actual={actual_digest[:12]}).",
        )
    expected_mac = _compute_hmac(provenance._mac_material())
    if not hmac.compare_digest(expected_mac, provenance.attestation_mac):
        return False, "ExecutionProvenance HMAC verification failed (possible forgery or key mismatch)."
    return True, "OK"


def compute_verdict_digest(
    *,
    verdict_status: str,
    effective_tier: str,
    claim_id: str,
    claim_type: str,
    explanation: str,
    validation_provenance: str,
    warrant_digest: str,
    verdict_id: str,
    issued_at_utc: str,
) -> str:
    """Compute a SHA-256 digest covering the COMPLETE verdict (status, tier, explanation, warrant)."""
    return sha256_canonical({
        "verdict_id": verdict_id,
        "issued_at_utc": issued_at_utc,
        "claim_id": claim_id,
        "claim_type": claim_type,
        "verdict_status": verdict_status,
        "effective_tier": effective_tier,
        "explanation": explanation,
        "validation_provenance": validation_provenance,
        "warrant_digest": warrant_digest,
    })


def compute_verdict_attestation(verdict_digest: str, warrant_digest: str, _token: Any = None) -> str:
    if _token is not _ENGINE_PROVENANCE_TOKEN:
        raise PermissionError("Verdict attestation can only be minted by issue_scientific_verdict().")
    return _compute_hmac({"verdict_digest": verdict_digest, "warrant_digest": warrant_digest})


def verify_verdict_attestation(verdict_digest: str, warrant_digest: str, attestation: Optional[str]) -> bool:
    if not attestation:
        return False
    expected = _compute_hmac({"verdict_digest": verdict_digest, "warrant_digest": warrant_digest})
    return hmac.compare_digest(expected, str(attestation))


def sign_independent_validation_attestation(
    reviewer_id: str,
    population_or_economy: str,
    time_period: str,
    data_provenance: str,
    reviewer_key: Optional[bytes] = None,
) -> str:
    """Sign an external reviewer attestation for INDEPENDENT_BLIND_VALIDATION."""
    key = reviewer_key if reviewer_key is not None else _get_reviewer_hmac_key()
    if key is None:
        raise PermissionError(
            "No external reviewer key configured (set M7_REVIEWER_ATTESTATION_KEY or pass reviewer_key)."
        )
    return _compute_hmac(
        {
            "reviewer_id": reviewer_id,
            "population_or_economy": population_or_economy,
            "time_period": time_period,
            "data_provenance": data_provenance,
            "role": "INDEPENDENT_BLIND_VALIDATION",
        },
        key=key,
    )


def verify_independent_validation_attestation(
    reviewer_id: Optional[str],
    attestation: Optional[str],
    population_or_economy: str,
    time_period: str,
    data_provenance: str,
) -> bool:
    """Verify an external reviewer attestation (fails closed if no external reviewer key is set)."""
    key = _get_reviewer_hmac_key()
    if key is None or not reviewer_id or not attestation:
        return False
    expected = _compute_hmac(
        {
            "reviewer_id": reviewer_id,
            "population_or_economy": population_or_economy,
            "time_period": time_period,
            "data_provenance": data_provenance,
            "role": "INDEPENDENT_BLIND_VALIDATION",
        },
        key=key,
    )
    return hmac.compare_digest(expected, str(attestation))


# ---------------------------------------------------------------------------
# Persistent Append-Only Revocable Verdict Register (Fixes W10 & W20)
# ---------------------------------------------------------------------------

class VerdictRegister:
    """Append-only verdict & evidence ledger supporting non-destructive revocation.

    Once a verdict is registered, subsequent contradicting evidence against any of its
    load-bearing assumptions (or an explicit revocation entry) marks the verdict
    REVOKED_BY_SUBSEQUENT_EVIDENCE without erasing historical records. Re-validating
    a stale serialized verdict against the register fails cleanly.
    """

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path) if path is not None else None
        self._verdicts: Dict[str, Dict[str, Any]] = {}  # keyed by verdict_digest
        self._verdicts_by_id: Dict[str, str] = {}       # verdict_id -> verdict_digest
        self._revocations: Dict[str, List[Dict[str, Any]]] = {}  # verdict_digest -> revocations
        self._assumption_evidence: Dict[str, List[Dict[str, Any]]] = {}  # assumption_id -> records
        if self.path is not None and self.path.exists():
            self._load()

    def _append_record(self, rec: Dict[str, Any]) -> None:
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, sort_keys=True) + "\n")

    def _apply_record(self, rec: Dict[str, Any]) -> None:
        rtype = rec.get("record_type")
        if rtype == "VERDICT_REGISTERED":
            vd = rec["verdict_digest"]
            self._verdicts[vd] = rec
            if rec.get("verdict_id"):
                self._verdicts_by_id[rec["verdict_id"]] = vd
        elif rtype == "VERDICT_REVOKED":
            vd = rec["verdict_digest"]
            self._revocations.setdefault(vd, []).append(rec)
        elif rtype == "ASSUMPTION_EVIDENCE_RECORDED":
            aid = rec["assumption_id"]
            self._assumption_evidence.setdefault(aid, []).append(rec)

    def _load(self) -> None:
        assert self.path is not None
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            self._apply_record(json.loads(line))

    def register_verdict(self, verdict_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Register an issued verdict (accepts ScientificVerdict or serialized dict)."""
        if hasattr(verdict_dict, "to_dict"):
            verdict_dict = verdict_dict.to_dict()  # type: ignore[assignment]
        vd = str(verdict_dict["verdict_digest"])
        vid = str(verdict_dict.get("verdict_id", vd[:16]))
        w = verdict_dict.get("warrant", {})
        assump_ids = sorted(
            str(a["assumption_id"]) for a in w.get("assumptions", []) if isinstance(a, dict) and "assumption_id" in a
        )
        ident = w.get("identification") or {}
        rec = {
            "record_type": "VERDICT_REGISTERED",
            "recorded_at_utc": utc_now_iso(),
            "verdict_id": vid,
            "verdict_digest": vd,
            "warrant_digest": str(verdict_dict.get("warrant_digest", "")),
            "claim_id": str(verdict_dict.get("claim_id", "")),
            "verdict_status": str(verdict_dict.get("verdict_status", "")),
            "assumption_ids": assump_ids,
            "graph_hash": ident.get("graph_hash"),
        }
        self._apply_record(rec)
        self._append_record(rec)
        return rec

    def revoke_verdict(
        self,
        verdict_id_or_digest: str,
        reason: str,
        superseding_evidence_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Non-destructively revoke a registered verdict."""
        vd = self._verdicts_by_id.get(verdict_id_or_digest, verdict_id_or_digest)
        rec = {
            "record_type": "VERDICT_REVOKED",
            "recorded_at_utc": utc_now_iso(),
            "verdict_digest": vd,
            "reason": str(reason),
            "superseding_evidence_id": superseding_evidence_id,
        }
        self._apply_record(rec)
        self._append_record(rec)
        return rec

    def record_contradicting_evidence(
        self,
        assumption_id: str,
        evidence_dict: Dict[str, Any],
        reason: Optional[str] = None,
        graph_hash: Optional[str] = None,
        claim_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Record subsequent contradicting evidence against an assumption and auto-revoke affected verdicts."""
        if hasattr(evidence_dict, "to_dict"):
            evidence_dict = evidence_dict.to_dict()  # type: ignore[assignment]
        ev_id = str(evidence_dict.get("evidence_id", "EV_SUBSEQUENT"))
        ev_rec = {
            "record_type": "ASSUMPTION_EVIDENCE_RECORDED",
            "recorded_at_utc": utc_now_iso(),
            "assumption_id": str(assumption_id),
            "evidence_id": ev_id,
            "passed": evidence_dict.get("passed"),
            "graph_hash": graph_hash,
            "claim_id": claim_id,
            "evidence": evidence_dict,
        }
        self._apply_record(ev_rec)
        self._append_record(ev_rec)

        revoked_verdicts: List[str] = []
        if evidence_dict.get("passed") is False:
            for vd, vrec in list(self._verdicts.items()):
                if assumption_id not in vrec.get("assumption_ids", []):
                    continue
                if graph_hash is not None and vrec.get("graph_hash") not in (None, graph_hash):
                    continue
                if claim_id is not None and vrec.get("claim_id") != claim_id:
                    continue
                rev_reason = reason or (
                    f"Load-bearing assumption '{assumption_id}' contradicted by subsequent evidence '{ev_id}'."
                )
                self.revoke_verdict(vd, reason=rev_reason, superseding_evidence_id=ev_id)
                revoked_verdicts.append(vrec.get("verdict_id", vd))
        return {
            "assumption_id": assumption_id,
            "evidence_id": ev_id,
            "revoked_verdicts": revoked_verdicts,
        }

    def check_verdict(
        self,
        verdict_dict: Dict[str, Any],
        require_registered: bool = False,
    ) -> Tuple[bool, str]:
        """Verify that a verdict is not revoked or superseded by later assumption evidence."""
        vd = str(verdict_dict.get("verdict_digest", ""))
        vid = str(verdict_dict.get("verdict_id", ""))
        resolved_vd = self._verdicts_by_id.get(vid, vd) if vid else vd

        if resolved_vd in self._revocations:
            latest = self._revocations[resolved_vd][-1]
            return (
                False,
                f"Verdict '{vid or resolved_vd[:12]}' was REVOKED at {latest['recorded_at_utc']}: "
                f"{latest['reason']} (superseding_evidence={latest.get('superseding_evidence_id')}).",
            )
        if vd in self._revocations:
            latest = self._revocations[vd][-1]
            return (
                False,
                f"Verdict '{vid or vd[:12]}' was REVOKED at {latest['recorded_at_utc']}: "
                f"{latest['reason']} (superseding_evidence={latest.get('superseding_evidence_id')}).",
            )

        # Also check if any load-bearing assumption in the payload has newer contradicting evidence in the register!
        w = verdict_dict.get("warrant", {})
        v_issued = str(verdict_dict.get("issued_at_utc", ""))
        ident = w.get("identification") or {}
        v_graph = ident.get("graph_hash")
        v_claim = str(verdict_dict.get("claim_id", ""))
        v_status = str(verdict_dict.get("verdict_status", ""))
        positive_statuses = {
            "CAUSAL_EFFECT_SUPPORTED_CONDITIONALLY",
            "PRACTICALLY_NEGLIGIBLE_EFFECT_SUPPORTED_CONDITIONALLY",
            "SPECIFIED_EFFECT_SIZE_CONTRADICTED_CONDITIONALLY",
            "PREDICTIVE_ASSOCIATION_SUPPORTED",
            "INSTITUTIONAL_RULE_RECORDED",
        }
        if v_status in positive_statuses:
            for a in w.get("assumptions", []):
                if not isinstance(a, dict):
                    continue
                aid = str(a.get("assumption_id", ""))
                for ev_rec in self._assumption_evidence.get(aid, []):
                    if ev_rec.get("passed") is not False:
                        continue
                    if ev_rec.get("graph_hash") is not None and ev_rec.get("graph_hash") != v_graph:
                        continue
                    if ev_rec.get("claim_id") is not None and ev_rec.get("claim_id") != v_claim:
                        continue
                    if not v_issued or str(ev_rec.get("recorded_at_utc", "")) >= v_issued:
                        return (
                            False,
                            f"Stale verdict invalidated by subsequent contradicting evidence '{ev_rec['evidence_id']}' "
                            f"against load-bearing assumption '{aid}'.",
                        )

        if require_registered and resolved_vd not in self._verdicts and vd not in self._verdicts:
            return False, f"Verdict '{vid or vd[:12]}' is not present in the trusted VerdictRegister."
        return True, "ACTIVE"
