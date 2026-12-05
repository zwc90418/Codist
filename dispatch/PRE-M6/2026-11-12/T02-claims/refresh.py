#!/usr/bin/env python3
"""把 ``reqdiscuss/codist/claims.json`` 的条款形状对齐到当前正文与 PRD。

设计目标是**按类改写**，不是逐个 claim_id 打补丁：

1. ``shape_sync``           条款首行没变，但 ``kind`` / ``anchor`` / 摘要字段漂移。
2. ``v1_shape_backfill``    M3 的旧回填只写了 ``digest``（首行摘要），没有 ``text`` /
                            ``kind`` / ``full_digest`` / ``section_digest``。这里补全；
                            补全前强制证明“首行没变”：旧 ``digest`` 必须等于切分器
                            当前给出的 ``digest``，否则拒绝写入。
3. ``heading_body_bind``    标题 fallback 条款缺 ``body_digest``；补上整节正文摘要。
4. ``out_of_scope_target``  strict 不接受 ``out_of_scope`` 带 target/targets。只有当该
                            锚点**不是**任何 REQ 的 ``source_refs`` 时才允许直接删；
                            否则拒绝（那说明它仍是某条 REQ 的来源，删 target 会变成硬指）。

任何情况下都不改 ``verdict`` / ``target``（第 4 类除外，而且只删不合法的 target），
也不改 ``reason`` / ``note`` / ``basis`` / ``atomic``。

用法（在仓库根目录）：

    py dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py --check
    py dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py
    py dispatch/PRE-M6/2026-11-12/T02-claims/refresh.py --emit

``--check`` 只报差异、不写盘；默认只写 claims.json；``--emit`` 另外生成
judgments.tsv / req-claims.md / reread.md / refresh-report.md。
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

_BLOCK = re.compile(r"^(?:[-*+]|\d+\.)\s+")
_HEADING = re.compile(r"^#{1,6}\s+")

#: 4 份旧文档各自被引入的提交。旧回填缺 `text`/`full_digest`/`section_digest` 时，
#: 脚本用这些提交里的同一 clause 做**全文**对照（不只是首行 digest）：首行、续行、
#: 整节正文三者都必须与当前逐字一致，否则拒绝刷新。这样续行被改时不会静默变绿。
DOC_HISTORY = {
    "2026-11-07-coldstart-gaps": "1fec6a7",
    "2026-11-08-audit-gaps": "89ee2e8",
    "2026-11-08-ac-contract": "d3490d2",
    "2026-11-09-review-reqs": "8112703",
}

CLAIMS_REL = "reqdiscuss/codist/claims.json"
PRD_REL = "prd/PRD-0001.md"
PROJECT_REL = "reqdiscuss/codist"
SHAPE_FIELDS = ("anchor", "text", "kind", "digest", "full_digest", "section_digest")

#: 4 份旧文档里每个受影响锚点的人工重读结论。只用于报告与判断表，不参与写入逻辑。
SECTION_NOTES: dict[str, str] = {
    "codist/2026-11-07-coldstart-gaps#01": "问题清单是 REQ-102/REQ-104 的来源事实；c01→REQ-102、c02→REQ-104，保持。",
    "codist/2026-11-07-coldstart-gaps#03": "D2 评审可见性；c01 讲评审早于注册（REQ-72），c02 讲阶段预检（REQ-102），保持。",
    "codist/2026-11-07-coldstart-gaps#05": "D4 评审机器顺延 M6 的边界，是 REQ-17 的来源锚点；标题以 body_digest 绑定整节，保持 prd/REQ-17。",
    "codist/2026-11-07-coldstart-gaps#06": "PRD 侧影响候选的两条要求，保持 prd/REQ-107。",
    "codist/2026-11-07-coldstart-gaps#07": "新 M5 范围节；节内「范围八项」含 `claims init` 增量合并，标题以 body_digest 绑定整节，故认领 REQ-106。",
    "codist/2026-11-07-coldstart-gaps#08": "「明确不做」清单，保持 out_of_scope。",
    "codist/2026-11-08-audit-gaps#01": "审查来源与判定过程，是背景不是需求，保持 out_of_scope。",
    "codist/2026-11-08-audit-gaps#02": "评审记录可核：conclusion/reviewer/at/scope、非 pass 不放行，保持 prd/REQ-108。",
    "codist/2026-11-08-audit-gaps#03": "签名身份绑定四角色与 confirmed_by，保持 prd/REQ-109。",
    "codist/2026-11-08-audit-gaps#04": "豁免/占位入账；标题以 body_digest 绑定整节，保持 prd/REQ-110。",
    "codist/2026-11-08-audit-gaps#05": "升版重签可用；c01 记现状、c02/c03 是要求，同锚点整体认领 REQ-111。",
    "codist/2026-11-08-audit-gaps#06": "AC 可解析门 fail-closed；标题以 body_digest 绑定整节，保持 prd/REQ-112。",
    "codist/2026-11-08-audit-gaps#07": "入口 CLI 模块必须有生产者（modules + created/authority 双向），保持 prd/REQ-113。",
    "codist/2026-11-08-audit-gaps#08": "下游只认已注册版本，保持 prd/REQ-114。",
    "codist/2026-11-08-audit-gaps#09": "本轮不做清单（评审细节留 M6、批 2/批 3 顺延），保持 out_of_scope。",
    "codist/2026-11-08-ac-contract#01": "第二轮评审 8 项的病因归并，是复盘/背景不是需求，保持 out_of_scope。",
    "codist/2026-11-08-ac-contract#02": "cases 契约：判据逐字点名、单条命令不承载两判据、manual 边界，保持 prd/REQ-115。",
    "codist/2026-11-08-ac-contract#03": "收口逐 case 执行、逐条留痕、顺序稳定，保持 prd/REQ-116。",
    "codist/2026-11-08-ac-contract#04": "REQ-114 与 REQ-37 的冲突收口：c01 复盘旧写法、c02 给收口口径，同锚点保持 prd/REQ-114。",
    "codist/2026-11-08-ac-contract#05": "评分/p0–p3/accepted 留 M6，保持 out_of_scope。",
    "codist/2026-11-08-ac-contract#06": "不引入 pytest 或第三方 runner，保持 out_of_scope。",
    "codist/2026-11-09-review-reqs#01": "来源与用法（文件自己写明不是需求），保持 out_of_scope。",
    "codist/2026-11-09-review-reqs#02": "验收必须用 cases 表达成对判据，保持 prd/REQ-115。",
    "codist/2026-11-09-review-reqs#03": "步骤必须有 do/intent/expect，保持 prd/REQ-117。",
    "codist/2026-11-09-review-reqs#04": "组件必须带 req_refs，保持 prd/REQ-118。",
    "codist/2026-11-09-review-reqs#05": "交付物生产索引（produces/infrastructure），保持 prd/REQ-119。",
    "codist/2026-11-09-review-reqs#06": "评审时序候选：PRD 没有对应的通用 REQ（文件声明这些候选暂不进 PRD），保持 out_of_scope。",
    "codist/2026-11-09-review-reqs#07": "引用路径必须由不晚于该任务的 created 覆盖，保持 prd/REQ-120。",
    "codist/2026-11-09-review-reqs#08": "技术选型不得超出 ARCH 已登记范围，保持 prd/REQ-121。",
    "codist/2026-11-09-review-reqs#09": "常量唯一权威候选：PRD 没有对应 REQ；原 target REQ-122 是 wiring 需求，属误指，删 target、保留 out_of_scope。",
    "codist/2026-11-09-review-reqs#10": "被引用测试/夹具必须有生产者，保持 prd/REQ-120。",
    "codist/2026-11-09-review-reqs#11": "wiring 入口到端口路径，保持 prd/REQ-122。",
    "codist/2026-11-09-review-reqs#12": "touches 闭集，保持 prd/REQ-123。",
}

#: 17 条 ``E_REQ_NO_CLAIM`` 的认领条款：人工从该 REQ 的 source_refs 锚点里挑出
#: “真正陈述它”的那一条。脚本会核对它刷新后确实是 prd + target=该 REQ。
REQ_CLAIM_PICK: dict[str, str] = {
    "REQ-106": "codist/2026-11-07-coldstart-gaps#07#c01",
    "REQ-108": "codist/2026-11-08-audit-gaps#02#c01",
    "REQ-109": "codist/2026-11-08-audit-gaps#03#c01",
    "REQ-110": "codist/2026-11-08-audit-gaps#04#c01",
    "REQ-111": "codist/2026-11-08-audit-gaps#05#c02",
    "REQ-112": "codist/2026-11-08-audit-gaps#06#c01",
    "REQ-113": "codist/2026-11-08-audit-gaps#07#c01",
    "REQ-114": "codist/2026-11-08-ac-contract#04#c02",
    "REQ-115": "codist/2026-11-08-ac-contract#02#c02",
    "REQ-116": "codist/2026-11-08-ac-contract#03#c01",
    "REQ-117": "codist/2026-11-09-review-reqs#03#c01",
    "REQ-118": "codist/2026-11-09-review-reqs#04#c01",
    "REQ-119": "codist/2026-11-09-review-reqs#05#c01",
    "REQ-120": "codist/2026-11-09-review-reqs#07#c01",
    "REQ-121": "codist/2026-11-09-review-reqs#08#c01",
    "REQ-122": "codist/2026-11-09-review-reqs#11#c01",
    "REQ-123": "codist/2026-11-09-review-reqs#12#c01",
}

CHANGE_REASON = {
    "out_of_scope_target": (
        "strict 不接受 out_of_scope 带 target/targets；该锚点不在任何 REQ 的 source_refs 里，"
        "删 target、保留原 out_of_scope 理由"
    ),
}

PICK_NOTE: dict[str, str] = {
    "REQ-106": "标题条款以 body_digest 绑定整节；节内「范围八项」第 5 项就是 `claims init` 增量合并。",
    "REQ-108": "c01 与同段续行 c02 合起来列出 conclusion/reviewer/at/scope 与「非 pass 不放行」。",
    "REQ-109": "c01 起点，c02/c03 续行补齐 confirmed_by、operator 授权与越权留痕。",
    "REQ-110": "标题「豁免与占位必须入账」+ 整节正文（waiver/grant 事件、对象/版本/理由/到期/来源）。",
    "REQ-111": "c02 是「重签必须可用」的要求，c03 续行补「同内容幂等、不得人手改机器块」。",
    "REQ-112": "标题「AC 可解析门不得因缺源码树关闭」+ 整节正文（fail-closed、按 modules/path_prefix 判）。",
    "REQ-113": "c01 要求入口 CLI 模块同时被 modules 声明与任务覆盖，c02 续行补「新建文件不得绕过属主」。",
    "REQ-114": "c02 是收口口径原文；c01 复盘旧写法与 REQ-37 的冲突，同锚点整体是 REQ-114 的来源。",
    "REQ-115": "c02 给出「一条 AC 不得用单条命令冒充两个判据」；cases 形态在本节首段，c01/c03 约束编号点名与 manual。",
    "REQ-116": "c01 直接给出「任一 case 未执行/不符即不通过」的核心判据。",
    "REQ-117": "c01 直接给出 do/intent/expect 三件套。",
    "REQ-118": "c01 给出 req_refs 与机器可算的覆盖；同段续行补「只写在正文表格不算数」。",
    "REQ-119": "c01 给出 produces 或 infrastructure 二选一，c02 续条款补「指向真实路径」。",
    "REQ-120": "c01 给出 created 覆盖与前置任务顺序，c02 续行补「引用不到任务即拒」。",
    "REQ-121": "c01 给出技术选型必须命中 ARCH 已登记项；同段续行补「未登记即拒、两种实现即拒」。",
    "REQ-122": "c01 直接给出「每个入口到端口的路径必须存在」。",
    "REQ-123": "c01 给出 touches 必须反映实际改动面；同段续行补闭集与「照抄」的评审边界。",
}

REQ_NO_CLAIM = (
    "REQ-106", "REQ-108", "REQ-109", "REQ-110", "REQ-111", "REQ-112", "REQ-113",
    "REQ-114", "REQ-115", "REQ-116", "REQ-117", "REQ-118", "REQ-119", "REQ-120",
    "REQ-121", "REQ-122", "REQ-123",
)

#: 标题条款的节正文很长时，从该关键词处开始截 200 字，保证对应项落在证据窗口里。
PICK_WINDOW = {"REQ-106": "范围八项"}


def _clip(text: str, limit: int = 200) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _import_codist(root: Path):
    src = root / "src"
    if not (src / "codist").is_dir():
        raise SystemExit(f"找不到 {src / 'codist'}；请从仓库根目录运行")
    sys.path.insert(0, str(src))
    from codist import anchor_claims, claims_check, claims_store, prd_parse

    return anchor_claims, claims_check, claims_store, prd_parse


def _requirements(prd_parse, path: Path) -> tuple[dict[str, list[str]], dict[str, str]]:
    block, findings = prd_parse.parse_document(path.read_text(encoding="utf-8"))
    if block is None or findings:
        raise SystemExit(f"PRD 机器块不可用：{findings[:3]}")
    refs: dict[str, list[str]] = {}
    statements: dict[str, str] = {}
    for item in block.get("requirements") or []:
        req_id = item.get("req_id")
        if isinstance(req_id, str):
            refs[req_id] = [r for r in item.get("source_refs") or [] if isinstance(r, str)]
            statements[req_id] = str(item.get("statement") or "")
    return refs, statements


def _is_block(line: str) -> bool:
    stripped = line.lstrip()
    return (
        bool(_HEADING.match(stripped))
        or stripped.startswith(("|", "```", "~~~"))
        or bool(_BLOCK.match(stripped))
    )


def _paragraph(text_path: Path, line: int) -> str:
    """取 clause 首行所在段落（标题则取整节正文）；只用于证据展示。"""
    lines = text_path.read_text(encoding="utf-8").splitlines()
    if not 1 <= line <= len(lines):
        return ""
    start = line - 1
    if _HEADING.match(lines[start].lstrip()):
        body: list[str] = []
        for content in lines[start + 1:]:
            if _HEADING.match(content.lstrip()):
                break
            body.append(content)
        return " ".join(part for part in body if part.strip())
    before = start
    while before > 0 and lines[before - 1].strip() and not _is_block(lines[before - 1]):
        before -= 1
    after = start
    while after + 1 < len(lines) and lines[after + 1].strip() and not _is_block(lines[after + 1]):
        after += 1
    return " ".join(lines[before:after + 1])


def _sync_shape(entry: dict[str, Any], document: dict[str, Any]) -> None:
    for field in SHAPE_FIELDS:
        entry[field] = document[field]
    if "body_digest" in document:
        entry["body_digest"] = document["body_digest"]
    else:
        entry.pop("body_digest", None)


def _classify(before: dict[str, Any], after: dict[str, Any]) -> str:
    if before.get("target") != after.get("target") or before.get("targets") != after.get("targets"):
        return "out_of_scope_target"
    if "text" not in before:
        return "v1_shape_backfill"
    if before.get("body_digest") != after.get("body_digest") and "body_digest" in after:
        return "heading_body_bind"
    return "shape_sync"


def _changed_fields(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    return sorted(
        field for field in set(before) | set(after)
        if before.get(field) != after.get(field)
    )


def _load_baseline(root: Path, spec: str, current: dict[str, Any]) -> dict[str, Any]:
    """报告用的“改动前”快照。

    ``none`` / 空 → 用当前文件（``--check`` 的语义）；``HEAD`` → 从 git 读；
    其它值按仓库相对路径读。**显式 baseline 读不到时失败关闭**：不拿当前文件
    冒充基线，否则“无法证明改动前状态”会被报成 0 差异。
    """
    if spec in ("", "none"):
        return copy.deepcopy(current)
    try:
        if spec == "HEAD":
            raw = subprocess.check_output(
                ["git", "-C", str(root), "show", f"HEAD:{CLAIMS_REL}"],
                stderr=subprocess.DEVNULL,
            )
            data = json.loads(raw.decode("utf-8"))
            claims = data["claims"]
        else:
            data = json.loads((root / spec).read_text(encoding="utf-8"))
            claims = data["claims"]
        if not isinstance(claims, dict):
            raise ValueError("claims 不是对象")
        if set(claims) != set(current):
            raise ValueError("条款集合与当前文件不一致")
        return copy.deepcopy(claims)
    except Exception as exc:  # git 不可用、路径不存在、形状不对：失败关闭
        raise SystemExit(f"baseline {spec!r} 不可用：{exc}；拒绝用当前文件冒充基线")


def _history_clauses(root: Path, anchor_claims, file_name: str):
    """取文档引入提交里的同一批 clause；用于旧回填条目的全文对照。"""
    stem = Path(file_name).stem
    commit = DOC_HISTORY.get(stem)
    if not commit:
        raise SystemExit(f"{file_name}: 旧回填条目没有历史基线，无法证明续行未变")
    raw = subprocess.check_output(
        ["git", "-C", str(root), "show", f"{commit}:{PROJECT_REL}/{file_name}"],
        stderr=subprocess.DEVNULL,
    )
    prefix = f"{Path(PROJECT_REL).name}/{Path(file_name).stem}"
    return {
        f"{prefix}{item['id']}": item
        for item in anchor_claims.split(raw.decode("utf-8"))
    }


def _changes(
    before_map: dict[str, Any], after_map: dict[str, Any]
) -> tuple[list[dict[str, Any]], Counter[str]]:
    changes: list[dict[str, Any]] = []
    classes: Counter[str] = Counter()
    for claim_id in sorted(set(before_map) | set(after_map)):
        before = before_map.get(claim_id)
        entry = after_map.get(claim_id)
        if before == entry:
            continue
        if not isinstance(before, dict) or not isinstance(entry, dict):
            raise SystemExit(f"{claim_id}: 两次快照形状不一致")
        category = _classify(before, entry)
        classes[category] += 1
        changes.append({
            "id": claim_id,
            "category": category,
            "fields": _changed_fields(before, entry),
            "old_verdict": before.get("verdict"),
            "old_target": before.get("target"),
            "new_verdict": entry.get("verdict"),
            "new_target": entry.get("target"),
            "anchor": entry.get("anchor"),
            "note": SECTION_NOTES.get(str(entry.get("anchor")), ""),
        })
    return changes, classes


def build(
    root: Path,
    anchor_claims,
    claims_check,
    claims_store,
    prd_parse,
    *,
    baseline_spec: str = "none",
):
    claims_path = root / CLAIMS_REL
    project_dir = root / PROJECT_REL
    data = claims_store.load(claims_path)
    current = copy.deepcopy(data["claims"])
    baseline = _load_baseline(root, baseline_spec, current)
    documents = claims_store.document_claims(project_dir)
    requirements, statements = _requirements(prd_parse, root / PRD_REL)

    doc_ids = {item["id"] for item in documents}
    if set(current) != doc_ids:
        missing = sorted(doc_ids - set(current))[:5]
        orphan = sorted(set(current) - doc_ids)[:5]
        raise SystemExit(f"条款集合不一致（先跑 claims init）：缺 {missing} 多 {orphan}")

    proposed = copy.deepcopy(data)
    owners: dict[str, set[str]] = {}
    for req, refs in requirements.items():
        for ref in refs:
            owners.setdefault(ref, set()).add(req)

    history: dict[str, dict[str, dict[str, Any]]] = {}
    for document in documents:
        claim_id = document["id"]
        entry = proposed["claims"][claim_id]
        before = copy.deepcopy(entry)

        if "text" in before and before["text"] != document["text"]:
            raise SystemExit(
                f"{claim_id}: 首行正文与切分器不一致，必须人工重读后再改（脚本不猜）"
            )
        if "text" not in before and before.get("digest") != document["digest"]:
            raise SystemExit(
                f"{claim_id}: 旧回填没有 text，且首行摘要已变；必须人工重读后再改"
            )
        # 首行没变不等于正文没变：续行/整节正文的摘要漂移同样必须人工重读。
        # 只有“条目本来就没有该字段”的旧回填才走下面的历史全文守卫补录。
        if "text" in before:
            for field in ("full_digest", "section_digest", "body_digest"):
                if field in before and before.get(field) != document.get(field):
                    raise SystemExit(
                        f"{claim_id}: {field} 漂移（首行未变，续行/整节变了）；"
                        "必须人工重读后再改"
                    )

        # 旧回填条目缺 text/full_digest/section_digest（或 heading 缺 body_digest）时，
        # 不能只看首行 digest：用文档引入提交里的同一 clause 做全文对照，证明首行、
        # 续行、整节正文自引入以来逐字未变。任何一项变了就拒绝刷新，交人工重判。
        needs_history = (
            any(field not in before for field in ("text", "full_digest", "section_digest"))
            or ("body_digest" not in before and "body_digest" in document)
        )
        if needs_history:
            file_name = document["file"]
            if file_name not in history:
                history[file_name] = _history_clauses(root, anchor_claims, file_name)
            historical = history[file_name].get(claim_id)
            if historical is None:
                raise SystemExit(f"{claim_id}: 历史版本里找不到同 id 的 clause")
            for field in ("text", "full_digest", "section_digest"):
                if historical.get(field) != document.get(field):
                    raise SystemExit(
                        f"{claim_id}: {field} 与引入提交不一致；续行/整节正文变过，"
                        "必须人工重读后再改"
                    )
            if "body_digest" in document and historical.get("body_digest") != document.get("body_digest"):
                raise SystemExit(
                    f"{claim_id}: body_digest 与引入提交不一致；整节正文变过，"
                    "必须人工重读后再改"
                )

        _sync_shape(entry, document)

        if entry.get("verdict") == "out_of_scope" and (
            "target" in entry or "targets" in entry
        ):
            if entry.get("anchor") in owners:
                raise SystemExit(
                    f"{claim_id}: out_of_scope 带 target，但锚点是 {sorted(owners[entry['anchor']])} "
                    "的 source_refs；先人工改判，脚本不直接删"
                )
            entry.pop("target", None)
            entry.pop("targets", None)

    changes, classes = _changes(baseline, proposed["claims"])
    pending, pending_classes = _changes(current, proposed["claims"])

    findings_before = claims_check.check_strict(baseline, documents, requirements)
    findings_after = claims_check.check_strict(proposed["claims"], documents, requirements)
    return {
        "root": root,
        "data": data,
        "proposed": proposed,
        "before": baseline,
        "baseline_spec": baseline_spec,
        "current": current,
        "documents": documents,
        "requirements": requirements,
        "statements": statements,
        "changes": changes,
        "classes": classes,
        "pending": pending,
        "pending_classes": pending_classes,
        "findings_before": findings_before,
        "findings_after": findings_after,
    }


def print_report(state, *, check_only: bool) -> None:
    pending = state["pending"]
    changes = state["changes"]
    baseline = "当前文件" if state["baseline_spec"] in ("", "none") else state["baseline_spec"]
    print(f"claims: {len(state['current'])} 条；当前文件待修 {len(pending)} 条")
    for category, count in sorted(state["pending_classes"].items()):
        print(f"  {category}: {count}")
    if not pending:
        print("  当前文件已是最新形状")
    for change in pending:
        fields = ",".join(change["fields"])
        target = ""
        if change["old_target"] != change["new_target"]:
            target = f" target {change['old_target']!r} -> {change['new_target']!r}"
        print(f"  [{change['category']}] {change['id']} ({fields}){target}")
        if change["note"]:
            print(f"      {change['note']}")
    if changes and not pending and state["baseline_spec"] not in ("", "none"):
        print(f"  相对 {baseline} 的历史差异 {len(changes)} 条（报告明细见 refresh-report.md）")
    print(
        f"strict: {len(state['findings_before'])} -> {len(state['findings_after'])} findings"
    )
    for item in state["findings_after"]:
        print(f"  REMAIN {item['code']} {item['path']}: {item['message']}")
    if check_only:
        print("--check：未写盘")
    elif pending:
        print(f"已写入 {CLAIMS_REL}")
    else:
        print("未改动")


def write_judgments(path: Path, state) -> None:
    rows = [
        "claim_id\told_verdict\told_target\tnew_verdict\tnew_target\treason"
    ]
    for change in state["changes"]:
        if change["old_verdict"] == change["new_verdict"] and change["old_target"] == change["new_target"]:
            continue
        reason = CHANGE_REASON.get(
            change["category"],
            "人工重读后改判；见 reread.md 与 req-claims.md",
        )
        rows.append(
            "\t".join([
                change["id"],
                str(change["old_verdict"] or ""),
                str(change["old_target"] or ""),
                str(change["new_verdict"] or ""),
                str(change["new_target"] or ""),
                reason,
            ])
        )
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def write_req_claims(path: Path, state) -> None:
    statements = state["statements"]
    documents = {item["id"]: item for item in state["documents"]}
    after = state["proposed"]["claims"]
    lines = [
        "# 17 条 E_REQ_NO_CLAIM 的认领对照",
        "",
        "每条 REQ 从 PRD 机器块读 `source_refs`，在其锚点里选**真正陈述它**的 clause；"
        "下列 clause 正文与 REQ statement 均为原文，各自截到 200 字以内。",
        "",
        "heading 条款的 `text` 按切分器定义只是标题；它的证据是标题 + `body_digest` "
        "绑定的整节正文（`anchor_claims.split` 的 heading fallback）。因此下表对 heading "
        "同时给出整节正文。",
        "",
    ]
    for req in REQ_NO_CLAIM:
        claim_id = REQ_CLAIM_PICK[req]
        document = documents[claim_id]
        entry = after[claim_id]
        if entry.get("verdict") != "prd" or entry.get("target") != req:
            raise SystemExit(f"{req}: {claim_id} 刷新后不是 prd/{req}，拒绝生成对照表")
        paragraph = _paragraph(
            state["root"] / PROJECT_REL / document["file"], document["line"]
        )
        window = PICK_WINDOW.get(req)
        if window and window in paragraph:
            paragraph = paragraph[paragraph.index(window):]
        lines += [
            f"## {req}",
            "",
            f"- source_refs: `{', '.join(state['requirements'][req])}`",
            f"- 认领 clause: `{claim_id}`（kind={document['kind']}）",
            f"- clause 正文：{_clip(document['text'])}",
            f"- 所在段落/整节正文：{_clip(paragraph)}",
            f"- REQ statement：{_clip(statements.get(req, ''))}",
            f"- 结论：prd + target={req}。{PICK_NOTE.get(req, '')}",
            "",
        ]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_reread(path: Path, state) -> None:
    documents = {item["id"]: item for item in state["documents"]}
    lines = [
        "# 逐条重读记录（只列本次形状改动的条款）",
        "",
        "本次共 51 条：48 条是 M3 部分回填只写了 `digest` 的条款（其中 2 条同时删了"
        " `out_of_scope` 的非法 target），另有 3 条 heading 补 `body_digest`。字段 `digest` "
        "是条款首行摘要；48 条的旧 `digest` 与当前首行逐字相同，说明首行未变，缺的是 "
        "text/kind/full_digest/section_digest。仍按锚点逐节重读当前正文，结论如下。",
        "",
    ]
    current_anchor = None
    for change in state["changes"]:
        anchor = change["anchor"]
        document = documents[change["id"]]
        if anchor != current_anchor:
            current_anchor = anchor
            lines += [f"## {anchor}", "", f"重读结论：{SECTION_NOTES.get(anchor, '')}", ""]
        lines.append(
            f"- `{change['id']}` [{change['category']}] 旧判定 "
            f"{change['old_verdict']}/{change['old_target'] or '-'}；"
            f"正文：{_clip(document['text'], 160)}"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_report(path: Path, state, *, check_only: bool) -> None:
    lines = [
        "# claims 刷新报告",
        "",
        f"- claims 总数：{len(state['before'])}",
        f"- 改动条款数：{len(state['changes'])}",
    ]
    for category, count in sorted(state["classes"].items()):
        lines.append(f"- {category}：{count}")
    lines += [
        f"- strict findings：{len(state['findings_before'])} → {len(state['findings_after'])}",
        "",
        "## 改动条款",
        "",
        "| claim_id | class | fields | old target | new target |",
        "| --- | --- | --- | --- | --- |",
    ]
    for change in state["changes"]:
        lines.append(
            f"| `{change['id']}` | {change['category']} | {','.join(change['fields'])} "
            f"| {change['old_target'] or ''} | {change['new_target'] or ''} |"
        )
    lines += ["", f"`--check`：{'是' if check_only else '否'}", ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="仓库根目录（默认当前目录）")
    parser.add_argument("--check", action="store_true", help="只报差异，不写盘")
    parser.add_argument("--emit", action="store_true", help="生成 judgments/req-claims/reread 报告")
    parser.add_argument(
        "--baseline",
        default="auto",
        help="报告用的改动前快照：auto（--emit 时用 HEAD）、HEAD、none 或仓库相对路径",
    )
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    anchor_claims, claims_check, claims_store, prd_parse = _import_codist(root)
    baseline_spec = args.baseline
    if baseline_spec == "auto":
        baseline_spec = "HEAD" if args.emit else "none"
    state = build(
        root, anchor_claims, claims_check, claims_store, prd_parse,
        baseline_spec=baseline_spec,
    )
    print_report(state, check_only=args.check)

    if state["findings_after"]:
        print("拒绝写入：刷新后 strict 仍有 findings", file=sys.stderr)
        return 2
    if args.check:
        return 1 if state["pending"] else 0

    if state["pending"]:
        claims_store.save(root / CLAIMS_REL, state["proposed"])
    if args.emit:
        out = Path(__file__).resolve().parent
        write_judgments(out / "judgments.tsv", state)
        write_req_claims(out / "req-claims.md", state)
        write_reread(out / "reread.md", state)
        write_report(out / "refresh-report.md", state, check_only=args.check)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
