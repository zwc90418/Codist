"""Worker receipts and verification of evidence bound to a completed run."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from hashlib import sha256
from typing import Any

from . import supervisor_reconcile
from .canonical import canonical_bytes, content_hash, sha256_hex

SCHEMA = "codist/worker-receipt@1"
_FIELDS = ("schema", "worker_type", "artifact", "stage", "review", "gates", "propose", "config", "budget", "at", "by")
_CONFIG_INPUTS = ("group_id", "prompt_sha256", "worker_md_sha256")
_BUDGET_FIELDS = ("started_at", "ended_at", "duration_s")
_SEVERITIES = ("P0", "P1", "P2", "P3")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_EXIT_COL, _ACTUAL_KEY, _ACTUAL_EXIT = re.compile(r"(-?\d+)"), re.compile(r"actual_exit\s*:", re.I), re.compile(r"actual_exit:\s*(-?\d+)")
_GATE_OUT, _GATE_SHA, _GATE_EXIT = re.compile(r"\bout=(run/[^\s|]+\.out)\b"), re.compile(r"\bsha256=([0-9a-f]{64})\b"), re.compile(r"\bexit=(-?\d+)\b")


def terminal_evidence(read, requested, started, ended):
    payload = requested["payload"]
    did, run_id = payload["dispatch_id"], payload["runner"]["run_id"]
    if not started or started["payload"].get("runner") != payload["runner"] or (
            started["payload"]["prompt_sha256"] != payload["prompt"]["sha256"]):
        raise ValueError("requested and started do not bind the same worker run")
    if sha256_hex(read(payload["prompt"]["path"])) != payload["prompt"]["sha256"]:
        raise ValueError("prompt bytes differ from dispatch.requested")
    excerpt = ended["payload"]["excerpt"]
    path = f"run/inbox/{run_id}.done.json"
    raw = read(path)
    if (excerpt.get("envelope_path"), excerpt.get("envelope_sha256")) != (path, sha256_hex(raw)):
        raise ValueError("terminal envelope bytes differ from dispatch.ended")
    envelope = supervisor_reconcile.parse_done_envelope(raw, expected_run_id=run_id, expected_dispatch_id=did)
    if not envelope["report_path"] or not envelope["receipt_path"]:
        raise ValueError("; ".join(envelope.get("notes", ())) or "missing same-dispatch report or submit receipt")
    base = f"run/workers/{run_id}"
    report_path = envelope["report_path"]
    if envelope["receipt_path"] != f"{base}/receipt.json":
        raise ValueError("evidence paths are not scoped to this run")
    audit, receipt, report = (read(f"{base}/denylist.json", 1024 * 1024), read(envelope["receipt_path"]), read(report_path))
    if envelope.get("evidence") != {key: sha256_hex(data) for key, data in zip(("audit", "receipt", "report"), (audit, receipt, report))}:
        raise ValueError("worker evidence hashes do not match")
    audit = json.loads(audit)
    if audit.get("changes") != [] or audit.get("errors") != [] or not audit.get("checked"):
        raise ValueError("worker denylist audit is not green")
    return path, base, report_path, json.loads(receipt), envelope["evidence"]["report"]


def gate_receipts(run_dir, gates):
    path = run_dir / "gate-results.json"
    if not path.exists():
        return []
    if path.is_symlink() or path.is_junction() or path.stat().st_size > 65536:
        raise ValueError("unsafe gate results")
    rows = json.loads(path.read_bytes())
    if not isinstance(rows, list) or len(rows) != len(gates):
        raise ValueError("gate result count differs from registered steps")
    receipts = []
    for gate, row in zip(gates, rows, strict=True):
        if row["cmd"] != gate["cmd"] or type(row["exit_code"]) is not int:
            raise ValueError(f"missing or non-matching gate: {gate['cmd']}")
        output = run_dir / row["output"]
        if (not output.is_relative_to(run_dir) or output.resolve(strict=True) != output
                or not output.is_file() or output.stat().st_size > 16 * 1024 * 1024):
            raise ValueError("unsafe gate output")
        receipts.append({"cmd": row["cmd"], "exit_code": row["exit_code"], "output_sha256": sha256_hex(output.read_bytes())})
    return receipts


def verify_ledger_append(store, events, target, prior_fingerprint):
    after = store.verified_events()
    if after[:len(events)] != events or len(after) == len(events):
        return False
    drawing_id, _, task_id = (target or "").partition("/")
    for row in after[len(events):]:
        if row["type"] == "note.recorded":
            continue
        data = row["payload"]
        if (row["type"] != "proposal.raised" or not task_id or data.get("drawing_id") != drawing_id
                or data.get("task_id") not in (task_id, target)):
            return False
    if not store._read_head() or store.verify() != len(after):
        return False
    suffix = b"".join(canonical_bytes(row) + b"\n" for row in after[len(events):])
    digest = sha256()
    with store.path.open("rb") as handle:
        remaining = os.fstat(handle.fileno()).st_size - len(suffix)
        if remaining < 0:
            return False
        while remaining and (chunk := handle.read(min(remaining, 65536))):
            digest.update(chunk)
            remaining -= len(chunk)
        return (remaining == 0 and (prior_fingerprint or "file:" + sha256(b"").hexdigest()) == "file:" + digest.hexdigest()
                and handle.read(len(suffix) + 1) == suffix)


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


def code_receipt(report: dict, report_sha256: str, gates: list, proposals: list, *,
                 requested: dict, started: dict, ended_at: str) -> bytes:
    """Build a receipt from actual report bytes and supervisor-issued start facts."""
    payload = _event_payload(started, "dispatch.started")
    request = _event_payload(requested, "dispatch.requested")
    source = report["input"]["artifact"]
    config = dict(group_id=payload["group_id"], prompt_sha256=payload["prompt_sha256"], worker_md_sha256=None)
    findings = report["findings"]
    receipt = {"schema": SCHEMA, "worker_type": "code", "stage": request["stage"], "by": "codist.worker",
               "artifact": {"kind": source["kind"], "id": source["id"], "rev": source["rev"], "hash": source["sha256"]},
               "review": {"report_sha256": report_sha256, "conclusion": report["conclusion"],
                          "counts": {level: sum(row["severity"] == level for row in findings) for level in _SEVERITIES},
                          "handoff": [row["id"] for row in findings if row["severity"] == "P2"]},
               "gates": gates, "propose": proposals, "config": config | {"config_digest": content_hash(config)},
               "at": ended_at, "budget": {"started_at": started["at"], "ended_at": ended_at,
                                          "duration_s": _duration(started["at"], ended_at)}}
    check_receipt(receipt, requested, started)
    return canonical_bytes(receipt)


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


def _out_actual_exit(raw):
    exits = []
    for line in raw.decode("utf-8", errors="replace").lstrip("\ufeff").splitlines():
        if not (stripped := line.strip()): break
        if _ACTUAL_KEY.match(stripped): exits.append(int(match.group(1)) if (match := _ACTUAL_EXIT.fullmatch(stripped)) else None)
    return exits[0] if len(exits) == 1 else None


def _parse_red_records(root, target, gate, *, read=None):
    read = read or (lambda rel, limit=65536: (root / rel).read_bytes())
    report_recs, log_recs, base, gate_id, expect = [], [], f"dispatch/{target}", gate["id"], gate["expect_exit"]
    id_pat = re.compile(rf"(?<![A-Za-z0-9]){re.escape(gate_id)}(?![A-Za-z0-9])")
    if (root / base / "report.md").exists():
        for line in read(f"{base}/report.md", 1024 * 1024).decode("utf-8", errors="replace").splitlines():
            if "|" not in line: continue
            cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
            if len(cells) >= 4 and cells[0] == gate_id:
                out_rel, m_code, m_sha = cells[1], _EXIT_COL.match(cells[2]), _SHA256.fullmatch(cells[3])
                if not (out_rel.startswith("run/") and out_rel.endswith(".out") and m_code and m_sha): return None, None, f"malformed report.md red evidence row for {gate_id}"
                report_recs.append((out_rel, m_sha.group(0), int(m_code.group(1))))
    report_outs = {out_rel for out_rel, _, _ in report_recs}
    if (root / base / "run" / "gates.log").exists():
        for line in read(f"{base}/run/gates.log", 1024 * 1024).decode("utf-8", errors="replace").splitlines():
            parts = [part.strip() for part in line.split("|")]
            if not parts or not parts[0] or parts[0].upper() == "ANNOTATION": continue
            m_out, m_sha, m_exit = _GATE_OUT.search(line), _GATE_SHA.search(line), _GATE_EXIT.search(line)
            if not (m_out and m_sha and m_exit): continue
            out_rel, sha, code = m_out.group(1), m_sha.group(1), int(m_exit.group(1))
            if id_pat.search(out_rel) or out_rel in report_outs or (len(parts) >= 3 and parts[2] == gate["cmd"] and code == expect): log_recs.append((out_rel, sha, code))
    return report_recs, log_recs, None


def _verify_red_evidence(root, target, gate, artifact, receipt_gate, *, read=None):
    read = read or (lambda rel, limit=65536: (root / rel).read_bytes())
    gate_id, expect = gate["id"], gate["expect_exit"]
    if expect == 0: return None, f"red step {gate_id} requires non-zero expect_exit"
    if not isinstance(receipt_gate, dict) or receipt_gate.get("cmd") != gate["cmd"] or type(receipt_gate.get("exit_code")) is not int or receipt_gate["exit_code"] != expect: return None, f"missing or mismatched worker receipt entry for red gate {gate_id}"
    try: report_recs, log_recs, err = _parse_red_records(root, target, gate, read=read)
    except (ValueError, OSError) as exc: return None, str(exc)
    if err or not report_recs or not log_recs: return None, err or f"missing historical failure record for {gate_id} in {'report.md' if not report_recs else 'gates.log'}"
    if any(code != expect for _, _, code in report_recs + log_recs): return None, f"red evidence exit code mismatch for {gate_id}"
    unique = {(out_rel, sha) for out_rel, sha, _ in report_recs + log_recs}
    if len(unique) != 1: return None, f"conflicting red evidence records for {gate_id}"
    (out_rel, sha), = unique; full_rel = f"dispatch/{target}/{out_rel}"
    try: raw = read(full_rel, 16 * 1024 * 1024)
    except (ValueError, OSError): return None, f"missing or unreadable red evidence file: {full_rel}"
    if sha256_hex(raw) != sha: return None, f"red evidence hash mismatch for {full_rel}"
    if receipt_gate.get("output_sha256") != sha: return None, f"red evidence hash differs from worker receipt for {gate_id}"
    if (actual := _out_actual_exit(raw)) is None or actual == 0 or actual != expect: return None, f"red evidence {full_rel} actual_exit {actual} invalid (expected {expect})"
    changed = json.loads(read(artifact, 1024 * 1024)).get("changed", ())
    impl = [rel for rel in changed if not rel.startswith("tests/")] or list(changed)
    impl_mtime = min((root / rel).stat().st_mtime_ns for rel in impl) if impl else (root / artifact).stat().st_mtime_ns
    return (None, f"red evidence {full_rel} is not older than implementation") if (root / full_rel).stat().st_mtime_ns >= impl_mtime else ((full_rel, sha), None)
