"""ARCH 注册门：内容校验 → 事件 → registry（最小实现，REQ-82/86）。

顺序固定：先判 schema/映射/证据，全绿才写 ``arch.registered``；同一内容重复注册
返回已有事件，不追加。``registry`` 索引投影暂不落盘，事件是唯一真值。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import arch_evidence, arch_model, arch_schema
from .canonical import content_hash
from .ledger_store import Ledger


def load(path: str | Path) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    text = Path(path).read_text(encoding="utf-8")
    block, findings = arch_schema.parse(text)
    if block is None or findings:
        return block, findings
    return block, arch_schema.validate(block)


def check_file(path: str | Path, root: str | Path = ".") -> list[dict[str, str]]:
    block, findings = load(path)
    if block is None or findings:
        return findings
    findings.extend(arch_model.check(block))
    findings.extend(arch_evidence.check(block, root))
    return findings


def register_file(path: str | Path, root: str | Path = ".") -> dict[str, Any]:
    block, findings = load(path)
    if block is None or findings:
        return {"ok": False, "findings": findings}
    findings.extend(arch_model.check(block))
    findings.extend(arch_evidence.check(block, root))
    if findings:
        return {"ok": False, "findings": findings}
    ledger = Ledger(root)
    digest = content_hash({key: value for key, value in block.items() if key != "confirmation"})
    existing = ledger.find_event(
        "arch.registered", arch_id=block["arch_id"], revision=block["revision"], arch_hash=digest
    )
    if existing is not None:
        return {"ok": True, "arch_id": block["arch_id"], "revision": block["revision"],
                "arch_hash": digest, "event_seq": existing["seq"], "already": True}
    event = ledger.append(
        "arch.registered",
        {"role": "validator", "id": "codist.arch"},
        {"kind": "arch", "id": block["arch_id"], "rev": block["revision"]},
        {
            "arch_id": block["arch_id"],
            "revision": block["revision"],
            "arch_hash": digest,
            "prd": block.get("prd"),
            "component_count": len(block.get("components") or []),
            "module_count": len(block.get("modules") or []),
        },
    )
    return {"ok": True, "arch_id": block["arch_id"], "revision": block["revision"],
            "arch_hash": digest, "event_seq": event["seq"], "already": False}


def dump(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2)
