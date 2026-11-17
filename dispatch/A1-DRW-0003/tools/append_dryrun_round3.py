"""R17-05 更正 + 第三轮 hash。"""
from __future__ import annotations

from pathlib import Path

TARGET = Path(__file__).resolve().parents[3] / "dispatch" / "DRW-0003" / "dry-run.md"
DIGEST = "26e4bb027e43bf5f6b2b85424c585b10edbdf6acf8c0456df41e153824db00cb"


def main() -> int:
    lines = [
        "",
        "## rev17 第三轮：干跑更正",
        "",
        "- 旧 `T07/C-04` 的 `3018 tests / 62F / 5E` **包含**本图 rev17 的 `E_PLACEHOLDER_MISSING`"
        "（`run/dryrun/T07-C-04.out:744`）；此前“全部外部漂移”的归因作废。",
        "- 评审记录落地后，在固定输入副本重跑全量，逐项列出外部失败；未完成前不声称全绿。",
        "- `T07/C-06`、`T07/C-07` 在 `%TEMP%` 副本补跑，结果另段记录；`T07/C-08` 需先注册/评审记录，"
        "也在副本上验证 full 幂等。",
        "- 机器块第三轮 `drawing_hash` 更新为 `26e4bb02…`；EP-03/W-14 已移除，EP-04 改回 `--stage full`。",
        "",
        f"rev17 / {DIGEST[:8]}",
        "",
    ]
    with TARGET.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print(TARGET)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
