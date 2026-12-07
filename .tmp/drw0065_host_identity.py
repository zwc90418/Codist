"""Capture a non-secret Windows host-token fingerprint for DRW-0065 scans.

Only a SHA-256 digest of read-only ``whoami`` output is persisted.  Raw SIDs,
account names, group names, hostnames and credentials never enter the repository.
PID/PPID and launcher names are process evidence, not secrets, and are recorded
separately from the stable token fingerprint.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


class HostIdentityError(RuntimeError):
    pass


def _whoami(args: list[str]) -> str:
    try:
        proc = subprocess.run(
            ["whoami", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            check=False,
        )
    except (OSError, UnicodeError) as exc:
        raise HostIdentityError(f"cannot capture host token identity: {exc}") from exc
    if proc.returncode != 0:
        raise HostIdentityError(f"whoami failed with exit {proc.returncode}")
    return proc.stdout.strip()


def capture_host_identity() -> dict[str, Any]:
    if os.name != "nt":
        raise HostIdentityError("DRW-0065 host identity requires Windows")
    user = _whoami(["/user", "/fo", "csv", "/nh"])
    groups = _whoami(["/groups", "/fo", "csv", "/nh"])
    token_raw = json.dumps(
        {"user": user, "groups": groups},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return {
        "schema": "codist/drw0065-host-token@1",
        "token_fingerprint": hashlib.sha256(token_raw).hexdigest(),
        "process": {
            "pid": os.getpid(),
            "ppid": os.getppid(),
            "launcher": Path(sys.executable).name,
            "entrypoint": Path(sys.argv[0]).name if sys.argv else "",
        },
    }
