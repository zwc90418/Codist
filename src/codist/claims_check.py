"""条款覆盖门（REQ-76）：逐条判定、prd→唯一 REQ、REQ 有条款或原子节来源。

判定是纯函数：输入是 ``claims.json`` 的判定表、从文档切出来的条款、以及
``REQ -> source_refs``；不读文件、不取墙钟。IO 入口是 :func:`gate`。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence

from . import claims_store

CLAIM_FIX: dict[str, str] = {
    "E_CLAIM_UNDECIDED": "给该条款写判定（prd / merged / out_of_scope / waived），并回指 REQ 或理由",
    "E_CLAIM_TARGET_UNKNOWN": "target 必须是 PRD 里真实存在的 REQ；merged 必须指向另一条已判定的条款",
    "E_CLAIM_UNKNOWN": "条款 id 在文档里已经不存在：删掉这条，或先把正文补回来再重判",
    "E_CLAIM_STALE": "条款正文变了（摘要对不上）：确认内容后重新判定该条款",
    "E_CLAIM_ATOMIC": "waived 必须登记 atomic{owner, due_milestone}；缺一段就退回逐条判定",
    "E_CLAIM_NO_REASON": "out_of_scope 必须写一句为什么不做",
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
    elif verdict == "prd":
        target = entry.get("target")
        if target not in requirements:
            findings.append(_f("E_CLAIM_TARGET_UNKNOWN", claim_id,
                               f"target {target!r} 不在 PRD 里"))
        elif not stale:
            claimed.add(str(target))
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
