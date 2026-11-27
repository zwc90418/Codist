"""图纸对 PRD 的四方核对：正文、registry、账本事件、注册产物。

``prd.hash`` 是图纸追溯的锚点；只比对 registry 不够——registry 是派生物，
账本事件才是真值。这里把四者放在一起，任何一侧不一致都报
``E_PRD_HASH_MISMATCH``，并给出一句能直接改的说明。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import alignment
from .canonical import prd_hash
from .drawing_codes import drawing_finding
from .drawing_schema import add, is_dict, is_str, items, strings
from .prd_consistency import unreachable_acs
from .prd_registry import read_document as read_prd_document
from .prd_registry import find_entry as find_prd_entry


def _declared_source_paths(block: dict[str, Any]) -> list[str]:
    """本图自己写下的源码/产物路径（REQ-112 的判定面）。

    三处都是图纸对“要交付什么”的声明：``architecture.modules[].path_prefix``（模块）、
    ``tasks[].deliverables[].name``（交付物）、``tasks[].declarations.created[].path``
    （新建路径）。冷启动项目还没有 ``src/`` 时，可解析性只能按这些声明判；
    一条声明都没有才是“判不了”。
    """
    result: list[str] = []

    def remember(value: Any) -> None:
        if is_str(value) and value.strip() and value not in result:
            result.append(value)

    architecture = block.get("architecture")
    if is_dict(architecture):
        for module in items(architecture.get("modules")):
            remember(module.get("path_prefix"))
    for task in block.get("tasks") or []:
        if not is_dict(task):
            continue
        for deliverable in items(task.get("deliverables")):
            remember(deliverable.get("name"))
        declarations = task.get("declarations")
        if not is_dict(declarations):
            continue
        for item in declarations.get("created") or []:
            if is_dict(item):
                remember(item.get("path"))
            else:
                remember(item)
    return result


def _unreachable_ac_findings(
    block: dict[str, Any], prd_block: Any, root: str | Path
) -> list[dict[str, str]]:
    """出图侧的严格门（REQ-64）：注册侧是 warning，这里升级为 block 并点名 AC。

    只看本图 scope 里的 AC：整份 PRD 里还有别的里程碑的 AC 尚未实现，那是它们的
    里程碑收口时的事，不是本图的缺口。

    REQ-112：**不得**用“``root/src`` 不存在”短路整段判定。可解析性按磁盘事实
    **或**本图声明（``_declared_source_paths``）判——冷启动项目正是没有 ``src/``
    的项目，缺目录不等于通过，声明不足以判定就必须拒（fail-closed）。
    """
    if not is_dict(prd_block):
        return []
    scope = block.get("scope") if is_dict(block.get("scope")) else {}
    mine = set(strings(scope.get("ac_refs")))
    if not mine:
        mine = {ref for task in block.get("tasks") or [] if is_dict(task)
                for ref in strings(
                    (task.get("traces") if is_dict(task.get("traces")) else {}).get("ac_refs"))}
    declared = _declared_source_paths(block)
    # REQ-155：仅豁免 kind:"align" 任务认领的目标 AC 可达（同图其他 AC 仍严格判）。
    mine -= alignment.align_claimed_acs(block)
    return [
        {"code": "E_AC_UNREACHABLE", "severity": "block",
         "path": item["path"], "message": item["message"]}
        for item in unreachable_acs(prd_block, root, declared=declared)
        if item["ac_id"] in mine
    ]


def previous_prd_block(
    block: Mapping[str, Any],
    prd_block: Mapping[str, Any],
    events: Iterable[Mapping[str, Any]] | None,
    artifact_dir: str | Path | None,
) -> dict[str, Any] | None:
    """定位与 ``block`` 对比的上一版已注册 PRD 并核验其 ID、revision 与注册摘要（注册/收口共用）。"""
    prd_id, curr_rev = prd_block.get("prd_id"), prd_block.get("revision")
    if not is_str(prd_id) or not isinstance(curr_rev, int) or isinstance(curr_rev, bool) or curr_rev < 2 or artifact_dir is None:
        return None
    ev_list = list(events) if events is not None else []
    reg_prd: dict[int, str | None] = {}
    for ev in ev_list:
        if is_dict(ev) and ev.get("type") == "prd.registered" and is_dict(p := ev.get("payload")) and p.get("prd_id") == prd_id and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < curr_rev:
            r = int(p["revision"])
            h = p.get("prd_hash") if is_str(p.get("prd_hash")) and p["prd_hash"] else None
            reg_prd[r] = h if h is not None else reg_prd.get(r)
    prev_rev: int | None = None
    expected_hash: str | None = None
    did, rev = block.get("drawing_id"), block.get("revision")
    if is_str(did) and isinstance(rev, int) and not isinstance(rev, bool) and rev >= 2:
        prior_evs = [
            (int(p["revision"]), idx, p.get("prd"))
            for idx, ev in enumerate(ev_list)
            if is_dict(ev) and ev.get("type") == "drawing.validated" and is_dict(p := ev.get("payload"))
            and p.get("drawing_id") == did and isinstance(p.get("revision"), int) and not isinstance(p.get("revision"), bool) and p["revision"] < rev
        ]
        if prior_evs:
            _drev, _idx, pin = max(prior_evs, key=lambda x: (x[0], x[1]))
            if pin is not None:
                if not (is_dict(pin) and pin.get("id") == prd_id and isinstance(pin.get("rev"), int) and not isinstance(pin.get("rev"), bool) and 1 <= pin["rev"] <= curr_rev):
                    return None
                has_hash = "hash" in pin
                pin_hash = pin.get("hash")
                if has_hash and not (is_str(pin_hash) and pin_hash.strip()):
                    return None
                if pin["rev"] < curr_rev:
                    prev_rev = int(pin["rev"])
                    reg_hash = reg_prd.get(prev_rev)
                    if reg_hash is not None and has_hash and pin_hash != reg_hash:
                        return None
                    expected_hash = reg_hash or (pin_hash if has_hash else None)
    if prev_rev is None:
        if not reg_prd:
            return None
        prev_rev = max(reg_prd)
        expected_hash = reg_prd[prev_rev]
    if not expected_hash:
        return None
    path = Path(artifact_dir) / f"{prd_id}.rev{prev_rev}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    machine = data.get("machine") if isinstance(data, dict) else None
    if not is_dict(machine) or machine.get("prd_id") != prd_id or machine.get("revision") != prev_rev:
        return None
    return machine if prd_hash(machine) == expected_hash else None


def check_align_tasks(
    block: dict[str, Any],
    prd_block: Any,
    events: Iterable[dict[str, Any]] | None,
    artifact_dir: str | Path | None,
    findings: list[dict[str, str]],
) -> None:
    """REQ-155：校验 kind:\"align\" 的 declarations.retires[] 与 additive_only 真纯增量。"""
    ev_list = list(events) if events is not None else None
    for idx, task in enumerate(block.get("tasks") or ()):
        if not is_dict(task):
            continue
        rpath = f"/tasks/{idx}/declarations/retires"
        retire_errs = alignment.validate_retires(task, rpath)
        findings.extend(retire_errs)
        if retire_errs or task.get("kind") != "align" or not alignment.has_additive_only(task):
            continue
        if not is_dict(prd_block):
            add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "缺少当前 PRD 机器块，无法核验 additive_only")
            continue
        curr_rev = prd_block.get("revision")
        if isinstance(curr_rev, int) and not isinstance(curr_rev, bool) and curr_rev >= 2:
            prev_prd = previous_prd_block(block, prd_block, ev_list, artifact_dir)
            if prev_prd is None:
                add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "读不到上一版 PRD 注册产物，无法证明 additive_only 纯增量")
                continue
            traces = task.get("traces") if is_dict(task.get("traces")) else {}
            ok, reasons = alignment.is_additive_only(prev_prd, prd_block, strings(traces.get("req_refs")), strings(traces.get("ac_refs")))
            if not ok:
                add(findings, "E_ALIGN_RETIRE_REQUIRED", rpath, "伪造 additive_only：" + "；".join(reasons))


