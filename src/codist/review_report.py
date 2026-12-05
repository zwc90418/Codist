"""Check single-file review reports and derive a non-authoritative Markdown view."""

from __future__ import annotations

import json
import os
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import arch_rubric, code_bundle, review_checks, review_lenses, review_schema
from .codes import CODE_REVIEW_FINDING_CODES, OTHER_CODES, REVIEW_BLOCK_CODES, REVIEW_JSONL_FORBIDDEN

REPORT_DIR = "reviews"
DISPATCH_MISMATCH = "E_RECEIPT_DISPATCH_MISMATCH"


def is_reparse_link(path):
    """Reject symlinks and Windows reparse points at evidence boundaries."""
    try:
        if path.is_symlink():
            return True
        return os.name == "nt" and bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except FileNotFoundError:
        return False
    except OSError:
        return True


def evidence_path(root, relative):
    path = root / relative
    if not path.is_relative_to(root) or ".." in path.parts or any(
        is_reparse_link(item) for item in (path, *path.parents) if item.is_relative_to(root)
    ):
        raise review_lenses.LensError("E_CAPABILITY", relative, "报告证据路径存在链接/junction 或越界")
    return path


def _block(code, path, message):
    severity = REVIEW_BLOCK_CODES[code].severity if code in REVIEW_BLOCK_CODES else "block"
    return {"code": code, "path": path, "message": message, "severity": severity, "fix": OTHER_CODES[code]["fix"]}


def evidence_finding(error, *, missing_code="E_FIELD_MISSING"):
    if error.code in REVIEW_BLOCK_CODES:
        return _block(error.code, error.path, error.detail)
    code = missing_code if error.code == "E_FIELD_MISSING" else error.code
    return review_schema.finding(code, error.path, error.detail)


def probe_publication(container, rename):
    step = "create staging directory"
    try:
        with tempfile.TemporaryDirectory(prefix=".publish-", dir=container) as stage:
            source, target = Path(stage) / "source", Path(stage) / "target"
            source.write_bytes(b"probe")
            step = "os.link"
            os.link(source, target)
            step = "st_nlink"
            if target.stat().st_nlink != 2 or not source.samefile(target):
                raise OSError("expected two names for the same inode")
            step = "unlink and atomic no-replace rename"
            target.unlink()
            rename(source, target)
            step = "staging cleanup"
        if Path(stage).exists():
            raise OSError("probe left temporary files")
    except (OSError, AttributeError, NotImplementedError, TypeError) as exc:
        raise review_lenses.LensError("E_CAPABILITY", "/publish", f"{step}: {exc}；请改用支持的本地卷，不要用网络盘") from exc


def verify_publication(root, report, files):
    paths = ((evidence_path(root, relative), data) for relative, data in files.items())
    if ReviewReport.load(root, root / report)[1] or jsonl_findings(root) or any(path.stat().st_nlink != 1 or path.read_bytes() != data
            or any(stage.is_dir() for stage in path.parent.glob(".publish-*")) for path, data in paths):
        raise OSError("报告读回不一致、存在额外硬链接或发布残留")


def jsonl_findings(root):
    return [
        _block(REVIEW_JSONL_FORBIDDEN, path.relative_to(root).as_posix(), "评审真值必须是独立的 @2 JSON 文件")
        for path in sorted((root / REPORT_DIR).rglob("review.jsonl"))
    ]


def json_request(positional, option):
    if positional and not positional.lower().endswith((".json", ".md", ".jsonl")):
        return positional + ".json"
    return positional or (option if option.lower().endswith(".json") else "")


def report_location(location):
    return isinstance(location, str) and location == f"{REPORT_DIR}/{Path(location).name}" and ":" not in location


def read_report(root, location, *, replay=False, path_for=evidence_path):
    if not report_location(location) and not (replay and history_location(location)):
        raise review_lenses.LensError("E_CAPABILITY", location, "报告必须是 reviews/ 直接子文件")
    path = path_for(root, location)
    if path.stat().st_nlink > 1:
        raise review_lenses.LensError("E_CAPABILITY", location, "报告不得有多个硬链接")
    return path.read_bytes()


