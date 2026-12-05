"""按「运行时最新已注册版本」重钉 pins（PRD/ARCH 都从账本与快照现算，不手抄哈希）。

现场：PRD-0001 已注册 rev33（seq244）、ARCH-0001 已注册 rev19（seq245，钉 PRD rev33）。
脚本先断言「最新已注册」== 账本里能读到的最大值，再取 `registered_content_hash` 逐字写进
机器块；两次调用之间账本若再变，断言会失败而不是写下一个过期值。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from codist import arch_impact, milestones
from codist.ledger_store import Ledger
from codist import review_store

PATH = Path("docs/MILESTONES.draft.md")
FENCE = "```codist-milestones\n"
CLOSE = "\n```"
PRD_ID = "PRD-0001"
ARCH_ID = "ARCH-0001"


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    head, rest = text.split(FENCE, 1)
    body, tail = rest.split(CLOSE, 1)
    block = json.loads(body)

    events = list(Ledger(".").verified_events())
    prd_revs = milestones.registered_prd(events, PRD_ID)
    arch_revs = arch_impact.registered_arch(events, ARCH_ID)
    prd_rev, arch_rev = max(prd_revs), max(arch_revs)
    if (prd_rev, arch_rev) != (33, 19):
        print(f"最新已注册版本不是预期的 (33,19)：({prd_rev},{arch_rev})")
        return 3
    prd_hash = review_store.registered_content_hash(".", "prd", PRD_ID, prd_rev)
    arch_hash = review_store.registered_content_hash(".", "arch", ARCH_ID, arch_rev)
    if prd_hash != prd_revs[prd_rev].get("prd_hash"):
        print("PRD 内容哈希与账本事件不符")
        return 3
    if arch_hash != arch_revs[arch_rev].get("arch_hash"):
        print("ARCH 内容哈希与账本事件不符")
        return 3

    before = {m["id"]: (m["req_refs"], m["after"], m["from_state"], m["to_state"])
              for m in block["milestones"]}
    block["prd"] = {"id": PRD_ID, "rev": prd_rev, "hash": prd_hash}
    block["arch"] = {"id": ARCH_ID, "rev": arch_rev, "hash": arch_hash}
    after = {m["id"]: (m["req_refs"], m["after"], m["from_state"], m["to_state"])
             for m in block["milestones"]}
    assert before == after, "里程碑内容被改动了"
    PATH.write_bytes((head + FENCE + json.dumps(block, ensure_ascii=False, indent=2)
                      + CLOSE + tail).encode("utf-8"))
    print(f"pins -> {PRD_ID} rev{prd_rev} {prd_hash[:12]}… / "
          f"{ARCH_ID} rev{arch_rev} {arch_hash[:12]}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
