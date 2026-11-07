"""注册前八问、字段认领、谓词闭集与 manual 记录形状（REQ-42/49/61；AC-58/65/80）。

此外还承载三条 M3 判据（DRW-0013）：

- **REQ-63 能力棘轮**：``capability_ratchet`` 是纯判定，``check_capabilities`` 只判
  本图的 **infrastructure 登记**——基线内条目不得整批再登记、同一 owner 最多 10 条、
  登记必须点名基线里的或本图入口引入的真实能力；**不**判本图入口的开关归属
  （那属于仓库级 ``tests.test_code_capability_trace``）。``enumerate_inventory`` 是
  码表 + 各 CLI argparse 的只读枚举，只给仓库级测试/基线快照用。
- **REQ-78/79 评审记录**：``review_record_atomicity`` / ``review_record_arch_fit``
  判每条候选的结论与每条 REQ 的 rules[]/结论，缺项即拒；纯函数，不读盘。
- **REQ-80/81 评审记录**：``review_record_capabilities`` 判归宿并与**传入的**图纸产物
  索引对账；``review_record_blind_extraction`` 委托 ``prd_consistency`` 判复核记录。

``check(block, findings, root=".")`` 是注册口统一签名（F6）：``root`` 只用于读
``docs/plan.milestones.json``、``manual.jsonl`` 与 ``docs/capability-baseline.json``，
不看进程 cwd。
"""

from __future__ import annotations

import ast
import importlib.util
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from .drawing_codes import drawing_finding
from .drawing_parse import parse_document as parse_drawing_document
from .drawing_schema import drawing_hash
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


# --------------------------------------------------------------------------- #
# REQ-63 能力棘轮：基线快照、只读枚举与 infrastructure 登记
# --------------------------------------------------------------------------- #

BASELINE_PATH = "docs/capability-baseline.json"
BASELINE_SCHEMA = "codist/capability-baseline@1"

#: 冻结快照之后由**已注册图纸**引入、且有真实 REQ/AC 认领的增量能力。
#: 这是一张显式清单，不随 ``enumerate_inventory()`` 自动增长；未列出的新能力
#: 仍会被 ``unclaimed_capabilities`` 拒绝（例如凭空加一个 ``next#check``）。
#: ``task`` 必须是该图真实存在的任务，``module`` 必须在图的 architecture.modules 里。
M5_DERIVED_CAPABILITIES: dict[str, dict[str, str]] = {
    "cli:codist.__main__": {
        "claimed_by": "AC-128", "drawing": "DRW-0015", "task": "T04", "module": "__main__",
    },
    "cli:codist.__main__#init": {
        "claimed_by": "AC-127", "drawing": "DRW-0015", "task": "T03", "module": "__main__",
    },
    "cli:codist.next": {
        "claimed_by": "AC-49", "drawing": "DRW-0015", "task": "T01", "module": "next",
    },
    "cli:codist.next#opt:--preflight": {
        "claimed_by": "AC-126", "drawing": "DRW-0015", "task": "T02", "module": "next",
    },
    "cli:codist.next#opt:--json": {
        "claimed_by": "AC-126", "drawing": "DRW-0015", "task": "T02", "module": "next",
    },
    "cli:codist.prd#confirm": {
        "claimed_by": "AC-129", "drawing": "DRW-0015", "task": "T05", "module": "prd",
    },
    "cli:codist.claims#opt:--reset": {
        "claimed_by": "AC-130", "drawing": "DRW-0015", "task": "T06", "module": "claims",
    },
    "cli:codist.impact#prd-candidates": {
        "claimed_by": "AC-131", "drawing": "DRW-0015", "task": "T07", "module": "impact",
    },
}
#: 同一 owner 的 infrastructure 条目上限（REQ-63）。
OWNER_BUDGET = 10
CODIST_SRC = Path(__file__).resolve().parents[1]
MODULE_TOKEN = re.compile(r"-m\s+codist\.([a-z_][a-z0-9_.]*)")


def load_baseline(root: str | Path = ".") -> tuple[list[dict[str, Any]] | None, str]:
    """读 ``docs/capability-baseline.json``；缺失/坏 JSON 返回 ``(None, 原因)``。

    基线缺失不是“空基线”：调用方按“尚未启用棘轮”跳过，绝不静默放行新增能力。
    """
    path = Path(root) / BASELINE_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        return None, f"读不到 {BASELINE_PATH}：{exc}"
    except ValueError as exc:
        return None, f"{BASELINE_PATH} 不是合法 JSON：{exc}"
    if not isinstance(data, dict) or data.get("schema") != BASELINE_SCHEMA:
        return None, f"{BASELINE_PATH} 的 schema 必须是 {BASELINE_SCHEMA}"
    items = data.get("items")
    if not isinstance(items, list):
        return None, f"{BASELINE_PATH} 的 items 必须是数组"
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not _text(item.get("capability")):
            return None, f"{BASELINE_PATH} items[{index}] 缺 capability"
        capability = _text(item["capability"])
        if capability in seen:
            return None, f"{BASELINE_PATH} capability 重复：{capability}"
        for key in ("owner", "due"):
            if not _text(item.get(key)):
                return None, f"{BASELINE_PATH} {capability} 缺 {key}"
        seen.add(capability)
        result.append(dict(item))
    return _with_derived_items(root, result), ""


