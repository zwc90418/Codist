"""给 ARCH-0001 rev20 签字：只在机器块里加 ``confirmation``。

``confirmation`` 不进 ``content_digest``，所以签字前后的 ``arch_hash`` 必须相同
（脚本会自己断言这一点，不相同就退出，不写盘）。
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_schema  # noqa: E402

PATH = ROOT / "arch" / "ARCH-0001.md"
CAPABILITY_REF = "operator@2026-11-18T19:35+08:00:C4-arch-continue"
REASON = (
    "C4：ARCH 升 codist/arch@4（目标/差距/迁移/边界反例/证据 kind/模块 status/mode 与 minimal 豁免），"
    "并把驱动、文件集完整性、规模棘轮、静态时钟、组件边界接进 check/register 共享入口；"
    "rev20 只补新字段与如实上提 rev19 正文的 V1–V12、G-2/G-3、S1–S6，组件/层/模块/ADR 语义不变。"
)

FENCE = re.compile(r"(```codist-arch\n)(.*?)(\n```)", re.S)


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    match = FENCE.search(text)
    if match is None:
        raise SystemExit("找不到 codist-arch 机器块")
    block = json.loads(match.group(2))
    before = arch_schema.content_digest(block)
    if "confirmation" in block:
        raise SystemExit("机器块里已经有 confirmation：不要重复签字")
    stamp = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0)
    block["confirmation"] = {
        "by": "supervisor",
        "at": stamp.isoformat(),
        "capability_ref": CAPABILITY_REF,
        "reason": REASON,
    }
    after = arch_schema.content_digest(block)
    if after != before:
        raise SystemExit(f"签字改变了内容哈希：{before} -> {after}")
    body = json.dumps(block, ensure_ascii=False, indent=2)
    PATH.write_text(text[: match.start(2)] + body + text[match.end(2) :], encoding="utf-8", newline="\n")
    print(json.dumps({"arch_hash": after, "at": block["confirmation"]["at"],
                      "by": "supervisor", "bytes": PATH.stat().st_size}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
