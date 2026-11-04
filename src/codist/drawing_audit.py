"""图纸体检（``codist.drawing audit``）：按体检规则版本跑语义检查，只读、不注册。

用途是给已注册的老图出“升级前体检单”：``@1``–``@4`` 的图历史上没跑过严判层，
直接读它们的现状并不能回答“升到 ``@5`` 还差什么”。所以 ``audit`` 把**版本门**
按体检规则版本打开（块本身与 ``drawing_hash`` 一字不动）：``@1``–``@4`` 按
``codist/drawing@5``，``@5`` 按 ``@5``，``@6`` 按 ``@6``（会跑 ARCH pin 门），
跑结构、标识、装配（声明闭集 / 八问 / 裁决记录 / 关系层）、语义（追溯 / 架构 /
接线 / 步骤 / 严判 / 产物闭包 / ARCH pin）、PRD 一致性检查。

三条边界：

- **只读**：不 append 账本事件、不写 ``drawings/<id>.rev<n>.json``、不改
  ``REGISTRY.json``，也不要求签名（``confirmation`` 是注册门，不是规则门）；
- **只排除注册态**：``revision`` 单调性、账本同版本改写、里程碑前置/冻结、
  scope 与该图 milestone 的划分、属主物化（``OWNERS``）、dry-run 与首次注册必须
  ``@5`` —— 这些是“能不能注册”的判据，不是“图长什么样”的判据，``audit`` 不跑；
  其余装配层检查（``declarations`` / ``checklist`` / ``decision`` /
  ``drawing_relations``）照跑，所以 ``audit`` 的 0 **不等于**注册一定过（见
  ``tests/test_drawing_audit.py`` 的逐类对照测试）；
- **标注 as_if_schema**：输出里同时给 ``schema``（图上声明的）与 ``as_if_schema``
  （本次按哪版规则跑），避免被误读成“这些图历史上违规”。

输出形状：``{drawing, revision, schema, as_if_schema, path, findings:[...]}``。
退出码与 ``check`` 一致：0 没有 block 级 finding / 2 有 / 3 输入或内部错误。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .drawing import (
    CheckModule,
    _unreachable_ac_findings,
    load_checker,
    load_milestone_ranks,
    load_referenced_drawings,
    load_registered_entrypoints,
    read_document,
    test_target_resolver,
)
from .drawing_checks import run_checks
from .drawing_codes import is_blocking
from .declarations import LATEST_SCHEMA, schema_version
from .drawing_prd import check_prd_consistency, read_prd_block
from .drawing_registry import load_registry
from .drawing_schema import check_ids, check_structure
from .ledger_store import Ledger
from .prd_registry import load_registry as load_prd_registry

#: 体检的**最低**规则版本：``@1``–``@4`` 老图按 ``@5`` 打开版本门（升级前体检）；
#: ``@5`` 仍按 ``@5``；``@6`` 按 ``@6``（会跑 ARCH pin 门）。``as_if_schema`` 如实输出。
AS_IF_SCHEMA = "codist/drawing@5"
AS_IF_VERSION = 5


def audit_version(block: Mapping[str, Any]) -> int:
    """本次体检按哪版规则跑：老图抬到 ``@5``，``@6`` 按 ``@6``；未知版本按 ``@5``。"""
    declared = schema_version(block.get("schema"))
    if declared is None or declared < AS_IF_VERSION:
        return AS_IF_VERSION
    return min(declared, LATEST_SCHEMA)


def audit_schema(block: Mapping[str, Any]) -> str:
    return f"codist/drawing@{audit_version(block)}"

#: 装配层里**属于图本身**的检查器；注册态的那两个（``prd_revision`` 里程碑门、
#: ``ownership`` 属主物化）不在体检范围。与 ``drawing.CHECK_MODULES`` 的差集要
#: 在测试里锁住，避免以后新增检查器时悄悄漏检（codex round8 P1）。
AUDIT_CHECK_MODULES: tuple[CheckModule, ...] = (
    CheckModule("declarations", "check"),
    CheckModule("checklist", "check"),
    CheckModule("decision", "check"),
    CheckModule("drawing_relations", "check_relations"),
)


def audit_block(
    block: Mapping[str, Any],
    prd_block: Any = None,
    *,
    findings: list[dict[str, str]] | None = None,
    prd_versions: Iterable[int] | None = None,
    referenced: Mapping[str, dict] | None = None,
    registry_entries: Iterable[dict] | None = None,
    registered_entrypoints: Iterable[Mapping[str, Any]] | None = None,
    milestone_ranks: Mapping[str, int] | None = None,
    prd_events: Iterable[dict] | None = None,
    prd_entries: Iterable[dict] | None = None,
    artifact_dir: str | Path | None = None,
    root: str | Path = ".",
    strict: bool = True,
    resolve_target: Any = None,
) -> list[dict[str, str]]:
    """按体检规则版本（``audit_version``）跑语义检查；不写盘、不判注册态、不改块。

    结构错短路（与 ``validate_machine`` 同一口径）：图本身残缺时后面的语义检查
    只会在错数据上产生噪音。传入 ``findings`` 时结果同时追加进去，便于与其他
    检查合并。``prd_versions`` 是 PRD 已登记版本集合（判 ``prd_registered(PRD,N)``
    是否真实，缺了会把历史版本误报成不真实）。``resolve_target`` 由
    :func:`codist.drawing.test_target_resolver` 提供（discover 覆盖判定要真实来源
    文件）；不传时 discover 覆盖一律不认。

    **预期检查器缺失直接报错**（不静默跳过）：体检少跑一个检查器却给出一份干净
    报告，比拒绝更糟（codex round8b P1）。
    """
    result: list[dict[str, str]] = []
    version = audit_version(block)
    check_structure(block, "list", result, as_if_version=version)
    if not result:
        check_ids(block, result)
        for spec in AUDIT_CHECK_MODULES:
            function = load_checker(spec)
            if function is None:
                raise RuntimeError(
                    f"体检需要的检查器 {spec.module}.{spec.attr} 加载不到；"
                    "拒绝给一份“少了检查”的干净报告"
                )
            if spec.module == "declarations":
                function(block, result, root, as_if_version=version)
            else:
                function(block, result, root)
        run_checks(
            block,
            prd_block,
            result,
            prd_versions=set(prd_versions or ()),
            referenced_drawings=referenced,
            registry_entries=registry_entries,
            registered_entrypoints=registered_entrypoints,
            milestone_ranks=milestone_ranks,
            ledger_events=prd_events,
            as_if_version=version,
            resolve_target=resolve_target,
            root=root,
        )
        check_prd_consistency(
            block,
            prd_block,
            prd_events,
            artifact_dir,
            prd_entries,
            result,
        )
        if strict:
            result.extend(_unreachable_ac_findings(block, prd_block, root))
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
    prd_registry = load_prd_registry(root)
    prd_versions = {
        entry.get("revision")
        for entry in (prd_registry or ())
        if isinstance(entry, dict) and isinstance(entry.get("revision"), int)
    }
    findings = list(prd_findings) + audit_block(
        block,
        prd_block,
        prd_versions=prd_versions,
        referenced=load_referenced_drawings(block, root, events),
        registry_entries=load_registry(root),
        registered_entrypoints=load_registered_entrypoints(
            root, events, exclude_drawing_id=block.get("drawing_id")
        ),
        milestone_ranks=load_milestone_ranks(root),
        prd_events=events,
        prd_entries=prd_registry,
        artifact_dir=Path(root) / "prd",
        root=root,
        strict=strict,
        resolve_target=test_target_resolver(root),
    )
    return {
        "drawing": block.get("drawing_id") if isinstance(block.get("drawing_id"), str) else "",
        "revision": block.get("revision") if isinstance(block.get("revision"), int) else None,
        "schema": block.get("schema") if isinstance(block.get("schema"), str) else None,
        "as_if_schema": audit_schema(block),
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
    "AS_IF_VERSION",
    "AUDIT_CHECK_MODULES",
    "audit_block",
    "audit_drawing",
    "audit_exit_code",
    "audit_schema",
    "audit_version",
    "print_report",
]
