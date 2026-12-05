"""最终干跑状态：把副本收据的位置写清，保证之后不再追加本文件。"""
from __future__ import annotations

from pathlib import Path

TARGET = Path(__file__).resolve().parents[3] / "dispatch" / "DRW-0003" / "dry-run.md"
DIGEST = "3f0cdfaffeb411e793c2d1b5a02dd2470a3e62425743da5185937335cb4a43d5"


def main() -> int:
    lines = [
        "",
        "## rev17 最终干跑状态（第六轮评审前）",
        "",
        f"- 机器块经 r1–r6 修复后稳定在 `drawing_hash={DIGEST}`；步骤 26、交付物 24、wiring 13。",
        "- 第二轮快速干跑 21 项 exit=0（`run/dryrun2/summary.json`）；`T02/C-04` 与 T07/C-01 同命令，"
        "首轮 `run/dryrun/T07-C-01.out` exit=0。",
        "- `T07/C-04` 全量、`T07/C-06`、`T07/C-07`、`T07/C-08` 的收据在评审记录落地后的 `%TEMP%` 副本"
        " self-check 中生成，落在 `dispatch/A1-DRW-0003/run/full/*.out`；**本文件之后不再追加**，"
        "以保持 `confirmation.at` 晚于本文件 mtime。",
        "- codex r6 结论 `pass-with-notes`、`FINDINGS: 0`，见 `dispatch/A1-DRW-0003/codex-r6.md`；"
        "后置条件是全量复跑与 C-06/C-07/C-08 收据（报告与 receipt 引用 `run/full/`）。",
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
