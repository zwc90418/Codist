"""图纸体检（``codist.drawing audit``）：按最新规则跑全部语义检查，只读、不注册。

用途是给已注册的老图出“升级前体检单”：``@2``/``@3`` 的图历史上没跑过严判层，
直接读它们的现状并不能回答“升到 ``@4`` 还差什么”。所以 ``audit`` 把 schema 门
按 ``codist/drawing@4`` 打开（**不改图、不写盘**），在内存副本上跑结构、标识、
追溯、架构、接线、步骤、严判、产物闭包与 PRD 一致性检查。

三条边界：

- **只读**：不 append 账本事件、不写 ``drawings/<id>.rev<n>.json``、不改
  ``REGISTRY.json``，也不要求签名（``confirmation`` 是注册门，不是规则门）；
- **不判注册态**：``revision`` 单调性、账本同版本改写、里程碑冻结这些是“能不能
  注册”的判据，不是“图长什么样”的判据，``audit`` 一概不跑——体检单里出现的
  每条 finding 都是图本身要改的；
- **标注 as_if_schema**：输出里同时给 ``schema``（图上声明的）与 ``as_if_schema``
  （本次按哪版规则跑），避免被误读成“这些图历史上违规”。

输出形状：``{drawing, revision, schema, as_if_schema, path, findings:[...]}``。
退出码与 ``check`` 一致：0 没有 block 级 finding / 2 有 / 3 输入或内部错误。
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .drawing import _unreachable_ac_findings, load_referenced_drawings, read_document
from .drawing_checks import run_checks
from .drawing_codes import is_blocking
from .drawing_prd import check_prd_consistency, read_prd_block
from .drawing_registry import load_registry
from .drawing_schema import check_ids, check_structure
from .ledger_store import Ledger
from .prd_registry import load_registry as load_prd_registry

#: 体检用的规则版本：``audit`` 一律按最新 schema 跑，与图上声明的版本无关。
AS_IF_SCHEMA = "codist/drawing@4"


def as_if_block(block: Mapping[str, Any]) -> dict[str, Any]:
    """返回一份 ``schema`` 升到 ``AS_IF_SCHEMA`` 的深拷贝；其余内容一字不动。"""
    copy_block = copy.deepcopy(dict(block))
    copy_block["schema"] = AS_IF_SCHEMA
    return copy_block


def audit_block(
    block: Mapping[str, Any],
    prd_block: Any = None,
    *,
    findings: list[dict[str, str]] | None = None,
    referenced: Mapping[str, dict] | None = None,
    registry_entries: Iterable[dict] | None = None,
    prd_events: Iterable[dict] | None = None,
    prd_entries: Iterable[dict] | None = None,
    artifact_dir: str | Path | None = None,
    root: str | Path = ".",
    strict: bool = True,
) -> list[dict[str, str]]:
    """在内存副本上按 ``AS_IF_SCHEMA`` 跑全部语义检查；不写盘、不判注册态。

    结构错短路（与 ``validate_machine`` 同一口径）：图本身残缺时后面的语义检查
    只会在错数据上产生噪音。传入 ``findings`` 时结果同时追加进去，便于与其他
    检查合并。
    """
    result: list[dict[str, str]] = []
    candidate = as_if_block(block)
    check_structure(candidate, "list", result)
    if not result:
        check_ids(candidate, result)
        run_checks(
            candidate,
            prd_block,
            result,
            referenced_drawings=referenced,
            registry_entries=registry_entries,
        )
        check_prd_consistency(
            candidate,
            prd_block,
            prd_events,
            artifact_dir,
            prd_entries,
            result,
        )
        if strict:
            result.extend(_unreachable_ac_findings(candidate, prd_block, root))
    if findings is not None:
        findings.extend(result)
    return result


def _resolve_path(root: str | Path, target: str) -> Path:
    """``DRW-0001`` / ``drawings/DRW-0001.md`` / 任意 md 路径 → 图纸文件路径。"""
    candidate = Path(target)
    if candidate.suffix == ".md":
        return candidate if candidate.is_absolute() else Path(root) / candidate
    return Path(root) / "drawings" / f"{target}.md"


def _display_path(path: Path, root: str | Path) -> str:
    """报告里的路径：仓库内给相对 POSIX，仓库外给绝对 POSIX（不写机器相关分隔符）。"""
    try:
        return path.resolve().relative_to(Path(root).resolve()).as_posix()
    except (OSError, ValueError):
        return path.as_posix()


def audit_drawing(root: str | Path, target: str, *, strict: bool = True) -> dict[str, Any]:
    """读一份已注册图纸并出体检单。

    ``target`` 可以是 ``DRW-0001``，也可以是 ``drawings/DRW-0001.md`` 或任意路径。
    文件读不到按输入错误抛 ``OSError``；机器块解析失败时 ``findings`` 就是解析错。
    """
    path = _resolve_path(root, target)
    block, parse_findings = read_document(path)
    if block is None:
        return {
            "drawing": Path(target).stem if target else "",
            "revision": None,
            "schema": None,
            "as_if_schema": AS_IF_SCHEMA,
            "path": _display_path(path, root),
            "findings": parse_findings,
        }
    prd_block, prd_findings = read_prd_block(root, block)
    events = Ledger(root).verified_events()
    findings = list(prd_findings) + audit_block(
        block,
        prd_block,
        referenced=load_referenced_drawings(block, root, events),
        registry_entries=load_registry(root),
        prd_events=events,
        prd_entries=load_prd_registry(root),
        artifact_dir=Path(root) / "prd",
        root=root,
        strict=strict,
    )
    return {
        "drawing": block.get("drawing_id") if isinstance(block.get("drawing_id"), str) else "",
        "revision": block.get("revision") if isinstance(block.get("revision"), int) else None,
        "schema": block.get("schema") if isinstance(block.get("schema"), str) else None,
        "as_if_schema": AS_IF_SCHEMA,
        "path": _display_path(path, root),
        "findings": findings,
    }


def audit_exit_code(findings: Sequence[Mapping[str, str]]) -> int:
    """0 = 没有 block 级 finding；2 = 有（与 ``check`` 的拒绝口径一致）。"""
    return 2 if is_blocking([dict(item) for item in findings]) else 0


def print_report(report: Mapping[str, Any], as_json: bool) -> None:
    """``--json`` 原样输出报告；否则打一行摘要 + 每条 finding。"""
    if as_json:
        print(json.dumps(dict(report), ensure_ascii=False, indent=2))
        return
    findings = list(report.get("findings") or ())
    print(
        f"{report.get('drawing')} rev{report.get('revision')} "
        f"schema={report.get('schema')}（按 {report.get('as_if_schema')} 体检）"
    )
    if not findings:
        print("pass：0 findings")
        return
    codes = {item["code"] for item in findings}
    print(f"findings：{len(findings)} 条，{len(codes)} 种码")
    for item in findings:
        print(f"{item['code']} {item['path']}: {item['message']}")


__all__ = [
    "AS_IF_SCHEMA",
    "as_if_block",
    "audit_block",
    "audit_drawing",
    "audit_exit_code",
    "print_report",
]
