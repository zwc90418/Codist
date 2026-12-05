"""给 M8 需求文档追加 6 个补充锚点（一行式，不改语义，只补粒度）。

原因：`codist.sources` 的 REQ↔锚点是「一节一 REQ」（`check_prd` 只用章节级 target），
而本文档 9 个 prd 章节承载 18 个 REQ 目标，必然有 6 个 REQ 无人认领
（E_SRC_REQ_UNMAPPED）。本脚本只在文末追加 6 个补充小节，每个承载一条 REQ，
原有 `#01`…`#11` 编号与正文逐字节不变。

用法：python dispatch/M8/tools/extend_m8_anchors.py [--write]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

DOC = Path("reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md")

SECTIONS = [
    ("code-bundle 受审清单（承载 `REQ-159`）",
     "本地预筛生成 `dispatch/<图>/<任务>/code-bundle.json`（受审文件哈希集、diff 哈希与 `code_facts`），"
     "`codist.review run --type code --artifact <它>` 是唯一签名；改任一受审字节即判旧报告 `stale`。"),
    ("只守禁止写集（承载 `REQ-161`）",
     "派发前对禁止写集（`ledger/**`、`**/REGISTRY.json`、已注册制品确认块）取快照，收尾逐项核查并留痕；"
     "派工合同、沙箱参数与提交门都不得设置允许写集。"),
    ("完工通知与督导回调（承载 `REQ-163`）",
     "任何终态都原子写 `run/inbox/<run_id>.done.json`（终态分类、耗时、收据与报告路径、建议督导动作），"
     "并经窄接口 `SupervisorNotifier` 通知；缺省文件信箱，可选本地命令回调，未配置不阻塞。"),
    ("跳过任务的恢复提示（承载 `REQ-165`）",
     "`deferred` 增可选 `resume_after`（依赖任务 id）；依赖任务一经验收即在 L1/L2 高亮待恢复，"
     "不提前触发、不当作自动恢复，也不另写状态真值。"),
    ("统一 Agent 配置入口（承载 `REQ-167`）",
     "默认 `~/.codist/agents.json`（`CODIST_HOME` 覆盖）加项目级 `<root>/.codist/agents.json` 覆盖，"
     "`codist config` 负责读、写、校验与连通性探针；新写只认 `agents.json`，`reviewers.json` / `worker/*.json` / "
     "`review-reuse.json` 只读兼容，后者在 M9 收口时退役。"),
    ("L3/L4 账本检索与收口清债（承载 `REQ-169`）",
     "`ledger view --tier 3|4`、`ledger query` 与 `stage=close` 的 L4 清债清单；"
     "唯一消费者是 M9 督导自动循环，故随其归 M9。"),
]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    text = DOC.read_text(encoding="utf-8")
    if "## 补充：code-bundle 受审清单" in text:
        print("已追加过，跳过")
        return 0
    block = []
    for title, body in SECTIONS:
        block.append(f"\n## 补充：{title}\n\n- {body}\n")
    addition = "".join(block)
    print(f"将追加 {len(SECTIONS)} 节、{len(addition)} 字节")
    for title, _ in SECTIONS:
        print("  ## 补充：", title)
    if not args.write:
        print("（dry-run：加 --write 落盘）")
        return 0
    if not text.endswith("\n"):
        text += "\n"
    DOC.write_text(text + addition, encoding="utf-8", newline="\n")
    print("已写盘", DOC)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
