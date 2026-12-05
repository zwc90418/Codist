"""PRD 机器块的常量、类型判断、结构与标识检查。

结构错在这里一次报全；调用方看到非空 findings 就短路，避免后续语义检查
在残缺数据上产生噪音（``docs/PRD.draft.md`` §5.3）。
"""

from __future__ import annotations

import re
from typing import Any, Sequence

from .canonical import prd_digest
from .closure_model import case_and_manual_policy
from .codes import finding

SCHEMA = "codist/prd@2"

BASE_REQUIRED = (
    "schema",
    "prd_id",
    "revision",
    "title",
    "goal",
    "requirements",
    "acceptance",
)
FULL_REQUIRED = BASE_REQUIRED + ("out_of_scope", "undecided")
TOP_KEYS = frozenset(FULL_REQUIRED) | {
    "constraints",
    "open_questions",
    "sources",
    "confirmation",
    "glossary",
}
REQ_REQUIRED = ("req_id", "statement", "origin", "source_refs", "acceptance")
REQ_KEYS = frozenset(REQ_REQUIRED) | {"rationale"}
AC_REQUIRED = ("ac_id", "criterion", "verify")
AC_KEYS = frozenset(AC_REQUIRED)
GLOSSARY_REQUIRED = (
    "term",
    "definition",
    "writer",
    "when",
    "fields",
    "empty_state",
    "source_refs",
)
GLOSSARY_KEYS = frozenset(GLOSSARY_REQUIRED)

ORIGINS = frozenset({"user", "inferred"})
SOURCE_KINDS = frozenset({"prompt", "conversation", "issue"})

PRD_ID_PATTERN = r"PRD-\d{4}"
# REV-15：需求/验收编号允许 2–3 位数字（REQ-76…REQ-89、AC-95…AC-108）。
# 现有 2 位编号仍全部匹配；4 位及以上的未知形状继续拒绝。
REQ_ID_PATTERN = r"REQ-\d{2,3}"
AC_ID_PATTERN = r"AC-\d{2,3}"
Q_ID_PATTERN = r"Q-\d{2}"
U_ID_PATTERN = r"U-\d{2}"
MAX_LEN = {"title": 80, "goal": 200, "statement": 300}


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_str(value: Any) -> bool:
    return isinstance(value, str)


def is_list(value: Any) -> bool:
    return isinstance(value, list)


def is_dict(value: Any) -> bool:
    return isinstance(value, dict)


def is_bool(value: Any) -> bool:
    return isinstance(value, bool)


def add(findings: list[dict[str, str]], code: str, path: str, message: str) -> None:
    findings.append(finding(code, path, message))


def _typed(
    obj: dict[str, Any],
    key: str,
    predicate: Any,
    label: str,
    findings: list[dict[str, str]],
    path: str,
) -> None:
    if key in obj and not predicate(obj[key]):
        add(findings, "E_TYPE_MISMATCH", f"{path}/{key}", f"{key} 必须是{label}")


def _required(
    obj: dict[str, Any],
    keys: Sequence[str],
    path: str,
    findings: list[dict[str, str]],
) -> None:
    for key in keys:
        if key not in obj:
            add(findings, "E_FIELD_MISSING", f"{path}/{key}", f"缺少字段 {key}")


def _unknown(
    obj: dict[str, Any],
    allowed: frozenset[str],
    path: str,
    findings: list[dict[str, str]],
) -> None:
    for key in obj:
        if key not in allowed:
            add(findings, "E_FIELD_UNKNOWN", f"{path}/{key}", f"未定义字段 {key}")


def _length(
    value: Any,
    limit: int,
    path: str,
    label: str,
    findings: list[dict[str, str]],
) -> None:
    if isinstance(value, str) and not 1 <= len(value) <= limit:
        add(
            findings,
            "E_FIELD_OUT_OF_RANGE",
            path,
            f"{label} 长度必须在 1–{limit} 字之间，实际 {len(value)}",
        )


