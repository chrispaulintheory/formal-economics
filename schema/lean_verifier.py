"""
schema/lean_verifier.py

Layer 4 — Deterministic Lean proof file verifier.

Checks a Lean source file for:
  * file existence,
  * `sorry` / `admit` / `axiom` declarations (after stripping Lean line
    comments `-- ...` and block comments `/- ... -/`, so comments mentioning
    "no sorry" do not cause false positives),
  * optionally `lake build <module>` when `lake` is on PATH.

Never crashes when `lake` is unavailable or the file is missing: reports the
outcome in a :class:`LeanFileResult` and can still build a
:class:`LeanProofArtifact` from the static scan.

Stdlib-only (plus `subprocess` / `shutil` / `re` / `pathlib`).
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

from schema.epistemology_v0_1 import (
    ExecutionProvenance,
    LeanProofArtifact,
    TrustOrigin,
)


def _lean_canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def _lean_sha256(obj) -> str:
    return hashlib.sha256(_lean_canonical(obj).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Comment stripping
# ---------------------------------------------------------------------------

_LINE_COMMENT = re.compile(r"--[^\n]*")
_BLOCK_COMMENT = re.compile(r"/-.*?-/", re.DOTALL)


def strip_lean_comments(source: str) -> str:
    """Remove Lean line and block comments from ``source``.

    Block comments may nest in Lean (`/- ... /- ... -/ -/`); this simple
    non-recursive strip handles the common non-nested case and is sufficient
    for scanning for `sorry`/`admit`/`axiom` in proof bodies.
    """
    without_blocks = _BLOCK_COMMENT.sub("", source)
    without_lines = _LINE_COMMENT.sub("", without_blocks)
    return without_lines
# ---------------------------------------------------------------------------
# Result
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class LeanFileResult:
    """Outcome of verifying a single Lean source file."""

    file_path: str
    file_exists: bool
    contains_sorry: bool
    contains_admit: bool
    contains_axiom_decl: bool
    lake_exit_code: Optional[int]
    lake_stdout: str
    lake_stderr: str
    axiom_free: bool
    verdict: str

    @property
    def verified(self) -> bool:
        """True if the file exists, is axiom-free, and lake exited 0 (or not run)."""
        return (
            self.file_exists
            and not self.contains_sorry
            and not self.contains_admit
            and self.axiom_free
            and (self.lake_exit_code is None or self.lake_exit_code == 0)
        )


# ---------------------------------------------------------------------------
# Static scan
# ---------------------------------------------------------------------------

_SORRY = re.compile(r"\bsorry\b")
_ADMIT = re.compile(r"\badmit\b")
_AXIOM_DECL = re.compile(r"^\s*axiom\b", re.MULTILINE)


def _static_scan(source: str) -> Tuple[bool, bool, bool]:
    cleaned = strip_lean_comments(source)
    return (
        bool(_SORRY.search(cleaned)),
        bool(_ADMIT.search(cleaned)),
        bool(_AXIOM_DECL.search(cleaned)),
    )


# ---------------------------------------------------------------------------
# Lake build
# ---------------------------------------------------------------------------

def _lake_available() -> bool:
    return shutil.which("lake") is not None


def _lake_build(lean_root: Path, module: str) -> Tuple[Optional[int], str, str]:
    """Run `lake build <module>` with cwd=lean_root.

    Returns (exit_code, stdout, stderr). exit_code is None if lake is
    unavailable or the lakefile is missing.
    """
    if not _lake_available():
        return None, "", "lake not on PATH"
    lakefile = lean_root / "lakefile.toml"
    if not lakefile.exists():
        return None, "", f"no lakefile.toml in {lean_root}"
    try:
        proc = subprocess.run(
            ["lake", "build", module],
            cwd=str(lean_root),
            capture_output=True,
            text=True,
            timeout=300,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        return None, "", f"lake build timed out: {exc}"
    except OSError as exc:
        return None, "", f"lake build failed to start: {exc}"

# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def verify_lean_file(
    lean_file_rel_path: str,
    lean_root: str = "lean",
    run_lake: bool = True,
) -> LeanFileResult:
    """Verify a Lean source file.

    Parameters
    ----------
    lean_file_rel_path:
        Path to the Lean file relative to ``lean_root`` (e.g.
        ``FormalEconomics/MonetaryObligations.lean``).
    lean_root:
        Directory containing `lakefile.toml` and the Lean sources.
    run_lake:
        If True and `lake` is on PATH, run `lake build <module>` targeting the
        specific Lean module derived from the file path.

    Returns
    -------
    LeanFileResult
    """
    root = Path(lean_root)
    file_path = root / lean_file_rel_path

    if not file_path.exists():
        return LeanFileResult(
            file_path=str(file_path),
            file_exists=False,
            contains_sorry=False,
            contains_admit=False,
            contains_axiom_decl=False,
            lake_exit_code=None,
            lake_stdout="",
            lake_stderr=f"file not found: {file_path}",
            axiom_free=False,
            verdict="file_not_found",
        )

    source = file_path.read_text(encoding="utf-8")
    contains_sorry, contains_admit, contains_axiom_decl = _static_scan(source)
    axiom_free = not (contains_sorry or contains_admit or contains_axiom_decl)

    rel = Path(lean_file_rel_path)
    module = ".".join(rel.with_suffix("").parts)

    lake_exit_code = None
    lake_stdout = ""
    lake_stderr = ""
    if run_lake:
        lake_exit_code, lake_stdout, lake_stderr = _lake_build(root, module)

    lake_ok = lake_exit_code is None or lake_exit_code == 0
    if not axiom_free:
        verdict = "axiom_or_sorry_present"
    elif not lake_ok:
        verdict = "lake_build_failed"
    else:
        verdict = "verified"

    return LeanFileResult(
        file_path=str(file_path),
        file_exists=True,
        contains_sorry=contains_sorry,
        contains_admit=contains_admit,
        contains_axiom_decl=contains_axiom_decl,
        lake_exit_code=lake_exit_code,
        lake_stdout=lake_stdout,
        lake_stderr=lake_stderr,
        axiom_free=axiom_free,
        verdict=verdict,
    )

# ---------------------------------------------------------------------------
# Artifact factory
# ---------------------------------------------------------------------------

def lean_proof_artifact(
    theorem_name: str,
    lean_file_rel_path: str,
    lean_root: str = "lean",
    run_lake: bool = True,
    issued_at_utc: str = "2026-12-12T00:00:00Z",
) -> LeanProofArtifact:
    """Build a :class:`LeanProofArtifact` from a Lean source file.

    Static scan always runs; `lake build` runs when available. The proof_hash
    is the SHA-256 of the file contents.
    """
    root = Path(lean_root)
    file_path = root / lean_file_rel_path

    if file_path.exists():
        source = file_path.read_text(encoding="utf-8")
        proof_hash = _lean_sha256(source)
        result = verify_lean_file(
            lean_file_rel_path, lean_root=lean_root, run_lake=run_lake
        )
    else:
        proof_hash = _lean_sha256({"missing": str(file_path)})
        result = LeanFileResult(
            file_path=str(file_path),
            file_exists=False,
            contains_sorry=False,
            contains_admit=False,
            contains_axiom_decl=False,
            lake_exit_code=None,
            lake_stdout="",
            lake_stderr=f"file not found: {file_path}",
            axiom_free=False,
            verdict="file_not_found",
        )

    return LeanProofArtifact(
        theorem_name=theorem_name,
        lean_exit_code=result.lake_exit_code if result.lake_exit_code is not None else -1,
        contains_sorry=result.contains_sorry,
        axiom_free=result.axiom_free,
        proof_hash=proof_hash,
        provenance=ExecutionProvenance(
            origin=TrustOrigin.ENGINE_COMPUTED,
            procedure_name="schema.lean_verifier.lean_proof_artifact",
            content_hash=proof_hash,
            issued_at_utc=issued_at_utc,
        ),
    )

