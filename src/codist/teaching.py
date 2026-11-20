"""里程碑收口的教学材料判定，只读工作树。"""

from __future__ import annotations

import json
import re
from pathlib import Path, PureWindowsPath
from typing import Any

from . import review_debt

SCHEMA = "codist/teaching@1"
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


def require_increment(
    milestone: str, materials: Any, *, root: str | Path = ".", now: str | None = None,
) -> list[dict[str, str]]:
    """校验教学增量。直接调用时，文档默认相对于当前仓库根。"""
    number = _milestone_number(milestone)
    if number is None or number < 7:
        return []
    problems: list[dict[str, str]] = []

    def problem(code: str, path: str, message: str) -> None:
        problems.append({"code": code, "path": path, "message": f"{path}: {message}"})

    def field(row: dict, key: str, prefix: str, expected: type, *, missing_code: str = MISSING) -> Any:
        path = f"{prefix}/{key}"
        if key not in row:
            problem(missing_code, path, "缺少必填字段")
            return None
        value = row[key]
        if type(value) is not expected:
            problem(OUT_OF_RANGE, path, f"必须为 {expected.__name__} 类型")
            return None
        if expected is str and not value.strip():
            problem(missing_code, path, "不能为空")
            return None
        if expected is int and value < 0:
            problem(OUT_OF_RANGE, path, "必须为非负整数")
            return None
        return value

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
        field(rerun, "wall_hits", "/rerun", int)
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
    return [{"level": "L1", "subject": f"teaching:{milestone}", "detail": problem["message"],
             "gap": True, "code": problem["code"]} for problem in problems]