def check_prd_consistency(
    block: dict[str, Any],
    prd_block: Any,
    events: Iterable[dict[str, Any]] | None,
    artifact_dir: str | Path | None,
    prd_entries: Iterable[dict[str, Any]] | None,
    findings: list[dict[str, str]],
) -> None:
    """PRD 正文 / registry / 账本 / 产物四方交叉核对。"""
    prd = block["prd"]
    prd_id = prd.get("id")
    revision = prd.get("rev")
    wanted = prd.get("hash")
    ev_list = list(events) if events is not None else None
    if is_dict(prd_block):
        _check_prd_document(prd_block, prd_id, revision, wanted, findings)
    if prd_entries is not None:
        _check_prd_registry(list(prd_entries), prd_id, revision, wanted, findings)
    if ev_list is not None:
        _check_prd_event(ev_list, prd_id, revision, wanted, findings)
    if artifact_dir is not None:
        _check_prd_artifact(Path(artifact_dir), prd_id, revision, wanted, findings)
    check_align_tasks(block, prd_block, ev_list, artifact_dir, findings)


def _check_prd_document(
    prd_block: dict[str, Any],
    prd_id: Any,
    revision: Any,
    wanted: Any,
    findings: list[dict[str, str]],
) -> None:
    if prd_block.get("prd_id") != prd_id or prd_block.get("revision") != revision:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd",
            f"图纸引用 {prd_id} rev{revision}，但正文是 "
            f"{prd_block.get('prd_id')} rev{prd_block.get('revision')}",
        )
        return
    actual = prd_hash(prd_block)
    if actual != wanted:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"prd.hash 与 prd/{prd_id}.md 重算值不符；重算值是 {actual}",
        )


