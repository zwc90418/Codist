"""AC-211（REQ-185）性质豁免验真单一权威（domain 层，纯函数、无 I/O、无墙钟）。"""

from __future__ import annotations

import json, re
from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

from . import flow_model, waiver_snapshot, ledger_time_view
from .canonical import canonical_bytes, sha256_hex

EVIDENCE_WAIVED, GRANT_RECORDED, GRANT_REVOKED, REVIEW_RECEIVED = "evidence.waived", "grant.recorded", "grant.revoked", "review.received"
WAIVER_SCOPE_KIND, RERUN_SCHEMA_LEGACY, RERUN_SCHEMA = "evidence_waiver@1", "codist/waiver-rerun@3", "codist/waiver-rerun@4"
RERUN_SCHEMAS = frozenset({RERUN_SCHEMA_LEGACY, RERUN_SCHEMA})
WAIVER_CONCLUSIONS, WAIVER_STAGES = frozenset({"discipline_only"}), frozenset({"nature_review", "waiver"})
WAIVER_OBJECT_KINDS = frozenset({"ac", "drawing", "task", "prd", "arch", "milestone"})
WAIVABLE_DISCIPLINE_CODES = frozenset({"E_RUN_DEBT_EXPIRED", "E_TEACHING_MISSING", "E_REVIEW_DEBT_UNCONSUMED"})
NON_WAIVABLE_CODES = frozenset({
    "E_LEDGER_MISSING", "E_SEGMENT_TAMPERED", "E_HEAD_MISMATCH", "E_CAPABILITY", "E_LEDGER_SCHEMA", "E_PAYLOAD_TOO_LARGE",
    "E_LEDGER_BUSY", "E_CONFIRMATION_MISSING", "E_CONFIRMATION_STALE", "E_PRD_HASH_MISMATCH", "E_PRD_BASELINE_OVERDUE",
    "E_REGISTRY_MISMATCH", "E_REGISTRY_DRIFT", "E_TEST_ISOLATION", "E_REVIEW_VERDICT_MISMATCH", "E_REVIEW_FORBIDDEN_HIT",
    "E_REVIEW_PACKAGE_MISMATCH", "E_REVIEW_BLAST_UNREPORTED", "E_REVISION_DROPS_ACCEPTED", "E_REVISION_REWRITTEN",
    "E_SCOPE_FROZEN", "E_ALIGNMENT_REQUIRED", "E_ALIGN_RETIRE_REQUIRED", "E_ARCH_RATCHET", "E_ARCH_RATCHET_GROWTH",
    "E_ARCH_RATCHET_NEW", "E_ARCH_LAYER_IMPORT", "E_ARCH_LAYER_IMPORT_OVERDUE", "E_ARCH_LAYER_IMPORT_INPUT",
    "E_ARCH_CLOCK_READ", "E_ARCH_CLOCK_STRUCTURE", "E_DEBT_DUE_BINDS_REV", "E_DEBT_DUE_FORMAT", "E_ARCH_SNAPSHOT_MISSING",
    "E_ARCH_SNAPSHOT_HASH", "E_ARCH_REVISION_REWRITTEN", "E_MILESTONE_NOT_READY", "E_IMPACT_HOLD",
})
WAIVER_HARD_CHECKS = (
    ("green_gate_ok", True, "当前绿门或 PRD AC 未通过"), ("negative_controls_ok", True, "永久负例失效或拒绝码错误"),
    ("assertions_intact", True, "断言被跳过或删改"), ("unresolved_p0_p1", 0, "存在未解 P0/P1"),
    ("evidence_authentic", True, "原证不可读或造假"), ("supersession_event_ok", True, "缺失有权替代事件"),
    ("successor_complete", True, "继任未受理或未承接全部义务"), ("integrity_ok", True, "账本/签名/权限完整性故障"),
)
_TABLE_CODES = {"ratchet": "E_ARCH_RATCHET", "layers": "E_ARCH_LAYER_IMPORT_OVERDUE", "clock": "E_ARCH_CLOCK_READ",
                "run_debt": "E_RUN_DEBT_EXPIRED", "review": "E_REVIEW_DEBT_UNCONSUMED"}
