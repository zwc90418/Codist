"""里程碑收口的教学材料判定，只读工作树。"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from . import review_debt

SCHEMA = "codist/teaching@1"
RUN_SCHEMA = "codist/run-baseline@2"
SHA256 = r"[0-9a-f]{64}"
FIRST_MILESTONE = "M7"
MISSING = "E_FIELD_MISSING"
OUT_OF_RANGE = "E_FIELD_OUT_OF_RANGE"
MATERIALS_MISSING = "E_TEACHING_MISSING"
DEBT_SHAPE = "E_REVIEW_DEBT_SHAPE"

class TeachingError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        self.code, self.detail = code, detail
        super().__init__(detail)

def _milestone_number(milestone: str) -> int | None:
    match = re.fullmatch(r"M([0-9]{1,2})[A-Z]?", milestone)
    return int(match[1]) if match else None

def _document_lines(root: Path, doc: str) -> int:
    relative = Path(doc)
    if relative.anchor or PureWindowsPath(doc).anchor:
        raise ValueError("doc 必须是相对仓库根的路径")
    target = (root / relative).resolve(strict=True)
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError("doc 必须指向仓库根内的文件")
    with target.open(encoding="utf-8") as stream:
        return sum(1 for _line in stream)

def _in_document(value: str, count: int) -> bool:
    match = re.fullmatch(r"([0-9]+)(?:-([0-9]+))?", value)
    if not match:
        return False
    try:
        start, end = int(match[1]), int(match[2] or match[1])
    except ValueError:
        return False
    return 1 <= start <= end <= count

def _pointer(prefix: str, key: str) -> str:
    return prefix + "/" + key.replace("~", "~0").replace("/", "~1")

class _Checks:
    def __init__(self) -> None:
        self.problems: list[dict[str, str]] = []

    def problem(self, code: str, path: str, message: str) -> None:
        self.problems.append({"code": code, "path": path, "message": f"{path}: {message}"})

    def field(self, row: dict, key: str, prefix: str, expected: type, *,
              missing_code: str = MISSING, pattern: str | None = None, minimum: int = 0) -> Any:
        path = _pointer(prefix, key)
        if key not in row:
            self.problem(missing_code, path, "缺少必填字段")
            return None
        value = row[key]
        if type(value) is not expected:
            self.problem(OUT_OF_RANGE, path, f"必须为 {expected.__name__} 类型")
            return None
        if expected is str and not value.strip():
            self.problem(OUT_OF_RANGE if pattern else missing_code, path, "不能为空")
            return None
        if expected is int and value < minimum:
            self.problem(OUT_OF_RANGE, path, f"必须为不小于 {minimum} 的整数")
            return None
        if pattern is not None and re.fullmatch(pattern, value) is None:
            self.problem(OUT_OF_RANGE, path, f"必须匹配 {pattern}")
            return None
        return value

    def keys(self, row: dict, prefix: str, *allowed: str) -> None:
        for key in sorted(str(key) for key in row.keys() - set(allowed)):
            self.problem(OUT_OF_RANGE, _pointer(prefix, key), "未知字段")

def _json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    row: dict[str, Any] = {}
    for key, value in pairs:
        if key in row:
            raise ValueError("重复 JSON 字段")
        row[key] = value
    return row

def _bound_file(checks: _Checks, ref: dict, prefix: str, root: Path, *, load: bool = False) -> tuple[Path | None, bytes | None]:
    checks.keys(ref, prefix, "path", "sha256")
    path = checks.field(ref, "path", prefix, str)
    digest = checks.field(ref, "sha256", prefix, str, pattern=SHA256)
    if path is None or digest is None:
        return None, None
    try:
        if path.startswith("/") or "\\" in path or ":" in path or ".." in path.split("/"):
            raise ValueError("不安全的相对路径")
        target = (root / path).resolve(strict=True)
        if not target.is_relative_to(root) or not target.is_file():
            raise ValueError("不是仓库根内的文件")
        with target.open("rb") as stream:
            contents = stream.read() if load else None
            actual = (hashlib.sha256(contents) if contents is not None else hashlib.file_digest(stream, "sha256")).hexdigest()
    except (OSError, RuntimeError, ValueError):
        checks.problem(OUT_OF_RANGE, f"{prefix}/path", "必须指向仓库根内可读的相对文件")
        return None, None
    if actual != digest:
        checks.problem(OUT_OF_RANGE, f"{prefix}/sha256", "与文件字节的 SHA-256 不符")
        return target, None
    return target, contents

def _check_run_record(checks: _Checks, ref: dict, root: Path, now: str | None, run_id: str | None, wall_hits: int | None) -> None:
    field, keys, problem = checks.field, checks.keys, checks.problem
    prefix = "/rerun/record"
    if ref.keys() - {"path", "sha256"}:
        problem(OUT_OF_RANGE, prefix, "记录引用只允许 path 和 sha256")
        return
    _, contents = _bound_file(checks, ref, prefix, root, load=True)
    if contents is None:
        return
    try:
        record = json.loads(contents.decode("utf-8"), object_pairs_hook=_json_object)
    except (RuntimeError, ValueError):
        problem(OUT_OF_RANGE, prefix, "运行记录必须是有效的 UTF-8 JSON")
        return
    if not isinstance(record, dict):
        problem(OUT_OF_RANGE, prefix, "运行记录必须是 JSON 对象")
        return
    keys(record, prefix, "schema", "run_id", "at", "sandbox", "agent", "commit", "tool_src_tree_sha256",
         "plugin_tree_sha256", "prefix", "gate_calls", "gate_nonzero", "first_round", "outcome", "drawing", "review", "evidence")
    schema = field(record, "schema", prefix, str, missing_code=OUT_OF_RANGE, pattern=re.escape(RUN_SCHEMA))
    if schema is None:
        return
    recorded_id = field(record, "run_id", prefix, str)
    if recorded_id is not None and run_id is not None and recorded_id != run_id:
        problem(OUT_OF_RANGE, f"{prefix}/run_id", "必须等于 /rerun/run_id")
    at = field(record, "at", prefix, str)
    if at is not None:
        try:
            moment = datetime.fromisoformat(at)
            limit = datetime.fromisoformat(now) if now is not None else None
            if moment.tzinfo is None or (limit is not None and (limit.tzinfo is None or moment > limit)):
                raise ValueError("无时区或晚于收口时间")
        except (TypeError, ValueError):
            problem(OUT_OF_RANGE, f"{prefix}/at", "必须是带时区且不晚于收口时间的 ISO 时间")
    sandbox = field(record, "sandbox", prefix, str, pattern=r"[A-Za-z0-9._-]+")
    if sandbox in (".", ".."):
        problem(OUT_OF_RANGE, f"{prefix}/sandbox", "必须是沙箱名字，不得是路径")
    field(record, "commit", prefix, str, pattern=r"[0-9a-f]{40}")
    for key in ("tool_src_tree_sha256", "plugin_tree_sha256"):
        field(record, key, prefix, str, pattern=SHA256)
    agent = field(record, "agent", prefix, dict)
    if agent is not None:
        path = f"{prefix}/agent"
        keys(agent, path, "model", "effort")
        for key in ("model", "effort"):
            field(agent, key, path, str)
    ledger_prefix = field(record, "prefix", prefix, dict)
    if ledger_prefix is not None:
        path = f"{prefix}/prefix"
        keys(ledger_prefix, path, "from", "ledger_events", "last_hash")
        field(ledger_prefix, "from", path, str)
        field(ledger_prefix, "ledger_events", path, int, minimum=1)
        field(ledger_prefix, "last_hash", path, str, pattern=SHA256)
    gate_calls = field(record, "gate_calls", prefix, int, minimum=1)
    gate_nonzero = field(record, "gate_nonzero", prefix, int)
    if gate_nonzero is not None:
        if gate_calls is not None and gate_nonzero > gate_calls:
            problem(OUT_OF_RANGE, f"{prefix}/gate_nonzero", "不得超过 gate_calls")
        if wall_hits is not None and wall_hits != gate_nonzero:
            problem(OUT_OF_RANGE, "/rerun/wall_hits", "必须等于记录的 gate_nonzero")
    first_round = field(record, "first_round", prefix, dict)
    if first_round is not None:
        path = f"{prefix}/first_round"
        keys(first_round, path, "total", "codes")
        total = field(first_round, "total", path, int)
        codes = field(first_round, "codes", path, dict)
        if codes is not None:
            counts = []
            for code in sorted(codes):
                if re.fullmatch(r"[EW]_[A-Z0-9_]+", code) is None:
                    problem(OUT_OF_RANGE, _pointer(f"{path}/codes", code), "非法门禁码")
                counts.append(field(codes, code, f"{path}/codes", int))
            if total is not None and None not in counts and sum(counts) != total:
                problem(OUT_OF_RANGE, f"{path}/total", "必须等于 codes 计数之和")
    outcome = field(record, "outcome", prefix, str, pattern=r"registered|blocked")
    _check_run_outcome(checks, record, prefix, outcome)
    evidence = field(record, "evidence", prefix, list)
    if evidence is None:
        return
    counts = _recount_gate_evidence(checks, evidence, f"{prefix}/evidence", root, recorded_id)
    if counts is None:
        return
    calls, nonzero = counts
    if calls == 0:
        problem(OUT_OF_RANGE, f"{prefix}/gate_calls", "gates.log 没有可复算的调用行")
        return
    if gate_calls is not None and gate_calls != calls:
        problem(OUT_OF_RANGE, f"{prefix}/gate_calls", "必须等于 gates.log 复算的调用数")
    if gate_nonzero is not None and gate_nonzero != nonzero:
        problem(OUT_OF_RANGE, f"{prefix}/gate_nonzero", "必须等于 gates.log 复算的非零调用数")

def _recount_gate_evidence(checks: _Checks, evidence: list, prefix: str, root: Path, run_id: str | None) -> tuple[int, int] | None:
    if len(evidence) < 2:
        checks.problem(OUT_OF_RANGE, prefix, "至少需要两份证据")
    seen: set[Path] = set()
    gate_log_count = 0
    gate_log: tuple[str, str, bytes] | None = None
    for index, item in enumerate(evidence):
        path = f"{prefix}/{index}"
        if not isinstance(item, dict):
            checks.problem(OUT_OF_RANGE, path, "证据条目必须是对象")
            continue
        ref_path = item.get("path")
        is_gate_log = isinstance(ref_path, str) and PurePosixPath(ref_path).name.casefold() == "gates.log"
        if is_gate_log:
            gate_log_count += 1
        target, contents = _bound_file(checks, item, path, root, load=is_gate_log and gate_log_count == 1)
        if target is not None:
            if target in seen:
                checks.problem(OUT_OF_RANGE, f"{path}/path", "证据路径不得重复")
            seen.add(target)
        if contents is not None:
            gate_log = f"{path}/path", item["path"], contents
    if gate_log_count != 1:
        checks.problem(OUT_OF_RANGE, prefix, "必须恰好绑定一份 gates.log")
        return None
    if gate_log is None or run_id is None:
        return None
    return _gate_log_counts(checks, *gate_log, run_id)

def _gate_log_counts(checks: _Checks, path: str, ref_path: str, contents: bytes, run_id: str) -> tuple[int, int] | None:
    try:
        text = contents.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = contents.decode("gbk", errors="replace")
    run_prefix = f"{run_id} |"
    calls = nonzero = 0
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.startswith(run_prefix) or "ANNOTATION" in line:
            continue
        match = re.fullmatch(r" (.+?) \| exit=([0-9]+)(?: \| .*)?", line[len(run_prefix):])
        if match is None or not match[1].strip():
            checks.problem(OUT_OF_RANGE, path, f"{ref_path} 第 {number} 行不是有效的门禁调用行")
            return None
        calls += 1
        nonzero += bool(match[2].strip("0"))
    return calls, nonzero

def _check_run_outcome(checks: _Checks, record: dict, prefix: str, outcome: str | None) -> None:
    field, keys, problem = checks.field, checks.keys, checks.problem
    if outcome == "registered" or record.get("drawing") is not None:
        drawing = field(record, "drawing", prefix, dict)
        if drawing is not None:
            path = f"{prefix}/drawing"
            counts = ("tasks", "steps", "deliverables", "acs", "cases", "entrypoints", "wiring")
            keys(drawing, path, "id", "revision", "hash", *counts)
            field(drawing, "id", path, str, pattern=r"DRW-[0-9]{4}")
            field(drawing, "revision", path, int, minimum=1)
            field(drawing, "hash", path, str, pattern=SHA256)
            for key in counts:
                field(drawing, key, path, int)
    if outcome == "registered" or record.get("review") is not None:
        review = field(record, "review", prefix, dict)
        if review is not None:
            path = f"{prefix}/review"
            keys(review, path, "rounds", "p0", "p1", "p2", "p3", "status")
            status = "completed"
            if "status" in review:
                status = field(review, "status", path, str, pattern=r"completed|attempted|not_run")
            rounds = field(review, "rounds", path, int, minimum=1 if status in ("completed", "attempted") else 0)
            if status == "not_run" and rounds is not None and rounds != 0:
                problem(OUT_OF_RANGE, f"{path}/rounds", "必须为 0")
            for key in ("p0", "p1", "p2", "p3"):
                count = field(review, key, path, int)
                if key in ("p0", "p1") and count is not None and count != 0:
                    problem(OUT_OF_RANGE, f"{path}/{key}", "必须为 0")

def require_increment(milestone: str, materials: Any, *, root: str | Path = ".", now: str | None = None) -> list[dict[str, str]]:
    """校验教学增量。直接调用时，文档默认相对于当前仓库根。"""
    number = _milestone_number(milestone)
    if number is None or number < 7:
        return []
    checks = _Checks()
    problem, field, problems = checks.problem, checks.field, checks.problems
    def documents(rows: list, prefix: str, *, increment: bool) -> None:
        base = Path(root).resolve()
        for index, row in enumerate(rows):
            path = f"{prefix}/{index}"
            if not isinstance(row, dict):
                problem(OUT_OF_RANGE, path, "文档条目必须是对象")
                continue
            doc = field(row, "doc", path, str)
            count = None
            if doc is not None:
                try:
                    count = _document_lines(base, doc)
                except (OSError, RuntimeError, ValueError):
                    problem(OUT_OF_RANGE, f"{path}/doc", "必须指向仓库根内可读的 UTF-8 文档")
            range_fields = ("lines", "changed_lines") if increment else ("lines",)
            for key in range_fields:
                value = field(row, key, path, str)
                if value is not None and count is not None and not _in_document(value, count):
                    problem(OUT_OF_RANGE, f"{path}/{key}", f"必须是文档内的行范围（共 {count} 行）")
            if increment:
                field(row, "note", path, str)

    if not isinstance(materials, dict):
        problem(MATERIALS_MISSING, "/", "缺少教学材料对象")
        return problems
    for key, expected in (("schema", SCHEMA), ("milestone", milestone)):
        value = field(materials, key, "", str)
        if value is not None and value != expected:
            problem(OUT_OF_RANGE, f"/{key}", f"必须为 {expected}")
    zero_hits = field(materials, "zero_hits", "", bool)
    increments = field(materials, "increments", "", list)
    if increments is not None:
        if not increments and zero_hits is not True:
            problem(MISSING, "/increments", "缺少教学增量")
        documents(increments, "/increments", increment=True)
    if zero_hits is True or "reviewed_lines" in materials:
        reviewed = field(materials, "reviewed_lines", "", list)
        if reviewed == [] and zero_hits is True:
            problem(MISSING, "/reviewed_lines", "零踩坑必须列出复查过的文档行")
        if reviewed:
            documents(reviewed, "/reviewed_lines", increment=False)
    rerun = field(materials, "rerun", "", dict)
    if rerun is not None:
        run_id = field(rerun, "run_id", "/rerun", str)
        wall_hits = field(rerun, "wall_hits", "/rerun", int)
        record = field(rerun, "record", "/rerun", dict)
        if record is not None:
            _check_run_record(checks, record, Path(root).resolve(), now, run_id, wall_hits)
        baseline = field(rerun, "baseline", "/rerun", bool)
        if baseline is not None and baseline != (milestone == FIRST_MILESTONE):
            problem(OUT_OF_RANGE, "/rerun/baseline", "M7 必须建立基线，后续里程碑必须与上轮对比")
        comparison_required = baseline is False or milestone != FIRST_MILESTONE
        if comparison_required or "previous_run" in rerun:
            previous_run = field(rerun, "previous_run", "/rerun", str)
            if baseline is False and previous_run is not None and previous_run == run_id:
                problem(OUT_OF_RANGE, "/rerun/previous_run", "必须指向不同的运行")
        if comparison_required or "previous_hits" in rerun:
            field(rerun, "previous_hits", "/rerun", int)
    debt = field(materials, "debt", "", list)
    for index, row in enumerate(debt or []):
        path = f"/debt/{index}"
        if not isinstance(row, dict):
            problem(OUT_OF_RANGE, path, "教学债条目必须是对象")
            continue
        field(row, "id", path, str)
        field(row, "owner", path, str, missing_code=DEBT_SHAPE)
        due = field(row, "due", path, str, missing_code=DEBT_SHAPE)
        if due is not None and not review_debt.valid_due(due):
            problem(OUT_OF_RANGE, f"{path}/due", "必须是有效的到期日期")
        status = field(row, "status", path, str, missing_code=DEBT_SHAPE)
        if status is not None and status not in review_debt.DEBT_STATUSES:
            problem(OUT_OF_RANGE, f"{path}/status", f"未知教学债状态 {status}")
        elif status is not None and status not in review_debt.CLEARED_STATUSES:
            problem(OUT_OF_RANGE, f"{path}/status", f"教学债未清零（{status}）")
        elif status == "waived":
            waiver = row.get("waiver")
            authorization = waiver.get("authorization") if isinstance(waiver, dict) else None
            if not isinstance(authorization, str) or review_debt.WAIVER_AUTHORIZATION.fullmatch(authorization) is None:
                problem(DEBT_SHAPE, f"{path}/waiver", "豁免必须带有效的操作员授权")
            elif not review_debt.waiver_active(row, now=now):
                problem(DEBT_SHAPE, f"{path}/waiver", "豁免到期时点必须带时区且晚于收口时点")
    return problems

def load_materials(root: str | Path, milestone: str) -> dict[str, Any]:
    """读督导提供的教学材料。"""
    if _milestone_number(milestone) is None:
        raise TeachingError(MATERIALS_MISSING, "无有效的里程碑教学材料路径")
    relative = Path("docs") / "teaching" / f"{milestone}.json"
    try:
        base = Path(root).resolve()
        target = (base / relative).resolve(strict=True)
        if not target.is_relative_to(base) or not target.is_file():
            raise ValueError("材料必须是仓库内的文件")
        materials = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, RuntimeError, ValueError) as exc:
        raise TeachingError(MATERIALS_MISSING, f"无法读取教学材料 {relative.as_posix()}") from exc
    if not isinstance(materials, dict):
        raise TeachingError(MATERIALS_MISSING, f"{relative.as_posix()} 必须是 JSON 对象")
    return materials

def closure_gaps(root: str | Path, milestone: str, *, now: str | None = None) -> list[dict[str, Any]]:
    """把每条教学问题投影为一个 L1 收口缺口。"""
    number = _milestone_number(milestone)
    if number is None or number < 7:
        return []
    try:
        materials = load_materials(root, milestone)
    except TeachingError as exc:
        problems = [{"code": exc.code, "message": exc.detail}]
    else:
        problems = require_increment(milestone, materials, root=root, now=now)
    return [{"level": "L1", "subject": f"teaching:{milestone}", "detail": problem["message"], "gap": True, "code": problem["code"]} for problem in problems]
