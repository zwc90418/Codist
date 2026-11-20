"""Pure validation and serialization for codist/worker-receipt@1."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from .canonical import canonical_bytes, content_hash

SCHEMA = "codist/worker-receipt@1"
_FIELDS = ("schema", "worker_type", "artifact", "stage", "review", "gates", "propose", "config", "budget", "at", "by")
_CONFIG_INPUTS = ("group_id", "prompt_sha256", "worker_md_sha256")
_BUDGET_FIELDS = ("started_at", "ended_at", "duration_s")
_SEVERITIES = ("P0", "P1", "P2", "P3")
_SHA256 = re.compile(r"[0-9a-f]{64}")


class ReceiptError(ValueError):
    def __init__(self, code: str, *keys: str) -> None:
        self.code = code
        self.keys = tuple(sorted(keys))
        super().__init__(f"{code}: {', '.join(self.keys)}")


def _object(value: object, path: str) -> dict[str, Any]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ReceiptError("E_TYPE_MISMATCH", path)
    return value


def _fields(value: object, path: str, expected: tuple[str, ...]) -> dict[str, Any]:
    result = _object(value, path or "receipt")
    missing = set(expected) - result.keys()
    unknown = result.keys() - set(expected)
    if missing:
        raise ReceiptError("E_FIELD_MISSING", *(f"{path}{key}" for key in missing))
    if unknown:
        raise ReceiptError("E_FIELD_UNKNOWN", *(f"{path}{key}" for key in unknown))
    return result


def _text(value: object, key: str) -> str:
    if not isinstance(value, str):
        raise ReceiptError("E_TYPE_MISMATCH", key)
    if not value.strip():
        raise ReceiptError("E_FIELD_OUT_OF_RANGE", key)
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ReceiptError("E_FIELD_OUT_OF_RANGE", key) from exc
    return value


def _choice(value: object, key: str, choices: tuple[str, ...]) -> None:
    if _text(value, key) not in choices:
        raise ReceiptError("E_FIELD_OUT_OF_RANGE", key)


def _sha256(value: object, key: str) -> None:
    if not _SHA256.fullmatch(_text(value, key)):
        raise ReceiptError("E_FIELD_OUT_OF_RANGE", key)


def _integer(value: object, key: str, minimum: int | None = None) -> None:
    if type(value) is not int:
        raise ReceiptError("E_TYPE_MISMATCH", key)
    if minimum is not None and value < minimum:
        raise ReceiptError("E_FIELD_OUT_OF_RANGE", key)


def _array(value: object, key: str) -> list[Any]:
    if not isinstance(value, list):
        raise ReceiptError("E_TYPE_MISMATCH", key)
    return value


def _check_review(value: object, worker_type: str, artifact_kind: str, stage: str) -> None:
    if worker_type == "requirements" and artifact_kind == "reqdiscuss":
        _choice(value, "review", ("not_applicable",) if stage == "discussion" else ())
        return
    if isinstance(value, str):
        _choice(value, "review", ("pending",) if worker_type == "code" else ())
        return
    review = _fields(value, "review.", ("report_sha256", "conclusion", "counts", "handoff"))
    _sha256(review["report_sha256"], "review.report_sha256")
    _choice(review["conclusion"], "review.conclusion", ("pass", "pass-with-notes", "fail"))
    counts = _fields(review["counts"], "review.counts.", _SEVERITIES)
    for severity in _SEVERITIES:
        _integer(counts[severity], f"review.counts.{severity}", 0)
    for index, item in enumerate(_array(review["handoff"], "review.handoff")):
        _text(item, f"review.handoff.{index}")


def _duration(started_at: object, ended_at: object) -> float:
    def parse(value: object, key: str) -> datetime:
        text = _text(value, key)
        try:
            moment = datetime.fromisoformat(text)
        except ValueError as exc:
            raise ReceiptError("E_FIELD_OUT_OF_RANGE", key) from exc
        if moment.utcoffset() is None:
            raise ReceiptError("E_FIELD_OUT_OF_RANGE", key)
        return moment

    elapsed = (parse(ended_at, "budget.ended_at") - parse(started_at, "budget.started_at")).total_seconds()
    if elapsed < 0:
        raise ReceiptError("E_FIELD_OUT_OF_RANGE", "budget.ended_at")
    return elapsed


def _event_payload(event: object, event_type: str) -> dict[str, Any]:
    envelope = _object(event, event_type)
    if envelope.get("type") != event_type:
        raise ReceiptError("E_FIELD_OUT_OF_RANGE", f"{event_type}.type")
    payload = _object(envelope.get("payload"), f"{event_type}.payload")
    _text(payload.get("dispatch_id"), f"{event_type}.payload.dispatch_id")
    return payload


def _event_times(started: dict, ended: dict, *, dispatch_id: str | None = None) -> dict[str, Any]:
    first = _event_payload(started, "dispatch.started")
    last = _event_payload(ended, "dispatch.ended")
    if first["dispatch_id"] != last["dispatch_id"] or (
        dispatch_id is not None and first["dispatch_id"] != dispatch_id
    ):
        raise ReceiptError("E_RECEIPT_DISPATCH_MISMATCH", "dispatch_id")
    started_at, ended_at = started.get("at"), ended.get("at")
    return {"started_at": started_at, "ended_at": ended_at, "duration_s": _duration(started_at, ended_at)}


def check_receipt(receipt: object, requested: object = None, started: object = None) -> None:
    """Check the closed JSON shape and optionally bind it to dispatch events."""
    value = _fields(receipt, "", _FIELDS)
    _choice(value["schema"], "schema", (SCHEMA,))
    worker_type = _text(value["worker_type"], "worker_type")
    stage = _text(value["stage"], "stage")
    _text(value["by"], "by")
    artifact = _fields(value["artifact"], "artifact.", ("kind", "id", "rev", "hash"))
    kind = _text(artifact["kind"], "artifact.kind")
    _text(artifact["id"], "artifact.id")
    _integer(artifact["rev"], "artifact.rev", 1)
    _sha256(artifact["hash"], "artifact.hash")
    _check_review(value["review"], worker_type, kind, stage)

    for index, item in enumerate(_array(value["gates"], "gates")):
        path = f"gates.{index}."
        gate = _fields(item, path, ("cmd", "exit_code", "output_sha256"))
        _text(gate["cmd"], path + "cmd")
        _integer(gate["exit_code"], path + "exit_code")
        _sha256(gate["output_sha256"], path + "output_sha256")
    for index, item in enumerate(_array(value["propose"], "propose")):
        path = f"propose.{index}."
        proposal = _fields(item, path, ("kind", "reason"))
        _choice(proposal["kind"], path + "kind", ("repair", "fix-only", "continue"))
        _text(proposal["reason"], path + "reason")

    config = _fields(value["config"], "config.", (*_CONFIG_INPUTS, "config_digest"))
    _text(config["group_id"], "config.group_id")
    _sha256(config["prompt_sha256"], "config.prompt_sha256")
    if config["worker_md_sha256"] is not None:
        _sha256(config["worker_md_sha256"], "config.worker_md_sha256")
    digest = _text(config["config_digest"], "config.config_digest")
    started_payload = {} if started is None else _event_payload(started, "dispatch.started")
    requested_payload = {}
    if requested is not None:
        requested_payload = _event_payload(requested, "dispatch.requested")
        if "group_id" in started_payload:
            plan_digest = started_payload.get("config_digest")
            if not plan_digest or plan_digest != requested_payload.get("config_digest"):
                raise ReceiptError("E_RECEIPT_CONFIG_MISMATCH", "dispatch.started.payload.config_digest")
        elif digest != _text(requested_payload.get("config_digest"), "dispatch.requested.payload.config_digest"):
            raise ReceiptError("E_RECEIPT_CONFIG_MISMATCH", "config.config_digest")
        axes = {"worker_type": worker_type, "artifact_kind": kind, "stage": stage}
        mismatched = [key for key, expected in axes.items() if requested_payload.get(key) != expected]
        if mismatched:
            raise ReceiptError("E_RECEIPT_DISPATCH_MISMATCH", *mismatched)
    if digest != content_hash({key: config[key] for key in _CONFIG_INPUTS}):
        raise ReceiptError("E_RECEIPT_CONFIG_MISMATCH", "config.config_digest")
    if started is not None:
        _check_started_config(config, started_payload, requested_payload)

    budget = _fields(value["budget"], "budget.", _BUDGET_FIELDS)
    elapsed = _duration(budget["started_at"], budget["ended_at"])
    if type(budget["duration_s"]) not in (int, float):
        raise ReceiptError("E_TYPE_MISMATCH", "budget.duration_s")
    if budget["duration_s"] != elapsed:
        raise ReceiptError("E_RECEIPT_TIME_MISMATCH", "budget.duration_s")
    if _text(value["at"], "at") != budget["ended_at"]:
        raise ReceiptError("E_RECEIPT_TIME_MISMATCH", "at")


def _check_event_times(receipt: dict, budget: dict) -> None:
    mismatched = [f"budget.{key}" for key in _BUDGET_FIELDS if receipt["budget"][key] != budget[key]]
    if mismatched:
        raise ReceiptError("E_RECEIPT_TIME_MISMATCH", *mismatched)


def _check_started_config(config: dict, started_payload: dict, requested_payload: dict) -> None:
    if "worker_md_sha256" in started_payload:
        worker_md_sha256 = started_payload["worker_md_sha256"]
    else:
        worker_md = requested_payload.get("worker_md")
        worker_md_sha256 = (
            None if worker_md is None else _object(worker_md, "dispatch.requested.payload.worker_md").get("sha256")
        )
    actual = {"prompt_sha256": started_payload.get("prompt_sha256"), "worker_md_sha256": worker_md_sha256}
    if "group_id" in started_payload:
        actual["group_id"] = started_payload["group_id"]
    mismatched = [f"config.{key}" for key, value in actual.items() if config[key] != value]
    if mismatched:
        raise ReceiptError("E_RECEIPT_CONFIG_MISMATCH", *mismatched)


def serialize(receipt: object, *, started: dict, ended: dict) -> bytes:
    """Build canonical bytes with the original envelope times and elapsed seconds."""
    value = dict(_object(receipt, "receipt"))
    budget = _event_times(started, ended)
    value.setdefault("at", budget["ended_at"])
    value.setdefault("budget", budget)
    check_receipt(value)
    _check_event_times(value, budget)
    value["budget"] = budget
    return canonical_bytes(value)


def require_receipt_for_submit(submission: object, requested: object) -> None:
    """Raise on refusal. The caller supplies verified started/ended and first-submission context."""
    request = _object(submission, "submission")
    if "receipt" not in request or request["receipt"] is None:
        raise ReceiptError("E_FIELD_MISSING", "receipt")
    receipt = request["receipt"]
    dispatch = _event_payload(requested, "dispatch.requested")
    started = request.get("started")
    check_receipt(receipt, requested, started)
    if receipt["review"] == "pending" and request.get("first_submission") is not True:
        raise ReceiptError("E_FIELD_OUT_OF_RANGE", "review")
    budget = _event_times(started, request.get("ended"), dispatch_id=dispatch["dispatch_id"])
    _check_event_times(receipt, budget)
