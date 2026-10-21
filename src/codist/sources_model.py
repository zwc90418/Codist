"""L0 覆盖检查：reqdiscuss 里的每个章节都必须有一个显式判定。

理念是"不允许沉默"：章节集合由本模块机械数出来，agent 只能逐条判定；
少填、填 pending、或者填了不存在的锚点，都是错误。

只读、不取墙钟；判定账本由人工维护，本模块不猜。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SOURCES_DIR = "reqdiscuss"
COVERAGE_NAME = "coverage.json"
COVERAGE_SCHEMA = "codist/source-coverage@1"
HEADING = re.compile(r"^(?P<level>#{2,4})\s+(?P<title>\S.*?)\s*$")

VERDICTS = frozenset({"prd", "merged", "out_of_scope", "undecided", "pending"})
NEEDS_TARGET = frozenset({"prd", "merged"})


class SourcesError(ValueError):
    """锚点或判定账本不可用。"""


def project_dirs(root: Path) -> list[Path]:
    base = root / SOURCES_DIR
    if not base.is_dir():
        return []
    return sorted(path for path in base.iterdir() if path.is_dir())


def document_anchors(path: Path) -> list[dict[str, Any]]:
    """按文档顺序切出章节锚点；围栏内的内容不算章节。"""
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
                "id": f"{path.stem}#{len(anchors) + 1:02d}",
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
        anchors.extend(document_anchors(path))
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


def _finding(code: str, anchor: dict[str, Any], message: str) -> dict[str, str]:
    return {
        "code": code,
        "anchor": anchor["id"],
        "file": anchor["file"],
        "line": str(anchor["line"]),
        "message": message,
    }


def _check_entry(anchor: dict[str, Any], entry: Any) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    if not isinstance(entry, dict):
        return [_finding("E_SRC_NO_DISPOSITION", anchor, "该章节没有判定")]
    verdict = entry.get("verdict")
    if verdict is None or verdict == "pending":
        findings.append(_finding("E_SRC_NO_DISPOSITION", anchor, "判定仍是 pending"))
        return findings
    if verdict not in VERDICTS:
        findings.append(_finding("E_SRC_BAD_VERDICT", anchor, f"未知判定：{verdict}"))
        return findings
    if verdict in NEEDS_TARGET and not entry.get("target"):
        findings.append(_finding("E_SRC_NO_TARGET", anchor, f"{verdict} 必须给 target"))
    if verdict == "out_of_scope" and not entry.get("reason"):
        findings.append(_finding("E_SRC_NO_REASON", anchor, "不做必须给理由"))
    if verdict == "undecided" and not entry.get("owner"):
        findings.append(_finding("E_SRC_NO_OWNER", anchor, "未决必须给负责人"))
    title = entry.get("title")
    if isinstance(title, str) and title != anchor["title"]:
        findings.append(
            _finding("E_SRC_TITLE_DRIFT", anchor, "标题变了，判定需要重做")
        )
    return findings


def check(anchors: list[dict[str, Any]], coverage: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    known = {anchor["id"] for anchor in anchors}
    for anchor in anchors:
        findings.extend(_check_entry(anchor, coverage.get(anchor["id"])))
    for unknown in sorted(set(coverage) - known):
        findings.append(
            {
                "code": "E_SRC_UNKNOWN_ANCHOR",
                "anchor": unknown,
                "file": "",
                "line": "",
                "message": "账本里有这个锚点，但文档里已经没有了",
            }
        )
    return findings


def check_project(directory: Path) -> list[dict[str, str]]:
    return check(project_anchors(directory), load_coverage(directory))


def check_all(root: Path) -> dict[str, list[dict[str, str]]]:
    return {
        directory.name: check_project(directory) for directory in project_dirs(root)
    }
