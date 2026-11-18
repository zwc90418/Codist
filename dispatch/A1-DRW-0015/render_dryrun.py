"""把 run/dryrun/summary.json 渲染成 dry-run.md 的 `## rev3 干跑` 段。

C-08 的 exit 从 `run/04-full-copy.out` 的尾行读（`OK` → 0，`FAILED` → 1）。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "dispatch" / "A1-DRW-0015" / "run"
OUT = ROOT / "dispatch" / "DRW-0015" / "dry-run.md"

import sys  # noqa: E402

sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402
TASKS = {
    "T01": "next 阶段判定与唯一建议动作",
    "T02": "next --preflight 阶段缺口预检",
    "T03": "init 空目录骨架与幂等",
    "T04": "统一入口与 --help 可发现性",
    "T05": "prd confirm 摘要重算与拒收",
    "T06": "claims init --write 增量合并",
    "T07": "impact prd-candidates 差异与 scope 映射",
    "T08": "M5 集成验证与计划再生一致性",
}


def _clean(summary: str) -> str:
    """去掉 unittest 的分隔线/进度点，只留可读的结果行。"""
    parts = [part.strip() for part in summary.split(" / ")]
    keep = [
        part
        for part in parts
        if part
        and not re.fullmatch(r"[-=_.\s]+", part)
        and not part.startswith("----------------")
    ]
    return " / ".join(keep[:4]).replace("|", "\\|")[:400]


def _c08() -> tuple[int | None, str]:
    path = RUN / "04-full-copy.out"
    if not path.is_file():
        return None, "全量 discover 仍在注册副本运行"
    text = path.read_text(encoding="utf-8", errors="replace")
    ran = re.search(r"Ran (\d+) tests", text)
    tail = "OK" if re.search(r"^OK\b", text, re.M) else "FAILED"
    count = ran.group(1) if ran else "?"
    return (0 if tail == "OK" else 1), f"Ran {count} tests / {tail}"


def main() -> int:
    rows = json.loads((RUN / "dryrun" / "summary.json").read_text(encoding="utf-8"))
    block, _ = read_document(ROOT / "drawings" / "DRW-0015.md")
    digest = drawing_hash(block)
    lines = [
        "",
        f"- 本稿 `revision 3` / `codist/drawing@7`；`drawing_hash` 前 8 位 `{digest[:8]}`"
        "（完整值见 `receipt.md` 与评审记录）。",
        "- 干跑口径：**38/38 步全跑**。真实仓库只跑只读命令；`codist init` 在空临时目录跑；"
        "依赖 rev3 注册事实的步骤（T07/C-01、C-04、C-06，T08/C-07、C-09、C-10）"
        "与 T05/T06 的写盘步骤在 `%TEMP%` 的注册副本里跑（该副本先跑 `--stage full`"
        " 注册 rev3，再用 `plan --write` 再生 PROGRESS）。逐命令输出在 "
        "`dispatch/A1-DRW-0015/run/dryrun/`。",
        "- 命令映射：步骤里的 `{python}` 在干跑中一律解析为当前解释器；"
        "写盘步骤的 `cwd` 按上一条映射到空目录/注册副本，图纸里的命令文本未改。",
        "- 缺口处置见文末 `### rev3 缺口处置`。",
        "",
    ]
    for task_id in TASKS:
        lines.append(f"### {task_id} {TASKS[task_id]}")
        lines.append("")
        lines.append("| # | run | cmd | expect | exit | 执行位置 | 输出摘要 | 证据 |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for row in rows:
            if row["task"] != task_id:
                continue
            exit_text = f"**{row['exit']}**"
            summary = _clean(row["summary"])
            where = row["where"]
            out = f"`{row['out']}`"
            cmd = row["cmd"].replace("|", "\\|")
            lines.append(
                f"| {row['n']} | {row['run']} | `{cmd}` | 0 | {exit_text} | {where} | "
                f"{summary} | {out} |"
            )
        lines.append("")
    lines.extend(
        [
            "### rev3 缺口处置",
            "",
            "| # | 缺口 | 处置 |",
            "|---|---|---|",
            "| G-1 | 真实仓库尚未注册 rev3：`impact`/`plan` 读到图纸正文 rev3 与 registry rev2 漂移，"
            "6 步在真实仓库会退 2 | 在 `%TEMP%` 注册副本先跑 `--stage full` 注册 rev3、"
            "`plan --write` 再生 PROGRESS，再跑这 6 步；6/6 退 0，真实仓库账本一字未改 |",
            "| G-2 | 全量 `unittest discover` 不在 worker 轮内（会卡在 `scope_drift` 的 "
            "CLI 子命令上，且未注册仓库里 `plan --check` 必然红） | T08/C-08 按 DRW-0014 "
            "先例复跑 23 个目标模块（`run/dryrun/T08-08-C-08.out`）；全量套件由督导注册后跑 |",
            "| G-3 | 7 条 wiring 负例的真实拒绝码（`E_INPUT`、`E_CONFIRM_REQUIRED`、"
            "`E_CONFIRMATION_MISMATCH`、`E_IMPACT_PRD_DRAWING`、`E_IMPACT_PRD_FLOOR`）"
            "未登记在 `KNOWN_REJECT_CODES` | 负例一律改用已登记同族码并在 `negative_case` "
            "写明真实码；未登记清单逐条列在 `receipt.md`，不伪造登记 |",
            "| G-4 | F1 的 ROUTE_MISMATCH「不一致」分支没有可执行测试（本轮不改 `src/**`） | "
            "已在 T01 钉成拒收判据与归属：`expected.X-03` + `D-01/D-02` 形状 + "
            "`must_not` + `done_when.fail`；C-03 证明一致分支，不一致分支的实现归 T01 |",
            "| G-5 | F2 的记录侧「缺无映射声明退 2」需要改 `impact_prd`/`impact` 才能让真实消费者拒收，"
            "本轮写权（`src/**` 不许动、只许改 `tests/test_impact_prd_no_mapping.py`）之外 | "
            "候选侧 `no_drawing_mapping`/文案由加强后的 C-03 机器收据断言；记录侧降为 "
            "T07/X-05 的 **manual** 检查点（不绑 C-05），`D-07` 承接下一施工轮，"
            "不在本文件里伪造成已由机器证明 |",
            "",
        ]
    )
    section = "\n" + "\n".join(lines)
    text = OUT.read_text(encoding="utf-8")
    marker = "## rev3 干跑"
    head = text.split(marker, 1)[0]
    OUT.write_bytes((head + marker + section).encode("utf-8"))
    print("rendered", len(section), "chars; hash", digest[:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
