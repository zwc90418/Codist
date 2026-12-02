"""AC-211 snapshot manifest and assertion baseline digest (delegates tree identity to waiver_snapshot)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from . import waiver_snapshot
from .canonical import canonical_bytes, sha256_hex

SCHEMA = "codist/waiver-manifest@2"
DEFAULT_WORKSPACE = waiver_snapshot.DEFAULT_WORKSPACE
CACHE_DIRS = waiver_snapshot.EXCLUDED_DIRS
normalize_rel = waiver_snapshot.normalize_rel


def input_manifest(
    files: Mapping[str, str],
    *,
    workspace: Iterable[str] = (),
    source_map: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    norm_ws = list(waiver_snapshot.normalize_workspace(workspace))
    norm_map = {k: v for k, v in sorted((source_map or {}).items())}
    digest = waiver_snapshot.identity_digest(files, norm_map)
    return {
        "schema": SCHEMA,
        "snapshot_digest": digest,
        "workspace": norm_ws,
        "source_map": norm_map,
        "file_count": len(files),
    }


def assertions_digest(
    snapshot_digest: str,
    commands: Sequence[Mapping[str, Any]],
    file_checks: Sequence[Mapping[str, Any]],
) -> str:
    if not waiver_snapshot.same_snapshot(snapshot_digest, snapshot_digest):
        return ""
    return sha256_hex(canonical_bytes({
        "snapshot_digest": snapshot_digest,
        "commands": list(commands),
        "file_checks": list(file_checks),
    }))
