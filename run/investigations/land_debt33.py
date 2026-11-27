"""Land REVIEW-DEBT placeholder for DRW-0033 rev1 and sync tests/support.py."""

import io
import json
import re
from pathlib import Path

DEBT = Path("reviews/REVIEW-DEBT.json")
SUPPORT = Path("tests/support.py")
NOW = "2026-11-27T17:49:00+08:00"
HASH = "bbf2501e1108d999a84f5d9a4985cbf692b4519e06a672c156694c6968ee98bf"
REASON = ("独立 repair 图 rev1：把争议事件与债表状态推进收成一次持锁调用（DRW-0032 第2轮 P1 F-01），"
          "写集为评审入口、债务模块与一个新用例文件。占位文件在 reviews/DRW-0033.rev1.placeholder.json。")

debt = json.loads(DEBT.read_text(encoding="utf-8"))
if not any(r["artifact"]["id"] == "DRW-0033" for r in debt["items"]):
    debt["items"].append({
        "artifact": {"kind": "drawing", "id": "DRW-0033", "rev": 1, "hash": HASH},
        "due": "2026-12-31", "owner": "supervisor", "reason": REASON,
        "status": "placeholder", "target_milestone": "M9",
    })
debt["updated_at"] = NOW
DEBT.write_text(json.dumps(debt, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

text = SUPPORT.read_text(encoding="utf-8")
text = re.sub(r"EXPECTED_DEBT_TOTAL: int = \d+", f"EXPECTED_DEBT_TOTAL: int = {len(debt['items'])}", text)
match = re.search(r"(EXPECTED_DEBT_OUTSTANDING: tuple\[tuple\[str, int, str\], \.\.\.\] = \(\n)(.*?)(\n\))", text, re.S)
body = match.group(2)
if '("DRW-0033", 1, "placeholder")' not in body:
    body = body + '\n    ("DRW-0033", 1, "placeholder")'
text = text[: match.start(2)] + body + text[match.end(2):]
SUPPORT.write_text(text, encoding="utf-8")
print("debt items", len(debt["items"]), "support rows", body.count('("'))