def check_structure(
    block: dict[str, Any], stage: str, findings: list[dict[str, str]]
) -> None:
    required = FULL_REQUIRED if stage == "full" else BASE_REQUIRED
    _required(block, required, "", findings)
    _unknown(block, TOP_KEYS, "", findings)

    _typed(block, "schema", is_str, "字符串", findings, "")
    _typed(block, "prd_id", is_str, "字符串", findings, "")
    _typed(block, "revision", is_int, "整数", findings, "")
    _typed(block, "title", is_str, "字符串", findings, "")
    _typed(block, "goal", is_str, "字符串", findings, "")
    _typed(block, "requirements", is_list, "数组", findings, "")
    _typed(block, "acceptance", is_list, "数组", findings, "")
    _typed(block, "out_of_scope", is_list, "数组", findings, "")
    _typed(block, "undecided", is_list, "数组", findings, "")
    _typed(block, "constraints", is_list, "数组", findings, "")
    _typed(block, "open_questions", is_list, "数组", findings, "")
    _typed(block, "sources", is_list, "数组", findings, "")
    _typed(block, "confirmation", is_dict, "对象", findings, "")
    _typed(block, "glossary", is_list, "数组", findings, "")

    if isinstance(block.get("schema"), str) and block["schema"] != SCHEMA:
        add(findings, "E_SCHEMA_UNKNOWN", "/schema", f"schema 必须是 {SCHEMA}")

    _length(block.get("title"), MAX_LEN["title"], "/title", "title", findings)
    _length(block.get("goal"), MAX_LEN["goal"], "/goal", "goal", findings)

    for i, item in enumerate(block.get("requirements", [])):
        _check_requirement(item, f"/requirements/{i}", findings)
    for i, item in enumerate(block.get("acceptance", [])):
        _check_acceptance(item, f"/acceptance/{i}", findings)
    for i, item in enumerate(block.get("out_of_scope", [])):
        _check_scope(item, f"/out_of_scope/{i}", findings)
    for i, item in enumerate(block.get("undecided", [])):
        _check_undecided(item, f"/undecided/{i}", findings)
    for i, item in enumerate(block.get("constraints", [])):
        if not isinstance(item, str):
            add(findings, "E_TYPE_MISMATCH", f"/constraints/{i}", "constraint 必须是字符串")
    for i, item in enumerate(block.get("open_questions", [])):
        _check_question(item, f"/open_questions/{i}", findings)
    for i, item in enumerate(block.get("sources", [])):
        _check_source(item, f"/sources/{i}", findings)
    glossary = block.get("glossary")
    if isinstance(glossary, list):
        seen_terms: set[str] = set()
        for i, item in enumerate(glossary):
            _check_glossary_entry(item, f"/glossary/{i}", seen_terms, findings)
    if isinstance(block.get("confirmation"), dict):
        _check_confirmation(block["confirmation"], "/confirmation", findings)


def check_cases_contract(
    ac: dict[str, Any], path: str, findings: list[dict[str, str]]
) -> None:
    """AC-141：``command`` / ``manual`` 边界；与 ``closure_model`` 共用同一份判据。

    ``path`` 是该验收 ``verify`` 的路径（如 ``/acceptance/0/verify``）。判定本身在
    :func:`codist.closure_model.case_and_manual_policy`：``prd check`` 的每次遍历
    都走这里，测试也直接调同一个函数，不存在“只在测试里判、默认门禁不判”的第二套。
    """
    findings.extend(case_and_manual_policy(ac, path))


def _check_requirement(item: Any, path: str, findings: list[dict[str, str]]) -> None:
    if not isinstance(item, dict):
        add(findings, "E_TYPE_MISMATCH", path, "requirement 必须是对象")
        return
    _required(item, REQ_REQUIRED, path, findings)
    _unknown(item, REQ_KEYS, path, findings)
    _typed(item, "req_id", is_str, "字符串", findings, path)
    _typed(item, "statement", is_str, "字符串", findings, path)
    _typed(item, "origin", is_str, "字符串", findings, path)
    _typed(item, "rationale", is_str, "字符串", findings, path)
    _typed(item, "source_refs", is_list, "数组", findings, path)
    _typed(item, "acceptance", is_list, "数组", findings, path)
    _length(item.get("statement"), MAX_LEN["statement"], f"{path}/statement", "statement", findings)
    if isinstance(item.get("origin"), str) and item["origin"] not in ORIGINS:
        add(findings, "E_FIELD_OUT_OF_RANGE", f"{path}/origin", "origin 只能是 user / inferred")
    refs = item.get("acceptance")
    if isinstance(refs, list):
        for j, ref in enumerate(refs):
            if not isinstance(ref, str):
                add(findings, "E_TYPE_MISMATCH", f"{path}/acceptance/{j}", "验收引用必须是字符串")
    sources = item.get("source_refs")
    if isinstance(sources, list):
        for j, ref in enumerate(sources):
            if not isinstance(ref, str) or not ref.strip():
                add(
                    findings,
                    "E_TYPE_MISMATCH",
                    f"{path}/source_refs/{j}",
                    "源锚点必须是非空字符串（形如 codist/REQUIREMENTS.draft#07）",
                )


