"""PRD 的语义与一致性检查：引用、可验证性、可移植命令、确认摘要、版本。"""

from __future__ import annotations

import re
from typing import Any, Iterable

from .canonical import canonical_bytes, prd_digest, prd_hash
from .prd_schema import add, is_int

VERIFY_FIELDS: dict[str, tuple[str, ...]] = {
    "command": ("cmd", "expect_exit"),
    "file": ("path", "contains"),
    "manual": ("steps",),
}


def check_registry(
    block: dict[str, Any],
    entries: Iterable[dict[str, Any]],
    findings: list[dict[str, str]],
) -> None:
    """同 (prd_id, revision) 不许改写；新版本必须紧接着上一版。"""
    prd_id = block.get("prd_id")
    revision = block.get("revision")
    if not isinstance(prd_id, str) or not is_int(revision):
        return
    mine = [
        entry
        for entry in entries
        if isinstance(entry, dict) and entry.get("prd_id") == prd_id
    ]
    versions = [entry["revision"] for entry in mine if is_int(entry.get("revision"))]
    if not versions:
        return

    if revision in versions:
        stored = next(entry for entry in mine if entry.get("revision") == revision)
        if stored.get("prd_hash") != prd_hash(block):
            add(
                findings,
                "E_REVISION_REWRITTEN",
                "/revision",
                f"{prd_id} rev{revision} 已登记，但机器块内容哈希不同；同版本不许改写",
            )
        return

    max_revision = max(versions)
    if revision != max_revision + 1:
        add(
            findings,
            "E_REVISION_NOT_MONOTONIC",
            "/revision",
            f"revision 必须是 {max_revision + 1}（registry 已有最大版本 {max_revision}）",
        )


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
        _check_verify(item.get("verify"), f"/acceptance/{i}/verify", findings)


def _check_verify(verify: Any, path: str, findings: list[dict[str, str]]) -> None:
    if not isinstance(verify, dict):
        return
    kind = verify.get("kind")
    if kind not in VERIFY_FIELDS:
        add(findings, "E_AC_UNVERIFIABLE", f"{path}/kind", "kind 必须是 command / file / manual")
        return
    required = VERIFY_FIELDS[kind]
    complete = True
    for key in required:
        if key not in verify:
            add(findings, "E_AC_UNVERIFIABLE", f"{path}/{key}", f"{kind} 验收缺 {key}")
            complete = False
    for key in verify:
        if key != "kind" and key not in required:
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
    else:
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
    if confirmation.get("by") != "operator":
        add(
            findings,
            "E_FIELD_OUT_OF_RANGE",
            "/confirmation/by",
            "PRD 只能由 operator 确认（图纸才可由 supervisor 代签）",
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
