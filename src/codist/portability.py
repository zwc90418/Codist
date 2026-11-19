"""Repository portability scan: drive/absolute paths, hostnames, plaintext credentials.

The file set is either the tracked set (``git ls-files``, with ``dispatch/**`` and
``reqdiscuss/**`` excluded) or an explicit path table resolved under ``--root``.
Findings name the file and line but never echo a credential value. Exemptions live
in ``docs/PORTABILITY-EXEMPTIONS.json`` and must carry a non-empty ``reason`` and a
``due`` date. An exemption past its ``due`` no longer applies: the path it named is
scanned again and an ``E_PORT_EXEMPTION_EXPIRED`` finding (exit 2) is reported;
only a structurally invalid table is an input error (exit 3). Output reports
"cleaned", "frozen" and "expired" counts separately.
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

from . import arch_impact, clock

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

# Inline credential assignments (R4/F2/F3): a key boundary may be any non-word
# character (``(``, ``{``, quotes, comma, space, start of line); the key must be
# followed directly by ``:`` or ``=``. The full value is read first, then compared
# against the placeholder set as a whole (never by prefix).
_CREDENTIAL = re.compile(
    r"(?<![A-Za-z0-9_])(?P<key>password|token|secret|api_key)(?P<sep>[:=])",
    re.IGNORECASE,
)
_TERMINATORS = frozenset(" \t\r\n&,)]};#`")
_PLACEHOLDER_VALUES = frozenset({"", "set", "unset", "***", "…", "..."})
_PLACEHOLDER_TYPES = frozenset({"bytes", "str", "int", "float", "bool", "dict", "list",
                                "Any", "Path", "None"})
_VARIABLE = re.compile(r"\$(?:\{[A-Za-z_][A-Za-z0-9_]*\}|[A-Za-z_][A-Za-z0-9_]*)\Z")
_PERCENT_VARIABLE = re.compile(r"%[^%]*%\Z")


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


def load_exemptions(
    root: str | Path = ".", *, today: date
) -> tuple[tuple[Exemption, ...], tuple[Exemption, ...]]:
    """Read and validate the exemption table; a missing table means "none".

    Returns ``(active, expired)``. Structural problems — invalid JSON, wrong schema,
    an illegal ``path``, an empty ``reason``, a ``due`` that is not ``YYYY-MM-DD``,
    or a duplicate path — still raise :class:`InputError` (exit 3): a broken table is
    not the same failure as an expiry. An expired entry is returned separately, is
    **not** applied to the scan, and is reported as ``E_PORT_EXEMPTION_EXPIRED``.
    """
    path = Path(root) / EXEMPTIONS_FILE
    if not path.is_file():
        return (), ()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise InputError("exemption table is not valid JSON") from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise InputError(f"exemption table schema must be {SCHEMA}")
    raw = data.get("entries")
    if not isinstance(raw, list):
        raise InputError("exemption table entries must be an array")
    seen: set[str] = set()
    active: list[Exemption] = []
    expired: list[Exemption] = []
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
        if target in seen:
            raise InputError(f"duplicate exemption path: {target}")
        seen.add(target)
        entry = Exemption(target, reason, due)
        (expired if expiry < today else active).append(entry)
    return tuple(active), tuple(expired)


def _expired_findings(expired: Sequence[Exemption]) -> list[Finding]:
    """Expired exemptions stay visible: they are findings (exit 2), not silence."""
    return [
        Finding(
            "E_PORT_EXEMPTION_EXPIRED", EXEMPTIONS_FILE, index,
            f"exemption {entry.path} expired on {entry.due}：续期或删除该豁免",
        )
        for index, entry in enumerate(expired, 1)
    ]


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
        raise InputError(f"path table is not valid UTF-8: {paths_from}") from None
    except OSError:
        raise InputError(f"path table is unreadable: {paths_from}") from None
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


def _to_terminator(line: str, index: int) -> int:
    while index < len(line) and line[index] not in _TERMINATORS:
        index += 1
    return index


def _credential_value(line: str, start: int, separator: str) -> str | None:
    """Read the complete value after a credential key; ``None`` means no value."""
    index = start
    if separator == "=":
        if index >= len(line) or line[index].isspace():
            return None
    else:
        while index < len(line) and line[index] in " \t":
            index += 1
    if index >= len(line):
        return None
    char = line[index]
    if char in "\"'":
        close = line.find(char, index + 1)
        if close == -1:
            return line[index + 1:]
        end = _to_terminator(line, close + 1)
        return line[index + 1:close] + line[close + 1:end]
    if char == "<":
        close = line.find(">", index + 1)
        end = close + 1 if close != -1 else index
        return line[index:_to_terminator(line, end)]
    if char == "{":
        close = line.find("}", index + 1)
        end = close + 1 if close != -1 else index
        return line[index:_to_terminator(line, end)]
    if char == "$":
        if index + 1 < len(line) and line[index + 1] == "{":
            close = line.find("}", index + 2)
            end = close + 1 if close != -1 else index
            return line[index:_to_terminator(line, end)]
        end = index + 1
        while end < len(line) and (line[end].isalnum() or line[end] == "_"):
            end += 1
        return line[index:_to_terminator(line, end)]
    if char == "%":
        close = line.find("%", index + 1)
        end = close + 1 if close != -1 else index
        return line[index:_to_terminator(line, end)]
    return line[index:_to_terminator(line, index)]


def _is_placeholder(value: str) -> bool:
    if value in _PLACEHOLDER_VALUES or value in _PLACEHOLDER_TYPES:
        return True
    if re.fullmatch(r"<[^<>]*>", value) or re.fullmatch(r"\{[^{}]*\}", value):
        return True
    return _VARIABLE.fullmatch(value) is not None or _PERCENT_VARIABLE.fullmatch(value) is not None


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
            for match in _CREDENTIAL.finditer(line):
                value = _credential_value(line, match.end(), match.group("sep"))
                if value is None or _is_placeholder(value):
                    continue
                findings.append(Finding("E_PORT_SECRET", name, number,
                                        "plaintext credential (value not echoed)"))
                break
    return findings


def check(
    *, today: date, all_files: bool = False, root: str | Path = ".", paths_from: str | None = None
) -> tuple[list[Finding], list[Finding], list[Finding]]:
    """Scan and return ``(to_clean, frozen, expired)``; each list is sorted.

    ``expired`` holds ``E_PORT_EXEMPTION_EXPIRED`` findings for entries whose ``due``
    has passed. Their paths are **not** exempt any more, so a real hit on such a path
    also appears in ``to_clean``.
    """
    base = Path(root)
    if not base.is_dir():
        raise InputError("root is not a directory")
    exemptions, expired = load_exemptions(base, today=today)
    names = _tracked(base) if all_files else _listed(paths_from or "", base)
    findings: list[Finding] = []
    for name in names:
        findings.extend(_scan(base, name))
    findings.sort(key=lambda item: (item.path, item.line, item.code))
    expired_findings = _expired_findings(expired)
    return ([item for item in findings if not _exempt(item.path, exemptions)],
            [item for item in findings if _exempt(item.path, exemptions)],
            expired_findings)


class _Parser(argparse.ArgumentParser):
    """Argument errors return 3; 2 is reserved for actual portability hits."""

    def error(self, message: str) -> None:
        raise ValueError("invalid or missing command arguments")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(prog="{python} -m codist.portability")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("check")
    command.add_argument("--all", action="store_true", dest="all_files", help="scan the tracked file set (git ls-files)")
    command.add_argument("--root", default=".", help="project root")
    command.add_argument("--paths-from", default=None, help="explicit path table")
    command.add_argument("--now", type=arch_impact.clock_arg, help="判定时钟（带时区 ISO-8601），日期口径为本地日历日")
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
        issues, frozen, expired = check(
            all_files=args.all_files, root=args.root, paths_from=args.paths_from,
            today=(args.now or clock.utc_now()).astimezone().date(),
        )
    except InputError as exc:
        print(f"codist.portability: 输入不可用：{exc}", file=sys.stderr)
        return 3

    print(f"清理 {len(issues)} 处，冻结 {len(frozen)} 处")
    for finding in (*issues, *expired):
        print(f"{finding.code} {finding.path}:{finding.line} {finding.detail}")
    return 2 if issues or expired else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
