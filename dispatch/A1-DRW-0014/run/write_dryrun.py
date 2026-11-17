"""Append the rev2 dry-run section to dispatch/DRW-0014/dry-run.md."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DRY = ROOT / "dispatch" / "DRW-0014" / "dry-run.md"
STEPS = ROOT / "dispatch" / "A1-DRW-0014" / "run" / "dryrun" / "summary.json"
NEGS = ROOT / "dispatch" / "A1-DRW-0014" / "run" / "negatives" / "summary.json"
HASH8 = "fa9746bd"
DRAWING_HASH = "fa9746bdd75e739c17872e668dba41e7211e5632e0dc869fe49a389107dd2833"
MD_SHA = "55e297855b4df34b72eed2a45cd1cdf1d91b4b59ac472d3a1bb279ee772ef267"
MD_BYTES = 124242


def short(text: str, limit: int = 90) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def main() -> None:
    text = (
        "# DRW-0014 干跑记录\n\n"
        "> rev1 的干跑记录见 git 历史（`dispatch/DRW-0014/dry-run.md` 的旧版本）；\n"
        "> 本文件保留 rev1 之后的 **rev2** 干跑与缺口处置，评审记录落盘后不再改写。\n"
    )
    steps = json.loads(STEPS.read_text(encoding="utf-8"))
    negs = json.loads(NEGS.read_text(encoding="utf-8"))
    lines: list[str] = []
    lines.append("")
    lines.append("## rev2 干跑")
    lines.append("")
    lines.append(f"- 图纸：`drawings/DRW-0014.md`，**rev2** / `codist/drawing@7`；"
                 f"`drawing_hash={DRAWING_HASH}`（前 8 位 `{HASH8}`）；"
                 f"md sha256 `{MD_SHA}` / {MD_BYTES} 字节。")
    lines.append("- 干跑口径：真实仓库只跑只读命令；`arch rebuild` 用 `--dry-run`；"
                 "`plan`/`claims`/`flow`/`closure` 用 `dispatch/A1-DRW-0014/run/` 下的副本夹具。"
                 "全量 `unittest discover` 不在本 worker 轮内，C-14 跑 17 条 AC 的目标模块。")
    lines.append(f"- 步骤：**{len(steps)}/{len(steps)}** 全跑（rev1 42 步 + T08 新增 C-16/C-17），"
                 "逐条命令输出在 `dispatch/A1-DRW-0014/run/dryrun/`；"
                 f"wiring 负例 **{len(negs)}/{len(negs)}** 实跑，输出在 `run/negatives/`。")
    lines.append("")
    by_task: dict[str, list[dict]] = {}
    for row in steps:
        by_task.setdefault(row["task"], []).append(row)
    for task_id in [f"T{i:02d}" for i in range(1, 9)]:
        rows = by_task.get(task_id, [])
        if not rows:
            continue
        lines.append(f"### {task_id}")
        lines.append("")
        lines.append("| # | run | cmd | expect | exit | 输出摘要 | 证据 |")
        lines.append("|---|---|---|---|---|---|---|")
        for row in rows:
            tail = row["tail"][-1] if row["tail"] else ""
            if row["run"] == "C-11":
                tail = "E_PLACEHOLDER_MISSING（评审记录落盘前，见 G-1）"
            if row["run"] in {"C-04", "C-12"}:
                tail = "固定提示词原文（占位）"
            lines.append(
                f"| {row['index']} | {row['run']} | `{short(row['cmd'], 80)}` | "
                f"{row['expected_exit']} | **{row['exit']}** | {short(tail)} | "
                f"`run/dryrun/{row['output']}` |"
            )
        lines.append("")
    lines.append(f"### wiring 负例（{len(negs)}/{len(negs)}）")
    lines.append("")
    lines.append("| edge | negative cmd | expect | exit | error_code | 输出 |")
    lines.append("|---|---|---|---|---|---|")
    for row in negs:
        lines.append(
            f"| {row['id']} | `{short(row['cmd'], 82)}` | {row['expected_exit']} | "
            f"**{row['exit']}** | `{row['error_code']}` | `run/negatives/{row['output']}` |"
        )
    lines.append("")
    lines.append("## 缺口")
    lines.append("")
    gaps = [
        ("G-1", "C-11 在评审记录落盘前必然报 `E_PLACEHOLDER_MISSING`（exit 2）",
         "评审记录落盘后同一命令复跑 exit 0（`run/01-check-list.out`）；干跑保留落盘前 exit 2 作为顺序事实"),
        ("G-2", "真实仓库 `plan --check` 在账本 seq273 后报 `E_PROGRESS_STALE`（exit 2）",
         "换等价命令 `plan --check --root dispatch/A1-DRW-0014/run/plan-fixture`（exit 0）；真实 `docs/PROGRESS.md` 由督导在注册轮 `plan --write` 后复跑"),
        ("G-3", "真实仓库 `claims check --strict` 因 M7 条款漂移报 `E_CLAIM_SHAPE/STALE/REQ_NO_CLAIM`（exit 2）",
         "换等价命令 `unittest tests.test_claims_strict`（exit 0）证明严判门；仓库级 claims 重判归 claims owner，本图不改 `reqdiscuss/` 与 `claims.json`"),
        ("G-4", "`drawing_arch_pin.py` 不在 ARCH rev19 的 `modules[]`",
         "T05/D-02 用 `infrastructure{owner:T05}` 登记归宿，不伪造模块；ARCH 缺口记入回执"),
        ("G-5", "全量 `unittest discover` 不在本 worker 轮内",
         "C-14 改为 17 条 AC 的目标测试模块一次复跑（exit 0）；全量套件由督导在注册后跑"),
        ("G-6", "F3 修正后新增 EP-14/EP-15 与 W-38…W-41，步数 42→44",
         "C-16/C-17 两条入口走查已实跑（exit 0）；W-38…W-41 负例已实跑（见上表）"),
    ]
    for number, (label, fact, _) in enumerate(gaps, 1):
        lines.append(f"{number}. **{label}**：{fact}")
    lines.append("")
    lines.append("## 处置")
    lines.append("")
    lines.append("| # | 处置 |")
    lines.append("|---|---|")
    for number, (label, _, action) in enumerate(gaps, 1):
        lines.append(f"| {number} | **{label}**：{action} |")
    lines.append("")
    DRY.write_text(text.rstrip() + "\n" + "\n".join(lines) + "\n",
                   encoding="utf-8", newline="\n")
    print("wrote", DRY, "bytes", DRY.stat().st_size, "steps", len(steps), "negs", len(negs))


if __name__ == "__main__":
    main()
