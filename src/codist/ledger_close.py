"""Read-only L4 close-stage debt ledger aggregation and deterministic rendering."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date, datetime
from pathlib import Path
from typing import Any

from . import arch_ratchet, debt_due, deferred_resume, drawing_parse, ledger_query
from . import plan_inputs, plan_model, review_debt, review_schema, run_debt, supervisor_queue, teaching
from .canonical import canonical_bytes, content_hash, sha256_hex
from .drawing_schema import drawing_hash
from .ledger_query import ViewInputError

_FATAL_REVIEW_DEBT = frozenset({"E_REVIEW_DEBT_SHAPE", "E_REVIEW_DEBT_UNKNOWN", "E_REVIEW_DEBT_COVERAGE"})
_BLOCKING_DEBT_SEVS = review_debt.BLOCKING_SEVERITIES | review_debt.CLOSURE_DEBT_SEVERITIES
_REG_SPECS = (("prd.registered", "prd", "prd_id"), ("arch.registered", "arch", "arch_id"), ("drawing.validated", "drawing", "drawing_id"))
_DEBT_FILES = (("arch/layers-allowlist.json", "E_ARCH_LAYER_IMPORT_INPUT"), ("arch/clock-allowlist.json", "E_ARCH_CLOCK_READ"),
               ("arch/ratchet.json", "E_ARCH_RATCHET"), ("drawings/RUN-DEBT.json", "E_RUN_DEBT_MALFORMED"))

def _latest(events: list[dict[str, Any]], event_type: str) -> dict[str, Any] | None:
    return next((event for event in reversed(events) if event["type"] == event_type), None)
def _reject_stage(detail: str) -> None:
    raise ViewInputError("E_FIELD_OUT_OF_RANGE", detail)
def _check_file_kind(path: Path, code: str) -> None:
    if os.path.lexists(path) and not path.is_file():
        raise ViewInputError(code, f"{path.name} 存在但不是普通文件")
def _verified_drawing(root: Path, did: Any, rev: Any, expected: Any) -> tuple[dict[str, Any], bytes] | None:
    if not isinstance(did, str) or type(rev) is not int or not isinstance(expected, str):
        return None
    for path in (root / "drawings" / f"{did}.md", root / "drawings" / "archive" / f"{did}.rev{rev}.md"):
        try:
            raw = path.read_bytes()
            block, errors = drawing_parse.parse_document(raw.decode("utf-8"))
            if block and not errors and block.get("drawing_id") == did and block.get("revision") == rev and drawing_hash(block) == expected:
                return block, raw
        except (OSError, UnicodeError, ValueError, TypeError, KeyError):
            continue
    return None
def _block_of(root: Path, reg: Mapping[str, Any]) -> dict[str, Any] | None:
    found = _verified_drawing(root, reg.get("drawing_id"), reg.get("revision"), reg.get("drawing_hash"))
    return found[0] if found else None

def _resolved_task_scopes(verified: list[dict[str, Any]], visible_seqs: set[int]) -> dict[int, tuple[str, int, dict[str, Any]]]:
    """Resolve visible (drawing_id, revision, registration) on the full verified chain."""
    seq_ctx = deferred_resume.DrawingContext()
    vis_ctx = seq_ctx if len(visible_seqs) == len(verified) else deferred_resume.DrawingContext()
    resolved: dict[int, tuple[str, int, dict[str, Any]]] = {}
    for event in verified:
        seq_ctx.record(event)
        if event["seq"] not in visible_seqs:
            continue
        if vis_ctx is not seq_ctx:
            vis_ctx.record(event)
        kind, payload = event["type"], event["payload"]
        if kind not in plan_model.TASK_STATES or (deferred_resume.is_lifecycle(kind, payload) and not deferred_resume.lifecycle_owner(event)):
            continue
        scope = seq_ctx.task_registration(event["object"], payload)
        if scope is not None and (vis_ctx is seq_ctx or scope == vis_ctx.task_registration(event["object"], payload)):
            reg = scope.registration
            resolved[event["seq"]] = (reg["drawing_id"], reg["revision"], reg)
    return resolved

def _load_confirmed_plan(root: Path, confirmed: Mapping[str, Any]) -> dict[str, Any]:
    path = root / "docs" / "plan.milestones.json"
    _check_file_kind(path, "E_TYPE_MISMATCH")
    if not path.is_file():
        _reject_stage("tier 4 requires stage=close (missing docs/plan.milestones.json)")
    try:
        plan = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise ViewInputError("E_TYPE_MISMATCH", f"无法读取 docs/plan.milestones.json：{exc}") from exc
    if (not isinstance(plan, dict) or not isinstance(plan.get("milestones"), list) or not plan["milestones"]
            or not isinstance(plan.get("requirement_milestone"), dict)
            or any(not isinstance(r, Mapping) or not isinstance(r.get("id"), str) or not r["id"].strip() for r in plan["milestones"])):
        raise ViewInputError("E_TYPE_MISMATCH", "docs/plan.milestones.json 缺少合法 milestones/requirement_milestone")
    prd = plan.get("prd") if isinstance(plan.get("prd"), Mapping) else {}
    if (confirmed.get("plan_digest") != content_hash(plan) or prd.get("id") != confirmed.get("prd_id")
            or prd.get("rev") != confirmed.get("prd_rev") or ("arch" in confirmed and plan.get("arch") != confirmed["arch"])):
        _reject_stage("tier 4 requires stage=close (plan.milestones.json diverges from milestones.confirmed)")
    return plan

def _check_queue_exhausted(root: Path, dfacts: supervisor_queue.DrawingFacts, now: datetime) -> None:
    if dfacts.active is not None or dfacts.open_drawings:
        _reject_stage("tier 4 requires stage=close (active or open drawing exists)")
    _check_file_kind(root / supervisor_queue.QUEUE_PATH, supervisor_queue.INVALID)
    try:
        state = supervisor_queue.SupervisorQueue(root, now_fn=lambda: now).read()
    except supervisor_queue.QueueError as exc:
        raise ViewInputError(exc.code, exc.detail) from exc
    known = {item.drawing_id: item for item in dfacts.open_drawings} | dict(dfacts.closed)
    for item in state.pending:
        if (previous := known.get(item.drawing_id)) is None:
            _reject_stage(f"tier 4 requires stage=close (pending drawing {item.drawing_id} in queue)")
        if (item.revision, item.drawing_hash) != (previous.revision, previous.drawing_hash):
            raise ViewInputError(supervisor_queue.INVALID, f"ledger and queue disagree on {item.drawing_id}")

def _derive_close_context(root: Path, events: list[dict[str, Any]], task_scopes: dict[int, tuple[str, int, dict[str, Any]]],
                          *, now: datetime, stage: str | None) -> tuple[str, int | None, frozenset[str]]:
    """Derive close-stage milestone via supervisor queue & exhaustion rules without reading L4 debt files."""
    if stage is not None and stage != "close":
        _reject_stage(f"tier 4 is only allowed in stage=close, got stage={stage!r}")
    for event_type, label in (("prd.registered", "prd"), ("arch.registered", "arch"), ("milestones.confirmed", "milestones")):
        if _latest(events, event_type) is None:
            _reject_stage(f"tier 4 requires stage=close (derived stage={label!r})")
    arch_ev, conf_ev = _latest(events, "arch.registered"), _latest(events, "milestones.confirmed")
    assert arch_ev is not None and conf_ev is not None
    raw_rev = arch_ev["payload"].get("revision")
    arch_rev = raw_rev if type(raw_rev) is int else None
    plan = _load_confirmed_plan(root, conf_ev["payload"])
    closed, dfacts = debt_due.closed_milestones(events), supervisor_queue.drawing_facts(events)
    _check_queue_exhausted(root, dfacts, now)
    regs = {(p["drawing_id"], p["revision"]): p for e in events if e["type"] == "drawing.validated"
            and isinstance((p := e["payload"]).get("drawing_id"), str) and type(p.get("revision")) is int}
    blocks: dict[tuple[str, int, str], dict[str, Any]] = {}

    def block_for(pin: supervisor_queue.DrawingPin) -> dict[str, Any]:
        key = (pin.drawing_id, pin.revision, pin.drawing_hash)
        if key not in blocks:
            reg = regs.get((pin.drawing_id, pin.revision))
            blocks[key] = (_block_of(root, reg) if (reg and reg.get("drawing_hash") == pin.drawing_hash) else None) or {}
        return blocks[key]

    decision = supervisor_queue.exhaustion(plan, events, dfacts.closed, block_for)
    if decision.action != "close" or not decision.milestone:
        _reject_stage("tier 4 requires stage=close (milestone not eligible for close)")
    milestone = decision.milestone
    latest_rev: dict[str, tuple[int, dict[str, Any]]] = {}
    for (did, rev), reg in regs.items():
        if rev >= latest_rev.get(did, (0, {}))[0]:
            latest_rev[did] = (rev, reg)
    for did, (rev, reg) in sorted(latest_rev.items()):
        reg_ms = reg.get("milestone") or ((blk := _block_of(root, reg)) and blk.get("milestone"))
        if (reg_ms is None or reg_ms == milestone) and ((pin := dfacts.closed.get(did)) is None or pin.revision != rev):
            _reject_stage(f"tier 4 requires stage=close ({did} rev{rev} not closed or milestone unknown)")
    states_by_rev: dict[tuple[str, int], dict[str, str]] = {}
    for event in events:
        if (state := plan_model.TASK_STATES.get(event["type"])) and (coord := task_scopes.get(event["seq"])) and isinstance(tid := event["payload"].get("task_id"), str):
            states_by_rev.setdefault((coord[0], coord[1]), {})[tid] = state
    for pin in sorted(dfacts.closed.values(), key=lambda p: (p.drawing_id, p.revision)):
        block, reg = block_for(pin), regs.get((pin.drawing_id, pin.revision))
        if reg is None or not block:
            _reject_stage(f"tier 4 requires stage=close ({pin.drawing_id} rev{pin.revision} unverifiable)")
        ms = block.get("milestone") or reg.get("milestone")
        if ms is not None and ms != milestone:
            continue
        states = states_by_rev.get((pin.drawing_id, pin.revision), {})
        if any(states.get(tid) not in ("accepted", "skipped") for tid in (reg.get("task_ids") or ())):
            _reject_stage(f"tier 4 requires stage=close ({pin.drawing_id} has non-terminal task)")
    return milestone, arch_rev, closed

_P2_CACHE: ContextVar[dict[Path, tuple[Any, bool]] | None] = ContextVar("_p2_cache", default=None)
@contextmanager
def _p2_snapshot_scope() -> Iterator[None]:
    token = _P2_CACHE.set({})
    try:
        yield
    finally:
        _P2_CACHE.reset(token)
def _read_p2_cached(root: Path) -> tuple[Any, bool]:
    cache, key = _P2_CACHE.get(), root.resolve()
    if cache is not None and key in cache:
        return cache[key]
    _check_file_kind(review_debt.p2_path(root), "E_REVIEW_DEBT_SHAPE")
    loaded = review_debt._read_p2(root)
    if cache is not None:
        cache[key] = loaded
    return loaded
def _collect_p2_and_p3(root: Path, *, now_iso: str, today: date) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    document, present = _read_p2_cached(root)
    if not present:
        return [], []
    if problems := review_debt.validate_p2(document):
        raise ViewInputError(problems[0]["code"], problems[0]["message"])
    blocking_items, p3_items = [], []
    for row in document["items"]:
        if review_debt.cleared(row, now=now_iso):
            continue
        base = {k: row[k] for k in ("id", "severity", "status", "owner", "due", "artifact", "summary")}
        if row["severity"] in _BLOCKING_DEBT_SEVS:
            entry = base | {"blocks_closure": True}
            if "waiver" in row:
                entry["waiver"] = dict(row["waiver"])
            blocking_items.append(entry)
        elif row["severity"] == "p3":
            p3_items.append(base | {"overdue": today > date.fromisoformat(row["due"]), "needs_debt_conversion": row["status"] != "debt"})
    blocking_items.sort(key=lambda item: (review_debt.SEVERITIES.index(item["severity"]), item["id"], item["artifact"]))
    return blocking_items, sorted(p3_items, key=lambda item: (item["due"], item["id"], item["artifact"]))

def _arch_due_row(table_key: str, subject: str, row: Mapping[str, Any], shape_code: str, milestone: str,
                  closed: frozenset[str], today: date, arch_rev: int | None, *, path_key: str | None = None) -> dict[str, Any] | None:
    due, err = debt_due.parse_due(row["due"], path=f"{subject}/due", identity=debt_due.entry_identity(table_key, row, path_key=path_key))
    if err is not None:
        raise ViewInputError(err["code"] if err["code"] == "E_DEBT_DUE_BINDS_REV" else shape_code, err["message"])
    assert due is not None
    if due.legacy_rev is not None:
        reasons = ["legacy_rev_overdue"] if (arch_rev is not None and arch_rev > due.legacy_rev) else []
    else:
        reasons = (["anchors_closing_milestone"] if debt_due.anchors_milestone(due, milestone)
                   else ["milestone_closed"] if (due.milestone is not None and due.milestone in closed) else []) + (["deadline_passed"] if (due.deadline is not None and today > due.deadline) else [])
    return {"table": table_key, "subject": subject, "owner": str(row.get("owner") or ""), "due": str(due.raw), "reason": str(row.get("reason") or ""), "reasons": reasons} if reasons else None

def _valid_arch_list_row(table_key: str, row: Any) -> bool:
    if not isinstance(row, dict):
        return False
    if table_key == "layers":
        return set(row) == {"from", "to", "owner", "due", "reason"} and all(isinstance(row[k], str) and row[k].strip() for k in ("from", "to", "owner", "reason"))
    return set(row) == {"path", "line", "owner", "reason", "due"} and type(row["line"]) is int and row["line"] >= 1 and all(isinstance(row[k], str) and row[k].strip() for k in ("path", "owner", "reason"))

def _collect_arch_and_run_debt(root: Path, milestone: str, closed: frozenset[str], *, today: date, arch_rev: int | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    for rel, code in _DEBT_FILES:
        _check_file_kind(root / rel, code)
    tables, arch_items = plan_inputs.load_debt_tables(root), []
    for table_key, rel_path, shape_code in (("layers", "arch/layers-allowlist.json", "E_ARCH_LAYER_IMPORT_INPUT"), ("clock", "arch/clock-allowlist.json", "E_ARCH_CLOCK_READ")):
        if tables[table_key]["error"]:
            raise ViewInputError(shape_code, tables[table_key]["error"])
        seen_edges: set[tuple[str, str]] = set()
        for index, row in enumerate(tables[table_key]["rows"]):
            subject = f"{rel_path}#{index}"
            if not _valid_arch_list_row(table_key, row):
                raise ViewInputError(shape_code, f"{subject} 条目形状不合法")
            if table_key == "layers":
                if (pair := (row["from"], row["to"])) in seen_edges:
                    raise ViewInputError(shape_code, f"{subject} 同一越层边不得重复登记")
                seen_edges.add(pair)
            if entry := _arch_due_row(table_key, subject, row, shape_code, milestone, closed, today, arch_rev):
                arch_items.append(entry)
    if tables["ratchet"]["error"]:
        raise ViewInputError("E_ARCH_RATCHET", tables["ratchet"]["error"])
    for path_key, row in sorted(tables["ratchet"]["rows"].items()):
        subject = f"arch/ratchet.json#{path_key}"
        if not arch_ratchet._valid_row(row) or ("approval" in row and not arch_ratchet._valid_approval(row["approval"])):
            raise ViewInputError("E_ARCH_RATCHET", f"{subject} 棘轮条目形状不合法")
        if "due" in row and (entry := _arch_due_row("ratchet", subject, row, "E_ARCH_RATCHET", milestone, closed, today, arch_rev, path_key=path_key)):
            arch_items.append(entry)
    debt = tables["run_debt"]
    if debt.malformed:
        raise ViewInputError("E_RUN_DEBT_MALFORMED", run_debt.malformed_message(*debt.malformed[0]))
    run_items: list[dict[str, Any]] = []
    if debt.present:
        expired, due_str = run_debt.is_expired(debt, today), (debt.due.isoformat() if debt.due else "")
        run_items = [{"drawing": i.drawing, "rev": i.rev, "task": i.task, "run": i.run, "expected": i.expected, "cmd": i.cmd, "reason": i.reason, "target_milestone": i.target_milestone, "owner": debt.owner, "due": due_str, "expired": expired} for i in debt.items]
        if not debt.items and expired:
            run_items.append({"drawing": "", "rev": 0, "task": "", "run": "", "expected": "", "cmd": "", "reason": "expired empty RUN-DEBT.json", "target_milestone": milestone, "owner": debt.owner, "due": due_str, "expired": True})
    return sorted(arch_items, key=lambda i: (i["table"], i["subject"], i["due"])), sorted(run_items, key=lambda i: (i["drawing"], i["rev"], i["task"], i["run"], i["cmd"]))

def _retro_unconsumed_at_cutoff(root: Path, row: Mapping[str, Any], idx: int, known: Mapping[str, set[tuple[str, int]]], index: Mapping[tuple[str, str, int], dict[str, Any]], cache: dict[str, Any]) -> bool:
    art = row["artifact"]
    kind, aid, rev = art["kind"], art["id"], art["rev"]
    rec_path = root / "reviews" / f"{aid}.rev{rev}.review.json"
    record = review_debt._read_object(rec_path)
    if isinstance(record, dict) and "schema" in record and not isinstance(record["schema"], str):
        raise ViewInputError("E_REVIEW_DEBT_SHAPE", f"{rec_path.name} 的 schema 必须是字符串")
    is_two, payload = isinstance(record, dict) and record.get("schema") == review_schema.SCHEMA, index.get((kind, aid, rev))
    declared = record.get("input", {}).get("artifact") if (is_two and isinstance(record.get("input"), Mapping)) else None
    if is_two and kind == "drawing":
        if review_debt._retro_record_problems(root, row, record, payload, index, binding=review_debt.BINDING_SUPERSEDED) or (row["status"] == "placeholder" and review_debt._placeholder_problems(root, row)):
            return True
        if not any(r > rev for d, r in known["drawing"] if d == aid):
            found = _verified_drawing(root, aid, rev, payload.get("drawing_hash") if isinstance(payload, Mapping) else None)
            if found is None or not isinstance(declared, Mapping) or declared.get("sha256") != sha256_hex(found[1]) or declared.get("bytes_len") != len(found[1]):
                return True
        return False
    if any(f["code"] == review_debt.RETRO_CODE for f in review_debt._retro_debt_findings(root, row, f"/items/{idx}", cache)[0]):
        return True
    if is_two and kind == "milestones":
        try:
            plan_raw = (root / "docs" / "plan.milestones.json").read_bytes()
            plan_ok = isinstance(payload, Mapping) and content_hash(json.loads(plan_raw)) == payload.get("plan_digest")
        except (OSError, ValueError):
            plan_raw, plan_ok = b"", False
        if not plan_ok or not isinstance(declared, Mapping) or declared.get("sha256") != sha256_hex(plan_raw) or declared.get("bytes_len") != len(plan_raw):
            return True
    return False

def _collect_review_debt(root: Path, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    path = root / review_debt.PATH
    _check_file_kind(path, "E_REVIEW_DEBT_SHAPE")
    if not path.is_file():
        return []
    if (document := review_debt.load(root)) is None:
        raise ViewInputError("E_REVIEW_DEBT_SHAPE", f"{review_debt.PATH.as_posix()} 读不出或不是 JSON 对象")
    known: dict[str, set[tuple[str, int]]] = {kind: set() for kind in review_debt.KINDS}
    index: dict[tuple[str, str, int], dict[str, Any]] = {}
    for event in events:
        etype, payload, obj = event["type"], event["payload"], event["object"]
        for want, kind, id_key in _REG_SPECS:
            if etype == want and isinstance(aid := payload.get(id_key), str) and aid and type(rev := payload.get("revision")) is int and rev >= 1:
                known[kind].add((aid, rev))
                index[(kind, aid, rev)] = payload
        if etype == "milestones.confirmed" and obj.get("kind") == "milestone" and isinstance(mid := obj.get("id"), str) and mid and type(mrev := obj.get("rev")) is int and mrev >= 1:
            known["milestones"].add((mid, mrev))
            index[("milestones", mid, mrev)] = payload
    for item in review_debt.validate(root, document, known=known, retro=False):
        if item["code"] in _FATAL_REVIEW_DEBT:
            raise ViewInputError(item["code"], item["message"])
    cache, rows = {"event_index": index}, []
    for idx, row in enumerate(document["items"]):
        if row["status"] in ("placeholder", "unreviewed") or (is_unconsumed := _retro_unconsumed_at_cutoff(root, row, idx, known, index, cache)):
            rows.append({"artifact": dict(row["artifact"]), "status": row["status"], "owner": row["owner"], "due": row["due"],
                         "target_milestone": row["target_milestone"], "reason": row["reason"],
                         "unconsumed": _retro_unconsumed_at_cutoff(root, row, idx, known, index, cache) if row["status"] in ("placeholder", "unreviewed") else is_unconsumed})
    return sorted(rows, key=lambda i: (i["artifact"]["kind"], i["artifact"]["id"], i["artifact"]["rev"], i["status"]))

def _collect_teaching_debt(root: Path, milestone: str, *, now_iso: str) -> list[dict[str, Any]]:
    path = root / "docs" / "teaching" / f"{milestone}.json"
    if teaching._milestone_number(milestone) is None:
        return []
    _check_file_kind(path, teaching.MATERIALS_MISSING)
    if not path.is_file():
        return []
    try:
        materials = teaching.load_materials(root, milestone)
    except teaching.TeachingError as exc:
        raise ViewInputError(exc.code, exc.detail) from exc
    if materials.get("schema") != teaching.SCHEMA or materials.get("milestone") != milestone or not isinstance(debt_rows := materials.get("debt"), list):
        raise ViewInputError("E_REVIEW_DEBT_SHAPE", f"docs/teaching/{milestone}.json 缺少合法 schema/milestone/debt")
    items: list[dict[str, Any]] = []
    for idx, row in enumerate(debt_rows):
        if (not isinstance(row, dict) or not isinstance(item_id := row.get("id"), str) or not item_id.strip()
                or not isinstance(owner := row.get("owner"), str) or not owner.strip()
                or not review_debt.valid_due(due := row.get("due")) or not isinstance(status := row.get("status"), str)
                or status not in review_debt.DEBT_STATUSES):
            raise ViewInputError("E_REVIEW_DEBT_SHAPE", f"/debt/{idx} 缺少合法 id/owner/due/status")
        if status == "waived" and (problem := review_debt._waiver_problem(row.get("waiver"))):
            raise ViewInputError("E_REVIEW_DEBT_SHAPE", f"/debt/{idx}/waiver: {problem}")
        if not review_debt.cleared(row, now=now_iso):
            items.append({"id": item_id, "owner": owner, "due": due, "status": status, "reason": str(row.get("reason") or "")})
    return sorted(items, key=lambda item: (item["id"], item["due"]))

def _collect_unresumed_deferred(root: Path, verified: list[dict[str, Any]], events: list[dict[str, Any]],
                                task_scopes: dict[int, tuple[str, int, dict[str, Any]]], closed: frozenset[str]) -> list[dict[str, Any]]:
    scopes, milestone_cache = deferred_resume.task_scopes(verified, {event["seq"] for event in events}), {}
    def milestone_for(reg: dict[str, Any]) -> str | None:
        if isinstance(reg.get("milestone"), str):
            return reg["milestone"]
        key = (reg["drawing_id"], reg["revision"], reg["drawing_hash"])
        if key not in milestone_cache:
            block = _block_of(root, reg)
            milestone_cache[key] = block.get("milestone") if isinstance(block, dict) else None
        return milestone_cache[key]
    hints = {(h["drawing_id"], h["task_id"], h["revision"], h["skip_seq"]): h for h in deferred_resume.resume_hints(events, scopes, milestone_for)}
    deferred_map: dict[tuple[str, str], dict[str, Any]] = {}
    max_rev: dict[tuple[str, str], int] = {}
    for event in events:
        kind, payload = event["type"], event["payload"]
        if kind not in ("task.skipped", "task.resumed", "task.accepted") or not isinstance(task_id := payload.get("task_id"), str) or (coord := task_scopes.get(event["seq"])) is None:
            continue
        owner, rev, reg = coord
        if rev < max_rev.get((owner, task_id), 0):
            continue
        max_rev[(owner, task_id)] = rev
        if kind == "task.skipped" and payload.get("kind") == "deferred":
            deferred_map[(owner, task_id)] = {"drawing_id": owner, "revision": rev, "milestone": milestone_for(reg), "task_id": task_id,
                                              "skip_seq": event["seq"], "reason": str(payload.get("reason") or ""), "resume_after": payload.get("resume_after")}
        else:
            deferred_map.pop((owner, task_id), None)
    items = [{k: v for k, v in e.items() if v is not None} | ({"ready_to_resume": True, "accepted_seq": h["accepted_seq"]} if (h := hints.get((e["drawing_id"], e["task_id"], e["revision"], e["skip_seq"]))) else {"ready_to_resume": False}) for e in deferred_map.values() if e["milestone"] not in closed]
    return sorted(items, key=lambda i: (i["drawing_id"], i["task_id"], i["skip_seq"]))

def project_l4(root: str | Path, verified: list[dict[str, Any]], events: list[dict[str, Any]], *, now: datetime, stage: str | None = None) -> dict[str, Any]:
    """Derive canonical L4 close-stage debt clearance ledger (read-only, fail-closed)."""
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    base = Path(root)
    task_scopes = _resolved_task_scopes(verified, {event["seq"] for event in events})
    milestone, arch_rev, closed = _derive_close_context(base, events, task_scopes, now=now, stage=stage)
    now_iso, today = now.isoformat(), now.astimezone(supervisor_queue.QUEUE_TZ).date()
    p2_items, p3_items = _collect_p2_and_p3(base, now_iso=now_iso, today=today)
    arch_items, run_items = _collect_arch_and_run_debt(base, milestone, closed, today=today, arch_rev=arch_rev)
    debts = {"p2_review": p2_items, "dated_p3": p3_items, "arch_due": arch_items,
             "review_debt": _collect_review_debt(base, events), "run_debt": run_items,
             "teaching_debt": _collect_teaching_debt(base, milestone, now_iso=now_iso),
             "unresumed_deferred": _collect_unresumed_deferred(base, verified, events, task_scopes, closed)}
    counts = {k: len(v) for k, v in debts.items()} | {"total": sum(len(v) for v in debts.values())}
    return {"tier": 4, "stage": "close", "milestone": milestone, "read_only": True,
            "advisory_only": True, "p2_blocks_closure": bool(p2_items), "debts": debts, "counts": counts}

def build_tier4(root: str | Path, verified: list[dict[str, Any]], events: list[dict[str, Any]], *, now: datetime, stage: str | None = None) -> bytes:
    return CloseDebtLedger(root).build_from_events(verified, events, now=now, stage=stage)

class CloseDebtLedger:
    """Read-only L4 close-stage debt ledger authority (DRW-0026 ledger_close#CloseDebtLedger)."""
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
    def build_from_events(self, verified: list[dict[str, Any]], events: list[dict[str, Any]], *, now: datetime, stage: str | None = None) -> bytes:
        return canonical_bytes(project_l4(self.root, verified, events, now=now, stage=stage))
    def project(self, *, now: datetime, stage: str | None = None) -> dict[str, Any]:
        verified, events = ledger_query.load_verified_events(self.root, now=now)
        return project_l4(self.root, verified, events, now=now, stage=stage)
    def project_bytes(self, *, now: datetime, stage: str | None = None) -> bytes:
        return canonical_bytes(self.project(now=now, stage=stage))
