"""L0 覆盖检查：reqdiscuss 里的每个章节都必须有一个显式判定。

理念是"不允许沉默"：章节集合由本模块机械数出来，agent 只能逐条判定；
少填、填 pending、或者填了不存在的锚点，都是错误。

判定只保证"这一节被考虑过"，不保证"这一节里的每句话被考虑过"（那是 L1）。
真正能挡住漏需求的，是"锚点→REQ"与"REQ→锚点"两个方向同时成立。

只读、不取墙钟；判定账本由人工维护，本模块不猜。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import claims_check

SOURCES_DIR = "reqdiscuss"
COVERAGE_NAME = "coverage.json"
COVERAGE_SCHEMA = "codist/source-coverage@1"
HEADING = re.compile(r"^(?P<level>#{2,4})\s+(?P<title>\S.*?)\s*$")

VERDICTS = frozenset(
    {"prd", "merged", "out_of_scope", "undecided", "to_prd", "pending", "retired"}
)
NEEDS_TARGET = frozenset({"prd", "merged"})
NEEDS_GROUP = frozenset({"to_prd"})

#: 每个码都必须带可执行的下一步（同 ``codist.codes`` 的约定）。
SOURCE_CODES: dict[str, str] = {
    "E_SRC_NO_DISPOSITION": "给该章节写一个判定：prd / to_prd / merged / out_of_scope / undecided，不要留 pending",
    "E_SRC_BAD_VERDICT": "从 prd / to_prd / merged / out_of_scope / undecided / retired 里选一个",
    "E_SRC_NO_TARGET": "判定为 prd 时写 target（REQ-xx）；merged 写被合并到的锚点 id",
    "E_SRC_NO_GROUP": "判定为 to_prd 时写 group（分组名，如 G07），这样「看过并归了组」能留下痕迹",
    "E_SRC_NO_REASON": "判定为 out_of_scope 时写一句为什么不做",
    "E_SRC_NO_OWNER": "判定为 undecided 时写谁负责（人或角色）",
    "E_SRC_NO_UNDECIDED_ID": "判定为 undecided 时写 u_ids（如 [\"U-01\"]），PRD 的 undecided[] 要与它集合相等",
    "E_SRC_TITLE_DRIFT": "章节标题变了，旧判定作废：确认内容没变后重新判定",
    "E_SRC_UNKNOWN_ANCHOR": "该锚点在文档里已经没了：删掉这条，或先把章节补回来",
    "E_SRC_TARGET_UNKNOWN": "target 必须是 PRD 里真实存在的 REQ-xx；merged 必须指向另一个存在的锚点，且链条最终落在一个已判定的锚点上（不能是 pending、不能成环）",
    "E_SRC_REQ_UNMAPPED": "该需求没有任何锚点认领：补 source_refs 并让某个锚点判定为 prd，或删掉这条需求",
    "E_SRC_SOURCE_UNKNOWN": "source_refs 指向不存在的锚点：按 index 输出改正 id，或先补上那一节",
    "E_SRC_BACKREF_MISSING": "给该需求的 source_refs 补上这个锚点 id（两个方向都要有）",
    "E_SRC_UNRESOLVED": "PRD 已经写出来了，这条还停在 to_prd：改成 prd 并写上 target",
    "E_SRC_UNDECIDED_DROPPED": "把该未决项写进 PRD 的 undecided[]（id / item / owner / blocks）",
    "E_SRC_UNDECIDED_UNKNOWN": "PRD 里多了一个账本没有的未决项：要么删掉，要么在账本里加一个 undecided 锚点认领它",
    "E_ANCHOR_MISSING": "恢复基线里的锚点，或按单调规则先改基线再重建",
    "E_SRC_RETIRED_INCOMPLETE": "给 retired 补 id/reason/by/at 四段，或把判定改回去",
}


class SourcesError(ValueError):
    """锚点或判定账本不可用。"""


def project_dirs(root: Path) -> list[Path]:
    base = root / SOURCES_DIR
    if not base.is_dir():
        return []
    return sorted(path for path in base.iterdir() if path.is_dir())


def document_anchors(path: Path, project: str = "") -> list[dict[str, Any]]:
    """按文档顺序切出章节锚点；围栏内的内容不算章节。

    锚点 id 带项目前缀（``codist/REQUIREMENTS.draft#07``）：同一个文件名在
    不同项目里可能重名，不带前缀会让 PRD 的 source_refs 指向别人。
    """
    prefix = f"{project}/" if project else ""
    anchors: list[dict[str, Any]] = []
    in_fence = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING.match(line)
        if match is None:
            continue
        anchors.append(
            {
                "id": f"{prefix}{path.stem}#{len(anchors) + 1:02d}",
                "project": project,
                "file": path.name,
                "level": len(match.group("level")),
                "title": match.group("title"),
                "line": number,
            }
        )
    return anchors


def project_anchors(directory: Path) -> list[dict[str, Any]]:
    anchors: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.md")):
        anchors.extend(document_anchors(path, directory.name))
    return anchors


def scan(root: Path) -> dict[str, list[dict[str, Any]]]:
    return {directory.name: project_anchors(directory) for directory in project_dirs(root)}


def coverage_path(directory: Path) -> Path:
    return directory / COVERAGE_NAME


def load_coverage(directory: Path) -> dict[str, Any]:
    path = coverage_path(directory)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SourcesError(f"{path.name} 不是合法 JSON") from exc
    if not isinstance(data, dict):
        raise SourcesError(f"{path.name} 必须是 JSON 对象")
    anchors = data.get("anchors")
    if not isinstance(anchors, dict):
        raise SourcesError(f"{path.name} 缺少 anchors 对象")
    return anchors


def skeleton(anchors: list[dict[str, Any]], existing: dict[str, Any]) -> dict[str, Any]:
    """生成判定账本：保留已有判定，新锚点填 pending。"""
    entries: dict[str, Any] = {}
    for anchor in anchors:
        previous = existing.get(anchor["id"])
        if isinstance(previous, dict):
            entries[anchor["id"]] = previous
        else:
            entries[anchor["id"]] = {"title": anchor["title"], "verdict": "pending"}
    return {"schema": COVERAGE_SCHEMA, "anchors": entries}


def _finding(
    code: str, message: str, *, anchor: dict[str, Any] | None = None, path: str = ""
) -> dict[str, str]:
    return {
        "code": code,
        "severity": "block",
        "anchor": anchor["id"] if anchor else "",
        "file": anchor["file"] if anchor else "",
        "line": str(anchor["line"]) if anchor else "",
        "path": path,
        "message": message,
        "fix": SOURCE_CODES[code],
    }


RETIRED_FIELDS = ("id", "reason", "by", "at")


def retired_complete(entry: Any) -> bool:
    """``retired[]`` 必须是列表，且至少一条记录 id / reason / by / at 四段都非空。"""
    raw = entry.get("retired") if isinstance(entry, dict) else None
    if not isinstance(raw, list):
        return False
    return any(
        isinstance(item, dict)
        and all(
            isinstance(item.get(key), str) and item.get(key).strip()
            for key in RETIRED_FIELDS
        )
        for item in raw
    )


def _check_entry(anchor: dict[str, Any], entry: Any) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    if not isinstance(entry, dict):
        return [_finding("E_SRC_NO_DISPOSITION", "该章节没有判定", anchor=anchor)]
    verdict = entry.get("verdict")
    # 类型闸必须在任何成员判断之前：list/dict 不可哈希，直接 `not in VERDICTS`
    # 会抛 TypeError 把 CLI 退成 1，而不是合同要求的 2。
    if not isinstance(verdict, str):
        findings.append(_finding("E_SRC_BAD_VERDICT", f"未知判定：{verdict}", anchor=anchor))
        return findings
    if verdict == "pending":
        findings.append(_finding("E_SRC_NO_DISPOSITION", "判定仍是 pending", anchor=anchor))
        return findings
    if verdict not in VERDICTS:
        findings.append(_finding("E_SRC_BAD_VERDICT", f"未知判定：{verdict}", anchor=anchor))
        return findings
    if verdict == "retired" and not retired_complete(entry):
        findings.append(
            _finding(
                "E_SRC_RETIRED_INCOMPLETE",
                "retired 必须给 retired[] 四段（id/reason/by/at）",
                anchor=anchor,
            )
        )
    if verdict in NEEDS_TARGET and not entry.get("target"):
        findings.append(_finding("E_SRC_NO_TARGET", f"{verdict} 必须给 target", anchor=anchor))
    if verdict in NEEDS_GROUP and not entry.get("group"):
        findings.append(
            _finding("E_SRC_NO_GROUP", "to_prd 必须给 group（分组名，如 G07）", anchor=anchor)
        )
    if verdict == "out_of_scope" and not entry.get("reason"):
        findings.append(_finding("E_SRC_NO_REASON", "不做必须给理由", anchor=anchor))
    if verdict == "undecided":
        if not entry.get("owner"):
            findings.append(_finding("E_SRC_NO_OWNER", "未决必须给负责人", anchor=anchor))
        uids = entry.get("u_ids")
        if not isinstance(uids, list) or not uids:
            findings.append(
                _finding(
                    "E_SRC_NO_UNDECIDED_ID",
                    "未决必须给 u_ids（如 [\"U-01\"]）",
                    anchor=anchor,
                )
            )
    title = entry.get("title")
    if isinstance(title, str) and title != anchor["title"]:
        findings.append(_finding("E_SRC_TITLE_DRIFT", "标题变了，判定需要重做", anchor=anchor))
    return findings


def check(anchors: list[dict[str, Any]], coverage: dict[str, Any]) -> list[dict[str, str]]:
    """只查"每一节都有判定"这一半；与 PRD 的交叉核对见 :func:`check_prd`。"""
    findings: list[dict[str, str]] = []
    known = {anchor["id"] for anchor in anchors}
    for anchor in anchors:
        findings.extend(_check_entry(anchor, coverage.get(anchor["id"])))
        entry = coverage.get(anchor["id"])
        if not isinstance(entry, dict) or entry.get("verdict") != "merged":
            continue
        target = entry.get("target")
        if isinstance(target, str) and target and target not in known:
            findings.append(
                _finding(
                    "E_SRC_TARGET_UNKNOWN",
                    f"merged 目标 {target} 不是已知锚点",
                    anchor=anchor,
                )
            )
    for unknown in sorted(set(coverage) - known):
        findings.append(
            _finding(
                "E_SRC_UNKNOWN_ANCHOR",
                "账本里有这个锚点，但文档里已经没有了",
                path=f"{SOURCES_DIR}/{unknown}",
            )
        )
    return findings


def prd_requirements(block: Mapping[str, Any]) -> dict[str, list[str]]:
    """从 PRD 机器块取 req_id → source_refs，用于反向核对。"""
    requirements: dict[str, list[str]] = {}
    items = block.get("requirements")
    if not isinstance(items, Sequence):
        return requirements
    for item in items:
        if not isinstance(item, dict):
            continue
        req_id = item.get("req_id")
        if not isinstance(req_id, str):
            continue
        raw = item.get("source_refs")
        refs = [ref for ref in raw if isinstance(ref, str)] if isinstance(raw, list) else []
        requirements[req_id] = refs
    return requirements


def _merge_terminal(
    start: str, coverage: dict[str, Any], known: dict[str, Any]
) -> tuple[str, str]:
    """顺着 merged 链条走到头：返回 (终点锚点, "ok" / "cycle" / "missing")。

    合并可以套娃（父章节 → 子章节 → 另一个同类章节），但必须走得到头，
    而且终点不能还是 pending —— 那只是把沉默挪了个位置。
    """
    seen: set[str] = set()
    current = start
    while True:
        if current in seen:
            return current, "cycle"
        seen.add(current)
        entry = coverage.get(current)
        if not isinstance(entry, dict) or entry.get("verdict") != "merged":
            return current, "ok"
        nxt = entry.get("target")
        if not isinstance(nxt, str) or nxt not in known:
            return "", "missing"
        current = nxt


def prd_undecided(block: Mapping[str, Any]) -> list[str]:
    """从 PRD 机器块取 undecided[] 的 id 列表，用于与账本的未决集合核对。"""
    items = block.get("undecided")
    if not isinstance(items, Sequence):
        return []
    return [
        item["id"]
        for item in items
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    ]


def check_prd(
    anchors: list[dict[str, Any]],
    coverage: dict[str, Any],
    requirements: Mapping[str, list[str]],
    undecided: Sequence[str] = (),
) -> list[dict[str, str]]:
    """双向核对：锚点→REQ 与 REQ→锚点都必须成立。

    单向会放过两种漏法：REQ 凭空长出来（没有来路），以及锚点被"归到某处"
    却没真的写进 PRD（去路是假的）。
    """
    findings: list[dict[str, str]] = []
    by_id = {anchor["id"]: anchor for anchor in anchors}
    claims: dict[str, list[str]] = {req_id: [] for req_id in requirements}

    for anchor in anchors:
        entry = coverage.get(anchor["id"])
        if not isinstance(entry, dict):
            continue
        verdict = entry.get("verdict")
        target = entry.get("target")
        if verdict == "prd":
            if not isinstance(target, str) or target not in requirements:
                findings.append(
                    _finding(
                        "E_SRC_TARGET_UNKNOWN",
                        f"target {target!r} 不在 PRD 的 requirements 里",
                        anchor=anchor,
                    )
                )
            else:
                claims[target].append(anchor["id"])
        elif verdict == "to_prd":
            findings.append(
                _finding(
                    "E_SRC_UNRESOLVED",
                    f"PRD 已存在，但这节还停在 to_prd（分组 {entry.get('group')}）",
                    anchor=anchor,
                )
            )
        elif verdict == "merged" and isinstance(target, str):
            if target not in by_id:
                continue  # 目标不存在由 check() 报，这里不重复
            terminal, why = _merge_terminal(anchor["id"], coverage, by_id)
            if why == "cycle":
                findings.append(
                    _finding(
                        "E_SRC_TARGET_UNKNOWN",
                        f"merged 链条成环（经过 {anchor['id']}）",
                        anchor=anchor,
                    )
                )
            elif why == "ok":
                final = coverage.get(terminal)
                if isinstance(final, dict) and final.get("verdict") == "pending":
                    findings.append(
                        _finding(
                            "E_SRC_TARGET_UNKNOWN",
                            f"merged 最终落在仍为 pending 的 {terminal}，等于没判定",
                            anchor=anchor,
                        )
                    )

    for req_id in sorted(requirements):
        refs = requirements[req_id]
        path = f"/requirements/{req_id}/source_refs"
        mine = claims.get(req_id, [])
        if not mine:
            findings.append(
                _finding(
                    "E_SRC_REQ_UNMAPPED",
                    f"{req_id} 在 PRD 里，但没有任何锚点认领它",
                    path=path,
                )
            )
        for ref in refs:
            if ref not in by_id:
                findings.append(
                    _finding(
                        "E_SRC_SOURCE_UNKNOWN",
                        f"{req_id} 的 source_refs 指向不存在的锚点 {ref}",
                        path=path,
                    )
                )
        for claim in mine:
            if claim not in refs:
                findings.append(
                    _finding(
                        "E_SRC_BACKREF_MISSING",
                        f"锚点 {claim} 判定为 prd 指向 {req_id}，但 {req_id} 没回指它",
                        anchor=by_id.get(claim),
                        path=path,
                    )
                )

    findings.extend(_check_undecided_set(anchors, coverage, undecided))
    return findings


def _check_undecided_set(
    anchors: list[dict[str, Any]],
    coverage: dict[str, Any],
    undecided: Sequence[str],
) -> list[dict[str, str]]:
    """未决集合必须严格相等：账本里判 undecided 的每一条，PRD 都要如实标注。"""
    findings: list[dict[str, str]] = []
    ledger: dict[str, str] = {}
    for anchor in anchors:
        entry = coverage.get(anchor["id"])
        if not isinstance(entry, dict) or entry.get("verdict") != "undecided":
            continue
        uids = entry.get("u_ids")
        if not isinstance(uids, list):
            continue
        for uid in uids:
            if isinstance(uid, str):
                ledger[uid] = anchor["id"]

    declared = {uid for uid in undecided if isinstance(uid, str)}
    for uid in sorted(set(ledger) - declared):
        findings.append(
            _finding(
                "E_SRC_UNDECIDED_DROPPED",
                f"{uid}（来自 {ledger[uid]}）没有写进 PRD 的 undecided[]",
                path=f"/undecided/{uid}",
            )
        )
    for uid in sorted(declared - set(ledger)):
        findings.append(
            _finding(
                "E_SRC_UNDECIDED_UNKNOWN",
                f"PRD 的 undecided[] 里有 {uid}，但账本没有对应的未决锚点",
                path=f"/undecided/{uid}",
            )
        )
    return findings


def check_project(directory: Path) -> list[dict[str, str]]:
    return check(project_anchors(directory), load_coverage(directory))


def check_all(root: Path) -> dict[str, list[dict[str, str]]]:
    return {
        directory.name: check_project(directory) for directory in project_dirs(root)
    }


def gate_findings(root: Path, block: Mapping[str, Any]) -> list[dict[str, str]]:
    """注册门禁：项目采用了 reqdiscuss，就必须把覆盖账本走通才能注册 PRD。

    没有 ``reqdiscuss/<project>/`` 的项目不受影响（那是"未采用"，不是"通过"）。
    """
    directories = project_dirs(root)
    if not directories:
        return []
    requirements = prd_requirements(block)
    undecided = prd_undecided(block)
    findings: list[dict[str, str]] = []
    for directory in directories:
        anchors = project_anchors(directory)
        coverage = load_coverage(directory)
        findings.extend(check(anchors, coverage))
        findings.extend(check_prd(anchors, coverage, requirements, undecided))
        # REQ-76 的条款层：只有项目写了 claims.json 才算采用（没有 = 未采用，不阻塞）。
        findings.extend(claims_check.gate(directory, requirements))
    return findings