def _check_prd_registry(
    entries: list[dict[str, Any]],
    prd_id: Any,
    revision: Any,
    wanted: Any,
    findings: list[dict[str, str]],
) -> None:
    entry = find_prd_entry(entries, prd_id, revision)
    if entry is None:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"prd/REGISTRY.json 没有 {prd_id} rev{revision} 的登记",
        )
    elif entry.get("prd_hash") != wanted:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"prd/REGISTRY.json 里是 {entry.get('prd_hash')}，与 prd.hash 不符",
        )


def _check_prd_event(
    events: list[dict[str, Any]],
    prd_id: Any,
    revision: Any,
    wanted: Any,
    findings: list[dict[str, str]],
) -> None:
    body: dict[str, Any] | None = None
    for event in events:
        if not is_dict(event) or event.get("type") != "prd.registered":
            continue
        payload = event.get("payload")
        if (
            is_dict(payload)
            and payload.get("prd_id") == prd_id
            and payload.get("revision") == revision
        ):
            body = payload
            break
    if body is None:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd",
            f"账本没有 {prd_id} rev{revision} 的 prd.registered 事件",
        )
    elif body.get("prd_hash") != wanted:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"账本事件里的 prd_hash 是 {body.get('prd_hash')}，与 prd.hash 不符",
        )


def _check_prd_artifact(
    directory: Path,
    prd_id: Any,
    revision: Any,
    wanted: Any,
    findings: list[dict[str, str]],
) -> None:
    path = directory / f"{prd_id}.rev{revision}.json"
    try:
        artifact = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd",
            f"读不到 PRD 产物 {path.name}；先跑 prd register 生成",
        )
        return
    if not is_dict(artifact) or artifact.get("prd_hash") != wanted:
        stored = artifact.get("prd_hash") if is_dict(artifact) else None
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            "/prd/hash",
            f"PRD 产物 {path.name} 里的 prd_hash 是 {stored}，与 prd.hash 不符",
        )


def read_prd_block(
    root: str | Path, block: dict[str, Any]
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """读图纸钉住的那一版 PRD。

    图纸钉的是"我校验时依据的那一版"，那是历史事实：正文升版之后，旧图仍应
    对着当初那一版校验。所以先看正文是不是同一版，不是就读该版本的注册产物。
    """
    prd_id = block["prd"].get("id")
    revision = block["prd"].get("rev")
    path = Path(root) / "prd" / f"{prd_id}.md"
    if not path.exists():
        return None, [
            drawing_finding(
                "E_TRACE_UNKNOWN",
                "/prd",
                f"读不到 prd/{prd_id}.md，无法核对 req/ac id",
            )
        ]
    prd_block, findings = read_prd_document(path)
    if prd_block is None:
        codes = "、".join(sorted({item["code"] for item in findings})) or "解析失败"
        return None, [
            drawing_finding(
                "E_TRACE_UNKNOWN",
                "/prd",
                f"prd/{prd_id}.md 无法解析（{codes}），无法核对 req/ac id",
            )
        ]
    if prd_block.get("revision") == revision:
        return prd_block, []
    pinned = Path(root) / "prd" / f"{prd_id}.rev{revision}.json"
    if pinned.exists():
        try:
            data = json.loads(pinned.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            data = None
        machine = data.get("machine") if isinstance(data, dict) else None
        if is_dict(machine):
            return machine, []
    return None, [
        drawing_finding(
            "E_PRD_HASH_MISMATCH",
            "/prd",
            f"{prd_id} rev{revision} 既不是当前正文版本，也没有注册产物；先注册该版本",
        )
    ]
