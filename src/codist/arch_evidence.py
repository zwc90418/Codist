"""ARCH 现状证据：文件/行引用必须真实（REQ-83）；``prd`` pin 必须对得上 registry。

``current_state`` 的证据只判“文件存在、行号不越界”，不判内容语义 —— 内容由评审读。
``@2`` 块额外读 ``prd/REGISTRY.json`` 核对 ``prd{id,rev,hash}``：登记存在、hash 相等、
且钉的是该 PRD 的最新已登记 rev。registry 读不了时 fail-closed，不静默跳过。
"""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

from . import arch_schema, prd_registry, slice_digest
from .arch_schema import finding, warning
from .canonical import prd_hash
from .ledger_store import Ledger, LedgerError


ARTIFACT_PATHS = frozenset({"prd/registry.json", "arch/registry.json", "drawings/registry.json",
                            "docs/plan.milestones.json", "ledger/head.json"})


def _evidence_kind(path: PurePosixPath) -> str | None:
    normalized = PurePosixPath(path.as_posix().casefold())
    if len(normalized.parts) > 1 and normalized.parts[0] == "src" and normalized.suffix == ".py":
        return "code"
    if len(normalized.parts) > 1 and normalized.parts[0] == "migrations":
        return "migration"
    name = normalized.as_posix()
    if name in {"pyproject.toml", "uv.lock", "poetry.lock"} or re.fullmatch(r"requirements[^/]*\.txt", name):
        return "dependency"
    if name in ARTIFACT_PATHS or re.fullmatch(r"prd/prd-0001\.rev[0-9]+\.json|arch/arch-0001\.rev[0-9]+\.md", name):
        return "artifact"
    return None


def check(block: dict[str, Any], root: str | Path = ".", *, events: list[dict[str, Any]] | None = None) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    base = Path(root)
    for index, claim in enumerate(block.get("current_state") or []):
        if not isinstance(claim, dict):
            findings.append(finding("E_ARCH_CLAIM", f"/current_state/{index}", "现状断言必须是对象"))
            continue
        evidence = claim.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            findings.append(finding("E_ARCH_EVIDENCE_MISSING", f"/current_state/{index}/evidence",
                                    "现状断言必须带至少一条证据"))
            continue
        for offset, item in enumerate(evidence):
            path = item.get("path") if isinstance(item, dict) else None
            if not isinstance(path, str) or not path.strip():
                findings.append(finding("E_ARCH_EVIDENCE", f"/current_state/{index}/evidence/{offset}",
                                        "证据缺 path"))
                continue
            target = base / path
            rel = PurePosixPath(path.replace("\\", "/"))
            if block.get("schema") == arch_schema.SCHEMA:
                if (not rel.parts or rel.is_absolute() or ".." in rel.parts or ":" in rel.parts[0]
                        or not target.resolve().is_relative_to(base.resolve())):
                    findings.append(finding("E_ARCH_EVIDENCE_UNKNOWN", f"/current_state/{index}/evidence/{offset}",
                                            "证据必须位于仓库内"))
                    continue
                if item.get("kind") in ("plan", "docs"):
                    findings.append(finding("E_ARCH_PLAN_ONLY_CLAIM", f"/current_state/{index}/evidence/{offset}/kind",
                                            "计划或设计文档不是现状证据"))
                    continue
                kind = _evidence_kind(rel)
                if kind is None or kind != item.get("kind"):
                    findings.append(finding("E_ARCH_EVIDENCE_KIND", f"/current_state/{index}/evidence/{offset}/kind",
                                            "证据路径不符合声明的 kind"))
                    continue
            if not target.is_file():
                findings.append(finding("E_ARCH_EVIDENCE_UNKNOWN", f"/current_state/{index}/evidence/{offset}",
                                        f"证据文件不存在：{path}"))
                continue
            line = item.get("line")
            if line is None:
                findings.append(finding("E_ARCH_EVIDENCE", f"/current_state/{index}/evidence/{offset}/line",
                                        "现状证据必须带 line（file+line）"))
                continue
            if not isinstance(line, int) or isinstance(line, bool) or line < 1:
                findings.append(finding("E_ARCH_EVIDENCE", f"/current_state/{index}/evidence/{offset}/line",
                                        "line 必须是正整数"))
                continue
            try:
                lines = target.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError):
                findings.append(finding("E_ARCH_EVIDENCE_UNKNOWN", f"/current_state/{index}/evidence/{offset}",
                                        f"无法读取 UTF-8 证据：{path}"))
                continue
            if line > len(lines):
                findings.append(finding("E_ARCH_EVIDENCE_LINE", f"/current_state/{index}/evidence/{offset}/line",
                                        f"行号越界：{path}:{line}"))
    findings.extend(check_prd_pin(block, base, events=events))
    return findings