def history_location(location):
    manifest = review_checks._arch_history() or {}
    return any(entry.get("path") == location for field in ("entries", "pre_gate_entries")
               for entry in manifest.get(field, ()))


def scan(root, artifact_type, *, path_for):
    findings = []
    for path in sorted((root / REPORT_DIR).glob("*.json")):
        if path.name.endswith((".review.json", ".placeholder.json")):
            continue
        _, problems = ReviewReport.load(root, path, expected_type=artifact_type, scan=True, path_for=path_for)
        findings.extend(problems)
    return findings


def _object(value):
    return value if isinstance(value, dict) else {}


def code_prompt(prompt):
    return prompt + "\nfinding.code 必须取自：" + ", ".join(sorted(CODE_REVIEW_FINDING_CODES))


def _lens_findings(document):
    lenses = _object(_object(document.get("rubric")).get("lenses"))
    return _object(lenses.get("answer")).get("findings", [])


def _finding_key(item):
    return (str(item.get("id", "")), str(item.get("path", "")), str(item.get("code", "")),
            json.dumps(item, ensure_ascii=True, sort_keys=True))


def validate_document(document):
    problems, canonical = review_schema.validate_report(document)
    if problems or document["type"] != "code":
        return problems, canonical
    answer = _lens_findings(document)
    if not isinstance(answer, list) or any(not isinstance(item, dict) for item in answer):
        return [review_schema.finding("E_TYPE_MISMATCH", "/rubric/lenses/answer/findings", "需要 finding 对象数组")], b""
    for path, findings in (("/findings", document["findings"]), ("/rubric/lenses/answer/findings", answer)):
        for index, item in sorted(enumerate(findings), key=lambda entry: _finding_key(entry[1])):
            code = item.get("code")
            if not isinstance(code, str) or code not in CODE_REVIEW_FINDING_CODES:
                problems.append(_block("E_REVIEW_CODE_UNKNOWN", f"{path}/{index}/code", f"未知代码评审 finding 码：{code!r}"))
    return problems, b"" if problems else canonical


def prior_receipt(root, path, expected_sha=None, *, path_for=evidence_path):
    raw = (read_report(root, path, path_for=path_for) if report_location(path)
           else path_for(root, path).read_bytes())
    if expected_sha is not None and review_lenses.digest(raw) != expected_sha:
        raise review_lenses.LensError(review_lenses.STALE, "/input/prior", "前报字节或 delta diff 绑定已变化")
    prior = review_lenses.json_object(raw)
    problems, _ = validate_document(prior)
    if problems:
        raise review_lenses.LensError(problems[0]["code"], "/prior-review", problems[0]["message"])
    if report_location(path):
        check_run_location(prior, path)
    _, answer, _, _ = review_lenses.pins(prior)
    answer_raw = path_for(root, answer["path"]).read_bytes()
    return raw, prior, answer_raw, review_lenses.prior_binding(path, raw, answer_raw)