_HEX64, _AUTH_RE = re.compile(r"[0-9a-f]{64}"), re.compile(r"operator@[^:\s]+:\S.*\Z")
_COMPROMISED_RE = re.compile(r"(?:skipped=\d+|expected failures=\d+|Ran 0 tests\b|OK \(skipped=|unexpected successes=\d+)")
_REQUIRED_KEYS = frozenset({
    "finding_code", "artifact", "finding_hash", "conclusion", "review_id",
    "decision_by", "review_grant_seq", "authorization_seq", "review_digest", "rerun_digest",
})
_OPTIONAL_KEYS = frozenset({"reason"})
_REG_SPEC = (("drawing.validated", "drawing", "drawing_id", "drawing_hash"),
             ("prd.registered", "prd", "prd_id", "prd_hash"), ("arch.registered", "arch", "arch_id", "arch_hash"))
_CONFLICT = object()
def _iso_moment(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip(): return None
    try: parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError: return None
    return parsed.astimezone(timezone.utc) if parsed.tzinfo is not None and parsed.utcoffset() is not None else None
def _unique_dict(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in pairs:
        if key in out: raise ValueError(f"重复 JSON 键：{key}")
        out[key] = val
    return out
def valid_artifact(art: Any) -> bool:
    return (isinstance(art, Mapping) and set(art) == {"kind", "id", "rev", "hash"}
            and type(art["kind"]) is str and art["kind"] in WAIVER_OBJECT_KINDS
            and type(art["id"]) is str and bool(art["id"].strip())
            and type(art["rev"]) is int and art["rev"] >= 1
            and type(art["hash"]) is str and _HEX64.fullmatch(art["hash"]) is not None)
def artifact_ref(artifact: Mapping[str, Any]) -> str: return f"{artifact['kind']}/{artifact['id']}@{artifact['rev']}:{artifact['hash']}"
def envelope_for_artifact(artifact: Mapping[str, Any]) -> dict[str, Any]: return {"kind": artifact["kind"], "id": artifact["id"], "rev": artifact["rev"]}
def decider_from_grant(grant_event: Mapping[str, Any]) -> str | None:
    auth = (grant_event.get("payload") or {}).get("authorization")
    return auth if isinstance(auth, str) and _AUTH_RE.fullmatch(auth) is not None else None
def output_compromised(stdout: bytes, stderr: bytes) -> bool:
    return _COMPROMISED_RE.search((stdout + b"\n" + stderr).decode("utf-8", "replace")) is not None

def grant_scope_violations(scope: Mapping[str, Any]) -> list[str]:
    problems, stage = [], scope.get("stage")
    if "stage" in scope and stage not in WAIVER_STAGES: problems.append(f"scope.stage 必须是 {sorted(WAIVER_STAGES)} 之一")
    if "review_id" in scope and (type(scope["review_id"]) is not str or not scope["review_id"].strip()): problems.append("scope.review_id 必须是非空字符串")
    for key in ("review_digest", "rerun_digest"):
        if key in scope and (type(scope[key]) is not str or _HEX64.fullmatch(scope[key]) is None): problems.append(f"scope.{key} 必须是 64 位小写十六进制字符串")
    if stage == "waiver" and (missing := [k for k in ("review_id", "review_digest", "rerun_digest") if k not in scope]):
        problems.append(f"scope(stage=waiver) 必须绑定 {missing}")
    elif stage == "nature_review" and (extra := [k for k in ("review_id", "review_digest", "rerun_digest") if k in scope]):
        problems.append(f"scope(stage=nature_review) 不得预填 {extra}")
    return problems

def payload_violations(payload: Any) -> list[str]:
    if not isinstance(payload, Mapping): return ["payload 必须是 JSON 对象"]
    problems: list[str] = []
    if missing := sorted(_REQUIRED_KEYS - set(payload)): problems.append(f"缺必填键 {missing}")
    if unknown := sorted(set(payload) - _REQUIRED_KEYS - _OPTIONAL_KEYS):
        problems.append(f"出现未登记键 {unknown}{'（evidence.waived 禁止 expires_at）' if 'expires_at' in unknown else ''}")
    if problems: return problems
    if not valid_artifact(payload["artifact"]): problems.append("artifact 必须是 {kind,id,rev(>=1),hash(64-hex)}")
    for key in ("finding_hash", "review_digest", "rerun_digest"):
        if type(payload[key]) is not str or _HEX64.fullmatch(payload[key]) is None: problems.append(f"{key} 必须是 64 位小写十六进制字符串")
    for key in ("finding_code", "review_id", "decision_by", "reason"):
        if key in payload and (type(payload[key]) is not str or not payload[key].strip()): problems.append(f"{key} 必须是非空字符串")
    if payload["conclusion"] not in WAIVER_CONCLUSIONS: problems.append("conclusion 只能是 discipline_only（affects_project 不可豁免）")
    rg, ag = payload["review_grant_seq"], payload["authorization_seq"]
    if type(rg) is not int or type(ag) is not int or rg < 1 or ag < 1 or rg >= ag:
        problems.append("review_grant_seq 与 authorization_seq 必须是正整数且性质评审授权早于豁免授权")
    code = payload["finding_code"]
    if type(code) is str and (code in NON_WAIVABLE_CODES or code not in WAIVABLE_DISCIPLINE_CODES):
        problems.append(f"不可豁免的硬清单或非纪律码：{code}")
    return problems

def latest_registrations(events: Sequence[Mapping[str, Any]]) -> dict[tuple[str, str], Any]:
    regs: dict[tuple[str, str], Any] = {}
    for ev in events:
        if not isinstance(ev, Mapping) or (ev.get("actor") or {}).get("role") != "validator": continue
        etype, pay = ev.get("type"), ev.get("payload")
        if not isinstance(pay, Mapping): continue
        for event_type, kind, id_key, hash_key in _REG_SPEC:
            if etype != event_type: continue
            aid, rev, hsh = pay.get(id_key), pay.get("revision"), pay.get(hash_key)
            if not isinstance(aid, str) or type(rev) is not int or not isinstance(hsh, str): continue
            key, prev = (kind, aid), regs.get((kind, aid))
            if prev is _CONFLICT: continue
            if prev is None or rev > prev[0]: regs[key] = (rev, hsh)
            elif rev == prev[0] and prev[1] != hsh: regs[key] = _CONFLICT
    return regs

def find_review_event(events: Sequence[Mapping[str, Any]], payload: Mapping[str, Any]) -> Mapping[str, Any] | None:
    art, rg, ag = payload.get("artifact"), payload.get("review_grant_seq"), payload.get("authorization_seq")
    if not valid_artifact(art) or type(rg) is not int or (ag is not None and type(ag) is not int): return None
    target_obj = envelope_for_artifact(art)
    for ev in events:
        if not isinstance(ev, Mapping) or type(ev.get("seq")) is not int: continue
        if ev.get("type") != REVIEW_RECEIVED or (ev.get("actor") or {}).get("role") != "reviewer": continue
        rp = ev.get("payload") or {}
        if (rp.get("review_id") == payload.get("review_id") and rp.get("verdict") in ("pass", "discipline_only")
                and ev.get("object") == target_obj and (rp.get("report") or {}).get("sha256") == payload.get("review_digest")
                and rg < ev["seq"] and (ag is None or ev["seq"] < ag)):
            return ev
    return None

def review_report_path(events: Sequence[Mapping[str, Any]], payload: Mapping[str, Any]) -> str | None:
    path = ((find_review_event(events, payload) or {}).get("payload") or {}).get("report", {}).get("path")
    return path if isinstance(path, str) and path.strip() else None

def parse_review_original(review_raw: bytes | None, expected_digest: str) -> tuple[dict[str, Any] | None, str | None]:
    if not isinstance(review_raw, (bytes, bytearray)): return None, "缺少或无法读取性质评审原件"
    raw = bytes(review_raw)
    if sha256_hex(raw) != expected_digest: return None, "性质评审原件字节哈希与 review_digest 不符"
    try: doc = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_dict)
    except (UnicodeError, ValueError) as exc: return None, f"性质评审原件不是合法 JSON：{exc}"
    return (doc, None) if isinstance(doc, dict) else (None, "性质评审原件必须是 JSON 对象")

def _counts_p0_p1(review: Mapping[str, Any]) -> int | None:
    counts = (review.get("payload") or {}).get("counts")
    if not isinstance(counts, Mapping): return None
    p0 = [v for k, v in counts.items() if isinstance(k, str) and k.lower() == "p0"]
    p1 = [v for k, v in counts.items() if isinstance(k, str) and k.lower() == "p1"]
    if len(p0) != 1 or len(p1) != 1 or type(p0[0]) is not int or type(p1[0]) is not int or p0[0] < 0 or p1[0] < 0: return None
    return p0[0] + p1[0]

def _revoked_grants(events: Sequence[Mapping[str, Any]]) -> set[str]:
    return {str(v) for ev in events if ev.get("type") == GRANT_REVOKED and (ev.get("actor") or {}).get("role") == "supervisor"
            for v in ((ev.get("payload") or {}).get("grant_id"), ev.get("cause_seq")) if v is not None}

def decide(
    events: Iterable[Mapping[str, Any]], payload: Any, *, at: str | None = None, check_at: str, actor_id: str | None = None,
    envelope_object: Mapping[str, Any] | None = None, expected_artifact: Mapping[str, Any] | None = None,
    expected_finding_code: str | None = None, expected_finding_hash: str | None = None,
    review_raw: bytes | None = None, rerun: Mapping[str, Any] | None = None,
    waiver_seq: int | None = None, require_rerun: bool = True, require_registered: bool = True,
    allow_legacy_rerun: bool = True,
) -> tuple[str, str] | None:
    """AC-211 性质豁免唯一验真入口：通过返回 None，拒绝返回 (code, detail)。"""
    if problems := payload_violations(payload): return "E_LEDGER_SCHEMA", "；".join(problems)
    art = payload["artifact"]
    if envelope_object is not None and dict(envelope_object) != envelope_for_artifact(art): return "E_LEDGER_SCHEMA", "封套 object 与 payload.artifact 不一致"
    if expected_artifact is not None and art != dict(expected_artifact): return "E_LEDGER_SCHEMA", "豁免绑定的制品哈希或版本已漂移"
    if expected_finding_code is not None:
        if expected_finding_code in NON_WAIVABLE_CODES or expected_finding_code not in WAIVABLE_DISCIPLINE_CODES:
            return "E_LEDGER_SCHEMA", f"原 finding 码不可豁免：{expected_finding_code}"
        if payload["finding_code"] != expected_finding_code: return "E_LEDGER_SCHEMA", "豁免 finding_code 与原 finding 不符"
    if expected_finding_hash is not None and payload["finding_hash"] != expected_finding_hash: return "E_LEDGER_SCHEMA", "豁免绑定的 finding_hash 已漂移"
    verify_at = _iso_moment(check_at)
    if verify_at is None: return "E_LEDGER_SCHEMA", "豁免事件时刻或核验时刻无效"
    visible = ledger_time_view.visible_prefix_times(
        (ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int), verify_at)
    if waiver_seq is None:
        waiver_at = _iso_moment(at)
        if not ledger_time_view.is_at_or_before(waiver_at, verify_at): return "E_LEDGER_SCHEMA", "豁免事件时刻或核验时刻无效"
    else:
        waiver_at = next((stamp for ev, stamp in visible if ev["seq"] == waiver_seq
                          and ev.get("type") == EVIDENCE_WAIVED and ev.get("payload") == payload
                          and (ev.get("actor") or {}).get("role") == "supervisor"
                          and (ev.get("actor") or {}).get("id") == actor_id
                          and ev.get("object") == envelope_for_artifact(art)), None)
        if waiver_at is None: return "E_LEDGER_SCHEMA", "找不到可见前缀中已核验的 evidence.waived 豁免事件"
    seq_list = [ev for ev, _ in visible]
    latest = latest_registrations(seq_list).get((art["kind"], art["id"]))
    if latest is _CONFLICT: return "E_LEDGER_SCHEMA", "制品存在冲突的注册事件"
    if require_registered:
        if latest is None or latest != (art["rev"], art["hash"]): return "E_LEDGER_SCHEMA", "制品未注册、已升版或哈希与当前最新注册版本不符"
    elif latest is not None and (art["rev"] < latest[0] or (art["rev"] == latest[0] and art["hash"] != latest[1])):
        return "E_LEDGER_SCHEMA", "制品为历史版本或与已注册版本哈希不符"

    by_seq, revoked = {ev["seq"]: ev for ev in seq_list}, _revoked_grants(seq_list)
    obj_id, ref, fhash = {"kind": art["kind"], "id": art["id"], "revision": art["rev"]}, artifact_ref(art), payload["finding_hash"]
    def _grant(seq: int, stage: str) -> Mapping[str, Any] | None:
        ev = by_seq.get(seq)
        gp, sc = (ev or {}).get("payload") or {}, ((ev or {}).get("payload") or {}).get("scope") or {}
        if not (ev and ev.get("type") == GRANT_RECORDED and (ev.get("actor") or {}).get("role") == "supervisor"
                and str(seq) not in revoked and f"{GRANT_RECORDED}#{seq}" not in revoked
                and gp.get("object") == obj_id and sc.get("kind") == WAIVER_SCOPE_KIND and sc.get("stage") == stage
                and sc.get("artifact") == ref and sc.get("finding_hash") == fhash): return None
        if stage == "waiver" and any(sc.get(k) != payload[k] for k in ("review_id", "review_digest", "rerun_digest")): return None
        return ev

    rgrant, wgrant = _grant(payload["review_grant_seq"], "nature_review"), _grant(payload["authorization_seq"], "waiver")
    if rgrant is None or wgrant is None: return "E_LEDGER_SCHEMA", "缺有效的性质评审授权或绑定最终决定的独立豁免授权"
    if (decider := decider_from_grant(wgrant)) is None or payload["decision_by"] != decider:
        return "E_LEDGER_SCHEMA", "decision_by 必须与第二步授权的 authorization 精确一致"

    review = find_review_event(seq_list, payload)
    reviewer_id = ((review or {}).get("actor") or {}).get("id")
    if (review is None or not isinstance(reviewer_id, str) or not reviewer_id.strip()
            or not isinstance(actor_id, str) or not actor_id.strip() or reviewer_id == actor_id):
        return "E_LEDGER_SCHEMA", "缺独立性质评审 review.received、落账主体缺失或与评审主体相同"
    if (p0_p1 := _counts_p0_p1(review)) is None or p0_p1 != 0: return "E_LEDGER_SCHEMA", "不可豁免硬清单命中：性质评审缺失或存在未解 P0/P1"
    review_doc, review_err = parse_review_original(review_raw, payload["review_digest"])
    if review_err is not None or review_doc is None: return "E_LEDGER_SCHEMA", review_err or "缺少性质评审原件"
    if review_doc.get("conclusion") != "discipline_only" or any(review_doc.get(k) != payload[k] for k in ("artifact", "finding_hash", "review_id", "finding_code")):
        return "E_LEDGER_SCHEMA", "性质评审原件结论或绑定不符（affects_project 不可豁免）"
    baseline = review_doc.get("assertions_sha256")
    if type(baseline) is not str or _HEX64.fullmatch(baseline) is None:
        return "E_LEDGER_SCHEMA", "性质评审原件缺少断言源码基线 assertions_sha256"
    if waiver_seq is not None and payload["authorization_seq"] >= waiver_seq: return "E_LEDGER_SCHEMA", "豁免事件必须晚于独立豁免授权"
    review_at = next(stamp for ev, stamp in visible if ev is review)
    for g, t_at in ((rgrant, review_at), (wgrant, waiver_at), (wgrant, verify_at)):
        gat, gexp = _iso_moment(g.get("at")), _iso_moment((g.get("payload") or {}).get("expires_at"))
        if not ledger_time_view.is_active_window(gat, gexp, at=t_at): return "E_LEDGER_SCHEMA", "授权在生效或提交核验时刻未生效或已过期"

    if require_rerun or rerun is not None:
        allowed = RERUN_SCHEMAS if allow_legacy_rerun else (RERUN_SCHEMA,)
        if not isinstance(rerun, Mapping) or type(rerun.get("schema")) is not str or rerun["schema"] not in allowed: return "E_LEDGER_SCHEMA", "缺宿主当前树复跑收据"
        if any(rerun.get(k) != payload[k] for k in ("artifact", "finding_hash", "finding_code", "review_id", "review_digest")):
            return "E_LEDGER_SCHEMA", "宿主复跑收据绑定与豁免不符"
        for key, expected, label in WAIVER_HARD_CHECKS:
            if type(rerun.get(key)) is not type(expected) or rerun.get(key) != expected:
                return (flow_model.FIELD_OUT_OF_RANGE if key == "green_gate_ok" else "E_LEDGER_SCHEMA"), f"不可豁免硬清单命中：{label}"
        if rerun.get("assertions_sha256") != baseline:
            return "E_LEDGER_SCHEMA", "不可豁免硬清单命中：断言被跳过或删改"
        if rerun.get("finding_verified") is not True:
            return "E_LEDGER_SCHEMA", "不可豁免硬清单命中：原证不可读或造假"
        if not waiver_snapshot.same_snapshot(rerun.get("snapshot_digest"), rerun.get("after_snapshot_digest")):
            return "E_LEDGER_SCHEMA", "不可豁免硬清单命中：账本/签名/权限完整性故障"
        if sha256_hex(canonical_bytes(dict(rerun))) != payload["rerun_digest"]:
            legacy_ok = (allow_legacy_rerun and waiver_seq is not None and rerun.get("schema") == RERUN_SCHEMA
                         and sha256_hex(canonical_bytes({**rerun, "schema": RERUN_SCHEMA_LEGACY})) == payload["rerun_digest"])
            if not legacy_ok: return "E_LEDGER_SCHEMA", "宿主复跑摘要已漂移"
    return None

def derive_debt_binding(table: str | None, row: Mapping[str, Any], events: Sequence[Mapping[str, Any]]) -> tuple[dict[str, Any], str]:
    table_code, row_code = _TABLE_CODES.get(table or ""), row.get("code")
    if row_code is not None and (type(row_code) is not str or not row_code.strip()): raise ValueError("E_LEDGER_SCHEMA: 原债 code 必须是非空字符串")
    if table_code and row_code and table_code != row_code: raise ValueError("E_LEDGER_SCHEMA: 原债 code 与所属债表硬码冲突")
    code = table_code or row_code
    if not code: raise ValueError("E_LEDGER_SCHEMA: 原债缺少可独立确定的 finding_code")
    if code in NON_WAIVABLE_CODES or code not in WAIVABLE_DISCIPLINE_CODES: raise ValueError(f"E_LEDGER_SCHEMA: 原债硬码不可豁免：{code}")
    if (art := row.get("artifact")) is not None:
        if not valid_artifact(art): raise ValueError("E_LEDGER_SCHEMA: 原债缺少完整制品绑定 {kind,id,rev,hash}")
        return dict(art), code
    if table == "run_debt" and isinstance(row.get("drawing"), str) and type(row.get("rev")) is int:
        latest = latest_registrations(events).get(("drawing", row["drawing"]))
        if latest is None or latest is _CONFLICT or latest[0] != row["rev"]: raise ValueError("E_LEDGER_SCHEMA: 原债指向的图纸未注册或已升版")
        return {"kind": "drawing", "id": row["drawing"], "rev": row["rev"], "hash": latest[1]}, code
    raise ValueError("E_LEDGER_SCHEMA: 原债缺少完整制品绑定 {kind,id,rev,hash}")

def apply_milestone_waivers(
    events: Sequence[Mapping[str, Any]], findings: Sequence[Mapping[str, Any]], *, l1_green: bool,
    blocks: Sequence[Mapping[str, Any]], check_at: str, finding_hash_fn: Callable[[Mapping[str, Any]], str],
    drawing_hash_fn: Callable[[Mapping[str, Any]], str],
    run_rerun_fn: Callable[[Mapping[str, Any] | None, Mapping[str, Any]], tuple[bytes | None, dict[str, Any]]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    verify_at = _iso_moment(check_at)
    if verify_at is None:
        return [dict(item) for item in findings], []
    visible = ledger_time_view.visible_prefix(
        (ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int), verify_at)
    regs = latest_registrations(visible)
    blocks_by_id = {b["drawing_id"]: b for b in blocks if isinstance(b, Mapping) and isinstance(b.get("drawing_id"), str)}
    waiver_events = [ev for ev in visible if ev.get("type") == EVIDENCE_WAIVED
                     and (ev.get("actor") or {}).get("role") == "supervisor"]
    updated, waived = [], []
    for item in findings:
        code = str(item.get("code") or "")
        if not (l1_green and item.get("gap") and code in WAIVABLE_DISCIPLINE_CODES and code not in NON_WAIVABLE_CODES):
            updated.append(dict(item)); continue
        expected_art, block = None, None
        if code == "E_RUN_DEBT_EXPIRED":
            did = str(item.get("subject") or "").split("/")[0]
            block, latest = blocks_by_id.get(did), regs.get(("drawing", did))
            if block is not None and isinstance(latest, tuple) and latest == (block.get("revision"), drawing_hash_fn(block)):
                expected_art = {"kind": "drawing", "id": did, "rev": latest[0], "hash": latest[1]}
        if expected_art is None: updated.append(dict(item)); continue
        fhash, matched = finding_hash_fn(item), None
        for ev in reversed(waiver_events):
            p = ev.get("payload") or {}
            if p.get("artifact") != expected_art or p.get("finding_hash") != fhash or p.get("finding_code") != code: continue
            review_raw, host_rerun = run_rerun_fn(block, p)
            if decide(visible, p, check_at=check_at, actor_id=(ev.get("actor") or {}).get("id"),
                      envelope_object=ev.get("object"), expected_artifact=expected_art, expected_finding_code=code,
                      expected_finding_hash=fhash, review_raw=review_raw, rerun=host_rerun, waiver_seq=ev["seq"],
                      require_rerun=True, require_registered=True) is None:
                matched = ev; break
        if matched is None: updated.append(dict(item)); continue
        p = matched["payload"]
        updated.append({**item, "gap": False, "waived_by_seq": matched["seq"]})
        waived.append({"kind": "evidence_waiver", "waiver_seq": matched["seq"],
                       **{k: p[k] for k in ("finding_code", "finding_hash", "artifact", "conclusion", "review_id",
                                            "decision_by", "authorization_seq", "review_grant_seq", "review_digest", "rerun_digest")},
                       "finding": dict(item)})
    return updated, waived
