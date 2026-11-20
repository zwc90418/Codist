"""ARCH 内容快照与索引重建（REQ-96 / A4 G-1）。

注册产物是**不可清理的内容快照**：``arch register`` 先把**完整正文**原子写成
``arch/<arch_id>.rev<revision>.md``，再把 ``snapshot{path,sha256}`` 放进
``arch.registered`` payload。于是「只凭账本事件 + 快照」就能离线重建
``arch/REGISTRY.json`` 投影，并复核「事件里的 hash 就是快照内容」——不是只比字节，
而是重新解析快照里的机器块、按同一口径重算内容 hash。

三条硬约束：

- 快照文件先落盘、事件后 append；事件失败时快照是**可回收孤儿**，重建工具不删它。
- 缺快照 / 哈希不符 → **拒绝重建**（``E_ARCH_SNAPSHOT_MISSING`` / ``E_ARCH_SNAPSHOT_HASH``），
  不拿今天的正文猜历史版本。
- ``@2`` 及更早的历史事件没有 ``snapshot`` 键：按 legacy 处理（投影里 ``snapshot: null``），
  既不要求快照，也不伪造。
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Iterable

from .canonical import sha256_hex
from .arch_schema import content_digest, finding, parse as parse_arch, progression_mode_findings

ARCH_DIR = Path("arch")
REGISTRY = ARCH_DIR / "REGISTRY.json"
REGISTRY_SCHEMA = "codist/arch-registry@1"
SNAPSHOT_NAME = re.compile(r"(ARCH-\d{4})\.rev([0-9]+)\.md\Z")
HASH = re.compile(r"[0-9a-f]{64}")


def snapshot_rel(arch_id: str, revision: int) -> str:
    """快照的仓库相对 POSIX 路径（进事件 payload，不许出现盘符/绝对路径）。"""
    return f"{ARCH_DIR.as_posix()}/{arch_id}.rev{revision}.md"


def snapshot_path(root: str | Path, arch_id: str, revision: int) -> Path:
    return Path(root) / ARCH_DIR / f"{arch_id}.rev{revision}.md"


def digest_text(text: str) -> str:
    """快照字节的 sha256（UTF-8，不做换行归一）。"""
    return sha256_hex(text.encode("utf-8"))


def write_snapshot(root: str | Path, arch_id: str, revision: int, text: str) -> dict[str, str]:
    """原子写快照（先临时文件 + fsync + os.replace），返回 ``{path,sha256}``。

    同一内容重复写是幂等的（覆盖同一份字节）；内容不同则覆盖——快照以最后一次
    注册为准，事件是提交点。
    """
    target = snapshot_path(root, arch_id, revision)
    target.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    temporary = target.with_name(f".{target.name}.tmp-{os.getpid()}")
    with temporary.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, target)
    return {"path": snapshot_rel(arch_id, revision), "sha256": sha256_hex(data)}


def _registered_payloads(
    events: Iterable[dict[str, Any]],
) -> list[tuple[int | None, dict[str, Any]]]:
    records: list[tuple[int | None, dict[str, Any]]] = []
    for event in events or ():
        if not isinstance(event, dict) or event.get("type") != "arch.registered":
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        seq = event.get("seq")
        records.append((seq if isinstance(seq, int) else None, payload))
    return records


def verify_payload(root: str | Path, payload: dict[str, Any]) -> list[dict[str, str]]:
    """核对一条 ``arch.registered`` 的快照：存在、哈希一致、内容 hash 一致。"""
    return _verified_block(root, payload)[1]


def pinned_mode_findings(root: str | Path, payload: dict[str, Any]) -> list[dict[str, str]]:
    block, findings = _verified_block(root, payload)
    if payload.get("snapshot") is None and payload.get("schema") == "codist/arch@3":
        return [finding("E_ARCH_SNAPSHOT_MISSING", "/arch", "已注册 ARCH 缺少快照")]
    if block is None:
        return [dict(item, path="/arch") for item in findings]
    return progression_mode_findings(block)


def _verified_block(
    root: str | Path, payload: dict[str, Any]
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    arch_id = payload.get("arch_id")
    revision = payload.get("revision")
    snapshot = payload.get("snapshot")
    if snapshot is None:
        return None, []
    if not isinstance(snapshot, dict):
        return None, [finding("E_ARCH_SNAPSHOT_MISSING", "/snapshot", "snapshot 必须是 {path,sha256}")]
    path = snapshot.get("path")
    digest = snapshot.get("sha256")
    if not isinstance(path, str) or not isinstance(digest, str) or not HASH.fullmatch(digest):
        return None, [finding("E_ARCH_SNAPSHOT_MISSING", "/snapshot",
                        "snapshot 必须写全 path 与 64 位小写十六进制 sha256")]
    target = Path(root) / path
    try:
        data = target.read_bytes()
    except OSError:
        return None, [finding("E_ARCH_SNAPSHOT_MISSING", "/snapshot/path",
                        f"快照不存在：{path}；先 arch register 再重建（不猜内容）")]
    findings: list[dict[str, str]] = []
    if sha256_hex(data) != digest:
        findings.append(finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/sha256",
                                f"{path} 的 sha256 与事件记录不符：快照被改过"))
        return None, findings
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, [finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/hash", f"{path} 不是合法 UTF-8")]
    block, parse_findings = parse_arch(text)
    if block is None or parse_findings:
        return None, [finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/hash",
                        f"{path} 里没有可解析的 codist-arch 机器块")]
    if block.get("arch_id") != arch_id or block.get("revision") != revision:
        return None, [finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/path",
                        f"{path} 是 {block.get('arch_id')} rev{block.get('revision')}，"
                        f"与事件 {arch_id} rev{revision} 不符")]
    if content_digest(block) != payload.get("arch_hash"):
        return None, [finding("E_ARCH_SNAPSHOT_HASH", "/snapshot/hash",
                        f"{path} 重算的内容 hash 与事件 arch_hash 不符：快照不是注册内容")]
    return block, findings


def registry_document(
    root: str | Path, events: Iterable[dict[str, Any]]
) -> tuple[dict[str, Any], list[dict[str, str]]]:
    """由事件 + 快照重建投影（纯函数：不删任何快照，只读盘核对）。"""
    findings: list[dict[str, str]] = []
    rows: dict[tuple[str, int], dict[str, Any]] = {}
    for seq, payload in _registered_payloads(events):
        arch_id, revision = payload.get("arch_id"), payload.get("revision")
        if not isinstance(arch_id, str) or not isinstance(revision, int):
            findings.append(finding("E_ARCH_SNAPSHOT_MISSING", "/snapshot",
                                    f"seq={seq} 的 arch.registered 缺 arch_id/revision"))
            continue
        snapshot = payload.get("snapshot")
        # ``@3`` 起快照是必填：schema=@3 却没有 snapshot 的事件不是 legacy，是残缺事件。
        legacy = snapshot is None and payload.get("schema") != "codist/arch@3"
        if snapshot is None and payload.get("schema") == "codist/arch@3":
            findings.append(finding(
                "E_ARCH_SNAPSHOT_MISSING", "/snapshot",
                f"{arch_id} rev{revision} 是 @3 事件却没有 snapshot：不能当 legacy 放过",
            ))
        if not legacy and snapshot is not None:
            findings.extend(verify_payload(root, payload))
        if legacy:
            # 没有事件级的 snapshot 字段，但如果有同 (id,rev) 的物化正文，就必须与事件的
            # arch_hash 对得上：改过的（含空文件）"历史正文"不能拿来重算 diff。
            materialized = Path(root) / ARCH_DIR / f"{arch_id}.rev{revision}.md"
            if materialized.is_file():
                try:
                    text = materialized.read_text(encoding="utf-8")
                except (OSError, UnicodeError) as exc:
                    findings.append(finding(
                        "E_ARCH_SNAPSHOT_HASH", "/snapshot",
                        f"{materialized.name} 读不动：{exc}",
                    ))
                    text = ""
                body, body_findings = parse_arch(text) if text else (None, [{}])
                if body is None or body_findings:
                    findings.append(finding(
                        "E_ARCH_SNAPSHOT_HASH", "/snapshot",
                        f"{materialized.name} 不是可解析的 ARCH 正文（空文件也算不合法）",
                    ))
                elif content_digest(body) != payload.get("arch_hash"):
                    findings.append(finding(
                        "E_ARCH_SNAPSHOT_HASH", "/snapshot",
                        f"{materialized.name} 的内容 hash 与事件 "
                        f"{payload.get('arch_hash')} 不符：历史正文被改过",
                    ))
        key = (arch_id, revision)
        row = {
            "arch_id": arch_id,
            "revision": revision,
            "arch_hash": payload.get("arch_hash"),
            "prd": payload.get("prd"),
            "confirmation": payload.get("confirmation"),
            "rollback_of": payload.get("rollback_of"),
            "seq": seq,
            "snapshot": snapshot if isinstance(snapshot, dict) else None,
            "legacy": legacy,
        }
        previous = rows.get(key)
        if previous is not None and previous.get("arch_hash") != row["arch_hash"]:
            findings.append(finding(
                "E_ARCH_SNAPSHOT_HASH", "/snapshot",
                f"{arch_id} rev{revision} 有两条 hash 不同的 arch.registered："
                f"{previous.get('arch_hash')} vs {row['arch_hash']}",
            ))
        rows[key] = row
    document = {
        "schema": REGISTRY_SCHEMA,
        "archs": [rows[key] for key in sorted(rows)],
    }
    orphans = _orphans(root, set(rows))
    if orphans:
        document["orphans"] = orphans
    return document, findings


def _orphans(root: str | Path, registered: set[tuple[str, int]]) -> list[str]:
    """有快照文件、但没有事件引用的 (id,rev)；只报告，不删。"""
    directory = Path(root) / ARCH_DIR
    if not directory.is_dir():
        return []
    found: list[str] = []
    for path in directory.glob("ARCH-*.rev*.md"):
        match = SNAPSHOT_NAME.fullmatch(path.name)
        if match is None:
            continue
        if (match.group(1), int(match.group(2))) not in registered:
            found.append(path.name)
    return sorted(found)


def rebuild(
    root: str | Path,
    events: Iterable[dict[str, Any]],
    *,
    dry_run: bool = False,
    additional_orphans: Iterable[str] = (),
) -> dict[str, Any]:
    """重建 ``arch/REGISTRY.json``；findings 非空时**不写**（fail-closed）。"""
    document, findings = registry_document(root, events)
    if findings:
        return {"ok": False, "findings": findings, "registry": None, "written": False}
    orphans = sorted(set(document.get("orphans", ())) | set(additional_orphans))
    if orphans:
        document["orphans"] = orphans
    if dry_run:
        return {"ok": True, "findings": [], "registry": document, "written": False}
    target = Path(root) / REGISTRY
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.tmp-{os.getpid()}")
    temporary.write_text(
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    os.replace(temporary, target)
    return {"ok": True, "findings": [], "registry": document, "written": True}


def load_registry(root: str | Path) -> dict[str, Any]:
    """读投影（只是缓存，不是真值）；缺失时返回空投影，不报错。"""
    try:
        data = json.loads((Path(root) / REGISTRY).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return {"schema": REGISTRY_SCHEMA, "archs": []}
    return data if isinstance(data, dict) else {"schema": REGISTRY_SCHEMA, "archs": []}


def body_for(root: str | Path, arch_id: str, revision: int) -> str | None:
    """取某个已注册 revision 的正文：先快照，再 ``arch/<id>.md``（仅当 revision 相符）。

    第二条是 legacy bridge：``@2`` 时代没有快照，正文文件本身就是当前已注册内容。
    """
    path = snapshot_path(root, arch_id, revision)
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        pass
    current = Path(root) / ARCH_DIR / f"{arch_id}.md"
    try:
        text = current.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    block, findings = parse_arch(text)
    if block is None or findings:
        return None
    if block.get("revision") != revision:
        return None
    return text


def read_working_block(root: str | Path, arch_id: str) -> dict[str, Any] | None:
    path = Path(root) / ARCH_DIR / f"{arch_id}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    block, findings = parse_arch(text)
    if block is None or findings:
        return None
    return block


__all__ = [
    "ARCH_DIR",
    "REGISTRY",
    "REGISTRY_SCHEMA",
    "body_for",
    "digest_text",
    "load_registry",
    "rebuild",
    "registry_document",
    "read_working_block",
    "snapshot_path",
    "snapshot_rel",
    "verify_payload",
    "write_snapshot",
]
