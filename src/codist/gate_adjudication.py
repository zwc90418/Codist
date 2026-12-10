"""AC-214（REQ-188）同哈希门禁裁决单一权威（domain 层，纯函数、无 I/O、无墙钟）。"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from . import evidence_waiver, ledger_time_view

FINDING_ADJUDICATED, ADJUDICATION_SCHEMA_V2, ADJUDICATION_SOURCE_GATE = "finding.adjudicated", "finding.adjudicated@2", "gate"
ADJUDICATION_RULINGS, ADJUDICATION_SCOPE_KIND = frozenset({"gate_wrong", "review_wrong"}), "gate_adjudication@1"
GRANT_RECORDED, GRANT_REVOKED = "grant.recorded", "grant.revoked"
OBJECT_KINDS = evidence_waiver.WAIVER_OBJECT_KINDS
ESCALATION_THRESHOLD, DEFAULT_TODO_OWNER, DEFAULT_TODO_DAYS = 3, "supervisor", 14
_REQUIRED_KEYS = frozenset({"schema", "source", "code", "ruling", "reason", "artifact"})
_CODE_RE, _AUTH_RE = re.compile(r"(?:E|BLOCK)_[A-Z0-9_]+\Z"), re.compile(r"operator@[^:\s]+:\S.*\Z")
_ARTIFACT_REF_RE = re.compile(r"(ac|drawing|task|prd|arch|milestone)/([^/@\s]+)@([1-9][0-9]*):([0-9a-f]{64})\Z")

# 四类不可裁决闭集：(类别名, 精确码集合, 别名码特征词, 元数据/文案特征词)
_UNADJUDICABLE_SPECS: tuple[tuple[str, frozenset[str], tuple[str, ...], tuple[str, ...]], ...] = (
    ("ledger_integrity_cas", frozenset({
        "E_LEDGER_MISSING", "E_SEGMENT_TAMPERED", "E_HEAD_MISMATCH", "E_LEDGER_BUSY",
        "E_LEDGER_SCHEMA", "E_PAYLOAD_TOO_LARGE", "E_PAYLOAD_SCHEMA", "BLOCK_LEDGER_UNRECOVERABLE",
    }), ("LEDGER_", "SEGMENT_TAMPER", "HEAD_MISMATCH", "CAS_", "CHAIN_BROKEN", "HASH_CHAIN"), (
        "ledger_integrity", "ledger_continuity", "ledger_cas", "cas_conflict",
        "segment_tampered", "head_mismatch", "hash_chain", "账本连续性", "写入 cas", "账本哈希",
    )),
    ("artifact_hash_binding", frozenset({
        "E_PRD_HASH_MISMATCH", "E_ARCH_PRD_HASH", "E_ARCH_PRD_MISMATCH", "E_ARCH_PIN_HASH",
        "E_ARCH_SNAPSHOT_HASH", "E_ARCH_SNAPSHOT_MISSING", "E_ARCH_REVISION_REWRITTEN", "E_MS_ARCH_HASH",
        "E_CONFIRMATION_STALE", "E_REVISION_REWRITTEN", "E_REGISTRY_MISMATCH", "E_REGISTRY_DRIFT",
        "E_REGISTRY_ARTIFACT", "E_REVIEW_PACKAGE_MISMATCH",
    }), ("HASH_MISMATCH", "PRD_HASH", "ARCH_HASH", "PIN_HASH", "DRAWING_HASH", "SNAPSHOT_HASH",
         "ARTIFACT_HASH", "REVISION_REWRITTEN", "CONFIRMATION_STALE", "REGISTRY_DRIFT", "REGISTRY_MISMATCH"), (
        "artifact_hash", "hash_binding", "prd_hash_mismatch", "drawing_hash_mismatch",
        "arch_hash_mismatch", "制品哈希", "哈希绑定",
    )),
    ("auth_capability", frozenset({
        "E_CAPABILITY", "E_CONFIRMATION_MISSING", "E_CONFIRMATION_BY_INVALID", "E_ARCH_CONFIRMATION_MISSING",
        "E_ARCH_CONFIRMATION_BY_INVALID", "E_ARCH_CONFIRMATION_SOURCE", "BLOCK_AUTH_REQUIRED",
        "BLOCK_CONFIRM_REQUIRED", "E_PORT_SECRET",
    }), ("CAPABILITY", "AUTH_", "_AUTH", "PERMISSION", "CONFIRMATION_", "CREDENTIAL", "UNAUTHENTICATED", "UNAUTHORIZED"), (
        "auth_capability", "authentication", "authorization", "capability_denied", "capability_ref", "认证", "权限不足",
    )),
    ("req178_forbidden_zone", frozenset({
        "BLOCK_VERDICT_CONFLICT", "BLOCK_SCOPE_CHANGE", "BLOCK_AMEND_BUDGET", "BLOCK_REVIEW_WAIVER",
        "E_SCOPE_FROZEN", "E_AMEND_OUT_OF_SCOPE", "E_REVISION_DROPS_ACCEPTED", "E_AMEND_DROPS_ACCEPTED",
        "E_REVIEW_FORBIDDEN_HIT", "E_REVIEW_VERDICT_MISMATCH", "E_ARCH_LAYER_DEFINITION", "E_ARCH_LAYER_ROLE",
        "E_ARCH_LAYER_UNKNOWN", "E_LAYER_VIOLATION", "E_ARCH_TECH_MISSING", "E_ARCH_TECH_SHAPE",
        "E_TECH_SUBSET", "E_ARCH_BUILD_BUY_MISSING", "E_ARCH_BUILD_BUY_SHAPE",
    }), ("VERDICT_CONFLICT", "SECOND_ARGUE", "REQ178", "REQ_178", "PRD_COSIGN", "PRD_SIGN", "ADR_DELETE",
         "ADR_OVERTURN", "ADR_REMOV", "LAYER_DELETE", "LAYER_EDGE", "TECH_CHANGE", "TECH_DELETE",
         "TECH_ADD", "SCOPE_NARROW", "SCOPE_FROZEN", "WAIVE_P2", "P2_WAIV", "REQ39", "REQ_39", "AMEND_BUDGET"), (
        "req178", "req-178", "prd_sign", "prd_authorization_", "arch_change", "operator_exclusive",
        "second_argue", "verdict_conflict", "adr_deleted", "adr_overturned", "layer_deleted",
        "layer_edge_deleted", "technology_changed", "waive_p2", "req39_limit", "req-39",
        "超范围共签", "删改 adr", "删层", "技术选型", "豁免 p2", "二次 argue", "四禁区",
    )),
)
UNADJUDICABLE_CODES: dict[str, frozenset[str]] = {cat: codes for cat, codes, _, _ in _UNADJUDICABLE_SPECS}
_iso_moment, latest_registrations, _CONFLICT = evidence_waiver._iso_moment, evidence_waiver.latest_registrations, evidence_waiver._CONFLICT
valid_artifact, artifact_ref, envelope_for_artifact = evidence_waiver.valid_artifact, evidence_waiver.artifact_ref, evidence_waiver.envelope_for_artifact

def unadjudicable_category(code: Any, finding: Mapping[str, Any] | None = None) -> str | None:
    """按底层类别判定是否命中 AC-214/c3 四类不可裁决闭集；换码/改文案/伪造 fid 不得绕过。"""
    candidates = [code.strip()] if isinstance(code, str) and code.strip() else []
    if isinstance(finding, Mapping):
        candidates.extend(val.strip() for k in ("code", "original_code", "underlying_code") if isinstance(val := finding.get(k), str) and val.strip())
    for raw in candidates:
        upper = raw.upper()
        for category, code_set, code_tokens, _ in _UNADJUDICABLE_SPECS:
            if upper in code_set or any(token in upper for token in code_tokens):
                return category
    if isinstance(finding, Mapping):
        blob = " ".join(str(finding[k]) for k in ("category", "underlying_category", "rule", "zone", "path", "message", "detail")
                        if isinstance(finding.get(k), str) and finding[k].strip())
        upper_blob, lower_blob = blob.upper(), blob.lower()
        for category, code_set, _, meta_tokens in _UNADJUDICABLE_SPECS:
            if any(c in upper_blob for c in code_set) or any(t in lower_blob for t in meta_tokens):
                return category
    return None

def grant_scope_violations(scope: Mapping[str, Any]) -> list[str]:
    problems: list[str] = []
    art, code = scope.get("artifact"), scope.get("code")
    if type(art) is not str or _ARTIFACT_REF_RE.fullmatch(art) is None:
        problems.append("scope.artifact 必须是 <kind>/<id>@<rev>:<64位小写sha256>")
    if type(code) is not str or _CODE_RE.fullmatch(code) is None:
        problems.append("scope.code 必须是合法机器门禁码（禁止使用 fid 或自由文本）")
    elif (cat := unadjudicable_category(code)) is not None:
        problems.append(f"scope.code 属于不可裁决闭集（{cat}）：{code}")
    return problems

def payload_violations(payload: Any) -> list[str]:
    if not isinstance(payload, Mapping):
        return ["payload 必须是 JSON 对象"]
    problems = (([f"缺必填键 {m}"] if (m := sorted(_REQUIRED_KEYS - set(payload))) else [])
                + ([f"出现未登记键 {u}"] if (u := sorted(set(payload) - _REQUIRED_KEYS)) else []))
    if problems:
        return problems
    checks = (
        (payload["schema"] != ADJUDICATION_SCHEMA_V2, f"schema 必须是 {ADJUDICATION_SCHEMA_V2}"),
        (payload["source"] != ADJUDICATION_SOURCE_GATE, f"source 必须是 {ADJUDICATION_SOURCE_GATE}"),
        (type(payload["ruling"]) is not str or payload["ruling"] not in ADJUDICATION_RULINGS, f"ruling 必须是 {sorted(ADJUDICATION_RULINGS)} 之一"),
        (type(payload["reason"]) is not str or not payload["reason"].strip(), "reason 必须是非空字符串"),
        (not valid_artifact(payload["artifact"]), "artifact 必须是 {kind,id,rev(>=1),hash(64位小写sha256)}"),
    )
    problems.extend(msg for bad, msg in checks if bad)
    code = payload["code"]
    if type(code) is not str or _CODE_RE.fullmatch(code) is None:
        problems.append("code 必须是合法机器门禁码（禁止伪造 fid 或自由文案）")
    elif (cat := unadjudicable_category(code)) is not None:
        problems.append(f"不可裁决闭集拒绝（{cat}）：{code}")
    return problems

def check_debt_binding(row: Mapping[str, Any], payload: Mapping[str, Any], artifact_hash: str) -> None:
    artifact, code = row.get("artifact"), row.get("code")
    if not valid_artifact(artifact) or not (isinstance(code, str) and code.strip()):
        raise ValueError("原债缺可独立核对的门禁码及制品版本/哈希")
    assert isinstance(artifact, Mapping)
    if dict(artifact) != payload.get("artifact") or artifact["hash"] != artifact_hash or code != payload.get("code"):
        raise ValueError("REQ-188 裁决与原债的制品/版本/哈希或门禁码不符")

def decide_debt(events: Iterable[Mapping[str, Any]], event: Mapping[str, Any], *, row: Mapping[str, Any], live_hash: str, check_at: str) -> dict[str, Any]:
    """债务对账消费点统一纯函数：核对对象、@2 形状、制品现行哈希与授权，返回单列原 finding 投影。"""
    payload, artifact = event.get("payload") or {}, row.get("artifact")
    if isinstance(artifact, Mapping) and any((event.get("object") or {}).get(f) != artifact.get(f) for f in ("kind", "id", "rev")):
        raise ValueError("REQ-188 裁决与原债的制品版本不符")
    if payload.get("schema") != ADJUDICATION_SCHEMA_V2:
        raise ValueError("REQ-188 未接通：已核验的旧版评审裁决不是 gate @2 裁决")
    check_debt_binding(row, payload, live_hash)
    proj, err = decide(events, event, expected_artifact={**artifact, "hash": live_hash},
                       expected_code=str(row["code"]), check_at=check_at, finding=dict(row), require_registered=True)
    if err is not None or proj is None:
        raise ValueError(f"{err[0]}: {err[1]}" if err else "REQ-188 裁决未解除本笔债的门禁阻断")
    return proj

def _single_valid_grant(
    seq_list: Sequence[Mapping[str, Any]], *, artifact: Mapping[str, Any], code: str,
    adj_at: datetime, verify_at: datetime, adj_seq: int | None,
) -> tuple[Mapping[str, Any] | None, str | None]:
    revoked = {str(v) for ev in seq_list if ev.get("type") == GRANT_REVOKED and (ev.get("actor") or {}).get("role") == "supervisor"
               for v in ((ev.get("payload") or {}).get("grant_id"), ev.get("cause_seq")) if v is not None}
    obj_id = {"kind": artifact["kind"], "id": artifact["id"], "revision": artifact["rev"]}
    env_obj, ref, matched, seen_by_seq = envelope_for_artifact(artifact), artifact_ref(artifact), [], {}
    for ev in seq_list:
        seq, gp = ev.get("seq"), ev.get("payload") if isinstance(ev.get("payload"), Mapping) else None
        sc = gp.get("scope") if isinstance(gp, Mapping) and isinstance(gp.get("scope"), Mapping) else None
        if (ev.get("type") != GRANT_RECORDED or (ev.get("actor") or {}).get("role") != "supervisor"
                or type(seq) is not int or str(seq) in revoked or f"{GRANT_RECORDED}#{seq}" in revoked
                or (isinstance(ev.get("object"), Mapping) and dict(ev["object"]) != env_obj)
                or gp is None or sc is None or gp.get("object") != obj_id
                or not isinstance(gp.get("authorization"), str) or _AUTH_RE.fullmatch(gp["authorization"]) is None
                or sc.get("kind") != ADJUDICATION_SCOPE_KIND or sc.get("artifact") != ref or sc.get("code") != code):
            continue
        gat, gexp = _iso_moment(ev.get("at")), _iso_moment(gp.get("expires_at"))
        if ledger_time_view.is_active_window(gat, gexp, at=verify_at):
            if seq in seen_by_seq and seen_by_seq[seq] == ev:
                continue
            seen_by_seq[seq] = ev
            matched.append(ev)
    if len(matched) != 1:
        return None, ("缺绑定当前制品哈希与门禁码的有效操作员裁决授权" if not matched else "同制品同门禁码存在多条有效裁决授权（只允许恰好一条）")
    grant = matched[0]
    gat, gexp = _iso_moment(grant.get("at")), _iso_moment((grant.get("payload") or {}).get("expires_at"))
    if (adj_seq is not None and grant["seq"] >= adj_seq) or not ledger_time_view.is_active_window(gat, gexp, at=adj_at):
        return None, "操作员裁决授权必须早于裁决落账且在裁决时刻有效"
    return grant, None

def decide(
    events: Iterable[Mapping[str, Any]], event: Mapping[str, Any], *,
    expected_artifact: Mapping[str, Any], expected_code: str, check_at: str,
    finding: Mapping[str, Any] | None = None, require_registered: bool = True,
) -> tuple[dict[str, Any] | None, tuple[str, str] | None]:
    """AC-214 门禁裁决唯一纯函数入口：放行返回 (projection, None)，拒绝返回 (None, (code, detail))。"""
    if not isinstance(event, Mapping) or event.get("type") != FINDING_ADJUDICATED or (event.get("actor") or {}).get("role") != "reviewer":
        return None, ("E_FIELD_MISSING", "缺已核验且由 reviewer 落账的 finding.adjudicated 事件")
    payload = event.get("payload")
    if not isinstance(payload, Mapping) or payload.get("schema") != ADJUDICATION_SCHEMA_V2:
        return None, ("E_LEDGER_SCHEMA", "旧版评审裁决不是 gate @2 裁决")
    if problems := payload_violations(payload):
        return None, ("E_LEDGER_SCHEMA", "；".join(problems))
    for check_code in (payload["code"], expected_code):
        if (cat := unadjudicable_category(check_code, finding)) is not None:
            return None, ("E_LEDGER_SCHEMA", f"不可裁决闭集拒绝（{cat}）：{check_code}")
    art = payload["artifact"]
    if not valid_artifact(expected_artifact):
        return None, ("E_FIELD_MISSING", "当前制品缺少完整哈希绑定 {kind,id,rev,hash}")
    if dict(event.get("object") or {}) != envelope_for_artifact(art):
        return None, ("E_LEDGER_SCHEMA", "封套 object 与 payload.artifact 不一致")
    if art != dict(expected_artifact) or payload["code"] != expected_code:
        return None, ("E_FIELD_MISSING", "裁决绑定的制品哈希/版本或门禁码与当前 finding 不符")
    verify_at = _iso_moment(check_at)
    if verify_at is None:
        return None, ("E_FIELD_MISSING", "裁决事件时刻或核验时刻无效")
    visible = ledger_time_view.visible_prefix_times((ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int), verify_at)
    adj_seq = event.get("seq") if type(event.get("seq")) is int else None
    adj_eff = None if adj_seq is None else next((
        stamp for ev, stamp in visible
        if ev["seq"] == adj_seq and ev.get("type") == FINDING_ADJUDICATED
        and (ev.get("actor") or {}) == (event.get("actor") or {})
        and dict(ev.get("object") or {}) == dict(event.get("object") or {})
        and ev.get("payload") == payload and ledger_time_view.same_instant(ev.get("at"), event.get("at"))
    ), None)
    if adj_eff is None:
        return None, ("E_FIELD_MISSING", "找不到可见前缀中已核验的 finding.adjudicated 裁决事件")
    seq_list = [ev for ev, _ in visible]
    if art["kind"] in {"drawing", "prd", "arch"}:
        latest = latest_registrations(seq_list).get((art["kind"], art["id"]))
        if latest is _CONFLICT:
            return None, ("E_FIELD_MISSING", "制品存在冲突的注册事件")
        if require_registered and (latest is None or latest != (art["rev"], art["hash"])):
            return None, ("E_FIELD_MISSING", "制品未注册、已升版或哈希与当前最新注册版本不符")
        if not require_registered and latest is not None and (art["rev"] < latest[0] or (art["rev"] == latest[0] and art["hash"] != latest[1])):
            return None, ("E_FIELD_MISSING", "制品为历史版本或与已注册版本哈希不符")
    grant, grant_err = _single_valid_grant(seq_list, artifact=art, code=payload["code"], adj_at=adj_eff, verify_at=verify_at, adj_seq=adj_seq)
    if grant is None:
        return None, ("E_FIELD_MISSING", grant_err or "缺有效操作员裁决授权")
    if payload["ruling"] != "gate_wrong":
        return None, ("E_FIELD_MISSING", "review_wrong 只进入 rubric 校准，不得解除机器门禁阻断")
    if not isinstance(finding, Mapping) or not finding:
        return None, ("E_FIELD_MISSING", "缺少当前消费入口产生的原 finding 原文")
    return {
        "kind": "gate_adjudication", "ruling": payload["ruling"], "code": payload["code"],
        "reason": payload["reason"], "artifact": dict(art), "adjudication_seq": adj_seq,
        "grant_seq": grant["seq"], "finding": dict(finding),
    }, None

def _is_v2_event(ev: Mapping[str, Any]) -> bool:
    pay = ev.get("payload") if isinstance(ev, Mapping) else None
    return (isinstance(ev, Mapping) and ev.get("type") == FINDING_ADJUDICATED
            and (ev.get("actor") or {}).get("role") == "reviewer"
            and isinstance(pay, Mapping) and pay.get("schema") == ADJUDICATION_SCHEMA_V2)

def fold_findings(
    events: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]], *,
    artifact_resolver: Callable[[Mapping[str, Any]], Mapping[str, Any] | None], check_at: str,
    require_registered: bool = True, is_blocking_fn: Callable[[Mapping[str, Any]], bool] | None = None,
    unblock_fn: Callable[[Mapping[str, Any], Mapping[str, Any]], dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """在真实消费入口 findings 上折叠 @2 裁决：单列原 finding，不删不覆盖。"""
    verify_at = _iso_moment(check_at)
    visible = [] if verify_at is None else ledger_time_view.visible_prefix(
        (ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int), verify_at,
    )
    candidates = sorted((ev for ev in visible if _is_v2_event(ev) and (ev.get("payload") or {}).get("ruling") == "gate_wrong"),
                        key=lambda item: item["seq"], reverse=True)
    blocking_check = is_blocking_fn or (lambda item: item.get("severity") == "block" or item.get("gap") is True)
    updated, adjudicated = [], []
    for item in findings:
        row, code, art = dict(item), str(item.get("code") or ""), artifact_resolver(item)
        if not blocking_check(row) or not code or art is None or unadjudicable_category(code, row) is not None:
            updated.append(row)
            continue
        matched = next((proj for ev in candidates for proj, err in (decide(visible, ev, expected_artifact=art, expected_code=code, check_at=check_at, finding=row, require_registered=require_registered),) if err is None and proj is not None), None)
        if matched is None:
            updated.append(row)
            continue
        updated.append(unblock_fn(row, matched) if unblock_fn is not None else {**row, "severity": "adjudicated", "gap": False, "adjudicated_by_seq": matched["adjudication_seq"]})
        adjudicated.append(matched)
    return updated, adjudicated

def fold_drawing_findings(events: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]], *, block: Mapping[str, Any], current_hash: str, check_at: str, require_registered: bool = False) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    art = {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"], "hash": current_hash}
    updated, adjudicated = fold_findings(
        events, findings, artifact_resolver=lambda _: art, check_at=check_at, require_registered=require_registered,
        is_blocking_fn=lambda item: item.get("severity") == "block",
        unblock_fn=lambda item, proj: {**item, "severity": "adjudicated", "adjudicated_by_seq": proj["adjudication_seq"]},
    )
    return updated, [{**p, "severity": "adjudicated", "path": str((p["finding"] or {}).get("path") or "/adjudication"),
                      "message": f"门禁裁决放行：{p['reason']}"} for p in adjudicated]

def verify_drawing_close(events: Sequence[Mapping[str, Any]], block: Mapping[str, Any], *, current_hash: str, check_at: str, adjudication_seq: int | None = None) -> tuple[str, str] | None:
    """关图锁内复核：同哈希与授权仍有效才放行，哈希漂移或授权失效即拒。"""
    verify_at = _iso_moment(check_at)
    if verify_at is None:
        return "E_FIELD_MISSING", "核验时刻无效"
    visible = ledger_time_view.visible_prefix(
        (ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int), verify_at,
    )
    art = {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"], "hash": current_hash}
    def _check_ev(ev: Mapping[str, Any], code: str) -> tuple[str, str] | None:
        return decide(visible, ev, expected_artifact=art, expected_code=code, check_at=check_at,
                      finding={"code": code, "subject": f"{art['id']}@rev{art['rev']}"}, require_registered=True)[1]
    if adjudication_seq is not None:
        ev = next((item for item in visible if item.get("seq") == adjudication_seq), None)
        return ("E_FIELD_MISSING", f"找不到指定的门禁裁决事件 seq={adjudication_seq}") if ev is None else _check_ev(ev, str((ev.get("payload") or {}).get("code") or ""))
    env_obj, by_code = envelope_for_artifact(art), {}
    for ev in visible:
        if _is_v2_event(ev) and (ev.get("payload") or {}).get("ruling") == "gate_wrong" and dict(ev.get("object") or {}) == env_obj:
            by_code.setdefault(str((ev.get("payload") or {}).get("code") or ""), []).append(ev)
    for code, group in sorted(by_code.items()):
        last_err: tuple[str, str] | None = None
        for ev in sorted(group, key=lambda item: item.get("seq", 0), reverse=True):
            if (err := _check_ev(ev, code)) is None:
                last_err = None
                break
            last_err = err
        if last_err is not None:
            return last_err
    return None

def fold_milestone_findings(
    events: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]], *,
    blocks: Sequence[Mapping[str, Any]], check_at: str, drawing_hash_fn: Callable[[Mapping[str, Any]], str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    blocks_by_id = {b["drawing_id"]: b for b in blocks if isinstance(b, Mapping) and isinstance(b.get("drawing_id"), str)}
    def _resolve(item: Mapping[str, Any]) -> Mapping[str, Any] | None:
        did = str(item.get("subject") or "").split("/")[0].split("#")[0].split("@")[0]
        if did not in blocks_by_id and isinstance(item.get("artifact"), Mapping):
            cand = item["artifact"].get("id")
            did = cand if isinstance(cand, str) and cand in blocks_by_id else did
        block = blocks_by_id.get(did)
        return {"kind": "drawing", "id": did, "rev": block["revision"], "hash": drawing_hash_fn(block)} if block and type(block.get("revision")) is int else None
    return fold_findings(
        events, findings, artifact_resolver=_resolve, check_at=check_at, require_registered=True,
        is_blocking_fn=lambda item: bool(item.get("gap")),
        unblock_fn=lambda item, proj: {**item, "gap": False, "adjudicated_by_seq": proj["adjudication_seq"]},
    )

def _valid_v2_records(
    events: Sequence[Mapping[str, Any]], *, at: datetime | str | None = None, ruling: str,
) -> list[tuple[Mapping[str, Any], Mapping[str, Any]]]:
    cutoff = at.astimezone(timezone.utc) if isinstance(at, datetime) else (_iso_moment(at) if at is not None else None)
    visible = ledger_time_view.visible_prefix_times((ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int), cutoff)
    seq_list = [ev for ev, _ in visible]
    seen, rows = set(), []
    for ev, adj_eff in visible:
        if not _is_v2_event(ev):
            continue
        pay = ev["payload"]
        art = pay.get("artifact")
        if pay.get("ruling") != ruling or payload_violations(pay) or dict(ev.get("object") or {}) != envelope_for_artifact(art):
            continue
        grant, _ = _single_valid_grant(seq_list, artifact=art, code=pay["code"], adj_at=adj_eff, verify_at=adj_eff, adj_seq=ev["seq"])
        dedupe = (ev["seq"], pay["code"], artifact_ref(art))
        if grant is not None and dedupe not in seen:
            seen.add(dedupe)
            rows.append((ev, grant))
    return rows

def gate_wrong_todos(events: Sequence[Mapping[str, Any]], *, at: datetime | str | None = None) -> list[dict[str, Any]]:
    """每笔有效 gate_wrong 产出确定性、幂等门禁待办（含 owner 与到期日）；review_wrong 不入待办。"""
    return [{
        "kind": "gate_wrong_todo", "adjudication_seq": ev["seq"], "grant_seq": grant["seq"],
        "code": ev["payload"]["code"], "artifact": dict(ev["payload"]["artifact"]),
        "artifact_ref": artifact_ref(ev["payload"]["artifact"]), "reason": ev["payload"]["reason"],
        "owner": DEFAULT_TODO_OWNER, "at": ev["at"],
        "due": ((_iso_moment(ev["at"]) or datetime(1970, 1, 1, tzinfo=timezone.utc)).date() + timedelta(days=DEFAULT_TODO_DAYS)).isoformat(),
    } for ev, grant in _valid_v2_records(events, at=at, ruling="gate_wrong")]

def rubric_calibrations(events: Sequence[Mapping[str, Any]], *, at: datetime | str | None = None) -> list[dict[str, Any]]:
    """review_wrong 只进入 rubric 校准，不生成待办、不升级、不解除门禁。"""
    return [{
        "kind": "rubric_calibration", "adjudication_seq": ev["seq"], "grant_seq": grant["seq"],
        "code": ev["payload"]["code"], "artifact": dict(ev["payload"]["artifact"]),
        "artifact_ref": artifact_ref(ev["payload"]["artifact"]), "reason": ev["payload"]["reason"], "at": ev["at"],
    } for ev, grant in _valid_v2_records(events, at=at, ruling="review_wrong")]

def brief_escalations(
    events: Sequence[Mapping[str, Any]], *, at: datetime | str | None = None, threshold: int = ESCALATION_THRESHOLD,
) -> list[dict[str, Any]]:
    """同门禁码累计达 threshold（默认 3）次 gate_wrong 进简报升级；回放幂等。"""
    grouped: dict[str, list[dict[str, Any]]] = {}
    for todo in gate_wrong_todos(events, at=at):
        grouped.setdefault(todo["code"], []).append(todo)
    return [{
        "kind": "gate_wrong_escalation", "code": code, "count": len(items), "threshold": threshold,
        "owner": DEFAULT_TODO_OWNER, "due": min(item["due"] for item in items),
        "adjudication_seqs": [item["adjudication_seq"] for item in items],
        "artifacts": [item["artifact_ref"] for item in items],
    } for code, items in sorted(grouped.items()) if len(items) >= threshold]
