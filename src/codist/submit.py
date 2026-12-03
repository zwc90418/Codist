"""Submission checks and state transitions for dispatched workers."""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import MappingProxyType
from typing import Any, Iterable, Mapping

from . import closure_policy, code_bundle, cross_dispatch_prior, drawing_parse, drawing_schema, review_checks, review_debt, review_schema, worker_config, worker_receipt, worker_runtime
from . import review_lenses, review_report
from .canonical import content_hash, sha256_hex
from .ledger_core import MAX_PAYLOAD_BYTES, REVIEW_WAIVED, CapabilityError, LedgerError
from .ledger_store import Ledger, _waiver_input_bytes, utc_now_ms

STAGE_CHAIN = MappingProxyType({
    "requirements": ("discussion", "prd"),
    "arch": ("arch",),
    "management": ("milestones", "drawing"),
    "code": ("build",),
})
_STAGE_FOR_KIND = {"reqdiscuss": "discussion", "code": "build"}
_P2_FIELDS = ("id", "severity", "owner", "due", "artifact", "summary")
_P2_IDENTITY = ("id", "artifact", "summary")
_P2_NOTE = "submit.p2_handoff"
_P2_ACCEPTED = "submit.p2_accepted"
_EXTERNAL_STATUSES_TREATED_AS_OPEN = ("argued", "closed", "fixed", "resolved", "cleared", "waived")
_CLOSING_VERDICTS = frozenset({"resolved", "closed", "accepted", "dismissed"})


class SubmitError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        self.code, self.detail = code, detail
        super().__init__(f"{code}: {detail}")


def _text(value: object, field: str) -> str:
    if value is None or (isinstance(value, str) and not value.strip()):
        raise SubmitError("E_FIELD_MISSING", field)
    if not isinstance(value, str):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", field)
    return value


def _object(value: object, field: str) -> dict[str, Any]:
    if value is None:
        raise SubmitError("E_FIELD_MISSING", field)
    if not isinstance(value, dict):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", field)
    return value


def stage_chain(
    worker_type: str, artifact_kind: str, stage: str, *, completed: Iterable[str] = (),
) -> str:
    try:
        worker_config.write_authority(worker_type, artifact_kind)
    except worker_config.WorkerConfigError as exc:
        raise SubmitError(exc.code, str(exc)) from exc
    stage = _text(stage, "stage").strip()
    if stage not in STAGE_CHAIN[worker_type]:
        raise SubmitError("E_FIELD_OUT_OF_RANGE", f"{worker_type} stage: {stage!r}")
    if stage != _STAGE_FOR_KIND.get(artifact_kind, artifact_kind):
        raise SubmitError("E_WORKER_KIND_MISMATCH", f"{artifact_kind} cannot submit at {stage}")
    if worker_type == "requirements" and stage == "prd":
        if isinstance(completed, str) or not isinstance(completed, Iterable):
            raise SubmitError("E_FIELD_OUT_OF_RANGE", "completed")
        if "discussion" not in completed:
            raise SubmitError("E_STAGE_SKIP", "discussion must precede prd")
    return stage


def _dispatch_succeeded(payload: Mapping[str, Any]) -> bool:
    return payload["outcome"] == "returned" and payload["exit_code"] == 0


def _require_success(events: Iterable[dict[str, Any]], dispatch_id: str) -> None:
    ended = next((event["payload"] for event in events if event["type"] == "dispatch.ended"
                  and event["payload"]["dispatch_id"] == dispatch_id), None)
    if ended is None or not _dispatch_succeeded(ended):
        raise SubmitError("E_STAGE_SKIP", f"{dispatch_id}: dispatch must return with exit_code 0")


def _completed_stages(events: Iterable[dict[str, Any]], worker_type: str) -> set[str]:
    requested = {}
    completed = set()
    for event in events:
        payload = event["payload"]
        if event["type"] == "dispatch.requested" and payload.get("worker_type") == worker_type:
            requested[payload["dispatch_id"]] = payload.get("stage")
        elif event["type"] == "dispatch.ended" and _dispatch_succeeded(payload):
            stage = requested.get(payload["dispatch_id"])
            if stage is not None:
                completed.add(stage)
    return completed


def _axes(submission: dict[str, Any], *, code: bool, events: Iterable[dict[str, Any]] = ()) -> tuple[str, str, str]:
    worker_type = _text(submission.get("worker_type"), "worker_type")
    kind = _text(submission.get("artifact_kind"), "artifact_kind")
    stage = stage_chain(worker_type, kind, submission.get("stage"), completed=_completed_stages(events, worker_type))
    if (worker_type == "code") != code:
        raise SubmitError("E_WORKER_KIND_MISMATCH", "code and artifact submissions use different entry points")
    return worker_type, kind, stage


def _events(store: Ledger) -> list[dict[str, Any]]:
    try:
        return store.verified_events()
    except (LedgerError, OSError, ValueError) as exc:
        raise SubmitError("E_FIELD_OUT_OF_RANGE", f"cannot verify dispatch ledger: {exc}") from exc


