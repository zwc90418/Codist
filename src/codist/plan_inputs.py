"""从工程目录装载施工进度所需的事实与编辑判断。"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from . import arch_schema, arch_snapshot, clock, drawing_archive, ledger_store, ledger_time_view, projection_lock, projection_publication, run_debt
from .canonical import canonical_bytes, sha256_hex
from .ledger_codes import LedgerError
from .plan_model import fold
from .projection_publication import BootstrapResult, Endpoint

PRD_PATTERN = re.compile(r"```codist-prd\s*\n(.*?)\n```", re.S)
DRAWING_PATTERN = re.compile(r"```codist-drawing\s*\n(.*?)\n```", re.S)
ARCH_DEBT_TABLES = {"layers": ("arch/layers-allowlist.json", list), "clock": ("arch/clock-allowlist.json", list),
                    "ratchet": ("arch/ratchet.json", dict)}


def read_milestone_json(root: str | Path = ".") -> Any:
    return json.loads((Path(root) / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))


def first_claim_prd(root: str | Path = ".") -> dict[str, Any] | None:
    from .prd_parse import parse_document

    directory = Path(root) / "prd"
    for path in sorted(directory.glob("*.md")) if directory.is_dir() else []:
        try:
            block, findings = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        if block is not None and not findings:
            return block
    return None


def _machine_block(path: Path, pattern: re.Pattern[str]) -> dict[str, Any] | None:
    match = pattern.search(path.read_text(encoding="utf-8"))
    if match is None:
        return None
    block = json.loads(match.group(1))
    return block if isinstance(block, dict) else None


def load_prd(root: Path) -> dict[str, Any]:
    for path in sorted((root / "prd").glob("*.md")):
        block = _machine_block(path, PRD_PATTERN)
        if block is not None:
            return block
    raise ValueError("prd/ 下没有带 codist-prd 机器块的文件")


def load_drawings(root: Path) -> list[dict[str, Any]]:
    blocks = []
    for path in sorted((root / "drawings").glob("*.md")):
        block = _machine_block(path, DRAWING_PATTERN)
        if block is not None:
            blocks.append(block)
    return blocks


def load_events(root: Path) -> list[dict[str, Any]]:
    return ledger_store.events(root)


def load_editorial(root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    docs = root / "docs"
    milestones = json.loads((docs / "plan.milestones.json").read_text(encoding="utf-8"))
    gaps_path = docs / "plan.gaps.json"
    gaps = json.loads(gaps_path.read_text(encoding="utf-8")) if gaps_path.exists() else {}
    return milestones, gaps


def derive(root: Path) -> dict[str, Any]:
    prd, drawings = load_prd(root), load_drawings(root)
    return fold(load_events(root), prd, drawings, load_editorial(root))


def _load_json_table(path: Path, expected_type: type) -> dict[str, Any]:
    empty: Any = [] if expected_type is list else {}
    if not path.is_file():
        return {"present": False, "rows": empty, "error": None}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return {"present": True, "rows": empty, "error": f"无法读取 {path.name}：{exc}"}
    if not isinstance(data, expected_type):
        label = "数组" if expected_type is list else "对象"
        return {"present": True, "rows": empty, "error": f"{path.name} 必须是 JSON {label}"}
    return {"present": True, "rows": data, "error": None}


def load_debt_tables(root: str | Path = ".") -> dict[str, Any]:
    return {**{key: _load_json_table(Path(root) / path, shape) for key, (path, shape) in ARCH_DEBT_TABLES.items()},
            "run_debt": run_debt.load(root)}


def load_close_debt_snapshot(root: Path, supplements: Mapping[str, str]) -> dict[str, Any]:
    """读取收口债 JSON 表，保留既有三张 ARCH 例外表与 RUN-DEBT 的读盘口径。"""
    return {**load_debt_tables(root), **{key: _load_json_table(root / path, dict) for key, path in supplements.items()}}


def load_registered_arch(
    root: str | Path = ".",
    *,
    events: Sequence[Mapping[str, Any]] | None = None,
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """从已验证账本的 ``arch.registered`` 取最新已注册 ARCH，并核对快照字节与内容哈希。

    绝不读取工作区未注册草稿 ``arch/ARCH-*.md``，也不接受调用方传入的“事件”绕过
    账本验证；账本不可验、无注册事件、快照缺失或字节/内容哈希不符时返回
    ``(None, findings)``（非空 block findings）。
    """
    base = Path(root)
    if events is not None:
        verified: Sequence[Mapping[str, Any]] = events
    else:
        try:
            verified = ledger_store.Ledger(base).verified_events()
        except (ledger_store.LedgerError, OSError, ValueError) as exc:
            return None, [arch_schema.finding(
                "E_ARCH_SNAPSHOT_MISSING", "/arch", f"账本不可验证，无法确定已注册 ARCH：{exc}"
            )]

    latest: tuple[int, int, dict[str, Any]] | None = None
    for idx, event in enumerate(verified):
        if not isinstance(event, Mapping) or event.get("type") != "arch.registered":
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            continue
        rev = payload.get("revision")
        if type(rev) is not int or rev < 1:
            continue
        seq = event.get("seq")
        order = (rev, seq if type(seq) is int else idx)
        if latest is None or order >= (latest[0], latest[1]):
            latest = (order[0], order[1], dict(payload))

    if latest is None:
        return None, [arch_schema.finding(
            "E_ARCH_SNAPSHOT_MISSING", "/arch",
            "账本没有已注册的 arch.registered 事件；存在 src/codist 时不得跳过 ARCH 完备性核验",
        )]

    payload = latest[2]
    arch_id, revision = payload.get("arch_id"), payload.get("revision")
    snapshot = payload.get("snapshot")
    if not isinstance(arch_id, str) or not isinstance(snapshot, dict):
        return None, [arch_schema.finding(
            "E_ARCH_SNAPSHOT_MISSING", "/arch",
            f"最新已注册 ARCH（{arch_id} rev{revision}）缺少可核验快照字段",
        )]
    expected_rel = arch_snapshot.snapshot_rel(arch_id, revision)
    if snapshot.get("path") != expected_rel:
        return None, [arch_schema.finding(
            "E_ARCH_SNAPSHOT_HASH", "/arch",
            f"最新已注册 ARCH 快照路径必须是 {expected_rel}，实际 {snapshot.get('path')!r}",
        )]
    block, findings = arch_snapshot._verified_block(base, payload)
    if block is None or findings:
        return None, findings or [arch_schema.finding(
            "E_ARCH_SNAPSHOT_HASH", "/arch",
            f"已注册 ARCH 快照不可核验（{arch_id} rev{revision}）",
        )]
    return block, []


def load_arch(root: str | Path = ".") -> dict[str, Any] | None:
    """读取账本最新已注册且快照校验通过的 ``codist/arch@4`` 机器块；不可核返回 ``None``。"""
    block, findings = load_registered_arch(root)
    if block is None or findings or block.get("schema") != arch_schema.SCHEMA:
        return None
    return block


def plan_snapshot_path(root: str | Path, revision: int) -> Path:
    return Path(root) / "docs" / f"plan.milestones.rev{revision}.json"


def plan_bytes(plan: Mapping[str, Any]) -> bytes:
    return (json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def write_plan_snapshot(root: str | Path, revision: int, plan: Mapping[str, Any]) -> tuple[Path, str, bool]:
    """Write pre-event immutable docs/plan.milestones.rev<n>.json under docs/.lock."""
    base = Path(root)
    path = plan_snapshot_path(base, revision)
    data = plan_bytes(plan)
    written, created = drawing_archive.write_immutable_bytes(
        path, data, lock_path=base / "docs" / ".lock", conflict_code="E_REVISION_REWRITTEN",
    )
    return written, sha256_hex(data), created


def verify_plan_snapshot(
    root: str | Path, revision: int, expected_payload: Mapping[str, Any], *, sha_out: dict[str, str] | None = None,
) -> tuple[dict[str, Any] | None, str]:
    """Verify immutable docs/plan.milestones.rev<n>.json against event digest/pins/counts."""
    path = plan_snapshot_path(root, revision)
    try:
        info = path.lstat()
    except OSError:
        return None, f"里程碑快照缺失：{path.name}"
    if info.st_size > drawing_archive.MAX_SNAPSHOT_BYTES or not path.is_file() or path.is_symlink():
        return None, f"里程碑快照无效：{path.name}"
    try:
        raw = path.read_bytes()
        doc = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return None, f"里程碑快照损坏（{path.name}）：{exc}"
    if not isinstance(doc, dict):
        return None, f"里程碑快照必须是 JSON 对象：{path.name}"
    expected_digest = expected_payload.get("plan_digest")
    if isinstance(expected_digest, str) and sha256_hex(canonical_bytes(doc)) != expected_digest:
        return None, f"里程碑快照摘要与已确认事件不符：{path.name}"
    prd_pin = doc.get("prd") if isinstance(doc.get("prd"), dict) else {}
    if prd_pin.get("id") != expected_payload.get("prd_id") or prd_pin.get("rev") != expected_payload.get("prd_rev"):
        return None, f"里程碑快照 PRD pin 与事件不符：{path.name}"
    if isinstance(expected_payload.get("arch"), dict) and doc.get("arch") != expected_payload.get("arch"):
        return None, f"里程碑快照 ARCH pin 与事件不符：{path.name}"
    ms_list = doc.get("milestones")
    req_map = doc.get("requirement_milestone")
    if (
        not isinstance(ms_list, list)
        or not isinstance(req_map, dict)
        or len(ms_list) != expected_payload.get("milestone_count")
        or len(req_map) != expected_payload.get("requirement_count")
    ):
        return None, f"里程碑快照计数与事件不符：{path.name}"
    if sha_out is not None:
        sha_out["sha256"] = sha256_hex(raw)
    return doc, ""


def _plan_matches_event(doc: Mapping[str, Any], payload: Mapping[str, Any], cur_dig: str) -> bool:
    if payload.get("plan_digest") != cur_dig:
        return False
    prd_pin = doc.get("prd") if isinstance(doc.get("prd"), dict) else {}
    if prd_pin.get("id") != payload.get("prd_id") or prd_pin.get("rev") != payload.get("prd_rev"):
        return False
    if isinstance(payload.get("arch"), dict) and doc.get("arch") != payload.get("arch"):
        return False
    ms_list, req_map = doc.get("milestones"), doc.get("requirement_milestone")
    return isinstance(ms_list, list) and isinstance(req_map, dict) and len(ms_list) == payload.get("milestone_count") and len(req_map) == payload.get("requirement_count")


def _bootstrap_plan_endpoint(base: Path, physical: Sequence[Mapping[str, Any]]) -> BootstrapResult:
    proj_path = base / "docs" / "plan.milestones.json"
    if not os.path.lexists(proj_path):
        return BootstrapResult("missing")
    try:
        projection_publication.reject_unsafe_file(proj_path)
        cur = json.loads(proj_path.read_bytes().decode("utf-8"))
    except (LedgerError, OSError, UnicodeDecodeError, ValueError) as exc:
        return BootstrapResult("corrupt", detail=f"docs/plan.milestones.json 损坏，无法首次迁移引导：{exc}")
    if not isinstance(cur, dict):
        return BootstrapResult("corrupt", detail="docs/plan.milestones.json 不是 JSON 对象，无法首次迁移引导")
    cur_dig = sha256_hex(canonical_bytes(cur))
    matches = [
        ev for ev in physical
        if isinstance(ev, Mapping) and ev.get("type") == "milestones.confirmed"
        and isinstance(ev.get("payload"), Mapping) and _plan_matches_event(cur, ev["payload"], cur_dig)
    ]
    if not matches:
        return BootstrapResult("orphan_or_conflict", detail="docs/plan.milestones.json 无法对应任何已验证 milestones.confirmed 事件")
    if len(matches) > 1:
        return BootstrapResult("ambiguous", detail="docs/plan.milestones.json 匹配多个 milestones.confirmed 事件（如 A→B→A），无法唯一引导已发布终点")
    ev = matches[0]
    return BootstrapResult("unique", Endpoint(ev["seq"], ev["hash"]))


def _plan_targets_for_prefix(
    base: Path, selected: Sequence[Mapping[str, Any]], *, target_rev: int | None = None,
) -> tuple[dict[str, Any], list[tuple[str, bytes]], list[tuple[str, str]]]:
    latest, latest_rev, target_found = None, 0, target_rev is None
    for ev in selected:
        if not isinstance(ev, Mapping) or ev.get("type") != "milestones.confirmed":
            continue
        obj = ev.get("object") if isinstance(ev.get("object"), Mapping) else {}
        rev = obj.get("rev")
        if type(rev) is int:
            if target_rev is not None and rev == target_rev:
                target_found = True
            if rev >= latest_rev:
                latest_rev, latest = rev, ev
    if latest is None or not target_found or not isinstance(payload := latest.get("payload"), Mapping):
        raise LedgerError("可见账本缺少对应版本的 milestones.confirmed 事件或 payload", code="E_HEAD_MISMATCH")
    snap_sha_box: dict[str, str] = {}
    doc, err = verify_plan_snapshot(base, latest_rev, payload, sha_out=snap_sha_box)
    if doc is None or err:
        raise LedgerError(err or "里程碑快照不可核验", code="E_HEAD_MISMATCH")
    snap_sha = snap_sha_box["sha256"]
    return doc, [("docs/plan.milestones.json", plan_bytes(doc))], [(f"docs/plan.milestones.rev{latest_rev}.json", snap_sha)]


def publish_plan_from_events(
    root: str | Path,
    visible_events: Sequence[Mapping[str, Any]],
    *,
    target_rev: int | None = None,
    min_cutoff: datetime | None = None,
    read_clock: Callable[[], datetime] | None = None,
    read_verified_ledger: Callable[[Path], list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    """Phase C deterministic publish of docs/plan.milestones.json via persistent publication record."""
    base = Path(root)
    reader = read_verified_ledger or (lambda b: ledger_store._LedgerHead.verified_events(ledger_store.Ledger(b)))
    with projection_lock.sidecar_lock(base / "docs" / ".lock"):
        plan = projection_publication.prepare_plan(
            base, "plan", visible_events, min_cutoff=min_cutoff, read_clock=read_clock,
            read_verified_ledger=reader, bootstrap_fn=_bootstrap_plan_endpoint,
        )
        doc, targets, snapshots = _plan_targets_for_prefix(base, plan.selected, target_rev=target_rev)
        projection_publication.commit_publication(
            base, plan, targets, snapshots,
            verify_existing_targets=lambda rec: {rel: sha256_hex(raw) for rel, raw in _plan_targets_for_prefix(base, plan.physical[:rec["endpoint"]["seq"]])[1]},
        )
        return doc


def backfill_confirmed_snapshot(
    root: str | Path,
    *,
    event_seq: int,
    revision: int,
    visible_events: Sequence[Mapping[str, Any]] | None = None,
    now: datetime | None = None,
) -> tuple[Path, str, bool]:
    """Strictly backfill immutable docs/plan.milestones.rev<n>.json from a verified visible event + current projection."""
    if type(event_seq) is not int or event_seq < 1 or type(revision) is not int or revision < 1:
        raise LedgerError("补档参数 event_seq 与 revision 必须是正整数", code="E_HEAD_MISMATCH")
    base = Path(root).resolve()
    physical = ledger_store._LedgerHead.verified_events(ledger_store.Ledger(base))
    visible = ledger_time_view.visible_prefix(physical, now or clock.utc_now())
    target_ev: Mapping[str, Any] | None = None
    latest_rev = 0
    seen_digests: set[str] = set()
    expected_obj = {"kind": "milestone", "id": "PLAN", "rev": revision}
    for ev in visible:
        if not isinstance(ev, Mapping):
            continue
        if ev.get("seq") == event_seq:
            target_ev = ev
        if ev.get("type") == "milestones.confirmed":
            obj = ev.get("object") if isinstance(ev.get("object"), Mapping) else {}
            rev = obj.get("rev")
            if type(rev) is int:
                latest_rev = max(latest_rev, rev)
                if rev == revision and isinstance(ev.get("payload"), Mapping) and isinstance(ev["payload"].get("plan_digest"), str):
                    seen_digests.add(ev["payload"]["plan_digest"])
    if target_ev is None or target_ev.get("type") != "milestones.confirmed" or target_ev.get("object") != expected_obj:
        raise LedgerError(f"可见账本中 seq={event_seq} 不是 PLAN rev{revision} 的 milestones.confirmed", code="E_HEAD_MISMATCH")
    if visible_events is not None:
        caller_ev = next((ev for ev in visible_events if isinstance(ev, Mapping) and ev.get("seq") == event_seq), None)
        if caller_ev is None or caller_ev.get("hash") != target_ev.get("hash") or canonical_bytes(dict(caller_ev)) != canonical_bytes(dict(target_ev)):
            raise LedgerError("传入的 visible_events 目标事件与已验证当前可见账本不符", code="E_HEAD_MISMATCH")
    if revision != latest_rev or len(seen_digests) != 1:
        raise LedgerError(f"仅允许补档最新可见确认版本 PLAN rev{latest_rev}（拒绝猜造历史 rev{revision}）", code="E_HEAD_MISMATCH")
    payload = target_ev.get("payload")
    if not isinstance(payload, Mapping):
        raise LedgerError("目标 milestones.confirmed 事件缺少 payload", code="E_HEAD_MISMATCH")
    expected_digest = payload.get("plan_digest")
    if not isinstance(expected_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_digest):
        raise LedgerError("目标 milestones.confirmed 缺少合法 plan_digest", code="E_HEAD_MISMATCH")
    proj_path = base / "docs" / "plan.milestones.json"
    try:
        info = proj_path.lstat()
        if info.st_size > drawing_archive.MAX_SNAPSHOT_BYTES or not proj_path.is_file() or proj_path.is_symlink():
            raise LedgerError("当前 docs/plan.milestones.json 不可作为补档输入", code="E_HEAD_MISMATCH")
        doc = json.loads(proj_path.read_bytes().decode("utf-8"))
    except LedgerError:
        raise
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise LedgerError(f"读取 docs/plan.milestones.json 失败：{exc}", code="E_HEAD_MISMATCH") from exc
    if not isinstance(doc, dict) or sha256_hex(canonical_bytes(doc)) != expected_digest:
        raise LedgerError("当前 docs/plan.milestones.json 规范摘要与目标事件 plan_digest 不符", code="E_HEAD_MISMATCH")
    prd_pin = doc.get("prd") if isinstance(doc.get("prd"), dict) else {}
    if prd_pin.get("id") != payload.get("prd_id") or prd_pin.get("rev") != payload.get("prd_rev"):
        raise LedgerError("当前 plan 投影 PRD pin 与目标事件不符", code="E_HEAD_MISMATCH")
    if "arch" in payload and doc.get("arch") != payload.get("arch"):
        raise LedgerError("当前 plan 投影 ARCH pin 与目标事件不符", code="E_HEAD_MISMATCH")
    ms_list, req_map = doc.get("milestones"), doc.get("requirement_milestone")
    if not isinstance(ms_list, list) or not isinstance(req_map, dict) or len(ms_list) != payload.get("milestone_count") or len(req_map) != payload.get("requirement_count"):
        raise LedgerError("当前 plan 投影里程碑/需求计数与目标事件不符", code="E_HEAD_MISMATCH")
    if isinstance(sh := payload.get("scale_hint"), Mapping):
        doc_sh = doc.get("scale_hint")
        if not isinstance(doc_sh, Mapping) or doc_sh.get("mode") != sh.get("mode") or doc_sh.get("derived_count") != sh.get("derived_count"):
            raise LedgerError("当前 plan 投影 scale_hint 与目标事件不符", code="E_HEAD_MISMATCH")
    snap_path, snap_sha, created = write_plan_snapshot(base, revision, doc)
    verified_doc, err = verify_plan_snapshot(base, revision, payload)
    if verified_doc is None or err:
        raise LedgerError(err or "补档快照复核失败", code="E_HEAD_MISMATCH")
    return snap_path, snap_sha, created
