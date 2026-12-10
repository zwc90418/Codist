"""M10A 收口日前置：核对原表、冻结原状、逐笔现场复核与合规凭证，不修改仓内文件或账本。"""

from __future__ import annotations

import argparse, hashlib, io, json, re, subprocess
from contextlib import redirect_stdout
from dataclasses import asdict
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

from . import (
    ledger_time_view, checklist, closure, closure_model, debt_due, drawing_parse, drawing_prd, drawing_schema, drawing_task,
    evidence_waiver, gate_adjudication, ledger_core, ledger_store, plan_inputs, prd, prd_checks,
    prd_contract_baseline, prd_schema, review_debt, run_debt,
)
from .ledger_shapes import RATCHET_ARCH

FROZEN_REV = "9564fd399e6f770b59c4161051bd6eb611811ca0"
HISTORICAL_COUNT, PRIOR_MILESTONE, URGENT_ORIGINAL_DUE = 46, "M9", "2026-11-30"
URGENT_ACS = ("AC-40", "AC-43", "AC-46", "AC-47")
PATHS = {**{key: path for key, (path, _) in plan_inputs.ARCH_DEBT_TABLES.items()},
         "prd": prd_contract_baseline.RELATIVE_PATH.as_posix(), "capability": checklist.BASELINE_PATH,
         "review": review_debt.PATH.as_posix(), "manual": checklist.MANUAL_PATH, "run_debt": run_debt.RELATIVE.as_posix()}
SUPPLEMENTS = {key: PATHS[key] for key in ("prd", "capability", "review")}
SCHEMAS = {"prd": prd_contract_baseline.SCHEMA, "capability": checklist.BASELINE_SCHEMA, "review": review_debt.SCHEMA}
DISPOSITIONS = "docs/closure/debt-dispositions/M10A.json"
_DAY, _MILESTONE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}"), re.compile(r"M[0-9]+[A-Z]?")
_SHA256, _REJECTION = re.compile(r"[0-9a-f]{64}"), re.compile(r"\bE_[A-Z0-9_]+\b")


class DebtError(ValueError):
    def __init__(self, code: str, subject: str, detail: str):
        self.issue = {"code": code, "subject": subject, "detail": detail}
        super().__init__(f"{subject}: {detail}")

def _reject(subject: str, detail: str, code: str = "E_FIELD_MISSING") -> None:
    raise DebtError(code, subject, detail)

def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _date(value: Any) -> date:
    if not isinstance(value, str) or not _DAY.fullmatch(value): raise ValueError("要求 YYYY-MM-DD")
    return date.fromisoformat(value)

