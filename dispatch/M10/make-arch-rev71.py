"""ARCH rev71 候选：把 doc_receipt_binding 由 planned 转 existing（T02 已受理）。

用法：
  py -X utf8 dispatch/M10/make-arch-rev71.py --write
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "arch" / "ARCH-0001.md"
OUT = ROOT / "dispatch" / "M10" / "ARCH-0001.rev71.md"
CAP = "operator@2026-12-03T23:56+08:00:m10b-succession#arch-rev71"
AT = "2026-12-03T19:45:00-05:00"
NOTE = """## rev71 变更说明（doc_receipt_binding 转正）

> 触发：DRW-0056/T02 受理（`astra-r51` pass，P0/P1/P2 = 0/0/0，F1–F10 全 10/10）。
> `doc_receipt_binding.py` 已在 T02 收尾落地并在 ARCH rev70 预登记为 planned；按工作树事实转 existing。
> 不动 layers、层间边、ADR、技术选型、PRD pin 与棘轮基线。

"""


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
    print("from revision", block.get("revision"), "modules", len(block["modules"]))
    for row in block["modules"]:
        if row.get("id") == "doc_receipt_binding" and row.get("status") != "existing":
            row["status"] = "existing"
            print("flipped doc_receipt_binding -> existing")
    block["revision"] = 71
    block["confirmation"] = {
        "by": "supervisor",
        "at": AT,
        "capability_ref": CAP,
        "reason": ("DRW-0056/T02 受理后把 doc_receipt_binding（签发读取凭据的单一核算）由 planned 转 existing；"
                   "该模块已在 rev70 预登记并在 T02 收尾落地，astra-r51 评审 pass。"
                   "不动 layers/层间边/ADR/技术选型/PRD pin/棘轮基线。"),
    }
    marker = "# ARCH-0001\n\n"
    if marker not in head:
        raise SystemExit("unexpected head: missing '# ARCH-0001'")
    new_head = head.replace(marker, marker + NOTE, 1)
    text = new_head + "```codist-arch\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```" + tail
    print("new revision", block["revision"], "modules", len(block["modules"]), "bytes", len(text.encode()))
    if args.write:
        OUT.write_text(text, encoding="utf-8", newline="\n")
        print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
