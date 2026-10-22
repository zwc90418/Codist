"""只读 unified diff 的任务越界判定；纯函数不读 Git、不访问文件系统。"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Sequence

from .drawing_parse import parse_document

SCOPE_CODES = {
    "E_SCOPE_DRIFT": {"fix": "将改动收回任务声明范围；需扩权时申请修订声明，不自行改图纸。"},
    "E_SCOPE_DECL_INVALID": {"fix": "申请修订 import_only：使用非空相对路径数组，排除 .. 和 forbidden 路径。"},
}
_HUNK = re.compile(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:.*)")
_GIT_PATHS = re.compile(r'("(?:\\.|[^"])*"|a/.*?) ("(?:\\.|[^"])*"|b/.*)')


@dataclass(frozen=True)
class ChangedLine:
    """删除行使用旧文件行号，新增行使用新文件行号。"""

    line: int
    kind: str
    text: str


@dataclass(frozen=True)
class FileDiff:
    path: str
    changes: tuple[ChangedLine, ...]
    is_new: bool = False
    is_deleted: bool = False
    previous_path: str | None = None


def _relative_path(value: str) -> str:
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ValueError("路径必须是非空相对路径")
    path = value.replace("\\", "/")
    if PurePosixPath(path).is_absolute() or PureWindowsPath(path).drive or ".." in path.split("/"):
        raise ValueError("路径不得为绝对路径或含 ..")
    normalized = PurePosixPath(path).as_posix()
    if normalized == ".":
        raise ValueError("路径必须指向文件")
    return normalized


def _diff_path(value: str) -> str | None:
    value = value.split("\t", 1)[0]
    if value.startswith('"'):
        try:
            value = ast.literal_eval(value)
        except (SyntaxError, ValueError):
            raise ValueError("diff 路径引号无效") from None
    if value == "/dev/null":
        return None
    if not isinstance(value, str) or not value.startswith(("a/", "b/")):
        raise ValueError("diff 文件路径必须带 a/ 或 b/ 前缀")
    return _relative_path(value[2:])


def _read_hunk(lines: list[str], index: int) -> tuple[int, list[ChangedLine]]:
    match = _HUNK.fullmatch(lines[index])
    if match is None:
        raise ValueError("diff hunk 头无效")
    old, old_count, new, new_count = match.groups()
    old_line, new_line = int(old), int(new)
    old_left = int(old_count) if old_count is not None else 1
    new_left = int(new_count) if new_count is not None else 1
    if (old_left and not old_line) or (new_left and not new_line):
        raise ValueError("非空 hunk 行号必须大于零")
    index += 1
    changes: list[ChangedLine] = []
    while old_left or new_left:
        if index >= len(lines):
            raise ValueError("diff hunk 被截断")
        text = lines[index]
        index += 1
        if text == "\\ No newline at end of file":
            continue
        kind = text[:1]
        if kind not in (" ", "+", "-"):
            raise ValueError("diff hunk 变更行无效")
        if kind == "-":
            changes.append(ChangedLine(old_line, kind, text[1:]))
        elif kind == "+":
            changes.append(ChangedLine(new_line, kind, text[1:]))
        if kind != "+":
            old_line, old_left = old_line + 1, old_left - 1
        if kind != "-":
            new_line, new_left = new_line + 1, new_left - 1
        if old_left < 0 or new_left < 0:
            raise ValueError("diff hunk 行数与头不符")
    if index < len(lines) and lines[index] == "\\ No newline at end of file":
        index += 1
    return index, changes


def _parse_file(lines: list[str]) -> FileDiff:
    match = _GIT_PATHS.fullmatch(lines[0][len("diff --git "):])
    if match is None:
        raise ValueError("diff --git 文件头无效")
    source, target = (_diff_path(value) for value in match.groups())
    old, new = source, target
    old_seen = new_seen = deleted = False
    changes: list[ChangedLine] = []
    index = 1
    while index < len(lines):
        text = lines[index]
        if text.startswith("@@"):
            if not old_seen or not new_seen:
                raise ValueError("diff hunk 缺少 --- / +++ 文件头")
            index, chunk = _read_hunk(lines, index)
            changes.extend(chunk)
            continue
        if text.startswith("--- "):
            if old_seen or new_seen or changes:
                raise ValueError("diff 的 --- 文件头重复或顺序无效")
            old, old_seen = _diff_path(text[4:]), True
            if old is not None and old != source:
                raise ValueError("diff 的旧路径与文件头不符")
        elif text.startswith("+++ "):
            if not old_seen or new_seen or changes:
                raise ValueError("diff 的 +++ 文件头重复或顺序无效")
            new, new_seen = _diff_path(text[4:]), True
            if new is not None and new != target:
                raise ValueError("diff 的新路径与文件头不符")
        elif text.startswith("deleted file mode "):
            deleted = True
        elif not text.startswith(("index ", "old mode ", "new mode ", "new file mode ",
                                  "similarity index ", "dissimilarity index ",
                                  "rename from ", "rename to ")):
            raise ValueError("diff 含不支持或多余的内容；需要逐行 unified diff")
        index += 1
    if old_seen != new_seen or (old is None and new is None):
        raise ValueError("diff 文件头不完整")
    path = new if new is not None else old
    return FileDiff(path, tuple(changes), old_seen and old is None, deleted or new is None,
                    old if old is not None and old != path else None)


def parse_diff(text: str) -> tuple[FileDiff, ...]:
    """解析多个 diff --git 文件段；拒绝截断/不可解析输入，空 diff 返回空元组。"""
    lines = text.splitlines()
    if not lines or not text.strip():
        return ()
    starts = [index for index, line in enumerate(lines) if line.startswith("diff --git ")]
    if not starts or starts[0] != 0:
        raise ValueError("需要以 diff --git 开始的 unified diff")
    ends = starts[1:] + [len(lines)]
    return tuple(_parse_file(lines[start:end]) for start, end in zip(starts, ends))


def _symbol_module(symbol: str) -> str | None:
    module, separator, member = symbol.partition("#")
    return module if separator and module and member and not symbol.startswith("entrypoint:") else None


def _contract(drawing: dict[str, Any], task: dict[str, Any]) -> tuple[dict[str, str], set[str], list[str]]:
    architecture = drawing.get("architecture")
    declarations = task.get("declarations")
    if not isinstance(architecture, dict) or not isinstance(declarations, dict):
        raise ValueError("图纸需要 architecture 与任务 declarations 对象")
    raw_modules, wiring = architecture.get("modules"), architecture.get("wiring")
    authorities, forbidden = declarations.get("authority_of"), drawing.get("forbidden", [])
    if not isinstance(raw_modules, list) or not isinstance(wiring, list):
        raise ValueError("architecture.modules / wiring 必须是数组")
    if not isinstance(authorities, list) or not all(isinstance(item, str) for item in authorities):
        raise ValueError("authority_of 必须是符号字符串数组")
    if not isinstance(forbidden, list):
        raise ValueError("forbidden 必须是相对路径模式数组")
    patterns = [_relative_path(value) for value in forbidden]
    modules: dict[str, str] = {}
    for module in raw_modules:
        if not isinstance(module, dict) or not isinstance(module.get("id"), str) or not module["id"]:
            raise ValueError("模块必须包含非空 id")
        if module["id"] in modules:
            raise ValueError("模块 id 重复")
        modules[module["id"]] = _relative_path(module.get("path_prefix"))
    # 只沿 authority 符号出边取一次目标；入边、同模块其它符号、传递边均不认领。
    symbols = set(authorities)
    allowed = {_symbol_module(symbol) for symbol in symbols}
    for edge in wiring:
        if not isinstance(edge, dict) or not all(isinstance(edge.get(key), str) for key in ("from", "to")):
            raise ValueError("wiring 的 from / to 必须是符号字符串")
        if edge["from"] in symbols:
            allowed.add(_symbol_module(edge["to"]))
    return modules, set(modules).intersection(allowed), patterns


def _forbidden(path: str, patterns: Sequence[str]) -> bool:
    return any(fnmatch.fnmatchcase(path, pattern) or
               (pattern.endswith("/**") and path == pattern[:-3]) for pattern in patterns)


def _finding(code: str, path: str, line: int, detail: str) -> dict[str, Any]:
    return {"code": code, "path": path, "line": line, "detail": detail, "fix": SCOPE_CODES[code]["fix"]}


def _import_declarations(task: dict[str, Any], patterns: Sequence[str]) -> tuple[set[str], list[dict[str, Any]]]:
    raw = task["declarations"].get("import_only", [])
    if not isinstance(raw, list):
        return set(), [_finding("E_SCOPE_DECL_INVALID", "declarations.import_only", 0, "import_only 必须是数组")]
    paths: set[str] = set()
    findings = []
    for index, value in enumerate(raw):
        try:
            path = _relative_path(value)
        except ValueError:
            findings.append(_finding("E_SCOPE_DECL_INVALID", "declarations.import_only", 0,
                                     f"import_only[{index}] 必须是非空相对路径，不能含 .."))
            continue
        if _forbidden(path, patterns):
            findings.append(_finding("E_SCOPE_DECL_INVALID", path, 0, "import_only 包含 forbidden 路径"))
        paths.add(path)
    return paths, findings


def _single_import(text: str) -> bool:
    try:
        body = ast.parse(text.strip()).body
    except (SyntaxError, ValueError):
        return False
    return len(body) == 1 and isinstance(body[0], (ast.Import, ast.ImportFrom))


def _test_owner(path: str, modules: dict[str, str]) -> str | None:
    if not path.startswith("tests/test_") or not path.endswith(".py") or "/" in path[len("tests/"):]:
        return None
    name = path[len("tests/test_"):-3]
    return next((module for module in sorted(modules, key=lambda item: (-len(item), item))
                 if name == module or name.startswith(module + "_")), None)


def _judge_file(file: FileDiff, path: str, modules: dict[str, str], allowed: set[str],
                patterns: Sequence[str], imports: set[str]) -> dict[str, Any] | None:
    line = min((change.line for change in file.changes), default=1)
    if _forbidden(path, patterns):
        detail = "文件命中 forbidden"
    elif file.is_deleted:
        detail = "删除文件不属于声明放行范围"
    elif file.is_new:
        if path != "prd" and not path.startswith("prd/"):
            return None
        detail = "prd 下新增文件不得放行"
    elif path in imports:  # import_only 优先于模块认领与测试属主规则。
        bad = [change.line for change in file.changes if not _single_import(change.text)]
        if file.changes and not bad:
            return None
        line = min(bad, default=line)
        detail = "已声明 import_only 却改了实现行；必须能证明每处变更都是完整单行 import"
    elif any(path == modules[module] for module in sorted(allowed)):
        return None
    elif _test_owner(path, modules) in allowed:
        return None
    else:
        detail = "文件未被本任务声明或 authority 符号的出边认领"
    return _finding("E_SCOPE_DRIFT", path, line, detail)


def judge(files: Sequence[FileDiff], drawing: dict[str, Any], task: dict[str, Any]) -> list[dict[str, Any]]:
    """用图纸机器块和选定任务判定；不读文件、不改输入，返回有序 findings。"""
    modules, allowed, patterns = _contract(drawing, task)
    imports, findings = _import_declarations(task, patterns)
    for file in files:
        # 重命名同时审查源和目标，不能借重命名绕过 forbidden 或文件属主。
        paths = {file.path}
        if file.previous_path is not None:
            paths.add(file.previous_path)
        for path in sorted(paths):
            finding = _judge_file(file, path, modules, allowed, patterns, imports)
            if finding is not None:
                findings.append(finding)
    return sorted(findings, key=lambda item: (item["path"], item["line"], item["code"], item["detail"]))


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError("参数缺失或无效；用 --help 查看用法")


def _read_input(root: Path, name: str, label: str) -> str:
    try:
        return (root / name).read_text(encoding="utf-8")
    except (OSError, UnicodeError, ValueError):
        raise ValueError(f"{label} 文件无法按 UTF-8 读取") from None


def check(diff_path: str, drawing_path: str, task_id: str, *, root: str = ".") -> list[dict[str, Any]]:
    """EP-05 的只读应用入口；只读传入的两个文件，不扫描工作区。"""
    base = Path(root)
    files = parse_diff(_read_input(base, diff_path, "--diff"))
    drawing, errors = parse_document(_read_input(base, drawing_path, "--drawing"))
    if drawing is None or errors:
        raise ValueError("图纸机器块解析失败")
    tasks = drawing.get("tasks")
    if not isinstance(tasks, list) or not all(isinstance(task, dict) for task in tasks):
        raise ValueError("图纸 tasks 必须是任务对象数组")
    selected = [task for task in tasks if task.get("task_id") == task_id]
    if len(selected) != 1:
        raise ValueError("--task 必须在图纸中唯一存在")
    return judge(files, drawing, selected[0])


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="python -m codist.scope_drift")
    subparsers = parser.add_subparsers(dest="command", required=True, parser_class=_ArgumentParser)
    command = subparsers.add_parser("check")
    command.add_argument("--diff", required=True)
    command.add_argument("--drawing", required=True)
    command.add_argument("--task", required=True)
    command.add_argument("--root", default=".")
    try:
        args = parser.parse_args(argv)
        findings = check(args.diff, args.drawing, args.task, root=args.root)
    except ValueError as exc:
        print(f"scope_drift: 参数/输入错误：{exc}")
        return 3
    for finding in findings:
        print(f"{finding['code']} {finding['path']}:{finding['line']} {finding['detail']}")
        print(f"  fix: {finding['fix']}")
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
