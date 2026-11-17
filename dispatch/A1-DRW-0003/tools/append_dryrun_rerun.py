"""追加 rev17 干跑补记（T05/C-01 外部测试修复后的复跑）。"""
from __future__ import annotations

from pathlib import Path

TARGET = Path(__file__).resolve().parents[3] / "dispatch" / "DRW-0003" / "dry-run.md"


def main() -> int:
    lines = [
        "",
        "## rev17 干跑补记（T05/C-01 复跑）",
        "",
        "- `T05/C-01` 在 19:43 之后复跑 **exit=0**：`tests.test_manual_milestone` + "
        "`tests.test_contract_checklist` 共 56 条 OK。先前 exit=1 是外部 worker 尚未修正 "
        "`test_drawing_0001_has_no_checklist_and_is_not_judged` 的 `@7 do` 清理；该测试已在 "
        "19:43:36 被外部修正（不在本图写边界）。原始失败输出保留在 `T05-C-01.out`，复跑输出在 "
        "`T05-C-01.rerun.out`。",
        "- `T07/C-04` 仍是外部漂移下的 `3018 tests / 62F / 5E`，未重跑（全量套件会重写 "
        "`docs/PROGRESS.md`，且并发 worker 正在改 `DRW-0001`/`DRW-0002`/`OWNERS`）。",
        "- `T07/C-06`、`T07/C-07` 仍未在真仓跑：C-07 会写 `milestone.closed`，两者留到 `%TEMP%` 副本。",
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
