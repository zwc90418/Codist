"""注册前八问、字段认领、谓词闭集与 manual 记录形状（REQ-42/49/61；AC-58/65/80）。

- **八问**：``declarations.checklist`` 按固定位置写属主、错误码、顺序、幂等、锁、配置、
  确定性、证据；缺项/空答案报 ``E_CHECKLIST_MISSING``，答案里的 REQ/AC 不在本图 scope、
  ``DEC-nn`` 不在 ``declarations.decisions`` 里报 ``E_CHECKLIST_DANGLING``。只有任务真的
  声明了 ``checklist`` 才判；引用项按**整串**匹配（``REQ-610`` ≠ ``REQ-61``）。
- **字段认领**：``FIELD_REQUIREMENTS`` 是“必填字段 → 认领它的 REQ”的唯一表；字段出现而
  认领 REQ 都不在 scope 时报 ``E_FIELD_NO_REQUIREMENT``。它跟八问同属
  ``codist/checklist`` 合同，只在图里有任务声明该 ``contracts`` 时判（``@1`` 旧图只读兼容）。
- **谓词闭集**：``intent`` 只许 ``red``/``green``（``red`` 的 ``expect`` 由
  ``drawing_checks`` 既有两码判）；``prerequisite`` 只许四个谓词、参数按对象 id 校验，
  谓词外报 ``E_PREREQUISITE_UNKNOWN``；``package_installed`` 用 ``find_spec`` 判真/假（AC-65 归 T10）。
- **manual 记录**：``dispatch/<里程碑>/manual.jsonl`` 一行一条
  ``{ac_id, owner, due, by, at, evidence, status}``；缺字段或过期的 ``open`` 记录被拒，
  文件缺失时该 AC 判“未验证”而不是默认通过。T04 只建形状，不填人工判定（DEC-16）。
  T05 起路径与 AC 集按里程碑取（``manual_path`` / ``manual_ac_ids``），默认 ``M1``
  保持既有 12 条记录的行为；没有记录仍是 unverified。

``check(block, findings, root=".")`` 是注册口统一签名（F6）：``root`` 只用于读 ``docs/plan.milestones.json`` 与 ``manual.jsonl``，不看进程 cwd。
"""

from __future__ import annotations

import importlib.util
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from .drawing_codes import drawing_finding
from .plan_model import load_prd

QUESTIONS: tuple[str, ...] = ("属主", "错误码", "顺序", "幂等", "锁", "配置", "确定性", "证据")
INTENTS: tuple[str, ...] = ("red", "green")
PREREQUISITES: tuple[str, ...] = ("prd_registered", "task_accepted", "milestone_confirmed", "package_installed")
PREDICATE_PATTERN = re.compile(r"^\s*([a-z_]+)\s*\((.*)\)\s*$")
PACKAGE_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*$")
AC_ID_PATTERN = re.compile(r"AC-\d{2}")
REF_TOKEN = re.compile(r"(?:REQ|AC|DEC)-\d{2}")
REF_SEPARATOR = re.compile(r"[/,，;；、\s]+")
CLAIMS_CONTRACT = "codist/checklist"

# 必填字段 → 认领它的 REQ（PRD-0001 rev11：REQ-21/22/23/42/49/61）。
FIELD_REQUIREMENTS: dict[str, tuple[str, ...]] = {
    "tasks": ("REQ-21",), "depends_on": ("REQ-21",), "steps": ("REQ-21",),
    "traces": ("REQ-21",), "architecture": ("REQ-22",), "confirmation": ("REQ-22",),
    "scope": ("REQ-22",), "milestone": ("REQ-22",), "deliverables": ("REQ-23",),
    "expected": ("REQ-23",), "must_not": ("REQ-23",), "done_when": ("REQ-23",),
    "prerequisite": ("REQ-42", "REQ-49"), "intent": ("REQ-42",),
    "declarations": ("REQ-61",),
}

