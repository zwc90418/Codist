"""Run the independent full-scope first-pin review for DRW-0065."""

from __future__ import annotations

import json
import subprocess
import sys
import uuid
from contextlib import ExitStack
from pathlib import Path

import register_drw0065 as reg


def _start() -> int:
    root = reg.ROOT
    try:
        candidate = (root / reg.CANDIDATE_PATH).read_bytes()
        block, findings = reg.drawing.parse_document_bytes(candidate)
        if findings or block is None:
            raise reg.RegistrationError("E_REVIEW_BINDING", "invalid first-pin candidate")
        dry_facts = reg.require_dry_run_binding(root, candidate, block)
        approved = {row["path"]: row["sha256"] for row in dry_facts["materials"]}
        with ExitStack() as seals:
            for path in reg.FIRST_PIN_SOURCES:
                seals.enter_context(reg.sealed_path(root / path))
            sources = reg.checked_sources(root, reg.FIRST_PIN_SOURCES, approved)
            checked = reg.load_checked(root, sources, reg.FIRST_PIN_MODULES)
        return checked.main(sources)
    except (reg.RegistrationError, reg.dry_run.DryRunError, OSError, ValueError) as exc:
        return reject(exc)


def reject(exc: Exception) -> int:
    print(json.dumps({"ok": False, "code": getattr(exc, "code", "E_REVIEW_BINDING"),
                      "detail": getattr(exc, "detail", str(exc))}, ensure_ascii=False), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(_start())


from append_prd_rev54_legalization_override import PRD_PATH
from build_drw0065_review_prompt import build_prompt
from build_drw0065_review_prompt_supplement import SUPPLEMENTAL, supplement_prompt
import run_agy_review_evidence as carbon
from run_agy_review_evidence import file_identity
from run_drw0065_bootstrap_with_snapshot import PreparedLedger, WrapperError
from codist.ledger_codes import LedgerError

ROOT = reg.ROOT
PROMPT = ROOT / reg.REVIEW_PROMPT
REPORT = ROOT / reg.REVIEW_PATH
ERROR = "E_REVIEW_BINDING"
PIN_FILES = ("prd/REGISTRY.json", "prd/PRD-0001.rev54.json", "arch/ARCH-0001.rev76.md")


def read_supplements(root: Path) -> dict[str, bytes]:
    return {path: (root / path).read_bytes() for path in SUPPLEMENTAL}


def review_supplements(materials: dict[str, bytes], prd: dict, dry_supplements: dict[str, bytes]) -> dict[str, bytes]:
    return dry_supplements | carbon.line_views(materials, PRD_PATH, prd)


def check_instruction(prompt: bytes, dry_facts: dict, prd: dict, supplements: dict[str, bytes]) -> None:
    expected = supplement_prompt(build_prompt(dry_facts, prd).decode("utf-8"), dry_facts, supplements)
    if prompt != expected:
        raise reg.RegistrationError(ERROR, "first-pin instructions differ from the approved prompt builders")


def replay_attempt(artifacts: dict[str, bytes], prompt: bytes, materials: dict[str, bytes], prd: dict,
                   *, root: Path, dry_supplements: dict[str, bytes], deadline_ns: int | None = None) -> dict:
    return carbon.replay(artifacts, prompt, materials, root=root, budget_s=reg.REVIEW_BUDGET_S,
                         parts=carbon.part_keys(prd), deadline_ns=deadline_ns,
                         supplements=review_supplements(materials, prd, dry_supplements))


def attempt_document(run: str, artifacts: dict[str, bytes], sources: dict[str, bytes], proof: dict) -> dict:
    return {
        "run": run,
        "files": reg.manifest_for({name: artifacts[name] for name in carbon.ATTEMPT_FILES}),
        "implementation": reg.manifest_for(sources),
        **proof["binding"],
    }


def assemble_report(
    answer_raw: bytes, candidate_raw: bytes, block: dict, prd: dict, materials: dict[str, bytes],
    *, at: str, reviewer_session: str, sandbox: str, authors: dict[str, str],
) -> tuple[dict, bytes]:
    manifest = reg.manifest_for(materials)
    answer = reg.checked_path_answer(answer_raw, manifest, code=ERROR)
    coverage = reg.checked_review_coverage(answer, prd, materials)
    rubric = answer["rubric"]
    if (
        not isinstance(rubric, dict) or set(rubric) != {"questions", "ac_verdicts"}
        or not isinstance(rubric["questions"], dict)
        or set(rubric["questions"]) != {q.id for q in reg.review_rubric.DRAWING_QUESTIONS}
        or not isinstance(rubric["ac_verdicts"], dict) or set(rubric["ac_verdicts"]) != {"AC-238"}
    ):
        raise reg.RegistrationError(ERROR, "review answer must contain drawing-four and exactly the AC-238 verdict")
    if (answer["conclusion"] == "pass") != (answer["findings"] == []):
        raise reg.RegistrationError(ERROR, "review findings do not match the conclusion")
    report = {
        "schema": reg.review_schema.SCHEMA,
        "type": "drawing",
        "mode": "baseline",
        "stage": "已出图未开工",
        "input": {
            "artifact": {
                "kind": "drawing", "id": reg.DRAWING_ID, "rev": reg.REVISION,
                "label": "DRW-0065.md", "path": reg.CANDIDATE_PATH,
                "sha256": reg.sha(candidate_raw), "bytes_len": len(candidate_raw),
            },
            "pins": reg.drawing_review_pins(block),
            "rubric": reg.review_schema.RUBRIC,
            "materials": {row["path"]: row["sha256"] for row in manifest},
        },
        "coverage": coverage,
        "findings": answer["findings"],
        "exits": [],
        "conclusion": answer["conclusion"],
        "reviewer": reg.independent_reviewer(reviewer_session, sandbox, authors),
        "at": at,
        "brief": answer["brief"],
        "rubric": rubric,
    }
    problems, canonical = reg.review_schema.validate_report(report)
    if problems:
        raise reg.RegistrationError(ERROR, json.dumps(problems, ensure_ascii=False, sort_keys=True))
    return report, canonical + b"\n"


def check_official_report() -> None:
    proc = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", "-m", "codist.review", "check", "--type", "drawing", str(REPORT), "--json"],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", check=False,
    )
    if proc.returncode != 0:
        raise reg.RegistrationError(ERROR, f"official review check exit {proc.returncode}: {proc.stdout}{proc.stderr}")


