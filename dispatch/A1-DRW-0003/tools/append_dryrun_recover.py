"""追加对外部回滚的恢复说明（最后一段；之后只写 confirmation，不再改本文件）。"""
from __future__ import annotations

from pathlib import Path

TARGET = Path(__file__).resolve().parents[3] / "dispatch" / "DRW-0003" / "dry-run.md"


def main() -> int:
    lines = [
        "",
        "## rev17 干跑补记 2（外部并发回滚的恢复）",
        "",
        "- 19:40:42 另一个并发写者把 `drawings/DRW-0003.md` 回滚成 rev16；本图已从 rev16 重新生成 rev17，"
        "机器块内容与 `drawing_hash` 仍为 `fdfe111fb26f4ba517944e49ba13a242b4c4ee4fa6763bf019fc92a74be63342`。",
        "- 上一节写的 `confirmation.at=19:32:21` 已作废；最终 `confirmation.at` 取机器块里的值，"
        "并保证晚于本文件 mtime。",
        "- `T05/C-01` 复跑仍 exit=0（56 tests OK）；`T07/C-04` 的外部漂移 red 与 C-06/C-07 的隔离副本安排不变。",
        "",
        "rev17 / fdfe111f",
        "",
    ]
    with TARGET.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print(TARGET)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
