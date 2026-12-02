"""ARCH rev67 的评审占位（REQ-100 口径；M10B 的 REQ-187 切点前允许占位）。"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import review_placeholder  # noqa: E402

TZ = timezone(timedelta(hours=8))


def arch_digest() -> str:
    text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    block = re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1)
    value = json.loads(block)
    value.pop("confirmation", None)
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def main() -> int:
    now = datetime.now(TZ).replace(microsecond=0).isoformat()
    digest = arch_digest()
    placeholder = review_placeholder.make_placeholder(
        "arch", "ARCH-0001", 67, digest,
        reason="REQ-100：ARCH rev67 只做 M10A 收口后的棘轮重钉（基线冻结到实测），待 M10B 独立评审",
        target_milestone="M10B", created_by="supervisor", at=now)
    target = ROOT / "reviews" / "ARCH-0001.rev67.placeholder.json"
    target.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"digest": digest, "path": str(target.relative_to(ROOT)), "at": now},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