def _artifact(root: Path, submission: dict[str, Any]) -> tuple[str, str, int]:
    artifact = _object(submission.get("artifact"), "artifact")
    relative = _text(artifact.get("path"), "artifact.path").replace("\\", "/")
    claimed = _text(artifact.get("sha256"), "artifact.sha256")
    if re.fullmatch(r"[0-9a-f]{64}", claimed) is None:
        raise SubmitError("E_FIELD_OUT_OF_RANGE", "artifact.sha256")
    if relative.startswith("/") or ":" in relative or ".." in relative.split("/"):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", "artifact.path must be repository-relative")
    try:
        path = (root / relative).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise SubmitError("E_FIELD_OUT_OF_RANGE", "artifact.path must name a file inside the repository")
        data = path.read_bytes()
    except (OSError, ValueError) as exc:
        if isinstance(exc, SubmitError):
            raise
        raise SubmitError("E_FIELD_OUT_OF_RANGE", f"cannot read artifact: {relative}") from exc
    actual = sha256_hex(data)
    if claimed != actual:
        raise SubmitError("E_REVIEW_RECORD_STALE", f"artifact.sha256: expected {claimed}, actual {actual}")
    return relative, actual, len(data)


def _report(
    root: Path, submission: dict[str, Any], kind: str, artifact: tuple[str, str, int],
    *, dispatch: str | None = None,
) -> tuple[dict[str, Any], str, str]:
    if submission.get("report_path") is None:
        raise SubmitError("E_SUBMIT_NO_REVIEW", f"{kind} requires report_path")
    relative = _text(submission["report_path"], "report_path").replace("\\", "/")
    if not relative.startswith("reviews/") or ":" in relative or ".." in relative.split("/"):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", "report_path must be repository-relative under reviews/")
    try:
        root = root.resolve()
        if kind == "code":
            issues = review_report.jsonl_findings(root)
            if issues:
                raise SubmitError(issues[0]["code"], issues[0]["path"])
            if Path(relative).suffix != ".json":
                raise SubmitError("E_SUBMIT_NO_REVIEW", "code requires a standalone @2 JSON report")
            raw = review_report.read_report(root, relative)
            path = root / relative
        else:
            path = (root / relative).resolve()
            if not path.is_relative_to(root / "reviews"):
                raise SubmitError("E_FIELD_OUT_OF_RANGE", "report_path resolves outside reviews/")
            raw = path.read_bytes()
        report = json.loads(raw.decode("utf-8") if kind == "code" else raw)
    except SubmitError:
        raise
    except review_lenses.LensError as exc:
        raise SubmitError(exc.code, f"{exc.path}: {exc.detail}") from exc
    except (OSError, ValueError, RecursionError) as exc:
        raise SubmitError("E_SUBMIT_NO_REVIEW", f"cannot read review JSON: {relative}") from exc
    if not isinstance(report, dict) or report.get("schema") != review_schema.SCHEMA:
        raise SubmitError("E_SUBMIT_NO_REVIEW", f"{kind} requires a {review_schema.SCHEMA} report")
    if report.get("type") != kind:
        raise SubmitError("E_WORKER_KIND_MISMATCH", f"expected review type {kind}, got {report.get('type')!r}")
    problems = (review_report.check_document(root, report, location=relative, raw=raw, expected=artifact,
                                             blast=True, dispatch=dispatch) if kind == "code"
                else review_schema.validate_report(report)[0])
    if problems:
        issue = problems[0]
        raise SubmitError(issue["code"], f"{issue['path']}: {issue['message']}")
    bound = report["input"]["artifact"]
    if kind != "code" and bound["sha256"] != artifact[1]:
        raise SubmitError("E_REVIEW_RECORD_STALE", f"report sha256: expected {bound['sha256']}, actual {artifact[1]}")
    elif kind != "code" and (bound["path"].replace("\\", "/"), bound["bytes_len"], bound["kind"]) != (artifact[0], artifact[2], kind):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", "review artifact path, kind, or length differs from submission")
    return report, sha256_hex(raw), path.relative_to(root).as_posix()


def _bundle_task(root: str | Path, artifact: tuple[str, str, int], report_input: dict[str, Any] | None = None) -> str:
    try:
        return code_bundle.verify_bundle(root, artifact[0], report_input=report_input, expected=artifact)[0].task
    except code_bundle.BundleError as exc:
        raise SubmitError(exc.code, f"{exc.path}: {exc.detail}") from exc


def _release_basis(report: dict[str, Any]) -> None:
    problems = review_schema.check_release_basis(report)
    if problems:
        issue = problems[0]
        raise SubmitError(issue["code"], f"{issue['path']}: {issue['message']}")


