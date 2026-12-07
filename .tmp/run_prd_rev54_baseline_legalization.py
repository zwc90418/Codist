"""Run the supervised, post-registration PRD rev54 baseline review."""

from __future__ import annotations

import json
import re
import sys
import uuid
from contextlib import ExitStack
from pathlib import Path

import register_drw0065 as reg


def _start() -> int:
    with ExitStack() as seals:
        for path in reg.LEGALIZATION_SOURCES:
            seals.enter_context(reg.sealed_path(reg.ROOT / path))
        sources = reg.legalization_sources(reg.ROOT)
        host = reg.load_legalization(reg.ROOT, sources)
    return host.main(sources)


if __name__ == "__main__":
    raise SystemExit(_start())


import append_prd_rev54_legalization_override as override
import read_prd_rev54_material as reader
import run_agy_review_evidence as carbon
from codist import clock, review_report, review_rubric, review_schema, review_store
from codist.ledger_store import Ledger, LedgerError

ROOT = reg.ROOT
REPORT_PATH = reg.LEGALIZATION_REPORT_PATH
RESULT_DIR = "dispatch/M10/REMEDIATION-V3"
BINDING_PATH = reg.LEGALIZATION_BINDING_PATH
BUDGET_S = reg.PRD_BASELINE_BUDGET_S
ERROR = "E_PRD54_LEGALIZATION"
QUESTIONS = review_rubric.PRD_BASELINE_QUESTIONS
ATTEMPT_FILES = carbon.ATTEMPT_FILES
COVERAGE_PATH = "reqdiscuss/codist/coverage.json"
CLAIMS_PATH = "reqdiscuss/codist/claims.json"
REASON_NUMBER = re.compile(r"\b(?:REQ|AC)-\d+\b|\d+", re.IGNORECASE)


