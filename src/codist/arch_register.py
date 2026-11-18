"""ARCH 注册门：内容校验 → 快照 → 事件 → （可重建的）索引投影。

顺序固定（REQ-86 / REQ-96）：

1. 结构：schema/必填/技术选型/造买/签字/回滚（``arch_schema``）；
2. 映射：模块落在**声明的**层集合里（``arch_model`` + ``arch_layers``）；
3. 证据：``current_state`` 的文件与行号真实、``prd`` pin 对得上 registry（``arch_evidence``）；
4. 占位：``reviews/<arch_id>.rev<n>.placeholder.json`` 或评审记录二者之一（REQ-100）；
5. **内容快照**：整份正文原子写成 ``arch/<arch_id>.rev<revision>.md``；
6. 事件：``arch.registered`` payload 带 ``snapshot{path,sha256}``（提交点）；
7. 索引：``arch/REGISTRY.json`` 是投影，由 ``arch rebuild`` 从事件 + 快照重建。

同一内容重复注册返回已有事件，不追加（幂等键 = arch_id + revision + arch_hash）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import arch_clock, arch_drivers, arch_evidence, arch_impact, arch_layers, arch_model
from . import arch_ratchet, arch_schema, arch_snapshot
from .canonical import prd_hash
from .drawing_codes import is_blocking
from .ledger_store import Ledger
from .prd_parse import parse_document as parse_prd
# 模块级别名：四个注册门共用同一份 legacy 判定（``review_record_gate`` 的 legacy
# 分支把它原样转调）；既有接线测试按这个名字断言“不是各写一份判定”。
from .review_placeholder import require_record


def _dedupe(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    """同一个 (code, path, message) 只留一条：多个检查器会覆盖同一事实。"""
    seen: set[tuple[str, str, str]] = set()
    result: list[dict[str, str]] = []
    for item in findings:
        key = (item.get("code", ""), item.get("path", ""), item.get("message", ""))
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def load(
    path: str | Path, root: str | Path = "."
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """读 ARCH 正文并做结构 + 组件 ``req_refs`` 校验。

    组件规则的生效点：只在**未注册**的新版本上判（REQ-118）；已注册版本
    （``ARCH-0001`` rev15）不回扫。PRD requirements 从 ``prd/<id>.md`` 读；
    读不到时不能判“未知/未覆盖 REQ”，整段交回 ``pin``/``evidence`` 门，
    不在这里凭空判红（临时 root 的注册夹具只有 registry、没有 PRD 正文）。

    账本不可读/不可验证时（``LedgerError`` 等）**不能**退回“没有组件规则”的
    旧路径：判不了“是否已注册”就等于判不了“组件需求是否被覆盖”，按
    ``E_ARCH_REQ_UNREADABLE`` 拒，path 点名 ledger。只有已注册版本才继续走
    只读兼容（``validate(registered=True)``），不回扫已注册内容。
    """
    raw = Path(path).read_bytes()
    return load_text(raw.decode("utf-8"), root)


def load_text(
    text: str, root: str | Path = ".", *, require_confirmation: bool = True,
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """:func:`load` 的**同一次读入**版本：注册入口只读一次盘，门核的字节就是提交的。

    读一次、解析一次、写一次：``register_file`` 把同一份 ``text`` 既交给校验，
    也交给 ``@2`` 注册门（``snapshot``），避免两次读盘之间换文件造成“评过 B 却注册 A”。
    """
    block, findings = arch_schema.parse(text)
    if block is None or findings:
        return block, findings
    if block.get("schema") != arch_schema.SCHEMA:
        return block, arch_schema.validate(block)
    try:
        events: list[dict[str, Any]] | None = Ledger(root).verified_events()
    except (OSError, RuntimeError, ValueError) as exc:
        return block, [arch_schema.finding(
            "E_ARCH_REQ_UNREADABLE",
            "/ledger",
            f"账本不可读/不可验证（{exc}）：判不了该版本是否已注册，"
            "也就判不了组件需求是否被覆盖；先修 ledger 再接续 arch check/register",
        )]
    registered = _is_registered(block, events)
    if registered:
        return block, arch_schema.validate(block, registered=True, require_confirmation=require_confirmation)
    prd_block, prd_problem = _prd_block(root, block)
    return block, arch_schema.validate(
        block,
        prd_block=prd_block,
        registered=False,
        prd_problem=prd_problem,
        require_confirmation=require_confirmation,
    )


def _is_registered(block: dict[str, Any], events: list[dict[str, Any]]) -> bool:
    """``(arch_id, revision, arch_hash)`` 是否已有一条 ``arch.registered``。"""
    arch_id, revision = block.get("arch_id"), block.get("revision")
    digest = arch_schema.content_digest(block)
    for event in events:
        if not isinstance(event, dict) or event.get("type") != "arch.registered":
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        if (
            payload.get("arch_id") == arch_id
            and payload.get("revision") == revision
            and payload.get("arch_hash") == digest
        ):
            return True
    return False


def _prd_block(
    root: str | Path, block: dict[str, Any]
) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    """取 **ARCH.prd 钉住版本** 的 PRD 机器块，并核验正文/快照哈希。

    事实链：``ARCH.prd.rev`` → ``prd/REGISTRY.json`` 的 ``prd_hash`` →
    当前 ``prd/<id>.md`` 重算 ``prd_hash`` 相等；若存在
    ``prd/<id>.rev<rev>.json`` 快照，快照的 ``prd_hash`` 与 ``machine`` 也必须
    相等。任何一环缺失/不符都返回 block finding，不拿未钉版工作稿当需求集合。
    """
    pinned = block.get("prd")
    if (
        not isinstance(pinned, dict)
        or not isinstance(pinned.get("id"), str)
        or not isinstance(pinned.get("rev"), int)
        or not isinstance(pinned.get("hash"), str)
    ):
        return None, arch_schema.finding(
            "E_ARCH_PRD_MISMATCH", "/prd", "ARCH.prd 缺可核验的 {id,rev,hash}"
        )
    prd_id, revision, digest = pinned["id"], pinned["rev"], pinned["hash"]
    registry_path = Path(root) / "prd" / "REGISTRY.json"
    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None, arch_schema.finding(
            "E_ARCH_PRD_MISMATCH",
            "/prd",
            f"读不到 prd/REGISTRY.json，无法核验 {prd_id} rev{revision} 的 prd_hash",
        )
    entries = registry.get("entries") if isinstance(registry, dict) else None
    entry = next(
        (
            item
            for item in (entries or [])
            if isinstance(item, dict)
            and item.get("prd_id") == prd_id
            and item.get("revision") == revision
        ),
        None,
    )
    if entry is None:
        return None, arch_schema.finding(
            "E_ARCH_PRD_MISMATCH",
            "/prd/rev",
            f"prd/REGISTRY.json 没有 {prd_id} rev{revision} 的登记",
        )
    if entry.get("prd_hash") != digest:
        return None, arch_schema.finding(
            "E_ARCH_PRD_HASH",
            "/prd/hash",
            f"{prd_id} rev{revision} 登记的 prd_hash 与 ARCH.prd.hash 不符",
        )
    path = Path(root) / "prd" / f"{prd_id}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None, arch_schema.finding(
            "E_ARCH_REQ_UNREADABLE",
            "/prd",
            f"读不到钉住的 PRD {prd_id} rev{revision} 正文；未注册 ARCH 不能跳过需求覆盖",
        )
    machine, problems = parse_prd(text)
    if machine is None or problems:
        return None, arch_schema.finding(
            "E_ARCH_REQ_UNREADABLE",
            "/prd",
            f"钉住的 PRD {prd_id} rev{revision} 正文不是可解析的 codist-prd 机器块",
        )
    if prd_hash(machine) != digest:
        return None, arch_schema.finding(
            "E_ARCH_PRD_MISMATCH",
            "/prd/hash",
            f"当前 PRD 正文重算 hash 与钉住的 {prd_id} rev{revision} 不符；"
            "先 prd register 再 arch register/check",
        )
    snapshot = Path(root) / "prd" / f"{prd_id}.rev{revision}.json"
    if snapshot.is_file():
        try:
            payload = json.loads(snapshot.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            return None, arch_schema.finding(
                "E_ARCH_PRD_MISMATCH",
                "/prd/hash",
                f"{snapshot.name} 不是合法 JSON，不能作为钉住版本的快照",
            )
        machine_snapshot = payload.get("machine") if isinstance(payload, dict) else None
        if (
            not isinstance(machine_snapshot, dict)
            or payload.get("prd_hash") != digest
            or prd_hash(machine_snapshot) != digest
        ):
            return None, arch_schema.finding(
                "E_ARCH_PRD_MISMATCH",
                "/prd/hash",
                f"{snapshot.name} 的 prd_hash/machine 与钉住的 {prd_id} rev{revision} 不符",
            )
    return machine, None


def check_block(
    block: dict[str, Any], root: str | Path = "."
) -> list[dict[str, str]]:
    """结构通过后共享的语义检查与告警，不含评审占位。"""
    findings: list[dict[str, str]] = []
    findings.extend(arch_model.check(block))
    findings.extend(arch_layers.check(block))
    findings.extend(arch_evidence.check(block, root))
    if block.get("schema") == arch_schema.SCHEMA:
        findings.extend(arch_drivers.check(block))
        findings.extend(arch_model.check_completeness(block, root))
        findings.extend(arch_ratchet.check_repository(Path(root), block["revision"]))
        findings += arch_clock.check(Path(root), block["revision"]) + arch_layers.check_imports(block, root)
        if block.get("violations"):
            findings.append(arch_schema.finding("E_ARCH_RATCHET_NEW", "/violations",
                                                "rev19 无机器违反项；V1–V12 只在 gaps 登记"))
    findings.extend(arch_drivers.budget_warnings(block))
    return _dedupe(findings)


def check_file(
    path: str | Path, root: str | Path = ".", *, require_review_record: bool = False
) -> list[dict[str, str]]:
    report = check_report(path, root, require_review_record=require_review_record)
    return report["findings"] + report["warnings"]


def check_report(
    path: str | Path, root: str | Path = ".", *, require_review_record: bool = False,
) -> dict[str, list[dict[str, str]]]:
    raw = Path(path).read_bytes()
    block, findings = load_text(raw.decode("utf-8"), root, require_confirmation=False)
    if block is not None and not is_blocking(findings):
        findings.extend(check_block(block, root))
        if require_review_record:
            findings.extend(_placeholder_findings(block, root, path=path, snapshot=raw))
    return _split_findings(findings)


def _split_findings(findings: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    return {"findings": [item for item in findings if item["severity"] != "warn"],
            "warnings": [item for item in findings if item["severity"] == "warn"]}


def _placeholder_findings(
    block: dict[str, Any],
    root: str | Path,
    *,
    path: str | Path | None = None,
    snapshot: bytes | str | None = None,
) -> list[dict[str, str]]:
    """注册门：``@2`` 报告走共享判定；legacy 占位/记录保持原样。

    ``pins`` 由本版机器块自己声明的 ``prd`` 算；``scope.req_refs`` 是本版组件
    ``req_refs`` 的并集**减去上一已注册 revision** 的并集（读
    ``arch/<id>.rev<prev>.md`` 并解析，读不到由共享门 fail-closed）。两者都是零参
    函数：legacy 注册不会因为新的读盘失败判红。
    """
    arch_id, revision = block.get("arch_id"), block.get("revision")
    if not isinstance(arch_id, str) or not isinstance(revision, int):
        return []
    from . import review_record_gate

    raw = snapshot.encode("utf-8") if isinstance(snapshot, str) else snapshot
    return review_record_gate.gate(
        root,
        kind="arch",
        artifact_id=arch_id,
        revision=revision,
        digest=arch_schema.content_digest(block),
        path=path,
        snapshot=raw,
        pins=_upstream_pins(block),
        scope=lambda: _review_scope(block, root, arch_id, revision),
    )


def _upstream_pins(block: dict[str, Any]) -> list[dict[str, Any]]:
    """本版声明的必需上游 pin（ARCH 只有 ``prd``）；形状坏也照样交门判缺失。"""
    pinned = block.get("prd")
    if not isinstance(pinned, dict):
        return []
    return [{
        "kind": "prd",
        "id": pinned.get("id"),
        "rev": pinned.get("rev"),
        "hash": pinned.get("hash"),
    }]


def _component_reqs(block: dict[str, Any]) -> set[str]:
    return {
        req
        for component in block.get("components") or []
        if isinstance(component, dict)
        for req in component.get("req_refs") or []
        if isinstance(req, str)
    }


def _review_scope(
    block: dict[str, Any], root: str | Path, arch_id: str, revision: int,
) -> dict[str, list[str]]:
    """本版新增的 REQ 范围 = 本版组件并集 − 上一已注册 revision 的组件并集。

    “上一已注册 revision”的事实**只来自已验证账本的 ``arch.registered`` 事件**；
    ``arch/REGISTRY.json`` 是投影，只能交叉核对，不能凭空补造一个注册版本（否则
    往投影里加一个没有事件的 rev，就能把本应评审的 REQ 从差集里抹掉）。上一版快照
    必须能按该事件的内容哈希重算；读不到/不符就抛
    :class:`review_record_gate.GateInputsUnreadable` 转成拒绝，不把读取失败当成
    “上一版没有 REQ”（那会把整个 PRD 都算成本版新增）。
    """
    from . import review_checks, review_record_gate, review_store

    current = _component_reqs(block)
    try:
        facts = review_checks._event_registrations(root, "arch", arch_id)
    except review_store.StoreError as exc:
        raise review_record_gate.GateInputsUnreadable([arch_schema.finding(
            "E_FIELD_MISSING", "/artifact/scope",
            f"读不出 {arch_id} 的账本注册事实（{exc.detail}）："
            "算不出上一已注册 revision，判不了即拒",
        )]) from exc
    previous = max((item for item in facts if item < revision), default=None)
    previous_refs: set[str] = set()
    if previous is not None:
        label = f"arch/{arch_id}.rev{previous}.md"
        event_hash = facts[previous]
        try:
            # 投影只做交叉核对：账本事件是真值，投影与事件不符按“注册事实矛盾”拒。
            projected_hash = review_store.registered_content_hash(
                root, "arch", arch_id, previous,
            )
        except review_store.StoreError as exc:
            raise review_record_gate.GateInputsUnreadable([arch_schema.finding(
                "E_FIELD_MISSING", "/artifact/scope",
                f"上一已注册版本 {label} 的注册事实复核失败（{exc.detail}）："
                "算不出本版新增 REQ 范围，判不了即拒",
            )]) from exc
        if projected_hash != event_hash:
            raise review_record_gate.GateInputsUnreadable([arch_schema.finding(
                "E_FIELD_MISSING", "/artifact/scope",
                f"{label} 的注册投影 {projected_hash} 与账本事件 {event_hash} 不符："
                "注册事实矛盾，算不出可信的本版新增 REQ 范围，判不了即拒",
            )])
        try:
            raw = (Path(root) / label).read_bytes()
            text = raw.decode("utf-8")
        except (OSError, UnicodeError) as exc:
            raise review_record_gate.GateInputsUnreadable([arch_schema.finding(
                "E_FIELD_MISSING", "/artifact/scope",
                f"读不到上一已注册版本 {label}（{exc}）：算不出本版新增 REQ 范围，"
                "判不了即拒",
            )]) from exc
        previous_block, problems = arch_schema.parse(text)
        if previous_block is None or problems:
            raise review_record_gate.GateInputsUnreadable([arch_schema.finding(
                "E_FIELD_MISSING", "/artifact/scope",
                f"{label} 里没有可解析的 codist-arch 机器块："
                "算不出本版新增 REQ 范围，判不了即拒",
            )])
        if arch_schema.content_digest(previous_block) != event_hash:
            raise review_record_gate.GateInputsUnreadable([arch_schema.finding(
                "E_FIELD_MISSING", "/artifact/scope",
                f"{label} 的机器块内容哈希与账本事件 {event_hash} 不符："
                "旧快照被改过，算不出可信的本版新增 REQ 范围，判不了即拒",
            )])
        previous_refs = _component_reqs(previous_block)
    return {
        "anchors": [],
        "req_refs": sorted(current - previous_refs),
        "ac_refs": [],
        "tasks": [],
    }


def register_file(
    path: str | Path, root: str | Path = ".", *, require_review_record: bool = True
) -> dict[str, Any]:
    raw = Path(path).read_bytes()
    block, findings = load_text(raw.decode("utf-8"), root)
    if block is None or is_blocking(findings):
        return {"ok": False, **_split_findings(findings)}
    findings.extend(check_block(block, root))
    if require_review_record:
        findings.extend(_placeholder_findings(block, root, path=path, snapshot=raw))
    report = _split_findings(findings)
    if is_blocking(findings):
        return {"ok": False, **report}

    text = raw.decode("utf-8")
    arch_id, revision = block["arch_id"], block["revision"]
    digest = arch_schema.content_digest(block)
    ledger = Ledger(root)
    events = ledger.verified_events()
    # 同一 (arch_id, revision) 不许改写：内容哈希不同就是"同版本换内容"，要升 revision
    # （回滚也要写成新 revision + rollback_of）。否则快照路径相同，旧事件会被打成哈希不符。
    same_revision = [
        event for event in events
        if event.get("type") == "arch.registered"
        and isinstance(event.get("payload"), dict)
        and event["payload"].get("arch_id") == arch_id
        and event["payload"].get("revision") == revision
    ]
    other_hashes = sorted({
        event["payload"].get("arch_hash") for event in same_revision
        if event["payload"].get("arch_hash") != digest
    })
    if other_hashes:
        return {"ok": False, **report, "findings": [{
            "code": "E_ARCH_REVISION_REWRITTEN",
            "severity": "block",
            "path": "/revision",
            "message": f"{arch_id} rev{revision} 已注册且内容 hash 不同"
                       f"（账本 {other_hashes}，本次 {digest}）：同版本不许改写；"
                       "要改内容就升 revision，要回退就写新 revision + rollback_of",
        }]}
    existing = next(
        (event for event in same_revision
         if event["payload"].get("arch_hash") == digest),
        None,
    )
    if existing is not None:
        # 幂等重放**不重写快照**：同内容 hash 不保证字节相同（confirmation 不进 hash），
        # 覆盖会把旧事件的 snapshot.sha256 打坏。只核对已有快照还在不在。
        problems = arch_snapshot.verify_payload(root, existing["payload"])
        if problems:
            return {"ok": False, **report, "findings": problems, "already": True}
        return {"ok": True, "arch_id": arch_id, "revision": revision, "arch_hash": digest,
                "snapshot": existing["payload"].get("snapshot"), "event_seq": existing["seq"],
                "already": True, **report}
    if "rollback_of" in block:
        problems = arch_impact.check_rollback_record(root, block, events)
        if problems:
            return {"ok": False, **report, "findings": problems}
    # ① 快照先行：事件是提交点，写入之前必须有一份不可清理的内容。
    snapshot = arch_snapshot.write_snapshot(root, arch_id, revision, text)

    payload: dict[str, Any] = {
        "schema": arch_schema.SNAPSHOT_EVENT_SCHEMA,
        "arch_id": arch_id,
        "revision": revision,
        "arch_hash": digest,
        "prd": block.get("prd"),
        "component_count": len(block.get("components") or []),
        "module_count": len(block.get("modules") or []),
        "snapshot": snapshot,
    }
    confirmation = arch_schema.confirmation_of(block)
    if confirmation is not None:
        payload["confirmation"] = confirmation
    if "rollback_of" in block:
        payload["rollback_of"] = block["rollback_of"]
    event = ledger.append(
        "arch.registered",
        {"role": "validator", "id": "codist.arch"},
        {"kind": "arch", "id": arch_id, "rev": revision},
        payload,
    )
    return {"ok": True, "arch_id": arch_id, "revision": revision, "arch_hash": digest,
            "snapshot": snapshot, "event_seq": event["seq"], "already": False,
            **report}


def rebuild_file(root: str | Path = ".", *, dry_run: bool = False) -> dict[str, Any]:
    """只凭账本事件 + 快照重建 ``arch/REGISTRY.json``（缺快照/哈希不符即拒）。

    读的是**验证过**的事件：篡改过的封套/payload 不能喂给投影重建。
    """
    ledger = Ledger(root)
    return arch_snapshot.rebuild(root, ledger.verified_events(), dry_run=dry_run)


def dump(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2)
