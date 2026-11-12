"""给 ARCH rev17 落评审占位（照 dispatch/M6/arch_placeholder.py 的做法）。

占位 hash 用 arch_schema.content_digest：与 arch register 的 arch_hash 同一口径
（块去掉 confirmation）。

仓库根从脚本位置推导（dispatch/PIN-REV31/<本文件> → parents[2]），不写机器路径；
换 checkout 仍可用；`--root` 可显式覆盖，`--dry-run` 只打印不落盘。
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re

from codist import review_placeholder as rp
from codist.arch_schema import content_digest

ROOT = pathlib.Path(__file__).resolve().parents[2]
REVISION = 17


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ARCH 评审占位（placeholder@1）")
    parser.add_argument("--root", default=str(ROOT))
    parser.add_argument("--dry-run", action="store_true", help="只打印 hash，不写占位")
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).resolve()

    text = (root / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    assert match is not None, "ARCH-0001.md 里找不到 codist-arch 机器块"
    block = json.loads(match.group(1))
    digest = content_digest(block)
    print("revision", block["revision"], "prd", block["prd"])
    print("arch_hash", digest)
    assert block["revision"] == REVISION, f"机器块 revision={block['revision']}，期望 {REVISION}"

    existing = rp.load_placeholder(root, "ARCH-0001", REVISION)
    if args.dry_run:
        actual = (existing or {}).get("artifact", {}).get("hash")
        print("占位 hash", actual, "一致" if actual == digest else "不一致")
        return 0 if actual == digest else 1

    data = rp.make_placeholder(
        kind="arch",
        artifact_id="ARCH-0001",
        revision=REVISION,
        digest=digest,
        reason=(
            "机械重钉：ARCH rev17 只把上游 pin 从 PRD rev30 换到 rev31；组件、层、依赖、"
            "technology、build_buy 与 ADR 不变。按 REQ-100 落占位债，待督导组织评审。"
        ),
        target_milestone="M6",
        created_by="supervisor",
        at="2026-11-12T22:22:30+08:00",
    )
    print("wrote", rp.write_placeholder(root, data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
