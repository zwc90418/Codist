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
from . import host_selfcheck

MISSING_CODE = "E_DOCTOR_MISSING"
MIN_PYTHON = (3, 12)
REPO_PARTS = ("src", "prd", "drawings", "ledger", "docs")
SUMMARY_KEYS = ("interpreter", "package", "repository", "credentials", "host")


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


def _credentials(path: str | None) -> Check:
    """凭据只报 set / unset / shape 三态；值不进任何输出。"""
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
        return Check("shape", "unparsable")
    except OSError:
        return Check("unset", "unreadable")
    if not host_selfcheck.mapping_shape(text):
        return Check("shape", "unparsable")
    if _credential_state_text(text) == "set":
        return Check("set")
    return Check("unset", "record key absent")


def _host(credentials: str | None) -> Check:
    """当前宿主的只读自检（REQ-59）；跳过时把原因留在 detail 里。"""
    state = host_selfcheck.check(os.environ, credentials=credentials)
    status = state["status"]
    if status == "skipped":
        return Check("skipped", state.get("skip_reason") or "host not configured")
    detail = ", ".join(
        f"{key}: {value}"
        for key, value in state.get("checks", {}).items()
        if value != "ok"
    )
    return Check(status, detail)


def inspect(credentials: str | None = None) -> dict[str, Check]:
    """Run every check once; key order is the stable summary order."""
    return {
        "interpreter": _interpreter(),
        "package": _package(),
        "repository": _repository(),
        "credentials": _credentials(credentials),
        "host": _host(credentials),
    }


def _missing(checks: dict[str, Check]) -> list[str]:
    result: list[str] = []
    for key in SUMMARY_KEYS:
        check = checks[key]
        if check.status in ("ok", "set", "skipped"):
            continue
        result.append(f"{key}: {check.detail}" if check.detail else key)
    return result


def _skipped(checks: dict[str, Check]) -> list[str]:
    return [
        f"{key}: {checks[key].detail}" if checks[key].detail else key
        for key in SUMMARY_KEYS
        if checks[key].status == "skipped"
    ]


def _print_human(checks: dict[str, Check]) -> None:
    for key in SUMMARY_KEYS:
        check = checks[key]
        suffix = f" ({check.detail})" if check.detail else ""
        print(f"{key}: {check.status}{suffix}")


def _print_json(checks: dict[str, Check], missing: list[str]) -> None:
    payload = {key: checks[key].status for key in SUMMARY_KEYS}
    payload["missing"] = missing
    payload["skipped"] = _skipped(checks)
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