def _receipt(
    submission: dict[str, Any], events: list[dict[str, Any]], axes: tuple[str, str, str],
    digest: str, *, report_digest: str | None = None, first_submission: bool = False, code_task: str | None = None,
) -> None:
    receipt = submission.get("receipt")
    dispatch_id = _text(submission.get("dispatch_id"), "dispatch_id")
    try:
        lifecycle = worker_runtime.dispatch_events(events, dispatch_id)
    except worker_runtime.DispatchError as exc:
        raise SubmitError("E_FIELD_OUT_OF_RANGE", str(exc)) from exc
    if not lifecycle.requested or not lifecycle.started or not lifecycle.ended:
        raise SubmitError("E_FIELD_MISSING", f"{dispatch_id}: requested, started and ended events are required")
    _require_success(events, dispatch_id)
    try:
        worker_receipt.require_receipt_for_submit({
            "receipt": receipt, "started": lifecycle.started, "ended": lifecycle.ended,
            "first_submission": first_submission,
        }, lifecycle.requested)
    except worker_receipt.ReceiptError as exc:
        raise SubmitError(exc.code, ", ".join(exc.keys)) from exc
    if (receipt["worker_type"], receipt["artifact"]["kind"], receipt["stage"]) != axes:
        raise SubmitError("E_RECEIPT_DISPATCH_MISMATCH", "submission axes differ from receipt")
    if code_task is not None and not (code_task == lifecycle.requested["payload"].get("target") == receipt["artifact"]["id"]):
        raise SubmitError("E_RECEIPT_DISPATCH_MISMATCH", f"receipt and dispatch must target {code_task}")
    if receipt["artifact"]["hash"] != digest:
        raise SubmitError("E_REVIEW_RECORD_STALE", "receipt artifact hash differs from current content")
    if report_digest is not None:
        _check_receipt_report(receipt, report_digest)


def _check_receipt_report(receipt: dict[str, Any], report_digest: str) -> None:
    if receipt["review"]["report_sha256"] != report_digest:
        raise SubmitError("E_REVIEW_RECORD_STALE", "receipt.review.report_sha256 differs from report")


def _waiver(submission: dict[str, Any], store: Ledger, actor: dict[str, str]) -> dict[str, Any] | None:
    waiver = submission.get("waiver")
    if waiver is None:
        return None
    worker_type = submission.get("worker_type") if actor.get("role") == "worker" else actor.get("role")
    if actor.get("role") != "supervisor":
        try:
            worker_runtime.authorize_worker_request(
                store, worker_type if worker_type != "supervisor" else "worker", REVIEW_WAIVED, actor,
                {"kind": "dispatch", "id": submission.get("dispatch_id", "unknown")},
            )
        except CapabilityError as exc:
            raise SubmitError("E_CAPABILITY", str(exc)) from exc
        raise SubmitError("E_CAPABILITY", "waiver requires supervisor")
    waiver = _object(waiver, "waiver")
    _text(waiver.get("id"), "waiver.id")
    for field in ("authorization", "expires_at"):
        _text(waiver.get(field), f"waiver.{field}")
    if not review_debt.WAIVER_AUTHORIZATION.fullmatch(waiver["authorization"]) or not review_schema.is_offset_time(
        waiver["expires_at"],
    ):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", "waiver authorization or expiry is invalid")
    return waiver


def _valid_waiver(waiver: object, *, now: str) -> bool:
    authorization = waiver.get("authorization") if isinstance(waiver, Mapping) else None
    return (
        isinstance(authorization, str)
        and review_debt.WAIVER_AUTHORIZATION.fullmatch(authorization) is not None
        and review_debt.waiver_active({"status": "waived", "waiver": waiver}, now=now)
    )


def _findings(value: object, *, external: bool = False) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", "findings must be a list")
    findings = []
    for item in value:
        item = _object(item, "finding")
        try:
            severity = review_debt.severity_of(item.get("severity"))
        except ValueError as exc:
            raise SubmitError("E_FIELD_OUT_OF_RANGE", "finding.severity") from exc
        item_id = review_debt.finding_id(item)
        finding = {**item, "id": item_id, "severity": severity}
        if external:
            finding.pop("waiver", None)
            if finding.get("status") in _EXTERNAL_STATUSES_TREATED_AS_OPEN:
                finding["status"] = "open"
        findings.append(finding)
    return findings


