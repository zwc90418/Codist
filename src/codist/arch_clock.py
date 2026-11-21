"""Seal only the approved 19 lines of clock.py byte for byte and check for sibling shadowing.
Edits require a matching CLOCK_SEAL update and review. Beyond the static seal, review covers
runtime monkeypatching, exec, preloaded sys.modules, sitecustomize and __pycache__ bytecode replacement.
"""

import ast
import json
from collections.abc import Collection, Iterator
from datetime import date
from functools import partial
from hashlib import sha256
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path

from . import arch_schema, debt_due

_clock_error = partial(arch_schema.finding, "E_ARCH_CLOCK_READ")
CLOCK_ATTRIBUTES = {"today", "now", "time"}
SOURCE_DIR = Path("src/codist")
CLOCK_PATH = (SOURCE_DIR / "clock.py").as_posix()
CLOCK_SEAL = "c81a206e0d235beec791899682546828b32cedfdea146dc693800e9a1f61a87b"
CLOCK_ALIASES = {"clock", "clock.py", "clock.pyi", "clock.pyw", "clock.pyc", "clock.pyd", "clock.so",
                 *(f"clock{suffix.casefold()}" for suffix in EXTENSION_SUFFIXES)}
_structure_error = partial(arch_schema.finding, "E_ARCH_CLOCK_STRUCTURE", CLOCK_PATH)

def _calls(tree: ast.Module) -> Iterator[tuple[int, str]]:
    for node in (child for child in ast.walk(tree) if isinstance(child, ast.Call)):
        if not ((isinstance(func := node.func, ast.Attribute) and func.attr in CLOCK_ATTRIBUTES)
                or (isinstance(func, ast.Name) and func.id == "time")):
            continue
        try:
            yield node.lineno, ast.unparse(node)
        except (RecursionError, ValueError):
            yield node.lineno, "<无法还原的时钟调用>"

def _scan(root: Path) -> tuple[dict[str, list[tuple[int, str]]], list[dict[str, str]]]:
    source, sealed = root / SOURCE_DIR, root / CLOCK_PATH
    paths, findings, walk_errors = [], [], []
    try:
        for directory, subdirs, names in source.walk(on_error=walk_errors.append, follow_symlinks=False):
            subdirs.sort()
            for name in sorted(subdirs + names):
                entry = directory / name
                if entry.is_junction() or (entry.is_symlink() and (name in subdirs or not entry.is_file())):
                    findings.append(_clock_error(entry.relative_to(root).as_posix(), "目录是链接，静态扫描不跟随；请移出链接或登记人工核对"))
                    if name in subdirs:
                        subdirs.remove(name)
                elif name.casefold().endswith(".py") and name not in subdirs and entry != sealed:
                    paths.append(entry)
    except OSError as exc:
        walk_errors.append(exc)
    if walk_errors:
        return {}, [*findings, _clock_error("/", f"无法遍历 {SOURCE_DIR.as_posix()}（{type(walk_errors[0]).__name__}）")]
    sources = {}
    for path in sorted(paths):
        location = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(path.read_bytes(), filename=str(path))
            sources[location] = sorted(_calls(tree))
        except (OSError, ValueError, SyntaxError) as exc:
            line = f":{exc.lineno}" if isinstance(exc, SyntaxError) and exc.lineno else ""
            findings.append(_clock_error(location + line, f"无法扫描源码（{type(exc).__name__}）"))
    return sources, findings

