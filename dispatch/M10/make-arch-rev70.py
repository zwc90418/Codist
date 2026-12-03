"""ARCH rev70 候选收尾：补 doc_snapshot/doc_delta 两个模块并入 target_state。

用法：
  py -X utf8 dispatch/M10/make-arch-rev70.py --dry
  py -X utf8 dispatch/M10/make-arch-rev70.py --write
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from codist import arch_schema  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "dispatch" / "M10" / "ARCH-0001.rev70.md"
OUT = ROOT / "dispatch" / "M10" / "ARCH-0001.rev70.final.md"
CAP = "operator@2026-12-03T23:56+08:00:m10b-succession#arch-rev70"
NEW = [
    {"id": "doc_snapshot", "component": "review", "layer": "service", "status": "existing"},
    {"id": "doc_delta", "component": "review", "layer": "service", "status": "existing"},
    {"id": "doc_facts", "component": "review", "layer": "service", "status": "existing"},
    {"id": "doc_materials", "component": "review", "layer": "service", "status": "existing"},
    {"id": "doc_receipt_binding", "component": "review", "layer": "service", "status": "planned"},
]
NOTE_OLD = "## rev69 变更说明"
NOTE_NEW = "## rev70 变更说明"


def split_doc(text: str) -> tuple[str, str, str]:
    head, rest = text.split("```codist-arch\n", 1)
    body, tail = rest.split("\n```", 1)
    return head, body, tail


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    head, body, tail = split_doc(SRC.read_text(encoding="utf-8"))
    block = json.loads(body)
    print("revision", block.get("revision"), "modules", len(block["modules"]))
    ids = {m["id"] for m in block["modules"]}
    for item in NEW:
        if item["id"] not in ids:
            block["modules"].append(dict(item))
    flipped = []
    for row in block["modules"]:
        if row.get("status") == "planned" and (ROOT / "src" / "codist" / f"{row['id']}.py").is_file():
            row["status"] = "existing"
            flipped.append(row["id"])
    print("flipped planned->existing", flipped)
    ts = block.get("target_state")
    print("target_state type", type(ts).__name__)
    changed_ts = 0
    if isinstance(ts, list):
        for row in ts:
            if isinstance(row, dict) and row.get("id") in ("M10", "M10B"):
                mods = row.get("modules")
                if isinstance(mods, list):
                    for item in NEW:
                        if item["id"] not in mods:
                            mods.append(item["id"])
                            changed_ts += 1
                print("row", row.get("id"), "keys", sorted(row.keys()))
    elif isinstance(ts, dict):
        print("target_state keys", list(ts)[:8])
    print("target_state additions", changed_ts)
    if NOTE_OLD in head:
        head = head.replace(NOTE_OLD, NOTE_NEW, 1)
    block["confirmation"] = {
        "by": "supervisor",
        "at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "capability_ref": CAP,
        "reason": (
            "DRW-0056/T02 施工落盘 doc_snapshot（S4 单读会话）、doc_delta（S4 越跳证明）、"
            "doc_facts（无 I/O 的机器事实派生）、doc_materials（材料视图与跨图 pin）四个 service 模块；"
            "R42 独立调查认定“签发凭据所需事实被四处各校验一段”为反复漏检的根因，"
            "故预留 doc_receipt_binding（签发单一核算，planned）由 T02 收尾落地。"
            "不动 layers/层间边/ADR/技术选型/PRD pin/棘轮基线。"
        ),
    }
    digest = arch_schema.content_digest(block)
    text = head + "```codist-arch\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```" + tail
    print(json.dumps({"revision": block["revision"], "arch_hash": digest, "lines": len(text.splitlines())}))
    if not args.write:
        print("preview only; add --write")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    print("written", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
