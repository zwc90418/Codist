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

from . import arch_evidence, arch_layers, arch_model, arch_schema, arch_snapshot
from .ledger_store import Ledger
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


def load(path: str | Path) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    text = Path(path).read_text(encoding="utf-8")
    block, findings = arch_schema.parse(text)
    if block is None or findings:
        return block, findings
    return block, arch_schema.validate(block)


def check_block(
    block: dict[str, Any], root: str | Path = "."
) -> list[dict[str, str]]:
    """语义检查（不含占位门）：映射、层声明、证据与 prd pin。"""
    findings: list[dict[str, str]] = []
    findings.extend(arch_model.check(block))
    findings.extend(arch_layers.check(block))
    findings.extend(arch_evidence.check(block, root))
    return _dedupe(findings)


def check_file(
    path: str | Path, root: str | Path = ".", *, require_review_record: bool = False
) -> list[dict[str, str]]:
    block, findings = load(path)
    if block is None or findings:
        return findings
    findings = check_block(block, root)
    if require_review_record:
        findings.extend(_placeholder_findings(block, root))
    return findings


def _placeholder_findings(
    block: dict[str, Any], root: str | Path
) -> list[dict[str, str]]:
    arch_id, revision = block.get("arch_id"), block.get("revision")
    if not isinstance(arch_id, str) or not isinstance(revision, int):
        return []
    return require_record(
        root,
        kind="arch",
        artifact_id=arch_id,
        revision=revision,
        digest=arch_schema.content_digest(block),
    )


def register_file(
    path: str | Path, root: str | Path = ".", *, require_review_record: bool = True
) -> dict[str, Any]:
    block, findings = load(path)
    if block is None or findings:
        return {"ok": False, "findings": findings}
    findings = check_block(block, root)
    if require_review_record:
        findings.extend(_placeholder_findings(block, root))
    if findings:
        return {"ok": False, "findings": findings}

    text = Path(path).read_text(encoding="utf-8")
    arch_id, revision = block["arch_id"], block["revision"]
    digest = arch_schema.content_digest(block)
    ledger = Ledger(root)
    # 同一 (arch_id, revision) 不许改写：内容哈希不同就是"同版本换内容"，要升 revision
    # （回滚也要写成新 revision + rollback_of）。否则快照路径相同，旧事件会被打成哈希不符。
    same_revision = [
        event for event in ledger.verified_events()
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
        return {"ok": False, "findings": [{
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
            return {"ok": False, "findings": problems, "already": True}
        return {"ok": True, "arch_id": arch_id, "revision": revision, "arch_hash": digest,
                "snapshot": existing["payload"].get("snapshot"), "event_seq": existing["seq"],
                "already": True}
    # ① 快照先行：事件是提交点，写入之前必须有一份不可清理的内容。
    snapshot = arch_snapshot.write_snapshot(root, arch_id, revision, text)

    payload: dict[str, Any] = {
        "schema": arch_schema.SCHEMA,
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
            "snapshot": snapshot, "event_seq": event["seq"], "already": False}


def rebuild_file(root: str | Path = ".", *, dry_run: bool = False) -> dict[str, Any]:
    """只凭账本事件 + 快照重建 ``arch/REGISTRY.json``（缺快照/哈希不符即拒）。

    读的是**验证过**的事件：篡改过的封套/payload 不能喂给投影重建。
    """
    ledger = Ledger(root)
    return arch_snapshot.rebuild(root, ledger.verified_events(), dry_run=dry_run)


def dump(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2)
