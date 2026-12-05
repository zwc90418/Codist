"""生成 DRW-0014 rev1 的评审占位（`codist/placeholder@1`）。

占位是**注册门**的必需项（`review_placeholder.require_record(kind="drawing")`），
不是本图产物：默认只写到 `dispatch/M4/A4/registration/`，由督导在注册时复制到
`reviews/DRW-0014.rev1.placeholder.json`。`--root` 可以指向临时副本做干跑。

用法：
    py -3 dispatch/M4/A4/tools/make_placeholder.py
    py -3 dispatch/M4/A4/tools/make_placeholder.py --root <tmp>
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import review_placeholder  # noqa: E402
from codist.drawing_parse import parse_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402

CANDIDATE = Path("dispatch/M4/A4/DRW-0014.candidate.md")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="dispatch/M4/A4/registration")
    parser.add_argument("--candidate", default=str(CANDIDATE))
    parser.add_argument("--at", default="2026-11-06T03:40:00+08:00")
    args = parser.parse_args(argv)
    block, findings = parse_document(Path(args.candidate).read_text(encoding="utf-8"))
    if block is None or findings:
        print(f"候选不可解析：{findings}", file=sys.stderr)
        return 2
    digest = drawing_hash(block)
    data = review_placeholder.make_placeholder(
        "drawing", block["drawing_id"], block["revision"], digest,
        reason="M4 图纸候选：机器门之外的“任务边界/顺序/AC 认领是否真实”由评审判断；"
               "本轮由 codex 只读评审，结论见 dispatch/M4/A4/codex.md。",
        target_milestone="M4",
        created_by="supervisor",
        at=args.at,
    )
    path = review_placeholder.write_placeholder(args.root, data)
    print(f"wrote {path}")
    print(f"artifact=drawing {block['drawing_id']} rev{block['revision']} hash={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
