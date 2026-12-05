"""M8/M9 双向置换：改 docs/plan.milestones.json（督导自用，M8 批次）。

做三件事：
  1. M8 与 M9 的 scope / from_state / to_state 全部重写（不是只挪一侧）；
  2. requirement_milestone 全量重映射：REQ-08/11 → M9，REQ-12/13/14/16/17 → M8，
     REQ-158…168 → M8，REQ-169 → M9；
  3. prd pin 指向已注册的 rev37；scale_hint.rationale 跟着改。

用法：python dispatch/M8/tools/swap_milestones.py [--write]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import prd_parse  # noqa: E402
from codist.canonical import prd_hash  # noqa: E402

PLAN = Path("docs/plan.milestones.json")
PRD = Path("prd/PRD-0001.md")

M8_NEW = {
    "scope": "Worker 标准工具化与评审收口：worker 标准入口、薄通道适配器、统一 agent 配置、账本 L1/L2 投影、教学三件套与代码评审三段改造",
    "from_state": (
        "M7B 已收口：评审能挡、对齐流不自锁；但 worker 没有标准入口（督导手写一次性派发脚本）、"
        "通道各写各的配方、配置分裂在 reviewers.json 与 worker/*.json、代码评审三遍串行成本高且无增量锁焦、"
        "账本只有整本读取面"
    ),
    "to_state": (
        "REQ-12/13/14/16/17 改写与 REQ-158…168 落地：codist.worker 标准入口与四阶段最小上下文切片、"
        "只守禁止写集不设允许写集、status.json + status/watch 廉价进度监听与完工通知 SupervisorNotifier 占位、"
        "账本 L1/L2 只读投影与 deferred.resume_after、.skeleton 与 ≤60 行作战卡及防带偏安全阀、"
        "agents.json 统一配置（CODIST_HOME 与项目覆盖）、agy/codex/dsh/custom-cli/fake 五通道薄适配器与串行探针退避、"
        "代码评审本地零 Token 预筛 + 单次三透镜必答 + delta 锁焦复审与 code-bundle 报告契约，全部离线可跑通"
    ),
}

M9_NEW = {
    "scope": "督导自动运行时：tick、预算、裁决、repair、会话交接，以及 L3/L4 历史检索与收口清债",
    "from_state": (
        "M8 已收口：worker 与评审都有标准入口与完工通知接缝，但督导仍靠人工值守——"
        "没有自动 tick、没有消费完工信箱唤醒下一棒、历史检索与收口清债仍靠人工翻账本"
    ),
    "to_state": (
        "REQ-08/11 落地：tick 调度、重试预算、findings 裁决、repair 插入、会话交接；"
        "并消费 run/inbox 完工通知唤醒下一棒、按 15m/1h/3h 退避恢复；"
        "REQ-169 落地：ledger query 历史检索与 stage=close 的 L4 清债台账，全部离线可跑通"
    ),
}

# 重映射：只动这些，其余保持。
REMAP = {
    "REQ-08": "M9",
    "REQ-11": "M9",
    "REQ-12": "M8",
    "REQ-13": "M8",
    "REQ-14": "M8",
    "REQ-16": "M8",
    "REQ-17": "M8",
}
for n in range(158, 169):
    REMAP[f"REQ-{n}"] = "M8"
REMAP["REQ-169"] = "M9"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)

    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(PLAN.read_text(encoding="utf-8"))
    block, problems = prd_parse.parse_document(PRD.read_text(encoding="utf-8"))
    if block is None:
        raise SystemExit(f"PRD 解析失败：{problems[:3]}")
    revision = block["revision"]
    if revision != 37:
        raise SystemExit(f"PRD 不是 rev37（当前 rev{revision}），先注册 rev37 再置换")

    by_id = {m["id"]: m for m in data["milestones"]}
    for mid, patch in (("M8", M8_NEW), ("M9", M9_NEW)):
        by_id[mid].update(patch)

    rm = data["requirement_milestone"]
    added = [req for req in REMAP if req not in rm]
    if added:
        # rev37 新登记的 REQ 还没有归属：按本表的映射新增，不静默跳过。
        print(f"plan 里新增 {len(added)} 条 REQ 归属：{added}")

    for req, milestone in REMAP.items():
        rm[req] = milestone

    data["prd"] = {"hash": prd_hash(dict(block)), "id": block["prd_id"], "rev": revision}
    data["scale_hint"]["rationale"] = (
        f"{len(block['requirements'])} 条 REQ / {len(block['acceptance'])} 条 AC / "
        f"{len(data['milestones'])} 个里程碑（M1…M6、M5B、M5C、M7、M7B、M8、M9）："
        "M8 与 M9 双向置换后，M8 承载 Worker 标准工具化与评审收口（含 REQ-158…168），"
        "M9 承载督导自动运行时（REQ-08/11）与 L3/L4 只读投影（REQ-169），"
        "两侧 scope / from_state / to_state 全部重写，保持每个里程碑单一可收口交付边界"
    )

    print(f"prd pin → rev{revision} {data['prd']['hash'][:12]}…")
    print("M8:", by_id["M8"]["scope"])
    print("M9:", by_id["M9"]["scope"])
    for ms in ("M8", "M9"):
        reqs = sorted((k for k, v in rm.items() if v == ms), key=lambda s: int(s.split("-")[1]))
        print(f"{ms} 持有 {len(reqs)} 条：{reqs}")
    if not args.write:
        print("（dry-run：加 --write 落盘）")
        return 0
    PLAN.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")
    print("已写盘", PLAN)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
