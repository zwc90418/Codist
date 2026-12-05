"""PRD 的语义与一致性检查：引用、可验证性、可移植命令、确认摘要。"""

from __future__ import annotations

import re
from typing import Any

from .canonical import canonical_bytes, prd_digest
from .codes import CODES
from .ledger_core import EVENT_TYPES
from .prd_parse import parse_document
from .prd_schema import add, check_cases_contract, is_int

VERIFY_FIELDS: dict[str, tuple[str, ...]] = {
    "command": ("cmd", "expect_exit"),
    "file": ("path", "contains"),
    "manual": ("steps",),
    "cases": ("cases",),
}

#: 每种 ``kind`` 允许出现的**可选**字段：``cases`` 的 ``setup`` 写在验收级，
#: 先于全部 case 执行一次（REQ-116）。``manual`` 的 ``why`` / ``judge`` / ``due``
#: 是 REQ-115 / AC-141 要求的“为什么判不了、谁判、何时判”，形状由
#: ``closure_model.case_and_manual_policy`` 判，这里只允许它们出现。
VERIFY_OPTIONAL: dict[str, tuple[str, ...]] = {
    "cases": ("setup",),
    "manual": ("why", "judge", "due"),
}


_GLOSSARY_HEADING = re.compile(r"^(?P<level>#{1,6})\s+(?P<title>.*?)\s*$")
_GLOSSARY_SEPARATOR = re.compile(r":?-{3,}:?")
_GLOSSARY_SOURCE = re.compile(r"[^\s/]+/[^\s#]+#\d{2}")
_TERM_TOKEN = re.compile(r"[A-Z][A-Z0-9_]{1,}")
_INLINE_CODE = re.compile(r"`([^`\n]+)`")


def _glossary_section(lines: list[str]) -> list[str] | None:
    """定位「术语表 / glossary」段落，止于下一条同级或更高级标题。"""
    for index, line in enumerate(lines):
        match = _GLOSSARY_HEADING.match(line)
        if match is None:
            continue
        if "术语表" not in match.group("title") and "glossary" not in match.group("title").lower():
            continue
        level = len(match.group("level"))
        for end in range(index + 1, len(lines)):
            following = _GLOSSARY_HEADING.match(lines[end])
            if following is not None and len(following.group("level")) <= level:
                return lines[index + 1 : end]
        return lines[index + 1 :]
    return None