def json_bytes(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")


def parse_json(raw: str | bytes):
    return json.loads(raw, object_pairs_hook=reg._unique_json_object)


def approved_bytes(root: Path) -> dict[str, bytes]:
    return {path: reader.material_path(root, path).read_bytes() for path in reader.MATERIAL_PATHS}


def build_prompt(materials: dict[str, bytes], prd: dict) -> bytes:
    manifest = reg.manifest_for(materials)
    keys = reg.review_keys(prd)
    questions = "\n".join(f"- {q.id} {q.title}（发现码 {q.code}）" for q in QUESTIONS)
    return f"""你是新的独立只读 agy {carbon.MODEL} 评审会话。对已注册 PRD-0001 rev54 的原始 Markdown 字节做全量 baseline。宿主分配全部 {len(keys['requirements'])} REQ 与 {len(keys['acceptance'])} AC，六问在最后一部分完成。历史 r4/r5 与正式 delta 仅供核对偏差；不能继承结论。一次性授权仅覆盖历史顺序和模式，不豁免任何 P0/P1/P2。

同一个会话已通过 stream-json stdin 的分块消息收到所有批准材料。前序材料块只用于确认接收。现在通读这些原始字节，按已配置 JSON Schema 提交本部分 structured_output。
{carbon.PART_INSTRUCTIONS}
{carbon.LINE_VIEW_INSTRUCTIONS}

六问逐题检查。证据栏使用实际讨论锚点（例如 codist/2026-12-06-remediation-v3#03）或实际 REQ 编号。
{questions}

每一部分只输出唯一键的 UTF-8 JSON 对象。以下 findings、conclusion、brief、rubric 规则仅适用于第 5 部分。
- findings 使用 codist/review@2 字段 id、severity（P0/P1/P2）、code、path、message、evidence，按实际问题补充 fix 或 subject。六问存在问题时使用该题固定码。发现证据应包含有效锚点或 REQ 引用。
- conclusion 为 pass 或 fail。任何发现、冲突或缺口均不得 pass。brief 为非空总结。
- rubric 只含 questions，键恰为上述六题，每题为 {{"verdict":"clear|finding","evidence":["实际锚点或 REQ 编号"]}}。
- materials_read 为下方材料路径，每份恰一次。
- requirements 和 acceptance 分别以该部分消息分配的 REQ 和 AC 编号为键，每项为 {{"verdict":"clear|conflict","reason":"简明具体理由","evidence":["批准路径:行号"]}}。使用 path:起行-止行。每项至少一个区间必须同时覆盖 prd/PRD-0001.md 的 codist-prd 机器块中本项的 req_id 和 statement 行（REQ），或 ac_id 和 criterion 行（AC）。区间不得包含同组其他条目的定义标记。单引编号或 REQ acceptance 下的 AC 交叉引用均不合格。每项理由须针对定义写出具体判断，禁止仅替换编号或数字的模板。

{reg.prompt_manifest(manifest)}
""".encode("utf-8")


def check_item_evidence(answer: dict, machine: dict, materials: dict[str, bytes]) -> None:
    # The common coverage check has already validated each row and line interval.
    lines = {path: raw.splitlines() for path, raw in materials.items()}
    definitions = carbon.definition_lines(lines[override.PRD_PATH], machine)
    for group, (id_field, text_field) in carbon.DEFINITION_FIELDS.items():
        reasons = {REASON_NUMBER.sub("#", " ".join(row["reason"].casefold().split()))
                   for row in answer[group].values()}
        if len(reasons) == 1:
            raise ValueError(f"all {group} judgments use the same placeholder reason after normalizing IDs and numbers")
        markers = {line for pair in definitions[group].values() for line in pair}
        for key, row in answer[group].items():
            id_line, text_line = definitions[group][key]
            other_markers = markers - {id_line, text_line}
            direct = False
            for location in row["evidence"]:
                match = reg.EVIDENCE_LOCATION.fullmatch(location)
                path, start, stop = match[1], int(match[2]), int(match[3] or match[2])
                if not any(line.strip() for line in lines[path][start - 1:stop]):
                    raise ValueError(f"{key} cites a blank evidence interval: {location}")
                if path != override.PRD_PATH:
                    continue
                if start <= id_line <= stop or start <= text_line <= stop:
                    if any(start <= line <= stop for line in other_markers):
                        raise ValueError(f"{key} evidence interval crosses another {group} definition: {location}")
                    direct |= start <= id_line <= text_line <= stop
            if not direct:
                raise ValueError(f"{key} needs one original PRD evidence interval containing both its {id_field} and {text_field} lines")


def check_question_evidence(questions: dict, materials: dict[str, bytes], req_refs: list[str]) -> None:
    anchors = set(parse_json(materials[COVERAGE_PATH])["anchors"])
    claims = parse_json(materials[CLAIMS_PATH])["claims"]
    anchors.update(claim["anchor"] for claim in claims.values())
    registered_reqs = set(req_refs)
    for question, row in questions.items():
        evidence = review_rubric.parse_evidence(row["evidence"])
        unknown = (set(evidence["req_refs"]) - registered_reqs) | (set(evidence["anchors"]) - anchors)
        if unknown:
            raise ValueError(f"{question} cites unknown registered REQ or discussion anchors: {sorted(unknown)}")


def normalize_definition_evidence(answer: dict, materials: dict[str, bytes], machine: dict) -> list[str]:
    """Replace only missing mechanical PRD definition citations, never verdicts."""
    lines = {path: raw.splitlines() for path, raw in materials.items()}
    definitions = carbon.definition_lines(lines[override.PRD_PATH], machine)
    changed = []
    for group, (id_field, text_field) in carbon.DEFINITION_FIELDS.items():
        markers = {line for pair in definitions[group].values() for line in pair}
        for key, row in answer[group].items():
            id_line, text_line = definitions[group][key]
            direct = False
            kept = []
            for location in row["evidence"]:
                match = reg.EVIDENCE_LOCATION.fullmatch(location)
                path, start, stop = match[1], int(match[2]), int(match[3] or match[2])
                if path != override.PRD_PATH:
                    kept.append(location)
                    continue
                valid = (start <= id_line <= text_line <= stop
                         and not any(start <= line <= stop for line in markers - {id_line, text_line}))
                if valid:
                    direct = True
                    kept.append(location)
            exact = f"{override.PRD_PATH}:{id_line}-{text_line}"
            row["evidence"] = kept if direct else [exact, *kept]
            if not direct:
                changed.append(key)
    return changed


def assemble_report(answer_raw: bytes, snapshot: dict, materials: dict[str, bytes], *,
                    at: str, session: str, sandbox: str, authors: dict) -> tuple[dict, bytes]:
    answer = reg.checked_path_answer(answer_raw, reg.manifest_for(materials), code=ERROR)
    normalize_definition_evidence(answer, materials, snapshot["machine"])
    coverage = reg.checked_review_coverage(answer, snapshot["machine"], materials)
    check_item_evidence(answer, snapshot["machine"], materials)
    coverage["tasks"] = []
    if (len(coverage["req_refs"]), len(coverage["ac_refs"])) != (214, 240):
        raise ValueError("the baseline requires 214 REQ and 240 AC")
    rubric = answer["rubric"]
    if (not isinstance(rubric, dict) or set(rubric) != {"questions"}
        or not isinstance(rubric["questions"], dict)
        or set(rubric["questions"]) != {q.id for q in QUESTIONS}):
        raise ValueError("expected exactly the six PRD baseline questions")
    if not isinstance(answer["findings"], list) or (answer["conclusion"] == "pass") != (answer["findings"] == []):
        raise ValueError("baseline pass requires zero findings of any severity")
    reviewer = reg.independent_reviewer(session, sandbox, authors)
    report = {
        "schema": review_schema.SCHEMA, "type": "prd", "mode": "baseline", "stage": "已完工",
        "input": {
            "artifact": {**override.OBJECT, "label": "PRD-0001 rev54", "path": override.PRD_PATH,
                         "sha256": reg.sha(materials[override.PRD_PATH]), "bytes_len": len(materials[override.PRD_PATH])},
            "pins": [], "rubric": review_schema.RUBRIC,
            "materials": {path: reg.sha(raw) for path, raw in materials.items()},
        },
        "coverage": coverage, "findings": answer["findings"], "exits": [],
        "conclusion": answer["conclusion"], "reviewer": {**reviewer, "session": session, "sandbox": sandbox},
        "at": at, "brief": answer["brief"], "rubric": rubric,
    }
    problems, canonical = review_schema.validate_report(report)
    if problems:
        raise ValueError(f"invalid PRD baseline report: {problems}")
    verdict = review_rubric.prd_baseline(report)
    if not verdict["ok"] or (report["conclusion"] == "pass" and verdict["findings"]):
        raise ValueError(f"PRD baseline rubric failed: {verdict['findings']}")
    check_question_evidence(rubric["questions"], materials, coverage["req_refs"])
    return report, canonical + b"\n"


def check_official_report(root: Path, raw: bytes) -> None:
    _, problems = review_report.ReviewReport.from_bytes(root, REPORT_PATH, raw, expected_type="prd")
    if problems:
        raise ValueError(f"official PRD review check: {problems}")


def override_fact(event: dict) -> dict:
    return {"seq": event["seq"], "hash": event["hash"], "capability_ref": override.CAPABILITY_REF,
            "scope": override.SCOPE}


def binding_document(run: str, event: dict, report: dict, *, artifacts: dict[str, bytes],
                     sources: dict[str, bytes], proof: dict, author_logs: list[dict]) -> dict:
    return {
        "schema": "codist/prd-rev54-legalization-binding@5",
        "run": run, "override": override_fact(event), "at": report["at"],
        "reviewer": report["reviewer"], "review_budget_s": BUDGET_S,
        "attempt_files": reg.manifest_for({name: artifacts[name] for name in ATTEMPT_FILES}),
        "implementation": reg.manifest_for(sources),
        "materials": report["input"]["materials"], "candidate_author_logs": author_logs,
        **proof["binding"], "review_elapsed_ms": proof["elapsed_ms"],
        "conclusion": report["conclusion"],
    }


def replay_attempt(artifacts: dict[str, bytes], snapshot: dict, materials: dict[str, bytes], *,
                   at: str, authors: dict, root: Path, deadline_ns: int | None = None) -> tuple[dict, bytes, dict]:
    if deadline_ns is None:
        deadline_ns = carbon.review_deadline(BUDGET_S)
    machine = snapshot["machine"]
    proof = carbon.replay(
        artifacts, build_prompt(materials, machine), materials,
        root=root, budget_s=BUDGET_S, parts=carbon.part_keys(machine), deadline_ns=deadline_ns,
        supplements=carbon.line_views(materials, override.PRD_PATH, machine),
        rubric_ids=[q.id for q in QUESTIONS],
    )
    normalized = parse_json(artifacts["answer.json"])
    changed = normalize_definition_evidence(normalized, materials, machine)
    if changed:
        proof["binding"]["citation_normalization"] = {"count": len(changed), "keys": changed}
    report, report_raw = assemble_report(
        artifacts["answer.json"], snapshot, materials, at=at, session=proof["session"],
        sandbox=proof["sandbox"], authors=authors,
    )
    carbon.check_deadline(deadline_ns, BUDGET_S)
    return report, report_raw, proof


def validate_published(root: Path, events: list[dict], event: dict, report_sha256: str, binding_sha256: str,
                       *, seals: ExitStack, sources: dict[str, bytes]) -> dict:
    """Rebuild the report from sealed stdin, stream, terminal and review parts at registration."""
    try:
        materials = {}
        for path in reader.MATERIAL_PATHS:
            source = reader.material_path(root, path)
            seals.enter_context(reg.sealed_path(source))
            materials[path] = source.read_bytes()
        check_inputs = override.check_registered_prd(root, events, materials=materials)
        override.check_authorization(materials[override.AUTHORIZATION_PATH])
        for path in (BINDING_PATH, REPORT_PATH, *reg.AUTHOR_LOGS):
            seals.enter_context(reg.sealed_path(root / path))
        binding_raw = (root / BINDING_PATH).read_bytes()
        if reg.sha(binding_raw) != binding_sha256:
            raise ValueError("PRD legalization binding differs from the approved DRW-0065 material")
        binding = parse_json(binding_raw)
        run = binding["run"]
        if not re.fullmatch(r"[0-9a-f]{32}", run):
            raise ValueError("invalid baseline attempt identity")
        attempt = root / RESULT_DIR / f"prd-rev54-legalization-{run}"
        for name in ATTEMPT_FILES:
            seals.enter_context(reg.sealed_path(attempt / name))
        artifacts = {name: (attempt / name).read_bytes() for name in ATTEMPT_FILES}
        report_raw = (root / REPORT_PATH).read_bytes()
        if reg.sha(report_raw) != report_sha256:
            raise ValueError("PRD baseline report differs from the approved DRW-0065 material")
        at = binding["at"]
        if not reg.review_moment(event["at"]) <= reg.review_moment(at) <= clock.utc_now():
            raise ValueError("baseline completion is outside the override and registration interval")
        report, rebuilt, proof = replay_attempt(
            artifacts, check_inputs, materials, at=at, authors=reg.candidate_authors(root), root=root,
        )
        check_official_report(root, rebuilt)
        actual = binding_document(run, event, report, artifacts=artifacts, sources=sources, proof=proof,
                                  author_logs=reg.author_log_manifest(root))
        if (report["conclusion"] != "pass" or rebuilt != report_raw or rebuilt != artifacts["report.json"]
            or binding != actual):
            raise ValueError("published baseline, report or binding does not prove an independent zero-finding review")
        return {"override": override_fact(event), "report_sha256": report_sha256,
                "binding_sha256": binding_sha256}
    except (OSError, UnicodeError, KeyError, TypeError, ValueError, IndexError, AttributeError, review_store.StoreError) as exc:
        raise reg.RegistrationError(ERROR, str(exc)) from exc


def run(sources: dict[str, bytes]) -> int:
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    event = override.require_unused_override(events)
    materials = approved_bytes(ROOT)
    snapshot = override.check_registered_prd(ROOT, events, materials=materials)
    override.check_authorization(materials[override.AUTHORIZATION_PATH])
    authors = reg.candidate_authors(ROOT)
    run_id = uuid.uuid4().hex
    attempt = ROOT / RESULT_DIR / f"prd-rev54-legalization-{run_id}"
    try:
        # Reserve the attempt before taking author seals on the same parent directory.
        attempt.mkdir()
        with ExitStack() as seals:
            for path in (*sources, *reg.AUTHOR_LOGS):
                seals.enter_context(reg.sealed_path(ROOT / path))
            author_logs = reg.author_log_manifest(ROOT)
            if reg.candidate_authors(ROOT) != authors:
                raise ValueError("legalization author chain changed before review launch")
            if reg.legalization_sources(ROOT) != sources:
                raise ValueError("legalization source changed before review launch")
            machine = snapshot["machine"]
            deadline_ns = carbon.review_deadline(BUDGET_S)
            parts = carbon.part_keys(machine)
            artifacts = carbon.run_model(
                carbon.build_input(build_prompt(materials, machine), materials,
                                   carbon.line_views(materials, override.PRD_PATH, machine), parts=parts),
                attempt, root=ROOT, budget_s=BUDGET_S, deadline_ns=deadline_ns, code=ERROR, parts=parts,
                rubric_ids=[q.id for q in QUESTIONS],
            )
        report, report_raw, proof = replay_attempt(
            artifacts, snapshot, materials, at=clock.utc_now().isoformat(), authors=authors, root=ROOT,
            deadline_ns=deadline_ns,
        )
        (attempt / "report.json").write_bytes(report_raw)
        artifacts["report.json"] = report_raw
        if report["conclusion"] != "pass":
            raise ValueError("PRD baseline found issues; see the preserved attempt report")
        check_official_report(ROOT, report_raw)
        binding = binding_document(run_id, event, report, artifacts=artifacts, sources=sources, proof=proof,
                                   author_logs=author_logs)
        binding_raw = json_bytes(binding)
        (attempt / "binding.json").write_bytes(binding_raw)
        with ledger.locked(), ExitStack() as seals:
            for path in (*reader.MATERIAL_PATHS, *reg.AUTHOR_LOGS, *sources):
                seals.enter_context(reg.sealed_path(ROOT / path))
            for name in ATTEMPT_FILES:
                path = attempt / name
                seals.enter_context(reg.sealed_path(path))
                if path.read_bytes() != artifacts[name]:
                    raise ValueError("original PRD review evidence changed before publication")
            current_events = ledger.verified_events()
            if (
                override.require_unused_override(current_events) != event or approved_bytes(ROOT) != materials
                or reg.candidate_authors(ROOT) != authors or reg.author_log_manifest(ROOT) != author_logs
                or reg.legalization_sources(ROOT) != sources
                or override.check_registered_prd(ROOT, current_events, materials=materials) != snapshot
            ):
                raise ValueError("baseline authorization, inputs or authors changed during review")
            official = ROOT / REPORT_PATH
            if official.exists() or (ROOT / BINDING_PATH).exists():
                raise ValueError("legalization report or binding already occupies the official output paths")
            reg.atomic_write(official, report_raw)
            try:
                reg.atomic_write(ROOT / BINDING_PATH, binding_raw)
            except BaseException:
                if official.read_bytes() == report_raw and not (ROOT / BINDING_PATH).exists():
                    official.unlink()
                raise
        print(json.dumps({"conclusion": report["conclusion"], "run": run_id, "report": REPORT_PATH}))
        return 0
    except Exception:
        print(f"Review evidence retained at {attempt.relative_to(ROOT).as_posix()}", file=sys.stderr)
        raise


def main(sources: dict[str, bytes]) -> int:
    try:
        return run(sources)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, LedgerError, review_store.StoreError, reg.RegistrationError) as exc:
        print(f"{ERROR}: {exc}", file=sys.stderr)
        return 2