def _run(sources: dict[str, bytes]) -> int:
    binding_path = ROOT / reg.REVIEW_BINDING
    answer_path = ROOT / reg.REVIEW_ANSWER
    ledger = PreparedLedger(ROOT)
    if reg.find_registration(ledger.prepare()) is not None:
        raise reg.RegistrationError(ERROR, "candidate is already registered")

    candidate_path = ROOT / reg.CANDIDATE_PATH
    candidate_raw = candidate_path.read_bytes()
    block, findings = reg.drawing.parse_document_bytes(candidate_raw)
    if findings or block is None:
        raise reg.RegistrationError("E_CANDIDATE_PARSE", "invalid candidate machine block")
    dry_facts = reg.require_dry_run_binding(ROOT, candidate_raw, block)
    prompt_raw = PROMPT.read_bytes()
    reg.check_review_prompt(prompt_raw, dry_facts)
    materials = reg.material_bytes(ROOT, candidate_raw=candidate_raw)
    manifest = reg.manifest_for(materials)
    if manifest != dry_facts["materials"]:
        raise reg.RegistrationError(ERROR, "review materials changed before the model")
    pin_bytes = {path: (ROOT / path).read_bytes() for path in PIN_FILES}
    prd = reg.load_registered_prd(block)
    arch = reg.load_registered_arch(block)
    dry_supplements = read_supplements(ROOT)
    check_instruction(prompt_raw, dry_facts, prd, dry_supplements)
    authors = reg.candidate_authors(ROOT)
    started_at = reg.clock.utc_now().isoformat()
    if reg.review_moment(started_at) < reg.review_moment(dry_facts["dry_run_at"]):
        raise reg.RegistrationError(ERROR, "review start predates the current dry run")
    run = uuid.uuid4().hex
    attempt = ROOT / reg.REVIEW_ATTEMPT_DIR / f"carbon-review-{run}"
    print(f"Carbon review attempt: {attempt}", file=sys.stderr)
    with ExitStack() as source_seals:
        for path in (*sources, *reg.AUTHOR_LOGS, *dry_supplements):
            source_seals.enter_context(reg.sealed_path(ROOT / path))
        author_logs = reg.author_log_manifest(ROOT)
        if reg.candidate_authors(ROOT) != authors or read_supplements(ROOT) != dry_supplements:
            raise reg.RegistrationError(ERROR, "first-pin author chain or supplements changed before review launch")
        approved = {row["path"]: row["sha256"] for row in manifest}
        if reg.checked_sources(ROOT, reg.FIRST_PIN_SOURCES, approved) != sources:
            raise reg.RegistrationError(ERROR, "first-pin runtime source changed")
        baseline_sources = {path: sources[path] for path in reg.LEGALIZATION_SOURCES}
        baseline = reg.load_legalization(ROOT, baseline_sources)
        events = ledger.verified_events()
        legal_event = baseline.override.require_unused_override(events)
        baseline.validate_published(
            ROOT, events, legal_event, approved[reg.LEGALIZATION_REPORT_PATH], approved[reg.LEGALIZATION_BINDING_PATH],
            seals=source_seals, sources=baseline_sources,
        )
        attempt.mkdir()
        deadline_ns = carbon.review_deadline(reg.REVIEW_BUDGET_S)
        parts = carbon.part_keys(prd)
        artifacts = carbon.run_model(
            carbon.build_input(prompt_raw, materials, review_supplements(materials, prd, dry_supplements), parts=parts),
            attempt, root=ROOT, budget_s=reg.REVIEW_BUDGET_S, deadline_ns=deadline_ns, code=ERROR, parts=parts,
        )
    model_completed_at = reg.clock.utc_now().isoformat()
    proof = replay_attempt(artifacts, prompt_raw, materials, prd, root=ROOT, dry_supplements=dry_supplements,
                           deadline_ns=deadline_ns)
    answer_raw = artifacts["answer.json"]
    report, raw = assemble_report(
        answer_raw, candidate_raw, block, prd, materials, at=started_at,
        reviewer_session=proof["session"], sandbox=proof["sandbox"], authors=authors,
    )
    carbon.check_deadline(deadline_ns, reg.REVIEW_BUDGET_S)
    (attempt / "report.json").write_bytes(raw)
    artifacts["report.json"] = raw
    if report["conclusion"] != "pass":
        raise reg.RegistrationError(ERROR, "review rejects the candidate; see the preserved attempt report")
    attempt_binding = attempt_document(run, artifacts, sources, proof)

    def require_current_inputs() -> None:
        if (
            candidate_path.read_bytes() != candidate_raw or PROMPT.read_bytes() != prompt_raw
            or reg.require_dry_run_binding(ROOT, candidate_raw, block) != dry_facts
            or read_supplements(ROOT) != dry_supplements
            or any((ROOT / path).read_bytes() != previous for path, previous in pin_bytes.items())
            or reg.candidate_authors(ROOT) != authors
            or reg.author_log_manifest(ROOT) != author_logs
        ):
            raise reg.RegistrationError(ERROR, "review inputs changed while the model or official check ran")

    review_facts = reg.validate_review_snapshot(
        raw, block, prd, arch_block=arch, candidate_raw=candidate_raw,
        expected_materials=report["input"]["materials"],
    )

    def require_published_outputs() -> None:
        if (
            file_identity(REPORT) != published_report or file_identity(answer_path) != published_answer
            or REPORT.read_bytes() != raw or answer_path.read_bytes() != answer_raw
        ):
            raise reg.RegistrationError(ERROR, "review output changed during official check or binding")

    published_binding = published_answer = published_report = None
    try:
        with ledger.locked():
            require_current_inputs()
            if any(path.exists() for path in (answer_path, REPORT, binding_path)):
                raise reg.RegistrationError(ERROR, "a review already occupies the official output paths")
            reg.atomic_write(answer_path, answer_raw)
            published_answer = file_identity(answer_path)
            reg.atomic_write(REPORT, raw)
            published_report = file_identity(REPORT)
        with ExitStack() as seals:
            report_seal = seals.enter_context(reg.sealed_path(REPORT, readonly_ancestors={ROOT / "reviews"}))
            for name in carbon.ATTEMPT_FILES:
                path = attempt / name
                seals.enter_context(reg.sealed_path(path))
                if path.read_bytes() != artifacts[name]:
                    raise reg.RegistrationError(ERROR, "original Carbon review output changed")
            require_published_outputs()
            check_official_report()
            with ledger.locked():
                require_current_inputs()
                report_seal.assert_identity()
                require_published_outputs()
                if binding_path.exists():
                    raise reg.RegistrationError(ERROR, "another review binding appeared during the official check")
                binding = reg.review_binding_document(
                    candidate_raw, block, dry_facts, prompt_raw, answer_raw, raw,
                    coverage=report["coverage"], authors=authors, reviewer_session=proof["session"],
                    sandbox=proof["sandbox"], review_elapsed_ms=proof["elapsed_ms"], started_at=started_at,
                    attempt=attempt_binding, author_logs=author_logs,
                    model_completed_at=model_completed_at, completed_at=reg.clock.utc_now().isoformat(),
                )
                reg.atomic_write(binding_path, (json.dumps(binding, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
                published_binding = file_identity(binding_path)
                # Recheck the actual output paths after releasing the seal, still under the ledger lock.
                seals.close()
                require_published_outputs()
    except BaseException:
        # The seal has released its Windows handles. Clean only this run's outputs.
        with reg.Ledger(ROOT).locked():
            if published_binding is not None and file_identity(binding_path) == published_binding:
                binding_path.unlink(missing_ok=True)
            if not binding_path.exists():
                if published_report is not None and file_identity(REPORT) == published_report:
                    REPORT.unlink(missing_ok=True)
                if published_answer is not None and file_identity(answer_path) == published_answer:
                    answer_path.unlink(missing_ok=True)
        raise
    print(json.dumps({
        "ok": True, "report": reg.REVIEW_PATH, "binding_receipt": reg.REVIEW_BINDING,
        "report_sha256": reg.sha(raw), "materials": len(manifest), "review": review_facts,
        "official_review_check": "pass",
    }, ensure_ascii=False, sort_keys=True))
    return 0


def main(sources: dict[str, bytes]) -> int:
    try:
        return _run(sources)
    except (reg.RegistrationError, reg.dry_run.DryRunError, WrapperError, LedgerError,
            OSError, ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        return reject(exc)
