"""评估器（REQ-68 / AC-87；DRW-0013 / T03–T06）。

只读已存在的产物（PRD、图纸、里程碑表、显式基线），**不**读工作树、**不**调生成器、
**不**取墙钟。输出确定性 JSON：键排序、无时间戳、LF、UTF-8 无 BOM，包含机器通过率、
逐条失败与 ``review.pending[]``（机器判不了、必须留给评审的条目）。

退出码：

- ``0``：已出报告（有差距也是 0；它是差距度量工具，不是门禁）；
- ``2``：输入记录/产物根不合法（缺必需输入、评审记录缺段/不可解析、坏记录）；
- ``3``：用法或内部错误（沿用 ``_ArgumentParser``，参数错不占 2）。

``--record`` 与 ``--root`` 都按仓库相对 POSIX 路径解析（各自相对进程 cwd，不相对彼此）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from .canonical import content_hash, prd_hash
from .checklist import (
    CAPABILITY_DISPOSITIONS,
    load_baseline,
    review_record_arch_fit,
    review_record_atomicity,
    review_record_blind_extraction,
    review_record_capabilities,
)
from .drawing_codes import DRAWING_CODES
from .drawing_parse import parse_document as parse_drawing_document
from .drawing_prd import read_prd_block
from .drawing_schema import is_dict, is_int, is_str
from .prd_consistency import EXTRACTION_DISPOSITIONS
from .prd_duplicates import atomicity_candidates, extraction_diff, near
from .prd_parse import parse_document as parse_prd_document

REPORT_SCHEMA = "codist/evaluate@1"
RECORD_SCHEMA = "codist/prd-review@1"
PLAN_PATH = "docs/plan.milestones.json"
REQUIRED_INPUTS = ("prd", "drawings", PLAN_PATH, "docs/capability-baseline.json")


class InputError(RuntimeError):
    """输入记录/产物根不合法；命令行按退 2 处理（不是内部错误）。"""


def _read_prd(base: Path) -> dict[str, Any]:
    prd_dir = base / "prd"
    if not prd_dir.is_dir():
        raise InputError("产物根缺 prd/ 目录")
    for path in sorted(prd_dir.glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise InputError(f"{path.name} 无法读取：{exc}") from exc
        block, findings = parse_prd_document(text)
        if block is not None and not findings:
            return block
    raise InputError("prd/ 下没有可解析的 codist-prd 机器块")


def _read_drawings(base: Path) -> list[dict[str, Any]]:
    """逐份解析 ``drawings/DRW-*.md``；**任何一份坏掉都是输入不合法（退 2）**。

    旧实现把解析失败的图静默跳过，仍能报 100%；那会让坏图变成“不存在”。现在错误
    点名文件与解析 finding，调用方无法把“少了一张图”当成通过。
    """
    directory = base / "drawings"
    if not directory.is_dir():
        raise InputError("产物根缺 drawings/ 目录")
    blocks: list[dict[str, Any]] = []
    for path in sorted(directory.glob("DRW-*.md")):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise InputError(f"{path.name} 无法读取：{exc}") from exc
        block, findings = parse_drawing_document(text)
        if block is None or findings:
            detail = "；".join(
                f"{item.get('code')} {item.get('path')}: {item.get('message')}"
                for item in findings[:3]
            ) or "机器块不可解析"
            raise InputError(f"{path.name} 解析失败：{detail}")
        blocks.append(block)
    if not blocks:
        raise InputError("drawings/ 下没有可解析的 codist-drawing 机器块")
    return blocks


def _read_plan(base: Path) -> list[dict[str, Any]]:
    path = base / PLAN_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"读不到或读不懂 {PLAN_PATH}：{exc}") from exc
    milestones = data.get("milestones") if is_dict(data) else None
    if not isinstance(milestones, list) or not milestones:
        raise InputError(f"{PLAN_PATH} 的 milestones 必须是非空数组")
    rows = [item for item in milestones if is_dict(item) and is_str(item.get("id"))]
    if len(rows) != len(milestones):
        raise InputError(f"{PLAN_PATH} 的每个里程碑都必须有字符串 id")
    return rows


def _read_baseline(base: Path) -> list[dict[str, Any]]:
    items, error = load_baseline(base)
    if items is None:
        raise InputError(error)
    if not items:
        raise InputError("docs/capability-baseline.json 的 items 是空数组")
    return items


def _load_record(path: Path) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"评审记录 {path.name} 无法读取：{exc}") from exc
    try:
        record = json.loads(text)
    except ValueError as exc:
        raise InputError(f"评审记录 {path.name} 不是合法 JSON：{exc}") from exc
    if not is_dict(record):
        raise InputError(f"评审记录 {path.name} 必须是 JSON 对象")
    return record


def _prd_registration_event(
    root: Path, prd_id: Any, revision: Any
) -> dict[str, Any] | None:
    from .ledger_store import Ledger, LedgerError

    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError, ValueError, RuntimeError):
        return None
    for event in events:
        payload = event.get("payload") if is_dict(event) else None
        if (is_dict(event) and event.get("type") == "prd.registered"
                and is_dict(payload) and payload.get("prd_id") == prd_id
                and payload.get("revision") == revision):
            return event
    return None


def _prd_is_registered(root: Path, prd_id: Any, revision: Any) -> bool:
    from .prd_registry import load_registry as load_prd_registry

    try:
        entries = load_prd_registry(root)
    except (RuntimeError, OSError, ValueError):
        entries = []
    if any(
        is_dict(entry) and entry.get("prd_id") == prd_id
        and entry.get("revision") == revision
        for entry in entries
    ):
        return True
    return _prd_registration_event(root, prd_id, revision) is not None


def _prd_registration_at(root: Path, prd_id: Any, revision: Any) -> str | None:
    """该 ``(prd_id, rev)`` 的注册时刻：先读 ``prd/REGISTRY.json``，再读账本顶层 ``at``。"""
    from .prd_registry import load_registry as load_prd_registry

    try:
        entries = load_prd_registry(root)
    except (RuntimeError, OSError, ValueError):
        entries = []
    for entry in entries:
        if (is_dict(entry) and entry.get("prd_id") == prd_id
                and entry.get("revision") == revision
                and is_str(entry.get("at"))):
            return entry["at"]
    event = _prd_registration_event(root, prd_id, revision)
    if event is None:
        return None
    if is_str(event.get("at")):
        return event["at"]
    payload = event.get("payload")
    return payload.get("at") if is_dict(payload) and is_str(payload.get("at")) else None


def _architecture_sets(drawings: list[dict[str, Any]]) -> tuple[set[str], set[str], set[str]]:
    """从图纸声明的 architecture 里取模块/层闭集，加上两张码表。"""
    from .codes import CODES

    modules: set[str] = set()
    layers: set[str] = set()
    for block in drawings:
        arch = block.get("architecture")
        if not is_dict(arch):
            continue
        for item in arch.get("modules") or []:
            if is_dict(item) and is_str(item.get("id")):
                modules.add(item["id"])
            elif is_dict(item) and is_str(item.get("path_prefix")):
                modules.add(str(item["path_prefix"]).rsplit("/", 1)[-1].removesuffix(".py"))
        for item in arch.get("layers") or []:
            if is_dict(item) and is_str(item.get("id")):
                layers.add(item["id"])
    codes = set(CODES) | set(DRAWING_CODES)
    return modules, layers, codes


def review_gate_atomicity(
    record: dict[str, Any], requirements: list[dict[str, Any]]
) -> list[dict[str, str]]:
    """REQ-78 的评估器包装：先由机器生成候选，再交给 ``checklist`` 判结论。

    注册口（``prd_revision.review_gate``）与报告口（``run_chain``）都调用本函数，
    两条路径不会各写一套候选生成。
    """
    return review_record_atomicity(record, atomicity_candidates(requirements))


def review_gate_architecture(
    record: dict[str, Any],
    requirements: list[dict[str, Any]],
    drawings: list[dict[str, Any]],
) -> dict[str, Any]:
    """REQ-79/89 的评估器包装：架构契合 warning + 每条 REQ 的 rules[] + 非专家问答。

    ``fit_findings`` 只产生 ``severity=warn`` 的引用告警，不进入阻断 findings；它们
    单独放在返回的 ``warnings`` 里，报告可见但不会把缺规则/结论的拒绝掩盖掉。
    """
    from .arch_review import fit_findings, minimal_mode, novice_choice

    req_ids = [
        item["req_id"] for item in requirements
        if is_dict(item) and is_str(item.get("req_id"))
    ]
    modules, layers, codes = _architecture_sets(drawings)
    warnings = fit_findings(requirements, modules, layers, codes)
    findings = review_record_arch_fit(record, req_ids)
    novice = record.get("architecture_novice")
    findings.extend(novice_choice(novice))
    findings.extend(minimal_mode(novice))
    return {"findings": findings, "warnings": warnings}


def review_gate_capabilities(
    record: dict[str, Any],
    drawings: list[dict[str, Any]],
    *,
    registered: bool = False,
    registration_at: str | None = None,
) -> dict[str, Any]:
    """REQ-80/81 的评估器包装：中间能力归宿、独立抽取复核与差异复算。

    ``produced`` 从**真实图纸**的 ``produces[]`` / infrastructure 索引派生，绝不再拿
    评审记录自己的 ``capabilities[]`` 当生产者（那会让记录自证）。记录带
    ``extractions{first,second}`` 时调用 :func:`prd_duplicates.extraction_diff` 复算，
    报告里的 ``extraction_diff`` 是同一份确定性结果。
    """
    produced = _produced(drawings)
    findings = review_record_capabilities(record, produced)
    findings.extend(review_record_blind_extraction(
        record, registered=registered, registration_at=registration_at
    ))
    segment = record.get("blind_extraction")
    extractions = segment.get("extractions") if is_dict(segment) else None
    diff = None
    if is_dict(extractions) and isinstance(extractions.get("first"), (dict, list)) \
            and isinstance(extractions.get("second"), (dict, list)):
        diff = extraction_diff(extractions["first"], extractions["second"])
    return {"findings": findings, "produced": sorted(produced), "extraction_diff": diff}


def _record_findings(
    record: dict[str, Any],
    prd: dict[str, Any],
    drawings: list[dict[str, Any]],
    root: Path,
) -> tuple[list[dict[str, str]], list[dict[str, str]], dict[str, Any]]:
    """一条记录的全部形状判定；返回 ``(findings, fit_warnings, capability_gate)``。

    findings 非空即「输入记录不合法」（退 2）。三个 gate 包装函数由本函数调用，
    因而每条报告路径都会真实走到 atomicity / architecture / capabilities。
    """
    findings: list[dict[str, str]] = []
    artifact = record.get("artifact")
    prd_id, revision = prd.get("prd_id"), prd.get("revision")
    if not is_dict(artifact):
        findings.append({
            "code": "E_FIELD_MISSING", "path": "/artifact",
            "message": "REQ-78/79/80/81：评审记录缺 artifact{kind,id,rev,hash}",
        })
    else:
        if artifact.get("id") != prd_id or artifact.get("rev") != revision:
            findings.append({
                "code": "E_DECISION_INCOMPLETE", "path": "/artifact",
                "message": (f"评审记录覆盖 {artifact.get('id')} rev{artifact.get('rev')}，"
                            f"与产物 {prd_id} rev{revision} 不一致"),
            })
        if artifact.get("hash") != prd_hash(prd):
            findings.append({
                "code": "E_PRD_HASH_MISMATCH", "path": "/artifact/hash",
                "message": "评审记录的 artifact.hash 必须等于 PRD 机器块重算值",
            })
    reviewer = record.get("reviewer")
    if not is_dict(reviewer):
        findings.append({
            "code": "E_FIELD_MISSING", "path": "/reviewer",
            "message": "REQ-81：缺 reviewer 段（by / read_prd / read_first_extraction）",
        })
    else:
        for key in ("read_prd", "read_first_extraction"):
            if reviewer.get(key) is not False:
                findings.append({
                    "code": "E_DECISION_MISSING", "path": f"/reviewer/{key}",
                    "message": "REQ-81：reviewer 必须声明未读 PRD 与首次抽取结果（false）",
                })
    requirements = prd.get("requirements") if isinstance(prd.get("requirements"), list) else []
    findings.extend(review_gate_atomicity(record, requirements))
    architecture = review_gate_architecture(record, requirements, drawings)
    findings.extend(architecture["findings"])
    registration_at = _prd_registration_at(root, prd_id, revision)
    registered = _prd_is_registered(root, prd_id, revision)
    capabilities = review_gate_capabilities(
        record, drawings, registered=registered,
        registration_at=registration_at,
    )
    findings.extend(capabilities["findings"])
    return findings, architecture["warnings"], capabilities


def _produced(drawings: list[dict[str, Any]]) -> set[str]:
    names: set[str] = set()
    for block in drawings:
        for task in block.get("tasks") or []:
            if not is_dict(task):
                continue
            for key in ("produces", "deliverables"):
                for item in task.get(key) or []:
                    if not is_dict(item):
                        continue
                    produced = item.get("produces") if key == "deliverables" else item
                    for row in produced if isinstance(produced, list) else []:
                        if is_dict(row):
                            for field in ("id", "name", "ref"):
                                if is_str(row.get(field)):
                                    names.add(row[field])
                    infra = item.get("infrastructure")
                    if is_dict(infra) and is_str(infra.get("capability")):
                        names.add(infra["capability"])
    return names


def _machine_checks(
    prd: dict[str, Any], drawings: list[dict[str, Any]], milestones: list[dict[str, Any]],
    baseline: list[dict[str, Any]], root: Path,
) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"id": name, "status": "pass" if passed else "fail", "detail": detail})

    add("prd.machine_block", True,
        f"{prd.get('prd_id')} rev{prd.get('revision')} 机器块可解析")
    reqs = [item for item in prd.get("requirements") or [] if is_dict(item)]
    acs = [item for item in prd.get("acceptance") or [] if is_dict(item)]
    ac_ids = {item["ac_id"] for item in acs if is_str(item.get("ac_id"))}
    req_ids = {item["req_id"] for item in reqs if is_str(item.get("req_id"))}
    links_ok = True
    detail = "REQ 与 AC 双向引用齐全"
    for req in reqs:
        refs = req.get("acceptance")
        if not isinstance(refs, list) or not refs or any(ref not in ac_ids for ref in refs
                                                         if is_str(ref)):
            links_ok = False
            detail = f"{req.get('req_id')} 的 acceptance 指不到已定义 AC"
            break
    if links_ok:
        referenced = {ref for req in reqs for ref in req.get("acceptance") or []
                      if is_str(ref)}
        if ac_ids - referenced:
            links_ok = False
            detail = f"未被任何 REQ 认领的 AC：{', '.join(sorted(ac_ids - referenced))}"
    add("prd.req_ac_links", links_ok, detail)

    add("drawing.present", bool(drawings), f"{len(drawings)} 张图可解析")
    tasks_ok = True
    tasks_detail = "每张图至少有一个任务"
    for block in drawings:
        tasks = block.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            tasks_ok = False
            tasks_detail = f"{block.get('drawing_id')} 的 tasks 为空；合法输入也不得报 100%"
            break
    add("drawing.tasks", tasks_ok, tasks_detail)
    plan_ok = True
    plan_detail = "图纸的 milestone 都在已确认划分里"
    milestone_ids = {item["id"] for item in milestones}
    for block in drawings:
        if block.get("milestone") not in milestone_ids:
            plan_ok = False
            plan_detail = f"{block.get('drawing_id')} 的 milestone 不在计划里"
            break
    add("drawing.milestone_known", plan_ok, plan_detail)

    pin_ok = True
    pin_detail = "图纸的 prd 钉版本可读且 hash 一致"
    for block in drawings:
        pin = block.get("prd")
        if not is_dict(pin):
            pin_ok = False
            pin_detail = f"{block.get('drawing_id')} 缺 prd pin"
            break
        pinned, findings = read_prd_block(root, block)
        if pinned is None or findings:
            pin_ok = False
            pin_detail = f"{block.get('drawing_id')} 钉住的 PRD 版本读不到"
            break
        if pin.get("hash") != prd_hash(pinned):
            pin_ok = False
            pin_detail = f"{block.get('drawing_id')} 的 prd.hash 与产物不符"
            break
    add("drawing.prd_pin", pin_ok, pin_detail)

    scope_ok = True
    scope_detail = "图纸 scope 的 REQ/AC 都在 PRD 里"
    for block in drawings:
        scope = block.get("scope")
        if not is_dict(scope):
            scope_ok = False
            scope_detail = f"{block.get('drawing_id')} 缺 scope"
            break
        for key, known in (("req_refs", req_ids), ("ac_refs", ac_ids)):
            refs = scope.get(key)
            if not isinstance(refs, list) or any(ref not in known for ref in refs):
                scope_ok = False
                scope_detail = f"{block.get('drawing_id')} 的 scope.{key} 指不到 PRD 条目"
                break
        if not scope_ok:
            break
    add("drawing.scope_refs", scope_ok, scope_detail)

    baseline_ok = bool(baseline) and all(
        is_str(item.get("capability")) and is_str(item.get("owner")) and is_str(item.get("due"))
        for item in baseline
    )
    add("baseline.entries", baseline_ok,
        f"显式基线 {len(baseline)} 条，每条带 owner/due" if baseline_ok else "基线条目缺 capability/owner/due")
    return checks


def machine_pass_rate(checks: list[dict[str, Any]]) -> dict[str, Any]:
    """机器项通过率；没有机器项时通过率记 0（不许把空集当全绿）。"""
    total = len(checks)
    passed = sum(1 for item in checks if item.get("status") == "pass")
    return {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate": (passed / total) if total else 0.0,
    }


def _pending(
    prd: dict[str, Any],
    record: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    requirements = prd.get("requirements") if isinstance(prd.get("requirements"), list) else []
    items: list[dict[str, Any]] = []

    def add(identity: str, kind: str, refs: list[str], reason: str) -> None:
        items.append({"id": identity, "kind": kind, "refs": sorted(refs), "reason": reason})

    for finding in near(requirements):
        refs = [finding["path"].rsplit("/", 1)[-1]]
        message = finding["message"]
        other = message.split("与 ", 1)[-1].split(" 近似", 1)[0]
        refs.append(other)
        add(f"near-duplicate:{':'.join(sorted(refs))}", "merge_decision", refs,
            "近似重复必须由评审给「合并/保留」结论，机器不判")

    concluded: set[str] = set()
    if isinstance(record, dict) and is_dict(record.get("atomicity")):
        for row in record["atomicity"].get("candidates") or []:
            if is_dict(row) and is_str(row.get("req_id")) and is_str(row.get("conclusion")):
                concluded.add(row["req_id"])
    for candidate in atomicity_candidates(requirements):
        if candidate["req_id"] in concluded:
            continue
        add(f"atomicity:{candidate['req_id']}", "atomicity",
            [candidate["req_id"]],
            f"机器候选信号：{', '.join(candidate['signals'])}；必须由评审给拆分/合并结论")

    if isinstance(record, dict):
        for row in record.get("capabilities") or []:
            if not is_dict(row):
                continue
            disposition = row.get("disposition")
            identity = row.get("id") or row.get("name") or "capability"
            if disposition in ("new_req", "merge"):
                add(f"capability:{identity}", "capability_disposition",
                    [str(identity), str(row.get("ref") or "")],
                    f"归宿 {disposition} 需在后续 REQ/图中兑现")
        verdicts: list[Any] = []
        if is_dict(record.get("architecture")):
            raw = record["architecture"].get("verdicts")
            if isinstance(raw, list):
                verdicts = raw
        for row in verdicts:
            if is_dict(row) and row.get("conclusion") == "rejected":
                debt = row.get("debt") if is_dict(row.get("debt")) else {}
                add(f"architecture-debt:{row.get('req_id')}", "architecture_debt",
                    [str(row.get("req_id")), str(debt.get("owner") or "")],
                    "架构驳回后的欠账要有人与到期条件")
        extraction = record.get("blind_extraction")
        if is_dict(extraction):
            for index, row in enumerate(extraction.get("diff") or []):
                if not is_dict(row):
                    continue
                disposition = row.get("disposition")
                if disposition not in EXTRACTION_DISPOSITIONS:
                    add(f"blind-extraction:{row.get('anchor') or index}", "blind_extraction",
                        [str(row.get("anchor") or index)],
                        "独立抽取的差异还没按闭集处置完：只能是 "
                        + " / ".join(EXTRACTION_DISPOSITIONS))
        novice = record.get("architecture_novice")
        if is_dict(novice) and novice.get("unknown_answer") is True:
            for index, row in enumerate(novice.get("assumptions") or []):
                if is_dict(row):
                    add(f"novice-assumption:{index}", "novice_assumption",
                        [str(row.get("assumption") or index)],
                        "用户说不知道时落的默认假设要写推翻条件")
    return sorted(items, key=lambda item: (item["kind"], item["id"]))


def run_chain(root: str | Path = ".", record_path: str | Path | None = None) -> dict[str, Any]:
    """只读跑完整链路，返回确定性报告（不写盘、不取墙钟）。"""
    base = Path(root)
    if not base.is_dir():
        raise InputError(f"产物根不存在或不是目录：{root}")
    prd = _read_prd(base)
    drawings = _read_drawings(base)
    milestones = _read_plan(base)
    baseline = _read_baseline(base)
    checks = _machine_checks(prd, drawings, milestones, baseline, base)
    record: dict[str, Any] | None = None
    warnings: list[dict[str, str]] = []
    gate: dict[str, Any] | None = None
    if record_path is not None:
        record = _load_record(Path(record_path))
        findings, warnings, gate = _record_findings(record, prd, drawings, base)
        if findings:
            detail = "；".join(
                f"{item.get('code')} {item.get('path')}: {item.get('message')}"
                for item in findings
            )
            raise InputError(f"评审记录不合法（{detail}）")
    report: dict[str, Any] = {
        "schema": REPORT_SCHEMA,
        "inputs": {
            "prd": {
                "id": prd.get("prd_id"),
                "rev": prd.get("revision"),
                "hash": prd_hash(prd),
            },
            "drawings": [
                {"id": block.get("drawing_id"), "rev": block.get("revision"),
                 "hash": content_hash(block)}
                for block in drawings
            ],
            "milestones": sorted(item["id"] for item in milestones),
            "baseline": {"schema": "frozen", "total": len(baseline),
                         "hash": content_hash(baseline)},
        },
        "machine": {"checks": checks, **machine_pass_rate(checks)},
        "review": {
            "record": record is not None,
            "atomicity": _section(record, "atomicity"),
            "architecture": _section(record, "architecture"),
            "capabilities": list(record.get("capabilities") or []) if isinstance(record, dict) else [],
            "blind_extraction": _section(record, "blind_extraction"),
            "novice": _section(record, "architecture_novice"),
            "architecture_warnings": warnings,
            "capability_producers": gate["produced"] if isinstance(gate, dict) else [],
            "extraction_diff": gate["extraction_diff"] if isinstance(gate, dict) else None,
            "pending": _pending(prd, record),
        },
    }
    return report


def _section(record: dict[str, Any] | None, key: str) -> Any:
    if not isinstance(record, dict):
        return None
    value = record.get(key)
    return value if isinstance(value, (dict, list)) else None


def report_json(report: dict[str, Any]) -> str:
    """确定性 JSON：键排序、无时间戳、LF 结尾、UTF-8 无 BOM。"""
    return json.dumps(
        report, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False
    ) + "\n"


class _ArgumentParser(argparse.ArgumentParser):
    """用法错误返回 3，不占用 2（2 表示输入记录/产物根不合法）。"""

    def error(self, message: str) -> None:  # pragma: no cover - argparse 调用
        raise ValueError(message)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="{python} -m codist.evaluate")
    parser.add_argument("--root", default=".", help="产物根（PRD/图纸/里程碑表/显式基线）")
    parser.add_argument("--record", default=None,
                        help="M3 临时评审记录 reviews/<PRD>.rev<n>.review.json")
    parser.add_argument("--json", action="store_true", help="输出确定性 JSON")
    try:
        args = parser.parse_args(argv)
    except ValueError as exc:
        parser.print_usage(sys.stderr)
        print(f"codist.evaluate: {exc}", file=sys.stderr)
        return 3
    try:
        report = run_chain(args.root, args.record)
    except InputError as exc:
        print(f"codist.evaluate: 输入不可用：{exc}", file=sys.stderr)
        return 2
    except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
        print(f"codist.evaluate: 内部错误：{exc}", file=sys.stderr)
        return 3
    text = report_json(report)
    try:
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    except (AttributeError, ValueError):
        pass
    sys.stdout.write(text)
    sys.stdout.flush()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
