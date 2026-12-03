"""Cross-dispatch delta prior report selection and continuity verification (REQ-202 / AC-228).

Service-layer authority scanning formal code review reports under ``reviews/`` alongside
verified ledger dispatch history without mutating any report bytes. Dispatch preparation
persists the bound prior summary to ``dispatch-runs/<dispatch_id>.json`` anchored to the
verified ledger head; acceptance verifies that persisted binding against the recomputed
latest formal report and rechecks it at the commit boundary.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import code_bundle, ledger_core, ledger_store, review_lenses, review_report, review_schema, worker_runtime

INVALID = "E_FIELD_OUT_OF_RANGE"
STALE = "E_REVIEW_RECORD_STALE"
CAPABILITY = "E_CAPABILITY"
REQ_CROSS_DISPATCH = "REQ-202"
RUNS_DIR = "dispatch-runs"
BINDING_SCHEMA = "codist/cross-dispatch-prior@1"
SUMMARY_KEYS = ("path", "report_sha256", "answer_sha256", "dispatch_id", "round")
BINDING_KEYS = frozenset({"schema", "task", "artifact", "dispatch_id", "ledger_head_seq", "ledger_head_hash", "prior"})
MAX_BINDING_BYTES = 64 * 1024
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_SAFE_DISPATCH_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
_LIFECYCLE_TYPES = (ledger_core.DISPATCH_REQUESTED, ledger_core.DISPATCH_STARTED, ledger_core.DISPATCH_ENDED)


class PriorError(ValueError):
    """Typed refusal for cross-dispatch prior selection and continuity verification."""

    def __init__(self, code: str, path: str, detail: str) -> None:
        self.code, self.path, self.detail = code, path, detail
        super().__init__(f"{code}: {path}: {detail}")


@dataclass(frozen=True, slots=True)
class _DispatchRecord:
    dispatch_id: str
    seq: int

@dataclass(frozen=True, slots=True)
class _DispatchHistory:
    eligible: dict[str, _DispatchRecord]
    all_task_seqs: dict[str, int]
    all_dispatch_ids: frozenset[str]

@dataclass(frozen=True, slots=True)
class _PersistedReport:
    path: str
    report_sha256: str
    answer_sha256: str
    dispatch_id: str
    dispatch_seq: int
    round: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": self.path, "report_sha256": self.report_sha256, "answer_sha256": self.answer_sha256,
            "dispatch_id": self.dispatch_id, "round": self.round,
        }


def _object(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}

def _nonempty_str(value: object, path: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PriorError(INVALID, path, f"{label} must be a nonempty string")
    return value.strip()

def _safe_dispatch_id(value: object) -> str:
    did = _nonempty_str(value, "/dispatch_id", "dispatch_id")
    if _SAFE_DISPATCH_ID.fullmatch(did) is None:
        raise PriorError(INVALID, "/dispatch_id", f"invalid dispatch_id: {value!r}")
    return did

def binding_relpath(dispatch_id: str) -> str:
    return f"{RUNS_DIR}/{_safe_dispatch_id(dispatch_id)}.json"

def has_persisted_binding(root: str | Path, dispatch_id: object) -> bool:
    try:
        path = Path(root) / binding_relpath(dispatch_id)  # type: ignore[arg-type]
    except PriorError:
        return False
    return path.exists() or path.is_symlink() or review_report.is_reparse_link(path)

def drawing_declares_req_202(drawing_block: Mapping[str, Any] | None, task: str) -> bool:
    """Return True when the parsed drawing declares REQ-202 for ``task``."""
    if not isinstance(drawing_block, Mapping) or "/" not in task:
        return False
    task_id = task.split("/", 1)[1]
    tasks = drawing_block.get("tasks")
    entry = next((t for t in tasks if isinstance(t, Mapping) and t.get("task_id") == task_id), None) if isinstance(tasks, list) else None
    if entry is not None:
        reqs = [r for r in _object(entry.get("traces")).get("req_refs", ()) if isinstance(r, str)]
        reqs.extend(r for d in (entry.get("deliverables") or ()) if isinstance(d, Mapping) for r in (d.get("req_refs") or ()) if isinstance(r, str))
        if reqs:
            return REQ_CROSS_DISPATCH in reqs
    scope = _object(drawing_block.get("scope")).get("req_refs")
    return isinstance(scope, list) and REQ_CROSS_DISPATCH in scope

def should_enforce_for_submission(
    root: str | Path, task: str, dispatch_id: str,
    *, drawing_block: Mapping[str, Any] | None, submission: Mapping[str, Any],
) -> bool:
    return (
        drawing_declares_req_202(drawing_block, task)
        or has_persisted_binding(root, dispatch_id)
        or any(submission.get(key) is not None for key in ("prior_review", "cross_dispatch_prior", "prior"))
    )

def _task_and_artifact(task: object, artifact: object = None) -> tuple[str, str]:
    try:
        expected = code_bundle.task_path(task)  # type: ignore[arg-type]
    except code_bundle.BundleError as exc:
        raise PriorError(INVALID, "/task", f"invalid task {task!r}: {exc.detail}") from exc
    if not isinstance(task, str):
        raise PriorError(INVALID, "/task", f"invalid task {task!r}")
    if artifact is not None and (not isinstance(artifact, str) or artifact.replace("\\", "/") != expected):
        raise PriorError(INVALID, "/artifact", f"artifact {artifact!r} does not match task {task} ({expected})")
    return task, expected

def _normalize_prior_review(value: object, *, field_path: str = "/prior_review") -> str | None:
    if value is None:
        return None
    normalized = _nonempty_str(value, field_path, "prior_review").replace("\\", "/")
    if not review_report.report_location(normalized) or not normalized.endswith(".json") or ".." in normalized.split("/"):
        raise PriorError(INVALID, field_path, f"prior_review must be a formal JSON report under reviews/: {value!r}")
    return normalized

def _validate_prior_summary(value: object) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise PriorError(INVALID, "/prior", "prior binding must be an object")
    missing, extra = [k for k in SUMMARY_KEYS if k not in value], sorted(set(value) - set(SUMMARY_KEYS))
    if missing or extra:
        raise PriorError(INVALID, "/prior", f"prior binding keys mismatch: missing={missing}, extra={extra}")
    path = _normalize_prior_review(value["path"], field_path="/prior/path") if value["path"] is not None else None
    if path is None:
        raise PriorError(INVALID, "/prior/path", "prior.path must be a formal JSON report under reviews/")
    report_sha, answer_sha = value["report_sha256"], value["answer_sha256"]
    dispatch_id = _nonempty_str(value["dispatch_id"], "/prior/dispatch_id", "prior.dispatch_id")
    round_num = value["round"]
    for field, digest in (("report_sha256", report_sha), ("answer_sha256", answer_sha)):
        if not isinstance(digest, str) or _HEX64.fullmatch(digest) is None:
            raise PriorError(INVALID, f"/prior/{field}", f"prior.{field} must be 64-char lowercase hex")
    if type(round_num) is not int or round_num < 1:
        raise PriorError(INVALID, "/prior/round", "prior.round must be a positive integer")
    return {"path": path, "report_sha256": report_sha, "answer_sha256": answer_sha, "dispatch_id": dispatch_id, "round": round_num}

def _load_verified_events(root: Path) -> list[dict[str, Any]]:
    try:
        return ledger_store.Ledger(root).verified_events()
    except (ledger_core.LedgerError, OSError, ValueError) as exc:
        raise PriorError(INVALID, "/ledger", f"cannot verify dispatch ledger: {exc}") from exc


def _verified_dispatches(events: Sequence[Mapping[str, Any]], task: str) -> _DispatchHistory:
    """Separate completed (prior-eligible) dispatches from incomplete/current dispatch seqs."""
    task_suffix = task.split("/", 1)[1]
    seen, seen_set, all_ids = [], set(), set()
    for event in events:
        etype = event.get("type")
        if etype in _LIFECYCLE_TYPES:
            did = _object(event.get("payload")).get("dispatch_id")
            if isinstance(did, str) and did:
                all_ids.add(did)
                if etype == ledger_core.DISPATCH_REQUESTED and did not in seen_set:
                    seen_set.add(did)
                    seen.append(did)
    eligible, all_task_seqs, event_list = {}, {}, [dict(item) for item in events]
    for did in seen:
        try:
            lifecycle = worker_runtime.dispatch_events(event_list, did)
        except (worker_runtime.DispatchError, KeyError, TypeError):
            continue
        if lifecycle.requested is None:
            continue
        seq, payload = lifecycle.requested.get("seq"), _object(lifecycle.requested.get("payload"))
        req_task = payload.get("task_id")
        if (type(seq) is not int or seq < 1 or payload.get("target") != task
                or (req_task is not None and req_task not in (task, task_suffix))
                or payload.get("kind") != "worker"
                or payload.get("worker_type") not in (None, "code")
                or payload.get("artifact_kind") not in (None, "code")):
            continue
        all_task_seqs[did] = seq
        if lifecycle.started is not None and lifecycle.ended is not None:
            eligible[did] = _DispatchRecord(did, seq)
    return _DispatchHistory(eligible, all_task_seqs, frozenset(all_ids))

def _read_markers(root: Path) -> dict[str, tuple[bytes, dict[str, Any]]]:
    """Read formal ``codist/review@2`` code reports under ``reviews/`` by document schema/type."""
    reviews_dir = root / review_report.REPORT_DIR
    if not reviews_dir.exists():
        return {}
    if review_report.is_reparse_link(reviews_dir) or not reviews_dir.is_dir():
        raise PriorError(CAPABILITY, review_report.REPORT_DIR, "reviews directory is not a regular directory")
    markers: dict[str, tuple[bytes, dict[str, Any]]] = {}
    for path in sorted(reviews_dir.glob("*.json")):
        location = f"{review_report.REPORT_DIR}/{path.name}"
        try:
            resolved = review_report.evidence_path(root, location)
            if not resolved.is_file():
                continue
            raw = resolved.read_bytes()
            doc = json.loads(raw.decode("utf-8"))
        except (OSError, UnicodeError, ValueError, RecursionError, review_lenses.LensError):
            continue
        if isinstance(doc, dict) and doc.get("schema") == review_schema.SCHEMA and doc.get("type") == "code":
            markers[location] = (raw, doc)
    return markers

def _is_alias_of_formal(
    location: str, declared: object, doc: dict[str, Any], markers: Mapping[str, tuple[bytes, dict[str, Any]]],
) -> str | None:
    if not isinstance(declared, str) or declared == location or declared not in markers:
        return None
    origin_doc = markers[declared][1]
    if review_report._strict_equal(origin_doc, doc):
        return declared
    if _object(doc.get("reviewer")).get("independence_declared") is True and review_report._same_run_receipt(origin_doc, doc):
        return declared
    return None

def _check_candidate_integrity(
    root: Path, artifact: str, eligible: Mapping[str, _DispatchRecord],
    markers: Mapping[str, tuple[bytes, dict[str, Any]]],
) -> None:
    for did in sorted(eligible):
        try:
            scope_dir = root / review_lenses.run_base(artifact, did)
        except review_lenses.LensError:
            continue
        if not scope_dir.is_dir():
            continue
        for path in sorted(scope_dir.glob("*/candidate.json")):
            try:
                raw = review_report.evidence_path(root, path.relative_to(root).as_posix()).read_bytes()
            except (OSError, ValueError, review_lenses.LensError):
                continue
            doc = review_lenses.json_object(raw)
            inp, lenses = _object(doc.get("input")), _object(_object(doc.get("rubric")).get("lenses"))
            location, target = inp.get("run_report"), _object(inp.get("artifact")).get("path")
            owner, number = lenses.get("dispatch_id"), lenses.get("round")
            if (
                isinstance(location, str) and review_report.report_location(location)
                and (target, owner) == (artifact, did) and type(number) is int and number > 0
                and path.parent.name == str(number) and (root / location).exists()
                and (location not in markers or markers[location][0] != raw)
            ):
                raise PriorError(STALE, location, f"候选指向的正式报告已损坏或无法核验：{location}")


def _scan_task_reports(
    root: Path, task: str, artifact: str, eligible: Mapping[str, _DispatchRecord],
) -> tuple[list[_PersistedReport], dict[str, str], dict[str, tuple[bytes, dict[str, Any]]]]:
    markers = _read_markers(root)
    signoff_aliases: dict[str, str] = {}
    candidates: dict[tuple[str, int], list[tuple[str, bytes, dict[str, Any]]]] = {}
    for location in sorted(markers):
        raw, doc = markers[location]
        inp = _object(doc.get("input"))
        art = _object(inp.get("artifact"))
        art_path = art.get("path")
        if art.get("id") != task or not isinstance(art_path, str) or art_path.replace("\\", "/") != artifact:
            continue
        lenses = _object(_object(doc.get("rubric")).get("lenses"))
        did = lenses.get("dispatch_id")
        if not isinstance(did, str) or did not in eligible:
            continue
        alias_target = _is_alias_of_formal(location, inp.get("run_report"), doc, markers)
        if alias_target is not None:
            if _object(doc.get("reviewer")).get("independence_declared") is True:
                signoff_aliases[location] = alias_target
            continue
        round_num = lenses.get("round")
        if type(round_num) is not int or round_num < 1:
            raise PriorError(STALE, location, f"已落盘正式报告缺少合法轮次：{location}")
        candidates.setdefault((did, round_num), []).append((location, raw, doc))
    records: list[_PersistedReport] = []
    for (did, round_num), entries in sorted(candidates.items(), key=lambda item: (eligible[item[0][0]].seq, item[0][1])):
        if len(entries) > 1:
            raise PriorError(STALE, entries[0][0], f"同派发同轮次存在冲突的重复正式报告（{did} round {round_num}）：{', '.join(e[0] for e in entries)}")
        location, raw, doc = entries[0]
        if _object(doc.get("input")).get("run_report") != location:
            raise PriorError(STALE, location, f"已落盘报告路径与 input.run_report 不一致：{location}")
        try:
            if review_report.read_report(root, location) != raw:
                raise PriorError(STALE, location, f"报告字节在读取期间变化：{location}")
            problems, _ = review_report.validate_document(doc)
            if problems:
                raise PriorError(STALE, location, f"已落盘报告校验失败：{problems[0]['code']} {problems[0]['message']}")
            candidate, answer, prior, verdict = review_lenses.pins(doc)
            answer_raw = review_report.evidence_path(root, answer["path"]).read_bytes()
            review_report.verify_run_evidence(root, doc, candidate, answer_raw, prior)
        except PriorError:
            raise
        except (review_lenses.LensError, OSError, KeyError, TypeError, ValueError) as exc:
            raise PriorError(STALE, location, f"已落盘报告证据无法核验：{getattr(exc, 'detail', str(exc))}") from exc
        records.append(_PersistedReport(
            location, review_lenses.digest(raw), review_lenses.digest(answer_raw), did, eligible[did].seq, verdict["round"],
        ))
    records.sort(key=lambda item: (item.dispatch_seq, item.round, item.path))
    _check_candidate_integrity(root, artifact, eligible, markers)
    return records, signoff_aliases, markers


def _collect_history(
    root: Path, task: str, artifact: str, events: Sequence[Mapping[str, Any]],
) -> tuple[_DispatchHistory, list[_PersistedReport], dict[str, str], dict[str, tuple[bytes, dict[str, Any]]]]:
    history = _verified_dispatches(events, task)
    records, signoff_aliases, markers = _scan_task_reports(root, task, artifact, history.eligible)
    by_dispatch: dict[str, list[int]] = {}
    for item in records:
        by_dispatch.setdefault(item.dispatch_id, []).append(item.round)
    for did, rounds in by_dispatch.items():
        ordered = sorted(rounds)
        if ordered != list(range(1, len(ordered) + 1)):
            missing = next(num for num in range(1, max(ordered) + 1) if num not in set(ordered))
            raise PriorError(
                STALE, f"/dispatches/{did}/round/{missing}",
                f"派发 {did} 跳过应承接的中间轮次 round {missing}（已落盘轮次：{ordered}）",
            )
    return history, records, signoff_aliases, markers


def _check_explicit_prior_review(
    prior_review: str | None, latest: _PersistedReport | None, signoff_aliases: Mapping[str, str], task: str,
) -> None:
    if prior_review is None:
        return
    if latest is None:
        raise PriorError(INVALID, "/prior_review", f"任务 {task} 尚无已验证的已落盘前报，拒绝显式指定 {prior_review}")
    if prior_review != latest.path and signoff_aliases.get(prior_review) != latest.path:
        raise PriorError(
            INVALID, "/prior_review",
            f"拒绝显式指定更早或非最近前报 {prior_review}；工具判定的最近报告是 {latest.path}（{latest.dispatch_id} round {latest.round}）",
        )

def _check_bound_prior(prior: dict[str, Any] | None, latest: _PersistedReport | None, task: str) -> None:
    if prior is None:
        return
    if latest is None:
        raise PriorError(STALE, "/prior", f"任务 {task} 尚无已验证的已落盘前报，绑定的前报 {prior['path']} 已失效")
    if (prior["dispatch_id"], prior["round"], prior["path"]) != (latest.dispatch_id, latest.round, latest.path):
        raise PriorError(
            STALE, "/prior",
            f"跳过应承接的中间派发轮次：绑定为 {prior['dispatch_id']} round {prior['round']}（{prior['path']}），"
            f"工具判定的最近前报是 {latest.dispatch_id} round {latest.round}（{latest.path}）",
        )
    if prior != latest.as_dict():
        raise PriorError(STALE, "/prior", f"前报绑定摘要与已落盘报告不符：{latest.path}")

def _reject_if_superseded(dispatch_id: str, cur_seq: int, records: Sequence[_PersistedReport]) -> None:
    later = [item for item in records if item.dispatch_seq > cur_seq]
    if later:
        newest = later[-1]
        raise PriorError(STALE, "/dispatch_id", f"派发 {dispatch_id} 跳过更新派发 {newest.dispatch_id} round {newest.round}（{newest.path}）")

def _binding_target(root: Path, rel: str) -> Path:
    try:
        return review_report.evidence_path(root, rel)
    except review_lenses.LensError as exc:
        raise PriorError(CAPABILITY, rel, exc.detail) from exc

def _write_persisted_binding(
    root: Path, dispatch_id: str, task: str, expected_artifact: str,
    events: Sequence[Mapping[str, Any]], history: _DispatchHistory,
    markers: Mapping[str, tuple[bytes, dict[str, Any]]], latest: _PersistedReport | None,
) -> str:
    """Persist the dispatch-prep prior binding atomically to ``dispatch-runs/<dispatch_id>.json``."""
    did = _safe_dispatch_id(dispatch_id)
    if did in history.all_dispatch_ids:
        raise PriorError(STALE, "/dispatch_id", f"派发 {did} 已进入账本，禁止事后补写前报绑定")
    if any(_object(_object(doc.get("rubric")).get("lenses")).get("dispatch_id") == did for _, doc in markers.values()):
        raise PriorError(STALE, "/dispatch_id", f"派发 {did} 已有落盘报告，禁止事后补写前报绑定")
    payload = {
        "schema": BINDING_SCHEMA, "task": task, "artifact": expected_artifact, "dispatch_id": did,
        "ledger_head_seq": int(events[-1]["seq"]) if events else 0,
        "ledger_head_hash": str(events[-1]["hash"]) if events else "",
        "prior": latest.as_dict() if latest is not None else None,
    }
    raw = (json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    rel, runs_dir = binding_relpath(did), root / RUNS_DIR
    if runs_dir.exists() and (review_report.is_reparse_link(runs_dir) or not runs_dir.is_dir()):
        raise PriorError(CAPABILITY, RUNS_DIR, "dispatch-runs directory is not a regular directory")
    runs_dir.mkdir(parents=True, exist_ok=True)
    target = _binding_target(root, rel)
    if target.exists() or target.is_symlink():
        if review_report.is_reparse_link(target) or not target.is_file() or target.stat().st_nlink > 1:
            raise PriorError(CAPABILITY, rel, f"前报绑定文件不合法：{rel}")
        if target.read_bytes() == raw:
            return rel
        raise PriorError(STALE, rel, f"派发 {did} 已存在不同的持久化前报绑定，拒绝覆盖：{rel}")
    tmp = runs_dir / f".{did}.{os.getpid()}.tmp"
    try:
        with tmp.open("wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, target)
    except OSError as exc:
        tmp.unlink(missing_ok=True)
        raise PriorError(STALE, rel, f"无法持久化前报绑定 {rel}: {exc}") from exc
    return rel

def _read_persisted_binding(
    root: Path, dispatch_id: str, task: str, expected_artifact: str,
    events: Sequence[Mapping[str, Any]], cur_seq: int,
) -> tuple[bool, dict[str, Any] | None]:
    """Read and validate ``dispatch-runs/<dispatch_id>.json`` anchored strictly before ``cur_seq``."""
    did, rel = _safe_dispatch_id(dispatch_id), binding_relpath(dispatch_id)
    raw_path = root / rel
    if not raw_path.exists() and not raw_path.is_symlink() and not review_report.is_reparse_link(raw_path):
        return False, None
    target = _binding_target(root, rel)
    if not target.is_file() or target.stat().st_nlink > 1:
        raise PriorError(CAPABILITY, rel, f"前报绑定路径不是普通单链接文件：{rel}")
    if target.stat().st_size > MAX_BINDING_BYTES:
        raise PriorError(INVALID, rel, f"前报绑定文件超过大小上限：{rel}")
    try:
        doc = json.loads(target.read_bytes().decode("utf-8"))
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise PriorError(STALE, rel, f"前报绑定文件无法解析：{rel}") from exc
    if not isinstance(doc, dict) or set(doc.keys()) != BINDING_KEYS or (
        doc.get("schema"), doc.get("task"), doc.get("artifact"), doc.get("dispatch_id"),
    ) != (BINDING_SCHEMA, task, expected_artifact, did):
        raise PriorError(STALE, rel, f"前报绑定结构或身份与当前派发不符：{rel}")
    head_seq, head_hash = doc.get("ledger_head_seq"), doc.get("ledger_head_hash")
    if type(head_seq) is not int or head_seq < 0 or head_seq >= cur_seq or not isinstance(head_hash, str):
        raise PriorError(STALE, rel, f"前报绑定账本锚点不合法或晚于当前派发：{rel}")
    if head_seq == 0:
        if head_hash != "" or any(isinstance(ev.get("seq"), int) and ev["seq"] < cur_seq for ev in events):
            raise PriorError(STALE, rel, f"前报绑定空账本锚点与已验证历史不符：{rel}")
    else:
        anchored = next((ev for ev in events if ev.get("seq") == head_seq), None)
        if _HEX64.fullmatch(head_hash) is None or anchored is None or anchored.get("hash") != head_hash:
            raise PriorError(STALE, rel, f"前报绑定账本锚点 seq={head_seq} 与已验证账本不符：{rel}")
    return True, _validate_prior_summary(doc["prior"])

def _extract_submission_assertions(
    submission: Mapping[str, Any] | None, prior_review: str | None, prior: Mapping[str, Any] | None,
) -> tuple[str | None, dict[str, Any] | None]:
    if submission is not None:
        if not isinstance(submission, Mapping):
            raise PriorError(INVALID, "/submission", "submission must be an object")
        prior_review = submission.get("prior_review") if prior_review is None else prior_review
        if prior is None:
            cross_val, plain_val = submission.get("cross_dispatch_prior"), submission.get("prior")
            if cross_val is not None and plain_val is not None and cross_val != plain_val:
                raise PriorError(INVALID, "/prior", "submission.cross_dispatch_prior and submission.prior conflict")
            prior = cross_val if cross_val is not None else plain_val
    return _normalize_prior_review(prior_review), _validate_prior_summary(prior)

def _check_report_round(report: Mapping[str, Any] | None, dispatch_id: str, current: Sequence[_PersistedReport]) -> None:
    if report is None:
        return
    lenses = _object(_object(report.get("rubric")).get("lenses"))
    rep_dispatch, rep_round = lenses.get("dispatch_id"), lenses.get("round")
    if rep_dispatch is not None and rep_dispatch != dispatch_id:
        raise PriorError(STALE, "/rubric/lenses/dispatch_id", f"报告派发 {rep_dispatch!r} 与提交派发 {dispatch_id!r} 不一致")
    if type(rep_round) is int and rep_round > 0:
        latest_round = current[-1].round if current else 0
        if rep_round > latest_round + 1:
            raise PriorError(STALE, "/rubric/lenses/round", f"同派发跳过应承接的中间轮次：已落盘至 round {latest_round}，提交为 round {rep_round}")
        if current and rep_round < latest_round:
            raise PriorError(STALE, "/rubric/lenses/round", f"提交轮次过旧：当前派发已落盘至 round {latest_round}，提交为 round {rep_round}")


def select_prior(
    root: str | Path, task: str, *, dispatch_id: str | None = None, artifact: str | None = None,
    prior_review: str | None = None, prior: Mapping[str, Any] | None = None,
    round_number: int | None = None, persist: bool = False,
) -> dict[str, Any] | None:
    """Deterministically select the latest persisted formal report for ``task`` from verified ledger history."""
    root_path = Path(root).resolve()
    task, expected_artifact = _task_and_artifact(task, artifact)
    if dispatch_id is not None:
        dispatch_id = _safe_dispatch_id(dispatch_id)
    if persist and dispatch_id is None:
        raise PriorError(INVALID, "/dispatch_id", "persist=True requires dispatch_id")
    if round_number is not None and (type(round_number) is not int or round_number < 1):
        raise PriorError(INVALID, "/round", "round_number must be a positive integer")
    norm_prior_review, bound_prior = _normalize_prior_review(prior_review), _validate_prior_summary(prior)
    events = _load_verified_events(root_path)
    history, records, signoff_aliases, markers = _collect_history(root_path, task, expected_artifact, events)

    if dispatch_id is not None and dispatch_id in history.all_task_seqs:
        cur_seq = history.all_task_seqs[dispatch_id]
        _reject_if_superseded(dispatch_id, cur_seq, records)
        current = [item for item in records if item.dispatch_id == dispatch_id]
        eligible_reports = [item for item in records if item.dispatch_seq <= cur_seq]
    else:
        current, eligible_reports = [], list(records)

    if round_number is not None:
        expected_round = len(current) + 1
        if round_number > expected_round:
            raise PriorError(STALE, "/round", f"跳过应承接的中间轮次：当前期望 round {expected_round}，实际请求 round {round_number}")
        if round_number < expected_round:
            raise PriorError(INVALID, "/round", f"round {round_number} 已落盘，下一轮应为 round {expected_round}")

    latest = eligible_reports[-1] if eligible_reports else None
    _check_explicit_prior_review(norm_prior_review, latest, signoff_aliases, task)
    _check_bound_prior(bound_prior, latest, task)
    if persist and dispatch_id is not None:
        _write_persisted_binding(root_path, dispatch_id, task, expected_artifact, events, history, markers, latest)
    return latest.as_dict() if latest is not None else None


def _verify_prior_with_events(
    root: Path, task: str, *, dispatch_id: str, events: Sequence[Mapping[str, Any]],
    artifact: str | None = None, submission: Mapping[str, Any] | None = None,
    report: Mapping[str, Any] | None = None, prior_review: str | None = None,
    prior: Mapping[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Internal continuity check reusing an already-verified ledger snapshot."""
    task, expected_artifact = _task_and_artifact(task, artifact)
    dispatch_id = _safe_dispatch_id(dispatch_id)
    norm_prior_review, asserted_prior = _extract_submission_assertions(submission, prior_review, prior)
    history, records, signoff_aliases, _ = _collect_history(root, task, expected_artifact, events)
    if dispatch_id not in history.eligible:
        raise PriorError(INVALID, "/dispatch_id", f"派发 {dispatch_id} 不在任务 {task} 的完整已验证派发历史中（需 requested/started/ended 完整）")
    cur_seq = history.eligible[dispatch_id].seq
    _reject_if_superseded(dispatch_id, cur_seq, records)
    current = [item for item in records if item.dispatch_id == dispatch_id]
    earlier = [item for item in records if item.dispatch_seq < cur_seq]
    _check_report_round(report, dispatch_id, current)

    expected_prior = earlier[-1] if earlier else None
    _check_explicit_prior_review(norm_prior_review, expected_prior, signoff_aliases, task)
    _check_bound_prior(asserted_prior, expected_prior, task)

    has_binding, persisted_prior = _read_persisted_binding(root, dispatch_id, task, expected_artifact, events, cur_seq)
    if expected_prior is not None:
        if not has_binding:
            raise PriorError(
                STALE, "/prior",
                f"缺少派发准备期持久化的前报绑定（{binding_relpath(dispatch_id)}）；禁止提交方事后补填，"
                f"工具判定的最近前报是 {expected_prior.dispatch_id} round {expected_prior.round}（{expected_prior.path}）",
            )
        if persisted_prior is None:
            raise PriorError(
                STALE, "/prior",
                f"持久化前报绑定声明无前报，但已验证历史存在应承接前报 {expected_prior.dispatch_id} round {expected_prior.round}（{expected_prior.path}）",
            )
        _check_bound_prior(persisted_prior, expected_prior, task)
    elif has_binding and persisted_prior is not None:
        _check_bound_prior(persisted_prior, None, task)
    return expected_prior.as_dict() if expected_prior is not None else None


