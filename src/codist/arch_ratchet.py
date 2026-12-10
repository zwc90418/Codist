"""规模债棘轮（REQ-88）。"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from . import arch_snapshot, clock, ratchet_inputs, ledger_time_view
from .arch_headroom import ARCH_ID as ARCH_ID, allocation_valid as allocation_valid, pick_allocation
from .arch_headroom import valid_baseline_row as _valid_row
from .arch_review import LINE_LIMIT, check_ratchet
from .arch_schema import content_digest, finding, parse as parse_arch
from .canonical import canonical_bytes
from .grant import GRANT_REVOKED
from .ledger_core import GRANT_RECORDED, allowed_roles
from .ledger_store import Ledger, LedgerError

BOOTSTRAP_REV = 23
WORKING_BASELINE = "arch/ratchet.json"
BASELINE_PATH = rf"arch/ratchet-baselines/{ARCH_ID}\.rev[1-9][0-9]*\.json"
MARKER = re.compile(rf"<!-- codist-ratchet-baseline@1 path=({BASELINE_PATH}) sha256=([0-9a-f]{{64}}) -->")
MARKER_START = re.compile(r"<!--\s*codist-ratchet-baseline\b")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")


class RatchetError(ValueError):
    def __init__(self, path: str, message: str, code: str = "E_ARCH_RATCHET"):
        super().__init__(message)
        self.findings = [finding(code, path, message)]


def parse_marker(text: str) -> dict[str, str] | None:
    marker = None
    fence = ""
    for line in text.splitlines():
        if MARKER_START.search(line):
            match = MARKER.fullmatch(line)
            if fence or marker is not None or match is None:
                raise RatchetError("/ratchet/marker", "基线标记必须是散文区唯一的规范单行标记")
            marker = {"path": match[1], "sha256": match[2]}
        if match := FENCE.fullmatch(line):
            delimiters, suffix = match.groups()
            if not fence:
                fence = delimiters
            elif delimiters.startswith(fence) and not suffix.strip():
                fence = ""
    return marker


def _registered(events: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    registered = {}
    for event in events:
        if event["type"] != "arch.registered" or event["payload"]["arch_id"] != ARCH_ID:
            continue
        revision = event["payload"]["revision"]
        previous = registered.get(revision)
        if previous and previous["payload"] != event["payload"]:
            raise RatchetError("/revision", f"rev{revision} 有互相冲突的注册事件", "E_ARCH_REVISION_REWRITTEN")
        registered[revision] = event
    return registered


def _registered_marker(root: Path, event: dict[str, Any]) -> dict[str, str] | None:
    payload = event["payload"]
    revision = payload["revision"]
    snapshot = payload.get("snapshot")
    if snapshot is None and revision < BOOTSTRAP_REV:
        return None
    path = arch_snapshot.snapshot_rel(ARCH_ID, revision)
    if not snapshot or snapshot["path"] != path:
        raise RatchetError("/snapshot/path", f"已注册 rev{revision} 缺少规范 ARCH 快照", "E_ARCH_SNAPSHOT_MISSING")
    try:
        text = ratchet_inputs.read_text(ratchet_inputs.checked_path(root, path))
    except (OSError, ValueError) as exc:
        raise RatchetError("/snapshot/path", f"无法读取已注册快照 {path}：{exc}", "E_ARCH_SNAPSHOT_MISSING") from exc
    if ratchet_inputs.hash_bytes(text.encode("utf-8")) != snapshot["sha256"]:
        raise RatchetError("/snapshot/sha256", f"已注册快照 {path} 的 sha256 不符", "E_ARCH_SNAPSHOT_HASH")
    block, problems = parse_arch(text)
    if (block is None or problems or block.get("arch_id") != ARCH_ID or block.get("revision") != revision
            or content_digest(block) != payload["arch_hash"]):
        raise RatchetError("/snapshot/hash", f"已注册快照 {path} 的机器块与事件不符", "E_ARCH_SNAPSHOT_HASH")
    marker = parse_marker(text)
    if marker is None and revision >= BOOTSTRAP_REV:
        raise RatchetError("/ratchet/marker", f"已注册 rev{revision} 缺少基线标记")
    return marker


def load_registered_anchor(root: Path, events: list[dict[str, Any]]) -> tuple[int, str, str] | None:
    return _latest_anchor(root, _registered(events))


def _latest_anchor(root: Path | None, registered: dict[int, dict[str, Any]], *, read_marker=None) -> tuple[int, str, str] | None:
    if registered:
        revision = max(registered)
        marker = (read_marker or (lambda ev: _registered_marker(root, ev)))(registered[revision])
        if marker is not None:
            return revision, marker["path"], marker["sha256"]
    return None


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"基线 JSON 重复键 {key!r}")
        result[key] = value
    return result


def _fixed_baseline(root: Path, marker: dict[str, str]) -> dict[str, Any]:
    path = marker["path"]
    try:
        raw = ratchet_inputs.read_baseline_bytes(ratchet_inputs.checked_path(root, path))
        if ratchet_inputs.hash_bytes(raw) != marker["sha256"]:
            raise ValueError("sha256 与标记不符")
        baseline = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
        if not isinstance(baseline, dict):
            raise ValueError("基线必须按 path 索引")
        for source, row in baseline.items():
            if (not re.fullmatch(r"src/codist/[A-Za-z0-9_]+\.py", source) or not _valid_row(row)
                    or ("approval" in row and not _valid_approval(row["approval"]))):
                raise ValueError(f"基线条目 {source!r} 不合法")
        return baseline
    except (OSError, ValueError) as exc:
        raise RatchetError("/ratchet/baseline", f"无法核验固定基线 {path}：{exc}") from exc


def _allowance(row: dict[str, Any] | None) -> int | None:
    return None if row is None else max(row["lines"], row.get("approval", {}).get("lines", 0))


def _changes(parent: dict[str, Any], child: dict[str, Any]) -> list[dict[str, Any]]:
    changes = []
    for path in sorted(parent.keys() | child.keys()):
        before, after = _allowance(parent.get(path)), _allowance(child.get(path))
        if before != after:
            changes.append({"path": path, "from": before, "to": after})
    return changes


def _reason(marker: dict[str, str], parent_sha: str | None, changes: list[dict[str, Any]]) -> str:
    return canonical_bytes({"kind": "ratchet_baseline", "format": 1, **marker,
                            "parent_sha256": parent_sha, "changes": changes}).decode("utf-8")


def _revokes_registration_grant(revoke: dict[str, Any], grant_seq: int) -> bool:
    if (revoke["type"] != GRANT_REVOKED or revoke["seq"] <= grant_seq
            or revoke["actor"]["role"] not in allowed_roles(GRANT_REVOKED)):
        return False
    payload = revoke["payload"]
    target = payload["grant_id"]
    if target.isascii() and target.isdecimal():
        return target == str(grant_seq)
    reference = f"{GRANT_RECORDED}#{grant_seq}"
    return reference in (target, payload["capability_ref"]) or revoke["cause_seq"] == grant_seq


def _authorize(events: list[dict[str, Any]], revision: int, marker: dict[str, str],
               parent_event: dict[str, Any] | None, parent_sha: str | None,
               parent: dict[str, Any], child: dict[str, Any], now: datetime) -> None:
    changes = _changes(parent, child) if parent_sha is not None else []
    reason = _reason(marker, parent_sha, changes)
    identity = {"kind": "arch", "id": ARCH_ID, "revision": revision}
    for event in events:
        if (event["type"] == GRANT_RECORDED and event["payload"]["object"] == identity
                and event["seq"] > (parent_event["seq"] if parent_event else 0)
                and event["payload"]["reason"] == reason
                and event["actor"]["role"] in allowed_roles(GRANT_RECORDED)
                and event["object"] == {"kind": "arch", "id": ARCH_ID, "rev": revision}
                and ledger_time_view.is_unexpired(event["payload"]["expires_at"], at=now)
                and not any(_revokes_registration_grant(revoke, event["seq"]) for revoke in events)):
            return
    raise RatchetError("/ratchet/grant", f"rev{revision} 缺少绑定父锚、目标基线和额度变化的有效授权",
                       "E_ARCH_RATCHET_GROWTH")


def _select_baseline(
    root: Path | None, revision: int, text: str | None, events: list[dict[str, Any]],
    arch_id: str, now: datetime, rollback: bool, *,
    marker_val: dict[str, str] | None = None, text_sha: str | None = None,
    read_marker=None, read_baseline=None,
) -> tuple[dict[str, Any], dict[str, str] | None]:
    get_marker = read_marker or (lambda ev: _registered_marker(root, ev))
    get_baseline = read_baseline or (lambda m: _fixed_baseline(root, m))
    registered = _registered(events)
    latest = max(registered, default=0)
    anchor = _latest_anchor(root, registered, read_marker=get_marker) if max(latest, revision) >= BOOTSTRAP_REV else None
    parent_marker = {"path": anchor[1], "sha256": anchor[2]} if anchor else None
    parent = get_baseline(parent_marker) if parent_marker else {}

    if text is None and text_sha is None:
        return parent, parent_marker
    marker = parse_marker(text) if text is not None else marker_val
    body_sha = ratchet_inputs.hash_bytes(text.encode("utf-8")) if text is not None else text_sha
    if arch_id != ARCH_ID:
        if marker is not None:
            raise RatchetError("/ratchet/marker", f"基线标记只允许出现在 {ARCH_ID}")
        return parent, parent_marker
    if marker is not None and revision < BOOTSTRAP_REV:
        raise RatchetError("/ratchet/marker", f"基线标记从 rev{BOOTSTRAP_REV} 起生效")
    existing = registered.get(revision)
    if existing and (revision >= BOOTSTRAP_REV or isinstance(existing["payload"].get("snapshot"), dict)):
        snapshot = existing["payload"].get("snapshot")
        if snapshot is None:
            raise RatchetError("/revision", f"已注册 rev{revision} 的完整快照不能改写", "E_ARCH_REVISION_REWRITTEN")
        if snapshot["sha256"] != body_sha:
            if text is None or root is None:
                raise RatchetError("/revision", f"已注册 rev{revision} 的完整快照不能改写", "E_ARCH_REVISION_REWRITTEN")
            hist_m = get_marker(existing)
            snap_text = ratchet_inputs.read_text(ratchet_inputs.checked_path(root, snapshot["path"]))
            if not arch_snapshot.only_confirmation_differs(snap_text, text) or marker != hist_m:
                raise RatchetError("/revision", f"已注册 rev{revision} 的完整快照不能改写", "E_ARCH_REVISION_REWRITTEN")
        if revision >= BOOTSTRAP_REV and (not anchor or revision != anchor[0]):
            if (historical := get_marker(existing)) is not None:
                get_baseline(historical)
        return parent, parent_marker
    if marker is None:
        if (anchor is not None and not existing) or revision >= BOOTSTRAP_REV:
            raise RatchetError("/ratchet/marker", f"rev{revision} 缺少基线标记")
        return parent, parent_marker
    parent_event = registered.get(latest)
    if parent_event and revision <= parent_event["payload"]["revision"]:
        raise RatchetError("/revision", "基线标记必须随 ARCH 版本向前注册", "E_ARCH_REVISION_REWRITTEN")
    if marker == parent_marker:
        return parent, parent_marker
    expected_path = f"arch/ratchet-baselines/{ARCH_ID}.rev{revision}.json"
    historical = marker["path"] != expected_path and rollback and any(
        marker["path"] == f"arch/ratchet-baselines/{ARCH_ID}.rev{older}.json"
        and get_marker(event) == marker for older, event in registered.items()
    )
    if marker["path"] != expected_path and not historical:
        raise RatchetError("/ratchet/marker/path", f"rev{revision} 基线必须使用 {expected_path}")
    child = get_baseline(marker)
    _authorize(events, revision, marker, parent_event, parent_marker["sha256"] if parent_marker else None,
               parent, child, now)
    return child, marker


def check(entries: list[dict[str, Any]], measured: dict[str, int], current_rev: int, *,
          events: list[dict[str, Any]] | None = None, now: datetime | None = None,
          limit: int = LINE_LIMIT) -> list[dict[str, str]]:
    anchored = {row["path"]: row.get("lines") for row in entries if isinstance(row, dict)
                and isinstance(row.get("path"), str)}
    new_code = "E_ARCH_RATCHET_NEW" if current_rev < BOOTSTRAP_REV else "E_ARCH_RATCHET_GROWTH"
    findings = check_ratchet(entries, measured, current_rev) + [
        finding(new_code, f"/ratchet/{path}", f"{path} 超过 {LINE_LIMIT} 行且不在基线")
        for path, lines in sorted(measured.items()) if lines > LINE_LIMIT and path not in anchored
    ]
    if not events:
        return findings
    instant = now or clock.utc_now()
    remaining = []
    for item in findings:
        if item["code"] in {"E_ARCH_RATCHET_GROWTH", "E_ARCH_RATCHET_NEW"}:
            path = item["path"].removeprefix("/ratchet/")
            over_limit: list[str] = []
            anchor = anchored.get(path, LINE_LIMIT)
            allocation = (pick_allocation(events, path, instant, limit=limit, measured=measured[path],
                                          anchor=anchor, over_limit=over_limit) if type(anchor) is int else None)
            if allocation is not None and anchor < measured[path] <= allocation["to"]:
                continue
            if over_limit:
                item = finding("E_ARCH_RATCHET_GROWTH", item["path"], f"{item['message']}；分配超额：{over_limit[0]}")
        remaining.append(item)
    return remaining


def _valid_approval(approval: Any) -> bool:
    return (isinstance(approval, dict) and set(approval) == {"by", "at", "capability_ref", "lines"}
            and all(isinstance(approval[key], str) and approval[key].strip()
                    for key in ("by", "at", "capability_ref"))
            and type(approval["lines"]) is int and approval["lines"] > LINE_LIMIT)


def _evaluate_baseline(
    baseline: Any, measured: dict[str, int], current_rev: int,
    events: list[dict[str, Any]], now: datetime, limit: int,
) -> list[dict[str, str]]:
    if not isinstance(baseline, dict):
        return [finding("E_ARCH_RATCHET", "/ratchet", "基线必须按 path 索引")]
    entries, findings = [], []
    for path, row in sorted(baseline.items()):
        if not _valid_row(row):
            findings.append(finding("E_ARCH_RATCHET", f"/ratchet/{path}", "基线需要 owner 与超限行数"))
        elif measured.get(path, 0) > LINE_LIMIT:
            entry = {"path": path, **row}
            if "approval" in entry and not _valid_approval(entry["approval"]):
                entry.pop("approval")
                if measured[path] <= row["lines"]:
                    findings.append(finding("E_ARCH_RATCHET", f"/ratchet/{path}/approval", "增长审批不完整"))
            entries.append(entry)
    return findings + check(entries, measured, current_rev, events=events, now=now, limit=limit)


def _measure_sources(root: Path) -> dict[str, int]:
    return {p.relative_to(root).as_posix(): len(ratchet_inputs.read_text(p).splitlines()) for p in ratchet_inputs.source_paths(root)}

def _working_sha(root: Path) -> str | None:
    try:
        return ratchet_inputs.hash_bytes(ratchet_inputs.read_baseline_bytes(root / WORKING_BASELINE))
    except FileNotFoundError:
        return None


def check_repository(root: Path, current_rev: int, *, text: str | None = None,
                     events: list[dict[str, Any]] | None = None, arch_id: str = ARCH_ID,
                     rollback: bool = False, now: datetime | None = None,
                     limit: int = LINE_LIMIT) -> list[dict[str, str]]:
    try:
        events = Ledger(root).verified_events() if events is None else events
        instant = now or clock.utc_now()
        baseline, marker = _select_baseline(root, current_rev, text, events, arch_id, instant, rollback)
        if marker is not None and _working_sha(root) != marker["sha256"]:
            raise RatchetError("/ratchet/baseline", f"{WORKING_BASELINE} 与已核验的基线 sha256 不符")
        measured = _measure_sources(root)
    except RatchetError as exc:
        return exc.findings
    except (OSError, ValueError, LedgerError) as exc:
        return [finding("E_ARCH_RATCHET", "/ratchet", f"无法读取基线或源码：{exc}")]
    return _evaluate_baseline(baseline, measured, current_rev, events, instant, limit)


def prepare_registration(root: Path, block: dict[str, Any], text: str, preflight_events: list[dict[str, Any]]) -> dict[str, Any]:
    """Phase A unlocked prep: measure source tree and preload fixed baselines/snapshot markers."""
    state: dict[str, Any] = {
        "revision": block["revision"], "arch_id": block["arch_id"], "rollback": "rollback_of" in block,
        "text_sha": ratchet_inputs.hash_bytes(text.encode("utf-8")), "marker": None, "work_sha": None,
        "measured": {}, "fixed": {}, "snap_markers": {}, "prep_findings": [],
    }
    try:
        state["marker"], state["work_sha"], state["measured"] = parse_marker(text), _working_sha(root), _measure_sources(root)
        for rev, ev in _registered(preflight_events).items():
            snap, m = ev["payload"].get("snapshot"), _registered_marker(root, ev)
            if isinstance(snap, dict):
                state["snap_markers"][(rev, snap["sha256"], ev["payload"]["arch_hash"])] = m
                if (rev == block["revision"] and state["text_sha"] != snap["sha256"]
                        and state["marker"] == m and arch_snapshot.only_confirmation_differs(ratchet_inputs.read_text(ratchet_inputs.checked_path(root, snap["path"])), text)):
                    state["text_sha"] = snap["sha256"]
            if m is not None:
                state["fixed"][(m["path"], m["sha256"])] = _fixed_baseline(root, m)
        if (mk := state["marker"]) is not None and (mk["path"], mk["sha256"]) not in state["fixed"]:
            state["fixed"][(mk["path"], mk["sha256"])] = _fixed_baseline(root, mk)
    except RatchetError as exc:
        state["prep_findings"] = exc.findings
    except (OSError, ValueError, LedgerError) as exc:
        state["prep_findings"] = [finding("E_ARCH_RATCHET", "/ratchet", f"无法读取基线或源码：{exc}")]
    return state

def verify_prepared_registration(prepared: dict[str, Any], events: list[dict[str, Any]], *, now: datetime, limit: int = LINE_LIMIT) -> list[dict[str, str]]:
    """Phase B locked pure re-verification against WriteView.visible (zero disk IO)."""
    if prepared["prep_findings"]:
        return list(prepared["prep_findings"])
    def read_marker(ev: dict[str, Any]) -> dict[str, str] | None:
        snap = ev["payload"].get("snapshot")
        if snap is None and ev["payload"]["revision"] < BOOTSTRAP_REV:
            return None
        key = (ev["payload"]["revision"], snap["sha256"], ev["payload"]["arch_hash"]) if isinstance(snap, dict) else None
        if key not in prepared["snap_markers"]:
            raise RatchetError("/ratchet/baseline", "锁内锚点快照未预载", "E_HEAD_MISMATCH")
        return prepared["snap_markers"][key]
    def read_baseline(m: dict[str, str]) -> dict[str, Any]:
        if (item := prepared["fixed"].get((m["path"], m["sha256"]))) is None:
            raise RatchetError("/ratchet/baseline", "目标基线未预载", "E_HEAD_MISMATCH")
        return item
    try:
        baseline, chosen = _select_baseline(None, prepared["revision"], None, events, prepared["arch_id"], now, prepared["rollback"], marker_val=prepared["marker"], text_sha=prepared["text_sha"], read_marker=read_marker, read_baseline=read_baseline)
        if chosen is not None and prepared["work_sha"] != chosen["sha256"]:
            raise RatchetError("/ratchet/baseline", f"{WORKING_BASELINE} 与已核验的基线 sha256 不符")
    except RatchetError as exc:
        return exc.findings
    return _evaluate_baseline(baseline, prepared["measured"], prepared["revision"], events, now, limit)

def check_registration(root: Path, block: dict[str, Any], text: str, events: list[dict[str, Any]], *, now: datetime | None = None) -> list[dict[str, str]]:
    return check_repository(root, block["revision"], text=text, events=events, arch_id=block["arch_id"], rollback="rollback_of" in block, now=now)

def rebuild(root: Path, events: list[dict[str, Any]], *, dry_run: bool) -> dict[str, Any]:
    referenced = set()
    try:
        for revision, event in _registered(events).items():
            if revision < BOOTSTRAP_REV:
                continue
            marker = _registered_marker(root, event)
            if marker is not None:
                _fixed_baseline(root, marker)
                referenced.add(marker["path"])
        orphans = [path.relative_to("arch").as_posix() for path in ratchet_inputs.baseline_paths(root)
                   if path.as_posix() not in referenced and re.fullmatch(BASELINE_PATH, path.as_posix())]
    except RatchetError as exc:
        return {"ok": False, "findings": exc.findings, "registry": None, "written": False}
    except (OSError, ValueError) as exc:
        findings = [finding("E_ARCH_RATCHET", "/ratchet/baseline", f"无法枚举固定基线：{exc}")]
        return {"ok": False, "findings": findings, "registry": None, "written": False}
    return arch_snapshot.rebuild(root, events, dry_run=dry_run, additional_orphans=orphans)