def check_seal(root: Path) -> list[dict[str, str]]:
    clock = root / CLOCK_PATH
    try:
        if any(entry.is_symlink() or entry.is_junction() for entry in (clock.parent, clock)) or not clock.is_file():
            return [_structure_error("clock.py 必须是普通源码目录中的非链接普通文件")]
        names = {entry.name for entry in clock.parent.iterdir() if entry.name.casefold() in CLOCK_ALIASES
                 and (entry.name.casefold() != "clock" or entry.is_symlink() or entry.is_junction() or entry.is_dir())}
        if names != {clock.name}:
            return [_structure_error("clock.py 必须以精确拼写存在且没有同名遮蔽条目")]
        data = clock.read_bytes()
        if sha256(data).hexdigest() != CLOCK_SEAL:
            return [_structure_error("clock.py 字节与 CLOCK_SEAL 不符，变更时须一并更新封印并评审")]
        ast.parse(data, filename=str(clock))
    except (OSError, ValueError, SyntaxError, RecursionError) as exc:
        return [_structure_error(f"无法读取或解析封印源码（{type(exc).__name__}）")]
    return []

def check_allowlist(
    root: Path,
    current_rev: int,
    *,
    closed_milestones: Collection[str] = (),
    today: date | None = None,
    legacy_identities: Collection[debt_due.LegacyDueIdentity] | None = None,
) -> list[dict[str, str]]:
    if findings := check_seal(root):
        return findings
    try:
        rows = json.loads((root / "arch/clock-allowlist.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        rows = []
    except (OSError, ValueError) as exc:
        return [_clock_error("/clock-allowlist", f"无法读取时钟允许清单：{exc}")]
    if not isinstance(rows, list):
        return [_clock_error("/clock-allowlist", "时钟允许清单必须是数组")]
    allowed: dict[tuple[str, int], list[tuple[debt_due.DebtDue, int]]] = {}
    sources, findings = _scan(root)
    for index, row in enumerate(rows):
        location = f"/clock-allowlist/{index}"
        if (not isinstance(row, dict) or set(row) != {"path", "line", "owner", "reason", "due"}
                or not isinstance(row["path"], str) or row["path"] not in sources
                or any(not isinstance(row[key], str) or not row[key].strip() for key in ("owner", "reason"))
                or type(row["line"]) is not int or row["line"] < 1):
            findings.append(_clock_error(location, "时钟例外必须有 path/line、owner、reason 和到期 due"))
            continue
        due, err = debt_due.parse_due(
            row["due"], path=location,
            identity=debt_due.entry_identity("clock", row),
            legacy_identities=legacy_identities,
        )
        if err is not None:
            if err["code"] == "E_DEBT_DUE_BINDS_REV":
                findings.append(arch_schema.finding("E_DEBT_DUE_BINDS_REV", location, err["message"]))
            else:
                findings.append(_clock_error(location, f"时钟例外 due 非法：{err['message']}"))
            continue
        allowed.setdefault((row["path"], row["line"]), []).append((due, index))  # type: ignore[arg-type]
    for entries in allowed.values():
        entries.sort(key=lambda entry: (1 if debt_due.is_overdue(entry[0], closed_milestones, today, current_rev=current_rev) else 0, entry[1]))
    hits = {}
    for path, calls in sorted(sources.items()):
        for line, call in calls:
            location = (path, line)
            ordinal = hits[location] = hits.get(location, 0) + 1
            entries = allowed.get(location, ())
            if ordinal > len(entries):
                reason = "未列入允许清单" if ordinal == 1 else f"同一行第 {ordinal} 次调用，未登记"
            elif not debt_due.is_overdue(due := entries[ordinal - 1][0], closed_milestones, today, current_rev=current_rev):
                continue
            else:
                reason = debt_due.overdue_label(due, closed_milestones, today)
            findings.append(_clock_error(f"{path}:{line}", f"{call} 形似系统时钟读取（按调用形态判，误报请登记限期例外）：{reason}"))
    for (path, line), entries in sorted(allowed.items()):
        count = hits.get((path, line), 0)
        message = f"同一 ({path},{line}) 登记了 {len(entries)} 条但只命中 {count} 次：多余登记会给未来调用留后门"
        findings.extend(_clock_error(f"/clock-allowlist/{index}", message) for _, index in entries[count:])
    return findings


check = check_allowlist
