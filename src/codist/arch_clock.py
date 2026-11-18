"""Reject possible wall-clock reads by call shape throughout src/codist."""

from __future__ import annotations

import ast
import json
from collections.abc import Iterator
from pathlib import Path

from .arch_schema import finding

CLOCK_ATTRIBUTES = {"today", "now", "time"}
SOURCE_DIR = Path("src/codist")


def _calls(tree: ast.Module) -> Iterator[tuple[int, str]]:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr in CLOCK_ATTRIBUTES:
            try:
                name = ast.unparse(func)
            except (RecursionError, ValueError):
                name = f"<expr>.{func.attr}"
            yield node.lineno, name
        elif isinstance(func, ast.Name) and func.id == "time":
            yield node.lineno, func.id


def _link_finding(path: Path, root: Path) -> dict[str, str]:
    return finding("E_ARCH_CLOCK_READ", path.relative_to(root).as_posix(),
                   "目录是链接，静态扫描不跟随；请移出链接或登记人工核对")


def scan(root: Path) -> tuple[dict[str, list[tuple[int, str]]], list[dict[str, str]]]:
    source = root / SOURCE_DIR
    walk_errors: list[OSError] = []
    paths = []
    findings = []
    try:
        if source.is_symlink() or source.is_junction():
            return {}, [_link_finding(source, root)]
        for directory, subdirs, names in source.walk(on_error=walk_errors.append, follow_symlinks=False):
            directory_names = set(subdirs)
            subdirs.sort()
            for name in sorted(directory_names.union(names)):
                entry = directory / name
                is_directory = name in directory_names
                if entry.is_junction() or (entry.is_symlink() and (is_directory or not entry.is_file())):
                    findings.append(_link_finding(entry, root))
                    if is_directory:
                        subdirs.remove(name)
                elif not is_directory and name.endswith(".py"):
                    paths.append(entry)
    except OSError as exc:
        walk_errors.append(exc)
    if walk_errors:
        return {}, [*findings, finding("E_ARCH_CLOCK_READ", "/",
                                      f"无法遍历 {SOURCE_DIR.as_posix()}（{type(walk_errors[0]).__name__}）")]
    if not paths and not findings:
        return {}, [finding("E_ARCH_CLOCK_READ", "/", f"{SOURCE_DIR.as_posix()} 下没有 .py 文件")]
    sources = {}
    for path in sorted(paths):
        location = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(path.read_bytes(), filename=str(path))
        except (OSError, ValueError, SyntaxError) as exc:
            if isinstance(exc, SyntaxError) and exc.lineno:
                location = f"{location}:{exc.lineno}"
            findings.append(finding("E_ARCH_CLOCK_READ", location, f"无法扫描源码（{type(exc).__name__}）"))
            continue
        sources[location] = sorted(_calls(tree))
    return sources, findings


def check(root: Path, current_rev: int) -> list[dict[str, str]]:
    try:
        rows = json.loads((root / "arch/clock-allowlist.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        rows = []
    except (OSError, ValueError) as exc:
        return [finding("E_ARCH_CLOCK_READ", "/clock-allowlist", f"无法读取时钟允许清单：{exc}")]
    if not isinstance(rows, list):
        return [finding("E_ARCH_CLOCK_READ", "/clock-allowlist", "时钟允许清单必须是数组")]
    allowed: dict[tuple[str, int], list[tuple[int, int]]] = {}
    sources, findings = scan(root)
    for index, row in enumerate(rows):
        if (not isinstance(row, dict) or set(row) != {"path", "line", "owner", "due", "reason"}
                or not isinstance(row["path"], str) or row["path"] not in sources
                or not isinstance(row["owner"], str) or not row["owner"].strip()
                or not isinstance(row["reason"], str) or not row["reason"].strip()
                or type(row["due"]) is not int or row["due"] < 1
                or type(row["line"]) is not int or row["line"] < 1):
            findings.append(finding("E_ARCH_CLOCK_READ", f"/clock-allowlist/{index}",
                                    "时钟例外需要 path/line、owner、到期修订与理由"))
            continue
        allowed.setdefault((row["path"], row["line"]), []).append((row["due"], index))
    for entries in allowed.values():
        entries.sort(key=lambda entry: (-entry[0], entry[1]))
    hits: dict[tuple[str, int], int] = {}
    for path, calls in sorted(sources.items()):
        for line, call in calls:
            location = (path, line)
            ordinal = hits[location] = hits.get(location, 0) + 1
            entries = allowed.get(location, ())
            if ordinal > len(entries):
                reason = "未列入允许清单" if ordinal == 1 else f"同一行第 {ordinal} 次调用，未登记"
            elif entries[ordinal - 1][0] < current_rev:
                reason = f"例外已到期（rev{entries[ordinal - 1][0]}）"
            else:
                continue
            findings.append(finding("E_ARCH_CLOCK_READ", f"{path}:{line}",
                                    f"{call}() 形似系统时钟读取（按调用形态判，误报请登记限期例外）：{reason}"))
    for (path, line), entries in sorted(allowed.items()):
        count = hits.get((path, line), 0)
        for _, index in entries[count:]:
            findings.append(finding("E_ARCH_CLOCK_READ", f"/clock-allowlist/{index}",
                                    f"同一 ({path},{line}) 登记了 {len(entries)} 条但只命中 {count} 次："
                                    "多余登记会给未来调用留后门"))
    return findings
