"""条款覆盖门（REQ-76）：逐条判定、prd→唯一 REQ、REQ 有条款或原子节来源。

判定是纯函数：输入是 ``claims.json`` 的判定表、从文档切出来的条款、以及
``REQ -> source_refs``；不读文件、不取墙钟。IO 入口是 :func:`gate`。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import claims_store

CLAIM_FIX: dict[str, str] = {
    "E_CLAIM_UNDECIDED": "给该条款写判定（prd / to_prd / out_of_scope），并回指 REQ 或理由",
    "E_CLAIM_TARGET_UNKNOWN": "target 必须是 PRD 里真实存在的 REQ；merged 必须指向另一条已判定的条款",
    "E_CLAIM_UNKNOWN": "条款 id 在文档里已经不存在：删掉这条，或先把正文补回来再重判",
    "E_CLAIM_STALE": "条款正文变了（摘要对不上）：确认内容后重新判定该条款",
    "E_CLAIM_ATOMIC": "waived 必须登记 atomic{owner, due_milestone}；缺一段就退回逐条判定",
    "E_CLAIM_NO_REASON": "out_of_scope 必须写一句为什么不做",
    "E_CLAIM_VERDICT": "strict 只接受 prd / to_prd / out_of_scope / undecided，不接受 merged 或 waived",
    "E_CLAIM_NO_TARGET": "strict 下 prd / to_prd 必须写 target（且只能是一条真实 REQ）",
    "E_CLAIM_MULTI_TARGET": "一个条款只能回指唯一一条 REQ；多条请拆成多个条款或合并需求",
    "E_REQ_NO_CLAIM": "该 REQ 没有被任何条款认领：给它的来源条款写 prd 判定，或把该节登记为原子节",
    "E_CLAIM_SHAPE": "claims.json 必须是 {schema, claims:{条款 id: 判定对象}}；按 codist.claims init 的形状修",
}

VERDICT_FIELDS = frozenset({"verdict", "target", "reason", "atomic", "digest", "owner", "note"})


def _f(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path,
            "message": message, "fix": CLAIM_FIX[code]}


def _covered_anchors(claims: Mapping[str, Any]) -> set[str]:
    """登记为原子节（waived + atomic 有效）的锚点 id。"""
    return {
        key for key, entry in claims.items()
        if isinstance(entry, dict) and claims_store.verdict_of(entry) == "waived"
        and claims_store.atomic_valid(entry)
    }


def check(
    claims: Mapping[str, Any],
    documents: Sequence[Mapping[str, Any]],
    requirements: Mapping[str, Sequence[str]],
) -> list[dict[str, str]]:
    """逐条判定 + 覆盖闭包。``documents`` 形如 ``claims_store.document_claims`` 的输出。"""
    findings: list[dict[str, str]] = []
    if not isinstance(claims, Mapping):
        return [_f("E_CLAIM_SHAPE", "claims", "claims 必须是对象")]
    doc_ids = {item["id"] for item in documents if isinstance(item, Mapping)}
    covered = _covered_anchors(claims)
    claimed: set[str] = set()
    for document in documents:
        if not isinstance(document, Mapping):
            continue
        claim_id = str(document.get("id"))
        entry = claims.get(claim_id)
        if entry is None:
            if document.get("anchor") in covered:
                continue
            findings.append(_f("E_CLAIM_UNDECIDED", claim_id, "条款没有判定"))
            continue
        if not isinstance(entry, Mapping):
            findings.append(_f("E_CLAIM_SHAPE", claim_id, "条款判定必须是对象"))
            continue
        _check_entry(claim_id, document, entry, claims, doc_ids, requirements, claimed, findings)
    for key in sorted(set(claims) - doc_ids - {item.get("anchor") for item in documents}):
        findings.append(_f("E_CLAIM_UNKNOWN", key, "账本里的条款在文档里已经不存在"))
    for anchor in sorted({item.get("anchor") for item in documents} & set(claims)):
        entry = claims[anchor]
        if not isinstance(entry, Mapping):
            findings.append(_f("E_CLAIM_SHAPE", str(anchor), "锚点级判定必须是对象"))
        elif claims_store.verdict_of(entry) != "waived":
            findings.append(_f("E_CLAIM_SHAPE", str(anchor),
                               "锚点级判定只能是 waived（原子节）"))
        elif not claims_store.atomic_valid(entry):
            findings.append(_f("E_CLAIM_ATOMIC", str(anchor),
                               "原子节缺 owner/due_milestone"))
    for req in sorted(requirements):
        if req in claimed:
            continue
        refs = requirements.get(req) or []
        if refs and all(ref in covered for ref in refs):
            continue
        findings.append(_f("E_REQ_NO_CLAIM", req,
                           f"{req} 没有被任何条款认领，也没有落在已登记的原子节上"))
    return findings


def _ordinary_target(raw: Any) -> str | None:
    if isinstance(raw, list) and len(raw) == 1:
        raw = raw[0]
    return (raw.strip() or None) if isinstance(raw, str) else None


def _check_entry(
    claim_id: str,
    document: Mapping[str, Any],
    entry: Mapping[str, Any],
    claims: Mapping[str, Any],
    doc_ids: set[str],
    requirements: Mapping[str, Sequence[str]],
    claimed: set[str],
    findings: list[dict[str, str]],
) -> None:
    verdict = claims_store.verdict_of(entry)
    digest = entry.get("digest")
    valid_digest = isinstance(digest, str) and bool(digest.strip())
    stale = (not valid_digest) or digest != document.get("digest")
    if verdict == "undecided":
        findings.append(_f("E_CLAIM_UNDECIDED", claim_id, "条款没有判定"))
    elif verdict in ("prd", "to_prd"):
        target = _ordinary_target(entry.get("target"))
        if target is None:
            finding = _f("E_CLAIM_SHAPE", claim_id,
                         "target 必须是去除首尾空白后非空的字符串，或只含一个这种字符串的列表")
            finding["fix"] = ('将 target 改为 PRD 中真实存在的单条 REQ，例如 "REQ-1"，'
                              '也可写成单元素列表 ["REQ-1"]')
            findings.append(finding)
        elif target not in requirements:
            findings.append(_f("E_CLAIM_TARGET_UNKNOWN", claim_id,
                               f"target {target!r} 不在 PRD 里"))
        elif verdict == "prd" and not stale:
            claimed.add(target)
    elif verdict == "merged":
        state, target = _merged_terminal(claim_id, entry, claims, doc_ids)
        if state == "missing":
            findings.append(_f("E_CLAIM_TARGET_UNKNOWN", claim_id,
                               f"merged 目标 {target!r} 不是已知条款"))
        elif state == "cycle":
            findings.append(_f("E_CLAIM_TARGET_UNKNOWN", claim_id,
                               f"merged 链成环：{target!r}"))
        elif state == "undecided":
            findings.append(_f("E_CLAIM_TARGET_UNKNOWN", claim_id,
                               f"merged 终点 {target!r} 仍未判定"))
    elif verdict == "out_of_scope":
        if not entry.get("reason"):
            findings.append(_f("E_CLAIM_NO_REASON", claim_id, "out_of_scope 缺理由"))
    elif verdict == "waived":
        if not claims_store.atomic_valid(entry):
            findings.append(_f("E_CLAIM_ATOMIC", claim_id, "waived 缺 owner/due_milestone"))
    if stale:
        detail = "正文摘要与判定时不一致；判定作废，需重判" if valid_digest else "判定缺正文摘要"
        findings.append(_f("E_CLAIM_STALE", claim_id, detail))


def _merged_terminal(
    claim_id: str,
    entry: Mapping[str, Any],
    claims: Mapping[str, Any],
    doc_ids: set[str],
) -> tuple[str, Any]:
    """沿 merged 链走到终点：``ok`` / ``missing`` / ``cycle`` / ``undecided``。"""
    target = entry.get("target")
    seen = {claim_id}
    while True:
        if not isinstance(target, str) or target not in doc_ids:
            return ("missing", target)
        if target in seen:
            return ("cycle", target)
        seen.add(target)
        following = claims.get(target)
        if not isinstance(following, Mapping):
            return ("undecided", target)
        verdict = claims_store.verdict_of(following)
        if verdict == "merged":
            target = following.get("target")
            continue
        if verdict in ("prd", "out_of_scope", "waived"):
            return ("ok", target)
        return ("undecided", target)


def _strict_targets(entry: Mapping[str, Any]) -> tuple[list[str], bool]:
    """取 strict 的 target 列表；返回 ``(值列表, 是否形状错误)``。

    strict 只接受单数 ``target`` 字符串：出现 ``targets`` 字段、target 是
    list/dict、或字符串里写了多条 REQ，都算“一个条款回指多条 REQ”。
    """
    if "targets" in entry:
        return [], True
    raw = entry.get("target")
    if raw is None:
        return [], False
    if isinstance(raw, str):
        stripped = raw.strip()
        values = [part for part in re.split(r"[,，、;；\s]+", stripped) if part]
        if len(values) == 1 and values[0] != stripped:
            # 单个 REQ 但带残留分隔符（如 "REQ-33,"）也拒绝；strict 只接受
            # 逐字等于一个 REQ id 的 target。
            return values, True
        return values, False
    return [], True


def check_strict(
    claims: Mapping[str, Any],
    documents: Sequence[Mapping[str, Any]],
    requirements: Mapping[str, Sequence[str]],
) -> list[dict[str, str]]:
    """条款级严判（REQ-76）：逐条判定、唯一 REQ、摘要绑定、REQ 全覆盖。

    与 :func:`check` 的差别只在判据，不另建一套数据结构：同一份
    ``claims`` / ``documents`` / ``requirements``，strict 额外拒绝
    merged/waived、空 target、多 target、未判定与 REQ 无人认领。
    """
    findings: list[dict[str, str]] = []
    if not isinstance(claims, Mapping):
        return [_f("E_CLAIM_SHAPE", "claims", "claims 必须是对象")]
    claimed: set[str] = set()
    doc_ids: set[str] = set()
    anchor_ids: set[str] = set()
    for document in documents:
        if not isinstance(document, Mapping):
            continue
        claim_id = str(document.get("id"))
        doc_ids.add(claim_id)
        anchor_ids.add(str(document.get("anchor")))
        entry = claims.get(claim_id)
        if entry is None:
            findings.append(_f("E_CLAIM_UNDECIDED", claim_id, "条款没有判定"))
            continue
        if not isinstance(entry, Mapping):
            findings.append(_f("E_CLAIM_SHAPE", claim_id, "条款判定必须是对象"))
            continue
        verdict = entry.get("verdict")
        if not isinstance(verdict, str) or verdict not in claims_store.StrictVerdicts:
            findings.append(_f("E_CLAIM_VERDICT", claim_id,
                               f"strict 不接受判定 {verdict!r}；只接受 "
                               "prd / to_prd / out_of_scope / undecided"))
        digest = entry.get("digest")
        valid_digest = isinstance(digest, str) and bool(digest.strip())
        stale = (not valid_digest) or digest != document.get("digest")
        if stale:
            detail = "正文摘要与判定时不一致；判定作废，需重判" if valid_digest else "判定缺正文摘要"
            findings.append(_f("E_CLAIM_STALE", claim_id, detail))
        recorded_anchor = entry.get("anchor")
        if isinstance(recorded_anchor, str) and recorded_anchor and recorded_anchor != document.get("anchor"):
            findings.append(_f("E_CLAIM_SHAPE", claim_id,
                               f"anchor {recorded_anchor!r} 与文档锚点 {document.get('anchor')!r} 不一致"))
        recorded_text = entry.get("text")
        if "text" in entry and not isinstance(recorded_text, str):
            findings.append(_f("E_CLAIM_SHAPE", claim_id, "text 必须是字符串"))
        elif isinstance(recorded_text, str) and recorded_text != document.get("text"):
            findings.append(_f("E_CLAIM_SHAPE", claim_id,
                               "text 与当前条款正文不一致；正文以 digest 绑定的文档为准"))
        recorded_kind = entry.get("kind")
        if "kind" in entry and recorded_kind not in ("heading", "table_header", "table_row", "bullet", "sentence"):
            findings.append(_f("E_CLAIM_SHAPE", claim_id,
                               f"kind {recorded_kind!r} 不在闭集内"))
        document_kind = document.get("kind")
        if document_kind is not None and recorded_kind != document_kind:
            findings.append(_f("E_CLAIM_SHAPE", claim_id,
                               f"kind {recorded_kind!r} 与切分器给出的 {document_kind!r} 不一致"))
        recorded_basis = entry.get("basis")
        if "basis" in entry and recorded_basis not in ("clause", "section"):
            findings.append(_f("E_CLAIM_SHAPE", claim_id,
                               f"basis {recorded_basis!r} 不在闭集内"))
        # 正文摘要由文档形态决定，不能由 entry.kind 开关：fallback 条款必须同时
        # 绑定整节正文；所有条款都必须绑定“首行 + 续行”的 full_digest。
        document_body = document.get("body_digest")
        if document_body is not None and entry.get("body_digest") != document_body:
            findings.append(_f("E_CLAIM_STALE", claim_id,
                               "节正文摘要缺失或漂移；标题条款必须同时绑定整节正文"))
            stale = True
        document_full = document.get("full_digest")
        if document_full is not None and entry.get("full_digest") != document_full:
            findings.append(_f("E_CLAIM_STALE", claim_id,
                               "条款全文摘要缺失或漂移；续行改动必须使旧判定作废"))
            stale = True
        document_section = document.get("section_digest")
        if document_section is not None and entry.get("section_digest") != document_section:
            findings.append(_f("E_CLAIM_STALE", claim_id,
                               "整节正文摘要缺失或漂移；未切分成条款的段落/代码改动也必须重判"))
            stale = True
        if verdict == "undecided":
            findings.append(_f("E_CLAIM_UNDECIDED", claim_id, "条款没有判定"))
        elif verdict in ("prd", "to_prd"):
            values, malformed = _strict_targets(entry)
            if malformed:
                findings.append(_f("E_CLAIM_MULTI_TARGET", claim_id,
                                   "target 必须是字符串或单元素数组"))
            elif not values:
                findings.append(_f("E_CLAIM_NO_TARGET", claim_id,
                                   f"{verdict} 必须写一条真实 REQ 作为 target"))
            elif len(values) > 1:
                findings.append(_f("E_CLAIM_MULTI_TARGET", claim_id,
                                   f"一个条款只能回指一条 REQ，实际给了 {values}"))
            else:
                target = values[0]
                if target not in requirements:
                    findings.append(_f("E_CLAIM_TARGET_UNKNOWN", claim_id,
                                       f"target {target!r} 不在 PRD 里"))
                elif verdict == "prd" and not stale:
                    claimed.add(target)
        elif verdict == "out_of_scope":
            if "target" in entry or "targets" in entry:
                findings.append(_f("E_CLAIM_SHAPE", claim_id,
                                   "out_of_scope 不应带 target/targets；目标只属于 prd/to_prd"))
            reason = entry.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                findings.append(_f("E_CLAIM_NO_REASON", claim_id, "out_of_scope 缺理由"))
    for key in sorted(set(claims) - doc_ids):
        if key in anchor_ids:
            findings.append(_f("E_CLAIM_VERDICT", str(key),
                               "strict 不接受锚点级原子节豁免；请逐条判定"))
        else:
            findings.append(_f("E_CLAIM_UNKNOWN", str(key), "账本里的条款在文档里已经不存在"))
    for req in sorted(requirements):
        if req in claimed:
            continue
        refs = requirements.get(req) or []
        findings.append(_f("E_REQ_NO_CLAIM", req,
                           f"{req} 没有被任何 prd 条款认领；strict 不接受原子节豁免 "
                           f"（source_refs={list(refs)}）"))
    return findings


def gate(directory: str | Path, requirements: Mapping[str, Sequence[str]]) -> list[dict[str, str]]:
    """项目入口：没有 ``claims.json`` 视为未采用（返回空，不阻塞注册）。"""
    base = Path(directory)
    path = base / "claims.json"
    if not path.is_file():
        return []
    try:
        data = claims_store.load(path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return [_f("E_CLAIM_SHAPE", "claims.json", f"claims.json 不可用：{exc}")]
    return check(data["claims"], claims_store.document_claims(base), requirements)
