"""M10 讨论文档的 22 条覆盖判定（2026-11-29）。

按 reqdiscuss/codist/2026-11-29-m10-release.md 的 ## 小节生成 coverage 条目：
01/17/21 判 out_of_scope，其余 19 节判 prd 并预占 REQ-183..REQ-201。
幂等：重复运行只覆盖本文件对应的 22 个锚点。
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "reqdiscuss/codist/2026-11-29-m10-release.md"
COVERAGE = ROOT / "reqdiscuss/codist/coverage.json"
PREFIX = "codist/2026-11-29-m10-release#"

OUT_OF_SCOPE = {
    "01": "非独立需求：本节是来源、排期边界与「明确不做」清单（重跑存量、§17 样例项目、无人值守关图等），本身不产生 REQ。",
    "17": "操作员 2026-11-29 决定移出 M10：外部样例项目全链无人值守是唯一不可控项（要另起项目、时长无上界），0.1.0 发布后作为 0.1.1 首图；0.1.0 的发布判据相应改为本仓自举 + 无已记档 P1 + 三绿。",
    "21": "操作员决定记录（Q1–Q7 拍板 + 六项追加决定），不是需求；它约束的是 §02–§22 的写法，已落进各节正文。",
}

# 章节号 → (REQ 号, 覆盖摘要)
PRD = {
    "02": ("REQ-183", "简易修订通道 fastlane@1：授权、一次影响面评审、批量事务注册、退役、插队"),
    "03": ("REQ-184", "棘轮增长额度：常设授权 50%、单次升至 100%、行限进配置、临时模块映射与拆分债"),
    "04": ("REQ-185", "证据缺失的性质评审与永久豁免：discipline_only/affects_project、不可豁免清单、三栏报告"),
    "05": ("REQ-186", "图纸终态三种依据：accepted_task / superseded_chain / historical_pre_ledger"),
    "06": ("REQ-187", "文档类评审走宿主桥：请求加 artifact、按 type 分流、注册门按 findings 判、存量按时序豁免"),
    "07": ("REQ-188", "门禁与评审冲突的裁决：扩展 finding.adjudicated（source/code/artifact），不新开事件"),
    "08": ("REQ-189", "督导按阶段自动派设计类 worker：走 adhoc 通道、PRD 需 operator 授权串、ARCH/图纸可代签"),
    "09": ("REQ-190", "已收口里程碑中未受理任务的显式重派：--dispatch-target 与 BLOCK_NO_ROUTE"),
    "10": ("REQ-191", "教学一：统一错误封套（code/message/fix/cmd/doc/retryable）与 fix 质量门"),
    "11": ("REQ-192", "教学二：doctor --preflight 拦住环境坑，派工器自动设仓外 TEMP"),
    "12": ("REQ-193", "教学三：仪式改命令或拒绝（amend --apply、拒未来 at、rebind 三类、wait 有界、check 去注册副作用）"),
    "13": ("REQ-194", "教学四：撞墙遥测闭环、按阶段提示包、教学门按 Top 码与 wall_hits 判"),
    "14": ("REQ-195", "门禁一致性正解 A1–A4/A6：受理版钉 basis、收口按 policy_id 两栏、红绿配对单元、负例编写期阻断"),
    "15": ("REQ-196", "运行期缺陷清偿 D1–D12 与 G 表：摘要可复跑、用例隔离、假 close 去谎言、D6 只诊不修"),
    "16": ("REQ-197", "到期债务清偿：真会翻红 vs 只是记账、Q5 单条顺延、禁批量改期"),
    "18": ("REQ-198", "发布卫生：M9 成果入 Git、LICENSE/CHANGELOG/README、清理临时物、PROGRESS 与 TODO 对账"),
    "19": ("REQ-199", "人话决策收件箱 codist inbox：背景/选项/后果/确认命令，简报附摘要"),
    "20": ("REQ-200", "需求访谈引导 skill：产出合规讨论记录并通过 sources check"),
    "22": ("REQ-201", "统一授权命令 codist grant record/list/revoke：六类授权的共同前件"),
}


def main() -> None:
    text = DOC.read_text(encoding="utf-8")
    anchors: list[tuple[str, str]] = []
    for line in text.splitlines():
        m = re.match(r"## (\d\d) (.+)$", line)
        if m:
            anchors.append((m.group(1), line.lstrip("# ").strip()))
    assert len(anchors) == 22, len(anchors)

    document = json.loads(COVERAGE.read_text(encoding="utf-8"))
    entries = document["anchors"]
    for number, title in anchors:
        anchor_id = PREFIX + number
        if number in OUT_OF_SCOPE:
            entries[anchor_id] = {
                "title": title,
                "verdict": "out_of_scope",
                "reason": OUT_OF_SCOPE[number],
            }
        else:
            req, summary = PRD[number]
            entries[anchor_id] = {
                "title": title,
                "verdict": "prd",
                "target": req,
                "reason": summary,
            }

    COVERAGE.write_text(
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"写入 {len(anchors)} 条判定；coverage 共 {len(entries)} 个锚点")


if __name__ == "__main__":
    main()
