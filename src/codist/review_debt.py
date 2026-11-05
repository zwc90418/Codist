"""历史评审债务 `reviews/REVIEW-DEBT.json`（REQ-100 / AC-123）。

M1–M3 注册的 12 张图纸与 ARCH 从未过评审（只有 ``PRD-0001`` rev17 有一次人工评审记录）。
这份清单把那些「欠着的评审」登记成**可枚举**条目：每条给 owner 与到期，由 M5 补审；
清单本身要能被机器读出条数，**不许靠"没人记得"清账**。

形状（``codist/review-debt@1``）::

    {"schema": "codist/review-debt@1",
     "owner": "supervisor", "updated_at": "<ISO-8601 带时区>", "note": "…",
     "items": [{"artifact": {"kind","id","rev","hash"},
                "status": "placeholder"|"unreviewed"|"reviewed",
                "owner": "supervisor", "due": "2026-12-31",
                "target_milestone": "M5", "reason": "…"}]}

三条机器判据：

1. 形状合法（:data:`ITEM_KEYS` 全在、``due`` 是可解析日期、``status`` 在闭集里）；
2. 条目指向**真实存在**的已注册制品（drawing / prd / arch / milestones）；
3. 覆盖：每张已注册图纸都要有一条、且至少各有一条 PRD 与 ARCH 条目
   （``E_REVIEW_DEBT_COVERAGE``）——否则就是"悄悄把债务删了"。
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any, Iterable

from .arch_schema import parse as parse_arch
from .drawing_parse import parse_document as parse_drawing

SCHEMA = "codist/review-debt@1"
PATH = Path("reviews") / "REVIEW-DEBT.json"
KINDS = ("prd", "arch", "milestones", "drawing")
STATUSES = frozenset({"placeholder", "unreviewed", "reviewed"})
ITEM_KEYS = frozenset(
    {"artifact", "status", "owner", "due", "target_milestone", "reason"}
)
ARTIFACT_KEYS = frozenset({"kind", "id", "rev", "hash"})


def finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}


def load(root: str | Path) -> dict[str, Any] | None:
    path = Path(root) / PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None


def rows(root: str | Path) -> list[dict[str, Any]]:
    """可枚举的债务行；没有清单时返回空列表（不是"已清账"）。"""
    document = load(root)
    items = document.get("items") if isinstance(document, dict) else None
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def outstanding(root: str | Path) -> list[dict[str, Any]]:
    return [row for row in rows(root) if row.get("status") in ("placeholder", "unreviewed")]


def known_artifacts(root: str | Path) -> dict[str, set[tuple[str, int]]]:
    """按 kind 收集真实存在的 ``(id, rev)``：PRD registry、图纸正文、ARCH 事件。"""
    root = Path(root)
    known: dict[str, set[tuple[str, int]]] = {kind: set() for kind in KINDS}
    registry = root / "prd" / "REGISTRY.json"
    try:
        entries = json.loads(registry.read_text(encoding="utf-8")).get("entries") or []
    except (OSError, ValueError, UnicodeError, AttributeError):
        entries = []
    for entry in entries:
        if isinstance(entry, dict) and isinstance(entry.get("prd_id"), str):
            revision = entry.get("revision")
            if isinstance(revision, int) and not isinstance(revision, bool):
                known["prd"].add((entry["prd_id"], revision))
    for path in sorted((root / "drawings").glob("*.md")):
        try:
            block, findings = parse_drawing(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
        if block is None or findings:
            continue
        drawing_id, revision = block.get("drawing_id"), block.get("revision")
        if isinstance(drawing_id, str) and isinstance(revision, int):
            known["drawing"].add((drawing_id, revision))
    try:
        from .ledger_store import events as read_events
        raw_events = read_events(root)
    except Exception:  # noqa: BLE001 - 账本读不了时 arch 条目按"未知"处理
        raw_events = []
    for event in raw_events:
        payload = event.get("payload") if isinstance(event, dict) else None
        if not isinstance(payload, dict):
            continue
        if event.get("type") == "arch.registered":
            arch_id, revision = payload.get("arch_id"), payload.get("revision")
            if isinstance(arch_id, str) and isinstance(revision, int):
                known["arch"].add((arch_id, revision))
        elif event.get("type") == "drawing.validated":
            # 历史 revision 也是真实制品：图纸升版后，旧版本的债务条目仍然成立。
            drawing_id, revision = payload.get("drawing_id"), payload.get("revision")
            if isinstance(drawing_id, str) and isinstance(revision, int):
                known["drawing"].add((drawing_id, revision))
    for path in sorted((root / "arch").glob("ARCH-*.md")):
        try:
            block, findings = parse_arch(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
        if block is None or findings:
            continue
        arch_id, revision = block.get("arch_id"), block.get("revision")
        if isinstance(arch_id, str) and isinstance(revision, int):
            known["arch"].add((arch_id, revision))
    return known


def _parse_date(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def validate(
    root: str | Path, document: Any, *, known: dict[str, set[tuple[str, int]]] | None = None
) -> list[dict[str, str]]:
    """形状 + 引用 + 覆盖三项；返回 findings（空 = 可交）。"""
    findings: list[dict[str, str]] = []
    if not isinstance(document, dict):
        return [finding("E_REVIEW_DEBT_SHAPE", "/", f"{PATH.as_posix()} 缺失或不是 JSON 对象")]
    if document.get("schema") != SCHEMA:
        findings.append(finding("E_REVIEW_DEBT_SHAPE", "/schema", f"schema 必须是 {SCHEMA}"))
    for key in ("owner", "updated_at", "items"):
        if key not in document:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"/{key}", f"缺少 {key}"))
    if not isinstance(document.get("owner"), str) or not document["owner"].strip():
        findings.append(finding("E_REVIEW_DEBT_SHAPE", "/owner", "owner 必须是非空字符串"))
    items = document.get("items")
    if not isinstance(items, list) or not items:
        findings.append(finding(
            "E_REVIEW_DEBT_COVERAGE", "/items",
            "items 必须是非空数组：没有清单不能声称已清账",
        ))
        return findings
    known = known if known is not None else known_artifacts(root)
    covered: dict[str, set[str]] = {kind: set() for kind in KINDS}
    for index, item in enumerate(items):
        path = f"/items/{index}"
        if not isinstance(item, dict):
            findings.append(finding("E_REVIEW_DEBT_SHAPE", path, "债务条目必须是对象"))
            continue
        missing = sorted(ITEM_KEYS - set(item))
        extra = sorted(set(item) - ITEM_KEYS)
        if missing or extra:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", path,
                                    f"字段不匹配：缺 {missing}，多 {extra}"))
        status = item.get("status")
        if not isinstance(status, str) or status not in STATUSES:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/status",
                                    f"status 必须是 {sorted(STATUSES)} 之一"))
        if not _parse_date(item.get("due")):
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/due",
                                    "due 必须是 YYYY-MM-DD 形式的日期"))
        for key in ("owner", "reason", "target_milestone"):
            value = item.get(key)
            if not isinstance(value, str) or not value.strip():
                findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/{key}",
                                        f"{key} 必须是非空字符串"))
        artifact = item.get("artifact")
        if not isinstance(artifact, dict) or set(artifact) != ARTIFACT_KEYS:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/artifact",
                                    f"artifact 必须恰好是 {sorted(ARTIFACT_KEYS)}"))
            continue
        kind = artifact.get("kind")
        if kind not in KINDS:
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/artifact/kind",
                                    f"kind 必须是 {list(KINDS)} 之一"))
            continue
        artifact_id, revision = artifact.get("id"), artifact.get("rev")
        if not isinstance(artifact_id, str) or not isinstance(revision, int) or isinstance(revision, bool):
            findings.append(finding("E_REVIEW_DEBT_SHAPE", f"{path}/artifact",
                                    "artifact 的 id 必须是字符串、rev 必须是整数"))
            continue
        if (artifact_id, revision) not in known[kind]:
            findings.append(finding(
                "E_REVIEW_DEBT_UNKNOWN", f"{path}/artifact",
                f"{kind} {artifact_id} rev{revision} 不是已注册制品",
            ))
            continue
        covered[kind].add(artifact_id)
    for kind in ("prd", "arch"):
        if not covered[kind]:
            findings.append(finding(
                "E_REVIEW_DEBT_COVERAGE", "/items",
                f"清单里没有 {kind} 条目：历史评审债务不能不登记就消失",
            ))
    for drawing_id, _revision in sorted(known["drawing"]):
        if drawing_id not in covered["drawing"]:
            findings.append(finding(
                "E_REVIEW_DEBT_COVERAGE", "/items",
                f"已注册图纸 {drawing_id} 不在债务清单里：要么登记债务，要么写明已评审",
            ))
    return findings


def check(root: str | Path) -> list[dict[str, str]]:
    return validate(root, load(root))


def _rows_for_cli(root: str | Path) -> Iterable[dict[str, Any]]:
    for row in sorted(
        rows(root),
        key=lambda item: (
            str((item.get("artifact") or {}).get("kind")),
            str((item.get("artifact") or {}).get("id")),
            int((item.get("artifact") or {}).get("rev") or 0),
        ),
    ):
        artifact = row.get("artifact") or {}
        yield {
            "kind": artifact.get("kind"),
            "id": artifact.get("id"),
            "rev": artifact.get("rev"),
            "status": row.get("status"),
            "owner": row.get("owner"),
            "due": row.get("due"),
            "milestone": row.get("target_milestone"),
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.review_debt",
                                     description="历史评审债务清单")
    parser.add_argument("command", choices=("list", "check"))
    parser.add_argument("--root", default=".")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if args.command == "list":
        table = list(_rows_for_cli(args.root))
        if args.json:
            print(json.dumps(table, ensure_ascii=False, indent=2))
            return 0
        for row in table:
            print(f"{row['kind']}\t{row['id']}\trev{row['rev']}\t{row['status']}\t"
                  f"{row['owner']}\t{row['due']}\t{row['milestone']}")
        print(f"共 {len(table)} 条，其中未清 {len(outstanding(args.root))} 条")
        return 0
    findings = check(args.root)
    if args.json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print(f"{item['code']} {item['path']}: {item['message']}")
        if not findings:
            print(f"评审债务清单可用：{len(rows(args.root))} 条，未清 {len(outstanding(args.root))} 条")
    return 0 if not findings else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