def _is_registered_arch(block: dict[str, Any], root: Path, *, events: list[dict[str, Any]] | None = None) -> bool:
    """判断该 ARCH 的 ``(arch_id, revision, arch_hash)`` 是否已在账本注册。"""
    arch_id, revision = block.get("arch_id"), block.get("revision")
    if not isinstance(arch_id, str) or not isinstance(revision, int) or isinstance(revision, bool):
        return False
    try:
        digest = arch_schema.content_digest(block)
        ev = Ledger(root).verified_events() if events is None else events
    except (LedgerError, OSError, ValueError, RuntimeError, TypeError):
        return False
    return any(
        isinstance(event, dict)
        and event.get("type") == "arch.registered"
        and isinstance(event.get("payload"), dict)
        and event["payload"].get("arch_id") == arch_id
        and event["payload"].get("revision") == revision
        and event["payload"].get("arch_hash") == digest
        for event in ev
    )


def _read_prd_artifact(
    root: Path, prd_id: str, revision: int, expected_hash: Any
) -> dict[str, Any] | None:
    """读取并核验已注册 PRD 快照；缺失、畸形或哈希不符返回 ``None``（fail-closed）。"""
    if not isinstance(expected_hash, str) or not expected_hash:
        return None
    path = root / "prd" / f"{prd_id}.rev{revision}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    machine = data.get("machine") if isinstance(data, dict) else None
    if (
        not isinstance(machine, dict)
        or data.get("prd_hash") != expected_hash
        or prd_hash(machine) != expected_hash
    ):
        return None
    return machine


def _visible_prd_entries(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for ev in events:
        if not isinstance(ev, dict) or ev.get("type") != "prd.registered":
            continue
        payload = ev.get("payload")
        if not isinstance(payload, dict):
            continue
        pid, rev, phash = payload.get("prd_id"), payload.get("revision"), payload.get("prd_hash")
        if isinstance(pid, str) and type(rev) is int and isinstance(phash, str) and (pid, rev) not in seen:
            seen.add((pid, rev))
            rows.append({"prd_id": pid, "revision": rev, "prd_hash": phash, "at": ev.get("at", "")})
    return rows


def check_prd_pin(
    block: dict[str, Any], root: str | Path = ".", *, events: list[dict[str, Any]] | None = None
) -> list[dict[str, str]]:
    """``@2/@3/@4`` 的 prd pin：未注册候选必须钉最新；已注册 ARCH 走切片等价判定。"""
    if block.get("schema") not in arch_schema.DECLARED_SCHEMAS:
        return []
    base_root = Path(root)
    try:
        entries = prd_registry.load_registry(base_root)
    except (OSError, UnicodeDecodeError, RuntimeError) as exc:
        return [finding("E_ARCH_PRD_REGISTRY", "/prd", f"读不了 prd/REGISTRY.json：{exc}")]
    if events is not None:
        visible_prds = _visible_prd_entries(events)
        if visible_prds:
            entries = visible_prds
        elif entries and all("at" in row for row in entries if isinstance(row, dict)):
            entries = []
    findings = arch_schema.check_prd(block, entries)
    codes = {item.get("code") for item in findings}
    if codes & {"E_ARCH_PRD_UNKNOWN", "E_ARCH_PRD_HASH"}:
        return findings
    prd = block.get("prd")
    if not isinstance(prd, dict) or arch_schema.check_prd_shape(block):
        return findings
    prd_id, pinned_rev, pinned_hash = prd["id"], prd["rev"], prd["hash"]
    pinned_snap = base_root / "prd" / f"{prd_id}.rev{pinned_rev}.json"
    pinned_machine = _read_prd_artifact(base_root, prd_id, pinned_rev, pinned_hash)
    if pinned_snap.is_file() and pinned_machine is None:
        return [
            *findings,
            finding(
                "E_ARCH_PRD_MISMATCH",
                "/prd/hash",
                f"{pinned_snap.name} 的 prd_hash/machine 与 ARCH.prd 钉住的 {prd_id} rev{pinned_rev} 不符",
            ),
        ]
    if "E_ARCH_PRD_NOT_LATEST" not in codes:
        return findings
    if not _is_registered_arch(block, base_root, events=events):
        return findings
    mine = [
        entry for entry in entries
        if isinstance(entry, dict) and entry.get("prd_id") == prd_id
        and isinstance(entry.get("revision"), int) and not isinstance(entry.get("revision"), bool)
    ]
    latest_entry = max(mine, key=lambda item: item["revision"])
    latest_rev = latest_entry["revision"]
    latest_machine = _read_prd_artifact(base_root, prd_id, latest_rev, latest_entry.get("prd_hash"))
    sub = slice_digest.arch_prd_subscription(block)
    verdict = slice_digest.verify_upstream_pin("prd", pinned_machine, latest_machine, sub)
    if not verdict.equivalent:
        return findings
    digest_tag = (verdict.pinned_digest or "")[:12]
    return [
        warning(
            "W_ARCH_PRD_BEHIND_CLEAN",
            "/prd/rev",
            f"{prd_id} 已登记到 rev{latest_rev}，已注册 ARCH 钉 rev{pinned_rev} 但消费切片等价（{digest_tag}）",
        )
        if item.get("code") == "E_ARCH_PRD_NOT_LATEST" else item
        for item in findings
    ]
