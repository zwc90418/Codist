"""按 rev3 候选块重写 `reviews/DRW-0024.rev3.placeholder.json`（模板生成 + 准确的 reason）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import declarations  # noqa: E402
from codist.review_placeholder import make_placeholder  # noqa: E402

BLOCK = ROOT / "dispatch/M8/M8B/DRW-0024.rev3.block.json"
RECORD = ROOT / "reviews/DRW-0024.rev3.placeholder.json"
AT = "2026-11-24T12:05:00+08:00"

REASON = (
    "M8b 图纸 rev3：只把钉子从 ARCH rev30 推到 rev31（rev31 是收口批：最后 3 个模块转正 + 整份棘轮基线"
    "按实测重冻 + 删掉全部 approval/due）。范围、任务、声明、消费边与 rev2 一字不差。"
    "rev2 本身是「重钉 rev30 + 28 条声明回登 + 假消费边改挂 EP-02 + 纪律契约写进 T02 shape」，"
    "已由工具验证过；它与 rev3 的差别只有 ARCH 头。正式图纸评审与 DRW-0023 一起在 M8 收口批补"
    "（due 2026-12-31）。"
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