PLAN_PATH = "docs/plan.milestones.json"
MILESTONE_PATTERN = re.compile(r"M\d{1,2}")
# M1 的旧路径字面量：默认参数与 ``manual_path("M1")`` 都用它，保证既有行为逐字节不变。
MANUAL_PATH = "dispatch/M1/manual.jsonl"
MANUAL_PATH_PATTERN = "dispatch/{milestone}/manual.jsonl"
MANUAL_FIELDS: tuple[str, ...] = ("ac_id", "owner", "due", "by", "at", "evidence", "status")
MANUAL_STATUSES: tuple[str, ...] = ("open", "verified")
# 已受理的 M1 集合（本图 10 条 + DRW-0001 的 AC-05/07，DEC-16）；收口后冻结，
# 不随 PRD 升版漂移。``manual_ac_ids(root, "M1")`` 必须与它相等。
MANUAL_AC_IDS = ("AC-02", "AC-05", "AC-07", "AC-33", "AC-34", "AC-37",
                 "AC-54", "AC-57", "AC-58", "AC-59", "AC-60", "AC-61")

def _add(findings: list[dict[str, str]], code: str, path: str, message: str) -> None:
    findings.append(drawing_finding(code, path, message))


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _tasks(block: dict[str, Any]) -> list[dict[str, Any]]:
    values = block.get("tasks")
    return [item for item in values if isinstance(item, dict)] if isinstance(values, list) else []


