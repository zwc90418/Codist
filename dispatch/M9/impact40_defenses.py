"""Build the three_defenses file for the (PRD rev40, ARCH rev34) impact@2 record."""
import io
import json

MODULES = [
    "supervisor",
    "supervisor_adhoc",
    "supervisor_brief",
    "supervisor_budget",
    "supervisor_config",
    "supervisor_handover",
    "supervisor_lease",
    "supervisor_loop",
    "supervisor_preview",
    "supervisor_queue",
    "supervisor_reconcile",
    "supervisor_wake",
]

EV = "arch/ARCH-0001.rev34.md"

doc = {
    "contract_break": [
        {
            "kind": "module",
            "target": name,
            "verdict": "no_break",
            "rationale": (
                f"{name} 在 ARCH rev33/rev34 里都是 planned，`src/codist/{name}.py` 尚未落盘，"
                "不存在可被破坏的实现或消费者；rev39→rev40 只收紧 REQ-172…REQ-181 与 AC-198…AC-207 的判定文本"
                "（前置条件更严、拒绝码更明确），是收缩不是改写，未来按 rev40 实现即可，无需先对齐旧行为。"
            ),
            "evidence": EV,
        }
        for name in MODULES
    ],
    "scope_drift": (
        "不适用：PRD rev39 → rev40 只收紧 REQ-172…REQ-181 与 AC-198…AC-207 的判定文本（修与 REQ-08/AC-13/"
        "REQ-142/REQ-38/REQ-72 的 P0 对撞），需求条目、组件与里程碑归属一条未增未删；ARCH rev33 → rev34 只换 "
        "PRD pin 与 confirmation。没有 scope 外扩或收缩。"
    ),
    "silent_degrade": (
        "不适用：本版零运行时代码改动，不存在可被静默降级的能力。rev40 的改动方向全部是收紧，"
        "收紧不会悄悄放宽任何判定；ARCH 侧零模块增删、零层/边/ADR/technology 变化。"
    ),
}

with io.open("dispatch/M9/impact40-defenses.json", "w", encoding="utf-8", newline="\n") as fh:
    fh.write(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
print("wrote", len(doc["contract_break"]), "contract_break entries")
