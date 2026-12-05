"""Run the pre-registration drawing check and persist its read-only report."""

from __future__ import annotations

import json
import re
import stat
from hashlib import file_digest
from pathlib import Path
from shutil import copyfile, copytree
from tempfile import NamedTemporaryFile, TemporaryDirectory
from typing import Any, Callable, Iterable

from . import dispatch
from .drawing_parse import parse_document_bytes
from .drawing_schema import DRAWING_ID_PATTERN, drawing_hash, is_dict, tasks_of
from .ledger_store import Ledger, empty_skeleton
from .worker_runtime import DispatchError, parse_event_at

_PROTECTED = ("src", "tests", "prd", "arch", "drawings", "worker", "reviews", "ledger", "prompts")
_REVIEW = "not_applicable"
_METADATA_FIELDS = ("task_boundaries", "criteria_map")
_GAP_HEADING = re.compile(r"^#{1,6}\s*(.*)$")
_GAP_TITLE = re.compile(r"缺口|gap|P[012]", re.IGNORECASE)
_GAP_ITEM = re.compile(r"^\s*(\d+)[.、)]\s+\S")
_COUNT_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|[零〇一二两三四五六七八九十百千万亿]+|几|若干)"
_COUNT_UNIT = r"[ \t]*(?:[个项条件处][ \t]*)?"
_COUNT_BULLET = r"(?:[-*+•][ \t]+)?"
_OPEN_CONCLUSION = re.compile(
    r"(?:(?<![没无所])有|(?<![不未])存在)"
    rf"(?:[ \t]*(?P<gap_count>{_COUNT_NUMBER}){_COUNT_UNIT})?[ \t]*缺口|"
    r"(?<!不存在)(?<!没有)(?<!无)(?:缺口[均都仍尚]*未关闭|"
    r"(?P<unresolved>未关闭的?缺口|未处置))"
)
_COUNT_START = re.compile(r"[ \t]*(?:项数?|数量?)?[ \t]*(?:为|[:：=])?\s*" + _COUNT_BULLET)
_COUNT_SEPARATOR = re.compile(r"[ \t]*[.。！!;；,，、\n]+\s*" + _COUNT_BULLET)
_COUNT_VALUE = re.compile(
    rf"(?:(?P<leading>P[012])[ \t]*(?:为|[:：=])?[ \t]*)?(?P<value>{_COUNT_NUMBER})(?!\d|\.\d)"
    rf"{_COUNT_UNIT}(?:[ \t]*(?P<trailing>P[012]))?(?=[ \t]*(?:$|[.。！!;；,，、\n]))",
    re.IGNORECASE,
)
_OPEN_WORDS = ("未处置", "待定", "TODO", "open")


def _gaps(text: str) -> list[int]:
    numbers: list[int] = []
    in_gap_section = False
    for raw in text.split("\n"):
        heading = _GAP_HEADING.match(raw)
        if heading:
            in_gap_section = bool(_GAP_TITLE.search(heading.group(1)))
            continue
        if not in_gap_section:
            continue
        item = _GAP_ITEM.match(raw)
        if item:
            numbers.append(int(item.group(1)))
    return numbers


def _dispositions(text: str) -> dict[int, list[str]]:
    """Collect every disposition table; duplicate numbers stay as separate rows."""
    lines = text.split("\n")
    result: dict[int, list[str]] = {}
    for position, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        column = next((index for index, cell in enumerate(cells)
                       if "处置" in cell or cell.lower() == "disposition"), None)
        if column is None or (cells and re.fullmatch(r"\d+", cells[0])):
            continue
        for row in lines[position + 1:]:
            if not row.strip().startswith("|"):
                break
            row_cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
            if row_cells and all(set(cell) <= set("-: ") for cell in row_cells):
                continue
            number = re.search(r"\d+", row_cells[0]) if row_cells else None
            if number is None:
                continue
            disposition = row_cells[column] if column < len(row_cells) else ""
            result.setdefault(int(number.group()), []).append(disposition)
    return result


def _only_zero_counts(text: str, start: int) -> bool:
    count = _COUNT_VALUE.match(text, _COUNT_START.match(text, start).end())
    while count and not count["value"].strip("0.零〇"):
        separator = _COUNT_SEPARATOR.match(text, count.end())
        count = _COUNT_VALUE.match(text, separator.end()) if separator else None
        if not count or not (count["leading"] or count["trailing"]):
            return True
    return False