def verify_run_evidence(root, document, candidate, answer_raw, prior, *, path_for=evidence_path, legacy=False):
    """Pin run fields; a separate sign-off can add reviewer identity, coverage, exits and verdict."""
    while True:
        run_report = document["input"].get("run_report")
        if not report_location(run_report) or not run_report.endswith(".report.md" if legacy else ".json"):
            raise review_lenses.LensError(review_lenses.STALE, "/input/run_report", "缺少合规的运行报告路径收据")
        _, _, _, verdict = review_lenses.pins(document)
        if verdict["round"] > 1 and not prior:
            raise review_lenses.LensError(review_lenses.STALE, "/input/prior", "第二轮及以后必须绑定上一轮报告")
        base = candidate.rsplit("/", 1)[0]
        raw = path_for(root, f"{base}/code-bundle.json").read_bytes()
        diff = review_lenses.snapshot_diff(document, raw)
        snapshot = review_lenses.json_object(raw)
        artifact = document["input"]["artifact"]
        if (snapshot["schema"] != code_bundle.SCHEMA or
                f"{snapshot['drawing_id']}/{snapshot['task_id']}" != artifact["id"] or
                code_bundle.task_path(artifact["id"]) != artifact["path"] or snapshot["diff_hash"] != diff):
            raise review_lenses.LensError(review_lenses.STALE, "/input/artifact", "当轮受审束身份不一致")
        if not legacy and (issues := _blast_findings(document, snapshot["changed"], snapshot["declared"])):
            issue = issues[0]
            raise review_lenses.LensError(issue["code"], issue["path"], issue["message"])
        for path in sorted(snapshot["changed"]):
            sha = document["input"]["materials"][f"file:{path}"]
            review_lenses.source_bytes(path_for(root, f"{base}/sources/{sha}").read_bytes(), sha)
        actual = None
        if prior:
            _, previous, previous_answer, actual = prior_receipt(
                root, prior["path"], prior["report_sha256"], path_for=path_for,
            )
            try:
                review_lenses._prior_findings(previous, artifact["id"], artifact["path"], verdict["round"], verdict["dispatch_id"])
            except review_lenses.LensError as exc:
                raise review_lenses.LensError(review_lenses.STALE, exc.path, exc.detail) from exc
        review_lenses.verify_pins(document, answer_raw, actual, diff)
        if not legacy:
            probe = _object(_object(document["rubric"].get("run_channel")).get("probe"))
            group = _object(probe.get("actual_group"))
            proof = _object(document["reviewer"].get("channel"))
            if not group or type(probe.get("actual_group_index")) is not int or probe["actual_group_index"] != proof.get("group_index") or any(
                    group.get(key) != proof.get(key) for key in ("provider", "model")):
                raise review_lenses.LensError(review_lenses.STALE, "/reviewer/channel", "声明通道与探针实际选组不一致")
            saved_raw = path_for(root, candidate).read_bytes()
            saved = review_lenses.json_object(saved_raw)
            problems, _ = validate_document(saved)
            if problems:
                issue = problems[0]
                raise review_lenses.LensError(issue["code"], issue["path"], issue["message"])
            if not _same_run_receipt(saved, document):
                raise review_lenses.LensError(review_lenses.STALE, "/input", "报告运行收据和持久化候选不一致")
            if read_report(root, run_report, path_for=path_for) != saved_raw:
                raise review_lenses.LensError(review_lenses.STALE, "/input/run_report", "发布报告与持久化候选不一致")
        if not prior:
            return
        document, answer_raw = previous, previous_answer
        candidate, _, prior, _ = review_lenses.pins(document)


def _check_run(root, document, location, dispatch, path_for):
    candidate, answer, prior, verdict = review_lenses.pins(document)
    if dispatch is not None and verdict["dispatch_id"] != dispatch:
        raise review_lenses.LensError(DISPATCH_MISMATCH, "/rubric/lenses/dispatch_id", "报告不属于本次提交的派发")
    check_run_location(document, location)
    verify_run_evidence(
        root, document, candidate, path_for(root, answer["path"]).read_bytes(), prior,
        path_for=path_for,
    )
    return verdict["round"]


def check_run_location(document, location):
    if location != document["input"].get("run_report") and document["reviewer"].get("independence_declared") is not True:
        raise review_lenses.LensError(review_lenses.INVALID, "/input/run_report", "声明报告路径与实参路径不一致")


def _publication_bytes(root, path):
    try:
        return evidence_path(root, path.relative_to(root).as_posix()).read_bytes()
    except (OSError, RecursionError, review_lenses.LensError):
        return b""


def _publication_binding(document):
    section = _object(document.get("input"))
    verdict = _object(_object(document.get("rubric")).get("lenses"))
    return (section.get("run_report"), _object(section.get("artifact")).get("path"), verdict.get("dispatch_id"),
            verdict.get("round"), _object(section.get("lens_answer")).get("path"))