def _gate_findings(
    root: Path, submission: dict[str, Any], report: dict[str, Any], report_path: str, report_digest: str,
    events: list[dict[str, Any]], now: str, waiver: dict[str, Any] | None,
) -> str | None:
    path = Path(report_path)
    scope = {report_path.casefold(), path.name.casefold(), path.stem.casefold()}
    disputed: set[str] = set()
    closed: set[str] = set()
    for event in events:
        payload = event["payload"]
        review_id = payload.get("review_id")
        if not isinstance(review_id, str) or review_id.casefold() not in scope:
            continue
        if event["type"] == "finding.disputed":
            item_id = payload["fid"].strip().casefold()
            disputed.add(item_id)
            closed.discard(item_id)
        elif (event["type"] == "finding.adjudicated" and payload.get("report_sha256") == report_digest
                and payload["verdict"] in _CLOSING_VERDICTS):
            item_id = payload["fid"].strip().casefold()
            disputed.discard(item_id)
            closed.add(item_id)
    reviewed = _findings(report["findings"])
    extra = _findings(submission.get("findings", []), external=True)
    for item in reviewed:
        if item.get("status") == "waived" and not _valid_waiver(item.get("waiver"), now=now):
            item["status"] = "open"
        item_id = item["id"].casefold()
        argued = item.get("status") == "argued"
        if item_id in disputed or (argued and item_id not in closed):
            raise SubmitError("E_SUBMIT_DISPUTED", "finding dispute is awaiting a closing adjudication for this report")
        if argued:
            item["status"] = "closed"
    if waiver is not None:
        matched = [item for item in reviewed + extra if item["id"] == waiver["id"]]
        if not matched:
            raise SubmitError("E_FIELD_OUT_OF_RANGE", "waiver.id is not a submission finding")
        for item in matched:
            item.update(status="waived", waiver={key: waiver[key] for key in ("authorization", "expires_at")})
    result = review_checks.gates(root, report={**report, "findings": reviewed}, findings=extra, now=now)
    if result["dispatch"]["verdict"] != "pass":
        raise SubmitError("E_SUBMIT_OPEN_FINDING", str(result["dispatch"]["findings"]))
    if waiver is not None and _valid_waiver(waiver, now=now):
        return waiver["id"]
    return None


def _p2_requests(value: object) -> dict[str, dict[str, Any]]:
    if not isinstance(value, list):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", "p2_requests must be a list")
    requests = {}
    for item in value:
        item = _object(item, "p2 request")
        request = {field: _text(item.get(field), f"p2 request.{field}") for field in _P2_FIELDS}
        item_id = request["id"]
        if request["severity"] != "p2" or not review_debt.valid_due(request["due"]) or item_id in requests:
            raise SubmitError("E_FIELD_OUT_OF_RANGE", f"invalid or duplicate p2 request: {item_id}")
        if "finding_sha256" in item:
            request["finding_sha256"] = _text(item["finding_sha256"], "p2 request.finding_sha256")
        requests[item_id] = request
    return requests


def _handoff_key(submission: dict[str, Any], report_digest: str, requests: dict[str, dict[str, Any]]) -> str:
    artifact = _object(submission.get("artifact"), "artifact")
    return content_hash({"dispatch_id": _text(submission.get("dispatch_id"), "dispatch_id"),
                         "path": _text(artifact.get("path"), "artifact.path"),
                         "sha256": _text(artifact.get("sha256"), "artifact.sha256"),
                         "report_sha256": report_digest,
                         "rows": [requests[item_id] for item_id in sorted(requests)]})


def _handoff_notes(events: list[dict[str, Any]], key: str) -> dict[int, dict[str, Any]]:
    return {event["seq"]: event for event in events if event["type"] == "note.recorded"
            and event["actor"]["role"] == "worker" and event["payload"]["kind"] == _P2_NOTE
            and event["payload"]["text"] == key and event["object"] == {"kind": "note", "id": key}}


