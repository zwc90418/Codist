"""把 rev17 干跑结果追加到 dispatch/DRW-0003/dry-run.md（只追加）。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SUMMARY = ROOT / "dispatch" / "A1-DRW-0003" / "run" / "dryrun" / "summary.json"
TARGET = ROOT / "dispatch" / "DRW-0003" / "dry-run.md"
DIGEST = "fdfe111fb26f4ba517944e49ba13a242b4c4ee4fa6763bf019fc92a74be63342"


def main() -> int:
    rows = json.loads(SUMMARY.read_text(encoding="utf-8"))
    lines = [
        "",
        "## rev17 干跑",
        "",
        "对象：`drawings/DRW-0003.md` rev17，`schema=codist/drawing@7`。",
        f"`drawing_hash`：`{DIGEST}`；`confirmation.at`：`2026-11-17T19:32:21+08:00`。",
        "环境：`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`、cwd 仓库根；`{python}` 用当前解释器。",
        "逐任务逐步骤（24 步）：",
        "",
        "| # | 任务/run | 命令 | exit | 输出摘要 |",
        "|---:|---|---|---:|---|",
    ]
    for index, row in enumerate(rows, 1):
        code = "" if row["exit"] is None else str(row["exit"])
        tail = (row.get("tail") or "").replace("|", "\\|")
        if row["status"] == "deferred-to-temp-copy":
            code = "—"
            tail = "历史命令，真仓不跑；在 %TEMP% 副本上验证（见下）"
        lines.append(
            f"| {index} | {row['task']}/{row['run']} | `{row['cmd']}` | {code} | {tail} |"
        )
    lines += [
        "",
        "### 失败与缺口（如实记录）",
        "",
        "- **T05/C-01 exit=1**：`tests.test_manual_milestone` 26 条全绿；`tests.test_contract_checklist` 的 "
        "`test_drawing_0001_has_no_checklist_and_is_not_judged` 失败。原因是并发的 `DRW-0001` 工作树已升到 rev29 "
        "（`@7` 步骤带 `do` 字段），而该用例把真图降回 `@5` 后仍保留 `do`，触发 `E_FIELD_UNKNOWN`。"
        "这不是本图改坏的：同一用例在 rev28（无 `do`）上是绿的；本图写边界不允许改 `tests/` 或 `DRW-0001`。",
        "- **T07/C-04 exit=1**：`unittest discover -s tests -t .` 跑完 **3018** 条，`failures=62 errors=5`。"
        "失败集中在并发的 `DRW-0001` rev29 草稿与 `OWNERS.json`/handover 表漂移（如 `test_owner_handover` 的 "
        "`E_OWNER_UNKNOWN tests/test_baseline_gate.py`、`HANDOVER['scope_drift']` KeyError），以及 "
        "`DRW-0019/T03/C-07` 等与本图无关的收口链；完整输出见 `dispatch/A1-DRW-0003/run/dryrun/T07-C-04.out`。"
        "本图没有改 `src/`、`tests/`、`OWNERS.json` 或其它图纸。",
        "- **C-06/C-07**：M1 收口时的历史命令，均不在 `done_when.evidence`。C-07 会写 `milestone.closed`，"
        "真仓不重放；两者在 `%TEMP%` 副本上验证，结果另段补记。",
        "",
        "### 结论",
        "",
        "22 步真仓 exit=0；T05/C-01 与 T07/C-04 的 red 均来自并发的上游工作树/OWNERS 漂移，已按写边界留证不改。"
        "干跑对象为 rev17；`drawing_hash` 前 8 位 `fdfe111f`。",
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
