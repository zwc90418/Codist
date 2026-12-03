"""构造 DRW-0056 rev4 候选（repair）：新增 doc_materials.py 材料子模块。

用法：py -X utf8 dispatch/M10/make-0056-rev4.py --write
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from codist.declarations import drawing_hash  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "drawings" / "DRW-0056.md"
OUT = ROOT / "dispatch" / "M10" / "DRW-0056.rev4.md"
CAP = "operator@2026-12-03T23:56+08:00:m10b-succession#DRW-0056-rev4"

TAIL_OLD = "`review_checks.py` 目标 ≤1460（保留门禁与编排），`review_store.py` 回落 ≤1202，`doc_snapshot` / `doc_delta` 按正常排版展开后仍 ≤400。"
TAIL_NEW = (
    "`review_checks.py` 目标 ≤1460（保留门禁与编排），`review_store.py` 回落 ≤1202，`doc_snapshot` / `doc_delta` 按正常排版展开后仍 ≤400。"
    " rev4（R33 阻塞后）：按实测 642 行把材料解析（图纸候选/归档、上游摘录、跨图 pin）拆到新 `doc_materials.py`（≤400），"
    "区间索引器随之下沉；`review_checks.py` 的上限按硬锚 1817 执行（不再要求 1460），四个新模块均 ≤400、零语句分号。"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    text = SRC.read_text(encoding="utf-8")
    head, rest = text.split("```codist-drawing\n", 1)
    body, tail = rest.split("\n```", 1)
    block = json.loads(body)
    block.pop("confirmation", None)
    block["revision"] = 4
    t02 = next(t for t in block["tasks"] if t["task_id"] == "T02")
    t02["deliverables"].append({
        "id": "D-10",
        "kind": "artifact",
        "name": "src/codist/doc_materials.py",
        "shape": "材料视图：图纸候选/归档解析、上游摘录、跨图 pin、正文区间索引；只收已读字节，无 I/O；≤400。",
        "req_refs": ["REQ-208"],
        "infrastructure": {
            "owner": "T02",
            "reason": "实测 doc_snapshot 642 行超硬顶；材料视图与读会话分离后两者均 ≤400，且索引器得以正常排版展开。",
        },
    })
    decl = t02["declarations"]
    for bucket in ("writes", "created"):
        if "src/codist/doc_materials.py" not in decl[bucket]:
            decl[bucket].append("src/codist/doc_materials.py")
    if TAIL_OLD in head:
        head = head.replace(TAIL_OLD, TAIL_NEW, 1)
    else:
        raise SystemExit("budget tail sentence not found")
    head = head.replace("# DRW-0056 rev3 候选", "# DRW-0056 rev4 候选", 1)
    block["confirmation"] = {
        "by": "supervisor",
        "at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "capability_ref": CAP,
        "drawing_hash": drawing_hash(block),
    }
    out = head + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```" + tail
    print(json.dumps({"revision": block["revision"], "hash": block["confirmation"]["drawing_hash"],
                      "lines": len(out.splitlines())}, ensure_ascii=False))
    if not args.write:
        print("preview only")
        return 0
    OUT.write_text(out, encoding="utf-8", newline="\n")
    print("written", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
