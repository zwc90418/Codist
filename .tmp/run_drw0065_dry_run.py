"""Run the official read-only DRW-0065 dry run and bind its accepted output."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import register_drw0065 as reg
from run_agy_review_evidence import _ReviewJob
from codist import clock, dispatch, drawing, dry_run
from codist.ledger_store import Ledger

ROOT = reg.ROOT
MODEL = "gemini-4-neon-high"
BUDGET_S = 3600
KILL_WAIT_S = 5


def preserve_failed_stream(log: bytes) -> None:
    try:
        temp_root = reg.outside_repo_temp(ROOT, code="E_DRY_RUN_BINDING")
        with tempfile.NamedTemporaryFile(
            prefix="codist-drw0065-failed-", suffix=".stream.jsonl", dir=temp_root, delete=False,
        ) as output:
            output.write(log)
    except (OSError, reg.RegistrationError) as exc:
        print(f"Could not preserve agy stream-json log: {exc}", file=sys.stderr)
    else:
        print(f"Preserved agy stream-json log ({len(log)} bytes): {output.name}", file=sys.stderr)


def run_agy_process(argv: list[str], *, env: dict[str, str], deadline_ns: int, stdout_path: Path, stderr_path: Path) -> int:
    if time.monotonic_ns() >= deadline_ns:
        raise reg.RegistrationError("E_DRY_RUN_BINDING", f"dry run exceeded {BUDGET_S}s budget")
    job = _ReviewJob()
    process = None
    attached = timed_out = False
    cleanup = []
    try:
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            process = subprocess.Popen(
                argv, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                creationflags=0x4 | subprocess.CREATE_NO_WINDOW,  # CREATE_SUSPENDED
            )
        job.attach(process)
        attached = True
        if time.monotonic_ns() >= deadline_ns:
            raise subprocess.TimeoutExpired(argv, BUDGET_S)
        job.resume(process)
        code = process.wait(timeout=max(0, (deadline_ns - time.monotonic_ns()) / 1_000_000_000))
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            job.terminate()
        except OSError as exc:
            cleanup.append(f"TerminateJobObject failed: {exc}")
    finally:
        try:
            job.close()
        except OSError as exc:
            cleanup.append(f"CloseHandle failed: {exc}")
        if process is not None and process.returncode is None:
            if not attached:
                try:
                    process.kill()
                except OSError as exc:
                    cleanup.append(f"could not stop suspended executor: {exc}")
            try:
                process.wait(timeout=KILL_WAIT_S)
            except (OSError, subprocess.TimeoutExpired) as exc:
                cleanup.append(f"executor did not exit within {KILL_WAIT_S}s of termination: {exc}")
    if timed_out:
        raise reg.RegistrationError("E_DRY_RUN_BINDING", ". ".join([f"dry run exceeded {BUDGET_S}s budget", *cleanup]))
    if cleanup:
        raise reg.RegistrationError("E_DRY_RUN_BINDING", ". ".join(cleanup))
    return code


def run_model(active: dispatch.DispatchSpec, workspace: Path) -> tuple[int, bytes, bytes]:
    prompt_raw = (workspace / active.prompt_path).read_bytes()
    if b"\r" in prompt_raw:
        raise reg.RegistrationError("E_DRY_RUN_BINDING", "dry-run prompt must use LF newlines")
    temp_root = reg.outside_repo_temp(ROOT, code="E_DRY_RUN_BINDING")
    with tempfile.TemporaryDirectory(prefix="codist-drw0065-dry-", dir=temp_root) as temp:
        scratch = Path(temp)
        stream = scratch / "agy.stream.jsonl"
        diagnostics = scratch / "agy.cli.log"
        stderr_path = scratch / "agy.stderr.log"
        env = dict(os.environ)
        env.update({
            "HTTP_PROXY": "http://127.0.0.1:10808",
            "HTTPS_PROXY": "http://127.0.0.1:10808",
            "ALL_PROXY": "socks5h://127.0.0.1:10808",
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        code = run_agy_process([
            "agy", "--output-format", "stream-json", "--model", MODEL,
            "--mode", "plan", "--sandbox", "--dangerously-skip-permissions",
            "--add-dir", str(ROOT), "--print-timeout", f"{BUDGET_S}s",
            "--log-file", str(diagnostics), "--print=" + prompt_raw.decode("utf-8"),
        ], env=env, deadline_ns=time.monotonic_ns() + BUDGET_S * 1_000_000_000,
           stdout_path=stream, stderr_path=stderr_path)
        log = stream.read_bytes()
        if code != 0:
            preserve_failed_stream(log)
            with stderr_path.open("rb") as output:
                print(output.read(4096).decode("utf-8", errors="replace"), file=sys.stderr)
            return code, b"", log
        try:
            cli_log = diagnostics.read_bytes()
            for marker in (b"enabling terminal sandbox for this session", b"applying agent mode plan"):
                if marker not in cli_log:
                    raise reg.RegistrationError("E_DRY_RUN_BINDING", f"agy CLI did not confirm required mode: {marker.decode('ascii')}")
            result = reg.checked_agy_result(log, root=ROOT)
            answer_raw = result["response"].encode("utf-8")
        except (OSError, reg.RegistrationError, UnicodeError, RecursionError):
            preserve_failed_stream(log)
            raise
        return 0, answer_raw, log


def _run() -> int:
    if Path(tempfile.gettempdir()).resolve().is_relative_to(ROOT.resolve()):
        raise reg.RegistrationError("E_DRY_RUN_BINDING", "official dry-run workspace must be outside the repository")
    candidate_path = ROOT / reg.CANDIDATE_PATH
    prompt_path = ROOT / reg.DRY_RUN_PROMPT
    candidate_raw = candidate_path.read_bytes()
    prompt_raw = prompt_path.read_bytes()
    block, findings = drawing.parse_document_bytes(candidate_raw)
    if findings or block is None:
        raise reg.RegistrationError("E_CANDIDATE_PARSE", "invalid candidate machine block")
    materials = reg.material_bytes(ROOT, candidate_raw=candidate_raw)
    manifest = reg.manifest_for(materials)
    reg.check_prompt_manifest(prompt_raw, manifest)
    spec = dispatch.DispatchSpec(
        dispatch_id="D-dry-DRW-0065", kind="worker", target=reg.DRAWING_ID,
        runner=dispatch.Runner(channel="agy", vendor="google", model=MODEL, readonly=True),
        timeout_s=BUDGET_S, prompt_path=reg.DRY_RUN_PROMPT, prompt_sha256=reg.sha(prompt_raw),
        worker_type="code", artifact_kind="drawing", stage="drawing",
        drawing_id=reg.DRAWING_ID, drawing_revision=reg.REVISION,
    )
    at = clock.utc_now().isoformat()
    answer_raw = b""
    read_summary = []
    log: bytes | None = None

    def runner(active: dispatch.DispatchSpec, workspace: Path) -> dispatch.RawResult:
        nonlocal answer_raw, read_summary, log
        try:
            if (
                (workspace / reg.CANDIDATE_PATH).read_bytes() != candidate_raw
                or (workspace / active.prompt_path).read_bytes() != prompt_raw
                or reg.approved_manifest(ROOT) != manifest
            ):
                raise reg.RegistrationError("E_DRY_RUN_BINDING", "candidate, prompt or materials changed before the model")
            # The official repo guard excludes this dispatch directory and the ledger.
            dispatch_paths = (str(Path(reg.DRY_RUN_PROMPT).parent), "ledger")
            before = dry_run._snapshot(ROOT, dispatch_paths)
            try:
                exit_code, raw, stream = run_model(active, workspace)
                if exit_code == 0:
                    log = stream
            finally:
                if dry_run._snapshot(ROOT, dispatch_paths) != before:
                    raise dry_run.DryRunError("E_DRY_RUN_WROTE_REPO", "real DRW-0065 dispatch directory changed while the model ran")
            if exit_code != 0:
                return dispatch.RawResult(exit_code, "")
            reg.checked_dry_run_answer(raw, manifest)
            read_summary = reg.checked_agy_read_receipts(stream, materials, root=ROOT, code="E_DRY_RUN_BINDING")
            answer_raw = raw
            return dispatch.RawResult(0, raw.decode("utf-8"))
        except (OSError, reg.RegistrationError) as exc:
            print(str(exc), file=sys.stderr)
            return dispatch.RawResult(2, "")

    try:
        result = dry_run.run(ROOT, spec, at=at, runner=runner)
        record = dry_run.record_path(ROOT, reg.DRAWING_ID)
        if result.get("status") != "dry_run" or result.get("record") != record.relative_to(ROOT).as_posix():
            raise reg.RegistrationError("E_DRY_RUN_BINDING", "official dry-run result did not identify its record")
        ledger = Ledger(ROOT)
        with ledger.locked():
            dry_run._require_before_registration(ledger, reg.DRAWING_ID, reg.REVISION)
            if prompt_path.read_bytes() != prompt_raw or reg.approved_manifest(ROOT) != manifest:
                raise reg.RegistrationError("E_DRY_RUN_BINDING", "prompt or materials changed during the dry run")
            answer = reg.checked_dry_run_answer(answer_raw, manifest)
            record_raw = record.read_bytes()
            binding = None
            if answer["gaps"] == []:
                binding = reg.dry_run_binding(
                    candidate_raw, block, prompt_raw, manifest, answer_raw, record_raw, at=at, read_summary=read_summary,
                )
            else:
                report = dry_run._report(answer_raw.decode("utf-8"), block)
                if record_raw != dry_run._format_record(block, at, report).encode("utf-8"):
                    raise reg.RegistrationError("E_DRY_RUN_BINDING", "official dry-run record differs from the answer")
            reg.atomic_write(ROOT / reg.DRY_RUN_ANSWER, answer_raw)
            if binding is not None:
                raw = (json.dumps(binding, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
                reg.atomic_write(ROOT / reg.DRY_RUN_BINDING, raw)
            else:
                (ROOT / reg.DRY_RUN_BINDING).unlink(missing_ok=True)
    except Exception:
        # run_model already preserves its own failures. Keep successful model output
        # available through the official report and the locked evidence checks.
        if log is not None:
            preserve_failed_stream(log)
        raise
    print(json.dumps({**result, "gaps": len(answer["gaps"]), "candidate_binding": reg.DRY_RUN_BINDING if binding is not None else None}, ensure_ascii=False, sort_keys=True))
    return 0


def main() -> int:
    try:
        return _run()
    except (dry_run.DryRunError, reg.RegistrationError) as exc:
        print(json.dumps({"ok": False, "code": exc.code, "detail": exc.detail}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
