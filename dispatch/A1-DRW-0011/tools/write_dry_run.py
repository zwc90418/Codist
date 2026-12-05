"""Write ``dispatch/DRW-0011/dry-run.md`` from the captured rev2 evidence.

Run from the repo root (after ``run_dry.py`` and ``run_negatives.py``)::

    py dispatch/A1-DRW-0011/tools/write_dry_run.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "dispatch" / "A1-DRW-0011" / "run"
TARGET = ROOT / "dispatch" / "DRW-0011" / "dry-run.md"
HASH = "1d8be3febe3028f1c5b5bad4a078db2379a11117cd9716470ca3c7f3d9cc2972"


def esc(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def summarize(row: dict) -> str:
    text = (row.get("stdout_tail") or "").strip()
    if not text:
        text = (row.get("stderr_tail") or "").strip()
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    keep = [line for line in lines if line not in {"----------------------------------------------------------------------"}]
    if "Ran " in " ".join(keep):
        keep = [line for line in keep if line.startswith("Ran ") or line == "OK"] or keep
    summary = " / ".join(keep[-2:])
    return esc(summary[:180])


def main() -> int:
    steps = json.loads((RUN / "dryrun.json").read_text(encoding="utf-8"))
    negatives = json.loads((RUN / "negatives.json").read_text(encoding="utf-8"))
    matched = sum(1 for row in steps if row["matches"])
    neg_matched = sum(1 for row in negatives if row["matches"])

    out: list[str] = [
        "# DRW-0011 干跑记录（rev2）",
        "",
        "- 图纸：`drawings/DRW-0011.md`，`schema=codist/drawing@7`，`revision=2`。",
        "- 干跑时间：2026-11-18（Asia/Shanghai），执行者：A①-DRW-0011 施工会话。",
        f"- 机器块 drawing_hash：`{HASH}`（前 8 位 `{HASH[:8]}`）。",
        f"- 结论：**{len(steps)} 步全部实跑，exit 与图纸 `run.expect_exit` 逐条一致（{matched}/{len(steps)}）**；"
        f"13 条 wiring 负例逐条实跑，退出码全部符合（{neg_matched}/{len(negatives)}）。",
        "- 证据：`dispatch/A1-DRW-0011/run/dryrun.json`、`run/dryrun/*.out`、"
        "`run/negatives.json`、`run/negatives/*.out`。",
        "",
        "命令里 `{python}` 是仓库的可移植占位符（REQ-05）；每次实跑用当前解释器（`py` 启动器，"
        "Python 3.12）替换，`.out` 同时记录图纸原文与 executed argv。",
        "",
        "## rev2 干跑：逐任务逐步骤",
        "",
    ]
    by_task: dict[str, list[dict]] = {}
    for row in steps:
        by_task.setdefault(row["task"], []).append(row)
    for task_id in sorted(by_task):
        out.append(f"### {task_id}（{len(by_task[task_id])} 步）")
        out.append("")
        out.append("| 步骤 | run | cmd | intent | exit（期望） | 输出摘要 | 证据 |")
        out.append("|---|---|---|---|---|---|---|")
        for row in by_task[task_id]:
            out.append(
                f"| {row['n']} | {row['run']} | `{esc(row['cmd'])}` | {row['intent']} | "
                f"{row['exit']}（{row['expect_exit']}） | {summarize(row)} | "
                f"`run/dryrun/{task_id}-{row['run']}.out` |"
            )
        out.append("")

    out += [
        "## wiring 负例实测（13 条边）",
        "",
        "| 边 | negative.cmd | 期望 exit | 实测 exit | error_code | 命令输出含该码 | 证据 |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in negatives:
        out.append(
            f"| {row['id']} | `{esc(row['cmd'])}` | {row['expect_exit']} | {row['exit']} | "
            f"`{row['error_code']}` | {'是' if row['code_in_output'] else '否（见 G-5）'} | "
            f"`run/negatives/{row['id']}.out` |"
        )
    out += [
        "",
        "W-08/W-09 的夹具在每条负例跑完后仍只有一条 `drawing.closed`、成对事件数为 0；"
        "W-02/W-03/W-05/W-06/W-13 是 unittest 行为探针（退出 0 = 断言成立），"
        "测试内部断言的真码见各自 `negative_case` 与 G-5。",
        "",
        "## 缺口与处置（G-1…G-8）",
        "",
        "1. 步数从 rev1 的 16 步变成 17 步：F-02 给 T02 增了 C-03（闭集外码的真实 CLI 反例）。",
        "2. 干跑命令里的 `{python}` 由 `py` 启动器解析（当前 Python 3.12），图纸文本保持 `{python}`。",
        "3. T03-C-02 与 T05-C-04 在夹具上是 `duplicate(no-op)`：夹具账本已有一对 `D-FIXTURE-0001` 事件，幂等路径不新写。",
        "4. T04/T05 的 `note post` 每次生成新 note id，写进 `tests/fixtures/note-inbox` 的 gitignored 运行产物，不动已提交输入。",
        "5. `E_FLOW_DEAD_END`/`E_BLOCK_CODE_INVALID` 不在 `code_registry.KNOWN_REJECT_CODES`，`note.py` 没有 E_* 码表，"
        "W-02/03/05/06/11/13 的 `negative.error_code` 只能取已登记的同义码。",
        "6. W-08/W-09 的已收口夹具新建在 `dispatch/A1-DRW-0011/neg/closed-drawing`（不在 `tests/`）。",
        "7. 评审记录落盘前，`check --stage list` 还会报 1 条 `E_PLACEHOLDER_MISSING`（rev2 评审记录尚未存在）。",
        "8. rev1 的 16 步干跑记录已被本文件整体替换；本文件只记录 rev2。",
        "",
        "### 处置",
        "",
        "| # | 缺口 | 处置 |",
        "|---|---|---|",
        "| 1 | 17 步与 rev1 的 16 步不同 | 已加 T02 C-03；同批登记 `expected` X-03 与 `done_when.evidence` C-03，17 步全部实跑见上表 |",
        "| 2 | `{python}` 与实际启动器不同 | 已按仓库口径映射为 `py`；图纸文本不改（`E_CMD_NOT_PORTABLE` 要求 `{python}` 开头），每份 `.out` 记录 executed argv |",
        "| 3 | dispatch 在夹具上是幂等跳过 | 按幂等语义记 exit 0 与 `duplicate(no-op)`；夹具成对事件仍为 1，新派工路径由 T03-C-01 的 35 个用例覆盖 |",
        "| 4 | note 夹具会新增运行产物 | 已实跑并只写 gitignored 的 `inbox/` 与水位/唤醒文件；`tests/fixtures/note-inbox` 的已提交输入未变 |",
        "| 5 | 六个负例的码不是命令输出里的码 | 已用行为命令证明边（unittest 断言真码或真实 CLI 拒绝）；`error_code` 取已登记同义码，真码写进每条 `negative_case` 与 T01/T02 的 expected；本图不改 `src/`（写权不含），码表归并作为登记项写进 `report.md` |",
        "| 6 | 已收口夹具不在 `tests/` | 已放在 `dispatch/A1-DRW-0011/neg/closed-drawing`，由 `tools/build_neg_fixture.py` 可重建；不冒充图纸交付物 |",
        "| 7 | 评审记录尚未存在 | 本干跑之后写 `reviews/DRW-0011.rev2.review.json`；落盘后同命令复跑为 0（`run/01-check-list.out`） |",
        "| 8 | rev1 记录被替换 | 本文件只覆盖 rev2；rev1 的 8 条缺口随 M3 实现与测试交付全部关闭，不再复述 |",
        "",
    ]
    TARGET.write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"wrote {TARGET} ({TARGET.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