def _same_run_receipt(left, right):
    return all(_strict_equal(left.get(key), right.get(key)) for key in ("schema", "type", "stage", "input", "mode", "rubric", "findings")) and _strict_equal(_object(left.get("reviewer")).get("channel"), _object(right.get("reviewer")).get("channel")) and (left.get("conclusion") != "fail" or right.get("conclusion") == "fail")
def latest_completed_round(root, artifact, dispatch):
    """Only formal paths mark publication; either copy can identify a damaged round."""
    markers = {path.relative_to(root).as_posix(): _publication_bytes(root, path)
               for path in sorted((root / REPORT_DIR).glob("*.json"))}
    latest, scope = 0, review_lenses.run_base(artifact, dispatch)
    for location, raw in markers.items():
        declared, target, owner, _, answer = _publication_binding(document := review_lenses.json_object(raw))
        origin = review_lenses.json_object(markers.get(declared)) if isinstance(declared, str) else {}
        if (declared == location or not (origin and (_strict_equal(origin, document) or _object(document.get("reviewer")).get("independence_declared") is True and _same_run_receipt(origin, document)))) and ((target, owner) == (artifact, dispatch) or isinstance(answer, str) and answer.startswith(f"{scope}/")):
            if (declared, target, owner, document.get("schema"), document.get("type")) != (
                location, artifact, dispatch, review_schema.SCHEMA, "code"
            ):
                raise review_lenses.LensError(review_lenses.STALE, location, "已发布报告与作答收据归属不一致")
            latest = max(latest, review_lenses.pins(document)[-1]["round"])
    for path in sorted((root / scope).glob("*/candidate.json")):
        raw = _publication_bytes(root, path)
        location, target, owner, number, _ = _publication_binding(review_lenses.json_object(raw))
        if (isinstance(location, str) and location in markers and markers[location] != raw and (target, owner) == (artifact, dispatch)
                and type(number) is int and number > 0 and path.parent.name == str(number)):
            raise review_lenses.LensError(review_lenses.STALE, location, "候选指向的正式报告无法核验")
    return latest


def _blast_findings(document, changed, declared):
    lenses = _object(_object(document.get("rubric")).get("lenses"))
    answer = _object(lenses.get("answer"))
    refs = _object(_object(answer.get("lenses")).get("break")).get("finding_ids", [])
    formals = {_finding_key(item) for item in document["findings"]}
    covered = {item["path"] for item in _lens_findings(document)
               if isinstance(item.get("path"), str) and _finding_key(item) in formals
               and (item.get("lens") == "break" or isinstance(refs, list)
                    and isinstance(item.get("id"), str) and item["id"] in refs)}
    return [
        _block("E_REVIEW_BLAST_UNREPORTED", path, "未声明的改动缺少指向该路径的 break finding")
        for path in sorted(set(changed) - set(declared) - covered)
    ]


def _display(value):
    return str(value).replace("\r\n", "\n").replace("\r", "\n").replace("\n", " ")


