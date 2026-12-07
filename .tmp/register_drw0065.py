"""Register DRW-0065 rev1 through the official leased signing transaction.

The first-pin review must be an independent full-scope baseline.  Windows
read-sharing seals keep the actual candidate and report bytes immutable while
the official in-lock gate runs; no global function replacement, mutable temporary
report, or legacy-placeholder fallback is used.
"""

from __future__ import annotations

import builtins
import ctypes
import hashlib
import json
import os
import re
import struct
import sys
import tempfile
from collections import Counter
from contextlib import ExitStack, contextmanager
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from codist import clock, drawing, drawing_arch_pin, drawing_rituals, dry_run, grant, ledger_time_view, ownership, review_placeholder, review_record_gate, review_rubric, review_schema, review_store, supervisor_queue
from codist.ledger_store import Ledger
from codist.review_record_gate import drawing_review_pins
from codist.supervisor_lease import LeaseStore, caller_from_env
from read_drw0065_material import PREFIX as READ_RECEIPT_PREFIX

DRAWING_ID = "DRW-0065"
REVISION = 1
IDENTITY = {"kind": "drawing", "id": DRAWING_ID, "revision": REVISION}
CAPABILITY = "operator@2026-12-06T05:05-05:00:m10-remediation-v3#DRW-0065.rev1:design confirmation"
REVIEW_PATH = "reviews/DRW-0065.rev1.review.json"
LEGALIZATION_REPORT_PATH = "reviews/PRD-0001.rev54.legalization-baseline.json"
LEGALIZATION_BINDING_PATH = "dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-binding.json"
LEGALIZATION_HOST = ".tmp/run_prd_rev54_baseline_legalization.py"
CARBON_HOST = ".tmp/run_agy_review_evidence.py"
REVIEW_HOST = ".tmp/run_drw0065_review.py"
LEGALIZATION_MODULES = (
    ".tmp/read_drw0065_material.py",
    ".tmp/append_prd_rev54_legalization_override.py",
    ".tmp/read_prd_rev54_material.py",
    CARBON_HOST,
    LEGALIZATION_HOST,
)
LEGALIZATION_SOURCES = (
    ".tmp/register_drw0065.py",
    *LEGALIZATION_MODULES,
    ".tmp/test_prd_rev54_legalization.py",
)
FIRST_PIN_EXTRA_MODULES = (
    ".tmp/drw0065_host_identity.py",
    ".tmp/drw0065_protected_snapshot.py",
    ".tmp/check_drw0065_host_scan.py",
    ".tmp/run_drw0065_bootstrap_with_snapshot.py",
    ".tmp/build_drw0065_review_prompt.py",
    ".tmp/build_drw0065_review_prompt_supplement.py",
    REVIEW_HOST,
)
FIRST_PIN_MODULES = (*LEGALIZATION_MODULES, *FIRST_PIN_EXTRA_MODULES)
FIRST_PIN_SOURCES = (*LEGALIZATION_SOURCES, *FIRST_PIN_EXTRA_MODULES)
REVIEW = ROOT / REVIEW_PATH
CANDIDATE_PATH = "drawings/DRW-0065.md"
CANDIDATE = ROOT / CANDIDATE_PATH
RECEIPT = ROOT / "dispatch/DRW-0065/registration-receipt.json"
DRY_RUN_PROMPT = "dispatch/DRW-0065/dry-run-prompt.md"
DRY_RUN_ANSWER = "dispatch/DRW-0065/dry-run-answer.json"
DRY_RUN_BINDING = "dispatch/DRW-0065/dry-run-candidate-binding.json"
REVIEW_BINDING = "dispatch/DRW-0065/review-binding-receipt.json"
REVIEW_PROMPT = "dispatch/DRW-0065/review-prompt.md"
REVIEW_ANSWER = "dispatch/DRW-0065/review-answer.json"
REVIEW_ATTEMPT_DIR = "dispatch/DRW-0065"
REVIEW_HELPER = ".tmp/read_drw0065_material.py"
AUTHOR_LOGS = (
    "dispatch/M10/REMEDIATION-V3/drw0065-route-a-repair-r1.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-review-r1-repair.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r9-repair.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-r9-followup.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r10-repair.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-author-chain-r11.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-author-chain-r12.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-dry-run-r13.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-legalization-r17.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-legalization-audit-r18.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-legalization-evidence-r19.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-carbon-review-r20.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-carbon-stream-r21.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-carbon-line-map-r22.log",
    "dispatch/M10/REMEDIATION-V3/drw0065-carbon-multipart-r23.log",
)
PRD_BASELINE_BUDGET_S = 5400
REVIEW_BUDGET_S = 5400
CARBON_MODEL = "gemini-4-carbon-high"
CARBON_SANDBOX = "plan/terminal-sandbox/always-proceed"
REVIEW_VERDICTS = ("clear", "conflict")
REVIEW_ANSWER_FIELDS = {"request_hash", "findings", "conclusion", "brief", "rubric", "materials_read", "requirements", "acceptance"}
SESSION_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
EVIDENCE_LOCATION = re.compile(r"([^:\s]+):([1-9][0-9]{0,8})(?:-([1-9][0-9]{0,8}))?")
REVIEW_DRY_RUN_BINDING_FIELD = "dry_run_binding_sha256: "
MANIFEST_DIGEST_FIELD = "material_manifest_sha256: "
MATERIAL_HEADER = "## 材料清单\n"
TERMINAL_ESCAPE = re.compile(
    rb"\x1b(?:"
    rb"\[[0-?]*[ -/]*[@-~]"                 # CSI
    rb"|\][^\x07\x1b\r\n]*(?:\x07|\x1b\\)"  # OSC ending in BEL or ST
    rb"|[PX^_][^\x1b\r\n]*\x1b\\"            # DCS, SOS, PM, APC ending in ST
    rb"|[ -/]+[0-~]"                        # ESC with intermediate bytes
    rb"|(?![\[\]PX^_])[0-~]"                # Two-byte ESC, excluding string/CSI introducers
    rb")"
)
TERMINAL_HIDDEN_BYTES = bytes(byte for byte in range(0x20) if byte not in b"\t\n\r") + b"\x7f"
READ_INSTRUCTIONS = """必须用 `.tmp/read_drw0065_material.py` 通读清单，宿主只认工具输出回执。
小文件用 `python -B -X utf8 .tmp/read_drw0065_material.py --batch <path1> <path2>`，每批原始字节合计至多 8192。
大文件用 `python -B -X utf8 .tmp/read_drw0065_material.py --path <path> --offset 0 --limit 8192`。
单段原始字节的硬上限为 8192，helper 拒绝更大的 `--limit`。下一段以实际回执的 end 为 offset，读到 end=total 为止。
不要在回答中生成回执，不要将命令输出重定向。若可用 `py`，用 `py -B -X utf8` 替换解释器。
"""
MATERIAL_PATHS = [
    "AGENTS.md",
    "docs/roles/WORKER.md",
    "docs/roles/SUPERVISOR.md",
    "docs/roles/REVIEWER.md",
    "docs/REMEDIATION-PLAN-V2.md",
    "docs/REMEDIATION-EXECUTION-V3.md",
    "reqdiscuss/codist/2026-12-06-remediation-v3.md",
    "reqdiscuss/codist/coverage.json",
    "reqdiscuss/codist/claims.json",
    "prd/PRD-0001.md",
    "arch/ARCH-0001.md",
    "docs/plan.milestones.json",
    "drawings/DRW-0064.md",
    CANDIDATE_PATH,
    "dispatch/M10/operator-authorizations.md",
    "dispatch/M10/defect-log.md",
    "dispatch/M10/HANDOFF-SUPERVISOR-r5.md",
    "dispatch/M10/status.md",
    "dispatch/M10/REMEDIATION-V3/status.md",
    "dispatch/M10/design-m10c-foundation.md",
    "dispatch/M10/investigation-t01-repair-recurrence.md",
    "dispatch/DRW-0064/T01/adjudication-r2.md",
    "dispatch/DRW-0065/dry-run-gap-closure.md",
    "dispatch/DRW-0065/upstream-evidence.json",
    ".tmp/remediation_v3_bootstrap.py",
    ".tmp/run_drw0065_bootstrap_with_snapshot.py",
    ".tmp/test_drw0065_bootstrap_snapshot.py",
    ".tmp/drw0065_host_identity.py",
    ".tmp/drw0065_protected_snapshot.py",
    "dispatch/DRW-0065/protected-scan-host.json",
    ".tmp/check_drw0065_host_scan.py",
    ".tmp/test_drw0065_registration_review.py",
    ".tmp/test_agy_review_evidence.py",
    ".tmp/drw0065_test_scratch.py",
    ".tmp/run_drw0065_dry_run.py",
    ".tmp/build_drw0065_dry_run_prompt.py",
    ".tmp/build_drw0065_review_prompt.py",
    ".tmp/build_drw0065_review_prompt_supplement.py",
    ".tmp/build_drw0065_upstream_evidence.py",
    ".tmp/remediation_v3_impact_record.py",
    "tests/test_claims_strict.py",
    "src/codist/gate_pairing.py",
    "src/codist/supervisor_queue.py",
    "src/codist/supervisor_lease.py",
    "src/codist/supervisor_wake.py",
    "src/codist/arch_impact.py",
    "src/codist/impact_cone.py",
    "src/codist/impact_points.py",
    "src/codist/worker_prompt.py",
    "src/codist/worker_receipt.py",
    "src/codist/worker.py",
    "src/codist/supervisor_preview.py",
    "src/codist/supervisor_adhoc.py",
    "src/codist/deferred_resume.py",
    "src/codist/drawing_rituals.py",
    "src/codist/dry_run.py",
    "src/codist/drawing_schema.py",
    "src/codist/review_checks.py",
    "src/codist/review_record_gate.py",
    "src/codist/worker_runtime.py",
    "reviews/PRD-0001.rev54.review.json",
    LEGALIZATION_REPORT_PATH,
    LEGALIZATION_BINDING_PATH,
    *LEGALIZATION_SOURCES,
    REVIEW_HOST,
    ".codist/agents.json",
    "docs/TODO.md",
    "docs/M2-INPUT-GAPS.md",
    "docs/M2-EXECUTABILITY-DESIGN.md",
    "docs/M2-DESIGN-REVIEW.md",
    "docs/HANDOFF_TWO_MACHINES.md",
]


