"""ARCH rev53 登记三件套：grant.recorded + 评审占位 + 打印登记命令。

用法：
    py -X utf8 dispatch/M10/arch-rev53-register.py            # dry-run
    py -X utf8 dispatch/M10/arch-rev53-register.py --write    # 落 grant 与占位
然后跑：py -X utf8 -m codist.arch register arch/ARCH-0001.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import review_placeholder  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

TZ = timezone(timedelta(hours=8))
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"


def arch_digest() -> str:
    text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    block = re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1)
    value = json.loads(block)
    value.pop("confirmation", None)
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    now = datetime.now(TZ).replace(microsecond=0)
    grant = json.loads((ROOT / "dispatch" / "M10" / "arch-rev53.grant.json").read_text(encoding="utf-8"))
    digest = arch_digest()
    placeholder = review_placeholder.make_placeholder(
        "arch", "ARCH-0001", 53, digest,
        reason="REQ-100：ARCH rev53 只做 R1 棘轮冻结到实测 + M10A 已交付模块 grant 转正，待独立评审",
        target_milestone="M10A", created_by="supervisor", at=now.isoformat())
    print(json.dumps({"grant_reason_sha256": hashlib.sha256(grant["payload"]["reason"].encode()).hexdigest()[:16],
                      "arch_digest": digest, "at": now.isoformat()}, ensure_ascii=False, indent=2))
    if not args.write:
        print("（dry-run；加 --write 才写 grant 事件与占位）")
        return 0
    ledger = Ledger(ROOT)
    with ledger.locked():
        written = ledger.append("grant.recorded", grant["actor"], grant["object"], grant["payload"],
                                at=now.isoformat(), locked=True)
    print(f"已写 grant.recorded seq={written['seq']}")
    (ROOT / "reviews" / "ARCH-0001.rev53.placeholder.json").write_text(
        json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("已写 reviews/ARCH-0001.rev53.placeholder.json")
    print("下一步：py -X utf8 -m codist.arch register arch/ARCH-0001.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
