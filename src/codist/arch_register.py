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
from collections.abc import Callable
from datetime import date, datetime
from functools import cache, partial
from pathlib import Path
from typing import Any

from . import arch_clock, arch_drivers, arch_evidence, arch_impact, arch_layers, arch_model
from . import arch_ratchet, arch_review, arch_schema, arch_snapshot, clock, debt_due, drawing_archive, ledger_store, ledger_time_view, plan_inputs, registration_transaction, review_record_gate
from .canonical import canonical_bytes, prd_hash
from .drawing_codes import is_blocking
from .ledger_store import Ledger, LedgerBusy, LedgerError
from .prd_parse import parse_document as parse_prd
# 模块级别名：四个注册门共用同一份 legacy 判定（``review_record_gate`` 的 legacy
# 分支把它原样转调）；既有接线测试按这个名字断言“不是各写一份判定”。
from .review_placeholder import require_record

type PrdInput = tuple[dict[str, Any] | None, dict[str, str] | None]


def load(
    path: str | Path, root: str | Path = "."
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """读 ARCH 正文并做结构 + 组件 ``req_refs`` 校验。"""
    return load_text(Path(path).read_bytes().decode("utf-8"), root)


def load_text(
    text: str, root: str | Path = ".", *, require_confirmation: bool = True,
    path: str | Path | None = None, review_snapshot: bytes | None = None,
    allow_planned_on_disk: bool = False, events: list[dict] | None = None,
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """校验已读入的正文。有 path 时做语义检查，有 review_snapshot 时过评审门。"""
    block, findings = arch_schema.parse(text)
    if block is None or findings:
        return block, findings
    if block.get("schema") != arch_schema.SCHEMA:
        return block, arch_schema.validate(block)
    try:
        if events is None:
            events = Ledger(root).verified_events()
    except (OSError, RuntimeError, ValueError) as exc:
        return block, [arch_schema.finding(
            "E_ARCH_REQ_UNREADABLE",
            "/ledger",
            f"账本不可读/不可验证（{exc}）：判不了该版本是否已注册，"
            "也就判不了组件需求是否被覆盖；先修 ledger 再接续 arch check/register",
        )]
    existing = _registered_event(block, events)
    registered = existing is not None and existing["payload"]["arch_hash"] == arch_schema.content_digest(block)
    read_prd = cache(lambda: _prd_block(root, block))
    prd_block, prd_problem = (None, None) if registered else read_prd()
    findings = arch_schema.validate(
        block, prd_block=prd_block, registered=registered, prd_problem=prd_problem,
        require_confirmation=require_confirmation,
    )
    if path is not None and not is_blocking(findings):
        findings.extend(check_block(block, root, text=text, events=events, allow_planned_on_disk=allow_planned_on_disk))
        if review_snapshot is not None:
            findings.extend(_placeholder_findings(block, root, path=path, read_prd=read_prd,
                                                  snapshot=lambda: review_record_gate.arch_draft_bytes(review_snapshot, block)))
    return block, findings


def _registered_event(block: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, Any] | None:
    """从已验证事件取该版本首次注册的事实。"""
    arch_id, revision = block.get("arch_id"), block.get("revision")
    return next((event for event in events if event["type"] == "arch.registered"
                 and event["payload"]["arch_id"] == arch_id
                 and event["payload"]["revision"] == revision), None)


def _prd_block(root: str | Path, block: dict[str, Any]) -> PrdInput:
    """取 **ARCH.prd 钉住版本** 的 PRD 机器块，并核验正文/快照哈希。

    事实链：``ARCH.prd.rev`` → ``prd/REGISTRY.json`` 的 ``prd_hash`` →
    当前 ``prd/<id>.md`` 重算 ``prd_hash`` 相等；若存在
    ``prd/<id>.rev<rev>.json`` 快照，快照的 ``prd_hash`` 与 ``machine`` 也必须
    相等。任何一环缺失/不符都返回 block finding，不拿未钉版工作稿当需求集合。
    """
    pinned = block.get("prd")
    if not isinstance(pinned, dict) or not isinstance(pinned.get("id"), str) or not isinstance(pinned.get("rev"), int) or not isinstance(pinned.get("hash"), str):
        return None, arch_schema.finding("E_ARCH_PRD_MISMATCH", "/prd", "ARCH.prd 缺可核验的 {id,rev,hash}")
    prd_id, revision, digest = pinned["id"], pinned["rev"], pinned["hash"]
    try:
        registry = json.loads((Path(root) / "prd" / "REGISTRY.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        return None, arch_schema.finding("E_ARCH_PRD_MISMATCH", "/prd", f"读不到 prd/REGISTRY.json，无法核验 {prd_id} rev{revision} 的 prd_hash")
    entries = registry.get("entries") if isinstance(registry, dict) else None
    entry = next((item for item in (entries or []) if isinstance(item, dict) and item.get("prd_id") == prd_id and item.get("revision") == revision), None)
    if entry is None:
        return None, arch_schema.finding("E_ARCH_PRD_MISMATCH", "/prd/rev", f"prd/REGISTRY.json 没有 {prd_id} rev{revision} 的登记")
    if entry.get("prd_hash") != digest:
        return None, arch_schema.finding("E_ARCH_PRD_HASH", "/prd/hash", f"{prd_id} rev{revision} 登记的 prd_hash 与 ARCH.prd.hash 不符")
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
    block: dict[str, Any], root: str | Path = ".", *, text: str | None = None,
    events: list[dict[str, Any]] | None = None, allow_planned_on_disk: bool = False,
    today: date | None = None,
    now: datetime | None = None,
) -> list[dict[str, str]]:
    """结构通过后共享的语义检查与告警，不含评审占位。"""
    findings = arch_model.check(block) + arch_layers.check(block) + arch_evidence.check(block, root, events=events)
    if block.get("schema") == arch_schema.SCHEMA:
        closed, day = debt_due.closed_milestones(events), today or arch_impact.verdict_day(now or clock.utc_now(), None)
        findings.extend(arch_drivers.check(block))
        findings.extend(arch_model.check_completeness(block, root, allow_planned_on_disk=allow_planned_on_disk))
        findings.extend(arch_ratchet.check_repository(Path(root), block["revision"], text=text, events=events,
                                                      arch_id=block["arch_id"], rollback="rollback_of" in block, now=now))
        ratchet_table = plan_inputs.load_debt_tables(root)["ratchet"]
        if ratchet_table["error"]:
            findings.append(arch_schema.finding("E_ARCH_RATCHET", "/ratchet", ratchet_table["error"]))
        else:
            due_entries, measured = [], {}
            for p, r in sorted(ratchet_table["rows"].items()):
                if not isinstance(r, dict):
                    findings.append(arch_schema.finding("E_ARCH_RATCHET", f"/ratchet/{p}", "棘轮条目必须是对象"))
                elif "path" in r and r["path"] != p:
                    findings.append(arch_schema.finding("E_ARCH_RATCHET", f"/ratchet/{p}/path", "棘轮条目不允许行内 path 覆盖表键"))
                elif "due" in r:
                    due_entries.append({**r, "path": p})
                    if type(r.get("lines")) is int:
                        measured[p] = r["lines"]
            if due_entries:
                findings.extend(arch_review.check_ratchet(due_entries, measured, block["revision"], closed_milestones=closed, today=day))
        findings += arch_clock.check(Path(root), block["revision"], closed_milestones=closed, today=day)
        findings += arch_layers.check_imports(block, root, closed_milestones=closed, today=day)
        if block.get("violations"):
            findings.append(arch_schema.finding("E_ARCH_RATCHET_NEW", "/violations", "rev19 无机器违反项；V1–V12 只在 gaps 登记"))
    findings.extend(arch_drivers.budget_warnings(block))
    return review_record_gate.dedupe_findings(findings)


def check_file(path: str | Path, root: str | Path = ".", *, require_review_record: bool = False, allow_planned_on_disk: bool = False) -> list[dict[str, str]]:
    report = check_report(path, root, require_review_record=require_review_record, allow_planned_on_disk=allow_planned_on_disk)
    return report["findings"] + report["warnings"]


def check_report(path: str | Path, root: str | Path = ".", *, require_review_record: bool = False, allow_planned_on_disk: bool = False) -> dict[str, list[dict[str, str]]]:
    raw = Path(path).read_bytes()
    _, findings = load_text(raw.decode("utf-8"), root, path=path, require_confirmation=False,
                            review_snapshot=raw if require_review_record else None, allow_planned_on_disk=allow_planned_on_disk)
    return _split_findings(findings)


def _split_findings(findings: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    return {"findings": [item for item in findings if item["severity"] != "warn"],
            "warnings": [item for item in findings if item["severity"] == "warn"]}


def _placeholder_findings(
    block: dict[str, Any],
    root: str | Path,
    *,
    path: str | Path | None = None,
    snapshot: bytes | str | Callable[[], bytes] | None = None,
    read_prd: Callable[[], PrdInput] | None = None,
    now: str | None = None,
    tx: registration_transaction._Transaction | None = None, arch_fixture: bool = False,
    events: list[dict[str, Any]] | None = None, prepared_out: list[Any] | None = None,
) -> list[dict[str, str]]:
    """复用已核验的 PRD，以及纯重钉证明和 @2 评审范围所需的上一版。"""
    arch_id, revision = block.get("arch_id"), block.get("revision")
    if not isinstance(arch_id, str) or not isinstance(revision, int):
        return []
    read_previous = cache(lambda: _previous_registered_block(root, arch_id, revision))
    read_pinned = read_prd or cache(lambda: _prd_block(root, block))
    scope: dict[str, list[str]] = {}
    warnings: list[dict[str, str]] = []

    def review_scope() -> dict[str, list[str]]:
        prd_block, prd_problem = read_pinned()
        scope.update(_review_scope(block, read_previous(), prd_block, prd_problem, warnings))
        return scope

    raw = snapshot.encode("utf-8") if isinstance(snapshot, str) else snapshot
    kwargs = dict(
        kind="arch", artifact_id=arch_id, revision=revision, digest=arch_schema.content_digest(block),
        path=path, snapshot=raw, pins=_upstream_pins(block), scope=review_scope,
        pin_only=_pin_only_proof(block, root, arch_id, revision, read_previous=read_previous),
    )
    if prepared_out is not None:
        prep = registration_transaction.prepare_receipt(root, **kwargs, arch_fixture=arch_fixture, events=events or [], at=now or "")
        prepared_out.append(prep)
        findings = list(prep.findings)
    else:
        verify = partial(review_record_gate.gate, root, now=now) if tx is None else partial(tx.verify_receipt, arch_fixture=arch_fixture)
        findings = verify(**kwargs)
    if scope and not scope["req_refs"]:
        for item in findings:
            if item["code"] == "E_FIELD_MISSING" and item["path"] == "/artifact/scope":
                item["message"] += "。本版没有可确定评审范围的组件 REQ 归属变化或 layers/modules 变更"
    return findings + warnings


def _upstream_pins(block: dict[str, Any]) -> list[dict[str, Any]]:
    """本版声明的必需上游 pin（ARCH 只有 ``prd``）；形状坏也照样交门判缺失。"""
    pinned = block.get("prd")
    if not isinstance(pinned, dict):
        return []
    return [{"kind": "prd", "id": pinned.get("id"), "rev": pinned.get("rev"), "hash": pinned.get("hash")}]


def _component_reqs(block: dict[str, Any]) -> set[str]:
    return {
        req for c in block.get("components") or [] if isinstance(c, dict)
        for req in c.get("req_refs") or [] if isinstance(req, str)
    }


def _review_scope(
    block: dict[str, Any], previous: dict[str, Any] | None,
    prd_block: dict[str, Any] | None, prd_problem: dict[str, str] | None, warnings: list[dict[str, str]],
) -> dict[str, list[str]]:
    refs = _component_reqs(block)
    if previous is not None:
        refs ^= _component_reqs(previous)
        if any(canonical_bytes(block.get(face)) != canonical_bytes(previous.get(face))
               for face in ("layers", "modules")):
            if prd_problem is not None:
                raise review_record_gate.GateInputsUnreadable([prd_problem])
            requirements = (prd_block or {}).get("requirements")
            if isinstance(requirements, list) and any(
                isinstance(req, dict) and req.get("req_id") == "REQ-94" for req in requirements
            ):
                refs.add("REQ-94")
            else:
                warnings.append(arch_schema.warning("W_ARCH_SCOPE_UNRESOLVED", "/prd",
                    "layers/modules 有变更，但钉住的 PRD 未声明 REQ-94，评审范围无法确定"))
    return {"anchors": [], "req_refs": sorted(refs), "ac_refs": [], "tasks": []}


def _pin_only_proof(
    block: dict[str, Any], root: str | Path, arch_id: str, revision: int,
    *, read_previous: Callable[[], dict[str, Any] | None] | None = None,
) -> bool:
    """上游 pin 变化，且除修订、确认与 PRD pin 外机器块逐字节相同。"""
    try:
        previous = read_previous() if read_previous else _previous_registered_block(root, arch_id, revision)
        if previous is None or _upstream_pins(block) == _upstream_pins(previous):
            return False
        excluded = {"revision", "confirmation", "prd"}
        design = {key: value for key, value in block.items() if key not in excluded}
        previous_design = {key: value for key, value in previous.items() if key not in excluded}
        return canonical_bytes(design) == canonical_bytes(previous_design)
    except (review_record_gate.GateInputsUnreadable, ValueError):
        return False


def _previous_registered_block(
    root: str | Path, arch_id: str, revision: int,
) -> dict[str, Any] | None:
    """账本选上一版，交叉核对投影与快照哈希。首次注册返回 None，复核失败交 @2 门诊断。"""
    from . import review_checks, review_store

    try:
        facts = review_checks._event_registrations(root, "arch", arch_id)
        previous = max((item for item in facts if item < revision), default=None)
        if previous is None:
            return None
        label = f"arch/{arch_id}.rev{previous}.md"
        if review_store.registered_content_hash(root, "arch", arch_id, previous) != facts[previous]:
            raise ValueError(f"{label} 的注册投影与账本事件不符")
        previous_block, problems = arch_schema.parse((Path(root) / label).read_text(encoding="utf-8"))
        if previous_block is None or problems:
            raise ValueError(f"{label} 里没有可解析的 codist-arch 机器块")
        if arch_schema.content_digest(previous_block) != facts[previous]:
            raise ValueError(f"{label} 的机器块内容哈希与账本事件不符")
        return previous_block
    except (review_store.StoreError, OSError, ValueError) as exc:
        raise review_record_gate.GateInputsUnreadable([arch_schema.finding(
            "E_FIELD_MISSING", "/artifact/scope",
            f"{arch_id} 的上一已注册版本复核失败（{exc}）：算不出本版评审范围，判不了即拒",
        )]) from exc


def _fail(report: dict[str, Any], code: str, path: str, msg: str, **extra: Any) -> dict[str, Any]:
    return {"ok": False, **report, "findings": [arch_schema.finding(code, path, msg)], **extra}

def _prepare_arch(
    root: Path, path: str | Path | None, events: list[dict[str, Any]], moment: datetime, *,
    require_review_record: bool, sign: Callable[..., str | None] | None = None,
    tx: registration_transaction._Transaction | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Phase A 准备（支持锁外两阶段与既有兼容调用）。"""
    try:
        target = tx.candidate_path(path) if tx is not None else registration_transaction.resolve_candidate_path(root, path)
        raw = target.read_bytes()
        text = raw.decode("utf-8")
    except review_record_gate.GateInputsUnreadable as exc:
        return None, {"ok": False, **_split_findings(exc.findings)}
    except UnicodeDecodeError as exc:
        return None, _fail({"warnings": []}, "E_ARCH_BLOCK_JSON", "/", f"候选文件不是 UTF-8（{exc}）")
    if sign is not None:
        d_blk, d_err = arch_schema.parse(text)
        if d_blk is None or d_err:
            return None, {"ok": False, **_split_findings(d_err)}
        if (text := sign(text, d_blk, moment, events)) is None:
            return None, {"ok": False, **_split_findings([])}
    with ledger_store.visible_read_scope(root, events):
        block, findings = load_text(text, root, events=events)
        if block is not None and not is_blocking(findings):
            findings.extend(check_block(block, root, text=text, events=events, now=moment))
        report = _split_findings(findings)
        if block is None or is_blocking(findings):
            return None, {"ok": False, **report}
        arch_id, revision, digest = block["arch_id"], block["revision"], arch_schema.content_digest(block)
        existing = _registered_event(block, events)
        if existing is not None and existing["payload"]["arch_hash"] != digest:
            return None, _fail(report, "E_ARCH_REVISION_REWRITTEN", "/revision", f"{arch_id} rev{revision} 已注册且内容 hash 不同（账本 {existing['payload']['arch_hash']}，本次 {digest}）：同版本不许改写")
        prep_ratchet = arch_ratchet.prepare_registration(root, block, text, events)
        if is_blocking(ratchet := arch_ratchet.verify_prepared_registration(prep_ratchet, events, now=moment)):
            return None, {"ok": False, **report, "findings": ratchet, "warnings": []}
        prep_box: list[Any] = []
        if existing is not None:
            if problems := arch_snapshot.verify_payload(root, existing["payload"]):
                return None, {"ok": False, **report, "findings": problems, "already": True}
            snapshot = existing["payload"].get("snapshot")
            if isinstance(snapshot, dict) and arch_snapshot.digest_text(text) != snapshot["sha256"]:
                snap_text = (root / snapshot["path"]).read_bytes().decode("utf-8")
                if not arch_snapshot.only_confirmation_differs(snap_text, text):
                    return None, _fail(report, "E_ARCH_REVISION_REWRITTEN", "/revision", f"{arch_id} rev{revision} 已注册快照正文不能改写")
        else:
            findings.extend(_placeholder_findings(block, root, path=target, snapshot=raw, now=moment.isoformat(),
                                                  tx=tx, arch_fixture=not require_review_record, events=events,
                                                  prepared_out=None if tx is not None else prep_box))
            report = _split_findings(findings)
            if is_blocking(findings):
                return None, {"ok": False, **report}
            if "rollback_of" in block and (problems := arch_impact.check_rollback_record(root, block, events)):
                return None, {"ok": False, **report, "findings": problems}
            try:
                snapshot = arch_snapshot.write_snapshot(root, arch_id, revision, text)
            except drawing_archive.SnapshotConflictError as exc:
                return None, _fail(report, exc.code, "/revision", exc.detail)
    return {"block": block, "arch_id": arch_id, "revision": revision, "digest": digest, "report": report,
            "prep_ratchet": prep_ratchet, "snapshot": snapshot, "prep_receipt": prep_box[0] if prep_box else None, "via_tx": tx is not None}, None

def _finish_arch_tx(
    root: Path, tx: registration_transaction._Transaction, prep: dict[str, Any], *,
    verify_sign: Callable[[list[dict[str, Any]], datetime], bool] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]] | None, datetime | None]:
    block, arch_id, revision, digest, report = prep["block"], prep["arch_id"], prep["revision"], prep["digest"], prep["report"]
    if tx.cas_conflict is not None:
        return _fail(report, "E_HEAD_MISMATCH", "/ledger", "注册期间账本链尾已改变"), None, None
    visible = tx.events
    if verify_sign is not None and not verify_sign(visible, tx.moment):
        return {"ok": False, **report, "findings": []}, None, None
    locked_ex = _registered_event(block, visible)
    if locked_ex is not None and locked_ex["payload"]["arch_hash"] != digest:
        return _fail(report, "E_ARCH_REVISION_REWRITTEN", "/revision", f"{arch_id} rev{revision} 已注册且内容 hash 不同"), None, None
    if is_blocking(ratchet := arch_ratchet.verify_prepared_registration(prep["prep_ratchet"], visible, now=tx.moment)):
        return {"ok": False, **report, "findings": ratchet, "warnings": []}, None, None
    actor, obj = {"role": "validator", "id": "codist.arch"}, {"kind": "arch", "id": arch_id, "rev": revision}
    if locked_ex is not None:
        snap = locked_ex["payload"].get("snapshot")
        if isinstance(snap, dict) and (snap_errs := arch_snapshot.bounded_snapshot_findings(root, snap["path"], snap["sha256"])):
            return {"ok": False, **report, "findings": snap_errs, "already": True}, None, None
        outcome = tx.replay_visible("arch.registered", actor, obj, arch_snapshot.event_payload(block, digest, snap))
    else:
        snap = prep["snapshot"]
        if not prep["via_tx"]:
            if prep["prep_receipt"] is None or not isinstance(snap, dict):
                return _fail(report, "E_HEAD_MISMATCH", "/ledger", "注册期间可见状态已改变"), None, None
            if is_blocking(rc_err := tx.approve_prepared_receipt(prep["prep_receipt"])):
                return {"ok": False, **report, "findings": rc_err}, None, None
        if isinstance(snap, dict) and (snap_errs := arch_snapshot.bounded_snapshot_findings(root, snap["path"], snap["sha256"])):
            return {"ok": False, **report, "findings": snap_errs}, None, None
        outcome = tx.commit("arch.registered", actor, obj, arch_snapshot.event_payload(block, digest, snap))
    event, already = registration_transaction.unwrap_registration_outcome(outcome)
    assert tx.view is not None
    return {"ok": True, "arch_id": arch_id, "revision": revision, "arch_hash": digest, "snapshot": event["payload"].get("snapshot"),
            "event_seq": event["seq"], "already": already, "event_at": event["at"], **report}, [ledger_time_view.thaw_value(e) for e in tx.view.visible], tx.moment

def _arch_ratchet_orphans_hook(base: Path, selected: list[dict[str, Any]], _hidden: list[dict[str, Any]]) -> tuple[Any, list[dict[str, str]]]:
    res = arch_ratchet.rebuild(base, selected, dry_run=True)
    return ((res["registry"] or {}).get("orphans", ()), []) if res["ok"] else ((), res["findings"])

def _publish_arch_registry(base: Path, visible_events: list[dict[str, Any]] | None, *, min_cutoff: datetime | None = None, read_clock: Callable[[], datetime] | None = None) -> dict[str, Any]:
    return arch_snapshot.publish_registry_from_events(base, visible_events, min_cutoff=min_cutoff, read_clock=read_clock, prepare_hook=_arch_ratchet_orphans_hook, read_verified_ledger=lambda b: ledger_store._LedgerHead.verified_events(Ledger(b)))

def register_file(
    path: str | Path, root: str | Path = ".", *, require_review_record: bool = True,
    sign: Callable[[str, dict[str, Any], datetime, list[dict[str, Any]]], str | None] | None = None,
    verify_sign: Callable[[list[dict[str, Any]], datetime], bool] | None = None, ledger: Ledger | None = None,
) -> dict[str, Any]:
    base, store = Path(root).resolve(), ledger or Ledger(Path(root).resolve())
    try:
        pref_vis, expected_head, pref_now = registration_transaction.preflight_visible(store)
        prep, err = _prepare_arch(base, path, pref_vis, pref_now, require_review_record=require_review_record, sign=sign)
        if err is not None or prep is None:
            return err or {"ok": False, "warnings": [], "findings": []}
        with registration_transaction.begin(base, store, entrypoint_id="arch.register", expected_head=expected_head) as tx:
            result, visible_after, tx_moment = _finish_arch_tx(base, tx, prep, verify_sign=verify_sign)
        if result["ok"] and visible_after is not None and not (pub := _publish_arch_registry(base, visible_after, min_cutoff=tx_moment, read_clock=store._read_clock))["ok"]:
            return {"ok": False, "warnings": result["warnings"], "findings": pub["findings"]}
        return result
    except LedgerBusy:
        raise
    except (LedgerError, OSError) as exc:
        return _fail({"warnings": []}, exc.code if isinstance(exc, LedgerError) else "E_ARCH_RATCHET", "/ledger", str(exc))

def _commit_registration(root: Path, path: str | Path | None, tx: registration_transaction._Transaction, *,
                         require_review_record: bool = True, sign: Callable[..., str | None] | None = None) -> dict[str, Any]:
    """兼容既有锁内测试调用；生产路径须使用 register_file 两阶段入口。"""
    prep, err = _prepare_arch(root, path, tx.events, tx.moment, require_review_record=require_review_record, sign=sign, tx=tx)
    if err is not None or prep is None:
        return err or {"ok": False, "warnings": [], "findings": []}
    result, visible_after, tx_moment = _finish_arch_tx(root, tx, prep)
    if result["ok"] and visible_after is not None:
        tx.add_post_commit(lambda: _publish_arch_registry(root, visible_after, min_cutoff=tx_moment))
    return result

def rebuild_file(root: str | Path = ".", *, dry_run: bool = False) -> dict[str, Any]:
    """只凭验证过的账本事件、ARCH 快照与固定基线重建索引（写边统一入 arch/.lock 发布协议）。"""
    base = Path(root)
    if dry_run:
        physical = Ledger(base).verified_events()
        visible = ledger_time_view.visible_prefix(physical, clock.utc_now())
        return arch_snapshot.strip_hidden_orphans(arch_ratchet.rebuild(base, visible, dry_run=True), physical[len(visible):])
    return _publish_arch_registry(base, None)

def dump(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2)
