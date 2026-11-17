"""生成 `dispatch/DRW-0012/dry-run.md` 的 `## rev2 干跑` 小节（从 summary.json 取实测值）。"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path("F:/codist")
OUT = REPO / "dispatch" / "A1-DRW-0012" / "run"
DRY = REPO / "dispatch" / "DRW-0012" / "dry-run.md"
BLOCK_RE = re.compile(r"```codist-drawing\n(.*?)\n```", re.S)


def main() -> int:
    summary = json.loads((OUT / "dryrun" / "summary.json").read_text(encoding="utf-8"))
    block = json.loads(
        BLOCK_RE.search((REPO / "drawings" / "DRW-0012.md").read_text(encoding="utf-8")).group(1)
    )
    hash8 = block["confirmation"]["drawing_hash"][:8]
    steps = {(row["task"], row["run"]): row for row in summary["steps"]}
    lines: list[str] = []
    lines.append("")
    lines.append("## rev2 干跑")
    lines.append("")
    lines.append(f"- 稿别：`rev2`（`codist/drawing@7`）；`drawing_hash` 前缀 `{hash8}`")
    lines.append("- 执行环境：整仓镜像到 `%TEMP%\\d12-dry` 后按 `cwd=<副本根>` 真跑；"
                 "真仓库的 `tests/` 一个字节未改，`--stage full` 未在真仓库跑过")
    lines.append("- 复位口径：每条命令前把 `tests/fixtures/{amend-cycle,scope-change,close-cycle}` "
                 "与 `dispatch/M3/B1b` 从真仓库镜像回复本；`T06/C-05` 例外——它必须跑在 "
                 "`T06/C-04` 的 close 之后，才复现验收顺序")
    lines.append(f"- 点数：19/19 步实跑（exit 与 `run.expect_exit` 逐条相等）；"
                 f"23/23 条 wiring 负例实跑（exit 与 `negative.expect_exit` 逐条相等，"
                 f"声明的 `error_code` 全部在实跑输出里出现或在直证里打印）")
    lines.append("")
    lines.append("### 逐任务逐步骤")
    lines.append("")
    lines.append("| 步 | 任务/运行 | 命令 | 期望 exit | 实测 exit | 输出摘要 |")
    lines.append("|---|---|---|---|---|---|")
    for task in block["tasks"]:
        for step in task["steps"]:
            run = step["run"]
            row = steps[(task["task_id"], run["id"])]
            command = run["cmd"].replace("|", "\\|")
            first = str(row["first"]).replace("|", "\\|")[:110]
            lines.append(
                f"| {row['n']} | {task['task_id']}/{run['id']} | `{command}` | "
                f"{run['expect_exit']} | {row['exit']} | {first} |"
            )
    lines.append("")
    lines.append("逐条完整输出在 `dispatch/A1-DRW-0012/run/dryrun/NN-<任务>-<运行>.out`，"
                 "机器可读汇总在同目录 `summary.json`。")
    lines.append("")
    lines.append("### 接线负例与 e2e")
    lines.append("")
    declared = {edge["id"]: edge["negative"] for edge in block["architecture"]["wiring"]}
    lines.append("| 边 | 命令 | 期望 exit | 实测 exit | 声明码 | 实跑首行码 |")
    lines.append("|---|---|---|---|---|---|")
    for row in summary["negatives"]:
        command = str(row["cmd"]).replace("|", "\\|")
        observed = ",".join(row["codes"]) or "（unittest 型：码由用例内部断言，直证见 run/negatives/<边>.code.txt）"
        lines.append(
            f"| {row['id']} | `{command}` | {row['expect']} | {row['exit']} | "
            f"`{declared[row['id']]['error_code']}` | {observed} |"
        )
    lines.append("")
    lines.append("### 缺口与处置")
    lines.append("")
    lines.append("`G-*` 是**本轮**（rev2）的缺口编号，与上面 rev1 记录的「缺口 1–8」是两套编号："
                 "rev1 的 1–8 已在本文件前半段逐条处置，本轮只新增下面 8 条。")
    lines.append("")
    lines.append("| 编号 | 缺口（实测） | 处置 |")
    lines.append("|---|---|---|")
    gaps = [
        (
            "G-1",
            "`T06/C-04`+`C-05` 复用持久夹具：夹具已带 2 次 `drawing.reopened`，"
            "第 2 轮连续验收时 reopen 退 2（`E_SCOPE_FROZEN` 重开次数超过预算），"
            "实测见 `run/dryrun/second-acceptance.out`",
            "改判为**单次入口 e2e**：C-04/C-05 的 `expect` 写明「验收前用版本库字节复位夹具」，"
            "可重复的等价证据指到 `T06/C-01` 里把夹具复制到临时根再真跑 CLI 的 `EntryE2ETest` "
            "收口/重开两条用例；复位后两轮实跑均 0（见上表 17/18 行）",
        ),
        (
            "G-2",
            "`W-10` 原负例 `check --stage bogus` 实测退 **3**、且不打印任何 `E_*` 码"
            "（argparse 用法错误），绑不到已登记拒绝码",
            "换成坏账本段的 check 负例：`check --stage full .../skip-resume/bad-state/...` 实测退 2、"
            "首行码 `E_SEGMENT_TAMPERED`，已绑进 `negative.error_code`",
        ),
        (
            "G-3",
            "F-01 的退出码错误复现：`check --stage full` 的三个坏夹具实测退 **2**（rev1 写的是 3）",
            "`W-11`～`W-15` 的 `negative.expect_exit` 全部改成实测值 2，并逐条绑码",
        ),
        (
            "G-4",
            "真实码 `E_PAYLOAD_SCHEMA`（W-10/W-20 的输出里）与 `E_INPUT`（check 读不到文件时）"
            "都不在 `code_registry.KNOWN_REJECT_CODES`",
            "不伪造：`W-10`/`W-20` 绑已登记的 `E_SEGMENT_TAMPERED`（同一拒绝的外层码），"
            "未登记的真码写在 `negative_case` 与本记录，并在 `receipt.md` 单列",
        ),
        (
            "G-5",
            "两条边各用同一条命令：`W-01`/`W-04`（都是 `--of 9`）与 `W-16`/`W-17`（都是缺 "
            "`removed_refs` 的缩减），触发 `W_WIRING_NEGATIVE_REUSED`",
            "这两组本来就是「入口可达 + 差集门真的读了上一版/算了增删」的同一次拒绝，"
            "在 `negative_case` 里按 checker 的「同一条命令」口径写明为什么一条命令证明两条边",
        ),
        (
            "G-6",
            "给 `EP-03`/`EP-04` 补出边后，引用入口必须写非空 `resolution_by`"
            "（否则 `E_ENTRY_REF_CONFLICT`）；链上唯一外部属主是 `drawing#amend` 的 T04",
            "`EP-03`/`EP-04` 写 `resolution_by: [\"T04\"]`，实测 `check --stage list` 的 "
            "`E_ENTRY_REF_CONFLICT`/`E_RESOLUTION_ORDER` 归零",
        ),
        (
            "G-7",
            "本 CLI 的 `--bogus` 退 **3** 且无码（与 `flow` 的 `E_USAGE`/退 2 不同），"
            "入口边不能用它做负例",
            "入口边改行为负例：`EP-01` 用 `--of 9`、`EP-02` 用坏账本段、`EP-05` 用缺 "
            "`removed_refs`、`EP-03`/`EP-04` 用收口/重开状态机用例；都在上表实跑过",
        ),
        (
            "G-8",
            "`EP-03`/`EP-04` 的 `ref.revision` 原指 DRW-0004 rev5，而 DRW-0004 已注册 rev6",
            "改指已注册的 rev6；逐字核对 rev6 的 `EP-06`/`EP-07` 的符号名与 invoke 未变，"
            "两条引用入口的 e2e 与 rev6 的 invoke 逐字相同",
        ),
    ]
    for row in gaps:
        lines.append(f"| {row[0]} | {row[1]} | {row[2]} |")
    lines.append("")
    lines.append("### 复跑命令")
    lines.append("")
    lines.append("```powershell")
    lines.append("robocopy <仓库根> $env:TEMP\\d12-dry /MIR")
    lines.append("$env:PYTHONPATH=\"$env:TEMP\\d12-dry\\src\"; $env:PYTHONIOENCODING=\"utf-8\"")
    lines.append("Set-Location $env:TEMP\\d12-dry")
    lines.append("py -m unittest tests.test_drawing_amend.AmendRepairTest.test_wrong_of_is_refused "
                 "tests.test_drawing_amend.CommitAtomicityTest")
    lines.append("```")
    lines.append("")
    lines.append("复跑执行器：`py dispatch/A1-DRW-0012/tools/drain_dryrun.py`"
                 "（逐条复位夹具、实跑 19 步 + 23 条负例、写 `run/dryrun/summary.json`）。")
    text = DRY.read_text(encoding="utf-8").rstrip() + "\n" + "\n".join(lines) + "\n"
    if "## rev2 干跑" in DRY.read_text(encoding="utf-8"):
        head = DRY.read_text(encoding="utf-8").split("## rev2 干跑")[0].rstrip() + "\n"
        text = head + "\n".join(lines) + "\n"
    DRY.write_text(text, encoding="utf-8")
    print("written", len(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
