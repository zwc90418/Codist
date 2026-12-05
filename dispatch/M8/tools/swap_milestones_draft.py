"""M8/M9 双向置换（改权威草案 `docs/MILESTONES.draft.md` 的 codist-milestones 块）。

`docs/plan.milestones.json` 是校验器从本草案派生的投影，不能手改；先改这里再 `confirm`。

用法：python dispatch/M8/tools/swap_milestones_draft.py [--write]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DRAFT = Path("docs/MILESTONES.draft.md")
FENCE = re.compile(r"```codist-milestones\n(.*?)\n```", re.S)

M8_SCOPE = ("Worker 标准工具化与评审收口：worker 标准入口、薄通道适配器、统一 agent 配置、"
            "账本 L1/L2 投影、教学三件套与代码评审三段改造")
M8_FROM = ("M7B 已收口：评审能挡、对齐流不自锁；但 worker 没有标准入口（督导手写一次性派发脚本）、"
           "通道各写各的配方、配置分裂在 reviewers.json 与 worker/*.json、代码评审三遍串行成本高且无增量锁焦、"
           "账本只有整本读取面")
M8_TO = ("REQ-12/13/14/16/17 改写与 REQ-158…168 落地：codist.worker 标准入口与四阶段最小上下文切片、"
         "只守禁止写集不设允许写集、status.json + status/watch 廉价进度监听与完工通知 SupervisorNotifier 占位、"
         "账本 L1/L2 只读投影与 deferred.resume_after、.skeleton 与 ≤60 行作战卡及防带偏安全阀、"
         "agents.json 统一配置（CODIST_HOME 与项目覆盖）、agy/codex/dsh/custom-cli/fake 五通道薄适配器与串行探针退避、"
         "代码评审本地零 Token 预筛 + 单次三透镜必答 + delta 锁焦复审与 code-bundle 报告契约，全部离线可跑通")

M9_SCOPE = "督导自动运行时：tick、预算、裁决、repair、会话交接，以及 L3/L4 历史检索与收口清债"
M9_FROM = ("M8 已收口：worker 与评审都有标准入口与完工通知接缝，但督导仍靠人工值守——"
           "没有自动 tick、没有消费完工信箱唤醒下一棒、历史检索与收口清债仍靠人工翻账本")
M9_TO = ("REQ-08/11 落地：tick 调度、重试预算、findings 裁决、repair 插入、会话交接；"
         "并消费 run/inbox 完工通知唤醒下一棒、按 15m/1h/3h 退避恢复；"
         "REQ-169 落地：ledger query 历史检索与 stage=close 的 L4 清债台账，全部离线可跑通")

M8_REQS = ["REQ-12", "REQ-13", "REQ-14", "REQ-16", "REQ-17"] + [f"REQ-{n}" for n in range(158, 169)]
M9_REQS = ["REQ-08", "REQ-11", "REQ-169"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    text = DRAFT.read_text(encoding="utf-8")
    match = FENCE.search(text)
    if not match:
        raise SystemExit("草案里找不到 codist-milestones 围栏")
    block = json.loads(match.group(1))
    by_id = {m["id"]: m for m in block["milestones"]}
    for mid in ("M7", "M7B", "M8", "M9"):
        if mid not in by_id:
            raise SystemExit(f"草案缺里程碑 {mid}")

    by_id["M8"].update(scope=M8_SCOPE, from_state=M8_FROM, to_state=M8_TO, req_refs=M8_REQS)
    by_id["M9"].update(scope=M9_SCOPE, from_state=M9_FROM, to_state=M9_TO, req_refs=M9_REQS)

    owned: dict[str, str] = {}
    for m in block["milestones"]:
        for req in m.get("req_refs") or []:
            if req in owned:
                raise SystemExit(f"{req} 同时归属 {owned[req]} 与 {m['id']}")
            owned[req] = m["id"]

    print("M8:", len(M8_REQS), "条；M9:", len(M9_REQS), "条")
    if not args.write:
        print("（dry-run：加 --write 落盘）")
        return 0
    new_block = json.dumps(block, ensure_ascii=False, indent=2)
    DRAFT.write_text(text[: match.start(1)] + new_block + text[match.end(1):],
                     encoding="utf-8", newline="\n")
    print("已写盘", DRAFT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
