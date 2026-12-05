"""按 rev2 候选块重写 `reviews/DRW-0024.rev2.placeholder.json`（哈希 + 准确的 reason）。

占位记录本身是合法的评审债载体（`codist/placeholder@1`），但它的 `artifact.hash` 必须等于
候选图纸的 `drawing_hash`，否则 `E_PLACEHOLDER_SHAPE`。旧文件的两个文本字段是 PowerShell
按错编码写坏的（双重编码乱码），本脚本一并重写。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import declarations  # noqa: E402
from codist.review_placeholder import make_placeholder  # noqa: E402

BLOCK = ROOT / "dispatch/M8/M8B/DRW-0024.rev2.block.json"
RECORD = ROOT / "reviews/DRW-0024.rev2.placeholder.json"
AT = "2026-11-24T10:45:00+08:00"

REASON = (
    "M8b 图纸 rev2：不是新增范围，而是把「图上写的」对齐「实际发生的」——重钉 ARCH rev31、"
    "回登 T01–T05 的真实写集、删掉 domain→service 的假消费边（改挂 EP-02.consumes）、"
    "把纪律契约 codist/discipline@1 写进 T02 的 shape。范围与验收条款"
    "（AC-18/19/20/21/23/24/25/184/185/192）一字未改，因此按 REQ-64 走占位 + 到期评审；"
    "正式图纸评审与 DRW-0023 一起在 M8 收口批补（due 2026-12-31）。"
)


def main() -> int:
    block = json.loads(BLOCK.read_text(encoding="utf-8"))
    digest = declarations.drawing_hash({k: v for k, v in block.items() if k != "confirmation"})
    record = make_placeholder("drawing", block["drawing_id"], block["revision"], digest,
                              reason=REASON, target_milestone=block["milestone"],
                              created_by="supervisor", at=AT)
    RECORD.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"record": RECORD.relative_to(ROOT).as_posix(), "rev": block["revision"],
                      "hash": digest}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