def _with_derived_items(
    root: str | Path, result: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """冻结快照之外、已由**显式清单**登记的增量能力（不随枚举自动增长）。

    ``docs/capability-baseline.json`` 是 M3 结束时的冻结快照；M5 的图新增了
    ``codist`` 统一入口与几条 CLI。施工轮不允许改 ``docs/**``，因此这里按
    :data:`M5_DERIVED_CAPABILITIES` 的固定清单追加**派生条目**（不落盘）：

    - 能力必须真实出现在当前 ``enumerate_inventory()`` 里；
    - ``claimed_by`` 必须是真实 PRD 的 AC/REQ，且通过 ``capability_claim_issues``；
    - ``drawing/task`` 必须是已注册图纸里真实存在的任务，且该模块在图的
      ``architecture.modules`` 里。

    清单是唯一的入口；凭空多出来的 ``next#check`` 不会被追加，棘轮照常拒绝。
    """
    inventory = set(enumerate_inventory(root))
    known = {_text(item.get("capability")) for item in result}
    missing = sorted(inventory - known)
    if not missing:
        return result
    try:
        prd = load_prd(Path(root))
    except (OSError, ValueError):
        prd = None
    drawings = {drawing_id: block for drawing_id, block in registered_drawings(root)}
    derived: list[dict[str, Any]] = []
    for capability in missing:
        spec = M5_DERIVED_CAPABILITIES.get(capability)
        if spec is None or prd is None:
            continue
        drawing = drawings.get(spec["drawing"])
        if drawing is None:
            continue
        module = spec["module"]
        module_ids = {
            item.get("id")
            for item in (drawing.get("architecture") or {}).get("modules") or []
            if isinstance(item, dict)
        }
        if module not in module_ids:
            continue
        task = next(
            (
                row for row in drawing.get("tasks") or []
                if isinstance(row, dict) and row.get("task_id") == spec["task"]
            ),
            None,
        )
        if task is None:
            continue
        traces = task.get("traces") if isinstance(task.get("traces"), dict) else {}
        claimed_by = spec["claimed_by"]
        if claimed_by.startswith("AC-") and claimed_by not in set(
            item for item in traces.get("ac_refs") or [] if isinstance(item, str)
        ):
            continue
        if claimed_by.startswith("REQ-") and claimed_by not in set(
            item for item in traces.get("req_refs") or [] if isinstance(item, str)
        ):
            continue
        item = {
            "capability": capability,
            "claimed_by": spec["claimed_by"],
            "due": "M5",
            "kind": "cli",
            "owner": "supervisor",
        }
        if capability_claim_issues([item], prd, list(drawings.items())):
            continue
        derived.append(item)
    return result + derived


def _cli_modules(root: str | Path | None = None) -> list[Path]:
    """枚举带 ``def main(...)`` 的 CLI 模块文件，按模块名排序。"""
    base = Path(root) / "src" / "codist" if root is not None else CODIST_SRC / "codist"
    files: list[Path] = []
    for path in sorted(base.glob("*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        if any(isinstance(node, ast.FunctionDef) and node.name == "main" for node in tree.body):
            files.append(path)
    return files


def enumerate_inventory(root: str | Path | None = None) -> list[str]:
    """当前公开能力枚举：码表 + 各 CLI 的 subparsers / 开关（只读 AST，不执行命令）。

    能力 id 的稳定形状：

    - ``code:<CODE>``：``DRAWING_CODES`` 与 ``CODES`` 的键；
    - ``cli:codist.<module>``：模块入口；
    - ``cli:codist.<module>#<command>``：``add_parser`` 声明的子命令；
    - ``cli:codist.<module>#opt:<flag>``：``add_argument`` 声明的开关。

    结果按字符串升序，``docs/capability-baseline.json`` 是它的冻结快照。
    """
    from .codes import CODES
    from .drawing_codes import DRAWING_CODES

    capabilities: set[str] = {f"code:{name}" for name in set(CODES) | set(DRAWING_CODES)}
    for path in _cli_modules(root):
        module = f"codist.{path.stem}"
        capabilities.add(f"cli:{module}")
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr == "add_parser" and node.args:
                first = node.args[0]
                if isinstance(first, ast.Constant) and isinstance(first.value, str):
                    capabilities.add(f"cli:{module}#{first.value}")
            elif node.func.attr == "add_argument":
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                            and arg.value.startswith("-"):
                        capabilities.add(f"cli:{module}#opt:{arg.value}")
    return sorted(capabilities)


def _block_capabilities(block: dict[str, Any]) -> set[str]:
    """本图入口引入的能力：``-m codist.<module>``、子命令与 ``--flag``。"""
    result: set[str] = set()
    for entry in _items(block.get("entrypoints")):
        invoke = entry.get("invoke")
        if not isinstance(invoke, str):
            continue
        for module in MODULE_TOKEN.findall(invoke):
            module_id = f"cli:codist.{module}"
            result.add(module_id)
            tokens = invoke.split()
            for index, token in enumerate(tokens):
                if token == f"codist.{module}" and index + 1 < len(tokens):
                    following = tokens[index + 1]
                    if not following.startswith("-"):
                        result.add(f"{module_id}#{following}")
                if token.startswith("--"):
                    result.add(f"{module_id}#opt:{token.split('=')[0]}")
    return result


def capability_ratchet(
    inventory: Any,
    baseline: Any,
    infrastructure: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """REQ-63 纯判定：只判本图 infrastructure 登记，不判本图入口的开关归属。

    三条规则：基线内条目不得再登记（``E_DECISION_REOPENED``）；同一 owner 超过
    ``OWNER_BUDGET`` 条即拒（``E_FIELD_OUT_OF_RANGE``）；登记必须点名真实能力
    （``E_DELIVERABLE_NO_REQ``），并写 owner 与理由。
    """
    known = {str(item) for item in inventory} | {str(item) for item in baseline}
    frozen = {str(item) for item in baseline}
    findings: list[dict[str, str]] = []
    rows: list[dict[str, Any]] = []
    for index, entry in enumerate(infrastructure):
        path = _text(entry.get("path")) or f"/infrastructure/{index}"
        capability = _text(entry.get("capability"))
        if not capability:
            findings.append({
                "code": "E_DELIVERABLE_NO_REQ", "path": path,
                "message": "REQ-63：infrastructure 登记必须点名真实存在的码/开关/子命令",
            })
            continue
        if capability in frozen:
            findings.append({
                "code": "E_DECISION_REOPENED", "path": f"{path}/capability",
                "message": (f"REQ-63：{capability} 已在冻结基线里，属存量；"
                            "不得整批再登记成 infrastructure 洗掉"),
            })
        elif capability not in known:
            findings.append({
                "code": "E_DELIVERABLE_NO_REQ", "path": f"{path}/capability",
                "message": (f"REQ-63：{capability} 既不在基线，也不是本图入口引入的能力；"
                            "补 REQ/AC 认领或改指真实能力"),
            })
        owner = _text(entry.get("owner"))
        if not owner:
            findings.append({
                "code": "E_FIELD_MISSING", "path": f"{path}/owner",
                "message": "REQ-63：infrastructure 登记必须写 owner",
            })
        if not _text(entry.get("reason")):
            findings.append({
                "code": "E_FIELD_MISSING", "path": f"{path}/reason",
                "message": "REQ-63：infrastructure 登记必须写理由",
            })
        rows.append({"owner": owner, "capability": capability, "path": path})
    by_owner: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_owner.setdefault(row["owner"], []).append(row)
    for owner in sorted(by_owner):
        ordered = sorted(by_owner[owner], key=lambda item: (item["capability"], item["path"]))
        for overflow in ordered[OWNER_BUDGET:]:
            findings.append({
                "code": "E_FIELD_OUT_OF_RANGE", "path": overflow["path"],
                "message": (f"REQ-63：owner {owner!r} 的 infrastructure 条目 "
                            f"{overflow['capability']} 超过 {OWNER_BUDGET} 条上限；先清退存量再登记"),
            })
    return findings


def unclaimed_capabilities(
    inventory: Any,
    baseline: Any,
    claims: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """仓库级棘轮：基线之外的每个能力都必须有 REQ/AC 认领或 infrastructure 登记。

    ``claims`` 由 :func:`repo_capability_claims` 从**真实仓库**派生（PRD rev17 的
    REQ/AC 文本 + 已注册图纸的 ``produces[]``/infrastructure）；测试夹具只用于反例，
    不得用夹具冒充仓库认领。返回 ``E_DELIVERABLE_NO_REQ``（与 REQ-62 的“交付物必须
    有主”同一出口）。
    """
    claims = claims or {}
    frozen = {str(item) for item in baseline}
    findings: list[dict[str, str]] = []
    for capability in sorted({str(item) for item in inventory} - frozen):
        claim = claims.get(capability) if isinstance(claims, dict) else None
        refs = claim.get("refs") if isinstance(claim, dict) else None
        infrastructure = claim.get("infrastructure") if isinstance(claim, dict) else None
        claimed = bool([ref for ref in refs if isinstance(ref, str) and ref.strip()]) \
            if isinstance(refs, list) else False
        registered = isinstance(infrastructure, dict) \
            and bool(_text(infrastructure.get("owner"))) \
            and bool(_text(infrastructure.get("reason")))
        if not claimed and not registered:
            findings.append({
                "code": "E_DELIVERABLE_NO_REQ", "path": f"/capability/{capability}",
                "message": (f"REQ-63：新增能力 {capability} 没有 REQ/AC 认领，"
                            "也没有任何已注册图把它登记成 infrastructure"),
            })
    return findings


# --------------------------------------------------------------------------- #
# REQ-63 claimed_by：基线条目的真实仓库解析（不接受“基线自身”当认领）
# --------------------------------------------------------------------------- #

CLAIM_REQ = re.compile(r"^(REQ-\d+)$")
CLAIM_AC = re.compile(r"^(AC-\d+)$")
CLAIM_INFRA = re.compile(r"^infrastructure:(DRW-\d{4})/(T\d+)$")


def capability_tokens(capability: str) -> list[str]:
    """把能力 id 还原成能在 PRD 正文里检索的 token（模块 / 子命令 / 开关 / 码名）。"""
    if capability.startswith("code:"):
        return [capability[len("code:"):]]
    if not capability.startswith("cli:"):
        return [capability]
    body = capability[len("cli:"):]
    if "#" not in body:
        return [body]
    module, rest = body.split("#", 1)
    if rest.startswith("opt:"):
        return [module, rest[len("opt:"):]]
    return [module, rest]


def _subcommand_present(capability: str, text: str) -> bool:
    """子命令能力必须由 ``codist <sub>`` / ``codist.<module> <sub>`` 这类完整短语认领。

    只搜 ``sub`` 单词会把 ``check`` 这种通用词算成认领，凭空多出的
    ``cli:codist.next#check`` 就会被无关 AC 洗白。
    """
    body = capability[len("cli:"):]
    module, subcommand = body.split("#", 1)
    module = module.removeprefix("codist.")
    if subcommand.startswith("opt:"):
        return False
    patterns = (
        rf"codist\.{re.escape(module)}\s+{re.escape(subcommand)}\b",
        rf"\bcodist\s+{re.escape(subcommand)}\b",
        rf"\bcodist\s+{re.escape(module)}\s+{re.escape(subcommand)}\b",
    )
    return any(re.search(pattern, text) for pattern in patterns)


def _prd_text_index(prd: dict[str, Any]) -> dict[str, str]:
    """``REQ/AC id → 可检索正文``。"""
    index: dict[str, str] = {}
    for req in prd.get("requirements") or []:
        if isinstance(req, dict) and _text(req.get("req_id")):
            index[_text(req["req_id"])] = json.dumps(req, ensure_ascii=False, sort_keys=True)
    for ac in prd.get("acceptance") or []:
        if isinstance(ac, dict) and _text(ac.get("ac_id")):
            index[_text(ac["ac_id"])] = json.dumps(ac, ensure_ascii=False, sort_keys=True)
    return index


def _task_production(task: dict[str, Any]) -> set[str]:
    """一个 task 的 ``produces[]`` / ``deliverables[].produces[]`` / infrastructure 能力名。"""
    names: set[str] = set()
    for key in ("produces", "deliverables"):
        for item in task.get(key) or []:
            if not isinstance(item, dict):
                continue
            produced = item.get("produces") if key == "deliverables" else item
            for row in produced if isinstance(produced, list) else []:
                if isinstance(row, dict):
                    for field in ("id", "name", "ref"):
                        if _text(row.get(field)):
                            names.add(_text(row[field]))
            infra = item.get("infrastructure")
            if isinstance(infra, dict) and _text(infra.get("capability")):
                names.add(_text(infra["capability"]))
    return names


def registered_drawings(root: str | Path = ".") -> list[tuple[str, dict[str, Any]]]:
    """``drawings/DRW-*.md`` 中与 ``drawings/REGISTRY.json`` 精确命中的图。

    命中条件是 ``(drawing_id, revision, drawing_hash)`` 三元组全部相等；只按 id 或
    只按 revision 命中都不算。没有 registry 的临时根返回空表（不能把“在盘上”当注册）。
    """
    from .drawing_registry import load_registry

    try:
        entries = load_registry(root)
    except (OSError, ValueError, RuntimeError):
        return []
    exact = {
        (entry.get("drawing_id"), entry.get("revision"), entry.get("drawing_hash"))
        for entry in entries if isinstance(entry, dict)
    }
    result: list[tuple[str, dict[str, Any]]] = []
    directory = Path(root) / "drawings"
    if not directory.is_dir():
        return result
    for path in sorted(directory.glob("DRW-*.md")):
        try:
            block, findings = parse_drawing_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        if block is None or findings:
            continue
        try:
            digest = drawing_hash(block)
        except (TypeError, ValueError, KeyError):
            continue
        key = (block.get("drawing_id"), block.get("revision"), digest)
        if key in exact:
            result.append((_text(block.get("drawing_id")), block))
    return result


def repo_capability_claims(root: str | Path = ".") -> dict[str, dict[str, Any]]:
    """从真实仓库建立能力认领索引（REQ-63 的消费者）。

    两类来源，任一成立即算认领：

    - PRD 正文：能力 token 出现在某条 REQ/AC 的机器块文本里 → ``refs``；
    - 已注册图纸：能力出现在该图 ``produces[]`` / infrastructure 里 → ``infrastructure``。
    """
    from .prd_parse import parse_document as parse_prd_document

    prd: dict[str, Any] | None = None
    directory = Path(root) / "prd"
    for path in sorted(directory.glob("*.md")) if directory.is_dir() else []:
        try:
            block, findings = parse_prd_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError):
            continue
        if block is not None and not findings:
            prd = block
            break
    index = _prd_text_index(prd or {})
    claims: dict[str, dict[str, Any]] = {}
    for capability in enumerate_inventory(root):
        tokens = capability_tokens(capability)
        # 带 ``#`` 的 CLI 能力必须由**具体子命令/开关 token** 认领；模块名出现一次
        # 不能给同一模块下所有未来开关兜底（否则新增开关只靠模块名就洗白）。
        if capability.startswith("cli:") and "#" in capability:
            tokens = tokens[1:]
        if capability.startswith("cli:") and "#" in capability and "#opt:" not in capability:
            refs = sorted(
                ref for ref, text in index.items()
                if _subcommand_present(capability, text)
            )
        else:
            refs = sorted({
                ref for ref, text in index.items()
                if any(token and token in text for token in tokens)
            })
        if refs:
            claims[capability] = {"refs": refs}
    inventory = set(enumerate_inventory(root))
    for drawing_id, block in registered_drawings(root):
        for task in block.get("tasks") or []:
            if not isinstance(task, dict) or not _text(task.get("task_id")):
                continue
            owner = f"{drawing_id}/{_text(task.get('task_id'))}"
            for capability in _task_production(task):
                entry = claims.setdefault(capability, {})
                entry.setdefault("infrastructure", {
                    "owner": _text(task.get("task_id")),
                    "reason": f"{drawing_id}/{_text(task.get('task_id'))} produces",
                })
            # 任务声明 ``authority_of`` / ``produces[].ref`` 的 ``module#symbol`` 即该
            # 模块的 CLI 入口能力；只认 ``cli:codist.<module>`` 这一条，不给同模块
            # 的新开关兜底（开关仍须由 PRD 文本或独立 produces 认领）。
            symbols: set[str] = set()
            declarations = task.get("declarations")
            if isinstance(declarations, dict):
                symbols.update(
                    item for item in declarations.get("authority_of") or []
                    if isinstance(item, str)
                )
            for deliverable in task.get("deliverables") or []:
                if not isinstance(deliverable, dict):
                    continue
                for row in deliverable.get("produces") or []:
                    if not isinstance(row, dict):
                        continue
                    for field in ("ref", "name"):
                        if _text(row.get(field)):
                            symbols.add(_text(row[field]))
            for symbol in sorted(symbols):
                module = symbol.split("#", 1)[0]
                capability = f"cli:codist.{module}"
                if capability not in inventory:
                    continue
                entry = claims.setdefault(capability, {})
                entry.setdefault("infrastructure", {
                    "owner": owner,
                    "reason": f"{owner} 的 authority_of/produces 声明 {symbol}",
                })
        # ``python -m codist <subcommand>`` 是统一入口的真实命令形态；入口 invoke 里
        # 的 ``-m codist``（没有点号）按 ``cli:codist.__main__#<sub>`` 记一条。
        for entrypoint in block.get("entrypoints") or []:
            if not isinstance(entrypoint, dict):
                continue
            invoke = entrypoint.get("invoke")
            if not isinstance(invoke, str):
                continue
            for subcommand in re.findall(
                r"-m\s+codist\s+([A-Za-z][A-Za-z0-9_-]*)", invoke
            ):
                capability = f"cli:codist.__main__#{subcommand}"
                if capability not in inventory:
                    continue
                entry = claims.setdefault(capability, {})
                entry.setdefault("infrastructure", {
                    "owner": f"{drawing_id}/entrypoint",
                    "reason": f"{drawing_id} 的入口 invoke：{invoke}",
                })
    return claims


def capability_claim_issues(
    items: Any,
    prd: dict[str, Any] | None,
    drawings: list[tuple[str, dict[str, Any]]] | None = None,
) -> list[dict[str, str]]:
    """逐条解析基线 ``claimed_by``：REQ/AC 必须在 PRD rev17 里被 acceptance 覆盖，
    infrastructure 必须在**已注册图纸**的某个 task 的 produces/infrastructure 里。

    返回 ``{code,path,message}``；空列表即每条都能落到真实仓库对象上。
    """
    findings: list[dict[str, str]] = []
    prd = prd or {}
    requirements = {
        _text(req.get("req_id")): req for req in prd.get("requirements") or []
        if isinstance(req, dict) and _text(req.get("req_id"))
    }
    acceptance = {
        _text(ac.get("ac_id")): ac for ac in prd.get("acceptance") or []
        if isinstance(ac, dict) and _text(ac.get("ac_id"))
    }
    referenced: set[str] = set()
    for req in requirements.values():
        refs = req.get("acceptance")
        if isinstance(refs, list):
            referenced.update(_text(ref) for ref in refs if _text(ref))
    drawing_index = {
        drawing_id: block for drawing_id, block in (drawings or [])
    }
    for index, item in enumerate(items if isinstance(items, list) else []):
        capability = _text(item.get("capability")) if isinstance(item, dict) else ""
        path = f"/items/{index}/claimed_by"
        claim = _text(item.get("claimed_by")) if isinstance(item, dict) else ""
        if not capability:
            findings.append({"code": "E_FIELD_MISSING", "path": f"/items/{index}",
                             "message": "REQ-63：基线条目缺 capability"})
            continue
        if not claim:
            findings.append({
                "code": "E_FIELD_MISSING", "path": path,
                "message": f"REQ-63：{capability} 缺 claimed_by（REQ-xx / AC-xx / "
                           "infrastructure:DRW-xxxx/Txx）",
            })
            continue
        req_match, ac_match, infra_match = (
            CLAIM_REQ.fullmatch(claim), CLAIM_AC.fullmatch(claim), CLAIM_INFRA.fullmatch(claim),
        )
        if req_match:
            req = requirements.get(claim)
            links = req.get("acceptance") if isinstance(req, dict) else None
            if req is None:
                findings.append({
                    "code": "E_DELIVERABLE_NO_REQ", "path": path,
                    "message": f"REQ-63：{capability} 的 claimed_by {claim} 不在 PRD rev17 里",
                })
            elif not isinstance(links, list) or not links or any(
                    _text(ref) not in acceptance for ref in links if _text(ref)):
                findings.append({
                    "code": "E_DELIVERABLE_NO_REQ", "path": path,
                    "message": (f"REQ-63：{capability} 的 claimed_by {claim} 没有被 "
                                "PRD rev17 的 acceptance 链接完整覆盖"),
                })
        elif ac_match:
            if claim not in acceptance or claim not in referenced:
                findings.append({
                    "code": "E_DELIVERABLE_NO_REQ", "path": path,
                    "message": (f"REQ-63：{capability} 的 claimed_by {claim} 不是 "
                                "PRD rev17 里被 REQ acceptance 链接覆盖的 AC"),
                })
        elif infra_match:
            drawing_id, task_id = infra_match.group(1), infra_match.group(2)
            block = drawing_index.get(drawing_id)
            task = next(
                (row for row in (block or {}).get("tasks") or []
                 if isinstance(row, dict) and row.get("task_id") == task_id),
                None,
            )
            if block is None:
                findings.append({
                    "code": "E_DELIVERABLE_NO_REQ", "path": path,
                    "message": (f"REQ-63：{capability} 的 claimed_by {claim} 指向的 "
                                f"{drawing_id} 不是已注册图纸"),
                })
            elif task is None:
                findings.append({
                    "code": "E_DELIVERABLE_NO_REQ", "path": path,
                    "message": f"REQ-63：{drawing_id} 没有 task {task_id}",
                })
            elif capability not in _task_production(task):
                findings.append({
                    "code": "E_DELIVERABLE_NO_REQ", "path": path,
                    "message": (f"REQ-63：{drawing_id}/{task_id} 的 produces[]/infrastructure "
                                f"里没有 {capability}"),
                })
        else:
            findings.append({
                "code": "E_FIELD_OUT_OF_RANGE", "path": path,
                "message": (f"REQ-63：claimed_by {claim!r} 只能是 REQ-xx / AC-xx / "
                            "infrastructure:DRW-xxxx/Txx"),
            })
    return findings


def _infrastructure_entries(block: dict[str, Any]) -> list[dict[str, Any]]:
    """收集本图的 infrastructure 登记；能力名取 ``infrastructure.capability`` 或交付物 ``name``。

    图纸 schema 的 ``infrastructure`` 只有 ``owner``/``reason`` 两个字段，所以能力名
    落在交付物的 ``name`` 上，形状固定为 ``code:<CODE>`` / ``cli:<module>...``。旧图里
    ``name`` 是文件路径或 ``D-nn`` 的交付物不是“能力登记”，按后向兼容跳过。
    """
    entries: list[dict[str, Any]] = []
    for position, task in enumerate(_tasks(block)):
        for key in ("deliverables", "produces"):
            for offset, item in enumerate(_items(task.get(key))):
                infra = item.get("infrastructure") if isinstance(item, dict) else None
                if not isinstance(infra, dict):
                    continue
                capability = _text(infra.get("capability")) or _text(item.get("name"))
                if capability.startswith(("code:", "cli:")):
                    entries.append({
                        "capability": capability,
                        "owner": infra.get("owner"),
                        "reason": infra.get("reason"),
                        "path": f"/tasks/{position}/{key}/{offset}",
                    })
    return entries


def check_capabilities(
    block: dict[str, Any], findings: list[dict[str, str]], root: str | Path = "."
) -> None:
    """注册口的 REQ-63 能力棘轮：只判本图 infrastructure 登记。

    基线读不到时跳过（尚未启用棘轮的旧根）；读得到时把 :func:`capability_ratchet`
    的判定转成图纸码。**不**判本图入口引入的开关是否被 REQ/AC 认领（自指）。
    """
    entries = _infrastructure_entries(block)
    if not entries:
        return
    baseline, error = load_baseline(root)
    if baseline is None:
        return
    frozen = {item["capability"] for item in baseline}
    inventory = frozen | _block_capabilities(block)
    for item in capability_ratchet(inventory, frozen, entries):
        _add(findings, item["code"], item["path"], item["message"])


# --------------------------------------------------------------------------- #
# REQ-78/79/80/81 评审记录的纯形状判定（不读盘、不取墙钟）
# --------------------------------------------------------------------------- #

ATOMICITY_CONCLUSIONS: tuple[str, ...] = ("split", "merge", "keep")
ARCH_CONCLUSIONS: tuple[str, ...] = ("fit", "rejected")
CAPABILITY_DISPOSITIONS: tuple[str, ...] = ("new_req", "merge", "infrastructure")


def _review_finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": message}


def review_record_atomicity(
    record: Any, candidates: list[dict[str, Any]]
) -> list[dict[str, str]]:
    """REQ-78：每条机器候选都要有 split/merge/keep 结论与理由，缺一项即拒。"""
    findings: list[dict[str, str]] = []
    if not isinstance(record, dict):
        return [_review_finding("E_DECISION_MISSING", "/atomicity",
                                "REQ-78：缺评审记录，无法判原子性")]
    segment = record.get("atomicity")
    if not isinstance(segment, dict):
        return [_review_finding("E_DECISION_MISSING", "/atomicity",
                                "REQ-78：评审记录缺 atomicity 段")]
    rows = segment.get("candidates")
    if not isinstance(rows, list):
        return [_review_finding("E_DECISION_MISSING", "/atomicity/candidates",
                                "REQ-78：atomicity.candidates 必须是数组")]
    by_req: dict[str, list[dict[str, Any]]] = {}
    for index, row in enumerate(rows):
        path = f"/atomicity/candidates/{index}"
        if not isinstance(row, dict) or not _text(row.get("req_id")):
            findings.append(_review_finding("E_FIELD_MISSING", f"{path}/req_id",
                                            "REQ-78：候选必须有 req_id"))
            continue
        req_id = _text(row["req_id"])
        by_req.setdefault(req_id, []).append(row)
        conclusion = row.get("conclusion")
        if conclusion not in ATOMICITY_CONCLUSIONS:
            findings.append(_review_finding(
                "E_DECISION_INCOMPLETE", f"{path}/conclusion",
                f"REQ-78：候选结论只能是 {' / '.join(ATOMICITY_CONCLUSIONS)}"))
        if not _text(row.get("reason")):
            findings.append(_review_finding(
                "E_DECISION_INCOMPLETE", f"{path}/reason",
                "REQ-78：候选必须写理由（即使结论是 keep）"))
        if conclusion in ("split", "merge"):
            for key in ("owner", "due"):
                if not _text(row.get(key)):
                    findings.append(_review_finding(
                        "E_DECISION_INCOMPLETE", f"{path}/{key}",
                        f"REQ-78：结论 {conclusion} 必须带 {key}（可复核的欠账）"))
    for candidate in candidates:
        req_id = _text(candidate.get("req_id"))
        if req_id and req_id not in by_req:
            findings.append(_review_finding(
                "E_DECISION_MISSING", f"/atomicity/candidates/{req_id}",
                f"REQ-78：机器候选 {req_id} 没有评审结论；只有候选不得注册"))
    return findings


def review_record_arch_fit(
    record: Any, req_ids: list[str] | tuple[str, ...]
) -> list[dict[str, str]]:
    """REQ-79：每条 REQ 都要有 rules[]（R1–R22）与结论；驳回必须有改动或欠账。"""
    findings: list[dict[str, str]] = []
    if not isinstance(record, dict):
        return [_review_finding("E_DECISION_MISSING", "/architecture",
                                "REQ-79：缺评审记录，无法判架构契合")]
    segment = record.get("architecture")
    if not isinstance(segment, dict):
        return [_review_finding("E_DECISION_MISSING", "/architecture",
                                "REQ-79：评审记录缺 architecture 段")]
    rows = segment.get("verdicts")
    if not isinstance(rows, list):
        return [_review_finding("E_DECISION_MISSING", "/architecture/verdicts",
                                "REQ-79：architecture.verdicts 必须是数组")]
    from .arch_review import ARCH_RULES

    by_req: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(rows):
        path = f"/architecture/verdicts/{index}"
        if not isinstance(row, dict) or not _text(row.get("req_id")):
            findings.append(_review_finding("E_FIELD_MISSING", f"{path}/req_id",
                                            "REQ-79：verdict 必须有 req_id"))
            continue
        req_id = _text(row["req_id"])
        by_req[req_id] = row
        rules = row.get("rules")
        if not isinstance(rules, list) or not rules:
            findings.append(_review_finding(
                "E_DECISION_INCOMPLETE", f"{path}/rules",
                "REQ-79：每条 REQ 必须给 rule 编号（本仓 R1–R22）"))
        else:
            for offset, rule in enumerate(rules):
                if rule not in ARCH_RULES:
                    findings.append(_review_finding(
                        "E_DECISION_INCOMPLETE", f"{path}/rules/{offset}",
                        f"REQ-79：rule {rule!r} 不在 R1–R22 里"))
        conclusion = row.get("conclusion")
        if conclusion not in ARCH_CONCLUSIONS:
            findings.append(_review_finding(
                "E_DECISION_INCOMPLETE", f"{path}/conclusion",
                f"REQ-79：结论只能是 {' / '.join(ARCH_CONCLUSIONS)}"))
        if conclusion == "rejected":
            debt = row.get("debt")
            has_debt = isinstance(debt, dict) and _text(debt.get("owner")) \
                and _text(debt.get("due"))
            if row.get("changed") is not True and not has_debt:
                findings.append(_review_finding(
                    "E_DECISION_MISSING", path,
                    f"REQ-79：{req_id} 的架构冲突被驳回后必须改（changed:true）"
                    "或立欠账（debt.owner/due）"))
    for req_id in sorted(set(req_ids)):
        if req_id not in by_req:
            findings.append(_review_finding(
                "E_DECISION_MISSING", f"/architecture/verdicts/{req_id}",
                f"REQ-79：{req_id} 没有架构契合结论"))
    return findings


def review_record_capabilities(
    record: Any, produced: Any
) -> list[dict[str, str]]:
    """REQ-80：每条中间能力都要有归宿，并与传入的图纸产物索引对账。"""
    findings: list[dict[str, str]] = []
    if not isinstance(record, dict):
        return [_review_finding("E_DECISION_MISSING", "/capabilities",
                                "REQ-80：缺评审记录，中间能力清单未入库")]
    rows = record.get("capabilities")
    if not isinstance(rows, list):
        return [_review_finding("E_DECISION_MISSING", "/capabilities",
                                "REQ-80：评审记录必须列出 capabilities[]")]
    available = {str(item) for item in produced}
    for index, row in enumerate(rows):
        path = f"/capabilities/{index}"
        if not isinstance(row, dict):
            findings.append(_review_finding("E_TYPE_MISMATCH", path,
                                            "REQ-80：能力条目必须是对象"))
            continue
        identity = _text(row.get("id")) or _text(row.get("name"))
        if not identity:
            findings.append(_review_finding("E_FIELD_MISSING", f"{path}/id",
                                            "REQ-80：能力必须写 id 或 name"))
            continue
        disposition = row.get("disposition")
        if disposition not in CAPABILITY_DISPOSITIONS:
            findings.append(_review_finding(
                "E_DECISION_INCOMPLETE", f"{path}/disposition",
                f"REQ-80：归宿只能是 {' / '.join(CAPABILITY_DISPOSITIONS)}"))
        elif disposition in ("new_req", "merge"):
            ref = row.get("ref")
            if not isinstance(ref, str) or not ref.startswith("REQ-"):
                findings.append(_review_finding(
                    "E_DECISION_INCOMPLETE", f"{path}/ref",
                    "REQ-80：new_req / merge 必须回指一条 REQ"))
        else:
            for key in ("owner", "reason"):
                if not _text(row.get(key)):
                    findings.append(_review_finding(
                        "E_DECISION_INCOMPLETE", f"{path}/{key}",
                        "REQ-80：登记为 infrastructure 必须写 owner 与理由"))
        if identity not in available:
            findings.append(_review_finding(
                "E_DELIVERABLE_NO_REQ", path,
                f"REQ-80：中间能力 {identity} 无人生产，也未出现在任何图的 "
                "produces[] 或 infrastructure 里"))
    return findings


def review_record_blind_extraction(
    record: Any,
    *,
    registered: bool = False,
    registration_at: str | None = None,
) -> list[dict[str, str]]:
    """REQ-81：委托 ``prd_consistency`` 判复核记录的存在、时点、独立声明与差异处置。"""
    from .prd_consistency import independent_extraction_issues

    return independent_extraction_issues(
        record, registered=registered, registration_at=registration_at
    )


def check(block: dict[str, Any], findings: list[dict[str, str]], root: str | Path = ".") -> None:
    """注册口统一签名 ``(block, findings, root)``：八问、字段、intent、谓词与能力棘轮。"""
    scope, decisions = scope_refs(block), decision_ids(block)
    for position, task in enumerate(_tasks(block)):
        _check_questions(task, position, findings, scope, decisions)
    _check_field_claims(block, findings, scope)
    _check_intents(block, findings)
    _check_prerequisites(block, findings, root)
    check_capabilities(block, findings, root)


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
