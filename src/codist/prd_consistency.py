"""需求侧一致性：闭集引用必须存在、验收必须可解析（两条都是 warning）。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .codes import CODES, finding
from .ledger_core import EVENT_TYPES

NAME_RE = re.compile(r"`([a-z][a-z0-9_]*\.[a-z][a-z0-9_]*)`")
PRED_RE = re.compile(r"`([a-z][a-z0-9_]*)\(([^`]*)\)`")
CODE_RE = re.compile(r"`(E_[A-Z_]+)`")
MODULE_RE = re.compile(r"-m\s+codist\.([a-z_][a-z0-9_.]*)")
UNITTEST_RE = re.compile(r"-m\s+unittest\b([^&|;\n]*)")
SIZE_RE = re.compile(r"(\d+)\s*类")

PREDICATES = frozenset(
    {"prd_registered", "task_accepted", "milestone_confirmed", "package_installed"}
)
LEDGER_CODES = frozenset(
    {"E_LEDGER_MISSING", "E_SEGMENT_TAMPERED", "E_HEAD_MISMATCH", "E_USAGE", "E_CAPABILITY"}
)
WHITELIST = {"codist.ledger", "codist.prd", "codist.plan", "codist.drawing", "codist.milestones"}


def check_requirement_refs(body: Any, root: str | Path, findings: list[dict[str, str]]) -> None:
    if not isinstance(body, dict):
        return
    _check_names(body, findings)
    _check_acceptance(body, Path(root), findings)


def unreachable_acs(body: Any, root: str | Path) -> list[dict[str, str]]:
    """AC 的 ``verify.cmd`` 解析不到目标的条目（REQ-53 / REQ-64）。

    返回 ``[{ac_id, path, message}]``：注册侧把它当 warning（需求先于实现是常态），
    出图校验与收口把它当 block，并必须点名是哪条 AC。
    """
    if not isinstance(body, dict):
        return []
    items: list[dict[str, str]] = []
    for index, ac in enumerate(body.get("acceptance") or []):
        verify = ac.get("verify") if isinstance(ac, dict) else None
        command = verify.get("cmd") if isinstance(verify, dict) else None
        if not isinstance(command, str):
            continue
        ac_id = ac.get("ac_id") if isinstance(ac.get("ac_id"), str) else f"#{index + 1}"
        path = f"/acceptance/{index}/verify/cmd"
        for module in MODULE_RE.findall(command):
            target = Path(root) / "src" / "codist" / (module.replace(".", "/") + ".py")
            if not target.exists():
                items.append({
                    "ac_id": ac_id,
                    "path": path,
                    "message": f"{ac_id} 的 `-m codist.{module}` 解析不到 src/codist/{module}.py",
                })
        for test in _unittest_targets(command):
            if not test.startswith("tests.") or _test_module_exists(Path(root), test):
                continue
            items.append({
                "ac_id": ac_id,
                "path": path,
                "message": f"{ac_id} 的 unittest 目标 {test} 解析不到对应的测试模块或文件",
            })
    return items


def _texts(body: dict[str, Any]):
    for index, req in enumerate(body.get("requirements") or []):
        if isinstance(req, dict) and isinstance(req.get("statement"), str):
            yield f"/requirements/{index}/statement", req["statement"]
    for index, ac in enumerate(body.get("acceptance") or []):
        if isinstance(ac, dict) and isinstance(ac.get("criterion"), str):
            yield f"/acceptance/{index}/criterion", ac["criterion"]


def _check_names(body: dict[str, Any], findings: list[dict[str, str]]) -> None:
    events = set(EVENT_TYPES)
    seen: set[tuple[str, str]] = set()
    for path, text in _texts(body):
        for name in NAME_RE.findall(text):
            if name in events or name in WHITELIST or (path, name) in seen:
                continue
            seen.add((path, name))
            findings.append(
                finding(
                    "E_REQ_REF_UNKNOWN",
                    path,
                    f"{name} 不在事件闭集里（改成正名，或先在 EVENT_TYPES 里登记）",
                )
            )
        for name, _ in PRED_RE.findall(text):
            if name in PREDICATES or (path, name) in seen:
                continue
            seen.add((path, name))
            findings.append(
                finding(
                    "E_REQ_REF_UNKNOWN",
                    path,
                    f"谓词 {name}(...) 不在 prerequisite 闭集里（{', '.join(sorted(PREDICATES))}）",
                )
            )
        for code in CODE_RE.findall(text):
            if code in CODES or code in LEDGER_CODES or (path, code) in seen:
                continue
            seen.add((path, code))
            findings.append(
                finding(
                    "E_REQ_REF_UNKNOWN",
                    path,
                    f"错误码 {code} 既不在 PRD 码表也不在账本码表里",
                )
            )
    total = len(EVENT_TYPES)
    for index, req in enumerate(body.get("requirements") or []):
        statement = req.get("statement") if isinstance(req, dict) else None
        if not isinstance(statement, str) or "事件" not in statement:
            continue
        for number in SIZE_RE.findall(statement):
            if int(number) != total:
                findings.append(
                    finding(
                        "E_REQ_REF_UNKNOWN",
                        f"/requirements/{index}/statement",
                        f"PRD 说 {number} 类事件，代码闭集是 {total} 类",
                    )
                )


UNITTEST_FLAGS = frozenset(
    {"-v", "--verbose", "-q", "--quiet", "-f", "--failfast", "-c", "--catch", "-b", "--buffer", "--locals"}
)
UNITTEST_VALUE_OPTS = frozenset(
    {"-k", "--durations", "-s", "--start-directory", "-t", "--top-level-directory", "-p", "--pattern"}
)


def _unittest_targets(command: str) -> list[str]:
    """`-m unittest` 后面到命令分隔符之间的**全部**目标。

    旧实现只取第一个无空白 token，`tests.test_a tests.test_b` 里的第二个永远不会被检查；
    第二个版本遇到任何 `-` 开头的 token 就 break，于是 `-m unittest -v tests.test_x` 一个目标
    都解析不出来。现在按 unittest 自己的参数语义走：布尔选项跳过，带值选项连它的参数一起跳过，
    `discover` 是子命令不是目标。
    """
    targets: list[str] = []
    for match in UNITTEST_RE.finditer(command):
        tokens = [token.strip("`\"'") for token in match.group(1).split()]
        position = 0
        while position < len(tokens):
            word = tokens[position]
            position += 1
            if not word or word == "--":
                continue
            if word == "discover":
                break
            if word in UNITTEST_VALUE_OPTS:
                position += 1
                continue
            if word in UNITTEST_FLAGS:
                continue
            if word.startswith("-"):
                continue
            targets.append(word)
    return targets


def _test_module_exists(root: Path, target: str) -> bool:
    """unittest 目标形如 `tests.test_x[.Case[.test_y]]`：某个前缀能落到文件或包即为存在。

    只在**完整目标**上接受包目录：否则 `tests/__init__.py` 会让任何 `tests.*` 都被判成
    存在，缺失的测试文件就永远报不出来（那正是这条检查要抓的东西）。
    """
    parts = [part for part in target.split(".") if part]
    for end in range(len(parts), 1, -1):
        stem = root.joinpath(*parts[:end])
        if stem.with_suffix(".py").is_file():
            return True
        if end == len(parts) and (stem / "__init__.py").is_file():
            return True
    return False


def _check_acceptance(body: dict[str, Any], root: Path, findings: list[dict[str, str]]) -> None:
    """注册侧只报 warning；出图与收口用 :func:`unreachable_acs` 升成 block（REQ-64）。"""
    for item in unreachable_acs(body, root):
        findings.append(finding("E_AC_UNREACHABLE", item["path"], item["message"]))
