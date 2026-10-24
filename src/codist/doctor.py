"""Offline environment preflight: interpreter, package, repository, credentials.

The command is read-only: no network, no session, no state file, no cache. DSH
credentials are reported only as ``set``/``unset``; the value is never read into
an output line, JSON document, or error message. The real-host self-check belongs
to REQ-59/M2; this module deliberately works against an explicit fixture path.
"""

from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .dsh_bridge import _credential_state_text

MISSING_CODE = "E_DOCTOR_MISSING"
MIN_PYTHON = (3, 12)
REPO_PARTS = ("src", "prd", "drawings", "ledger", "docs")
SUMMARY_KEYS = ("interpreter", "package", "repository", "credentials")


class _Parser(argparse.ArgumentParser):
    """Argument errors are input errors (exit 3), not environment gaps (exit 2)."""

    def error(self, message: str) -> None:
        raise ValueError("invalid or missing command arguments")


@dataclass(frozen=True, slots=True)
class Check:
    """One item's public state and a credential-free detail string."""

    status: str
    detail: str = ""


def _interpreter() -> Check:
    version = ".".join(str(part) for part in sys.version_info[:3])
    required = f"{MIN_PYTHON[0]}.{MIN_PYTHON[1]}"
    if sys.version_info[:2] >= MIN_PYTHON:
        return Check("ok", version)
    return Check("missing", f"{version} (need >= {required})")


def _package() -> Check:
    try:
        module = importlib.import_module("codist")
    except (ImportError, OSError):
        return Check("missing", "codist cannot be imported")
    version = getattr(module, "__version__", "")
    return Check("ok", version if isinstance(version, str) else "")


def _repository() -> Check:
    missing = [f"{part}/" for part in REPO_PARTS if not (Path.cwd() / part).is_dir()]
    return Check("missing" if missing else "ok", ", ".join(missing))


def _mapping_shape(text: str) -> bool:
    """A credentials file is a mapping/list: every non-comment line has ``:`` or ``-``."""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line and not line.startswith("-"):
            return False
    return True


def _credentials(path: str | None) -> Check:
    if path is not None:
        target = Path(path)
    else:
        home = os.environ.get("DSH_HOME", "")
        if not home:
            return Check("unset", "DSH_HOME unset")
        target = Path(home) / ".credentials.yaml"
    if not target.is_file():
        return Check("unset", "absent")
    try:
        text = target.read_text(encoding="utf-8")
    except UnicodeError:
        return Check("unset", "unparsable")
    except OSError:
        return Check("unset", "unreadable")
    if not _mapping_shape(text):
        return Check("unset", "unparsable")
    if _credential_state_text(text) == "set":
        return Check("set")
    return Check("unset", "record key absent")


def inspect(credentials: str | None = None) -> dict[str, Check]:
    """Run every check once; key order is the stable summary order."""
    return {
        "interpreter": _interpreter(),
        "package": _package(),
        "repository": _repository(),
        "credentials": _credentials(credentials),
    }


def _missing(checks: dict[str, Check]) -> list[str]:
    result: list[str] = []
    for key in SUMMARY_KEYS:
        check = checks[key]
        if check.status in ("ok", "set"):
            continue
        result.append(f"{key}: {check.detail}" if check.detail else key)
    return result


def _print_human(checks: dict[str, Check]) -> None:
    for key in SUMMARY_KEYS:
        check = checks[key]
        suffix = f" ({check.detail})" if check.detail else ""
        print(f"{key}: {check.status}{suffix}")


def _print_json(checks: dict[str, Check], missing: list[str]) -> None:
    payload = {key: checks[key].status for key in SUMMARY_KEYS}
    payload["missing"] = missing
    print(json.dumps(payload, ensure_ascii=False))


def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(prog="{python} -m codist.doctor")
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    parser.add_argument("--credentials", default=None, help="explicit credentials file")
    try:
        args = parser.parse_args(argv)
    except ValueError:
        print("E_USAGE: invalid arguments", file=sys.stderr)
        return 3

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    checks = inspect(args.credentials)
    missing = _missing(checks)
    if args.json:
        _print_json(checks, missing)
    else:
        _print_human(checks)
    if missing:
        print(f"{MISSING_CODE}: {'; '.join(missing)}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
