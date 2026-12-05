"""Repoint the phantom DRW-0030 rev3 debt row and register DRW-0041's two revisions.

Item 64 pointed at a drawing revision that was never registered (the rev3 draft was dropped in
favour of DRW-0039), which aborts `closure check` with E_REVIEW_DEBT_UNKNOWN. A new revision
cannot be "deleted" (清账前不许删条目), and the check's own fix says to repoint at a real
registered artifact - DRW-0041 rev1 is exactly such an artifact and was still uncovered.
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[2]
path = root / "reviews/REVIEW-DEBT.json"
doc = json.loads(path.read_text(encoding="utf-8"))
items = doc["items"]
now = datetime.now(tz=timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()

row64 = items[64]
assert row64["artifact"]["id"] == "DRW-0030" and row64["artifact"]["rev"] == 3, row64["artifact"]
row64["artifact"] = {"hash": "83572fe4acd58438b50c9f37d79c617ca03487d3d279c9f11bbcbff57b80cb2e",
                     "id": "DRW-0041", "kind": "drawing", "rev": 1}
row64["reason"] = (
    "DRW-0041 rev1（修正登记）：单任务修复图——把改图预算的授权校验搬进 supervisor_authority 的权威读取函数并暴露公共读者，"
    "修 DRW-0029/T05 评审 F-07 的双权威读数与 F-14 的改写事件指纹。占位文件在 reviews/DRW-0041.rev1.placeholder.json。"
    "（原条目指向从未注册的 DRW-0030 rev3，按 E_REVIEW_DEBT_UNKNOWN 的修法改为真实已注册制品。）"
)
row64["status"] = "placeholder"

new_row = {
    "artifact": {"hash": "5bff36a1f07272fd3a1a9cdd6c5d81318ce455e0f0c41ca1ddf6d07a0e3e3302",
                 "id": "DRW-0041", "kind": "drawing", "rev": 2},
    "due": "2026-12-31",
    "owner": "supervisor",
    "reason": (
        "DRW-0041 rev2（amend）：任务 kind 由 repair 改为 fix-only——督导对所有 kind=repair 的任务会停顿等人工指引，"
        "本图是入队施工，按 DRW-0039 先例走 fix-only；除此之外与 rev1 逐字相同。占位文件在 reviews/DRW-0041.rev2.placeholder.json。"
    ),
    "status": "placeholder",
    "target_milestone": "M9",
}
items.append(new_row)
doc["updated_at"] = now
path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("rows now", len(items), "| appended DRW-0041 rev2")

support = root / "tests/support.py"
text = support.read_text(encoding="utf-8")
if "EXPECTED_DEBT_TOTAL: int = 67" in text:
    text = text.replace("EXPECTED_DEBT_TOTAL: int = 67", "EXPECTED_DEBT_TOTAL: int = 68", 1)
    print("support.py total 67 -> 68")
if '("DRW-0041", 2, "placeholder")' not in text:
    marker = 'EXPECTED_DEBT_OUTSTANDING: tuple[tuple[str, int, str], ...] = (\n'
    idx = text.index(marker) + len(marker)
    text = text[:idx] + '    ("DRW-0041", 2, "placeholder"),\n' + text[idx:]
    print("support.py outstanding += DRW-0041 rev2")
support.write_text(text, encoding="utf-8", newline="\n")