def reports_open_gaps(text: str) -> bool:
    in_runner_metadata = False
    conclusion_lines = []
    for line in text.split("\n"):
        heading = _GAP_HEADING.match(line)
        if heading:
            in_runner_metadata = heading.group(1).strip() in _METADATA_FIELDS
        if in_runner_metadata and line.startswith("- "):
            try:
                json.loads(line[2:])
            except (ValueError, RecursionError):
                pass
            else:
                continue
        conclusion_lines.append(line)
    conclusion = "\n".join(conclusion_lines)
    return any(
        bool(count.strip("0.零〇")) if (count := match["gap_count"]) is not None
        else not match["unresolved"] or not _only_zero_counts(conclusion, match.end())
        for match in _OPEN_CONCLUSION.finditer(conclusion)
    )


def unresolved_gaps(text: str, numbers: Iterable[int]) -> Iterable[int]:
    dispositions = _dispositions(text)
    for gap in dict.fromkeys(numbers):
        rows = dispositions.get(gap, [])
        if not rows or any(
            not row or any(word.lower() in row.lower() for word in _OPEN_WORDS)
            for row in rows
        ):
            yield gap


class DryRunError(RuntimeError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}")


def record_path(root: str | Path, drawing_id: str) -> Path:
    if not isinstance(drawing_id, str) or re.fullmatch(DRAWING_ID_PATTERN, drawing_id) is None:
        raise DryRunError("E_FIELD_OUT_OF_RANGE", "drawing_id must match DRW-0000")
    return Path(root) / "dispatch" / drawing_id / "dry-run.md"


def _require_timestamp(at: str) -> None:
    if at is None or at == "":
        raise DryRunError("E_FIELD_MISSING", "at is required")
    try:
        parse_event_at(at, "at")
    except DispatchError as exc:
        raise DryRunError("E_FIELD_OUT_OF_RANGE", "at must be ISO-8601 with a time zone") from exc


def _require_before_registration(store: Ledger, drawing_id: str, revision: int) -> None:
    for event in store.verified_events():
        if event["type"] != "drawing.validated":
            continue
        payload = event["payload"]
        if (payload["drawing_id"], payload["revision"]) == (drawing_id, revision):
            raise DryRunError("E_DRY_RUN_LATE", f"{drawing_id} rev{revision} registered at {event['at']}")


def _snapshot(root: Path, paths: tuple[str, ...]) -> dict[str, str]:
    snapshot = {}
    pending = [root / name for name in paths]
    while pending:
        path = pending.pop()
        try:
            mode = path.lstat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            continue
        relative = path.relative_to(root).as_posix()
        if stat.S_ISLNK(mode) or path.is_junction():
            snapshot[relative] = "link"
        elif stat.S_ISDIR(mode):
            snapshot[relative] = "directory"
            pending.extend(path.iterdir())
        elif stat.S_ISREG(mode):
            with path.open("rb") as source:
                snapshot[relative] = file_digest(source, "sha256").hexdigest()
        else:
            snapshot[relative] = "special"
    return snapshot


def _repo_snapshot(root: Path, drawing_id: str) -> dict[Path, bytes]:
    excluded = {Path(".git"), Path("ledger"), Path("dispatch") / drawing_id}
    snapshot = {}
    pending = list(root.iterdir())
    while pending:
        path = pending.pop()
        relative = path.relative_to(root)
        if relative in excluded or path.is_junction():
            continue
        try:
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode):
                pending.extend(path.iterdir())
            elif stat.S_ISREG(mode):
                snapshot[relative] = path.read_bytes()
        except (FileNotFoundError, NotADirectoryError):
            continue
    return snapshot


def _restore_repo(root: Path, before: dict[Path, bytes], after: dict[Path, bytes]) -> list[str]:
    added = after.keys() - before.keys()
    for relative in sorted(added):
        (root / relative).unlink(missing_ok=True)
    restored = sorted(relative for relative, content in before.items() if after.get(relative) != content)
    for relative in restored:
        for parent in reversed(relative.parents):
            directory = root / parent
            if directory.is_symlink():
                directory.unlink()
            elif directory.is_junction():
                directory.rmdir()
            directory.mkdir(exist_ok=True)
        path = root / relative
        if path.is_symlink():
            path.unlink()
        elif path.is_dir():
            path.rmdir()
        path.write_bytes(before[relative])
    return sorted(relative.as_posix() for relative in added | set(restored))


