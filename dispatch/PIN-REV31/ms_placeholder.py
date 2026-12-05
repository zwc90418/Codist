"""给 MILESTONES rev22 落评审占位（照 dispatch/M6/ms_placeholder.py 的做法）。

计划没有自己的 revision 字段：下一次 confirm 的 revision 由账本
``milestones.confirmed`` 的最大 object.rev + 1 派生，所以这里直接用 milestones.next_rev。
hash 口径与 confirm 的评审门一致：``content_hash(plan_document(block))``，不是原始机器块。

仓库根从脚本位置推导（dispatch/PIN-REV31/<本文件> → parents[2]），不写机器路径；
换 checkout 仍可用；`--root` 可显式覆盖，`--dry-run` 只打印不落盘。
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re

from codist import milestones as ms
from codist import review_placeholder as rp
from codist.canonical import content_hash
from codist.ledger_store import Ledger

ROOT = pathlib.Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="MILESTONES 评审占位（placeholder@1）")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--revision", type=int, default=None,
                        help="显式指定要核对的 rev（缺省用账本派生的下一次 confirm rev）")
    parser.add_argument("--dry-run", action="store_true", help="只打印 hash，不写占位")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).resolve()

    text = (root / "docs" / "MILESTONES.draft.md").read_text(encoding="utf-8")
    match = re.search(r"```codist-milestones\n(.*?)\n```", text, re.S)
    assert match is not None, "MILESTONES.draft.md 里找不到 codist-milestones 机器块"
    block = json.loads(match.group(1))
    events = list(Ledger(root).verified_events())
    revision = args.revision if args.revision is not None else ms.next_rev(events)
    digest = content_hash(ms.plan_document(block))
    print("prd", block["prd"], "arch", block["arch"])
    print("next_rev", revision, "digest", digest)

    existing = rp.load_placeholder(root, "MILESTONES", revision)
    if args.dry_run:
        actual = (existing or {}).get("artifact", {}).get("hash")
        print("占位 hash", actual, "一致" if actual == digest else "不一致")
        return 0 if actual == digest else 1

    data = rp.make_placeholder(
        kind="milestones",
        artifact_id="MILESTONES",
        revision=revision,
        digest=digest,
        reason=(
            "机械重钉：计划只把 prd pin 从 rev30 换到 rev31、arch pin 从 rev16 换到 rev17；"
            "10 个里程碑、REQ→里程碑映射与 scale_hint 不变。按 REQ-100 落占位债，待督导组织评审。"
        ),
        target_milestone="M6",
        created_by="supervisor",
        at="2026-11-12T22:26:00+08:00",
    )
    print("wrote", rp.write_placeholder(root, data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