def _p2_acceptance(events: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    notes = _handoff_notes(events, key)
    return next((event for event in reversed(events) if event["type"] == "note.closed"
                 and event["actor"]["role"] == "supervisor"
                 and event["object"] == {"kind": "note", "id": key}
                 and event["payload"]["disposition"] == _P2_ACCEPTED
                 and event["payload"]["note_seq"] in notes
                 and event["cause_seq"] == event["payload"]["note_seq"]), None)


def _p2_rows_hash(rows: Iterable[dict[str, Any]]) -> str:
    return content_hash(sorted(rows, key=lambda row: row["id"]))


def _accepted_rows_hash(event: dict[str, Any]) -> str | None:
    try:
        commitment = json.loads(event["payload"]["reason"])
    except (ValueError, RecursionError):
        return None
    if isinstance(commitment, dict) and commitment.get("path") == review_debt.P2_PATH.as_posix():
        digest = commitment.get("rows_sha256")
        if isinstance(digest, str):
            return digest
    return None


def _landed_rows_match(landed: dict[str, dict[str, Any]], ids: Iterable[str], digest: str | None) -> bool:
    selected = set(ids)
    return (digest is not None and selected <= landed.keys()
            and _p2_rows_hash(landed[item_id] for item_id in selected) == digest)


def _p2_findings(submission: dict[str, Any], report: dict[str, Any]) -> dict[str, dict[str, Any]]:
    findings = {}
    for item in _findings(report["findings"]) + _findings(submission.get("findings", [])):
        if item["severity"] != "p2":
            continue
        row = review_debt.debt_row_from_finding(item)
        bound = {field: row[field] for field in (*_P2_IDENTITY, "severity")}
        bound["finding_sha256"] = content_hash(item)
        if row["id"] in findings and findings[row["id"]] != bound:
            raise SubmitError("E_FIELD_OUT_OF_RANGE", f"different p2 findings share id: {row['id']}")
        findings[row["id"]] = bound
    return findings


def _matching_p2_requests(
    submission: dict[str, Any], findings: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    requests = _p2_requests(submission.get("p2_requests", []))
    for item_id, request in requests.items():
        finding = findings.get(item_id)
        if (finding is None or any(request[field] != finding[field] for field in (*_P2_IDENTITY, "severity"))
                or request.get("finding_sha256", finding["finding_sha256"]) != finding["finding_sha256"]):
            raise SubmitError("E_FIELD_OUT_OF_RANGE", f"p2 request does not match finding: {item_id}")
        request["finding_sha256"] = finding["finding_sha256"]
    return requests


def _require_p2(
    root: Path, submission: dict[str, Any], events: list[dict[str, Any]], report: dict[str, Any],
    report_digest: str, waived_id: str | None, now: str,
) -> None:
    findings = _p2_findings(submission, report)
    requests = _matching_p2_requests(submission, findings)
    required = findings.keys() - {waived_id}
    required.difference_update(
        item["id"] for item in _findings(report["findings"])
        if item["severity"] == "p2" and item.get("status") == "waived" and _valid_waiver(item.get("waiver"), now=now)
    )
    if not required:
        return
    document = review_debt.p2_document(root)
    valid_debt = not review_debt.validate_p2(document)
    landed = {row["id"]: row for row in document["items"]} if valid_debt else {}
    required.difference_update(
        item_id for item_id, row in landed.items()
        if item_id in required and row["severity"] == "p2"
        and all(row[field] == findings[item_id][field] for field in _P2_IDENTITY)
        and row["status"] == "waived" and _valid_waiver(row.get("waiver"), now=now)
    )
    if required - requests.keys():
        raise SubmitError("E_FIELD_MISSING", f"p2 requests missing for {sorted(required - requests.keys())}")
    if not required:
        return
    accepted_requests = {item_id: requests[item_id] for item_id in required}
    accepted = _p2_acceptance(events, _handoff_key(submission, report_digest, accepted_requests))
    if accepted is None and required != requests.keys():
        accepted_requests = requests
        accepted = _p2_acceptance(events, _handoff_key(submission, report_digest, accepted_requests))
    if accepted is None or not valid_debt:
        raise SubmitError("E_SUBMIT_OPEN_FINDING", f"supervisor acceptance is missing from {review_debt.P2_PATH}")
    for item_id in sorted(required):
        row = landed.get(item_id, {})
        if (row.get("severity") != "p2" or row.get("status") in review_debt.CLEARED_STATUSES
                or any(row.get(field) != findings[item_id][field] for field in _P2_IDENTITY)):
            raise SubmitError("E_SUBMIT_OPEN_FINDING", f"p2 debt is missing, cleared, or changed: {item_id}")
    if not _landed_rows_match(landed, accepted_requests, _accepted_rows_hash(accepted)):
        raise SubmitError("E_SUBMIT_OPEN_FINDING", "p2 debt differs from supervisor acceptance")


def handoff_p2(root: str | Path, submission: dict[str, Any], *, actor: dict[str, str]) -> dict[str, Any]:
    """Record a worker handoff without granting permission to write the debt table."""
    if actor.get("role") != "worker":
        raise SubmitError("E_CAPABILITY", "p2 handoff requires worker")
    root = Path(root)
    store = Ledger(root)
    with store.locked():
        events = _events(store)
        axes = _axes(submission, code=False, events=events)
        worker_type, kind, stage = axes
        if stage == "discussion":
            raise SubmitError("E_FIELD_OUT_OF_RANGE", "discussion has no review handoff")
        artifact = _artifact(root, submission)
        report, report_digest, _ = _report(root, submission, kind, artifact)
        _receipt(submission, events, axes, artifact[1], report_digest=report_digest)
        requests = _matching_p2_requests(submission, _p2_findings(submission, report))
        if not requests:
            raise SubmitError("E_FIELD_MISSING", "p2_requests")
        key = _handoff_key(submission, report_digest, requests)
        notes = _handoff_notes(events, key)
        if notes:
            return next(iter(notes.values()))
        return worker_runtime.append_worker_event(store, worker_type, "note.recorded", actor,
                                                  {"kind": "note", "id": key}, {
            "note_id": key, "kind": _P2_NOTE, "affects_current": False, "text": key,
        }, locked=True)


def _land_p2_rows(root: Path, rows: list[dict[str, Any]]) -> None:
    document = review_debt.p2_document(root)
    if document is None and not review_debt.p2_path(root).exists():
        document = {"schema": review_debt.P2_SCHEMA, "items": []}
    if not isinstance(document, dict) or not isinstance(document.get("items"), list):
        raise SubmitError("E_SUBMIT_OPEN_FINDING", "p2 debt document is unreadable or malformed")
    pending = {row["id"]: row for row in rows}
    items = []
    for row in document["items"]:
        item_id = row.get("id") if isinstance(row, dict) else None
        original = pending.pop(item_id, None) if isinstance(item_id, str) else None
        if original is not None and row != original:
            raise SubmitError("E_SUBMIT_OPEN_FINDING", "p2 acceptance conflicts with a recorded debt")
        items.append(row)
    items.extend(pending[item_id] for item_id in sorted(pending))
    updated = {**document, "items": items}
    problems = review_debt.validate_p2(updated)
    if problems:
        raise SubmitError("E_SUBMIT_OPEN_FINDING", problems[0]["message"])
    if updated != document:
        try:
            review_debt._write_p2(root, updated)
        except OSError as exc:
            raise SubmitError("E_SUBMIT_OPEN_FINDING", str(exc)) from exc


def accept_p2(
    root: str | Path, submission: dict[str, Any], *, note_seq: int, rows: list[dict[str, Any]], actor: dict[str, str],
) -> dict[str, Any]:
    """Land supervisor-selected rows and close the matching handoff note."""
    if actor.get("role") != "supervisor":
        raise SubmitError("E_CAPABILITY", "p2 acceptance requires supervisor")
    if not isinstance(rows, list):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", "supervisor rows must be a list")
    selected = [{"status": "open", **_object(row, "supervisor row")} for row in rows]
    problems = review_debt.validate_p2({"schema": review_debt.P2_SCHEMA, "items": selected})
    if problems:
        raise SubmitError("E_FIELD_OUT_OF_RANGE", problems[0]["message"])
    root = Path(root)
    store = Ledger(root)
    with store.locked():
        events = _events(store)
        axes = _axes(submission, code=False, events=events)
        artifact = _artifact(root, submission)
        report, report_digest, _ = _report(root, submission, axes[1], artifact)
        _receipt(submission, events, axes, artifact[1], report_digest=report_digest)
        requests = _matching_p2_requests(submission, _p2_findings(submission, report))
        if (not requests or {row["id"] for row in selected} != requests.keys() or any(
            row["severity"] != "p2" or row["status"] in review_debt.CLEARED_STATUSES
            or any(row[field] != requests[row["id"]][field] for field in _P2_IDENTITY)
            for row in selected
        )):
            raise SubmitError("E_FIELD_OUT_OF_RANGE", "supervisor rows must match the handoff")
        key = _handoff_key(submission, report_digest, requests)
        if note_seq not in _handoff_notes(events, key):
            raise SubmitError("E_FIELD_OUT_OF_RANGE", "no matching p2 handoff note")
        rows_digest = _p2_rows_hash(selected)
        existing = _p2_acceptance(events, key)
        if existing is not None:
            if _accepted_rows_hash(existing) != rows_digest:
                raise SubmitError("E_FIELD_OUT_OF_RANGE", "supervisor rows differ from the recorded acceptance")
            document = review_debt.p2_document(root)
            if review_debt.validate_p2(document) or not _landed_rows_match(
                {row["id"]: row for row in document["items"]}, requests, rows_digest,
            ):
                raise SubmitError("E_SUBMIT_OPEN_FINDING", "p2 debt differs from supervisor acceptance")
            return existing
        reason = json.dumps({"path": review_debt.P2_PATH.as_posix(), "rows_sha256": rows_digest},
                            ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        payload = {"note_seq": note_seq, "disposition": _P2_ACCEPTED, "reason": reason}
        obj = {"kind": "note", "id": key}
        at = utc_now_ms()
        preview = {
            "v": 1, "seq": events[-1]["seq"] + 1, "event_id": "00000000-0000-0000-0000-000000000000",
            "type": "note.closed", "at": at, "actor": actor, "object": obj, "cause_seq": note_seq,
            "payload": payload, "prev_hash": events[-1]["hash"], "hash": "0" * 64,
        }
        if len(json.dumps(preview, ensure_ascii=False).encode("utf-8")) > MAX_PAYLOAD_BYTES:
            raise SubmitError("E_PAYLOAD_TOO_LARGE", "p2 acceptance event exceeds the ledger byte limit")
        _land_p2_rows(root, selected)
        return store.append("note.closed", actor, obj, payload, cause_seq=note_seq, locked=True, at=at)


def submit_gate(
    root: str | Path, submission: dict[str, Any], *, actor: dict[str, str], now: str | None = None,
) -> dict[str, Any]:
    """Evaluate a draft using the tool's authenticated actor and completed-stage context."""
    submission = _object(submission, "submission")
    root = Path(root)
    store = Ledger(root)
    events = _events(store)
    axes = _axes(submission, code=False, events=events)
    _, kind, stage = axes
    waiver = _waiver(submission, store, actor)
    artifact = _artifact(root, submission)
    if stage == "discussion":
        _receipt(submission, events, axes, artifact[1])
        return {"status": "submitted", "review": "not_applicable"}
    report, report_digest, report_path = _report(root, submission, kind, artifact)
    _receipt(submission, events, axes, artifact[1], report_digest=report_digest)
    now = utc_now_ms() if now is None else now
    waived_id = _gate_findings(root, submission, report, report_path, report_digest, events, now, waiver)
    _release_basis(report)
    _require_p2(root, submission, events, report, report_digest, waived_id, now)
    return {"status": "submitted", "review": "complete", "report_sha256": report_digest}


def sign(submission: dict[str, Any], *, by: str, at: str, capability_ref: str) -> dict[str, Any]:
    """Attach confirmation in the supervisor context without rereading the artifact."""
    reviewed = submission.get("review") == "complete"
    discussion = submission.get("stage") == "discussion" and submission.get("review") == "not_applicable"
    if submission.get("status") != "submitted" or not (reviewed or discussion):
        raise SubmitError("E_STAGE_SKIP", "only a submitted artifact can be signed")
    artifact = _object(submission.get("artifact"), "artifact")
    bound = {"artifact": {field: _text(artifact.get(field), f"artifact.{field}") for field in ("path", "sha256")}}
    if reviewed:
        bound["report_sha256"] = _text(submission.get("report_sha256"), "report_sha256")
    confirmation = {"by": _text(by, "by"), "at": _text(at, "at"),
                    "capability_ref": _text(capability_ref, "capability_ref"),
                    "submission_sha256": content_hash(bound)}
    if not review_schema.is_offset_time(at):
        raise SubmitError("E_FIELD_OUT_OF_RANGE", "confirmation.at")
    return {**submission, "confirmation": confirmation}


def register_submission(root: str | Path, submission: dict[str, Any], *, actor: dict[str, str]) -> dict[str, Any]:
    """Advance the in-memory lifecycle. Registry persistence is a separate authority."""
    if actor.get("role") != "supervisor":
        raise SubmitError("E_CAPABILITY", "registration requires supervisor")
    confirmation = submission.get("confirmation")
    if submission.get("status") != "submitted" or not isinstance(confirmation, dict):
        raise SubmitError("E_STAGE_SKIP", "submit and sign before registration")
    signed = sign(submission, by=confirmation.get("by"), at=confirmation.get("at"),
                  capability_ref=confirmation.get("capability_ref"))
    if signed["confirmation"] != confirmation or confirmation["by"] != actor.get("id"):
        raise SubmitError("E_CAPABILITY", "confirmation does not match authenticated signer")
    passed = submit_gate(root, submission, actor=actor)
    if passed["review"] != "complete":
        raise SubmitError("E_STAGE_SKIP", "registration requires the submitted review")
    if passed["report_sha256"] != submission.get("report_sha256"):
        raise SubmitError("E_REVIEW_RECORD_STALE", "registration requires the signed review bytes")
    return {**submission, "status": "registered"}


def _code_review_key(submission: dict[str, Any], artifact: tuple[str, str, int]) -> tuple[str, str, str, str]:
    dispatch_id = _text(submission.get("dispatch_id"), "dispatch_id")
    return f"code:{dispatch_id}", dispatch_id, artifact[0], artifact[1]


def _code_review_request(
    events: list[dict[str, Any]], review_id: str, dispatch_id: str, path: str, digest: str,
) -> dict[str, Any] | None:
    requests = (
        event for event in events
        if event["type"] == "review.requested" and event["actor"]["role"] == "supervisor"
        and event["object"].get("kind") == "review" and event["object"].get("id") == review_id
        and event["payload"]["review_id"] == review_id and event["payload"]["dispatch_id"] == dispatch_id
    )
    matched = None
    for event in requests:
        bound = event["payload"]["package"].get("artifact")
        bound_path = bound.get("path") if isinstance(bound, dict) else None
        if not isinstance(bound_path, str) or (bound_path.replace("\\", "/"), bound.get("sha256")) != (path, digest):
            raise SubmitError("E_STAGE_SKIP", "code review request is bound to a different artifact")
        matched = matched or event
    return matched


def register_code_review(root: str | Path, store: Ledger, submission: dict[str, Any], *, actor: dict[str, str],
                         events: list[dict[str, Any]], at: str, current: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Register against verified history while the caller holds the ledger lock."""
    history, axes = (events if current is None else current), _axes(submission, code=True)
    artifact = _artifact(Path(root), submission)
    review_id, dispatch_id, path, digest = _code_review_key(submission, artifact)
    request = _code_review_request(history, review_id, dispatch_id, path, digest)
    task = _bundle_task(root, artifact) if request is None else None
    _receipt(submission, history, axes, digest, first_submission=True, code_task=task)
    payload = {"review_id": review_id, "dispatch_id": dispatch_id, "package": {"artifact": {"path": path, "sha256": digest}},
               "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}}
    try:
        return request or store.append("review.requested", actor, {"kind": "review", "id": review_id}, payload, at=at, locked=True)
    except CapabilityError as exc:
        raise SubmitError("E_CAPABILITY", str(exc)) from exc


def begin_code_review(root: str | Path, submission: dict[str, Any], *, actor: dict[str, str], at: str | None = None) -> dict[str, Any]:
    if actor.get("role") != "supervisor":
        raise SubmitError("E_CAPABILITY", "starting code review requires supervisor")
    if submission.get("status") != "completed" or any(submission.get(field) is not None for field in ("report_path", "report")):
        raise SubmitError("E_STAGE_SKIP", "reviewing must follow code completion")
    store = Ledger(root)
    with store.locked():
        request = register_code_review(root, store, submission, actor=actor, events=_events(store), at=utc_now_ms() if at is None else at)
    return {"status": "reviewing", "review_id": request["payload"]["review_id"]}


def accepted_task_payload(task_id: str, **fields: Any) -> dict[str, Any]:
    try: return closure_policy.task_accepted_payload(task_id, **fields)
    except closure_policy.PolicyError as exc: raise SubmitError(exc.code, exc.detail) from exc


def verify_cross_dispatch_prior(
    root: str | Path, task: str, *, dispatch_id: str, artifact: str | None = None,
    submission: Mapping[str, Any] | None = None, report: Mapping[str, Any] | None = None,
    prior_review: str | None = None, prior: Mapping[str, Any] | None = None,
) -> dict[str, Any] | None:
    try:
        return cross_dispatch_prior.verify_prior_continuity(
            root, task, dispatch_id=dispatch_id, artifact=artifact,
            submission=submission, report=report, prior_review=prior_review, prior=prior,
        )
    except cross_dispatch_prior.PriorError as exc:
        raise SubmitError(exc.code, exc.detail) from exc


def recheck_cross_dispatch_prior(
    root: str | Path, task: str, *, dispatch_id: str,
    expected_prior: Mapping[str, Any] | None, report: Mapping[str, Any] | None = None,
    artifact: str | None = None,
) -> dict[str, Any] | None:
    try:
        return cross_dispatch_prior.recheck_prior_at_commit(
            root, task, dispatch_id=dispatch_id, expected_prior=expected_prior,
            report=report, artifact=artifact,
        )
    except cross_dispatch_prior.PriorError as exc:
        raise SubmitError(exc.code, exc.detail) from exc


def accept_code(root: str | Path, submission: dict[str, Any], *, actor: dict[str, str]) -> dict[str, Any]:
    submission = _object(submission, "submission")
    axes = _axes(submission, code=True)
    root_path = Path(root)
    artifact = _artifact(root_path, submission)
    store = Ledger(root_path)
    events = _events(store)
    if submission.get("status") is None and submission.get("report_path") is None:
        _receipt(submission, events, axes, artifact[1], first_submission=True)
        return {"status": "completed"}
    if actor.get("role") != "supervisor":
        raise SubmitError("E_CAPABILITY", "code acceptance requires supervisor")
    request = _code_review_request(events, *_code_review_key(submission, artifact))
    if request is None:
        raise SubmitError("E_STAGE_SKIP", "code acceptance requires a supervisor review request")
    task = "/".join(artifact[0].split("/")[1:-1])
    dispatch_id = request["payload"]["dispatch_id"]
    if submission.get("report_path") is not None:
        _receipt(submission, events, axes, artifact[1], code_task=task)
    report, report_digest, _ = _report(root_path, submission, "code", artifact, dispatch=dispatch_id)
    _release_basis(report)
    _check_receipt_report(submission["receipt"], report_digest)
    raw_drawing = _waiver_input_bytes(root_path, f"drawings/{task.split('/', 1)[0]}.md")
    doc = drawing_parse.parse_document_bytes(raw_drawing) if raw_drawing is not None else (None, [])
    drawing_block = doc[0] if not doc[1] else None
    enforce_prior = cross_dispatch_prior.should_enforce_for_submission(
        root_path, task, dispatch_id, drawing_block=drawing_block, submission=submission,
    )
    verified_prior: dict[str, Any] | None = None
    if enforce_prior:
        try:
            verified_prior = cross_dispatch_prior._verify_prior_with_events(
                root_path, task, dispatch_id=dispatch_id, events=events,
                artifact=artifact[0], submission=submission, report=report,
            )
        except cross_dispatch_prior.PriorError as exc:
            raise SubmitError(exc.code, exc.detail) from exc
    try:
        basis = closure_policy.resolve_acceptance_basis(
            submission, events, task=task, dispatch_id=dispatch_id,
            receipt_sha256=content_hash(submission["receipt"]),
            drawing_block=drawing_block, drawing_hash_fn=drawing_schema.drawing_hash,
        )
    except closure_policy.PolicyError as exc:
        raise SubmitError(exc.code, exc.detail) from exc
    if enforce_prior:
        with store.locked():
            recheck_cross_dispatch_prior(
                root_path, task, dispatch_id=dispatch_id,
                expected_prior=verified_prior, report=report, artifact=artifact[0],
            )
    result: dict[str, Any] = {"status": "accepted", "report_sha256": report_digest}
    if basis is not None:
        result["basis"] = basis
    if verified_prior is not None:
        result["prior"] = verified_prior
    return result
