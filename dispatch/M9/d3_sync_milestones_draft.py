"""D3/§5.2：把 ``docs/MILESTONES.draft.md`` 的 prd pin 钉到 rev39，并细化 M9 行。

只做三处外科替换（不做整块重排，diff 要能被人审）：
1. ``prd`` 引脚 rev38/hash → rev39/hash；
2. M9 的 ``title`` / ``to_state``；
3. M9 的 ``req_refs`` 追加 ``REQ-172``…``REQ-181``。

用法：
    $env:PYTHONPATH="F:\\codist\\src"; py -X utf8 dispatch/M9/d3_sync_milestones_draft.py [--apply]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DRAFT = ROOT / "docs" / "MILESTONES.draft.md"

PRD_HASH = "35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5"
OLD_HASH = "5bf82bfa91d9c31b545203db18189e20ac76adb5704c6db5763ff69fb689d05b"

OLD_TITLE = "督导自动运行时：tick、预算、裁决、repair、会话交接与 L3/L4 历史检索、收口清债"
NEW_TITLE = ("机器督导常驻运行时：单实例守护、有序图纸队列、终态分流与双栈唤醒、软预算与熔断、"
             "交接班租约与临时任务")

OLD_TO_STATE = ("REQ-08/11 落地：tick 调度、重试预算、findings 裁决、repair 插入、会话交接；"
                "并消费 run/inbox 完工通知唤醒下一棒、按 15m/1h/3h 退避恢复；REQ-169 落地："
                "ledger query 历史检索与 stage=close 的 L4 清债台账，全部离线可跑通")
NEW_TO_STATE = ("REQ-08/11/169 与 REQ-170…REQ-181 落地：2s tick 与 15m/1h/3h 退避、findings 裁决与 "
                "repair 插入、单实例守护锁与孤儿在途对账、1 激活 + 有序 pending 图纸队列与 repair 压栈、"
                ".done.json 终态分流与 Pull/Push 双栈唤醒及 stall_timeout_s 自愈、开工前 preview 与"
                "非常规直写、agents.json supervisor 段（task_budget_s 软水位 kill/extend 与 "
                "max_duty_dispatches/on_breaker）、按日期归档的一屏简报、代决权与四禁区硬拦、K 次不收敛"
                "阶梯熔断、仓外租约 epoch 与温/冷双模交接、临时单独任务读写排他；ledger query 历史检索与 "
                "stage=close 的 L4 清债台账，全部离线可跑通")

OLD_REFS = """      "req_refs": [
        "REQ-08",
        "REQ-11",
        "REQ-169",
        "REQ-170",
        "REQ-171"
      ]"""
NEW_REFS = """      "req_refs": [
        "REQ-08",
        "REQ-11",
        "REQ-169",
        "REQ-170",
        "REQ-171",
        "REQ-172",
        "REQ-173",
        "REQ-174",
        "REQ-175",
        "REQ-176",
        "REQ-177",
        "REQ-178",
        "REQ-179",
        "REQ-180",
        "REQ-181"
      ]"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)

    text = DRAFT.read_text(encoding="utf-8")
    for old, new, label in (
        (OLD_HASH, PRD_HASH, "prd hash"),
        ("\"rev\": 38,\n    \"hash\"", "\"rev\": 39,\n    \"hash\"", "prd rev"),
        (OLD_TITLE, NEW_TITLE, "M9 title"),
        (OLD_TO_STATE, NEW_TO_STATE, "M9 to_state"),
        (OLD_REFS, NEW_REFS, "M9 req_refs"),
    ):
        count = text.count(old)
        print(f"{label}: {count} 处匹配")
        if count != 1:
            print("  !!! 期望恰好 1 处，放弃")
            return 2
        text = text.replace(old, new)

    # 校验机器块仍可解析且 M9 引用齐全
    from codist import milestones  # noqa: PLC0415

    block, findings = milestones.parse_document(text)
    if block is None or findings:
        print(f"改后机器块不可用：{findings}")
        return 2
    m9 = next(m for m in block["milestones"] if m["id"] == "M9")
    print(f"rev={block['prd']['rev']} hash={block['prd']['hash'][:12]}… M9 reqs={len(m9['req_refs'])}")
    print(f"M9 req_refs={m9['req_refs']}")

    if not args.apply:
        print("（未写盘；加 --apply）")
        return 0
    DRAFT.write_text(text, encoding="utf-8", newline="\n")
    print(f"已写 {DRAFT.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
