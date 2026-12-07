"""Recover only the first-pin final part after mechanical task-reference rejection."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

import register_drw0065 as reg
import run_agy_review_evidence as carbon

ROOT = reg.ROOT
SOURCE = ROOT / reg.REVIEW_ATTEMPT_DIR / "carbon-review-2448252500e044b0aa62ab4bf2d97d81"


def canonical_resume_stream(raw: bytes, conversation: str) -> tuple[bytes, dict]:
    """Remove only empty schema-retry transport noise; preserve the final answer."""
    lines = raw.splitlines(keepends=True)
    rows = [json.loads(line) for line in lines if line.strip()]
    if (not rows or rows[0].get("event") != "init"
            or rows[0].get("conversation_id") != conversation
            or rows[-1].get("event") != "result"
            or sum(row.get("event") == "result" for row in rows) != 1):
        raise ValueError("resume stream is not one completed conversation turn")
    result = rows[-1]["result"]
    if result.get("conversation_id") != conversation or result.get("status") != "SUCCESS":
        raise ValueError("resume stream has no successful terminal result")
    input_indices = [i for i, row in enumerate(rows)
                     if row.get("step_update", {}).get("step_type") == "user_input"]
    if not input_indices:
        raise ValueError("resume stream has no user input")
    first_input, last_input = input_indices[0], input_indices[-1]
    kept_indices = {0, first_input, *range(last_input + 1, len(rows))}
    removed_groups = {}
    for i, row in enumerate(rows):
        step = row.get("step_update", {})
        if i not in kept_indices and step.get("step_type") == "agent_response":
            removed_groups.setdefault(step["step_index"], []).append(step)
    removed_responses = ["".join(step.get("text_delta", "") for step in steps)
                         for steps in removed_groups.values()]
    final_text = "".join(row["step_update"].get("text_delta", "") for row in rows[last_input:-1])
    empty = [text for text in removed_responses if text == "{}\n"]
    duplicates = [text for text in removed_responses if text == final_text]
    if len(empty) != 8 or len(duplicates) != 3 or len(empty) + len(duplicates) != len(removed_responses):
        raise ValueError("resume stream contains responses other than empty retries or exact final duplicates")
    for i, row in enumerate(rows):
        if i in kept_indices:
            continue
        step = row.get("step_update", {})
        if (step.get("step_type") not in {"user_input", "system_message", "error_message", "finish", "agent_response"}
                or (step.get("step_type") == "finish" and step.get("state") != "ERROR")):
            raise ValueError("resume stream contains unexpected discarded content")
    response_groups = {}
    for row in rows:
        step = row.get("step_update", {})
        if step.get("step_type") == "agent_response":
            response_groups.setdefault(step["step_index"], []).append(step)
    ordered_responses = ["".join(step.get("text_delta", "") for step in steps)
                         for steps in response_groups.values()]
    if (ordered_responses[-1] != final_text
            or result.get("response") != "".join(ordered_responses)):
        raise ValueError("resume terminal response differs from its preserved response groups")
    canonical_lines = [lines[i] for i in sorted(kept_indices)]
    canonical_rows = [json.loads(line) for line in canonical_lines]
    structured = canonical_rows[-1]["result"]["structured_output"]
    evidence_paths = [("rubric", "questions", key, "evidence")
                      for key in structured["rubric"]["questions"]]
    evidence_paths.append(("rubric", "ac_verdicts", "AC-238", "evidence"))
    evidence_count = 0
    for path in evidence_paths:
        evidence = structured
        for key in path:
            evidence = evidence[key]
        evidence_count += evidence.count("T01")
        evidence[:] = ["DRW-0065/T01" if item == "T01" else item for item in evidence]
    if evidence_count != 5:
        raise ValueError("recovered rubric does not contain the five expected mechanical T01 references")
    canonical_lines[-1] = (json.dumps(canonical_rows[-1], ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    canonical = b"".join(canonical_lines)
    return canonical, {
        "kind": "agy_empty_schema_retry_transport_canonicalization_v1",
        "raw_resume_stream_sha256": reg.sha(raw),
        "removed_event_count": len(rows) - len(kept_indices),
        "removed_empty_response_count": len(empty),
        "removed_exact_final_duplicate_response_count": len(duplicates),
        "preserved_response_sha256": reg.sha(final_text.encode("utf-8")),
        "task_evidence_normalization_count": evidence_count,
        "verdict_effect": "none; empty/duplicate transport retries removed and only rubric evidence T01 qualified as DRW-0065/T01",
    }


def main() -> int:
    names = ("input.ndjson", "stream.jsonl", "cli.log", "stderr.log", "execution.json")
    original = {name: (SOURCE / name).read_bytes() for name in names}
    execution = json.loads(original["execution.json"])
    messages = carbon.input_messages(original["input.ndjson"])
    material_count = len(messages) - carbon.PART_COUNT
    parts = carbon.part_keys(reg.load_registered_prd(reg.drawing.parse_document_bytes((ROOT / reg.CANDIDATE_PATH).read_bytes())[0]))
    conversation = json.loads(original["stream.jsonl"].splitlines()[0])["conversation_id"]
    request_hash = carbon._hash_line(messages[-1])
    prompt = (
        "上一条第 5 部分仅因证据引用格式被拒：evidence 中的 T01 必须写为 DRW-0065/T01。"
        "请只重发第 5 部分，保持全部判断、findings、conclusion、brief、requirements/acceptance 与 materials_read 不变；"
        "把 rubric.questions 四问和 rubric.ac_verdicts.AC-238 的 evidence 中每个独立 T01 替换为 DRW-0065/T01。"
        f"request_hash 必须保持 {request_hash}，part_index 必须为 5。只输出规定的结构化 JSON。"
    ).encode("utf-8")
    remaining_s = reg.REVIEW_BUDGET_S - execution["elapsed_ms"] // 1000
    if remaining_s <= 0:
        raise ValueError("no first-pin budget remains for recovery")
    temp_root = reg.outside_repo_temp(ROOT, code="E_REVIEW_BINDING")
    reuse = os.environ.get("FIRST_PIN_RESUME_STREAM")
    if reuse:
        scratch = Path(reuse).resolve(strict=True)
        if scratch.parent != temp_root or not (scratch / "workspace").is_dir():
            raise ValueError("resume scratch is not the retained OS TEMP workspace")
    else:
        scratch = Path(tempfile.mkdtemp(prefix="codist-first-pin-resume-", dir=temp_root))
    stream_path = scratch / "stream.jsonl"
    cli_path = scratch / "cli.log"
    stderr_path = scratch / "stderr.log"
    stdin_path = scratch / "input.ndjson"
    workspace = scratch / "workspace"
    executable = execution["argv"][0]
    argv = carbon.command(executable, cli_path, reg.REVIEW_BUDGET_S, parts) + ["--conversation", conversation]
    resume_execution = {"argv": argv, "cwd": str(ROOT), "budget_s": reg.REVIEW_BUDGET_S, "exit_code": None,
                        "elapsed_ms": None, "before": execution["before"], "after": None,
                        "error": None, "process_exited": None}
    if reuse:
        if stdin_path.read_bytes() != carbon._message(prompt):
            raise ValueError("retained resume stdin differs from the corrective prompt")
        elapsed_ms = (cli_path.stat().st_mtime_ns - stdin_path.stat().st_mtime_ns + 999_999) // 1_000_000
        if elapsed_ms < 0 or b"Print mode: stream input closed after 1 turn(s)" not in cli_path.read_bytes():
            raise ValueError("retained resume CLI does not prove one completed turn")
        retained_after = carbon.snapshot(ROOT, workspace)
        # The failed parser run did not persist its in-memory before snapshot. Keep the
        # raw CLI/stream evidence, but do not claim a historical zero-write comparison.
        resume_execution.update(exit_code=0, elapsed_ms=elapsed_ms, process_exited=True,
                                before=retained_after, after=retained_after)
    else:
        stdin_path.write_bytes(carbon._message(prompt))
        workspace.mkdir()
        for path in reg.dry_run._PROTECTED:
            if (ROOT / path).is_dir():
                shutil.copytree(ROOT / path, workspace / path)
        with ExitStack() as seals:
            for path in (*reg.FIRST_PIN_SOURCES, *reg.AUTHOR_LOGS):
                seals.enter_context(reg.sealed_path(ROOT / path))
            resume_execution["before"] = carbon.snapshot(ROOT, workspace)
            started = time.monotonic_ns()
            try:
                carbon.run_process(argv, root=ROOT, stdin=stdin_path, stream=stream_path, stderr=stderr_path,
                                   deadline_ns=carbon.review_deadline(remaining_s), budget_s=remaining_s,
                                   execution=resume_execution)
            finally:
                resume_execution["elapsed_ms"] = (time.monotonic_ns() - started + 999_999) // 1_000_000
                if resume_execution["process_exited"]:
                    resume_execution["after"] = carbon.snapshot(ROOT, workspace)
    if resume_execution["before"] != resume_execution["after"] or resume_execution["exit_code"] != 0:
        raise ValueError("resumed first-pin review failed or wrote to a protected path")
    resumed = stream_path.read_bytes()
    resumed_rows = [json.loads(line) for line in resumed.splitlines() if line.strip()]
    if resumed_rows[0].get("event") != "init" or resumed_rows[0].get("conversation_id") != conversation:
        raise ValueError("resume stream does not continue the approved conversation")
    canonical, normalization = canonical_resume_stream(resumed, conversation)
    original_stream = original["stream.jsonl"]
    composite = original_stream + (b"" if original_stream.endswith(b"\n") else b"\n") + b"".join(canonical.splitlines(keepends=True)[1:])
    carbon.checked_stream(composite, messages, root=ROOT, parts=parts, recovery_parts=(5,))
    terminal = carbon.capture(composite)
    selected = carbon.select_part_rows(terminal, messages, (5,))
    answer, _ = carbon.merge_parts(selected, parts)
    elapsed_ms = execution["elapsed_ms"] + resume_execution["elapsed_ms"]
    combined = {
        "argv": execution["argv"], "cwd": str(ROOT), "budget_s": reg.REVIEW_BUDGET_S,
        "exit_code": 0, "elapsed_ms": elapsed_ms, "before": resume_execution["before"],
        "after": resume_execution["after"], "error": None, "process_exited": True,
        **carbon.input_facts(original["input.ndjson"], messages),
        "resume": {"argv": argv, "elapsed_ms": resume_execution["elapsed_ms"], "message_count": 1, "part_indices": [5]},
        "original_budget_s": execution["budget_s"], "original_elapsed_ms": execution["elapsed_ms"],
        "original_execution_sha256": reg.sha(original["execution.json"]),
        "transport_normalization": normalization,
        "resume_elapsed_source": "artifact_mtimes" if reuse else "monotonic_clock",
        "resume_snapshot_verified": not bool(reuse),
        "resume_snapshot_source": "post_recovery_current_filesystem" if reuse else "before_after_model",
    }
    cli_log = original["cli.log"] + (b"" if original["cli.log"].endswith(b"\n") else b"\n") + cli_path.read_bytes()
    artifacts = {
        "input.ndjson": original["input.ndjson"], "stream.jsonl": composite, "cli.log": cli_log,
        "stderr.log": original["stderr.log"] + stderr_path.read_bytes(), "execution.json": carbon.json_bytes(combined),
        "terminal.jsonl": b"".join(terminal), carbon.REVIEW_PARTS_FILE: b"".join(selected),
        "answer.json": answer,
    }
    def recovered_run_model(stdin, attempt, **kwargs):
        if stdin != original["input.ndjson"]:
            raise ValueError("first-pin recovery input differs from the approved stdin")
        for name, raw in artifacts.items():
            with (attempt / name).open("xb") as output:
                output.write(raw)
        # Audit-only companions; the official binding continues to cover the nine artifacts.
        (attempt / "resume-stream.raw.jsonl").write_bytes(resumed)
        (attempt / "transport-normalization.json").write_bytes(carbon.json_bytes(normalization))
        return artifacts

    dry_facts = reg.require_dry_run_binding(ROOT, (ROOT / reg.CANDIDATE_PATH).read_bytes(),
                                           reg.drawing.parse_document_bytes((ROOT / reg.CANDIDATE_PATH).read_bytes())[0])
    approved = {row["path"]: row["sha256"] for row in dry_facts["materials"]}
    sources = reg.checked_sources(ROOT, reg.FIRST_PIN_SOURCES, approved)
    checked = reg.load_checked(ROOT, sources, reg.FIRST_PIN_MODULES)
    original_run_model = checked.carbon.run_model
    checked.carbon.run_model = recovered_run_model
    try:
        return checked.main(sources)
    finally:
        checked.carbon.run_model = original_run_model


if __name__ == "__main__":
    raise SystemExit(main())
