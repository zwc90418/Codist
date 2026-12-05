"""生成 ARCH rev15 占位记录（用 review_placeholder 的模板，不许手写 prompt）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist import review_placeholder  # noqa: E402
from codist.arch_schema import content_digest  # noqa: E402

ARCH = ROOT / "arch" / "ARCH-0001.md"


def main() -> int:
    text = ARCH.read_text(encoding="utf-8")
    start = text.index("```codist-arch") + len("```codist-arch")
    end = text.index("\n```", start)
    data = json.loads(text[start:end])
    digest = content_digest(data)
    placeholder = review_placeholder.make_placeholder(
        "arch", "ARCH-0001", 15, digest,
        reason="rev15 只改 prd pin 与 confirmation；组件 req_refs 与 arch@4 在 M5B 施工后由下一版登记。",
        target_milestone="M5B",
        created_by="supervisor",
        at="2026-11-09T20:05:00+08:00",
    )
    path = review_placeholder.write_placeholder(ROOT, placeholder)
    print("arch hash", digest, "placeholder", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