def _items(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _declarations(task: dict[str, Any]) -> dict[str, Any]:
    value = task.get("declarations")
    return value if isinstance(value, dict) else {}


def scope_refs(block: dict[str, Any]) -> set[str]:
    """本图 ``scope`` 里的 REQ/AC（``drawing_graph`` 已对 PRD 判过一次）。"""
    refs: set[str] = set()
    scope = block.get("scope")
    for key in ("req_refs", "ac_refs"):
        values = scope.get(key) if isinstance(scope, dict) else None
        if isinstance(values, list):
            refs.update(item for item in values if isinstance(item, str))
    return refs


def decision_ids(block: dict[str, Any]) -> set[str]:
    """本图全部五段记录的 id；八问里的 ``DEC-nn`` 必须指到其中之一。"""
    result: set[str] = set()
    for task in _tasks(block):
        for record in _items(_declarations(task).get("decisions")):
            if _text(record.get("id")):
                result.add(_text(record.get("id")))
    return result


def _dangling_refs(ref: str, scope: set[str], decisions: set[str]) -> list[str]:
    """每个引用项都必须**整串**是 REQ-nn / AC-nn / DEC-nn（F9：`REQ-610` ≠ `REQ-61`）。"""
    parts = [part for part in REF_SEPARATOR.split(ref.strip()) if part] or [ref.strip()]
    missing: list[str] = []
    for part in parts:
        if REF_TOKEN.fullmatch(part) is None:
            bad: str | None = part
        else:
            bad = None if part in (decisions if part.startswith("DEC-") else scope) else part
        if bad is not None and bad not in missing:
            missing.append(bad)
    return missing


def _check_questions(
    task: dict[str, Any], position: int, findings: list[dict[str, str]],
    scope: set[str], decisions: set[str],
) -> None:
    """八问按固定位置判：顺序即位置，缺项与空答案都算缺，指不到算悬空。"""
    declarations = _declarations(task)
    if "checklist" not in declarations:
        return
    values = declarations["checklist"]
    base = f"/tasks/{position}/declarations/checklist"
    if not isinstance(values, list):
        _add(findings, "E_CHECKLIST_MISSING", base, "八问必须按固定位置写成对象数组")
        return
    for index, question in enumerate(QUESTIONS):
        if index >= len(values):
            _add(findings, "E_CHECKLIST_MISSING", f"{base}/{index}",
                 f"缺第 {index + 1} 问「{question}」；八问固定为 " + "、".join(QUESTIONS))
            continue
        entry, sub = values[index], f"{base}/{index}"
        if not isinstance(entry, dict):
            _add(findings, "E_CHECKLIST_MISSING", sub, f"第 {index + 1} 问「{question}」必须是对象")
            continue
        if entry.get("q") != question:
            _add(findings, "E_CHECKLIST_MISSING", f"{sub}/q",
                 f"第 {index + 1} 问必须是「{question}」，实际是 {entry.get('q')!r}；顺序参与判定")
            continue
        ref = entry.get("ref")
        if not _text(ref):
            _add(findings, "E_CHECKLIST_MISSING", f"{sub}/ref",
                 f"八问「{question}」的答案为空；每问必须指到一条 REQ/AC 或 DEC-nn")
            continue
        for token in _dangling_refs(ref, scope, decisions):
            _add(findings, "E_CHECKLIST_DANGLING", f"{sub}/ref",
                 f"「{question}」的答案 {token} 指不到本图 scope 里的 REQ/AC，也指不到本图的 DEC-nn")
    if len(values) > len(QUESTIONS):
        _add(findings, "E_FIELD_OUT_OF_RANGE", f"{base}/{len(QUESTIONS)}",
             "八问固定八项；第九项没有位置（AC-79 的裁决记录兜底归 rev15，不在这里加）")


def _claims_declared(block: dict[str, Any]) -> bool:
    """图里有没有任务声明 ``contracts`` 含 ``codist/checklist``（字段认领的门闸）。"""
    for task in _tasks(block):
        for contract in _items(_declarations(task).get("contracts")):
            if contract.get("name") == CLAIMS_CONTRACT:
                return True
    return False


def _first_path(block: dict[str, Any], field: str) -> str | None:
    if field in block:
        return f"/{field}"
    for position, task in enumerate(_tasks(block)):
        if field in task:
            return f"/tasks/{position}/{field}"
        if field == "intent":
            for offset, step in enumerate(_items(task.get("steps"))):
                if "intent" in step:
                    return f"/tasks/{position}/steps/{offset}/intent"
    return None


def _check_field_claims(block, findings, scope) -> None:
    """每个出现的必填字段至少有一条认领 REQ，且那条 REQ 在本图 scope 里。"""
    if not _claims_declared(block):
        return
    for field, refs in FIELD_REQUIREMENTS.items():
        path = _first_path(block, field)
        if path is not None and not any(ref in scope for ref in refs):
            _add(findings, "E_FIELD_NO_REQUIREMENT", path, f"必填字段 {field} 没有 REQ 认领：{' / '.join(refs)} 都不在本图 scope")


def _check_intents(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    """``intent`` 是闭集；没写等于默认绿灯，不要求补。"""
    for position, task in enumerate(_tasks(block)):
        for offset, step in enumerate(_items(task.get("steps"))):
            if "intent" in step and step["intent"] not in INTENTS:
                _add(findings, "E_TYPE_MISMATCH", f"/tasks/{position}/steps/{offset}/intent", f"intent 只能是 {' / '.join(INTENTS)}，实际是 {step['intent']!r}")

def parse_prerequisite(value: Any) -> tuple[str, tuple[str, ...]] | None:
    """把 ``name(arg, ...)`` 拆成谓词名与参数；形状不对返回 ``None``。"""
    match = PREDICATE_PATTERN.match(value) if isinstance(value, str) else None
    if match is None:
        return None
    raw = match.group(2).strip()
    args = tuple(part.strip() for part in raw.split(",")) if raw else ()
    return None if any(not part for part in args) else (match.group(1), args)


def package_installed(name: str) -> bool:
    """``find_spec`` 的真/假两态；名字不合法或探测失败算假。"""
    if not isinstance(name, str) or PACKAGE_PATTERN.fullmatch(name) is None:
        return False
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, AttributeError, ValueError):
        return False


def _task_ids(block: dict[str, Any] | None) -> set[str]:
    return {_text(task.get("task_id")) for task in _tasks(block or {})} - {""}



def _plan_data(root: str | Path) -> dict[str, Any] | None:
    """读 ``docs/plan.milestones.json``；读不到或坏 JSON 返回 ``None``。"""
    try:
        data = json.loads((Path(root) / PLAN_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _milestone_ids(root: str | Path) -> set[str] | None:
    """读已确认的里程碑划分；读不到或坏 JSON 返回 ``None``（调用方按无法确证拒绝，F10）。"""
    data = _plan_data(root)
    entries = data.get("milestones") if data is not None else None
    if not isinstance(entries, list):
        return None
    return {_text(item.get("id")) for item in entries if isinstance(item, dict)} - {""}


def _prd_ref_ok(block: dict[str, Any], args: tuple[str, ...]) -> bool:
    prd = block.get("prd")
    prd_id = _text(prd.get("id")) if isinstance(prd, dict) else ""
    return (len(args) == 2 and args[0] == prd_id
            and re.fullmatch(r"\d+", args[1]) is not None and int(args[1]) >= 1)


def _prerequisite_issue(value: Any, block: dict[str, Any], root: str | Path) -> str | None:
    """一个 prerequisite 的形状/对象 id 问题；``None`` 表示合法（成立性另判）。"""
    parsed = parse_prerequisite(value)
    if parsed is None:
        return "prerequisite 必须是 name(arg, ...) 形式，不能是自由字符串"
    name, args = parsed
    if name not in PREREQUISITES:
        return f"谓词 {name} 不在闭集：{' / '.join(PREREQUISITES)}"
    if name == "prd_registered":
        if _prd_ref_ok(block, args):
            return None
        prd = block.get("prd")
        prd_id = _text(prd.get("id")) if isinstance(prd, dict) else "PRD-0001"
        return f"prd_registered 的参数必须是 ({prd_id}, <整数版本>)"
    if name == "task_accepted":
        return None if len(args) == 1 and args[0] in _task_ids(block) \
            else f"task_accepted({', '.join(args)}) 指不到本图的任务 id"
    if name == "milestone_confirmed":
        if len(args) != 1:
            return "milestone_confirmed 只接受一个里程碑 id"
        ids = _milestone_ids(root)
        if ids is None:
            return "milestone_confirmed 无法确证：docs/plan.milestones.json 读不到或不是合法 JSON"
        return None if args[0] in ids \
            else f"milestone_confirmed({args[0]}) 指不到已确认划分里的里程碑"
    return None if len(args) == 1 and PACKAGE_PATTERN.fullmatch(args[0]) is not None \
        else "package_installed 只接受一个可导入的包名"


def prerequisite_holds(
    value: Any, *, block: dict[str, Any] | None = None, root: str | Path = "."
) -> bool:
    """谓词是否成立；形状不合法、谓词未知或不成立都返回 ``False``。"""
    parsed = parse_prerequisite(value)
    if parsed is None or parsed[0] not in PREREQUISITES:
        return False
    name, args = parsed
    if name == "package_installed":
        return len(args) == 1 and package_installed(args[0])
    if name == "prd_registered":
        return _prd_ref_ok(block or {}, args)
    if name == "task_accepted":
        return len(args) == 1 and args[0] in _task_ids(block)
    ids = _milestone_ids(root)
    return len(args) == 1 and ids is not None and args[0] in ids


def _check_prerequisites(block, findings, root) -> None:
    for position, task in enumerate(_tasks(block)):
        values = task.get("prerequisite")
        for offset, value in enumerate(values if isinstance(values, list) else []):
            issue = _prerequisite_issue(value, block, root)
            if issue is not None:
                _add(findings, "E_PREREQUISITE_UNKNOWN",
                     f"/tasks/{position}/prerequisite/{offset}", issue)


def check(block: dict[str, Any], findings: list[dict[str, str]], root: str | Path = ".") -> None:
    """注册口统一签名 ``(block, findings, root)``：八问、字段、intent 与谓词。"""
    scope, decisions = scope_refs(block), decision_ids(block)
    for position, task in enumerate(_tasks(block)):
        _check_questions(task, position, findings, scope, decisions)
    _check_field_claims(block, findings, scope)
    _check_intents(block, findings)
    _check_prerequisites(block, findings, root)


def _parse_day(value: Any) -> date | None:
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def manual_path(milestone: str) -> str:
    """``dispatch/<里程碑>/manual.jsonl``；里程碑 id 只许 ``M1`` / ``M12`` 形式。"""
    if not isinstance(milestone, str) or MILESTONE_PATTERN.fullmatch(milestone) is None:
        raise ValueError(f"里程碑 id 必须是 M1 / M12 形式，实际是 {milestone!r}")
    return MANUAL_PATH if milestone == "M1" else MANUAL_PATH_PATTERN.format(milestone=milestone)


def manual_ac_ids(root: str | Path, milestone: str = "M1") -> tuple[str, ...]:
    """该里程碑 REQ 的 manual AC（PRD ``verify.kind == "manual"``），按 AC 编号排序。

    读不到 plan/PRD、里程碑没有 REQ、REQ 或 AC 在 PRD 里指不到、或推导结果为空时抛
    ``ValueError``：推导不出来不是“空集”，空集会让 ``pending_manual`` 静默变短。
    """
    manual_path(milestone)
    data = _plan_data(root)
    mapping = data.get("requirement_milestone") if data is not None else None
    if not isinstance(mapping, dict):
        raise ValueError(f"无法确证 {milestone} 的 REQ 集：{PLAN_PATH} 读不到或缺少 requirement_milestone")
    req_ids = sorted(req for req, assigned in mapping.items()
                     if isinstance(req, str) and assigned == milestone)
    if not req_ids:
        raise ValueError(f"里程碑 {milestone} 在 {PLAN_PATH} 的 requirement_milestone 里没有 REQ")
    try:
        prd = load_prd(Path(root))
    except (OSError, ValueError) as exc:
        raise ValueError(f"无法确证 {milestone} 的 manual AC：prd/ 下没有可读的 codist-prd 机器块") from exc
    requirements = {item.get("req_id"): item for item in prd.get("requirements") or []
                    if isinstance(item, dict)}
    acceptance = {item.get("ac_id"): item for item in prd.get("acceptance") or []
                  if isinstance(item, dict)}
    manual: list[str] = []
    for req in req_ids:
        node = requirements.get(req)
        if node is None:
            raise ValueError(f"PRD 里没有 {req}（{milestone} 的 REQ 集指不到）")
        refs = node.get("acceptance")
        if not isinstance(refs, list) or not refs:
            raise ValueError(f"PRD 的 {req} 没有 acceptance[]，无法确证 {milestone} 的 manual AC")
        for ac_id in refs:
            if not isinstance(ac_id, str):
                raise ValueError(f"{req} 的 acceptance[] 含非字符串项，无法确证 manual AC")
            ac = acceptance.get(ac_id)
            if ac is None:
                raise ValueError(f"PRD 的 acceptance[] 里没有 {ac_id}（{req} 引用），无法确证是否 manual")
            verify = ac.get("verify")
            if not isinstance(verify, dict) or not isinstance(verify.get("kind"), str):
                raise ValueError(f"{ac_id} 的 verify 缺失或形状不对，无法确证是否 manual")
            if verify["kind"] == "manual" and ac_id not in manual:
                manual.append(ac_id)
    if not manual:
        raise ValueError(f"里程碑 {milestone} 推导不出任何 manual AC；拒绝把空集当结论")
    return tuple(sorted(manual))


def load_manual(root: str | Path = ".", milestone: str = "M1") -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """读 ``dispatch/<里程碑>/manual.jsonl``；文件缺失返回空表（该 AC 判未验证）。"""
    path = manual_path(milestone)
    try:
        text = (Path(root) / path).read_text(encoding="utf-8")
    except OSError:
        return [], []
    records: list[dict[str, Any]] = []
    findings: list[dict[str, str]] = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        where = f"{path}:{number}"
        try:
            record = json.loads(line)
        except ValueError:
            _add(findings, "E_BLOCK_NOT_JSON", where, "manual 记录必须是合法 JSON")
            continue
        if isinstance(record, dict):
            records.append(record)
        else:
            _add(findings, "E_TYPE_MISMATCH", where, "manual 记录必须是对象")
    return records, findings


def _manual_issue(record: dict[str, Any], where: str, today: date) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for field in MANUAL_FIELDS:
        if field not in record:
            _add(findings, "E_FIELD_MISSING", f"{where}/{field}", f"manual 记录缺字段 {field}")
    for field in record:
        if field not in MANUAL_FIELDS:
            _add(findings, "E_FIELD_UNKNOWN", f"{where}/{field}", f"未定义的 manual 字段 {field}")
    ac_id = record.get("ac_id")
    if "ac_id" in record and not (isinstance(ac_id, str) and AC_ID_PATTERN.fullmatch(ac_id)):
        _add(findings, "E_ID_FORMAT", f"{where}/ac_id", "ac_id 必须是 AC-02 形式")
    if "owner" in record and not _text(record.get("owner")):
        _add(findings, "E_FIELD_MISSING", f"{where}/owner", "owner 不能为空")
    due = _parse_day(record.get("due")) if "due" in record else None
    if "due" in record and due is None:
        _add(findings, "E_TYPE_MISMATCH", f"{where}/due", "due 必须是 YYYY-MM-DD")
    status = record.get("status")
    if "status" in record and status not in MANUAL_STATUSES:
        _add(findings, "E_FIELD_OUT_OF_RANGE", f"{where}/status", f"status 只能是 {' / '.join(MANUAL_STATUSES)}")
    for field in ("by", "at", "evidence"):
        if field in record and not isinstance(record.get(field), str):
            _add(findings, "E_TYPE_MISMATCH", f"{where}/{field}", f"{field} 必须是字符串")
    if status == "verified":
        for field in ("by", "at", "evidence"):
            if not _text(record.get(field)):
                _add(findings, "E_FIELD_MISSING", f"{where}/{field}",
                     "status=verified 必须写清谁、何时、依据链接")
    if due is not None and due < today:
        _add(findings, "E_FIELD_OUT_OF_RANGE", f"{where}/due",
             f"due {due.isoformat()} 已过期（status={status!r}）：过期即拒，任何 status 都不例外")
    return findings


def check_manual(root: str | Path = ".", milestone: str = "M1",
                 *, today: date | None = None) -> list[dict[str, str]]:
    """校验 manual 记录的形状、过期与重复；缺文件不报错（那是“未验证”）。"""
    path = manual_path(milestone)
    records, findings = load_manual(root, milestone)
    day, seen = today or date.today(), set()
    for offset, record in enumerate(records, 1):
        where = f"{path}:{offset}"
        findings.extend(_manual_issue(record, where, day))
        identity = _text(record.get("ac_id"))
        if identity in seen:
            _add(findings, "E_ID_DUPLICATE", f"{where}/ac_id", f"ac_id 重复：{identity}")
        if identity:
            seen.add(identity)
    return findings


def manual_status(root: str | Path, ac_id: str, milestone: str = "M1",
                  *, today: date | None = None) -> str:
    """一条 manual AC 的判定状态：``verified`` 或 ``unverified``（缺文件即后者）。"""
    path = manual_path(milestone)
    records, findings = load_manual(root, milestone)
    if findings:
        return "unverified"
    day = today or date.today()
    for offset, record in enumerate(records, 1):
        if record.get("ac_id") == ac_id:
            if _manual_issue(record, f"{path}:{offset}", day):
                return "unverified"
            return "verified" if record.get("status") == "verified" else "unverified"
    return "unverified"


def pending_manual(root: str | Path = ".", milestone: str = "M1",
                   *, today: date | None = None) -> list[str]:
    """还没被判定的 manual AC，按 AC 编号排序（确定性输出）。

    ``M1`` 用已受理的 12 条常量（收口即冻结，不随 PRD 升版漂移）；其它里程碑从
    plan/PRD 现推（``manual_ac_ids``），推导不出来就抛，不拿空集当全绿。
    """
    ids = MANUAL_AC_IDS if milestone == "M1" else manual_ac_ids(root, milestone)
    return [ac for ac in ids if manual_status(root, ac, milestone, today=today) != "verified"]