def _digest(row: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _frozen(root: Path) -> dict[str, Any]:
    frozen = {}
    for table, path in PATHS.items():
        result = subprocess.run(["git", "--no-replace-objects", "show", f"{FROZEN_REV}:{Path(path).as_posix()}"],
                                cwd=root, capture_output=True, check=False, timeout=10)
        if result.returncode: _reject(path, f"读不到冻结原状 {FROZEN_REV}")
        frozen[table] = ([json.loads(line) for line in result.stdout.splitlines() if line.strip()]
                         if table == "manual" else json.loads(result.stdout))
    return frozen


def _live(root: Path) -> dict[str, Any]:
    tables = plan_inputs.load_close_debt_snapshot(root, SUPPLEMENTS)
    manual, findings = checklist.load_manual(root)
    tables["manual"] = {"present": (root / PATHS["manual"]).is_file(), "rows": manual, "error": findings}
    live = {}
    for table, path in PATHS.items():
        source = tables[table]
        if table == "run_debt":
            if not source.present or source.malformed or source.due is None:
                _reject(path, f"必需原表缺失或格式错误：{source.malformed}")
            live[table] = {"due": source.due.isoformat(), "owner": source.owner,
                           "items": [{k: v for k, v in asdict(item).items() if k != "index"} for item in source.items]}
        else:
            if not source["present"] or source["error"]: _reject(path, f"必需原表缺失或不可读：{source['error']}")
            if table in SCHEMAS and source["rows"].get("schema") != SCHEMAS[table]:
                _reject(path, f"必需原表 schema 必须是 {SCHEMAS[table]}", "E_TYPE_MISMATCH")
            live[table] = source["rows"]
    return live


def _identity(table: str, row: dict[str, Any]) -> tuple[Any, ...]:
    if table == "prd": return row["ac_id"], row["rule"]
    if table == "layers": return row["from"], row["to"]
    if table == "clock": return row["path"], row["line"]
    if table == "capability": return (row["capability"],)
    if table == "run_debt": return tuple(row[key] for key in run_debt.IDENTITY_KEYS)
    if table == "manual": return (row["ac_id"],)
    if table == "review": return tuple(row["artifact"][key] for key in ("kind", "id", "rev"))
    raise ValueError(f"未知债表 {table}")


def _rows(table: str, data: Any) -> dict[str, dict[str, Any]]:
    path, indexed = PATHS[table], {}
    try:
        if table == "ratchet":
            entries = data.items()
        else:
            items = data if table in {"layers", "clock", "manual"} else data["items"]
            if not isinstance(items, list): raise ValueError("items 必须是数组")
            entries = ((_identity(table, row), row) for row in items)
        for identity, raw in entries:
            parts = (identity,) if table == "ratchet" else identity
            if not all(_text(part) or type(part) is int and part > 0 for part in parts):
                raise ValueError("无效单笔标识")
            key, row = path + "#" + json.dumps(parts, separators=(",", ":"), ensure_ascii=False), dict(raw)
            if table == "run_debt": row.update(due=data["due"], owner=data["owner"])
            if table == "ratchet" and row.get("path", identity) != identity:
                raise ValueError("ratchet 行内 path 与表键不同")
            if key in indexed: raise ValueError(f"重复单笔标识 {key}")
            indexed[key] = row
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        _reject(path, f"债表形状无效：{exc}", "E_TYPE_MISMATCH")
    return indexed


def _due(table: str, row: dict[str, Any], milestone: str, today: date, closed: frozenset[str],
         arch_rev: int | None) -> bool:
    if table == "ratchet" and "due" not in row: return False
    value = row["due"]
    if table in plan_inputs.ARCH_DEBT_TABLES:
        due, error = debt_due.parse_due(value, identity=debt_due.entry_identity(table, row))
        if error or due is None: raise ValueError(error["message"] if error else "无效 ARCH due")
        return (debt_due.anchors_milestone(due, milestone) or due.deadline == today
                or debt_due.is_overdue(due, closed, today, current_rev=arch_rev))
    if table == "capability" and isinstance(value, str) and _MILESTONE.fullmatch(value):
        return value in {milestone, "M10"}
    if table == "review" and row.get("status") not in review_debt.STATUSES: raise ValueError("无效评审债 status")
    return _date(value) <= today or row.get("target_milestone") in {milestone, "M10"}


def _proof_file(root: Path, ref: dict[str, Any]) -> bytes:
    rel = Path(ref["path"])
    target = (root / rel).resolve(strict=True)
    if rel.anchor or ".." in rel.parts or not target.is_relative_to(root) or not target.is_file():
        raise ValueError("凭证必须是仓内普通文件")
    data = target.read_bytes()
    if ref.get("sha256") != hashlib.sha256(data).hexdigest(): raise ValueError(f"凭证哈希不符：{rel}")
    return data

def _receipt(root: Path, ref: Any, key: str, row: dict[str, Any], used: set[str]) -> dict[str, Any]:
    record, pin = json.loads(_proof_file(root, ref)), ref["sha256"]
    if pin in used or not isinstance(record, dict) or record.get("debt") != key or record.get("debt_sha256") != _digest(row):
        raise ValueError("凭证复用，或未绑定单笔标识与原表行哈希")
    used.add(pin)
    return record

def _authorization(record: dict[str, Any], row: dict[str, Any]) -> None:
    if (record.get("schema") != "codist/debt-extension@1" or not _text(record.get("reason"))
            or record.get("target_milestone") != "M10" or record.get("from_due") != URGENT_ORIGINAL_DUE
            or record.get("due") != row["due"]):
        raise ValueError("缺独立操作员授权、理由或 M10 到期目标（含原 due 和获准 due）")
    raise ValueError("缺有权签发的单笔授权：账本尚无绑定本债 ID、冻结行哈希、理由及 M10 目标的事件契约")

def _event(events: dict[int, dict[str, Any]], seq: Any, kind: str) -> dict[str, Any]:
    event = events.get(seq, {}) if type(seq) is int else {}
    if event.get("type") != kind or event.get("actor", {}).get("role") not in ledger_core.allowed_roles(kind):
        raise ValueError(f"缺已核验且有权签发的 {kind} 事件")
    return event

def _artifact_block(root: Path, kind: str, aid: str, rev: int) -> tuple[dict[str, Any], str]:
    if kind == "drawing" and (raw := closure.read_repo_file(root, f"drawings/{aid}.md")) is not None:
        block, errs = drawing_parse.parse_document_bytes(raw)
        if block is not None and not errs and block.get("drawing_id") == aid and block.get("revision") == rev:
            return block, drawing_schema.drawing_hash(block)
    if kind == "prd" and (raw := closure.read_repo_file(root, f"prd/{aid}.md")) is not None:
        block, errs = prd.parse_document(raw.decode("utf-8"))
        if block is not None and not errs and block.get("prd_id") == aid and block.get("revision") == rev:
            return block, prd.prd_hash(block)
    raise ValueError("找不到当前制品正本或版本不符，无法核对同哈希制品")

def _verify_prd(root: Path, key: str, row: dict[str, Any], live: dict[str, Any] | None, current_prd: dict[str, Any],
                events: dict[int, dict[str, Any]], today: date) -> dict[str, Any]:
    ac_id, rule = row.get("ac_id"), row.get("rule")
    if rule not in prd_contract_baseline.RULES or live is not None:
        raise ValueError("现行 PRD 基线仍豁免该笔债，或规则不在可现场复核范围")
    pin = current_prd.get("prd") if isinstance(current_prd, dict) else None
    if not (isinstance(pin, dict) and _text(pin.get("id")) and type(pin.get("revision")) is int and pin["revision"] >= 1
            and isinstance(pin.get("hash"), str) and _SHA256.fullmatch(pin["hash"])):
        raise ValueError("现行 PRD 基线缺少有效 pin")
    reg = evidence_waiver.latest_registrations(list(events.values())).get(("prd", pin["id"]))
    if reg is None or reg is evidence_waiver._CONFLICT or reg != (pin["revision"], pin["hash"]):
        raise ValueError("现行 PRD pin 未在已核验账本注册或已漂移")
    block, digest = _artifact_block(root, "prd", pin["id"], pin["revision"])
    if digest != pin["hash"]: raise ValueError("磁盘 PRD 正本哈希与已注册 pin 不符")
    matches = [(i, ac) for i, ac in enumerate(block.get("acceptance") or ()) if isinstance(ac, dict) and ac.get("ac_id") == ac_id]
    if len(matches) != 1 or not any(isinstance(r, dict) and ac_id in (r.get("acceptance") or ()) for r in block.get("requirements") or ()):
        raise ValueError(f"已注册 PRD 中未唯一定位到受需求引用的 {ac_id}")
    idx, ac = matches[0]
    shape_errs: list[dict[str, Any]] = []
    prd_schema._check_acceptance(ac, f"/acceptance/{idx}", shape_errs)
    prd_checks._check_verify(ac.get("verify"), f"/acceptance/{idx}/verify", shape_errs, criterion=ac.get("criterion"))
    if shape_errs or (policy := closure_model.case_and_manual_policy(ac, f"/acceptance/{idx}/verify")):
        raise ValueError(f"{ac_id} 的 {rule} 契约缺陷仍在或验收形态不合法：{(shape_errs or policy)[0]['message']}")
    return {"mode": "prd_contract_rule", "debt": key, "ac_id": ac_id, "rule": rule, "date": today.isoformat(),
            "artifact": {"kind": "prd", "id": pin["id"], "rev": pin["revision"], "hash": digest},
            "exit_code": 0, "summary": f"{ac_id} ({rule}) 现场复核无违规且已移出基线"}

def _verify_run_debt(root: Path, key: str, row: dict[str, Any], live: dict[str, Any] | None,
                     events: dict[int, dict[str, Any]], claimed_check: Any, today: date) -> dict[str, Any]:
    reg = evidence_waiver.latest_registrations(list(events.values())).get(("drawing", row["drawing"]))
    if reg is None or reg is evidence_waiver._CONFLICT or reg[0] < row["rev"]:
        raise ValueError("本笔债缺有效检查绑定（图纸未注册或版本不符）")
    block, digest = _artifact_block(root, "drawing", row["drawing"], reg[0])
    if digest != reg[1]: raise ValueError("磁盘图纸正本哈希与已注册 pin 不符")
    run = run_debt._block_runs(block).get(row["task"], {}).get(row["run"])
    cmd, expect = (run.get("cmd"), run.get("expect_exit")) if isinstance(run, dict) else (None, None)
    if drawing_task.machine_cmd_verdict(cmd) is not None or type(expect) is not int:
        raise ValueError("本笔债缺有效检查绑定（原命令为空洞命令或缺少可断言退出码）")
    if live is not None: raise ValueError("现行 RUN-DEBT 仍豁免该笔债")
    if claimed_check != cmd: raise ValueError("清偿收据检查口径与已绑定命令不符")
    state: dict[str, Any] = {"temporary": None, "root": None}
    try: res = closure._run_command(run, root, state)
    finally:
        if state.get("temporary") is not None: state["temporary"].cleanup()
    expect_code = run.get("expect_code")
    if (res.get("self_skipped") or res.get("isolation_violation") or res.get("timeout")
            or type(res.get("actual_exit")) is not int or res.get("assertions_compromised")
            or res["actual_exit"] != expect or (expect_code and res.get("actual_code") != expect_code)
            or (expect == 0 and res.get("actual_code"))):
        raise ValueError(f"逐笔命令实测未通过（exit={res.get('actual_exit')}, expect={expect}, "
                         f"skipped={res.get('self_skipped')}, violation={res.get('isolation_violation')}, code={res.get('actual_code')}）")
    return {"mode": "command", "debt": key, "cmd": cmd, "date": today.isoformat(), "exit_code": res["actual_exit"],
            "artifact": {"kind": "drawing", "id": row["drawing"], "rev": reg[0], "hash": digest},
            "output_sha256": res.get("output_sha256"), "content_sha256": res.get("content_sha256")}

def _clearance(root: Path, record: dict[str, Any], row: dict[str, Any], live: dict[str, Any] | None, table: str,
               current: dict[str, Any], events: dict[int, dict[str, Any]], evidence: dict[str, Any],
               today: date) -> dict[str, Any]:
    result = json.loads(_proof_file(root, evidence))
    if (not isinstance(result, dict) or result.get("schema") != "codist/debt-clearance@1"
            or result.get("outcome") != "settled" or type(result.get("exit_code")) is not int or result["exit_code"] != 0
            or result.get("debt") != record["debt"] or result.get("debt_sha256") != record["debt_sha256"]
            or not _text(result.get("check"))):
        raise ValueError("清偿收据必须绑定本笔债、对应检查口径及其零退出码")
    source = json.loads(_proof_file(root, result["source"]))
    if (not isinstance(source, dict) or source.keys() != {"debt", "debt_sha256", "check", "exit_code", "ok", "findings", "stdout", "stderr"}
            or any(source[f] != result[f] for f in ("debt", "debt_sha256", "check"))
            or type(source.get("exit_code")) is not int or source["exit_code"] != 0
            or source.get("ok") is not True or source.get("findings") != []
            or any(not isinstance(s, str) or _REJECTION.search(s) for s in (source["stdout"], source["stderr"]))):
        raise ValueError("清偿原件不是本笔债的成功输出（退出码、拒绝码或检查绑定冲突）")
    if table == "prd":
        if result["check"] != f"prd:{row['rule']}": raise ValueError("清偿收据检查口径与原债绑定不符")
        return _verify_prd(root, record["debt"], row, live, current.get("prd", {}), events, today)
    if table == "run_debt":
        return _verify_run_debt(root, record["debt"], row, live, events, result["check"], today)
    raise ValueError("本笔债缺有效检查绑定，不能仅凭自报收据清偿")

_gate_binding = gate_adjudication.check_debt_binding
def _live_artifact_hash(root: Path, artifact: Any) -> str:
    return _artifact_block(root, artifact["kind"], artifact["id"], artifact["rev"])[1] if gate_adjudication.valid_artifact(artifact) else ""


def waive_decision(root: Path, record: dict[str, Any], row: dict[str, Any], events: dict[int, dict[str, Any]],
                   seq: int, evidence: dict[str, Any], *, table: str | None = None, check_at: str | None = None) -> None:
    instant = evidence_waiver._iso_moment(check_at)
    if instant is None: raise ValueError("E_LEDGER_SCHEMA: 缺少有效提交核验时刻 check_at")
    ev = events.get(seq, {})
    if ev.get("type") != ledger_core.EVIDENCE_WAIVED or ev.get("actor", {}).get("role") not in ledger_core.allowed_roles(ledger_core.EVIDENCE_WAIVED):
        raise ValueError("缺核验过的性质评审决定和独立的操作员豁免授权")
    all_events = ledger_time_view.visible_prefix(events.values(), instant)
    expected_art, expected_code = evidence_waiver.derive_debt_binding(table, row, all_events)
    proof = json.loads(_proof_file(root, evidence))
    if not isinstance(proof, dict): raise ValueError("E_LEDGER_SCHEMA: 豁免凭证必须是 JSON 对象")
    rev_path = evidence_waiver.review_report_path(all_events, ev["payload"])
    rev_raw = closure.read_repo_file(root, rev_path) if rev_path else None
    rev_doc, rev_err = evidence_waiver.parse_review_original(rev_raw, ev["payload"].get("review_digest", ""))
    if rev_err is not None or rev_doc is None: raise ValueError(f"E_LEDGER_SCHEMA: {rev_err}")
    if "review" in proof and proof["review"] != rev_doc:
        raise ValueError("E_LEDGER_SCHEMA: 豁免凭证中的 review 与评审原件不一致")
    if expected_art["kind"] != "drawing":
        raise ValueError("E_LEDGER_SCHEMA: 当前仅支持可宿主实跑核验的 drawing 制品豁免")
    md_raw = closure.read_repo_file(root, f"drawings/{expected_art['id']}.md")
    if md_raw is None: raise ValueError("E_LEDGER_SCHEMA: 找不到当前图纸正本，禁止凭旧 proof 销债")
    disk_block, errs = drawing_parse.parse_document_bytes(md_raw)
    if disk_block is None or errs or drawing_schema.drawing_hash(disk_block) != expected_art["hash"]:
        raise ValueError("E_LEDGER_SCHEMA: 磁盘图纸正本不可解析或与原债制品哈希不符")
    prd_block, problems = drawing_prd.read_prd_block(root, disk_block)
    if prd_block is None or problems: raise ValueError("E_LEDGER_SCHEMA: 找不到图纸钉住的 PRD 正本")
    _, host = closure.run_waiver_rerun(root, disk_block, prd_block, all_events, ev["payload"], check_at=str(check_at))
    if issue := evidence_waiver.decide(
        all_events, ev["payload"], at=ev["at"], check_at=str(check_at), actor_id=ev["actor"]["id"],
        envelope_object=ev["object"], expected_artifact=expected_art, expected_finding_code=expected_code,
        expected_finding_hash=record["debt_sha256"], review_raw=rev_raw, rerun=json.loads(host.receipt),
        waiver_seq=seq, require_rerun=True, require_registered=True):
        raise ValueError(f"{issue[0]}: {issue[1]}")


def _disposition(root: Path, record: dict[str, Any], row: dict[str, Any], table: str,
                 events: dict[int, dict[str, Any]], urgent: bool, used_events: set[int], check_at: str | None,
                 target: dict[str, Any] | None = None, *, live: dict[str, Any] | None = None,
                 current: dict[str, Any] | None = None, today: date | None = None) -> str:
    kind = record.get("kind")
    if record.get("schema") != "codist/debt-disposition@1" or kind not in {"cleared", "waived", "adjudicated"}:
        raise ValueError("缺清偿、REQ-185 性质豁免或 REQ-188 裁决凭证")
    if urgent and kind == "adjudicated": raise ValueError("四笔急债的普通裁决或顺延不算清偿")
    evidence = record["evidence"]
    if kind == "cleared":
        if today is None: raise ValueError("缺显式收口核验日期")
        ver = _clearance(root, record, row, live, table, current or {}, events, evidence, today)
        if target is not None: target["verification"] = ver
        return kind
    seq = record.get("event_seq")
    if type(seq) is not int or seq in used_events: raise ValueError("缺独立账本事件或账本凭证复用")
    if kind == "waived":
        waive_decision(root, record, row, events, seq, evidence, table=table, check_at=check_at)
    else:
        event = _event(events, seq, "finding.adjudicated")
        _proof_file(root, evidence)
        art = row.get("artifact")
        same_obj = isinstance(art, dict) and all(event["object"].get(f) == art.get(f) for f in ("kind", "id", "rev"))
        live_hash = _live_artifact_hash(root, art) if (same_obj and event["payload"].get("schema") == gate_adjudication.ADJUDICATION_SCHEMA_V2) else ""
        proj = gate_adjudication.decide_debt(events.values(), event, row=row, live_hash=live_hash, check_at=str(check_at or ""))
        if target is not None: target["adjudication"] = proj
    used_events.add(seq)
    return kind
def _reconcile(root: Path, milestone: str, today: date, index: dict[str, Any], events: list[dict[str, Any]], check_at: str | None,
               original: dict[str, Any], current: dict[str, Any], report: dict[str, Any]) -> None:
    used, used_events, event_index = set(), set(), {event["seq"]: event for event in events}
    closed = debt_due.closed_milestones(event for event in events if event["type"] == "milestone.closed"
                                       and event["object"] == {"kind": "milestone", "id": event["payload"]["milestone_id"]})
    arch = ledger_core.effective_arch_registration(events, RATCHET_ARCH)
    if PRIOR_MILESTONE not in closed or arch is None:
        missing = [label for absent, label in ((PRIOR_MILESTONE not in closed, f"milestone.closed ({PRIOR_MILESTONE})"),
                   (arch is None, f"arch.registered ({RATCHET_ARCH})")) if absent]
        _reject("ledger", f"无法判定到期：缺核验的历史基准事件 {', '.join(missing)}")
    arch_rev, known, urgent_seen = arch["payload"]["revision"], set(), set()
    for table, path in PATHS.items():
        before, after = _rows(table, original[table]), _rows(table, current[table])
        historical = {key for key, row in before.items() if table == "review" and row.get("status") == "placeholder"}
        if table == "review" and len(historical) != HISTORICAL_COUNT:
            _reject(path, "冻结快照必须含 46 条历史占位", "E_FIELD_OUT_OF_RANGE")
        report["tables"][path] = {"original": len(before), "current": len(after), "historical_placeholders": len(historical)}
        for key in sorted(before.keys() | after.keys()):
            old, live = before.get(key), after.get(key)
            row = before[key] if key in before else after[key]
            known.add(key)
            ac_id = row.get("ac_id")
            urgent = table == "prd" and ac_id in URGENT_ACS and row.get("rule") == "manual_fields"
            if urgent:
                urgent_seen.add(ac_id)
                report["urgent"][ac_id] = {"debt": key, "status": "blocked", "frozen_due": row.get("due"),
                                         "original_sha256": _digest(row), "debt_sha256": _digest(live or row)}
            try:
                if key in historical:
                    _date(row["due"])
                    if live != row: _reject(key, "REQ-187 历史占位不能修改或删除", "E_FIELD_OUT_OF_RANGE")
                    continue
                if old is not None and live is not None and old.get("due") != live.get("due"):
                    _reject(key, "due 与冻结原状不同；不得顺延或批量改期", "E_FIELD_OUT_OF_RANGE")
                due = _due(table, row, milestone, today, closed, arch_rev)
                if live is not None and live is not row:
                    due = _due(table, live, milestone, today, closed, arch_rev) or due
                removed_debt = live is None and "due" in row and not (table == "capability" and _MILESTONE.fullmatch(row["due"]))
                if not (urgent or due or removed_debt): continue
                target = report["urgent"][ac_id] if urgent else report["dispositions"].setdefault(
                    key, {"status": "blocked", "debt_sha256": _digest(live or row)})
                entry = index.get(key, {})
                if urgent:
                    try:
                        if "authorization" not in entry: raise ValueError("缺独立操作员授权、理由和 M10 到期目标")
                        _authorization(_receipt(root, entry["authorization"], key, row, used), row)
                    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
                        target["authorization_error"] = str(exc)
                        report["findings"].append(DebtError("E_FIELD_MISSING", key, str(exc)).issue)
                if "disposition" not in entry: raise ValueError("缺逐笔处置；顺延与未提交的凭证都不算清偿")
                receipt = _receipt(root, entry["disposition"], key, live or row, used)
                kind = _disposition(root, receipt, row, table, event_index, urgent, used_events, check_at, target,
                                    live=live, current=current, today=today)
                target.update(disposition_status=kind, **entry)
                if "authorization_error" not in target: target["status"] = kind
            except DebtError as exc:
                report["findings"].append(exc.issue)
            except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
                report["findings"].append(DebtError("E_FIELD_MISSING", key, f"逐笔前件不齐或无效：{exc}").issue)
    for ac_id in sorted(set(URGENT_ACS) - urgent_seen):
        report["findings"].append(DebtError("E_FIELD_MISSING", ac_id, "冻结或现行 PRD 基线缺急债原状").issue)
    for key in sorted(index.keys() - known):
        report["findings"].append(DebtError("E_FIELD_MISSING", key, "凭证未指向已知原表单笔").issue)
def check(root: Path, milestone: str, today: date, *, check_at: str | None = None) -> dict[str, Any]:
    root = root.resolve()
    report = {"milestone": milestone, "now": today.isoformat(), "prd_check_exit": None, "tables": {},
              "urgent": {}, "dispositions": {}, "findings": []}
    try:
        with redirect_stdout(io.StringIO()) as output:
            report["prd_check_exit"] = prd.main(["check", str(root / "prd/PRD-0001.md"), "--root", str(root),
                                                 "--now", datetime.combine(today, time.min).astimezone().isoformat()])
        if report["prd_check_exit"] != 0:
            raw = output.getvalue().strip()
            try: blocks = [f for f in (json.loads(raw) if raw.startswith("[") else ()) if isinstance(f, dict) and f.get("severity") == "block" and _text(f.get("code"))]
            except ValueError: blocks = []
            report["findings"].extend([DebtError(f["code"], "prd/PRD-0001.md", f.get("message", raw)).issue for f in blocks]
                                      or [DebtError("E_FIELD_OUT_OF_RANGE", "prd/PRD-0001.md", raw).issue])
        original, current = _frozen(root), _live(root)
        index_path = root / DISPOSITIONS
        if not index_path.resolve().is_relative_to(root): _reject(DISPOSITIONS, "凭证索引不得指向仓外", "E_FIELD_OUT_OF_RANGE")
        index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.is_file() else {}
        if not isinstance(index, dict) or any(not isinstance(entry, dict) or entry.keys() - {"authorization", "disposition"}
                                              for entry in index.values()):
            _reject(DISPOSITIONS, "凭证索引须为单笔标识 → 凭证引用的对象", "E_TYPE_MISMATCH")
        ledger = ledger_store.Ledger(root)
        events = ledger.verified_events()
        if ledger.verify() != len(events): _reject("ledger", "账本校验期间事件数变化，请重试")
        instant = datetime.fromisoformat(check_at) if check_at is not None else None
        if instant is not None and instant.utcoffset() is None: raise ValueError("授权核验时刻必须带时区")
        role_ok = lambda event: event["actor"]["role"] in ledger_core.allowed_roles(event["type"])
        events = ledger_time_view.visible_prefix(events, instant, role_filter=role_ok) if instant is not None else ledger_time_view.visible_prefix_on_local_date(events, today, role_filter=role_ok)
        _reconcile(root, milestone, today, index, events, check_at, original, current, report)
    except DebtError as exc:
        report["findings"].append(exc.issue)
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
        report["findings"].append(DebtError(getattr(exc, "code", "E_FIELD_MISSING"), "closure_debt", str(exc)).issue)
    report["ok"] = not report["findings"] and report["prd_check_exit"] == 0
    return report
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--milestone", choices=("M10A",), required=True)
    parser.add_argument("--now", type=_date, required=True, help="实际收口日 YYYY-MM-DD")
    args = parser.parse_args(argv)
    report = check(args.root, args.milestone, args.now, check_at=ledger_store.utc_now_ms())
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
