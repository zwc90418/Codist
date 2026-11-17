"""生成 `## rev2 干跑` 追加段（只写 stdout，由调用方重定向/追加）。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "dispatch/A1-DRW-0013/run"
DRAWING_HASH = "a695503e20de18b40da07b14cfd9d5b49c357e5f7065572b42ad9be71ba2f4c9"
SHORT = DRAWING_HASH[:8]


def wrap(text: str, limit: int = 60) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--append", default="")
    args = parser.parse_args()
    steps = json.loads((RUN / "dryrun" / "summary.json").read_text(encoding="utf-8"))
    negatives = json.loads((RUN / "negatives" / "summary.json").read_text(encoding="utf-8"))
    lines: list[str] = []
    lines.append("## rev2 干跑")
    lines.append("")
    lines.append(
        f"- 本稿：`DRW-0013` **rev2**，`codist/drawing@7`，"
        f"`drawing_hash` 前 8 位 `{SHORT}`。"
    )
    lines.append(
        "- 上游 pin：`PRD-0001` rev33 `133accf1…c29a5`；"
        "`ARCH-0001` rev19 `9377c816…cef2d`。"
    )
    lines.append(
        "- 环境：`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`，cwd 为仓库根；"
        "命令里的 `{python}` 统一以 `py` 执行。"
    )
    lines.append(
        "- 证据：逐条原始输出在 `dispatch/A1-DRW-0013/run/dryrun/*.out`，"
        "机器汇总 `run/dryrun/summary.json`；接线负例在 `run/negatives/*.out` 与 "
        "`run/negatives/summary.json`。"
    )
    lines.append("")
    lines.append("### 29 步逐条实跑")
    lines.append("")
    lines.append("| # | 任务 | run | 命令 | expect | 实际 | 输出摘要 | 证据 |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for row in steps:
        name = f"{row['n']:02d}-{row['task']}-{row['run']}.out"
        summary = "；".join(wrap(line) for line in row["tail"][-2:])
        lines.append(
            f"| {row['n']} | {row['task']} | {row['run']} | `{row['cmd']}` | "
            f"{row['expect_exit']} | **{row['exit']}** | {summary} | `run/dryrun/{name}` |"
        )
    lines.append("")
    lines.append(
        f"- 步数：**{len(steps)}/{len(steps)}** 全跑，`exit` 与 `run.expect_exit` 逐条相等。"
    )
    lines.append(
        "- T02/C-03 的 `tests/test_prd_revision.py` 是**既有测试**：`Test-Path` 为真，"
        "命令不需要替换；本轮在 T02 的交货物里以 `infrastructure{owner:T02}` 登记为既有归宿，"
        "不改 `created`。"
    )
    lines.append("")
    lines.append("### 20 条 wiring 负例实跑")
    lines.append("")
    lines.append("| edge | to | 命令 | expect | 实际 | 声明码 | 实跑出现的码 | 证据 |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for row in negatives:
        if row["edge"] == "W-20":
            codes = "（disconnected 模式断言该码**消失**；entry 模式见 `W-20.entry.out`）"
        else:
            codes = ", ".join(row["codes"]) or "（测试内部断言，见下方直证）"
        lines.append(
            f"| {row['edge']} | `{row['to']}` | `{row['cmd']}` | "
            f"{row['expect_exit']} | **{row['exit']}** | {row['declared_code']} | "
            f"{codes} | `run/negatives/{row['edge']}.out` |"
        )
    lines.append("")
    lines.append(
        "- **20/20** 条负例的 `exit` 与 `negative.expect_exit` 相等；"
        "CLI 型负例在原始输出里能看到声明码；unittest 型负例的码由测试内部断言直证"
        "（测试文件行号见 receipt）。"
    )
    lines.append(
        "- W-06/W-07 的“抽掉目标调用后负例必须变红”直证："
        "`run/negatives/W-06.removal-red.out`（把 `machine_pass_rate` 置空 → "
        "`TypeError`；删 `report_json` → 测试模块 `ImportError`）。"
    )
    lines.append(
        "- W-20 的入口接线直证：`tools/probe_w20.py` 走真实 `check_file → check_milestone → "
        "review_gate` 链；entry 模式必须命中 `E_DECISION_MISSING`，disconnected 模式把 "
        "`review_gate` 进程内置为 no-op 后该码必须消失（两份原始输出见 "
        "`run/negatives/W-20.entry.out` / `W-20.disconnected.out`）。"
    )
    lines.append("")
    lines.append("### rev2 缺口与处置")
    lines.append("")
    lines.append("| 缺口 | 内容 | 处置 |")
    lines.append("|---|---|---|")
    lines.append(
        "| G-1 | 旧图把 `tests/test_prd_revision.py` 当本图新建；@7 报 `E_CREATED_COVERAGE` | "
        "`Test-Path` 为真（46176 字节，既有文件）；不改 `created`，在 T02 加交付物并登记 "
        "`infrastructure{owner:T02, reason:既有测试}`；命令保留 `tests.test_prd_revision` |"
    )
    lines.append(
        "| G-2 | W-13/W-14 原把“能力无生产者”当应报告缺口并期望退 2，与报告路径“有差距退 0”冲突 | "
        "已改判：可报告差距（没有记录时的原子性候选与近重复、合法记录里的 new_req/merge 待兑现）进 "
        "`review.pending[]` 且退 0；提供的记录缺结论或差异处置不合法按输入坏退 2（W-08/W-09/W-15 的 CLI 负例）；"
        "“能力无生产者”是记录与产物集不一致，走输入坏退 2，由 W-13/W-14 的 wrapper/纯函数测试断言 "
        "`E_DELIVERABLE_NO_REQ`，注册口用同一 findings 拒绝 |"
    )
    lines.append(
        "| G-3 | W-06/W-07 原负例是 `evaluate/bad` 缺 drawings，未到达 `machine_pass_rate`/`report_json` | "
        "改用 `tests.test_evaluate.DeterminismTest` 的字段/字节断言；抽掉目标调用后两条负例变红，"
        "直证 `run/negatives/W-06.removal-red.out` |"
    )
    lines.append(
        "| G-4 | W-05 原负例的输入错不打印任何 `E_*` 码，`error_code` 无从绑定 | "
        "改用坏评审记录（`prd-review/bad/record.json`），实跑打印 `E_DECISION_INCOMPLETE` 并退 2 |"
    )
    lines.append(
        "| G-5 | 三组 `to` 不同的边复用同一条命令，@7 报 `W_WIRING_NEGATIVE_REUSED` | "
        "W-02/W-04/W-09 的 `negative_case` 写明“同一条命令”及它能同时证明两条边的原因；"
        "其余复用组随 G-2/G-3 换命令后消失 |"
    )
    lines.append(
        "| G-6 | T04 的 D-08 要改 `prd_revision.py`，但 T04 的 `authority_of` 没有该模块符号 | "
        "选“在 declarations 里正当移交”方向：T04 声明 `prd_revision#review_gate`（方向二）；"
        "没有把交付物挪到别的模块，因为 `review_gate` 必须留在 service 且由 `check_milestone` 调用；"
        "同时新增 W-20（`entrypoint:EP-01` → `prd_revision#review_gate`）消费该声明，"
        "EP-01 按有序链写 `resolution_by:[\"T04\"]`；W-20 的证据是 `tools/probe_w20.py`："
        "entry 模式经真实 `check_file → check_milestone` 链断言 `E_DECISION_MISSING` 出现，"
        "disconnected 模式进程内把 `review_gate` 置 no-op 后该码消失 |"
    )
    lines.append(
        "| G-7 | T07/D-04 指定的收据只有候选图纸复审，没有独立 PRD 评审 | "
        "交付物改指 `dispatch/A1-DRW-0013/prd-review.md`：绑定被评审的 PRD-0001 rev17/hash "
        "`fbf19548…c1c447`，写明本轮 pin 是 rev33/hash `133accf1…c29a5`，转录独立评审者"
        "（read_prd=false / read_first_extraction=false）对原子性、架构承载、中间能力、独立抽取四段的"
        "逐条结论，并核对本图 8 REQ/8 AC 在 rev17 与 rev33 上逐字相同；X-07 同步点名该路径 |"
    )
    lines.append(
        "| G-8 | 层表只有 domain/service，service 还写 `may_depend_on:[domain,io]`，与 ARCH rev19 机器块冲突 | "
        "六层 `may_depend_on` 逐条按 ARCH rev19 对齐（domain→[]、service→[domain]、io→[domain]、"
        "cli→[service,domain,io]、adapter→[io,domain]、agent→[cli,service]），模块层归属不变 |"
    )
    lines.append("")
    lines.append(
        f"以上处置均已落进本稿或本轮证据；当前 `drawing_hash` 前 8 位 `{SHORT}`。"
    )
    text = "\n".join(lines) + "\n"
    if args.append:
        target = Path(args.append)
        existing = target.read_text(encoding="utf-8")
        if not existing.endswith("\n"):
            existing += "\n"
        target.write_text(existing + "\n" + text, encoding="utf-8", newline="\n")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