def _copy_workspace(base: Path, workspace: Path, prompt_path: str) -> tuple[str, ...]:
    prompt = Path(prompt_path)
    if prompt.anchor or not prompt.parts or ".." in prompt.parts:
        raise DryRunError("E_FIELD_OUT_OF_RANGE", "dry-run prompt must be a relative path within the workspace")
    workspace.mkdir()
    for name in _PROTECTED:
        source = base / name
        if source.is_dir():
            copytree(source, workspace / name)
    if empty_skeleton(workspace):
        Ledger(workspace).path.touch()
    if prompt.parts[0] in _PROTECTED:
        return _PROTECTED
    target = workspace / prompt
    target.parent.mkdir(parents=True, exist_ok=True)
    copyfile(base / prompt, target)
    return (*_PROTECTED, prompt.parts[0])


def _drawing(root: Path, drawing_id: str, revision: int) -> dict[str, Any]:
    try:
        block, findings = parse_document_bytes((root / "drawings" / f"{drawing_id}.md").read_bytes())
    except FileNotFoundError as exc:
        raise DryRunError("E_FIELD_MISSING", f"drawing {drawing_id}.md is missing") from exc
    if block is None or findings:
        detail = ", ".join(finding["code"] for finding in findings)
        raise DryRunError("E_FIELD_OUT_OF_RANGE", f"invalid drawing machine block: {detail}")
    block_revision = block.get("revision")
    if block.get("drawing_id") != drawing_id or type(block_revision) is not int or block_revision != revision:
        raise DryRunError("E_FIELD_OUT_OF_RANGE", f"drawing machine block does not match {drawing_id} rev{revision}")
    return block


def _report(output: str, block: dict[str, Any]) -> dict[str, Any]:
    try:
        report = json.loads(output)
    except json.JSONDecodeError as exc:
        raise DryRunError("E_FIELD_OUT_OF_RANGE", "runner output must be a JSON object") from exc
    if not isinstance(report, dict):
        raise DryRunError("E_FIELD_OUT_OF_RANGE", "runner output must be a JSON object")
    if "gaps" not in report:
        raise DryRunError("E_FIELD_MISSING", "runner output must contain gaps from its checks")
    if not isinstance(report["gaps"], list) or any(
        not isinstance(gap, (str, dict)) or not gap or isinstance(gap, str) and not gap.strip()
        for gap in report["gaps"]
    ):
        raise DryRunError("E_FIELD_OUT_OF_RANGE", "runner gaps must be a list of nonempty strings or objects")
    tasks = tasks_of(block)
    if not tasks or any(not isinstance(task.get("task_id"), str) or not task["task_id"] for task in tasks):
        raise DryRunError("E_FIELD_MISSING", "drawing must declare tasks with IDs for the report")
    if "task_boundaries" not in report:
        report["task_boundaries"] = [
            {key: task[key] for key in ("task_id", "title", "depends_on", "must_not") if key in task}
            for task in tasks
        ]
    if "criteria_map" not in report:
        criteria = []
        for task in tasks:
            traces = task.get("traces")
            criteria.append({"task_id": task["task_id"], "ac_refs": traces.get("ac_refs", []) if is_dict(traces) else [],
                             "expected": task.get("expected", [])})
        report["criteria_map"] = criteria
    for field in _METADATA_FIELDS:
        value = report[field]
        if not isinstance(value, (list, dict)):
            raise DryRunError("E_FIELD_OUT_OF_RANGE", f"runner {field} must be an array or object")
        rows = value if isinstance(value, list) else [value]
        covered = {
            row["task_id"] for row in rows
            if isinstance(row, dict) and isinstance(row.get("task_id"), str)
            and (field == "task_boundaries" or _has_criteria(row))
        }
        missing = sorted({task["task_id"] for task in tasks} - covered)
        if missing:
            raise DryRunError("E_FIELD_MISSING", f"runner {field} missing coverage for: {', '.join(missing)}")
    return report


def _has_criteria(row: dict[str, Any]) -> bool:
    for key in ("ac_refs", "expected"):
        values = row.get(key)
        if isinstance(values, list) and any(isinstance(value, str) and value.strip() for value in values):
            return True
    return False