def _check_acceptance(item: Any, path: str, findings: list[dict[str, str]]) -> None:
    if not isinstance(item, dict):
        add(findings, "E_TYPE_MISMATCH", path, "acceptance 必须是对象")
        return
    _required(item, AC_REQUIRED, path, findings)
    _unknown(item, AC_KEYS, path, findings)
    _typed(item, "ac_id", is_str, "字符串", findings, path)
    _typed(item, "criterion", is_str, "字符串", findings, path)
    _typed(item, "verify", is_dict, "对象", findings, path)


def _check_scope(item: Any, path: str, findings: list[dict[str, str]]) -> None:
    if not isinstance(item, dict):
        add(findings, "E_TYPE_MISMATCH", path, "out_of_scope 条目必须是对象")
        return
    _required(item, ("item", "reason"), path, findings)
    _unknown(item, frozenset({"item", "reason"}), path, findings)
    _typed(item, "item", is_str, "字符串", findings, path)
    _typed(item, "reason", is_str, "字符串", findings, path)


def _check_undecided(item: Any, path: str, findings: list[dict[str, str]]) -> None:
    """未决项：如实标注，不假装已决。``blocks`` 列出依赖它的 REQ。"""
    if not isinstance(item, dict):
        add(findings, "E_TYPE_MISMATCH", path, "undecided 条目必须是对象")
        return
    _required(item, ("id", "item", "owner", "blocks"), path, findings)
    _unknown(item, frozenset({"id", "item", "owner", "blocks"}), path, findings)
    _typed(item, "id", is_str, "字符串", findings, path)
    _typed(item, "item", is_str, "字符串", findings, path)
    _typed(item, "owner", is_str, "字符串", findings, path)
    _typed(item, "blocks", is_list, "数组", findings, path)
    blocks = item.get("blocks")
    if isinstance(blocks, list):
        for i, ref in enumerate(blocks):
            if not isinstance(ref, str):
                add(
                    findings,
                    "E_TYPE_MISMATCH",
                    f"{path}/blocks/{i}",
                    "blocks 里的需求引用必须是字符串",
                )


def _check_question(item: Any, path: str, findings: list[dict[str, str]]) -> None:
    if not isinstance(item, dict):
        add(findings, "E_TYPE_MISMATCH", path, "open_question 必须是对象")
        return
    _required(item, ("q_id", "question", "blocking"), path, findings)
    _unknown(item, frozenset({"q_id", "question", "blocking"}), path, findings)
    _typed(item, "q_id", is_str, "字符串", findings, path)
    _typed(item, "question", is_str, "字符串", findings, path)
    _typed(item, "blocking", is_bool, "布尔", findings, path)


def _check_source(item: Any, path: str, findings: list[dict[str, str]]) -> None:
    if not isinstance(item, dict):
        add(findings, "E_TYPE_MISMATCH", path, "source 必须是对象")
        return
    _required(item, ("kind", "ref"), path, findings)
    _unknown(item, frozenset({"kind", "ref", "sha256"}), path, findings)
    _typed(item, "kind", is_str, "字符串", findings, path)
    _typed(item, "ref", is_str, "字符串", findings, path)
    _typed(item, "sha256", is_str, "字符串", findings, path)
    if isinstance(item.get("kind"), str) and item["kind"] not in SOURCE_KINDS:
        add(
            findings,
            "E_FIELD_OUT_OF_RANGE",
            f"{path}/kind",
            "source.kind 只能是 prompt / conversation / issue",
        )


def _check_glossary_entry(
    item: Any,
    path: str,
    seen_terms: set[str],
    findings: list[dict[str, str]],
) -> None:
    """术语表条目：七段必填，全部非空字符串；source_refs 是非空锚点数组。"""
    if not isinstance(item, dict):
        add(findings, "E_TYPE_MISMATCH", path, "glossary 条目必须是对象")
        return
    _required(item, GLOSSARY_REQUIRED, path, findings)
    _unknown(item, GLOSSARY_KEYS, path, findings)
    for key in GLOSSARY_REQUIRED:
        if key == "source_refs":
            continue
        _typed(item, key, is_str, "字符串", findings, path)
        value = item.get(key)
        if isinstance(value, str) and not value.strip():
            add(findings, "E_FIELD_OUT_OF_RANGE", f"{path}/{key}", f"{key} 必须是非空字符串")
    refs = item.get("source_refs")
    if "source_refs" in item and not isinstance(refs, list):
        add(findings, "E_TYPE_MISMATCH", f"{path}/source_refs", "source_refs 必须是数组")
    elif isinstance(refs, list):
        if not refs:
            add(
                findings,
                "E_FIELD_OUT_OF_RANGE",
                f"{path}/source_refs",
                "source_refs 至少要有 1 个锚点",
            )
        for j, ref in enumerate(refs):
            if not isinstance(ref, str) or not ref.strip():
                add(
                    findings,
                    "E_TYPE_MISMATCH",
                    f"{path}/source_refs/{j}",
                    "source_refs 的每个元素必须是非空字符串",
                )
    term = item.get("term")
    if isinstance(term, str) and term.strip():
        normalized = term.strip()
        if normalized in seen_terms:
            add(findings, "E_FIELD_OUT_OF_RANGE", f"{path}/term", f"term 重复：{normalized}")
        else:
            seen_terms.add(normalized)