def _split_row(line: str) -> list[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def _is_separator(line: str) -> bool:
    cells = _split_row(line)
    return bool(cells) and all(_GLOSSARY_SEPARATOR.fullmatch(cell.strip()) for cell in cells)


def _glossary_table(section: list[str]) -> tuple[list[str], list[list[str]]] | None:
    """段落里的第一张 Markdown 表格：表头行 + 分隔行 + 数据行。"""
    for index in range(len(section) - 1):
        if not section[index].lstrip().startswith("|"):
            continue
        if not _is_separator(section[index + 1]):
            continue
        header = _split_row(section[index])
        rows: list[list[str]] = []
        for line in section[index + 2 :]:
            if not line.lstrip().startswith("|"):
                break
            rows.append(_split_row(line))
        return header, rows
    return None


def _clean_cell(value: str) -> str:
    return value.strip().strip("`").strip()


def _column_index(header: list[str], chinese: str, english: str) -> int | None:
    for index, cell in enumerate(header):
        text = _clean_cell(cell)
        if chinese in text or text.lower() == english:
            return index
    return None


def _check_glossary_table(section: list[str], findings: list[dict[str, str]]) -> set[str] | None:
    table = _glossary_table(section)
    if table is None:
        add(findings, "E_TERM_UNDEFINED", "/glossary", "术语表段落里没有 Markdown 表格")
        return None
    header, rows = table
    term_index = _column_index(header, "术语", "term")
    definition_index = _column_index(header, "定义", "definition")
    source_index = _column_index(header, "来源", "source")
    missing = [
        label
        for label, index in (
            ("术语/term", term_index),
            ("定义/definition", definition_index),
            ("来源/source", source_index),
        )
        if index is None
    ]
    if missing:
        add(
            findings,
            "E_TERM_UNDEFINED",
            "/glossary",
            f"术语表缺列：{'、'.join(missing)}",
        )
        return None

    terms: set[str] = set()
    for offset, row in enumerate(rows, 2):
        cells = row + [""] * (len(header) - len(row))
        term = _clean_cell(cells[term_index])
        if not term:
            add(
                findings,
                "E_TERM_UNDEFINED",
                "/glossary",
                f"术语表第 {offset} 行的术语为空",
            )
            continue
        if term in terms:
            add(
                findings,
                "E_TERM_UNDEFINED",
                "/glossary",
                f"术语 {term} 在术语表里重复",
            )
        else:
            terms.add(term)
        source = _clean_cell(cells[source_index])
        if not _GLOSSARY_SOURCE.fullmatch(source):
            add(
                findings,
                "E_TERM_NO_SOURCE",
                "/glossary",
                f"术语 {term} 的来源必须形如 <项目>/<文件>#<两位数字>，实际是 {source!r}",
            )
    return terms


def _usage_texts(block: dict[str, Any]):
    requirements = block.get("requirements")
    if isinstance(requirements, list):
        for index, item in enumerate(requirements):
            if isinstance(item, dict) and isinstance(item.get("statement"), str):
                yield f"/requirements/{index}/statement", item["statement"]
    acceptance = block.get("acceptance")
    if isinstance(acceptance, list):
        for index, item in enumerate(acceptance):
            if isinstance(item, dict) and isinstance(item.get("criterion"), str):
                yield f"/acceptance/{index}/criterion", item["criterion"]


def _check_block_glossary(
    entries: list[Any], findings: list[dict[str, str]]
) -> set[str]:
    """机器块 glossary[]：重复 term、来源形状；结构本身由 ``prd_schema`` 判。"""
    terms: set[str] = set()
    for item in entries:
        if not isinstance(item, dict):
            continue
        term = item.get("term")
        if not isinstance(term, str) or not term.strip():
            continue
        term = term.strip()
        if term in terms:
            add(findings, "E_TERM_UNDEFINED", "/glossary", f"术语 {term} 在术语表里重复")
        else:
            terms.add(term)
        refs = item.get("source_refs")
        ok = (
            isinstance(refs, list)
            and bool(refs)
            and all(
                isinstance(ref, str)
                and bool(ref.strip())
                and _GLOSSARY_SOURCE.fullmatch(ref.strip())
                for ref in refs
            )
        )
        if not ok:
            add(
                findings,
                "E_TERM_NO_SOURCE",
                "/glossary",
                f"术语 {term} 的 source_refs 必须是非空的 <项目>/<文件>#<两位数字> 数组",
            )
    return terms


def _check_usage(
    block: dict[str, Any], terms: set[str], findings: list[dict[str, str]]
) -> None:
    """使用侧：需求/验收里反引号包住的全大写 token 必须在 glossary / 码表 / 事件闭集里。"""
    known = terms | set(CODES) | set(EVENT_TYPES)
    seen: set[tuple[str, str]] = set()
    for path, body in _usage_texts(block):
        for token in _INLINE_CODE.findall(body):
            if not _TERM_TOKEN.fullmatch(token):
                continue
            if token in known or (path, token) in seen:
                continue
            seen.add((path, token))
            add(
                findings,
                "E_TERM_UNDEFINED",
                path,
                f"术语 {token} 不在 PRD 术语表里（在术语表定义它，或改掉这个词）",
            )


def check_glossary(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    text: str | None = None,
) -> None:
    """术语表判定：优先机器块 ``glossary[]``，没有时回退正文表格。

    - 块里有 ``glossary``：按块判重复 term / source_refs 形状 / 使用侧；
    - 块里没有、正文有「术语表 / glossary」段落：保持旧正文判定（向后兼容）；
    - 两者都没有：跳过（rev11 因此仍绿；补表是 operator 的 rev12）。
    纯函数：不碰文件系统，也不依赖 cwd。
    """
    if "glossary" in block:
        entries = block.get("glossary")
        if not isinstance(entries, list):
            return  # 类型错由 prd_schema 报，这里不产生噪音
        terms = _check_block_glossary(entries, findings)
        _check_usage(block, terms, findings)
        return
    if text is None:
        return
    section = _glossary_section(text.splitlines())
    if section is None:
        return
    terms = _check_glossary_table(section, findings)
    if terms is None:
        return
    parsed, _ = parse_document(text)
    if parsed is None:
        return
    _check_usage(parsed, terms, findings)


def check_semantics(
    block: dict[str, Any], stage: str, findings: list[dict[str, str]]
) -> None:
    requirements = block["requirements"]
    acceptance = block["acceptance"]
    if not requirements:
        add(findings, "E_REQ_EMPTY", "/requirements", "requirements 为空")
    if not acceptance:
        add(findings, "E_FIELD_OUT_OF_RANGE", "/acceptance", "acceptance 至少 1 条")

    ac_ids = {
        item["ac_id"]
        for item in acceptance
        if isinstance(item, dict) and isinstance(item.get("ac_id"), str)
    }
    referenced: set[str] = set()
    _check_requirements(requirements, ac_ids, referenced, findings)
    _check_acceptance_refs(acceptance, referenced, findings)

    if stage != "full":
        return
    if not block["out_of_scope"]:
        add(findings, "E_OUT_OF_SCOPE_EMPTY", "/out_of_scope", "out_of_scope 为空")
    for i, item in enumerate(block.get("open_questions", [])):
        if isinstance(item, dict) and item.get("blocking") is True:
            add(
                findings,
                "E_OPEN_QUESTION_BLOCKING",
                f"/open_questions/{i}/blocking",
                f"未决问题 {item.get('q_id', i)} 仍标记为 blocking",
            )


def _check_requirements(
    requirements: list[Any],
    ac_ids: set[str],
    referenced: set[str],
    findings: list[dict[str, str]],
) -> None:
    for i, item in enumerate(requirements):
        path = f"/requirements/{i}"
        if not isinstance(item, dict):
            continue
        if item.get("origin") == "inferred" and not str(item.get("rationale", "")).strip():
            add(
                findings,
                "E_REQ_INFERRED_NO_RATIONALE",
                f"{path}/rationale",
                "origin=inferred 时必须写 rationale",
            )
        source_refs = item.get("source_refs")
        if isinstance(source_refs, list) and not source_refs:
            add(
                findings,
                "E_REQ_NO_SOURCE",
                f"{path}/source_refs",
                "该需求没有来源锚点：reqdiscuss 是 PRD 的唯一输入源",
            )
        refs = item.get("acceptance")
        if not isinstance(refs, list):
            continue
        if not refs:
            add(findings, "E_REQ_NO_AC", f"{path}/acceptance", "该需求没有验收条目")
        for j, ref in enumerate(refs):
            if not isinstance(ref, str):
                continue
            if ref not in ac_ids:
                add(
                    findings,
                    "E_AC_UNKNOWN_REF",
                    f"{path}/acceptance/{j}",
                    f"引用了不存在的验收 {ref}",
                )
            else:
                referenced.add(ref)


def _check_acceptance_refs(
    acceptance: list[Any],
    referenced: set[str],
    findings: list[dict[str, str]],
) -> None:
    for i, item in enumerate(acceptance):
        if not isinstance(item, dict):
            continue
        ac_id = item.get("ac_id")
        if isinstance(ac_id, str) and ac_id not in referenced:
            add(findings, "E_AC_ORPHAN", f"/acceptance/{i}", f"验收 {ac_id} 没有被任何需求引用")
        _check_verify(
            item.get("verify"),
            f"/acceptance/{i}/verify",
            findings,
            criterion=item.get("criterion"),
        )
        # AC-141：command/manual 边界与 verify 形状在同一遍遍历里判，避免“测试里调了、
        # 默认门禁没调”的第二套判据。
        check_cases_contract(item, f"/acceptance/{i}/verify", findings)


def _check_verify(
    verify: Any,
    path: str,
    findings: list[dict[str, str]],
    criterion: Any = None,
) -> None:
    """校验 verify 形状；``cases`` 的 criterion 绑定也在这里做。

    ``criterion`` 由 :func:`_check_acceptance_refs` 从同一个 AC 传进来，而不是在校验完
    verify 后另起一次遍历：case id 的“有效集合”只在这一处解析，形状检查与
    ``E_AC_CASE_UNBOUND`` 不会出现“哪些 id 算数”的两套口径。
    """
    if not isinstance(verify, dict):
        return
    kind = verify.get("kind")
    if kind not in VERIFY_FIELDS:
        add(
            findings,
            "E_AC_UNVERIFIABLE",
            f"{path}/kind",
            "kind 必须是 command / file / manual / cases",
        )
        return
    required = VERIFY_FIELDS[kind]
    optional = VERIFY_OPTIONAL.get(kind, ())
    complete = True
    for key in required:
        if key not in verify:
            add(findings, "E_AC_UNVERIFIABLE", f"{path}/{key}", f"{kind} 验收缺 {key}")
            complete = False
    for key in verify:
        if key != "kind" and key not in required and key not in optional:
            add(findings, "E_FIELD_UNKNOWN", f"{path}/{key}", f"{kind} 验收不接受字段 {key}")
    if not complete:
        return

    if kind == "command":
        _check_command(verify, path, findings)
    elif kind == "file":
        for key in ("path", "contains"):
            value = verify.get(key)
            if not isinstance(value, str) or not value.strip():
                add(findings, "E_AC_UNVERIFIABLE", f"{path}/{key}", f"{key} 必须是非空字符串")
    elif kind == "manual":
        steps = verify.get("steps")
        if not isinstance(steps, list) or not steps:
            add(findings, "E_AC_UNVERIFIABLE", f"{path}/steps", "steps 必须是至少 1 条的数组")
        elif any(not isinstance(step, str) or not step.strip() for step in steps):
            add(
                findings,
                "E_AC_UNVERIFIABLE",
                f"{path}/steps",
                "steps 每一条都必须是非空字符串",
            )
    else:
        _check_cases(verify, path, findings, criterion)


#: case id 只允许 ``c1`` / ``c2`` 这种稳定形状（不许 ``c0``、``c01``、``x1``）。
_CASE_ID = re.compile(r"c[1-9][0-9]*")
#: case 对象的字段闭集：``id`` / ``cmd`` / ``expect_exit`` 三个必填且只有这三个；
#: ``setup`` 只写在验收级（``verify.setup``），留在 case 里按 ``E_AC_UNVERIFIABLE`` 点名。
_CASE_KEYS = frozenset({"id", "cmd", "expect_exit"})
_NOT_PORTABLE = "命令必须以 {python} 开头，且不含绝对路径、盘符或 ~"


def _check_cases(
    verify: dict[str, Any],
    path: str,
    findings: list[dict[str, str]],
    criterion: Any = None,
) -> None:
    """``cases`` 验收：每条 case 各自有 id / cmd / expect_exit，criterion 必须逐条点名。

    - ``cases`` 必须是非空数组，每项是字段闭集为 ``{id, cmd, expect_exit}`` 的对象；
      ``setup`` 只能写在验收级（``verify.setup``），写在 case 里被点名拒绝；
    - ``id`` 形如 ``c1`` 且本 AC 内唯一；``cmd`` 与 ``setup[*]`` 都必须是
      ``is_portable_command()`` 认可的机器无关命令；
    - ``criterion`` 必须按整词逐个出现每个合法 case id，缺一个报一条
      ``E_AC_CASE_UNBOUND``；整词边界让 ``c1`` 不会误匹配 ``c10``。
    """
    cases_path = f"{path}/cases"
    cases = verify.get("cases")
    if not isinstance(cases, list) or not cases:
        add(findings, "E_AC_UNVERIFIABLE", cases_path, "cases 必须是至少 1 条的数组")
        return

    seen: set[str] = set()
    valid_ids: list[str] = []
    for index, item in enumerate(cases):
        item_path = f"{cases_path}/{index}"
        if not isinstance(item, dict):
            add(findings, "E_AC_UNVERIFIABLE", item_path, "case 必须是对象")
            continue
        for key in item:
            if key not in _CASE_KEYS:
                add(
                    findings,
                    "E_AC_UNVERIFIABLE",
                    f"{item_path}/{key}",
                    f"cases 验收不接受字段 {key}",
                )
        for key in ("id", "cmd", "expect_exit"):
            if key not in item:
                add(findings, "E_AC_UNVERIFIABLE", f"{item_path}/{key}", f"case 缺 {key}")

        if "id" in item:
            case_id = item["id"]
            if not isinstance(case_id, str) or not case_id.strip():
                add(findings, "E_AC_UNVERIFIABLE", f"{item_path}/id", "id 必须是非空字符串")
            elif not _CASE_ID.fullmatch(case_id):
                add(
                    findings,
                    "E_AC_UNVERIFIABLE",
                    f"{item_path}/id",
                    "id 必须是 c1 / c2 形式",
                )
            elif case_id in seen:
                add(
                    findings,
                    "E_AC_UNVERIFIABLE",
                    f"{item_path}/id",
                    f"case id 重复：{case_id}",
                )
            else:
                seen.add(case_id)
                valid_ids.append(case_id)

        if "cmd" in item:
            cmd = item["cmd"]
            if not isinstance(cmd, str) or not cmd.strip():
                add(findings, "E_AC_UNVERIFIABLE", f"{item_path}/cmd", "cmd 必须是非空字符串")
            elif not is_portable_command(cmd):
                add(findings, "E_CMD_NOT_PORTABLE", f"{item_path}/cmd", _NOT_PORTABLE)

        if "expect_exit" in item and not is_int(item["expect_exit"]):
            add(
                findings,
                "E_AC_UNVERIFIABLE",
                f"{item_path}/expect_exit",
                "expect_exit 必须是整数",
            )

        if "setup" in item:
            add(
                findings,
                "E_AC_UNVERIFIABLE",
                f"{item_path}/setup",
                "setup 写在验收级（verify.setup），不写在 case 里",
            )

    setup = verify.get("setup")
    if "setup" in verify:
        # 显式 ``setup: null`` 不是“0 条命令”：0 条是 ``[]``。null 判不了类型，
        # 按 fail-closed 拒绝（audit reviewer5 的 setup_null_observation）。
        _check_case_setup(setup, f"{path}/setup", findings)

    _check_case_binding(criterion, valid_ids, path, findings)


def _check_case_setup(
    setup: Any, path: str, findings: list[dict[str, str]]
) -> None:
    """``setup`` 是可选的 0 条以上可移植命令；不接受对象或别的嵌套结构。"""
    if not isinstance(setup, list):
        add(findings, "E_AC_UNVERIFIABLE", path, "setup 必须是数组")
        return
    for index, step in enumerate(setup):
        step_path = f"{path}/{index}"
        if not isinstance(step, str) or not step.strip():
            add(
                findings,
                "E_AC_UNVERIFIABLE",
                step_path,
                "setup 每一条都必须是非空字符串",
            )
        elif not is_portable_command(step):
            add(findings, "E_CMD_NOT_PORTABLE", step_path, _NOT_PORTABLE)


def _check_case_binding(
    criterion: Any,
    case_ids: list[str],
    path: str,
    findings: list[dict[str, str]],
) -> None:
    """criterion 逐字点名每个 case id；整词匹配，``c1`` 不匹配 ``c10``。

    ``criterion`` 不是字符串时留给 ``prd_schema`` 报类型/缺失，这里不重复报，
    避免同一处错误在结构检查与语义检查各报一次。
    """
    if not isinstance(criterion, str):
        return
    criterion_path = (
        f"{path[:-len('/verify')]}/criterion" if path.endswith("/verify") else path
    )
    for case_id in case_ids:
        pattern = re.compile(
            rf"(?<![A-Za-z0-9_]){re.escape(case_id)}(?![A-Za-z0-9_])"
        )
        if pattern.search(criterion) is None:
            add(
                findings,
                "E_AC_CASE_UNBOUND",
                criterion_path,
                f"criterion 没有点名 case id {case_id}；每条 case 都必须在 criterion 里逐个出现",
            )


def _check_command(
    verify: dict[str, Any], path: str, findings: list[dict[str, str]]
) -> None:
    cmd = verify.get("cmd")
    if not isinstance(cmd, str) or not cmd.strip():
        add(findings, "E_AC_UNVERIFIABLE", f"{path}/cmd", "cmd 必须是非空字符串")
    elif not is_portable_command(cmd):
        add(
            findings,
            "E_CMD_NOT_PORTABLE",
            f"{path}/cmd",
            "命令必须以 {python} 开头，且不含绝对路径、盘符或 ~",
        )
    if not is_int(verify.get("expect_exit")):
        add(findings, "E_AC_UNVERIFIABLE", f"{path}/expect_exit", "expect_exit 必须是整数")


def is_portable_command(cmd: str) -> bool:
    """命令必须机器无关：以 ``{python}`` 开头，不含盘符、绝对路径或 ``~``。"""
    tokens = cmd.split()
    if not tokens or tokens[0] != "{python}":
        return False
    if "~" in cmd:
        return False
    for token in tokens:
        if token.startswith("/") or token.startswith("\\"):
            return False
        if re.match(r"[A-Za-z]:[\\/]", token):
            return False
    return True


def check_consistency(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    confirmation = block.get("confirmation")
    if not isinstance(confirmation, dict):
        add(
            findings,
            "E_CONFIRMATION_MISSING",
            "/confirmation",
            "正式校验必须带操作员确认",
        )
        return
    if confirmation.get("by") not in ("agent", "operator"):
        add(
            findings,
            "E_FIELD_OUT_OF_RANGE",
            "/confirmation/by",
            "PRD 只能由 operator 本人签（须带 authorization 授权来源），"
            "或 agent 经显式授权代签（--by agent --authorized-by operator@…）；"
            "supervisor 之类非本人身份不得签 PRD",
        )
    digest = confirmation.get("digest")
    if not isinstance(digest, str):
        return
    actual = prd_digest(block["requirements"], block["acceptance"])
    projection = confirmation.get("projection")
    if isinstance(projection, dict):
        confirmed_reqs = projection.get("requirements")
        confirmed_acs = projection.get("acceptance")
        if isinstance(confirmed_reqs, list) and isinstance(confirmed_acs, list):
            if prd_digest(confirmed_reqs, confirmed_acs) != digest:
                add(
                    findings,
                    "E_CONFIRMATION_STALE",
                    "/confirmation/projection",
                    "confirmation.projection 与 digest 不符：确认时的投影被改过",
                )
            elif digest != actual:
                detail = _projection_diff(block, confirmed_reqs, confirmed_acs)
                add(
                    findings,
                    "E_CONFIRMATION_STALE",
                    "/confirmation/digest",
                    f"需求或验收在确认后被修改（{detail}）；看差异后重新确认",
                )
            return
    if digest != actual:
        add(
            findings,
            "E_CONFIRMATION_STALE",
            "/confirmation/digest",
            "需求或验收在确认后被修改：重算摘要与 confirmation.digest 不符",
        )


def _projection_diff(
    block: dict[str, Any], confirmed_reqs: list[Any], confirmed_acs: list[Any]
) -> str:
    parts = _diff_group("req", block["requirements"], confirmed_reqs, "req_id")
    parts += _diff_group("ac", block["acceptance"], confirmed_acs, "ac_id")
    return "；".join(parts) if parts else "差异无法定位"


def _diff_group(
    label: str, current: list[Any], confirmed: list[Any], key: str
) -> list[str]:
    current_by = {
        item[key]: item
        for item in current
        if isinstance(item, dict) and isinstance(item.get(key), str)
    }
    confirmed_by = {
        item[key]: item
        for item in confirmed
        if isinstance(item, dict) and isinstance(item.get(key), str)
    }
    added = sorted(set(current_by) - set(confirmed_by))
    removed = sorted(set(confirmed_by) - set(current_by))
    modified = sorted(
        ident
        for ident in set(current_by) & set(confirmed_by)
        if canonical_bytes(current_by[ident]) != canonical_bytes(confirmed_by[ident])
    )
    pieces: list[str] = []
    if added:
        pieces.append(f"新增 {_brief(added)}")
    if removed:
        pieces.append(f"删除 {_brief(removed)}")
    if modified:
        pieces.append(f"修改 {_brief(modified)}")
    return [f"{label} " + "、".join(pieces)] if pieces else []


def _brief(items: list[str]) -> str:
    shown = "、".join(items[:6])
    return shown if len(items) <= 6 else f"{shown} 等 {len(items)} 条"