@dataclass(frozen=True, slots=True)
class ReviewReport:
    """Validated @2 document; neither the view nor check success grants release."""

    document: dict[str, Any]

    @classmethod
    def load(cls, root, path, *, expected_type=None, blast=False, scan=False, path_for=evidence_path):
        if not path.is_relative_to(root):
            return None, [review_schema.finding("E_CAPABILITY", "/report", "报告路径越界")]
        location = path.relative_to(root).as_posix()
        if path.suffix != ".json":
            return None, [_block("E_REVIEW_FILE_MISSING", location, "仅接受 @2 JSON；Markdown 不是评审真值")]
        if location.startswith(f"{REPORT_DIR}/") and not report_location(location):
            return None, [review_schema.finding("E_CAPABILITY", "/report", "正式报告必须是 reviews/ 直接子文件")]
        if blast and not report_location(location):
            return None, [review_schema.finding(review_lenses.STALE, location, "--blast 必须检查正式报告")]
        try:
            raw = read_report(root, location, replay=not scan, path_for=path_for)
        except review_lenses.LensError as exc:
            return None, [review_schema.finding(exc.code, exc.path, exc.detail)]
        except OSError:
            return None, [_block("E_REVIEW_FILE_MISSING", location, "无法读取 @2 JSON 报告")]
        return cls.from_bytes(root, location, raw, expected_type=expected_type, blast=blast, scan=scan, path_for=path_for)

    @classmethod
    def from_bytes(cls, root, location, raw, *, expected_type=None, blast=False, scan=False, path_for=evidence_path, expected=None):
        try:
            document = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError):
            if scan and not Path(location).name.startswith("RV-"):
                return None, []
            return None, [_block("E_REVIEW_LINE_NOT_JSON", location, "报告不是有效的 UTF-8 JSON")]
        declared = _object(document).get("type")
        if scan and not Path(location).name.startswith("RV-") and _object(document).get("schema") != review_schema.SCHEMA:
            return None, []
        if scan and review_schema.is_supported_type(declared) and declared != expected_type:
            return None, []
        problems = check_document(root, document, location=location, raw=raw, blast=blast, path_for=path_for, expected=expected)
        if problems:
            return None, problems
        if expected_type and document["type"] != expected_type:
            return None, [review_schema.finding("E_FIELD_OUT_OF_RANGE", "/type", "报告 type 与 --type 不匹配")]
        return cls(document), []

    def markdown(self):
        document = self.document
        artifact = document["input"]["artifact"]
        lines = [f"# 评审视图：{_display(artifact['label'])}", "", "派生视图；不作为放行依据。", "",
                 f"- type: {document['type']}", f"- mode: {document['mode']}", f"- stage: {document['stage']}",
                 f"- artifact: {_display(artifact['path'])}", f"- sha256: {artifact['sha256']}",
                 f"- conclusion: {document['conclusion']}", "", _display(document["brief"]), "", "## Findings", ""]
        for item in sorted(document["findings"], key=_finding_key):
            lines.append(f"- {_display(item.get('id', ''))} {item['severity']} {_display(item['code'])} "
                         f"— {_display(item['path'])}: {_display(item['message'])}")
        return ("\n".join(lines) + "\n").encode("utf-8")

def check_document(root, document, *, location, raw=None, blast=False, path_for=evidence_path, expected=None, dispatch=None):
    if not report_location(location) and raw is not None and history_location(location) and arch_rubric.history(
        review_checks._arch_history(), (location, review_lenses.digest(raw))
    ):
        if dispatch is not None or blast:
            return [review_schema.finding(review_lenses.STALE, location, "冻结报告只用于回放，不参与当前评审或放行")]
        return review_schema.validate_report(document)[0]
    if not report_location(location):
        return [review_schema.finding("E_CAPABILITY", location, "报告必须是 reviews/ 直接子文件")]
    problems, _ = validate_document(document)
    if problems:
        return problems
    if document["type"] != "code":
        return [review_schema.finding("E_FIELD_OUT_OF_RANGE", "/type", "--blast 只适用于代码评审报告")] if blast else []
    try:
        section = document["input"]
        round_number = _check_run(root, document, location, dispatch, path_for)
        if expected is not None:
            code_bundle.verify_bundle(root, expected[0], report_input=section, expected=expected)
            if round_number != latest_completed_round(root, expected[0], dispatch):
                raise review_lenses.LensError(review_lenses.STALE, "/rubric/lenses/round", "验收必须使用该派发最新已发布轮次")
        return []
    except (code_bundle.BundleError, review_lenses.LensError) as exc:
        if exc.code == DISPATCH_MISMATCH:
            return [{"code": exc.code, "path": exc.path, "message": exc.detail}]
        return [evidence_finding(exc, missing_code=review_lenses.STALE)]
    except FileNotFoundError:
        return [review_schema.finding(review_lenses.STALE, "/input", "缺少本轮受审束或持久化证据")]
    except (OSError, KeyError, TypeError, ValueError) as exc:
        return [review_schema.finding(review_lenses.STALE, "/input", f"证据绑定无法核验：{exc}")]
def _strict_equal(left, right):
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(_strict_equal(left[key], right[key]) for key in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(_strict_equal(a, b) for a, b in zip(left, right))
    return left == right