def _check_confirmation(
    item: dict[str, Any], path: str, findings: list[dict[str, str]]
) -> None:
    _required(item, ("by", "at", "digest"), path, findings)
    _unknown(item, frozenset({"by", "at", "digest", "projection", "authorization"}),
             path, findings)
    _typed(item, "by", is_str, "字符串", findings, path)
    _typed(item, "at", is_str, "字符串", findings, path)
    _typed(item, "digest", is_str, "字符串", findings, path)
    # REQ-109：``authorization`` 是“代签的授权来源”（operator@<时点或决定号>:<理由>）。
    # 形状在这里只判类型；格式与“operator 必须带授权”的判定归 prd_registration 的
    # 身份校验（一处判据，写盘与校验共用）。
    if "authorization" in item:
        _typed(item, "authorization", is_str, "字符串", findings, path)
    projection = item.get("projection")
    if "projection" in item and not isinstance(projection, dict):
        add(findings, "E_TYPE_MISMATCH", f"{path}/projection", "projection 必须是对象")
    elif isinstance(projection, dict):
        _check_projection(projection, f"{path}/projection", findings)


def _check_projection(
    item: dict[str, Any], path: str, findings: list[dict[str, str]]
) -> None:
    """确认时存的 req/ac 快照：形状必须与机器块一致。"""
    _required(item, ("requirements", "acceptance"), path, findings)
    _unknown(item, frozenset({"requirements", "acceptance"}), path, findings)
    _typed(item, "requirements", is_list, "数组", findings, path)
    _typed(item, "acceptance", is_list, "数组", findings, path)
    if isinstance(item.get("requirements"), list):
        for i, req in enumerate(item["requirements"]):
            _check_requirement(req, f"{path}/requirements/{i}", findings)
    if isinstance(item.get("acceptance"), list):
        for i, ac in enumerate(item["acceptance"]):
            _check_acceptance(ac, f"{path}/acceptance/{i}", findings)


def confirmation_hash(block: dict[str, Any]) -> str:
    """要写进 ``confirmation.digest`` 的摘要：只投影 requirements + acceptance。

    它**不是** ``prd_hash``（后者覆盖整个机器块）；确认签名只对“需求与验收”
    这段内容负责，改标题或改目标不改变已确认摘要。
    """
    return prd_digest(block.get("requirements"), block.get("acceptance"))


def check_ids(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    prd_id = block.get("prd_id")
    if isinstance(prd_id, str) and not re.fullmatch(PRD_ID_PATTERN, prd_id):
        add(findings, "E_ID_FORMAT", "/prd_id", "prd_id 必须是 PRD-0001 形式")
    revision = block.get("revision")
    if is_int(revision) and revision < 1:
        add(findings, "E_FIELD_OUT_OF_RANGE", "/revision", "revision 必须 ≥ 1")

    groups = (
        ("requirements", "req_id", REQ_ID_PATTERN, "REQ-01"),
        ("acceptance", "ac_id", AC_ID_PATTERN, "AC-01"),
        ("open_questions", "q_id", Q_ID_PATTERN, "Q-01"),
        ("undecided", "id", U_ID_PATTERN, "U-01"),
    )
    for group, key, pattern, example in groups:
        seen: set[str] = set()
        for i, item in enumerate(block.get(group, [])):
            if not isinstance(item, dict):
                continue
            value = item.get(key)
            if not isinstance(value, str):
                continue
            path = f"/{group}/{i}/{key}"
            if not re.fullmatch(pattern, value):
                add(findings, "E_ID_FORMAT", path, f"{key} 必须是 {example} 形式")
            if value in seen:
                add(findings, "E_ID_DUPLICATE", path, f"{key} 重复：{value}")
            else:
                seen.add(value)