class RegistrationError(RuntimeError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def material_bytes(root: Path, *, candidate_raw: bytes | None = None) -> dict[str, bytes]:
    return {
        path: candidate_raw if path == CANDIDATE_PATH and candidate_raw is not None else (root / path).read_bytes()
        for path in MATERIAL_PATHS
    }


def manifest_for(materials: dict[str, bytes]) -> list[dict[str, Any]]:
    return [{"path": path, "bytes_len": len(raw), "sha256": sha(raw)} for path, raw in materials.items()]


def approved_manifest(root: Path | None = None, *, candidate_raw: bytes | None = None) -> list[dict[str, Any]]:
    return manifest_for(material_bytes(ROOT if root is None else root, candidate_raw=candidate_raw))


def approved_materials(root: Path | None = None) -> dict[str, str]:
    return {row["path"]: row["sha256"] for row in approved_manifest(root)}


def prompt_manifest(manifest: list[dict[str, Any]]) -> str:
    rows = ({"path": row["path"], "bytes_len": row["bytes_len"]} for row in manifest)
    digest = sha(json.dumps(manifest, sort_keys=True).encode("utf-8"))
    return MANIFEST_DIGEST_FIELD + digest + "\n\n" + MATERIAL_HEADER + "".join(
        json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows
    )


def check_prompt_manifest(raw: bytes, expected: list[dict[str, Any]], *, code: str = "E_DRY_RUN_BINDING") -> None:
    try:
        text = raw.decode("utf-8").replace("\r\n", "\n")
    except UnicodeError as exc:
        raise RegistrationError(code, "prompt manifest is not UTF-8") from exc
    if text.count("\n" + MANIFEST_DIGEST_FIELD) != 1 or not text.endswith("\n" + prompt_manifest(expected)):
        raise RegistrationError(code, "prompt manifest differs from the current approved materials")


def _path_preview(paths: list[str]) -> str:
    samples = [repr(path) for path in paths[:5]]
    preview = ", ".join(sample if len(sample) <= 160 else sample[:157] + "..." for sample in samples)
    if len(paths) > len(samples):
        preview += f", ... (+{len(paths) - len(samples)} more)"
    return f"[{preview}]"


def checked_path_answer(raw: bytes, manifest: list[dict[str, Any]], *, code: str) -> dict[str, Any]:
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {key}")
            result[key] = value
        return result

    try:
        answer = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    except (UnicodeError, ValueError) as exc:
        raise RegistrationError(code, f"answer is not valid unique-key UTF-8 JSON: {exc}") from exc
    actual = answer.get("materials_read") if isinstance(answer, dict) else None
    if not isinstance(actual, list) or any(not isinstance(path, str) for path in actual):
        raise RegistrationError(code, "answer must enumerate material paths as strings")
    actual_counts = Counter(actual)
    expected_counts = Counter(row["path"] for row in manifest)
    if actual_counts != expected_counts:
        missing = sorted(expected_counts - actual_counts)
        extra = sorted(actual_counts.keys() - expected_counts.keys())
        duplicate = sorted(path for path, count in actual_counts.items() if count > 1)
        raise RegistrationError(
            code,
            f"answer materials differ from the current approved materials: "
            f"missing={_path_preview(missing)} extra={_path_preview(extra)} duplicate={_path_preview(duplicate)}",
        )
    return answer


def checked_dry_run_answer(raw: bytes, manifest: list[dict[str, Any]]) -> dict[str, Any]:
    answer = checked_path_answer(raw, manifest, code="E_DRY_RUN_BINDING")
    if set(answer) != {"gaps", "materials_read", "task_boundaries", "criteria_map"}:
        raise RegistrationError("E_DRY_RUN_BINDING", "answer must include all four dry-run fields")
    return answer


def outside_repo_temp(root: Path, *, code: str) -> Path:
    temp = Path(os.environ.get("TEMP") or tempfile.gettempdir()).resolve(strict=True)
    if not temp.is_dir() or temp.is_relative_to(root.resolve()):
        raise RegistrationError(code, "model scratch must be in an OS TEMP directory outside the repository")
    return temp


def checked_read_receipts(log: bytes, materials: dict[str, bytes], *, code: str) -> list[dict[str, Any]]:
    """Accept receipts only in successful exec output, using pre-model bytes."""
    ranges: dict[str, set[tuple[int, int]]] = {path: set() for path in materials}
    lines = iter(log.replace(b"\r\n", b"\n").split(b"\n"))
    in_session = in_exec = helper_called = False
    for line in lines:
        if line == b"codex":
            in_session, in_exec, helper_called = True, False, False
        elif line == b"thinking":
            in_exec = helper_called = False
        elif in_session and line == b"exec":
            in_exec = True
        elif in_exec and line.startswith(b'"') and re.search(rb"\.tmp[\\/]+read_drw0065_material\.py", line):
            helper_called = True
        elif helper_called and re.fullmatch(rb"\s*succeeded in [0-9.]+m?s:", line):
            line = next(lines, b"")
            if line == b"Output:":
                line = next(lines, b"")
            while line.startswith(READ_RECEIPT_PREFIX):
                path, start, end = verify_read_receipt(line, lines, materials, code=code)
                ranges[path].add((start, end))
                line = next(lines, b"")
            # The first non-receipt line may start another execution or a model message.
            if line == b"exec":
                in_exec = True
            elif line in (b"codex", b"thinking"):
                in_exec = helper_called = False
    return _read_coverage(ranges, materials, code=code)


def _read_coverage(ranges: dict[str, set[tuple[int, int]]], materials: dict[str, bytes], *, code: str) -> list[dict[str, Any]]:
    summary = []
    for path, source in materials.items():
        end = 0
        if not ranges[path]:
            raise RegistrationError(code, f"no read receipt for {path}")
        for start, stop in sorted(ranges[path]):
            if start > end:
                break
            end = max(end, stop)
        if end != len(source):
            raise RegistrationError(code, f"incomplete byte coverage for {path} at {end}/{len(source)}")
        summary.append({"path": path, "bytes_covered": end, "segments": len(ranges[path])})
    return summary


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _agy_events(log: bytes, *, code: str) -> list[dict[str, Any]]:
    try:
        lines = log.decode("utf-8").splitlines()
    except UnicodeError as exc:
        raise RegistrationError(code, f"agy stream is not UTF-8: {exc}") from exc
    events = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            event = json.loads(line, object_pairs_hook=_unique_json_object)
        except ValueError as exc:
            raise RegistrationError(code, f"invalid agy stream JSON at line {number}: {exc}") from exc
        if not isinstance(event, dict):
            raise RegistrationError(code, f"agy stream line {number} is not an object")
        events.append(event)
    if not events:
        raise RegistrationError(code, "agy stream is empty")
    return events


def checked_agy_result(log: bytes, *, root: Path, code: str = "E_DRY_RUN_BINDING",
                       model: str = "gemini-4-neon-high") -> dict[str, str]:
    """Validate the actual agy plan/sandbox session and its single terminal result."""
    return checked_agy_events(_agy_events(log, code=code), root=root, code=code, model=model)


def checked_agy_events(events: list[dict[str, Any]], *, root: Path, code: str, model: str) -> dict[str, str]:
    if events[0].get("event") != "init" or events[-1].get("event") != "result":
        raise RegistrationError(code, "agy stream must start with init and end with result")
    initializations = [event for event in events if event.get("event") == "init"]
    results = [event for event in events if event.get("event") == "result"]
    if len(initializations) != 1 or len(results) != 1:
        raise RegistrationError(code, "agy stream needs exactly one init and one terminal result")
    init = initializations[0]
    result = results[0].get("result")
    init_facts = init.get("init")
    if not isinstance(init_facts, dict) or not isinstance(result, dict):
        raise RegistrationError(code, "agy init/result payload is invalid")
    conversation = init.get("conversation_id")
    if (
        not isinstance(conversation, str) or SESSION_ID.fullmatch(conversation) is None
        or result.get("conversation_id") != conversation
    ):
        raise RegistrationError(code, "agy init/result conversation identity is missing or inconsistent")
    for event in events:
        update = event.get("step_update")
        if event.get("event") == "step_update" and (
            not isinstance(update, dict) or update.get("conversation_id") != conversation
        ):
            raise RegistrationError(code, "agy step event conversation identity is inconsistent")
    if init_facts.get("model") != model or init_facts.get("permission_mode") != "always-proceed":
        raise RegistrationError(code, f"agy session is not the approved {model} always-proceed route")
    expanded = init_facts.get("expanded_commands")
    if not isinstance(expanded, list) or not any(isinstance(row, dict) and row.get("name") == "plan" for row in expanded):
        raise RegistrationError(code, "agy session did not activate plan mode")
    try:
        cwd = Path(init_facts.get("cwd")).resolve(strict=True)
    except (TypeError, OSError) as exc:
        raise RegistrationError(code, "agy session cwd is invalid") from exc
    if cwd != root.resolve(strict=True):
        raise RegistrationError(code, "agy session cwd differs from the approved repository")
    if result.get("status") != "SUCCESS" or not isinstance(result.get("response"), str) or not result["response"].strip():
        raise RegistrationError(code, "agy terminal result is not a successful nonempty response")
    return {"conversation_id": conversation, "response": result["response"], "model": init_facts["model"]}


def checked_agy_read_receipts(
    log: bytes, materials: dict[str, bytes], *, root: Path, code: str = "E_DRY_RUN_BINDING",
) -> list[dict[str, Any]]:
    """Accept read receipts only from successful agy run_command tool output."""
    events = _agy_events(log, code=code)
    checked_agy_events(events, root=root, code=code, model="gemini-4-neon-high")
    ranges: dict[str, set[tuple[int, int]]] = {path: set() for path in materials}
    helper = re.compile(rb"\.tmp[\\/]+read_drw0065_material\.py")
    for event in events:
        update = event.get("step_update")
        if not isinstance(update, dict) or update.get("state") != "DONE" or update.get("step_type") != "tool":
            continue
        info = update.get("tool_info")
        if not isinstance(info, dict) or info.get("name") != "run_command":
            continue
        parameters = info.get("parameters")
        command = parameters.get("CommandLine") if isinstance(parameters, dict) else None
        if not isinstance(command, str) or not helper.search(command.encode("utf-8")):
            continue
        output = info.get("output")
        if not isinstance(output, str) or not output.startswith("Command exited with code 0.\n\nCommand output:\n"):
            raise RegistrationError(code, "agy material helper did not succeed with complete command output")
        body = output.split("\n\nCommand output:\n", 1)[1].replace("\r\n", "\n")
        if not body.endswith("\n"):
            raise RegistrationError(code, "missing or truncated tool output from agy material helper")
        lines = iter(body[:-1].encode("utf-8").split(b"\n"))
        for line in lines:
            if not line.startswith(READ_RECEIPT_PREFIX):
                raise RegistrationError(code, "unexpected tool output outside an agy material receipt body")
            path, start, end = verify_read_receipt(line, lines, materials, code=code, terminal_output=True)
            ranges[path].add((start, end))
    return _read_coverage(ranges, materials, code=code)


def terminal_visible_line(line: bytes) -> bytes:
    return TERMINAL_ESCAPE.sub(b"", line).translate(None, TERMINAL_HIDDEN_BYTES)


def verify_read_receipt(
    line: bytes, lines: Iterator[bytes], materials: dict[str, bytes], *, code: str, terminal_output: bool = False,
) -> tuple[str, int, int]:
    try:
        row = json.loads(line[len(READ_RECEIPT_PREFIX):])
        if not isinstance(row, dict) or set(row) != {"path", "start", "end", "total", "sha256"}:
            raise ValueError("invalid receipt fields")
        path, start, end, total = (row[key] for key in ("path", "start", "end", "total"))
        source = materials[path]
        if (
            any(type(value) is not int for value in (start, end, total))
            or total != len(source)
            or not 0 <= start <= end <= total
            or start == end and total != 0
            or row["sha256"] != sha(source[start:end])
        ):
            raise ValueError(f"invalid byte range or hash for {path}")
        segment = source[start:end]
        segment.decode("utf-8")
        printed = segment if segment.endswith(b"\n") else segment + b"\n"
        for expected in printed.replace(b"\r\n", b"\n").split(b"\n")[:-1]:
            actual = next(lines, None)
            if terminal_output and actual is not None:
                actual = terminal_visible_line(actual)
                expected = terminal_visible_line(expected)
            if actual != expected:
                raise ValueError(f"missing or truncated tool output for {path}")
    except (KeyError, TypeError, ValueError) as exc:
        raise RegistrationError(code, f"bad material read receipt: {exc}") from exc
    return path, start, end


def dry_run_binding(
    candidate_raw: bytes, block: dict[str, Any], prompt_raw: bytes, manifest: list[dict[str, Any]],
    answer_raw: bytes, record_raw: bytes, *, at: str, read_summary: list[dict[str, Any]],
) -> dict[str, Any]:
    check_prompt_manifest(prompt_raw, manifest)
    answer = checked_dry_run_answer(answer_raw, manifest)
    if answer.get("gaps") != []:
        raise RegistrationError("E_DRY_RUN_BINDING", "official dry run must report gaps=[]")
    try:
        dry_run._require_timestamp(at)
        report = dry_run._report(answer_raw.decode("utf-8"), block)
    except dry_run.DryRunError as exc:
        raise RegistrationError("E_DRY_RUN_BINDING", f"invalid official dry-run evidence: {exc}") from exc
    machine_metadata = dry_run._report('{"gaps":[]}', block)
    for field in ("task_boundaries", "criteria_map"):
        if report[field] != machine_metadata[field]:
            raise RegistrationError("E_DRY_RUN_BINDING", f"{field} differs from the candidate machine block")
    if record_raw != dry_run._format_record(block, at, report).encode("utf-8"):
        raise RegistrationError("E_DRY_RUN_BINDING", "official dry-run record differs from the zero-gap answer")
    if not isinstance(read_summary, list) or len(read_summary) != len(manifest) or any(
        not isinstance(entry, dict) or set(entry) != {"path", "bytes_covered", "segments"}
        or entry["path"] != row["path"] or type(entry["bytes_covered"]) is not int
        or entry["bytes_covered"] != row["bytes_len"] or type(entry["segments"]) is not int or entry["segments"] < 1
        for entry, row in zip(read_summary, manifest, strict=True)
    ):
        raise RegistrationError("E_DRY_RUN_BINDING", "invalid host read receipt summary")
    return {
        "schema": "codist/drw0065-dry-run-candidate-binding@2",
        "candidate": {"path": CANDIDATE_PATH, "sha256": sha(candidate_raw), "bytes_len": len(candidate_raw)},
        "drawing_hash": drawing.drawing_hash(block),
        "prompt_sha256": sha(prompt_raw),
        "materials": manifest,
        "read_receipts_summary": read_summary,
        "answer_sha256": sha(answer_raw),
        "record_sha256": sha(record_raw),
        "at": at,
        "gaps": [],
    }


def require_dry_run_binding(root: Path, candidate_raw: bytes, block: dict[str, Any]) -> dict[str, Any]:
    try:
        raw = (root / DRY_RUN_BINDING).read_bytes()
        binding = json.loads(raw.decode("utf-8"))
        record_raw = dry_run.record_path(root, DRAWING_ID).read_bytes()
        prompt_raw = (root / DRY_RUN_PROMPT).read_bytes()
        answer_raw = (root / DRY_RUN_ANSWER).read_bytes()
        manifest = approved_manifest(root, candidate_raw=candidate_raw)
    except (OSError, UnicodeError, ValueError) as exc:
        raise RegistrationError("E_DRY_RUN_BINDING", f"cannot read current dry-run evidence: {exc}") from exc
    if not isinstance(binding, dict) or not isinstance(binding.get("at"), str):
        raise RegistrationError("E_DRY_RUN_BINDING", "invalid dry-run candidate binding")
    expected = dry_run_binding(
        candidate_raw, block, prompt_raw, manifest, answer_raw, record_raw, at=binding["at"],
        read_summary=binding.get("read_receipts_summary"),
    )
    # Canonical JSON comparison also distinguishes integer lengths from floats.
    if json.dumps(binding, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise RegistrationError("E_DRY_RUN_BINDING", "dry-run candidate binding differs from current evidence")
    return {"sha256": sha(raw), "materials": manifest, "dry_run_at": binding["at"],
            "dry_run_md_sha256": binding["record_sha256"]}


def actor_from_lease(caller: Any, lease: Any) -> dict[str, str]:
    actor_id = caller.actor_id.strip() if isinstance(caller.actor_id, str) and caller.actor_id.strip() else lease.session_id
    return {"role": "supervisor", "id": actor_id[:128]}


def load_registered_prd(block: dict[str, Any]) -> dict[str, Any]:
    """Read the registered rev54 snapshot, never the mutable working draft."""
    pin = block.get("prd")
    if not isinstance(pin, dict) or pin.get("id") != "PRD-0001" or pin.get("rev") != 54:
        raise RegistrationError("E_REVIEW_BINDING", "candidate PRD pin is not PRD-0001 rev54")
    try:
        registered = review_store.read_registered_bytes(ROOT, "prd", "PRD-0001", 54, verify_content=True)
        document = json.loads(registered["raw"].decode("utf-8"))
    except Exception as exc:
        raise RegistrationError("E_REVIEW_BINDING", f"cannot read verified registered PRD rev54: {exc}") from exc
    machine = document.get("machine") if isinstance(document, dict) else None
    if (
        not isinstance(machine, dict)
        or document.get("prd_id") != "PRD-0001"
        or document.get("revision") != 54
        or document.get("prd_hash") != pin.get("hash")
        or registered.get("content_hash") != pin.get("hash")
        or machine.get("prd_id") != "PRD-0001"
        or machine.get("revision") != 54
    ):
        raise RegistrationError("E_REVIEW_BINDING", "registered PRD snapshot identity/hash differs from the candidate pin")
    if len(machine.get("requirements") or []) != 214 or len(machine.get("acceptance") or []) != 240:
        raise RegistrationError("E_REVIEW_COVERAGE", "registered PRD rev54 must contain exactly 214 REQ and 240 AC")
    return machine


def load_registered_arch(block: dict[str, Any]) -> dict[str, Any]:
    pin = next((row for row in drawing_review_pins(block) if row["kind"] == "arch"), None)
    if pin is None:
        raise RegistrationError("E_REVIEW_BINDING", "candidate has no ARCH pin")
    arch = drawing_arch_pin._arch_block_for(ROOT, pin["id"], pin["rev"], pin["hash"])
    if arch is None:
        raise RegistrationError("E_REVIEW_BINDING", "cannot verify the registered ARCH snapshot against the pin")
    return arch


def check_review_prompt(raw: bytes, dry_facts: dict[str, Any]) -> None:
    check_prompt_manifest(raw, dry_facts["materials"], code="E_REVIEW_BINDING")
    lines = [line for line in raw.decode("utf-8").splitlines() if line.startswith(REVIEW_DRY_RUN_BINDING_FIELD)]
    if lines != [REVIEW_DRY_RUN_BINDING_FIELD + dry_facts["sha256"]]:
        raise RegistrationError("E_REVIEW_BINDING", "review prompt does not identify the current dry-run binding")


def review_moment(value: Any):
    instant = ledger_time_view.parse_at(value) if isinstance(value, str) else None
    if instant is None:
        raise RegistrationError("E_REVIEW_BINDING", "review time must be an ISO-8601 timestamp with offset")
    return instant


def review_keys(prd: dict) -> dict[str, list[str]]:
    return {
        "requirements": sorted(row["req_id"] for row in prd["requirements"]),
        "acceptance": sorted(row["ac_id"] for row in prd["acceptance"]),
    }


def checked_review_coverage(answer: dict, prd: dict, materials: dict[str, bytes]) -> dict:
    if set(answer) != REVIEW_ANSWER_FIELDS or answer["conclusion"] not in ("pass", "fail"):
        raise RegistrationError("E_REVIEW_BINDING", "review answer has unexpected fields or conclusion")
    line_counts = {path: len(raw.splitlines()) for path, raw in materials.items()}
    verified = {}
    for field, expected in review_keys(prd).items():
        rows = answer.get(field)
        if not isinstance(rows, dict) or sorted(rows) != expected:
            raise RegistrationError("E_REVIEW_COVERAGE", f"{field} keys differ from registered PRD rev54")
        for key, row in rows.items():
            if (
                not isinstance(row, dict) or set(row) != {"verdict", "reason", "evidence"}
                or row["verdict"] not in REVIEW_VERDICTS
                or not isinstance(row["reason"], str) or not row["reason"].strip()
                or not isinstance(row["evidence"], list) or not row["evidence"]
            ):
                raise RegistrationError("E_REVIEW_COVERAGE", f"{key} needs a valid verdict, reason and evidence")
            for location in row["evidence"]:
                match = EVIDENCE_LOCATION.fullmatch(location) if isinstance(location, str) else None
                if not match or not 1 <= int(match[2]) <= int(match[3] or match[2]) <= line_counts.get(match[1], 0):
                    raise RegistrationError("E_REVIEW_COVERAGE", f"{key} evidence is outside the approved materials: {location!r}")
            if row["verdict"] == "conflict" and answer["conclusion"] == "pass":
                raise RegistrationError("E_REVIEW_COVERAGE", f"{key} reports a conflict in a passing answer")
        verified[field] = sorted(rows)
    return {"anchors": [], "req_refs": verified["requirements"], "ac_refs": verified["acceptance"], "tasks": ["T01"]}


def session_header(log: bytes) -> dict[str, str]:
    # Only the CLI preamble can establish identity. Prompt and model text follow it.
    lines = log.split(b"\n", 16)
    lines = [line.rstrip(b"\r") for line in lines]
    if len(lines) < 4 or not lines[0].startswith(b"OpenAI Codex v") or lines[1] != b"--------":
        raise RegistrationError("E_REVIEW_BINDING", "Codex session preamble is missing")
    try:
        end = lines.index(b"--------", 2)
    except ValueError as exc:
        raise RegistrationError("E_REVIEW_BINDING", "unterminated Codex session preamble") from exc
    values = {}
    for key in ("session id", "sandbox"):
        prefix = key.encode("ascii") + b": "
        matches = [line[len(prefix):] for line in lines[2:end] if line.startswith(prefix)]
        if len(matches) != 1:
            raise RegistrationError("E_REVIEW_BINDING", f"Codex preamble needs exactly one {key}")
        values[key] = matches[0].decode("utf-8", errors="replace")
    if not SESSION_ID.fullmatch(values["session id"]):
        raise RegistrationError("E_REVIEW_BINDING", "invalid Codex session id")
    return values


def candidate_authors(root: Path) -> dict[str, str]:
    authors = {}
    for path in AUTHOR_LOGS:
        try:
            with (root / path).open("rb") as source:
                author = session_header(source.read(4096))
        except OSError as exc:
            raise RegistrationError("E_REVIEW_BINDING", f"candidate author log unavailable: {path}") from exc
        if author["sandbox"].partition(" ")[0] != "workspace-write":
            raise RegistrationError("E_REVIEW_BINDING", f"candidate author log is not a writing session: {path}")
        authors[path] = author["session id"]
    return authors


def author_log_manifest(root: Path) -> list[dict[str, Any]]:
    return manifest_for({path: (root / path).read_bytes() for path in AUTHOR_LOGS})


def independent_reviewer(reviewer_session: Any, sandbox: Any, authors: dict[str, str]) -> dict:
    independent = (
        tuple(authors) == AUTHOR_LOGS
        and all(SESSION_ID.fullmatch(session) for session in authors.values())
        and len(set(authors.values())) == len(AUTHOR_LOGS)
        and isinstance(reviewer_session, str) and SESSION_ID.fullmatch(reviewer_session) is not None
        and reviewer_session not in authors.values() and sandbox == CARBON_SANDBOX
    )
    if not independent:
        raise RegistrationError(
            "E_REVIEW_BINDING",
            "candidate author sessions must be known and mutually distinct; reviewer must be known, distinct from candidate authors and read-only",
        )
    return {
        "by": f"agy {CARBON_MODEL} / {reviewer_session}",
        "role": "reviewer",
        "independence_declared": independent,
    }


def review_binding_document(
    candidate_raw: bytes, block: dict[str, Any], dry_facts: dict[str, Any],
    prompt_raw: bytes, answer_raw: bytes, report_raw: bytes, *, coverage: dict,
    authors: dict[str, str], reviewer_session: str, sandbox: str,
    started_at: str, model_completed_at: str, completed_at: str, review_elapsed_ms: int,
    attempt: dict, author_logs: list[dict[str, Any]],
) -> dict[str, Any]:
    check_review_prompt(prompt_raw, dry_facts)
    answer = checked_path_answer(answer_raw, dry_facts["materials"], code="E_REVIEW_BINDING")
    try:
        report = json.loads(report_raw)
        report_at = report["at"]
    except (ValueError, KeyError, TypeError) as exc:
        raise RegistrationError("E_REVIEW_BINDING", "review report has no valid timestamp") from exc
    dry_at = dry_facts["dry_run_at"]
    if report_at != started_at or not (
        review_moment(dry_at) <= review_moment(started_at) <= review_moment(model_completed_at) <= review_moment(completed_at)
    ):
        raise RegistrationError("E_REVIEW_BINDING", "review time order must be dry_run_at <= started_at = report_at <= model_completed_at <= completed_at")
    if type(review_elapsed_ms) is not int or not 0 <= review_elapsed_ms <= REVIEW_BUDGET_S * 1000:
        raise RegistrationError("E_REVIEW_BINDING", f"review exceeded {REVIEW_BUDGET_S}s budget")
    if (
        report.get("reviewer") != independent_reviewer(reviewer_session, sandbox, authors)
        or report.get("coverage") != coverage
        or any(report.get(key) != answer.get(key) for key in ("findings", "conclusion", "brief", "rubric"))
    ):
        raise RegistrationError("E_REVIEW_BINDING", "report differs from verified reviewer identity or answer")
    return {
        "schema": "codist/drw0065-review-binding@5",
        "attempt": attempt,
        "candidate_sha256": sha(candidate_raw),
        "candidate_bytes_len": len(candidate_raw),
        "drawing_hash": drawing.drawing_hash(block),
        "dry_run_at": dry_at,
        "dry_run_md_sha256": dry_facts["dry_run_md_sha256"],
        "dry_run_binding_sha256": dry_facts["sha256"],
        "review_prompt_sha256": sha(prompt_raw),
        "review_prompt_bytes_len": len(prompt_raw),
        "review_answer_sha256": sha(answer_raw),
        "review_answer_bytes_len": len(answer_raw),
        "report_path": REVIEW_PATH,
        "report_sha256": sha(report_raw),
        "report_bytes_len": len(report_raw),
        "report_at": report_at,
        "candidate_author_session": authors[AUTHOR_LOGS[-1]],
        "candidate_author_sessions": authors,
        "candidate_author_logs": author_logs,
        "reviewer_session": reviewer_session,
        "reviewer_sandbox": sandbox,
        "review_budget_s": REVIEW_BUDGET_S,
        "review_elapsed_ms": review_elapsed_ms,
        "started_at": started_at,
        "model_completed_at": model_completed_at,
        "completed_at": completed_at,
    }


def require_review_binding(
    root: Path, candidate_raw: bytes, block: dict[str, Any], dry_facts: dict[str, Any], report_raw: bytes,
    *, prd_block: dict[str, Any], seals: ExitStack,
) -> dict[str, Any]:
    try:
        raw = (root / REVIEW_BINDING).read_bytes()
        binding = json.loads(raw, object_pairs_hook=_unique_json_object)
        prompt = (root / REVIEW_PROMPT).read_bytes()
        answer = (root / REVIEW_ANSWER).read_bytes()
    except (OSError, ValueError) as exc:
        raise RegistrationError("E_REVIEW_BINDING", f"cannot read current review evidence: {exc}") from exc
    if not isinstance(binding, dict):
        raise RegistrationError("E_REVIEW_BINDING", "review binding must be an object")
    materials = material_bytes(root, candidate_raw=candidate_raw)
    approved = {row["path"]: row["sha256"] for row in dry_facts["materials"]}
    sources = checked_sources(root, FIRST_PIN_SOURCES, approved)
    runner = load_checked(root, sources, FIRST_PIN_MODULES)
    try:
        run = binding["attempt"]["run"]
        if re.fullmatch(r"[0-9a-f]{32}", run) is None:
            raise ValueError("invalid first-pin attempt identity")
        path = root / REVIEW_ATTEMPT_DIR / f"carbon-review-{run}"
        for name in runner.carbon.ATTEMPT_FILES:
            seals.enter_context(sealed_path(path / name, safe_root=root))
        artifacts = {name: (path / name).read_bytes() for name in runner.carbon.ATTEMPT_FILES}
        supplements = runner.read_supplements(root)
        runner.check_instruction(prompt, dry_facts, prd_block, supplements)
        proof = runner.replay_attempt(artifacts, prompt, materials, prd_block,
                                      root=root, dry_supplements=supplements)
        attempt = runner.attempt_document(run, artifacts, sources, proof)
        if artifacts["answer.json"] != answer or artifacts["report.json"] != report_raw:
            raise ValueError("first-pin answer or report differs from the sealed originals")
        authors = candidate_authors(root)
        rebuilt, rebuilt_raw = runner.assemble_report(
            answer, candidate_raw, block, prd_block, materials, at=binding["started_at"],
            reviewer_session=proof["session"], sandbox=proof["sandbox"], authors=authors,
        )
        if rebuilt_raw != report_raw:
            raise ValueError("first-pin official report differs from the assembly of sealed evidence")
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        raise RegistrationError("E_REVIEW_BINDING", f"cannot replay first-pin attempt: {exc}") from exc
    expected = review_binding_document(
        candidate_raw, block, dry_facts, prompt, answer, report_raw,
        coverage=rebuilt["coverage"], authors=authors,
        reviewer_session=proof["session"], sandbox=proof["sandbox"],
        started_at=binding.get("started_at"), model_completed_at=binding.get("model_completed_at"),
        completed_at=binding.get("completed_at"), review_elapsed_ms=proof["elapsed_ms"], attempt=attempt,
        author_logs=author_log_manifest(root),
    )
    if json.dumps(binding, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise RegistrationError("E_REVIEW_BINDING", "review binding differs from the current evidence")
    return {"sha256": sha(raw), "completed_at": expected["completed_at"]}


def validate_review_snapshot(
    raw: bytes,
    block: dict[str, Any],
    prd_block: dict[str, Any],
    *,
    arch_block: dict[str, Any],
    expected_materials: dict[str, str] | None = None,
    candidate_raw: bytes | None = None,
) -> dict[str, Any]:
    """Validate the first-pin baseline and its exact candidate/PRD bindings."""
    if len(raw) > review_schema.MAX_REPORT_BYTES:
        raise RegistrationError("E_REVIEW_BINDING", "review report exceeds the official byte limit")
    try:
        report = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise RegistrationError("E_REVIEW_BINDING", f"review report is not valid UTF-8 JSON: {exc}") from exc
    problems = review_schema.check_release_basis(report)
    if problems:
        raise RegistrationError("E_REVIEW_BINDING", json.dumps(problems, ensure_ascii=False, sort_keys=True))
    if report.get("type") != "drawing" or report.get("mode") != "baseline" or report.get("stage") != "已出图未开工":
        raise RegistrationError("E_REVIEW_BINDING", "first-pin review must be type=drawing, mode=baseline, stage=已出图未开工")
    if report.get("conclusion") != "pass" or report.get("findings") != []:
        raise RegistrationError("E_REVIEW_BINDING", "first-pin review must be pass with no findings; no P2 waiver")
    reviewer = report.get("reviewer") or {}
    if reviewer.get("role") != "reviewer" or reviewer.get("independence_declared") is not True:
        raise RegistrationError("E_REVIEW_BINDING", "first-pin review must use reviewer role and declare independence")
    artifact = report.get("input", {}).get("artifact", {})
    candidate_raw = CANDIDATE.read_bytes() if candidate_raw is None else candidate_raw
    expected_artifact = {
        "kind": "drawing",
        "id": DRAWING_ID,
        "rev": REVISION,
        "path": CANDIDATE_PATH,
        "sha256": sha(candidate_raw),
        "bytes_len": len(candidate_raw),
    }
    if any(artifact.get(key) != value for key, value in expected_artifact.items()):
        raise RegistrationError("E_REVIEW_BINDING", "review artifact is not bound to the exact unsigned candidate bytes")
    expected_pins = sorted(drawing_review_pins(block), key=lambda pin: pin["kind"])
    actual_pins = sorted(report.get("input", {}).get("pins", []), key=lambda pin: pin.get("kind", ""))
    if actual_pins != expected_pins:
        raise RegistrationError("E_REVIEW_BINDING", "review pins do not exactly match the candidate PRD/ARCH pins")
    expected_materials = approved_materials() if expected_materials is None else expected_materials
    if report.get("input", {}).get("materials") != expected_materials:
        raise RegistrationError("E_REVIEW_MATERIALS", "first-pin review materials must exactly match the approved path/SHA-256 manifest")
    req_refs = [item["req_id"] for item in prd_block["requirements"]]
    ac_refs = [item["ac_id"] for item in prd_block["acceptance"]]
    coverage = report.get("coverage", {})
    actual_req = coverage.get("req_refs", [])
    actual_ac = coverage.get("ac_refs", [])
    if len(actual_req) != len(req_refs) or set(actual_req) != set(req_refs):
        raise RegistrationError("E_REVIEW_COVERAGE", f"baseline must cover all {len(req_refs)} requirements exactly once")
    if len(actual_ac) != len(ac_refs) or set(actual_ac) != set(ac_refs):
        raise RegistrationError("E_REVIEW_COVERAGE", f"baseline must cover all {len(ac_refs)} acceptance criteria exactly once")
    if coverage.get("tasks") != ["T01"]:
        raise RegistrationError("E_REVIEW_COVERAGE", "baseline must cover T01")
    rubric = review_rubric.drawing_four(report, block, ac_refs=["AC-238"], arch=arch_block)
    if not rubric["ok"]:
        raise RegistrationError("E_REVIEW_BINDING", json.dumps(rubric["findings"], ensure_ascii=False, sort_keys=True))
    return {
        "mode": report["mode"],
        "stage": report["stage"],
        "independent": True,
        "requirements": len(req_refs),
        "acceptance": len(ac_refs),
        "tasks": ["T01"],
        "report_sha256": sha(raw),
    }


def file_information(buffer: bytes | bytearray) -> tuple[int, int, int, int, int]:
    """Decode BY_HANDLE_FILE_INFORMATION exactly as the official Windows guard.

    FILETIME is two DWORDs, not an eight-byte-aligned integer.  The official
    supervisor_loop uses a 52-byte buffer and DWORD offsets 0/28/40/44/48.
    """
    if len(buffer) < 52:
        raise RegistrationError("E_REVIEW_BINDING", "short BY_HANDLE_FILE_INFORMATION buffer")
    attrs = struct.unpack_from("<I", buffer, 0)[0]
    volume, links, index_hi, index_lo = struct.unpack_from("<IIII", buffer, 28)
    return attrs, volume, links, index_hi, index_lo


class _Seal:
    def __init__(self, kernel32: Any, handles: list[tuple[Path, Any, tuple[int, int, int]]]) -> None:
        self._kernel32 = kernel32
        self._handles = handles

    def assert_identity(self) -> None:
        for path, handle, expected in self._handles:
            info = ctypes.create_string_buffer(52)
            if not self._kernel32.GetFileInformationByHandle(handle, ctypes.byref(info)):
                raise RegistrationError("E_REVIEW_BINDING", f"cannot recheck sealed identity for {path.name}: WinError {ctypes.get_last_error()}")
            attrs, volume, _links, index_hi, index_lo = file_information(info.raw)
            actual = (volume, index_hi, index_lo)
            if actual != expected or attrs & 0x400:
                raise RegistrationError("E_REVIEW_BINDING", f"sealed identity/reparse status changed for {path.name}")


@contextmanager
def sealed_path(path: Path, *, safe_root: Path | None = None, readonly_ancestors: set[Path] | None = None):
    """Seal a path and its ancestors against replacement; reject reparse points."""
    if os.name != "nt":
        raise RegistrationError("E_REVIEW_BINDING", "sealed registration requires Windows sharing semantics")
    from ctypes import wintypes

    root = (ROOT if safe_root is None else safe_root).resolve(strict=True)
    target = Path(path).absolute()
    drawing_rituals.safe_path(root, target)
    readonly_ancestors = {item.resolve() for item in (readonly_ancestors or set())}
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    create_file = kernel32.CreateFileW
    create_file.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create_file.restype = wintypes.HANDLE
    close_handle = kernel32.CloseHandle
    close_handle.argtypes = [wintypes.HANDLE]
    close_handle.restype = wintypes.BOOL
    get_info = kernel32.GetFileInformationByHandle
    get_info.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
    get_info.restype = wintypes.BOOL
    generic_read, file_list_directory = 0x80000000, 0x00000001
    file_share_read, file_share_write = 0x00000001, 0x00000002
    open_existing, file_attribute_normal = 3, 0x80
    file_flag_open_reparse, file_flag_backup = 0x00200000, 0x02000000
    handles: list[tuple[Path, Any, tuple[int, int, int]]] = []

    def open_one(item: Path, *, directory: bool, share: int) -> None:
        access = file_list_directory if directory else generic_read
        flags = file_flag_open_reparse | (file_flag_backup if directory else file_attribute_normal)
        handle = create_file(str(item), access, share, None, open_existing, flags, None)
        if handle == ctypes.c_void_p(-1).value:
            raise RegistrationError("E_REVIEW_BINDING", f"cannot seal {item.name}: WinError {ctypes.get_last_error()}")
        info = ctypes.create_string_buffer(52)
        if not get_info(handle, ctypes.byref(info)):
            error = ctypes.get_last_error()
            close_handle(handle)
            raise RegistrationError("E_REVIEW_BINDING", f"cannot identify sealed {item.name}: WinError {error}")
        attrs, volume, _links, index_hi, index_lo = file_information(info.raw)
        identity = (volume, index_hi, index_lo)
        if attrs & 0x400 or bool(attrs & 0x10) != directory:
            close_handle(handle)
            raise RegistrationError("E_REVIEW_BINDING", f"sealed path is reparse or wrong type: {item.name}")
        handles.append((item, handle, identity))

    try:
        ancestors = [root, *(parent for parent in reversed(target.parents) if parent.is_relative_to(root) and parent != root)]
        for directory in ancestors:
            open_one(directory, directory=True, share=file_share_read if directory in readonly_ancestors else file_share_read | file_share_write)
        open_one(target, directory=False, share=file_share_read)
        seal = _Seal(kernel32, handles)
        seal.assert_identity()
        yield seal
        seal.assert_identity()
    finally:
        for _path, handle, _identity in reversed(handles):
            close_handle(handle)


@contextmanager
def guard_official_gate(counter: dict[str, int]):
    """Count real gate calls and fail closed if the official gate attempts legacy."""
    previous = sys.getprofile()
    def profile(frame, event, arg):
        if event == "call" and frame.f_globals.get("__name__") == "codist.review_record_gate":
            local = frame.f_locals
            if (
                frame.f_code.co_name == "gate"
                and local.get("kind") == "drawing"
                and local.get("artifact_id") == DRAWING_ID
                and local.get("revision") == REVISION
            ):
                counter["count"] += 1
            if (
                frame.f_code.co_name == "_legacy"
                and local.get("kind") == "drawing"
                and local.get("artifact_id") == DRAWING_ID
                and local.get("revision") == REVISION
            ):
                raise RegistrationError("E_REVIEW_BINDING", "official review gate attempted legacy fallback")
        if previous is not None:
            previous(frame, event, arg)
    sys.setprofile(profile)
    try:
        yield
    finally:
        sys.setprofile(previous)


def official_gate_preflight(block: dict[str, Any], candidate_raw: bytes, now: str) -> list[dict[str, str]]:
    return review_record_gate.gate(
        ROOT,
        kind="drawing",
        artifact_id=DRAWING_ID,
        revision=REVISION,
        digest=drawing.drawing_hash(block),
        path=CANDIDATE.relative_to(ROOT).as_posix(),
        snapshot=candidate_raw,
        pins=drawing_review_pins(block),
        scope=drawing_arch_pin._review_scope(block),
        now=now,
    )


def find_registration(events: list[dict[str, Any]]) -> dict[str, Any] | None:
    return next(
        (
            event for event in reversed(events)
            if event.get("type") == "drawing.validated"
            and event.get("payload", {}).get("drawing_id") == DRAWING_ID
            and event.get("payload", {}).get("revision") == REVISION
        ),
        None,
    )


def matching_prior_receipt(
    registration: dict[str, Any], block: dict[str, Any], candidate_raw: bytes, report_raw: bytes,
    *, dry_run_binding_sha256: str, review_binding_receipt_sha256: str,
    prd_legalization: dict[str, Any] | None = None,
) -> str | None:
    """Return the digest of the sealed bytes that proved the prior registration."""
    if not RECEIPT.is_file():
        return None
    try:
        with sealed_path(RECEIPT) as seal:
            receipt_raw = RECEIPT.read_bytes()
            seal.assert_identity()
            receipt = json.loads(receipt_raw, object_pairs_hook=_unique_json_object)
            expected = {
                "schema": "codist/drw0065-registration-receipt@2",
                "registration_seq": registration.get("seq"),
                "drawing_hash": drawing.drawing_hash(block),
                "reviewed_source_sha256": sha(candidate_raw),
                "review_report_sha256": sha(report_raw),
                "dry_run_binding_sha256": dry_run_binding_sha256,
                "review_binding_receipt_sha256": review_binding_receipt_sha256,
            }
            if not isinstance(receipt, dict) or receipt.get("ok") is not True or any(receipt.get(key) != value for key, value in expected.items()):
                raise RegistrationError("E_REGISTRATION_RECOVERY", "registration exists but no prior receipt proves this exact report/candidate; supervisor adjudication required")
            lock_binding = receipt.get("review_lock_binding")
            if not isinstance(lock_binding, dict) or lock_binding.get("report_sha256") != sha(report_raw):
                raise RegistrationError("E_REGISTRATION_RECOVERY", "prior receipt lock binding does not match the report")
            if prd_legalization is not None and receipt.get("prd_rev54_legalization") != prd_legalization:
                raise RegistrationError("E_REGISTRATION_RECOVERY", "prior receipt does not prove consumption of this PRD rev54 override")
            return sha(receipt_raw)
    except RegistrationError as exc:
        if exc.code == "E_REGISTRATION_RECOVERY":
            raise
        raise RegistrationError("E_REGISTRATION_RECOVERY", f"cannot seal the existing registration receipt: {exc.detail}") from exc
    except (OSError, ValueError) as exc:
        raise RegistrationError("E_REGISTRATION_RECOVERY", f"existing registration receipt is unreadable: {exc}") from exc


def legalization_override(events: list[dict[str, Any]], *, require_unused_override, recovery: dict | None = None) -> dict:
    try:
        if recovery is not None:
            event = require_unused_override([row for row in events if row["seq"] < recovery["seq"]])
            if require_unused_override([row for row in events if row != recovery]) != event:
                raise ValueError("recovery does not bind the original legalization override")
            return event
        return require_unused_override(events)
    except ValueError as exc:
        raise RegistrationError("E_PRD54_LEGALIZATION", str(exc)) from exc


def register_with_legalization(expected_override: dict, path: Path, *, require_unused_override, sign, **kwargs):
    def sign_after_legalization(raw, block, moment, events):
        if legalization_override(events, require_unused_override=require_unused_override) != expected_override:
            raise RegistrationError("E_PRD54_LEGALIZATION", "legalization override changed before in-lock signing")
        return sign(raw, block, moment, events)

    return drawing.check_file(path, sign=sign_after_legalization, **kwargs)


def verify_registration(registration: dict[str, Any], block: dict[str, Any], candidate_raw: bytes, signed_raw: bytes, signed_block: dict[str, Any]) -> None:
    actor = registration.get("actor") or {}
    if (
        registration.get("payload", {}).get("drawing_hash") != drawing.drawing_hash(block)
        or actor.get("reviewed_source_sha256") != sha(candidate_raw)
        or actor.get("signed_archive_sha256") != sha(signed_raw)
        or signed_block.get("confirmation", {}).get("drawing_hash") != registration["payload"]["drawing_hash"]
    ):
        raise RegistrationError("E_SIGNED_BINDING", "registration event or signed archive does not bind the exact candidate/review bytes")


def atomic_write(path: Path, raw: bytes) -> None:
    drawing_rituals.replace_bytes(path, raw)


def legalization_sources(root: Path, approved: dict[str, str] | None = None) -> dict[str, bytes]:
    """Read implementations under the caller's seals and verify the reviewed hashes."""
    return checked_sources(root, LEGALIZATION_SOURCES, approved)


def checked_sources(root: Path, paths: tuple[str, ...], approved: dict[str, str] | None) -> dict[str, bytes]:
    sources = {path: (root / path).read_bytes() for path in paths}
    if approved is not None and any(sha(raw) != approved.get(path) for path, raw in sources.items()):
        raise RegistrationError("E_PRD54_LEGALIZATION", "review source differs from approved materials")
    return sources


def load_legalization(root: Path, sources: dict[str, bytes]) -> ModuleType:
    return load_checked(root, sources, LEGALIZATION_MODULES)


def load_checked(root: Path, sources: dict[str, bytes], modules: tuple[str, ...]) -> ModuleType:
    """Execute the checked source, with private imports for its checked dependencies."""
    loaded = {"register_drw0065": sys.modules[__name__]}
    private_names = {Path(path).stem for path in modules}

    def checked_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level == 0 and name in loaded:
            return loaded[name]
        if level == 0 and name in private_names:
            raise ImportError(f"checked legalization dependency has not been loaded: {name}")
        return builtins.__import__(name, globals, locals, fromlist, level)

    for path in modules:
        source = root / path
        module = ModuleType(source.stem)
        module.__file__ = str(source)
        module.__dict__["__builtins__"] = {**vars(builtins), "__import__": checked_import}
        exec(compile(sources[path], str(source), "exec"), module.__dict__)
        loaded[source.stem] = module
    return loaded[Path(modules[-1]).stem]


def _run() -> int:
    from functools import partial

    lease_store = LeaseStore(ROOT)
    caller = caller_from_env()
    lease = lease_store.verify(caller, command="queue.add")
    actor = actor_from_lease(caller, lease)

    candidate_raw = CANDIDATE.read_bytes()
    block, findings = drawing.parse_document_bytes(candidate_raw)
    if findings or block is None:
        print(json.dumps({"ok": False, "code": "E_CANDIDATE_PARSE", "findings": findings}, ensure_ascii=False, sort_keys=True))
        return 2
    dry_facts = require_dry_run_binding(ROOT, candidate_raw, block)
    with ExitStack() as seals:
        candidate_seal = seals.enter_context(sealed_path(CANDIDATE))
        evidence_paths = (
            *(ROOT / path for path in MATERIAL_PATHS if path != CANDIDATE_PATH),
            ROOT / DRY_RUN_PROMPT, ROOT / DRY_RUN_ANSWER, ROOT / DRY_RUN_BINDING,
            dry_run.record_path(ROOT, DRAWING_ID),
        )
        for path in evidence_paths:
            seals.enter_context(sealed_path(path))
        if CANDIDATE.read_bytes() != candidate_raw or require_dry_run_binding(ROOT, candidate_raw, block) != dry_facts:
            raise RegistrationError("E_DRY_RUN_BINDING", "sealed dry-run evidence changed")

        for path in (REVIEW_BINDING, REVIEW_PROMPT, REVIEW_ANSWER, *AUTHOR_LOGS):
            seals.enter_context(sealed_path(ROOT / path))
        report_seal = seals.enter_context(sealed_path(REVIEW, readonly_ancestors={ROOT / "reviews"}))
        report_raw = REVIEW.read_bytes()
        prd_block = load_registered_prd(block)
        review_binding = require_review_binding(ROOT, candidate_raw, block, dry_facts, report_raw,
                                                prd_block=prd_block, seals=seals)
        completed = review_moment(review_binding["completed_at"])
        if completed > clock.utc_now():
            raise RegistrationError("E_REVIEW_BINDING", "review completion is later than the registration clock")
        expected_materials = {row["path"]: row["sha256"] for row in dry_facts["materials"]}
        review_facts = validate_review_snapshot(
            report_raw, block, prd_block, arch_block=load_registered_arch(block),
            expected_materials=expected_materials, candidate_raw=candidate_raw,
        )
        ledger = Ledger(ROOT)
        events = ledger.verified_events()
        registration = find_registration(events)
        sources = legalization_sources(ROOT, expected_materials)
        host = load_legalization(ROOT, sources)
        require_override = host.override.require_unused_override
        legal_event = legalization_override(events, require_unused_override=require_override, recovery=registration)
        legal_facts = host.validate_published(
            ROOT, events, legal_event, expected_materials[LEGALIZATION_REPORT_PATH],
            expected_materials[LEGALIZATION_BINDING_PATH], seals=seals, sources=sources,
        )
        if legal_facts["override"] != host.override_fact(legal_event):
            raise RegistrationError("E_PRD54_LEGALIZATION", "baseline binding does not identify the scoped legalization")
        if review_placeholder.placeholder_path(ROOT, DRAWING_ID, REVISION).exists():
            raise RegistrationError("E_REVIEW_BINDING", "legacy placeholder must be absent so the official gate cannot fall back")

        report_seal.assert_identity()
        candidate_seal.assert_identity()
        if REVIEW.read_bytes() != report_raw or CANDIDATE.read_bytes() != candidate_raw:
            raise RegistrationError("E_REVIEW_BINDING", "sealed candidate/report bytes changed")
        gate_counter = {"count": 0}
        with guard_official_gate(gate_counter):
            preflight = official_gate_preflight(block, candidate_raw, clock.utc_now().isoformat())
        if preflight:
            print(json.dumps({"ok": False, "code": "E_REVIEW_GATE", "findings": preflight}, ensure_ascii=False, sort_keys=True))
            return 2

        recovered = registration is not None
        gate_calls = 0
        prior_receipt_sha256 = None
        if recovered:
            prior_receipt_sha256 = matching_prior_receipt(
                registration, block, candidate_raw, report_raw, dry_run_binding_sha256=dry_facts["sha256"],
                review_binding_receipt_sha256=review_binding["sha256"],
                prd_legalization=legal_facts,
            )
            if prior_receipt_sha256 is None:
                raise RegistrationError("E_REGISTRATION_RECOVERY", "registration exists without a receipt proving this exact report/candidate; supervisor adjudication required")
            grant_seq = registration.get("cause_seq")
            grant_event = next((event for event in events if event.get("seq") == grant_seq and event.get("type") == "grant.recorded"), None)
            if grant_event is None:
                raise RegistrationError("E_CAPABILITY", "recovered registration has no matching grant event")
        else:
            grant_event = supervisor_queue.stage_grant("drawing", IDENTITY, events, clock.utc_now())
            if grant_event is None:
                grant_event = grant.GrantCli(ROOT).record(
                    actor=actor,
                    capability_ref=CAPABILITY,
                    object_kind="drawing",
                    object_id=DRAWING_ID,
                    revision=REVISION,
                    reason="design confirmation for DRW-0065 rev1 fix-only registration",
                    expires_at="2026-12-31T23:59:59-05:00",
                    scope={"kind": "repair_amend@1", "drawing_id": DRAWING_ID, "revision": REVISION},
                )
                events = ledger.verified_events()
                grant_event = supervisor_queue.stage_grant("drawing", IDENTITY, events, clock.utc_now())
            if grant_event is None:
                raise RegistrationError("E_CAPABILITY", "no scoped design-confirmation grant")
            gate_counter["count"] = 0
            with guard_official_gate(gate_counter):
                register_findings = supervisor_queue.register_drawing_candidate(
                    ROOT, IDENTITY, grant_event, clock.utc_now(),
                    partial(register_with_legalization, legal_event, require_unused_override=require_override),
                )
            gate_calls = gate_counter["count"]
            events = ledger.verified_events()
            registration = find_registration(events)
            if registration is None:
                if drawing.is_blocking(register_findings):
                    print(json.dumps({"ok": False, "code": "E_REGISTRATION", "findings": register_findings}, ensure_ascii=False, sort_keys=True))
                else:
                    print(json.dumps({"ok": False, "code": "E_REGISTRATION", "detail": "official registration did not commit", "findings": register_findings}, ensure_ascii=False, sort_keys=True))
                return 2
            if drawing.is_blocking(register_findings):
                raise RegistrationError("E_REGISTRATION", "blocking findings returned after registration commit")
            if gate_calls < 1:
                raise RegistrationError("E_REVIEW_BINDING", "registration committed without an official in-lock gate call")
            grant_seq = grant_event["seq"]

        signed_path = ROOT / "drawings/archive/DRW-0065.rev1.md"
        if not signed_path.is_file():
            raise RegistrationError("E_REGISTRATION_ARTIFACTS", "registration exists but signed archive is missing; supervisor adjudication required")
        signed_raw = signed_path.read_bytes()
        signed_block, signed_findings = drawing.parse_document_bytes(signed_raw)
        if signed_findings or signed_block is None:
            print(json.dumps({"ok": False, "code": "E_SIGNED_PARSE", "findings": signed_findings}, ensure_ascii=False, sort_keys=True))
            return 2
        verify_registration(registration, block, candidate_raw, signed_raw, signed_block)
        if review_moment(signed_block["confirmation"].get("at")) < completed:
            raise RegistrationError("E_REVIEW_BINDING", "signed confirmation predates review completion")
        report_seal.assert_identity()
        candidate_seal.assert_identity()
        if REVIEW.read_bytes() != report_raw or CANDIDATE.read_bytes() != candidate_raw:
            raise RegistrationError("E_REVIEW_BINDING", "sealed candidate/report bytes changed before receipt")

        owners = {}
        for path in ("src/codist/claims_check.py", "src/codist/claims.py", "tests/test_remediation_claims.py"):
            owner = ownership.owner_of(DRAWING_ID, path, root=ROOT)
            owners[path] = {"name": owner.name, "module": owner.module, "drawing": owner.drawing, "rule": owner.rule}
            if owner.name not in ("T01", f"{DRAWING_ID}/T01") or owner.drawing != DRAWING_ID:
                print(json.dumps({"ok": False, "code": "E_OWNER_BINDING", "path": path, "owner": owners[path]}, ensure_ascii=False, sort_keys=True))
                return 2
        receipt = {
            "schema": "codist/drw0065-registration-receipt@2",
            "ok": True,
            "at": clock.utc_now().astimezone().isoformat(timespec="seconds"),
            "drawing_id": DRAWING_ID,
            "revision": REVISION,
            "drawing_hash": registration["payload"]["drawing_hash"],
            "registration_seq": registration["seq"],
            "grant_seq": grant_seq,
            "recovered_registration": recovered,
            "prior_receipt_sha256": prior_receipt_sha256,
            "reviewed_source_sha256": sha(candidate_raw),
            "reviewed_source_bytes_len": len(candidate_raw),
            "signed_archive_sha256": sha(signed_raw),
            "signed_archive_bytes_len": len(signed_raw),
            "review_report": REVIEW.relative_to(ROOT).as_posix(),
            "review_report_sha256": sha(report_raw),
            "dry_run_binding_sha256": dry_facts["sha256"],
            "review_binding_receipt_sha256": review_binding["sha256"],
            "prd_rev54_legalization": legal_facts,
            "review_validation": review_facts,
            "review_lock_binding": {
                "mode": "sealed-actual-path-no-legacy",
                "sealing": "Windows CreateFileW with FILE_FLAG_OPEN_REPARSE_POINT and file identity checks; file handles deny write/delete sharing; ancestor handles deny delete sharing; legacy fallback is fail-closed by an official-gate profile guard",
                "report_sha256": sha(report_raw),
                "candidate_sha256": sha(candidate_raw),
                "placeholder_absent": True,
                "official_gate_preflight": "pass",
                "official_gate_call_count": gate_calls,
                "registration_committed": True,
                "registration_recovered": recovered,
                "proof": (
                    "Exact registration recovered only because a prior receipt already proved this report SHA; the original in-lock gate was not re-executed."
                    if recovered else
                    "The official in-lock gate ran against the same sealed report path; a profile guard aborts on any review_record_gate._legacy call; the candidate is sealed to the reviewed bytes."
                ),
            },
            "pins": drawing_review_pins(block),
            "owners": owners,
        }
        atomic_write(RECEIPT, (json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    print(json.dumps({"ok": True, **receipt}, ensure_ascii=False, sort_keys=True))
    return 0


def main() -> int:
    try:
        return _run()
    except RegistrationError as exc:
        print(json.dumps({"ok": False, "code": exc.code, "detail": exc.detail}, ensure_ascii=False, sort_keys=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