def _format_record(block: dict[str, Any], at: str, report: dict[str, Any]) -> str:
    drawing_id = block["drawing_id"]
    revision = block["revision"]
    lines = [
        f"# {drawing_id} rev{revision} dry run", "",
        f"drawing_id: {drawing_id}", f"revision: {revision}",
        f"drawing_hash: {drawing_hash(block)}", f"at: {at}", f"review: {_REVIEW}", "",
    ]
    for field in _METADATA_FIELDS:
        rows = report[field] if isinstance(report[field], list) else [report[field]]
        lines.extend((f"## {field}", ""))
        lines.extend(f"- {json.dumps(row, ensure_ascii=False, sort_keys=True)}" for row in rows)
        lines.append("")
    lines.extend(("## gaps", ""))
    for index, gap in enumerate(report["gaps"], start=1):
        detail = " ".join(gap.split()) if isinstance(gap, str) else json.dumps(gap, ensure_ascii=False, sort_keys=True)
        lines.append(f"{index}. {detail}")
    if not report["gaps"]:
        lines.append("No gaps reported by the runner.")
    return "\n".join(lines) + "\n"


def _write_record(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        pending = Path(temporary.name)
    try:
        pending.write_text(text, encoding="utf-8", newline="\n")
        pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def run(
    root: str | Path,
    spec: dispatch.DispatchSpec,
    *,
    at: str,
    runner: Callable[[dispatch.DispatchSpec, Path], dispatch.RawResult] | None = None,
) -> dict[str, str]:
    """Accept a checked report without submitting, activating or modifying the drawing."""
    axes = (spec.worker_type, spec.artifact_kind, spec.stage)
    if spec.runner.readonly is not True:
        raise DryRunError("E_CAPABILITY", "dry run requires a read-only runner")
    if axes != dispatch.DRY_RUN_AXES or spec.kind != "worker":
        raise DryRunError("E_FIELD_OUT_OF_RANGE", "dry run requires a read-only code worker on a drawing")
    drawing_id, revision = spec.drawing_id, spec.drawing_revision
    if not drawing_id or revision is None:
        raise DryRunError("E_FIELD_MISSING", "drawing_id and drawing_revision are required")
    if type(revision) is not int or revision < 1:
        raise DryRunError("E_FIELD_OUT_OF_RANGE", "drawing_revision must be a positive integer")
    _require_timestamp(at)
    base = Path(root).resolve()
    path = record_path(base, drawing_id)
    store = Ledger(base)
    if not empty_skeleton(base):
        _require_before_registration(store, drawing_id, revision)
    with TemporaryDirectory(prefix="codist-dry-run-") as scratch:
        workspace = Path(scratch) / "workspace"
        paths = _copy_workspace(base, workspace, spec.prompt_path)
        block = _drawing(workspace, drawing_id, revision)
        before = _snapshot(workspace, paths)
        repo_before = _repo_snapshot(base, drawing_id)
        try:
            result = dispatch._execute(workspace, spec=spec, dry_run=True,
                                       runner=runner, ledger=Ledger(Path(scratch) / "events"))
        finally:
            restored = _restore_repo(base, repo_before, _repo_snapshot(base, drawing_id))
            after = _snapshot(workspace, paths)
            changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
            if restored or changed:
                details = []
                if restored:
                    details.append(f"restored in real repository: {', '.join(restored)}")
                if changed:
                    details.append(f"changed in temporary workspace: {', '.join(changed)}")
                raise DryRunError("E_DRY_RUN_WROTE_REPO", "; ".join(details))
    if result.exit_code != 0:
        raise DryRunError("E_DRY_RUN_RUNNER_FAILED", f"dry-run dispatch outcome: {result.outcome}")
    if not result.output:
        raise DryRunError("E_FIELD_MISSING", "runner JSON output is required")
    text = _format_record(block, at, _report(result.output, block))
    with store.locked():
        _require_before_registration(store, drawing_id, revision)
        if path.resolve() != path:
            raise DryRunError("E_FIELD_OUT_OF_RANGE", "dry-run record path must not traverse links")
        _write_record(path, text)
    return {"status": "dry_run", "record": path.relative_to(base).as_posix(), "review": _REVIEW}
