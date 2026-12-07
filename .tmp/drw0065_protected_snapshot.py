"""Capture the official worker's protection evidence on the Windows host."""

from __future__ import annotations

import hashlib
import mmap
import os
from pathlib import Path
from types import FunctionType

from codist import worker

SCAN_SCHEMA = "codist/drw0065-host-protected-scan@3"
SOURCE_PATHS = (
    "src/codist/worker.py",
    "src/codist/worker_runtime.py",
    ".tmp/drw0065_host_identity.py",
    ".tmp/drw0065_protected_snapshot.py",
    ".tmp/check_drw0065_host_scan.py",
)


def source_hashes(root: Path) -> dict[str, str]:
    return {path: hashlib.sha256((root / path).read_bytes()).hexdigest() for path in SOURCE_PATHS}


def _locked_snapshot(root: Path, events: list[dict], lock_path: Path) -> tuple[dict, list]:
    # Windows refuses ordinary reads of the byte-range-locked sentinel, even
    # within its owner process. Hash its actual bytes through a read-only view.
    def digest(source, algorithm):
        if Path(source.name) == lock_path:
            with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as view:
                return hashlib.new(algorithm, view)
        return worker.file_digest(source, algorithm)

    # Use the official traversal, path checks and fingerprint policy. Bind the
    # locked-file reader locally so the worker module's globals stay untouched.
    fingerprint = FunctionType(worker._fingerprint.__code__, {**vars(worker), "file_digest": digest})
    snapshot = FunctionType(worker._snapshot.__code__, {**vars(worker), "_fingerprint": fingerprint})
    return snapshot(root, events)


def capture_protection(root: Path, events: list[dict], *, lock_path: Path | None = None) -> tuple[dict, dict]:
    paths, errors = worker._protected(root, events)
    if lock_path is not None and os.name == "nt":
        fingerprints, snapshot_errors = _locked_snapshot(root, events, lock_path)
    else:
        fingerprints, snapshot_errors = worker._snapshot(root, events)
    return (
        {
            "paths": sorted(path.relative_to(root).as_posix() for path in paths),
            "errors": [{"path": path.relative_to(root).as_posix(), "detail": detail} for path, detail in sorted(errors.items())],
        },
        {"fingerprints": dict(sorted(fingerprints.items())), "errors": snapshot_errors},
    )
