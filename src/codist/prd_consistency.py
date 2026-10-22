"""需求侧一致性：闭集引用必须存在、验收必须可解析（两条都是 warning）。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .codes import finding
from .ledger import EVENT_TYPES

EVENT_RE = re.compile(r"`([a-z][a-z0-9_]*\.[a-z][a-z0-9_]*)`")
MODULE_RE = re.compile(r"-m\s+codist\.([a-z_][a-z0-9_.]*)")
TEST_RE = re.compile(r"-m\s+unittest\s+(tests\.[a-z_][a-z0-9_.]*)")
SIZE_RE = re.compile(r"(\d+)\s*类")

PREDICATES = ("prd_registered", "task_accepted", "milestone_confirmed")
WHITELIST = {"codist.ledger", "codist.prd", "codist.plan", "codist.drawing", "codist.milestones"}


def check_requirement_refs(body: Any, root: str | Path, findings: list[dict[str, str]]) -> None:
    if not isinstance(body, dict):
        return
    _check_event_refs(body, findings)
    _check_acceptance(body, Path(root), findings)


def _check_event_refs(body: dict[str, Any], findings: list[dict[str, str]]) -> None:
    known = set(EVENT_TYPES)
    seen: set[str] = set()
    for index, req in enumerate(body.get("requirements") or []):
        statement = req.get("statement") if isinstance(req, dict) else None
        if not isinstance(statement, str):
            continue
        for name in EVENT_RE.findall(statement):
            if name in known or name in WHITELIST or name in seen:
                continue
            seen.add(name)
            findings.append(
                finding(
                    "E_REQ_REF_UNKNOWN",
                    f"/requirements/{index}/statement",
                    f"{name} 不在事件闭集里（要么改成闭集里的名字，要么先在能力表与 EVENT_TYPES 里登记）",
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
                        f"PRD 说 {number} 类事件，代码闭集是 {total} 类；两边必须一致",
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
            if module == "unittest":
                continue
            target = root / "src" / "codist" / (module.replace(".", "/") + ".py")
            if not target.exists():
                findings.append(
                    finding(
                        "E_AC_UNREACHABLE",
                        path,
                        f"{command} 解析不到模块 src/codist/{module}.py；指向已存在的模块，或先交付它",
                    )
                )
        for test in TEST_RE.findall(command):
            target = root / (test.replace(".", "/") + ".py")
            if not target.exists():
                findings.append(
                    finding(
                        "E_AC_UNREACHABLE",
                        path,
                        f"{command} 解析不到 {test.replace('.', '/')}.py；这条验收暂时没有收据，评审要处置",
                    )
                )
