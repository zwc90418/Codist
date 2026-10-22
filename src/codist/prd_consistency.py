"""需求侧一致性：闭集引用必须存在、验收必须可解析（两条都是 warning）。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .codes import CODES, finding
from .ledger import EVENT_TYPES

NAME_RE = re.compile(r"`([a-z][a-z0-9_]*\.[a-z][a-z0-9_]*)`")
PRED_RE = re.compile(r"`([a-z][a-z0-9_]*)\(([^`]*)\)`")
CODE_RE = re.compile(r"`(E_[A-Z_]+)`")
MODULE_RE = re.compile(r"-m\s+codist\.([a-z_][a-z0-9_.]*)")
TEST_RE = re.compile(r"-m\s+unittest\s+([^\"\s`]+)")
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


def _check_acceptance(body: dict[str, Any], root: Path, findings: list[dict[str, str]]) -> None:
    for index, ac in enumerate(body.get("acceptance") or []):
        verify = ac.get("verify") if isinstance(ac, dict) else None
        command = verify.get("cmd") if isinstance(verify, dict) else None
        if not isinstance(command, str):
            continue
        path = f"/acceptance/{index}/verify/cmd"
        for module in MODULE_RE.findall(command):
            target = root / "src" / "codist" / (module.replace(".", "/") + ".py")
            if not target.exists():
                findings.append(
                    finding(
                        "E_AC_UNREACHABLE",
                        path,
                        f"{command} 解析不到模块 src/codist/{module}.py",
                    )
                )
        for group in TEST_RE.findall(command):
            for test in group.split():
                if not test.startswith("tests."):
                    continue
                target = root / (test.replace(".", "/") + ".py")
                if not target.exists():
                    findings.append(
                        finding(
                            "E_AC_UNREACHABLE",
                            path,
                            f"{command} 解析不到 {test.replace('.', '/')}.py",
                        )
                    )
