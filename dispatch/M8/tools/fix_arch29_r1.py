"""按 ARCH rev29 第 1 轮评审的 8 条 finding 修机器块（不改评审判定的严重度口径）。"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
DOC = ROOT / "arch" / "ARCH-0001.md"


def main() -> int:
    text = DOC.read_text(encoding="utf-8")
    m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    block = json.loads(m.group(1))
    changed: list[str] = []

    # P1-1：adapter 层没有任何层依赖它，真实装配入口无法静态导入 → 与既有 dsh_bridge 同归 io。
    for mod in block["modules"]:
        if mod["id"] == "channel_adapter" and mod["layer"] == "adapter":
            mod["layer"] = "io"
            changed.append("modules/channel_adapter: adapter -> io")

    # P1-2：M8 目标行声称四层投影，但只认领 REQ-164（L3/L4 属 M9 的 REQ-169）。
    for row in block["target_state"]:
        if row["id"] == "M8":
            row["statement"] = (
                "M8 的 worker 入口、评审报告与透镜、通道配置与薄适配、账本 L1/L2 只读投影、"
                "延迟恢复提示、教学卡与骨架：13 个规划模块按 REQ-12/13/14/16/17 与 REQ-158..168 落地；"
                "L3/L4 投影随 M9 的 REQ-169 交付，不在本行。"
            )
            changed.append("target_state/M8/statement")

    # P1-3 + P2-4：单一签名只约束 type=code；通道薄协议另起一句，revisit 拆成两项。
    for adr in block["adrs"]:
        if adr["id"] == "ADR-019":
            adr["decision"] = (
                "受审对象在 **type=code** 下只有一个：本地机器预筛确定性生成的 "
                "dispatch/<图>/<任务>/code-bundle.json，报告输入哈希绑定该清单字节与受审材料；"
                "--task 只是定位同一清单的便捷入口，不构成第二签名，代码报告不得脱离清单验收。"
                "prd/arch/milestones/drawing 四类报告仍各自绑定其受审制品（REQ-14），本 ADR 不给它们引入清单。"
                "通道侧跨全部类型：只实现 probe(group)->ProbeResult 与 execute(group,request)->ExecResult，"
                "argv 组装、EOF 处理、流式落盘与超时进程树回收由共用基座承担；"
                "custom-cli 只许六个占位符且 shell=False。"
            )
            adr["revisit"] = (
                "复议条件分两项。① 代码清单：若出现必须脱离 code-bundle 才能评测的代码受审对象"
                "（例如跨仓联调制品），加显式 artifact 种类并升 schema，而不是让 --task 长出第二套真值。"
                "② 通道协议：若某必接通道有离线回放证据，证明 probe/execute 两方法加共用进程基座"
                "无法表达 AC-194 的某项必验行为，复议协议本身（可加第三个方法或通道私有装配），"
                "仍不得为绕开该通道另写一套评审真值。"
            )
            changed.append("adrs/ADR-019/decision+revisit")

    # P3-8：父版不是「只钉 pin」，rev28 还做了 M7B 六模块转正。
    block["confirmation"]["reason"] = (
        "M8 夜间值守（操作员授权全链代签）：父版 ARCH rev28 已完成 M7B 六模块转正并钉 PRD rev36；"
        "本版把 pin 跟到 PRD rev37，预登记 M8 的 13 个 planned 模块、补 target_state 的 M8 行、"
        "六个组件的 req_refs 与 ADR-019。模块保持 planned，源码落地后另升一版（rev30）转正，"
        "并在同版一并收紧规模棘轮基线。"
    )
    changed.append("confirmation/reason")

    dumped = json.dumps(block, ensure_ascii=False, indent=2)
    DOC.write_text(text[: m.start(1)] + dumped + text[m.end(1):], encoding="utf-8")
    print("changed:", " | ".join(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
