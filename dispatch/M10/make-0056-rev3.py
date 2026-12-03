"""构造 DRW-0056 rev3 候选（repair）：新增 doc_facts.py 模块入册。

用法：py -X utf8 dispatch/M10/make-0056-rev3.py --write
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
OUT = ROOT / "dispatch" / "M10" / "DRW-0056.rev3.md"
CAP = "operator@2026-12-03T23:56+08:00:m10b-succession#DRW-0056-rev3"

TAIL_OLD = "施工验收复量并执行 `py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`，检查分层、无环及预算。"
TAIL_NEW = (
    TAIL_OLD
    + " rev3（R32 复审后，按独立调查 `dispatch/M10/investigation-0056-structural-result.md`）："
    "新增 `doc_facts.py` 承接 PRD 遗漏/影响面、ARCH 候选、里程碑 `to_state` 与计划投影（≤400，无 I/O）；"
    "`review_checks.py` 目标 ≤1460（保留门禁与编排），`review_store.py` 回落 ≤1202，`doc_snapshot` / `doc_delta` 按正常排版展开后仍 ≤400。"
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
    block["revision"] = 3
    t02 = next(t for t in block["tasks"] if t["task_id"] == "T02")
    t02["deliverables"].append({
        "id": "D-09",
        "kind": "artifact",
        "name": "src/codist/doc_facts.py",
        "shape": "机器事实派生：PRD 遗漏与影响面、ARCH 候选、里程碑 to_state、计划投影；只消费已验块与已验事件视图，无 I/O；≤400。",
        "req_refs": ["REQ-208"],
        "infrastructure": {
            "owner": "T02",
            "reason": "R32 复审的五条 P1 同源于「事实函数可绕过会话」；把取数权与判定权关进无 I/O 的独立模块。",
        },
    })
    decl = t02["declarations"]
    for bucket in ("writes", "created"):
        if "src/codist/doc_facts.py" not in decl[bucket]:
            decl[bucket].append("src/codist/doc_facts.py")
    if not any(row["path"] == "src/codist/doc_facts.py" for row in decl["modified"]):
        pass
    if TAIL_OLD in head:
        head = head.replace(TAIL_OLD, TAIL_NEW, 1)
    else:
        raise SystemExit("budget tail sentence not found")
    head = head.replace("# DRW-0056 rev2 候选", "# DRW-0056 rev3 候选", 1)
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
