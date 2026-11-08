"""需求侧一致性：闭集引用必须存在、验收必须可解析（两条都是 warning）。"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

from .codes import CODES, finding
from .ledger_core import EVENT_TYPES
from .prd_duplicates import extraction_diff

NAME_RE = re.compile(r"`([a-z][a-z0-9_]*\.[a-z][a-z0-9_]*)`")
PRED_RE = re.compile(r"`([a-z][a-z0-9_]*)\(([^`]*)\)`")
CODE_RE = re.compile(r"`(E_[A-Z_]+)`")
MODULE_RE = re.compile(r"-m\s+codist\.([a-z_][a-z0-9_.]*)")
UNITTEST_RE = re.compile(r"-m\s+unittest\b([^&|;\n]*)")
SIZE_RE = re.compile(r"(\d+)\s*类")

PREDICATES = frozenset(
    {"prd_registered", "task_accepted", "milestone_confirmed", "package_installed"}
)
LEDGER_CODES = frozenset(
    {"E_LEDGER_MISSING", "E_SEGMENT_TAMPERED", "E_HEAD_MISMATCH", "E_USAGE", "E_CAPABILITY"}
)
WHITELIST = {"codist.ledger", "codist.prd", "codist.plan", "codist.drawing", "codist.milestones"}


def check_requirement_refs(body: Any, root: str | Path, findings: list[dict[str, str]]) -> None:
    if not isinstance(body, dict):
        return
    _check_names(body, findings)
    _check_acceptance(body, Path(root), findings)


def unreachable_acs(
    body: Any,
    root: str | Path,
    *,
    declared: Iterable[str] | None = None,
) -> list[dict[str, str]]:
    """AC 的可执行命令解析不到目标的条目（REQ-53 / REQ-64 / REQ-112）。

    既扫单条 ``verify.cmd``，也扫 ``verify.cases[*].cmd`` 与验收级的
    ``verify.setup[*]``（setup 先于全部 case 执行一次，见 REQ-116）；每条命令复用
    :func:`_scan_command`，返回的 ``path`` 指到具体的 case 字段
    （如 ``/acceptance/3/verify/cases/2/cmd``、``/acceptance/3/verify/setup/0``）。
    ``[{ac_id, path, message}]``：注册侧把它当 warning（需求先于实现是常态），
    出图校验与收口把它当 block，并必须点名是哪条 AC。

    ``declared`` 是**读取层给出的已声明路径**（图纸 ``modules[].path_prefix``、
    ``deliverables[].name``、``declarations.created[].path``）。传了它，判定就从
    “文件在磁盘上存在”扩成“存在**或**被本图声明”：REQ-112 要求按声明判可解析性，
    冷启动项目（还没有 ``src/``）正是靠声明过门，而不是靠目录不存在整段跳过。
    不传时只看磁盘（注册口没有图纸可读，语义不变）。
    """
    if not isinstance(body, dict):
        return []
    items: list[dict[str, str]] = []
    base = Path(root)
    declared_paths = _declared_paths(declared)
    for index, ac in enumerate(body.get("acceptance") or []):
        verify = ac.get("verify") if isinstance(ac, dict) else None
        if not isinstance(verify, dict):
            continue
        ac_id = ac.get("ac_id") if isinstance(ac.get("ac_id"), str) else f"#{index + 1}"
        command = verify.get("cmd")
        if isinstance(command, str):
            items.extend(_scan_command(
                command, ac_id, f"/acceptance/{index}/verify/cmd", base, declared_paths))
        cases = verify.get("cases")
        if not isinstance(cases, list):
            cases = []
        for case_index, case in enumerate(cases):
            if not isinstance(case, dict):
                continue
            case_cmd = case.get("cmd")
            if isinstance(case_cmd, str):
                items.extend(_scan_command(
                    case_cmd,
                    ac_id,
                    f"/acceptance/{index}/verify/cases/{case_index}/cmd",
                    base,
                    declared_paths,
                ))
        setup = verify.get("setup")
        if isinstance(setup, list):
            for step_index, step in enumerate(setup):
                if isinstance(step, str):
                    items.extend(_scan_command(
                        step,
                        ac_id,
                        f"/acceptance/{index}/verify/setup/{step_index}",
                        base,
                        declared_paths,
                    ))
    return items


def _declared_paths(declared: Iterable[str] | None) -> tuple[str, ...]:
    """读取层给的声明路径 → 规范化成仓库相对 POSIX（去重、保持声明序）。"""
    result: list[str] = []
    for entry in declared or ():
        if not isinstance(entry, str):
            continue
        text = entry.strip().replace("\\", "/").strip("/")
        if text and text not in result:
            result.append(text)
    return tuple(result)


def _covered_by_declared(path: str, declared: tuple[str, ...]) -> bool:
    """``path`` 是否落在某条声明路径上（文件本身、文件所在目录、或目录前缀）。

    ``path_prefix`` 既可以是单文件（``src/codist/plan.py``），也可以是包目录
    （``src/codist/demo`` → 覆盖 ``src/codist/demo.py`` 与 ``src/codist/demo/**``）；
    与 ``drawing_selfproof._module_name_of`` 的口径一致，不另立一套。
    """
    probe = path.strip("/")
    if not probe:
        return False
    for entry in declared:
        base = entry.rstrip("/")
        if probe == base or probe.startswith(base + "/"):
            return True
        if not base.endswith(".py") and probe == base + ".py":
            return True
    return False


def _scan_command(
    command: str, ac_id: str, path: str, root: Path, declared: tuple[str, ...] = ()
) -> list[dict[str, str]]:
    """扫一条命令：``-m codist.<module>`` 与 ``-m unittest`` 目标都必须解析得到。

    单条 command 与 cases 的 ``cmd`` / ``setup`` 共用这一处逻辑，避免两条路径的
    可解析性判定悄悄分叉。REQ-112 的 fail-closed 口径是“存在**或**声明到”：
    目录不存在不再是放行理由，声明足以判定时也不强求磁盘上已有文件。
    """
    items: list[dict[str, str]] = []
    for module in MODULE_RE.findall(command):
        relative = f"src/codist/{module.replace('.', '/')}.py"
        if (root / relative).exists() or _covered_by_declared(relative, declared):
            continue
        hint = "，本图也没有声明该模块" if declared else ""
        items.append({
            "ac_id": ac_id,
            "path": path,
            "message": f"{ac_id} 的 `-m codist.{module}` 解析不到 "
                       f"src/codist/{module}.py{hint}",
        })
    for test in _unittest_targets(command):
        if not test.startswith("tests.") or _test_target_resolved(root, test, declared):
            continue
        hint = "，本图也没有声明它" if declared else ""
        items.append({
            "ac_id": ac_id,
            "path": path,
            "message": f"{ac_id} 的 unittest 目标 {test} 解析不到对应的测试模块或文件{hint}",
        })
    return items


def _texts(body: dict[str, Any]):
    for index, req in enumerate(body.get("requirements") or []):
        if isinstance(req, dict) and isinstance(req.get("statement"), str):
            yield f"/requirements/{index}/statement", req["statement"]
    for index, ac in enumerate(body.get("acceptance") or []):
        if isinstance(ac, dict) and isinstance(ac.get("criterion"), str):
            yield f"/acceptance/{index}/criterion", ac["criterion"]


def _check_names(body: dict[str, Any], findings: list[dict[str, str]]) -> None:
    events = set(EVENT_TYPES)
    seen: set[tuple[str, str]] = set()
    for path, text in _texts(body):
        for name in NAME_RE.findall(text):
            if name in events or name in WHITELIST or (path, name) in seen:
                continue
            seen.add((path, name))
            findings.append(
                finding(
                    "E_REQ_REF_UNKNOWN",
                    path,
                    f"{name} 不在事件闭集里（改成正名，或先在 EVENT_TYPES 里登记）",
                )
            )
        for name, _ in PRED_RE.findall(text):
            if name in PREDICATES or (path, name) in seen:
                continue
            seen.add((path, name))
            findings.append(
                finding(
                    "E_REQ_REF_UNKNOWN",
                    path,
                    f"谓词 {name}(...) 不在 prerequisite 闭集里（{', '.join(sorted(PREDICATES))}）",
                )
            )
        for code in CODE_RE.findall(text):
            if code in CODES or code in LEDGER_CODES or (path, code) in seen:
                continue
            seen.add((path, code))
            findings.append(
                finding(
                    "E_REQ_REF_UNKNOWN",
                    path,
                    f"错误码 {code} 既不在 PRD 码表也不在账本码表里",
                )
            )
    total = len(EVENT_TYPES)
    for index, req in enumerate(body.get("requirements") or []):
        statement = req.get("statement") if isinstance(req, dict) else None
        if not isinstance(statement, str) or "事件" not in statement:
            continue
        for number in SIZE_RE.findall(statement):
            if int(number) != total:
                findings.append(
                    finding(
                        "E_REQ_REF_UNKNOWN",
                        f"/requirements/{index}/statement",
                        f"PRD 说 {number} 类事件，代码闭集是 {total} 类",
                    )
                )


UNITTEST_FLAGS = frozenset(
    {"-v", "--verbose", "-q", "--quiet", "-f", "--failfast", "-c", "--catch", "-b", "--buffer", "--locals"}
)
UNITTEST_VALUE_OPTS = frozenset(
    {"-k", "--durations", "-s", "--start-directory", "-t", "--top-level-directory", "-p", "--pattern"}
)


def _unittest_targets(command: str) -> list[str]:
    """`-m unittest` 后面到命令分隔符之间的**全部**目标。

    旧实现只取第一个无空白 token，`tests.test_a tests.test_b` 里的第二个永远不会被检查；
    第二个版本遇到任何 `-` 开头的 token 就 break，于是 `-m unittest -v tests.test_x` 一个目标
    都解析不出来。现在按 unittest 自己的参数语义走：布尔选项跳过，带值选项连它的参数一起跳过，
    `discover` 是子命令不是目标。
    """
    targets: list[str] = []
    for match in UNITTEST_RE.finditer(command):
        tokens = [token.strip("`\"'") for token in match.group(1).split()]
        position = 0
        while position < len(tokens):
            word = tokens[position]
            position += 1
            if not word or word == "--":
                continue
            if word == "discover":
                break
            if word in UNITTEST_VALUE_OPTS:
                position += 1
                continue
            if word in UNITTEST_FLAGS:
                continue
            if word.startswith("-"):
                continue
            targets.append(word)
    return targets


def _test_module_exists(root: Path, target: str) -> bool:
    """unittest 目标形如 `tests.test_x[.Case[.test_y]]`：某个前缀能落到文件或包即为存在。

    只在**完整目标**上接受包目录：否则 `tests/__init__.py` 会让任何 `tests.*` 都被判成
    存在，缺失的测试文件就永远报不出来（那正是这条检查要抓的东西）。
    """
    parts = [part for part in target.split(".") if part]
    for end in range(len(parts), 1, -1):
        stem = root.joinpath(*parts[:end])
        if stem.with_suffix(".py").is_file():
            return True
        if end == len(parts) and (stem / "__init__.py").is_file():
            return True
    return False


def _test_target_resolved(root: Path, target: str, declared: tuple[str, ...]) -> bool:
    """unittest 目标是否可解析：磁盘上存在，**或**被本图声明的测试路径覆盖。

    REQ-112 的“声明足以判定”同样适用于测试目标：冷启动项目还没有 ``tests/``，
    但图纸的 ``deliverables[].name`` / ``declarations.created[].path`` 已经写清它
    要交付哪个测试文件，那时按声明放行；两者都没有才是“判不了”。
    """
    if _test_module_exists(root, target):
        return True
    if not declared:
        return False
    parts = [part for part in target.split(".") if part]
    for end in range(len(parts), 1, -1):
        stem = "/".join(parts[:end])
        if _covered_by_declared(stem + ".py", declared):
            return True
        if end == len(parts) and _covered_by_declared(stem, declared):
            return True  # 目标是包本身（声明到目录即可）
    return False


def _check_acceptance(body: dict[str, Any], root: Path, findings: list[dict[str, str]]) -> None:
    """注册侧只报 warning；出图与收口用 :func:`unreachable_acs` 升成 block（REQ-64）。"""
    for item in unreachable_acs(body, root):
        findings.append(finding("E_AC_UNREACHABLE", item["path"], item["message"]))


#: REQ-81 的差异类型闭集。
EXTRACTION_KINDS = ("missed", "extra", "misread")
#: REQ-81 的差异处置闭集；注册门与 ``evaluate`` 的 ``review.pending[]`` 共用。
#: ``pending`` / ``todo`` / ``open`` / 空串都在闭集之外，一律按未处置拒绝。
EXTRACTION_DISPOSITIONS: tuple[str, ...] = (
    "fixed", "merged", "added", "out_of_scope", "kept",
)
#: 差异条目里不允许出现的时间字段（判据要求无时间戳，差异按锚点排序）。
TIME_KEYS = ("at", "timestamp", "time", "created_at")


def parse_iso_time(value: Any) -> datetime | None:
    """把 ISO-8601 时间解析成带时区的 ``datetime``；解析不了返回 ``None``。

    只接受带时区（``Z`` 或 ``±HH:MM``）的时间：没有时区的字符串无法与注册时刻
    比较，按“不可解析”处理，判据是 fail-closed 的。
    """
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def independent_extraction_issues(
    record: Any,
    *,
    registered: bool = False,
    registration_at: str | None = None,
) -> list[dict[str, str]]:
    """REQ-81 的机器形状门：记录存在、早于注册、独立声明、差异逐条处置、按锚点排序。

    ``registered`` / ``registration_at`` 由调用方从 ``prd/REGISTRY.json``（或账本）
    注入；两者都解析成带时区的 ``datetime`` 后比较，复核 ``at`` 不早于注册即拒。
    差异处置取闭集 :data:`EXTRACTION_DISPOSITIONS`；``pending`` / ``todo`` /
    ``open`` / 空串都不在闭集内。记录带 ``extractions{first,second}`` 时用
    :func:`prd_duplicates.extraction_diff` 复算，``diff`` 必须与复算结果逐条相等。

    只校验记录形状与时间关系，判断「漏抽/多抽/误读」的语义归评审。返回
    ``{code,path,message}``（复用图纸既有码，不新增 ``E_REVIEW_*``），空列表即放行。
    """
    def stamp(code: str, path: str, message: str) -> dict[str, str]:
        return {"code": code, "path": path, "message": message}

    findings: list[dict[str, str]] = []
    if not isinstance(record, dict):
        return [stamp("E_DECISION_MISSING", "/blind_extraction",
                      "REQ-81：缺独立抽取复核记录；缺失不得注册")]
    reviewer = record.get("reviewer")
    if not isinstance(reviewer, dict):
        findings.append(stamp("E_DECISION_MISSING", "/reviewer",
                              "REQ-81：缺 reviewer 段，无法声明复核者未读 PRD 与首次结果"))
    else:
        for key in ("read_prd", "read_first_extraction"):
            if reviewer.get(key) is not False:
                findings.append(stamp(
                    "E_DECISION_MISSING", f"/reviewer/{key}",
                    "REQ-81：reviewer 必须显式声明未读 PRD 与首次抽取结果（false）"))
    segment = record.get("blind_extraction")
    if not isinstance(segment, dict):
        findings.append(stamp("E_DECISION_MISSING", "/blind_extraction",
                              "REQ-81：缺 blind_extraction 段"))
        return findings
    at = segment.get("at")
    at_time = parse_iso_time(at)
    if not isinstance(at, str) or not at.strip():
        findings.append(stamp("E_DECISION_MISSING", "/blind_extraction/at",
                              "REQ-81：复核记录必须有 at（复核时点）"))
    elif at_time is None:
        findings.append(stamp(
            "E_DECISION_MISSING", "/blind_extraction/at",
            "REQ-81：复核时点 at 必须是带时区的 ISO-8601 时间",
        ))
    elif registered:
        if not isinstance(registration_at, str) or not registration_at.strip():
            findings.append(stamp(
                "E_DECISION_MISSING", "/blind_extraction/at",
                "REQ-81：该 PRD 版本已注册，但注册时刻读不到，无法判定复核是否早于注册",
            ))
        else:
            registered_time = parse_iso_time(registration_at)
            if registered_time is None:
                findings.append(stamp(
                    "E_DECISION_MISSING", "/blind_extraction/at",
                    "REQ-81：注册时刻 registration_at 不是可解析的带时区时间",
                ))
            elif at_time >= registered_time:
                findings.append(stamp(
                    "E_DECISION_MISSING", "/blind_extraction/at",
                    "REQ-81：复核必须早于该 PRD 版本注册（复核 at 不早于 registration_at）",
                ))
    if segment.get("independence_declared") is not True:
        findings.append(stamp(
            "E_DECISION_MISSING", "/blind_extraction/independence_declared",
            "REQ-81：blind_extraction 必须声明 independence_declared:true"))
    diff = segment.get("diff")
    if not isinstance(diff, list):
        findings.append(stamp("E_DECISION_MISSING", "/blind_extraction/diff",
                              "REQ-81：缺 diff 差异清单"))
        return findings
    anchors: list[str] = []
    declared: list[tuple[str, str]] = []
    for index, item in enumerate(diff):
        path = f"/blind_extraction/diff/{index}"
        if not isinstance(item, dict):
            findings.append(stamp("E_TYPE_MISMATCH", path, "差异条目必须是对象"))
            continue
        anchor = item.get("anchor")
        if not isinstance(anchor, str) or not anchor.strip():
            findings.append(stamp("E_FIELD_MISSING", f"{path}/anchor",
                                  "REQ-81：差异条目必须按锚点定位"))
        else:
            anchors.append(anchor)
        kind = item.get("kind")
        if kind not in EXTRACTION_KINDS:
            findings.append(stamp(
                "E_FIELD_OUT_OF_RANGE", f"{path}/kind",
                f"REQ-81：差异类型只能是 {' / '.join(EXTRACTION_KINDS)}"))
        disposition = item.get("disposition")
        if not isinstance(disposition, str) or not disposition.strip():
            findings.append(stamp(
                "E_DECISION_MISSING", f"{path}/disposition",
                f"REQ-81：每条差异都要给处置，处置只能是 "
                f"{' / '.join(EXTRACTION_DISPOSITIONS)}"))
        elif disposition not in EXTRACTION_DISPOSITIONS:
            findings.append(stamp(
                "E_DECISION_INCOMPLETE", f"{path}/disposition",
                f"REQ-81：处置 {disposition!r} 不在闭集里；只能是 "
                f"{' / '.join(EXTRACTION_DISPOSITIONS)}。pending/todo/open/空串"
                "都算未处置，不得注册"))
        if isinstance(anchor, str) and anchor.strip() and kind in EXTRACTION_KINDS:
            declared.append((anchor, kind))
        for key in TIME_KEYS:
            if key in item:
                findings.append(stamp("E_FIELD_UNKNOWN", f"{path}/{key}",
                                      "REQ-81：差异清单不得带时间戳，按锚点排序即可复现"))
    if anchors != sorted(anchors):
        findings.append(stamp("E_DECISION_INCOMPLETE", "/blind_extraction/diff",
                              "REQ-81：差异清单必须按锚点升序，才能双跑比对"))
    extractions = segment.get("extractions")
    if extractions is not None:
        if not isinstance(extractions, dict):
            findings.append(stamp("E_TYPE_MISMATCH", "/blind_extraction/extractions",
                                  "REQ-81：extractions 必须是 {first, second} 对象"))
        else:
            first, second = extractions.get("first"), extractions.get("second")
            if not isinstance(first, (dict, list)) or not isinstance(second, (dict, list)):
                findings.append(stamp(
                    "E_DECISION_MISSING", "/blind_extraction/extractions",
                    "REQ-81：extractions 必须同时给 first 与 second 两次抽取结果"))
            else:
                computed = sorted(
                    (item["anchor"], item["kind"])
                    for item in extraction_diff(first, second)["items"]
                )
                if sorted(declared) != computed:
                    findings.append(stamp(
                        "E_DECISION_INCOMPLETE", "/blind_extraction/diff",
                        "REQ-81：diff 必须等于两次抽取的复算结果（漏抽/多抽/误读），"
                        "才能证明同一输入双跑可复现"))
    return findings
