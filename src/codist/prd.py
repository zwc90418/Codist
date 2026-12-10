"""PRD 校验与注册入口。

``check`` 只读；``register`` 先跑同一套全量校验，通过后按顺序写：

1. ``prd.registered`` 事件（真值，最先落）；
2. ``prd/<id>.rev<n>.json``（校验产物，可由事件与 md 重建）；
3. ``prd/REGISTRY.json``（索引）。

崩溃后重跑即可补齐后两步；重复注册幂等，不产生新事件。
契约见 ``docs/PRD.draft.md``。

注册前还要过**需求覆盖门禁**（``codist.sources``）：项目一旦有
``reqdiscuss/<project>/``，锚点没判完、或者某条 REQ 没回指认领它的锚点，
就拒绝注册（``E_SRC_COVERAGE_OPEN``）。已注册的同版本重放不受影响。

同一道门上还有**锚点单调基线**（REQ-114 后半句）：新版本注册时历史锚点不得消失、
判定不得降级（``prd`` → ``to_prd`` / ``out_of_scope`` 之类），基线缺失或不可读
按「判不了即拒」处理（``E_ANCHOR_MISSING``）。判据与 ``codist.sources`` 是同一个
函数，注册门与 ``sources check`` 不许分叉。

``check`` 还有一条**契约债棘轮**（R1 / AC-141）：``docs/prd-contract-baseline.json``
按 ``(prd.id, prd.revision, prd.hash)`` 冻结已注册 PRD 的存量契约债。命中基线的
block 降级为 warn ``E_PRD_CONTRACT_DEBT``，基线外的新债仍是 block；PRD 升版即
``E_PRD_BASELINE_PIN`` 强制重新冻结。判据在 ``codist.prd_contract_baseline``。
``register`` 与 ``check`` 共用 :func:`_verdict` 这一个判定面：注册不再绕过基线，
带已冻结存量债的 PRD 可以升版，基线外的新债照旧拒绝。

退出码：0 pass / 2 reject（含用法错误与未知的 ``--fail-on`` 码）/
3 ``--fail-on`` 点名码命中或内部/调用错误 / 4 账本被占用（可重试）。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable, Sequence

from .canonical import prd_digest, prd_hash
from .codes import CODES, finding
from .ledger_store import Ledger, LedgerBusy, LedgerError, visible_read_scope
from . import arch_impact, clock, drawing_archive, ledger_time_view, prd_contract_baseline, prd_registry, registration_transaction, review_record_gate
from .prd_checks import check_consistency, check_glossary, check_semantics
from .prd_consistency import check_requirement_refs
from .prd_parse import parse_document as parse_document
from . import prd_registration
from .prd_registration import (
    REGISTRATION_SCHEMA,
    ConfirmationMismatch,
    IdentityError,
    check_registry,
    identity_findings,
    signature_problems,
    write_confirmation,
)
from .prd_registry import append_registry, load_registry, write_artifact
from .prd_registry import read_document as read_document, read_source as read_source
from .prd_schema import check_ids, check_structure
from .sources_model import gate_findings


def validate_machine(
    block: dict[str, Any],
    *,
    stage: str = "full",
    registry_entries: Iterable[dict[str, Any]] = (),
    ledger_events: Iterable[dict[str, Any]] | None = None,
    artifact_dir: str | Path | None = None,
) -> list[dict[str, str]]:
    """校验机器块。``stage="list"`` 只做确认前的自检，不碰 registry。"""
    if stage not in {"list", "full"}:
        raise ValueError(f"未知阶段：{stage}")

    findings: list[dict[str, str]] = []
    check_structure(block, stage, findings)
    if findings:  # 结构错短路，避免后续检查产生噪音
        return findings

    check_ids(block, findings)
    if stage == "full":
        check_registry(
            block,
            registry_entries,
            findings,
            ledger_events=ledger_events,
            artifact_dir=artifact_dir,
        )
    check_semantics(block, stage, findings)
    if stage == "full":
        check_consistency(block, findings)
    return findings


def check_file(
    path: str | Path,
    *,
    stage: str = "full",
    root: str | Path = ".",
    include_warnings: bool = False,
    today: date,
) -> list[dict[str, str]]:
    """读一份 PRD 并校验；返回 findings（空列表即通过）。

    ``today`` 是契约债基线的“今天”：CLI 传系统日期，测试传固定日期，纯判定
    （:func:`codist.prd_contract_baseline.evaluate`）只收参数、不读墙钟。
    """
    return _verdict(
        path,
        root,
        stage=stage,
        include_warnings=include_warnings,
        today=today,
    )


def _verdict(
    path: str | Path,
    root: str | Path = ".",
    *,
    stage: str = "full",
    include_warnings: bool = False,
    today: date,
    registry_entries: Iterable[dict[str, Any]] | None = None,
    source: tuple[str | None, dict[str, Any] | None, list[dict[str, str]]] | None = None,
) -> list[dict[str, str]]:
    """``check`` 与 ``register`` 共用的唯一判定面。

    这里依次跑机器块校验、签名身份、术语表、需求引用，再按
    ``docs/prd-contract-baseline.json`` 做 AC-141 存量债降级，最后按
    ``include_warnings`` 过滤。基线语义只在这一处实现：注册不能另起一套，
    否则“带已冻结存量债升版”会在注册这一步失效。

    ``registry_entries`` 只为注册保留原有调用面：注册只拿 registry 判版本唯一性，
    与 ``check`` 的 ``_full``（额外读账本与产物目录）有别；两者的判定顺序与
    基线降级完全相同。``source`` 让注册复用同一份已读入的正文，避免锁内二次读盘。
    """
    if source is None:
        text, block, parse_findings = read_source(path)
    else:
        text, block, parse_findings = source
    if block is None or parse_findings:
        return parse_findings
    if stage == "list":
        findings = validate_machine(block, stage="list")
    elif registry_entries is None:
        findings = _full(block, root)
    else:
        findings = validate_machine(
            block, stage="full", registry_entries=registry_entries
        )
    check_signature_identity(block, root, findings, stage=stage)
    check_glossary(block, findings, text)
    check_requirement_refs(block, root, findings)
    # R1 棘轮：AC-141 的存量契约债按 (prd.id, prd.revision, prd.hash) 钉版本降级；
    # 基线外的新 finding 仍是 block，基线里没有对应 finding 的条目报 stale。
    # 只有被校验的是**本项目注册位**（<root>/prd/）里的 PRD 时才套这份基线：拿
    # 项目基线去 PIN 一份外部夹具文件，会把“别的 PRD”误报成版本不符。
    if _baseline_applies(path, root):
        baseline = prd_contract_baseline.load(
            Path(root) / prd_contract_baseline.RELATIVE_PATH
        )
        if baseline is not None:
            findings = prd_contract_baseline.evaluate(
                findings, block, baseline, today=today
            )
    if not include_warnings:
        findings = [f for f in findings if f.get("severity") != "warn"]
    return findings


def _baseline_applies(path: str | Path, root: str | Path) -> bool:
    """被校验文件是否位于该项目的 ``prd/`` 注册位（基线只描述这个位置的文件）。"""
    try:
        return Path(path).resolve().is_relative_to((Path(root) / "prd").resolve())
    except OSError:  # pragma: no cover - 路径解析失败按“不适用”处理
        return False


def _registered_event(root: str | Path, block: dict[str, Any]) -> dict[str, Any] | None:
    """账本里与这份正文同一版本的事件 payload（``prd_id`` / ``revision`` / ``prd_hash`` 同值）。"""
    prd_id, revision = block.get("prd_id"), block.get("revision")
    if not isinstance(prd_id, str) or not isinstance(revision, int):
        return None
    content_hash = prd_hash(block)
    try:
        for event in Ledger(root).events():
            payload = event.get("payload") if isinstance(event, dict) else None
            if (
                isinstance(event, dict)
                and event.get("type") == "prd.registered"
                and isinstance(payload, dict)
                and payload.get("prd_id") == prd_id
                and payload.get("revision") == revision
                and payload.get("prd_hash") == content_hash
            ):
                return payload
    except (LedgerError, OSError):
        return None
    return None


def _identity_code(code: str) -> str:
    """把身份判定的内部码映射到已登记的 PRD 码（R4：不临时发明新码）。"""
    return "E_FIELD_OUT_OF_RANGE" if code == "E_IDENTITY_UNAUTHORIZED" else "E_REGISTRY_MISMATCH"


def check_signature_identity(
    block: dict[str, Any],
    root: str | Path,
    findings: list[dict[str, str]],
    *,
    stage: str = "full",
) -> None:
    """REQ-109 / AC-133：签名身份必须与实际签署者、账本事实对得上。

    - 新签名（账本里还没有这一版）：``operator`` 必须带 ``authorization``；没有显式授权
      的任何路径都不得写出 ``confirmed_by: "operator"``；
    - 已注册版本：历史内容不追溯（``prd`` 侧 ratchet），但账本 ``confirmed_by`` 与
      ``confirmation.by`` 不一致即拒；新格式事件（带 ``validator``）缺字段即拒。

    码只用已登记的 PRD 码：取值越界归 ``E_FIELD_OUT_OF_RANGE``（签名者/授权来源），
    账本与正文对不上归 ``E_REGISTRY_MISMATCH``。``full`` 阶段里「签名者不在闭集」
    由 ``check_consistency`` 报，这里不重复报同一条。
    """
    confirmation = block.get("confirmation")
    if not isinstance(confirmation, dict):
        return  # 缺 confirmation 由 check_consistency 报（list 阶段不判签名）
    payload = _registered_event(root, block)
    if payload is None:
        by, authorization = confirmation.get("by"), confirmation.get("authorization")
        problems = signature_problems(by, authorization)
        if stage == "full":
            # 闭集之外的身份由 check_consistency 统一报，避免同一条两次。
            problems = [item for item in problems if item["kind"] != "signer"]
        for problem in problems:
            findings.append(finding(
                "E_FIELD_OUT_OF_RANGE", "/confirmation/by", problem["message"]))
        return
    for item in identity_findings(confirmation, payload=payload):
        findings.append(finding(_identity_code(item["code"]), item["path"], item["message"]))


def _record_identity_denial(
    root: str | Path, path: str | Path, problems: list[str], attempted_by: Any
) -> None:
    """越权代签被拒时留痕（``capability.denied``）：拒绝本身也要能从账本读出来。"""
    try:
        block, _ = read_document(path)
    except (OSError, ValueError, UnicodeError):
        block = None
    prd_id = block.get("prd_id") if isinstance(block, dict) else None
    role = "operator" if attempted_by == "operator" else "worker"
    try:
        Ledger(root).append(
            "capability.denied",
            {"role": "validator", "id": "codist.prd"},
            {"kind": "prd", "id": prd_id if isinstance(prd_id, str) else "unknown"},
            {
                "attempted_type": "prd.confirm",
                "actor_role": role,
                "actor_id": str(attempted_by),
                "reason": "签署身份不可核：" + "；".join(problems),
            },
        )
    except (LedgerError, OSError):
        return


def _full(block: dict, root: str | Path) -> list[dict[str, str]]:
    entries = load_registry(root)
    events = Ledger(root).verified_events()
    return validate_machine(
        block,
        stage="full",
        registry_entries=entries,
        ledger_events=events,
        artifact_dir=Path(root) / "prd",
    )


def _registered_payload(
    block: dict[str, Any], content_hash: str, digest: str
) -> dict[str, Any]:
    """``prd.registered`` payload：签署者与执行工具是两个字段（REQ-109）。

    ``confirmed_by`` 记**实际签署者**（默认 agent），``validator`` 记**执行写入的工具**；
    代签时另记 ``authorization``（操作员的授权来源）。``schema`` 是新格式标记，
    让账本读得出「这条事件带完整身份」，历史事件按 ratchet 不追溯。
    """
    confirmation = block["confirmation"]
    payload = {
        "schema": REGISTRATION_SCHEMA,
        "prd_id": block["prd_id"],
        "revision": block["revision"],
        "prd_hash": content_hash,
        "digest": digest,
        "title": block["title"],
        "req_count": len(block["requirements"]),
        "ac_count": len(block["acceptance"]),
        "confirmed_by": confirmation["by"],
        "confirmed_at": confirmation["at"],
        "validator": prd_registration.VALIDATOR,
    }
    if isinstance(confirmation.get("authorization"), str):
        payload["authorization"] = confirmation["authorization"]
    return payload


def _ensure_event(ledger: Ledger, block: dict[str, Any], content_hash: str) -> dict[str, Any]:
    """Read the committed event required to rebuild a registration projection."""
    existing = ledger.find_event(
        "prd.registered", prd_id=block["prd_id"], revision=block["revision"], prd_hash=content_hash,
    )
    if existing is None:
        raise registration_transaction._denied()
    return existing


def _visible_prd_event(
    events: Sequence[dict[str, Any]], prd_id: str, revision: int, content_hash: str | None = None
) -> dict[str, Any] | None:
    for ev in events:
        if ev.get("type") != "prd.registered":
            continue
        p = ev.get("payload") or {}
        if p.get("prd_id") == prd_id and p.get("revision") == revision:
            if content_hash is None or p.get("prd_hash") == content_hash:
                return ev
    return None


def _visible_registry_entries(root: str | Path, events: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for ev in events:
        if ev.get("type") != "prd.registered":
            continue
        p = ev.get("payload") or {}
        key = (p.get("prd_id"), p.get("revision"))
        if isinstance(key[0], str) and type(key[1]) is int and key not in seen:
            seen.add(key)
            entries.append({"prd_id": key[0], "revision": key[1], "prd_hash": p.get("prd_hash", ""), "digest": p.get("digest", ""), "at": ev.get("at", "")})
    if entries or (Path(root) / "ledger" / "current.jsonl").is_file():
        return entries
    return load_registry(root)


def _coverage_open(findings: list[dict[str, str]]) -> dict[str, str]:
    """把覆盖账本上的逐条问题收成一条注册侧 finding（明细由 sources check 给）。"""
    counts = Counter(item["code"] for item in findings)
    detail = "、".join(f"{code}×{number}" for code, number in sorted(counts.items()))
    return finding(
        "E_SRC_COVERAGE_OPEN",
        "/requirements",
        f"需求讨论的覆盖检查未通过（{detail}）；"
        "跑 {python} -m codist.sources check --prd <本文件> 看逐条明细",
    )


def _review_gate(
    root: str | Path,
    block: dict[str, Any],
    digest: str,
    path: str | Path | None = None,
    snapshot: bytes | None = None,
    *,
    now: datetime | None = None,
    ledger: Ledger | None = None,
    tx: registration_transaction._Transaction | None = None,
) -> list[dict[str, str]]:
    """生效点之后，交共享评审门校验锁内首次读入的快照（REQ-100/131）。"""
    at = now.isoformat() if now is not None else None
    prd_id, revision = block.get("prd_id"), block.get("revision")
    if not isinstance(prd_id, str) or not isinstance(revision, int):
        return []
    inputs = dict(
        kind="prd",
        artifact_id=prd_id,
        revision=revision,
        digest=digest,
        path=path,
        snapshot=snapshot,
        pins=[],
        scope=review_record_gate.prd_review_scope(block),
    )
    if tx is not None:
        return tx.verify_receipt(**inputs)
    if not registration_transaction.prd_review_required((ledger or Ledger(root)).verified_events(), at):
        return []
    return review_record_gate.gate(root, **inputs, now=at)


def register_file(
    path: str | Path, *, root: str | Path = ".",
    now: datetime | None = None, today: date | None = None,
) -> dict[str, Any]:
    """Phase A 锁外准备与不可变快照 → Phase B 锁内中央写事务 → Phase C 锁外投影。"""
    base = Path(root).resolve()
    ledger = Ledger(base)
    try:
        target = registration_transaction.resolve_candidate_path(base, path)
    except review_record_gate.GateInputsUnreadable as exc:
        return {"ok": False, "findings": exc.findings}
    text, block, parse_findings = read_source(target)
    if block is None or parse_findings:
        return {"ok": False, "findings": parse_findings}
    prd_id, revision = block["prd_id"], block["revision"]
    content_hash = prd_hash(block)
    digest = prd_digest(block["requirements"], block["acceptance"])
    pref_visible, expected_head, pref_now = registration_transaction.preflight_visible(ledger)
    day = today if today is not None else arch_impact.verdict_day(pref_now, None)
    with visible_read_scope(base, pref_visible):
        verdict = _verdict(
            target, base, stage="full", include_warnings=True, today=day,
            registry_entries=_visible_registry_entries(base, pref_visible),
            source=(text, block, parse_findings),
        )
    findings = [item for item in verdict if item.get("severity") != "warn"]
    if findings:
        return {"ok": False, "findings": findings}
    warnings = [item for item in verdict if item.get("severity") == "warn"]
    other_vis = _visible_prd_event(pref_visible, prd_id, revision)
    if other_vis is not None and (other_vis.get("payload") or {}).get("prd_hash") != content_hash:
        return {"ok": False, "findings": [finding("E_REVISION_REWRITTEN", "/revision", f"账本已注册 {prd_id} rev{revision} 且内容哈希不同；同版本不许改写")]}
    replay_vis = _visible_prd_event(pref_visible, prd_id, revision, content_hash)
    prepared_receipt: registration_transaction.PreparedReceipt | None = None
    snap_path: Path | None = None
    snap_sha: str | None = None
    if replay_vis is None:
        gate = gate_findings(base, block)
        if gate:
            return {"ok": False, "findings": [_coverage_open(gate)]}
        from .sources import registration_baseline

        baseline = registration_baseline(base)
        if baseline:
            return {"ok": False, "findings": baseline}
        prepared_receipt = registration_transaction.prepare_receipt(
            base, kind="prd", artifact_id=prd_id, revision=revision, digest=content_hash,
            path=target, snapshot=text.encode("utf-8") if isinstance(text, str) else None,
            pins=[], scope=review_record_gate.prd_review_scope(block),
            events=pref_visible, at=pref_now.isoformat(),
        )
        if any(f.get("severity") != "warn" for f in prepared_receipt.findings):
            return {"ok": False, "findings": prepared_receipt.findings}
        try:
            snap_path, snap_sha, _ = prd_registry.write_immutable_artifact(base, block, content_hash, digest)
        except drawing_archive.SnapshotConflictError as exc:
            return {"ok": False, "findings": [finding(exc.code, "/revision", exc.detail)]}
    else:
        snap_sha_box: dict[str, str] = {}
        ok, reason = prd_registry.verify_snapshot_artifact(
            base, prd_id, revision, content_hash, digest, event_payload=replay_vis["payload"], sha_out=snap_sha_box,
        )
        if not ok:
            code = "E_CONFIRMATION_STALE" if "E_CONFIRMATION_STALE" in reason else "E_REGISTRY_MISMATCH"
            return {"ok": False, "findings": [finding(code, "/confirmation/projection" if code == "E_CONFIRMATION_STALE" else "/artifact", reason)]}
        snap_path = base / "prd" / f"{prd_id}.rev{revision}.json"
        snap_sha = snap_sha_box["sha256"]

    actor = {"role": "validator", "id": "codist.prd"}
    obj = {"kind": "prd", "id": prd_id, "rev": revision}
    payload = _registered_payload(block, content_hash, digest)
    with registration_transaction.begin(base, ledger, entrypoint_id="prd.register", expected_head=expected_head) as tx:
        if tx.cas_conflict is not None:
            return {"ok": False, "findings": [{"code": "E_HEAD_MISMATCH", "severity": "block", "path": "/ledger", "message": "注册期间账本链尾已改变"}]}
        visible = tx.events
        locked_other = _visible_prd_event(visible, prd_id, revision)
        if locked_other is not None and (locked_other.get("payload") or {}).get("prd_hash") != content_hash:
            return {"ok": False, "findings": [finding("E_REVISION_REWRITTEN", "/revision", f"账本已注册 {prd_id} rev{revision} 且内容哈希不同；同版本不许改写")]}
        locked_replay = _visible_prd_event(visible, prd_id, revision, content_hash)
        if locked_replay is not None:
            if snap_path is None or snap_sha is None:
                return {"ok": False, "findings": [{"code": "E_HEAD_MISMATCH", "severity": "block", "path": "/ledger", "message": "注册期间可见状态已改变"}]}
            ok, reason = drawing_archive.verify_bounded_sha256(snap_path, snap_sha)
            if not ok:
                return {"ok": False, "findings": [finding("E_REGISTRY_MISMATCH", "/artifact", reason)]}
            outcome = tx.replay_visible("prd.registered", actor, obj, payload)
        else:
            if prepared_receipt is None or snap_path is None or snap_sha is None:
                return {"ok": False, "findings": [{"code": "E_HEAD_MISMATCH", "severity": "block", "path": "/ledger", "message": "注册期间可见状态已改变"}]}
            review_err = tx.approve_prepared_receipt(prepared_receipt)
            if review_err:
                return {"ok": False, "findings": review_err}
            ok, reason = drawing_archive.verify_bounded_sha256(snap_path, snap_sha)
            if not ok:
                return {"ok": False, "findings": [finding("E_REGISTRY_MISMATCH", "/artifact", reason)]}
            outcome = tx.commit("prd.registered", actor, obj, payload)
        try:
            event, already = registration_transaction.unwrap_registration_outcome(outcome)
        except LedgerBusy:
            raise
        except LedgerError as exc:
            return {"ok": False, "findings": [{"code": exc.code, "severity": "block", "path": "/ledger", "message": exc.detail}]}
        assert tx.view is not None
        visible_after, tx_moment = [ledger_time_view.thaw_value(e) for e in tx.view.visible], tx.moment
    artifact = prd_registry.rebuild_registry_from_events(base, visible_after, target_id=prd_id, target_rev=revision, min_cutoff=tx_moment, read_clock=ledger._read_clock)
    return {
        "ok": True, "prd_id": prd_id, "revision": revision, "prd_hash": content_hash, "digest": digest,
        "artifact": _display_path(artifact, base), "event_seq": event["seq"], "already": already, "warnings": warnings,
    }


def _display_path(path: Path, root: str | Path) -> str:
    """输出用 POSIX 相对路径，不把盘符或反斜杠带进机器可读结果。"""
    try:
        return path.resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _resign_prd(
    path: str | Path, *, by: str, at: str | None, authorization: str | None, root: str | Path
) -> dict[str, Any]:
    """N-04 专用重签路径：Phase A 保留原文 → Phase B 中央 write_tx(prd.resign) → Phase C 仅可见后原子替换。"""
    problems = prd_registration.signature_problems(by, authorization)
    if problems:
        raise IdentityError(problems)
    target = Path(path)
    raw = target.read_bytes()
    text = raw.decode("utf-8")
    block, findings = parse_document(text)
    if block is None or findings:
        raise ValueError("PRD 机器块不可用；先跑 codist.prd check --stage list")
    digest, phash = prd_registration.confirmation_hash(block), prd_hash(block)
    existing_conf = block.get("confirmation")
    if not isinstance(existing_conf, dict):
        raise ValueError("--resign 需要已有 confirmation：这是首次签名，用 ``prd confirm``；升版后摘要不符时才用 ``prd confirm --resign``")
    if existing_conf.get("digest") == digest:
        return {"ok": True, "already": True, "digest": digest, "prd_hash": phash, "prd_id": block.get("prd_id"),
                "revision": block.get("revision"), "wrote": False, "superseded": None, "registration": None, "debt": []}
    superseded = prd_registration._superseded_signature(existing_conf)
    ledger = Ledger(root)
    _, expected_head, _ = registration_transaction.preflight_visible(ledger)
    prd_id, revision = block["prd_id"], block["revision"]
    actor = {"role": "validator", "id": prd_registration.VALIDATOR}
    obj = {"kind": "prd", "id": prd_id, "rev": revision}

    def decide(view: ledger_time_view.WriteView) -> ledger_time_view.WritePlan:
        vis_same = next(
            (ev for ev in view.visible if ev.get("type") == "prd.resigned"
             and (p := ev.get("payload") or {}).get("prd_id") == prd_id
             and p.get("revision") == revision and p.get("digest") == digest),
            None,
        )
        signed_at = vis_same["payload"]["confirmed_at"] if (vis_same is not None and at is None) else view.stamp_at
        payload: dict[str, Any] = {
            "prd_id": prd_id, "revision": revision, "prd_hash": phash, "digest": digest,
            "confirmed_by": by, "confirmed_at": signed_at, "superseded": dict(superseded),
            "validator": prd_registration.VALIDATOR,
        }
        if authorization is not None:
            payload["authorization"] = authorization
        f_actor = ledger_time_view.freeze_value(actor)
        f_obj = ledger_time_view.freeze_value(obj)
        f_intent = {k: v for k, v in ledger_time_view.freeze_value(payload).items() if k != "confirmed_at"}
        return ledger_time_view.WritePlan(
            action="append", event_type="prd.resigned", actor=actor, obj=obj, payload=payload,
            key_match=lambda ev: ev.get("type") == "prd.resigned" and (p := ev.get("payload") or {}).get("prd_id") == prd_id and p.get("revision") == revision and p.get("digest") == digest,
            semantic_match=lambda ev: ev.get("type") == "prd.resigned" and ev.get("object") == f_obj and ev.get("actor") == f_actor and ev.get("cause_seq") is None and isinstance(ev.get("payload"), dict | ledger_time_view.MappingProxyType) and {k: v for k, v in ev["payload"].items() if k != "confirmed_at"} == f_intent,
            relevant=lambda ev: ev.get("type") == "prd.resigned" and (p := ev.get("payload") or {}).get("prd_id") == prd_id and p.get("revision") == revision,
        )

    with ledger.write_tx(
        "prd.resign", explicit_at=at, expected_head=expected_head, decide=decide,
        format_stamp=lambda dt: dt.astimezone().isoformat(timespec="seconds"),
        read_clock=lambda: clock.utc_now(),
    ) as session:
        assert session.outcome is not None
        event, already = registration_transaction.unwrap_registration_outcome(session.outcome)

    ep = event["payload"]
    updated = dict(block)
    conf: dict[str, Any] = {"by": ep["confirmed_by"], "at": ep["confirmed_at"], "digest": ep["digest"]}
    if isinstance(ep.get("authorization"), str):
        conf["authorization"] = ep["authorization"]
    updated["confirmation"] = conf
    new_text = prd_registration._replace_machine_block(text, updated)
    new_block, new_findings = parse_document(new_text)
    if new_block is None or new_findings or prd_hash(new_block) != phash or prd_hash(new_block) != ep["prd_hash"]:
        raise ValueError("重签后机器块漂移或不可解析；拒绝落盘")
    prd_registry.replace_prd_text_cas(target, raw, new_text.encode("utf-8"))
    return {
        "ok": True, "already": already, "digest": ep["digest"], "prd_hash": phash,
        "prd_id": prd_id, "revision": revision, "wrote": True,
        "superseded": dict(ep["superseded"]), "registration": None, "debt": [],
    }


def confirm(
    path: str | Path,
    *,
    by: str = prd_registration.DEFAULT_SIGNER,
    at: str | None = None,
    authorization: str | None = None,
    resign: bool = False,
    root: str | Path = ".",
) -> dict[str, Any]:
    """重算 requirements + acceptance 摘要并写 confirmation；不改正文。

    ``by`` 默认 ``agent``（REQ-109）：没有显式授权时任何路径都不得写出 operator。
    ``resign=True`` 走专用中央重签路径（REQ-111 / N-04）。
    """
    if resign:
        return _resign_prd(path, by=by, at=at, authorization=authorization, root=root)
    stamp = at or clock.utc_now().astimezone().isoformat(timespec="seconds")
    return write_confirmation(path, by=by, at=stamp, authorization=authorization, resign=False, record=None)


#: 旧调用面的兼容别名；图纸 produces 的符号是 ``prd#confirm``。
confirm_file = confirm


def _parse_fail_on(values: Sequence[str]) -> tuple[list[str], str | None]:
    """把重复/逗号分隔的 ``--fail-on`` 解析成码表；空码与未知码不静默忽略。

    返回 ``(codes, error)``：``error`` 非空时调用方必须直接拒绝（退出 2），
    不得继续用残缺的码表跑校验。
    """
    codes: list[str] = []
    for value in values:
        for token in value.split(","):
            code = token.strip()
            if not code:
                return [], "E_FAIL_ON_EMPTY: --fail-on 不接受空码（可重复或逗号分隔）"
            if code not in CODES:
                return [], (
                    f"E_FAIL_ON_UNKNOWN: 未登记的校验码 {code!r}；"
                    f"--fail-on 只接受码表里的码（如 E_AC_UNREACHABLE）"
                )
            if code not in codes:
                codes.append(code)
    return codes, None


def _fail_on_hits(
    findings: Iterable[dict[str, str]], codes: Iterable[str]
) -> list[dict[str, str]]:
    """只把**指定码**升为 blocking；其余 warning 保持原样（不顺手全升）。"""
    wanted = set(codes)
    return [item for item in findings if item.get("code") in wanted]


class _ArgumentParser(argparse.ArgumentParser):
    """用法错误返回 3，不占用 2（2 表示校验拒绝）。"""

    def error(self, message: str) -> None:  # pragma: no cover - argparse 调用
        raise ValueError(message)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="python -m codist.prd")
    subcommands = parser.add_subparsers(dest="command", required=True)

    check = subcommands.add_parser("check", help="只读校验一份 PRD")
    check.add_argument("file", help="PRD 路径，如 prd/PRD-0001.md")
    check.add_argument(
        "--stage",
        choices=("list", "full"),
        default="full",
        help="list = 确认前自检；full = 正式校验（含 registry 与确认摘要）",
    )
    check.add_argument(
        "--fail-on",
        action="append",
        default=[],
        metavar="CODE",
        help="把指定码当 blocking：命中即以 3 退出（可重复，也可逗号分隔）",
    )
    check.add_argument("--strict", action="store_true", help="有 warning 即以 2 退出")

    register = subcommands.add_parser("register", help="校验通过后注册 PRD")
    register.add_argument("file", help="PRD 路径，如 prd/PRD-0001.md")
    for command in (check, register):
        command.add_argument("--root", default=".", help="项目根目录（registry 相对它定位）")
    check.add_argument("--now", type=arch_impact.clock_arg, help="判定时钟（带时区 ISO-8601），日期口径为本地日历日")
    register.add_argument("--now", type=arch_impact.clock_arg, help=argparse.SUPPRESS)
    confirm_parser = subcommands.add_parser(
        "confirm", help="重算 content digest 并写 confirmation（不改正文）"
    )
    confirm_parser.add_argument("file", help="PRD 路径，如 prd/PRD-0001.md")
    confirm_parser.add_argument(
        "--by",
        default=prd_registration.DEFAULT_SIGNER,
        help="实际签署者：agent（默认）或 operator；operator 必须同时给 --authorized-by",
    )
    confirm_parser.add_argument(
        "--authorized-by",
        default="",
        metavar="operator@<时点或决定号>:<理由>",
        help="操作员的显式授权来源（代签时记进 confirmation.authorization 与账本）",
    )
    confirm_parser.add_argument(
        "--at", default="", help="注入时钟（ISO-8601 带时区）；缺省取当前时间"
    )
    confirm_parser.add_argument(
        "--resign",
        action="store_true",
        help="升版后重签：重算摘要、写新签名，旧签名（digest/at）进账本历史；同内容幂等",
    )
    confirm_parser.add_argument("--root", default=".", help="项目根目录（越权留痕与重签历史写这里的账本）")

    values = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parser.parse_args(values)
    except ValueError as exc:
        parser.print_usage(sys.stderr)
        print(f"codist.prd: {exc}", file=sys.stderr)
        message = str(exc)
        known = {"check", "register", "confirm"}
        # T04/C-05：未知子命令、缺子命令、缺必需参数退 2；已有子命令的
        # “选项值非法”（如 `--stage bogus`）保留既有的 3，不混为一类。
        if not values or values[0] not in known:
            return 2
        if "the following arguments are required" in message:
            return 2
        if "unrecognized arguments" in message:
            return 2
        return 3

    try:
        if args.command == "check":
            fail_on, fail_on_error = _parse_fail_on(args.fail_on)
            if fail_on_error is not None:
                print(fail_on_error, file=sys.stderr)
                return 2
            findings = check_file(
                args.file,
                stage=args.stage,
                root=args.root,
                include_warnings=True,
                today=(args.now or clock.utc_now()).astimezone().date(),
            )
            print(json.dumps(findings, ensure_ascii=False, indent=2))
            # ``--strict`` 提升所有 warning，``--fail-on`` 命中点名的码时退出 3。
            if args.strict:
                return 2 if findings else 0
            if _fail_on_hits(findings, fail_on):
                return 3
            return 0 if all(f.get("severity") == "warn" for f in findings) else 2

        if args.command == "confirm":
            result = confirm(
                args.file,
                by=args.by,
                at=args.at or None,
                authorization=args.authorized_by or None,
                resign=args.resign,
                root=args.root,
            )
            state = "已确认（未改动）" if result["already"] else "已写 confirmation"
            print(
                f"{result['prd_id']} rev{result['revision']} {state}："
                f"digest={result['digest']} prd_hash={result['prd_hash']}"
            )
            superseded = result.get("superseded")
            if isinstance(superseded, dict):
                # 旧签名不覆盖：把被取代的那一条读回来给操作员看（前后两条都在账本里）。
                print(
                    "旧签名入账本历史："
                    f"digest={superseded.get('digest')} at={superseded.get('at')}"
                )
            return 0

        result = register_file(args.file, root=args.root)
    except ConfirmationMismatch as exc:
        print(f"E_CONFIRMATION_MISMATCH: {exc}", file=sys.stderr)
        return 2
    except IdentityError as exc:
        if args.command == "confirm":
            _record_identity_denial(args.root, args.file, exc.problems, args.by)
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 2
    except LedgerBusy as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 4
    except LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"E_INPUT: {exc}", file=sys.stderr)
        return 2 if args.command == "confirm" else 3
    except ValueError as exc:
        if args.command == "confirm":
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 2
        raise
    except RuntimeError as exc:
        print(f"E_INTERNAL: {exc}", file=sys.stderr)
        return 3

    if not result["ok"]:
        print(json.dumps(result["findings"], ensure_ascii=False, indent=2))
        return 2
    summary = {
        key: result[key]
        for key in (
            "prd_id",
            "revision",
            "prd_hash",
            "digest",
            "artifact",
            "event_seq",
            "already",
            "warnings",
        )
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
