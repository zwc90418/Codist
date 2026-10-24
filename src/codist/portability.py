"""Repository portability scan: drive/absolute paths, hostnames, plaintext credentials.

The file set is either the tracked set (``git ls-files``, with ``dispatch/**`` and
``reqdiscuss/**`` excluded) or an explicit path table resolved under ``--root``.
Findings name the file and line but never echo a credential value. Exemptions live
in ``docs/PORTABILITY-EXEMPTIONS.json`` and must carry a non-empty ``reason`` and an
unexpired ``due`` date. Output reports "cleaned" and "frozen" counts separately.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Sequence

SCHEMA = "codist/portability-exemptions@1"
EXEMPTIONS_FILE = "docs/PORTABILITY-EXEMPTIONS.json"
EXCLUDED_PREFIXES = ("dispatch/", "reqdiscuss/")
DUE_FORMAT = re.compile(r"\d{4}-\d{2}-\d{2}")

# The drive-letter shape needs a left boundary: without it every URL scheme would
# match (the letter right before the colon-slash pair). The R3 ruling pins this as
# ``(?<![A-Za-z0-9_])[A-Za-z]:[\\/]``.
RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("E_PORT_PATH", re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]"),
     "drive or absolute path"),
    ("E_PORT_PATH", re.compile(r"\\\\[A-Za-z0-9._-]+\\"), "UNC path"),
    ("E_PORT_PATH", re.compile(r"/(?:mnt|home|Users)/"), "POSIX absolute path"),
    ("E_PORT_HOSTNAME", re.compile(r"\bDESKTOP-[A-Za-z0-9-]+\b"), "hostname"),
    ("E_PORT_HOSTNAME", re.compile(r"\b[A-Za-z0-9][A-Za-z0-9-]*\.(?:local|lan|internal)\b",
                                   re.IGNORECASE), "hostname"),
    ("E_PORT_SECRET", re.compile(r"Authorization:\s*Bearer\s+\S+", re.IGNORECASE),
     "bearer credential (value not echoed)"),
    ("E_PORT_SECRET", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
     "private key block"),
)

# Inline credential assignments: the key may appear anywhere in a line, but must be
# followed directly by ``:`` or ``=`` (a space before the separator is prose/code,
# e.g. ``secret = _read_secret(...)``) and by a non-empty, non-placeholder value.
# ``=`` values must start immediately (``token= 那`` is prose); YAML ``:`` values may
# be separated by spaces.
_CREDENTIAL = re.compile(
    r"(?<![A-Za-z0-9_(])(?P<key>password|token|secret|api_key)"
    r"(?:(?P<eq>=)|(?P<colon>:)[ \t]*)"
    r"(?!set\b|unset\b|<)(?:\"[^\"\n]+\"|'[^'\n]+'|[^\s\"'<>#`]+)",
    re.IGNORECASE,
)


class InputError(Exception):
    """Bad arguments, unreadable inputs, or an invalid exemption table (exit 3)."""


@dataclass(frozen=True, slots=True)
class Finding:
    code: str
    path: str
    line: int
    detail: str


@dataclass(frozen=True, slots=True)
class Exemption:
    path: str
    reason: str
    due: str


def _relative(value: object, *, what: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise InputError(f"{what} must be a non-empty relative POSIX path")
    if "\\" in value:
        raise InputError(f"{what} must use POSIX separators: {value}")
    text = value.rstrip("/")
    if not text or text.startswith("/") or re.match(r"[A-Za-z]:", text):
        raise InputError(f"{what} must stay inside the root: {value}")
    if ".." in text.split("/"):
        raise InputError(f"{what} must not contain '..': {value}")
    normalized = PurePosixPath(text).as_posix()
    return normalized + ("/" if value.endswith("/") else "")


def load_exemptions(root: str | Path = ".") -> tuple[Exemption, ...]:
    """Read and validate the exemption table; a missing table means "none"."""
    path = Path(root) / EXEMPTIONS_FILE
    if not path.is_file():
        return ()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise InputError("exemption table is not valid JSON") from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise InputError(f"exemption table schema must be {SCHEMA}")
    raw = data.get("entries")
    if not isinstance(raw, list):
        raise InputError("exemption table entries must be an array")
    today = date.today()
    seen: set[str] = set()
    result: list[Exemption] = []
    for item in raw:
        if not isinstance(item, dict):
            raise InputError("each exemption must be an object")
        target = _relative(item.get("path"), what="exemption path")
        reason = item.get("reason")
        due = item.get("due")
        if not isinstance(reason, str) or not reason.strip():
            raise InputError(f"exemption {target} needs a non-empty reason")
        if not isinstance(due, str) or DUE_FORMAT.fullmatch(due) is None:
            raise InputError(f"exemption {target} needs due as YYYY-MM-DD")
        try:
            expiry = date.fromisoformat(due)
        except ValueError as exc:
            raise InputError(f"exemption {target} has an invalid due date") from exc
        if expiry < today:
            raise InputError(f"exemption {target} expired on {due}")
        if target in seen:
            raise InputError(f"duplicate exemption path: {target}")
        seen.add(target)
        result.append(Exemption(target, reason, due))
    return tuple(result)


def _exempt(path: str, exemptions: Sequence[Exemption]) -> bool:
    return any(
        (entry.path.endswith("/") and path.startswith(entry.path))
        or (not entry.path.endswith("/") and path == entry.path)
        for entry in exemptions
    )


def _listed(paths_from: str, root: Path) -> list[str]:
    try:
        text = Path(paths_from).read_text(encoding="utf-8")
    except UnicodeError:
        raise InputError("path table is not valid UTF-8") from None
    except OSError:
        raise InputError("path table is unreadable") from None
    base = root.resolve()
    names: list[str] = []
    for raw in text.splitlines():
        value = raw.strip()
        if not value or value.startswith("#"):
            continue
        name = _relative(value, what="path table entry")
        if name.endswith("/"):
            raise InputError(f"path table entries must name files: {name}")
        target = (base / name).resolve()
        try:
            target.relative_to(base)
        except ValueError:
            raise InputError(f"path table entry escapes root: {name}") from None
        if not target.is_file():
            raise InputError(f"path table entry is missing under root: {name}")
        names.append(name)
    return names


def _tracked(root: Path) -> list[str]:
    try:
        done = subprocess.run(
            ["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
    except (OSError, ValueError) as exc:
        raise InputError("git ls-files is unavailable") from exc
    if done.returncode != 0:
        raise InputError("git ls-files failed (is --root a git work tree?)")
    return [name for name in done.stdout.split("\0")
            if name and not name.startswith(EXCLUDED_PREFIXES)]


def _skip_credential(line: str, match: re.Match[str]) -> bool:
    """Skip a tuple parameter such as ``def f(a, secret: bytes)``."""
    return match.group("colon") is not None and line[:match.start()].rstrip().endswith(",")


def _scan(root: Path, name: str) -> list[Finding]:
    try:
        text = (root / name).read_text(encoding="utf-8")
    except UnicodeError:
        raise InputError(f"file is not valid UTF-8: {name}") from None
    except OSError:
        raise InputError(f"file is unreadable: {name}") from None
    findings: list[Finding] = []
    for number, line in enumerate(text.splitlines(), 1):
        matched: set[str] = set()
        for code, pattern, detail in RULES:
            if code in matched:
                continue
            if pattern.search(line):
                matched.add(code)
                findings.append(Finding(code, name, number, detail))
        if "E_PORT_SECRET" not in matched:
            if any(not _skip_credential(line, match) for match in _CREDENTIAL.finditer(line)):
                findings.append(Finding("E_PORT_SECRET", name, number,
                                        "plaintext credential (value not echoed)"))
    return findings


def check(*, all_files: bool = False, root: str | Path = ".",
          paths_from: str | None = None) -> tuple[list[Finding], list[Finding]]:
    """Scan and return ``(to_clean, frozen)``; both lists are sorted."""
    base = Path(root)
    if not base.is_dir():
        raise InputError("root is not a directory")
    exemptions = load_exemptions(base)
    names = _tracked(base) if all_files else _listed(paths_from or "", base)
    findings: list[Finding] = []
    for name in names:
        findings.extend(_scan(base, name))
    findings.sort(key=lambda item: (item.path, item.line, item.code))
    return ([item for item in findings if not _exempt(item.path, exemptions)],
            [item for item in findings if _exempt(item.path, exemptions)])


class _Parser(argparse.ArgumentParser):
    """Argument errors return 3; 2 is reserved for actual portability hits."""

    def error(self, message: str) -> None:
        raise ValueError("invalid or missing command arguments")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(prog="{python} -m codist.portability")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("check")
    command.add_argument("--all", action="store_true", dest="all_files",
                         help="scan the tracked file set (git ls-files)")
    command.add_argument("--root", default=".", help="project root")
    command.add_argument("--paths-from", default=None, help="explicit path table")
    try:
        args = parser.parse_args(argv)
    except ValueError:
        print("E_USAGE: invalid arguments", file=sys.stderr)
        return 3
    if args.all_files == (args.paths_from is not None):
        print("E_USAGE: use exactly one of --all or --paths-from", file=sys.stderr)
        return 3

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    try:
        issues, frozen = check(all_files=args.all_files, root=args.root,
                               paths_from=args.paths_from)
    except InputError as exc:
        print(f"codist.portability: 输入不可用：{exc}", file=sys.stderr)
        return 3

    for finding in issues:
        print(f"{finding.code} {finding.path}:{finding.line} {finding.detail}")
    print(f"清理 {len(issues)} 处，冻结 {len(frozen)} 处")
    return 2 if issues else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