def verify_prior_continuity(
    root: str | Path, task: str, *, dispatch_id: str, artifact: str | None = None,
    submission: Mapping[str, Any] | None = None, report: Mapping[str, Any] | None = None,
    prior_review: str | None = None, prior: Mapping[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Verify cross-dispatch and same-dispatch prior continuity from verified ledger history."""
    root_path = Path(root).resolve()
    return _verify_prior_with_events(
        root_path, task, dispatch_id=dispatch_id, events=_load_verified_events(root_path),
        artifact=artifact, submission=submission, report=report, prior_review=prior_review, prior=prior,
    )


def recheck_prior_at_commit(
    root: str | Path, task: str, *, dispatch_id: str,
    expected_prior: Mapping[str, Any] | None, report: Mapping[str, Any] | None = None,
    artifact: str | None = None,
) -> dict[str, Any] | None:
    """Re-verify the bound prior summary and latest persisted round at acceptance commit boundary."""
    root_path = Path(root).resolve()
    pinned = _validate_prior_summary(expected_prior)
    current_prior = _verify_prior_with_events(
        root_path, task, dispatch_id=dispatch_id, events=_load_verified_events(root_path),
        artifact=artifact, report=report,
    )
    if current_prior != pinned:
        raise PriorError(STALE, "/prior", f"受理提交边界复核失败：前报绑定或最新轮次在核验后已变化（expected={pinned!r}, actual={current_prior!r}）")
    if pinned is not None:
        try:
            raw = review_report.read_report(root_path, pinned["path"])
        except (review_lenses.LensError, OSError) as exc:
            raise PriorError(STALE, pinned["path"], f"受理边界复核前报失败：{getattr(exc, 'detail', str(exc))}") from exc
        if review_lenses.digest(raw) != pinned["report_sha256"]:
            raise PriorError(STALE, pinned["path"], f"受理边界复核发现前报字节已替换：{pinned['path']}")
    return current_prior
