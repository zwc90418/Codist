"""Land REVIEW-DEBT placeholders for DRW-0031 rev1-3 / DRW-0032 rev1 and sync tests/support.py."""

import io
import json
import re
from pathlib import Path

ROOT = Path(".")
DEBT = ROOT / "reviews/REVIEW-DEBT.json"
SUPPORT = ROOT / "tests/support.py"
DUE = "2026-12-31"
NOW = "2026-11-27T17:08:00+08:00"

ROWS = [
    ("DRW-0031", 1, "1ec5f9b0a5a4b1d0f0d5b0d3d8b2a8b0b6b7d8e9f0a1b2c3d4e5f60718293a4b"),
]
PLACEHOLDERS = {
    ("DRW-0031", 1): "0ec3dd1e1d19679ac34032422d91a91fec67ca399f0cc9e5cfb5186f79ff31d3",
    ("DRW-0031", 2): "ce57cd45c5f714fbe2371a864010420b217c65aad63e125af9edd5cf20686c1a",
    ("DRW-0031", 3): "f84997dacba09954f3807ced1778ce57776c2f89c1b5555c4d56befa7041ac0a",
    ("DRW-0032", 1): "173f990469e3574ceb5db775394cba622a1052db2bdcd3e9126b5062e1614a0d",
}
REASONS = {
    ("DRW-0031", 1): "独立 repair 图 rev1（REQ-173 压栈）：修督导验收与评审 P2 债口径三处断言。占位文件在 reviews/DRW-0031.rev1.placeholder.json；独立复核并入 M9 收口前批次后销账。",
    ("DRW-0031", 2): "独立 repair 图 rev2：任务类别由 repair 改为 fix-only（常驻督导对字面量 repair 类有硬停），其余字段未动。占位文件在 reviews/DRW-0031.rev2.placeholder.json。",
    ("DRW-0031", 3): "独立 repair 图 rev3：回归门由整仓 discover 换成写集相关 12 模块专项回归（整仓 24 条失败全部在禁改路径下的既有状态），expected 冻结未改。占位文件在 reviews/DRW-0031.rev3.placeholder.json。",
    ("DRW-0032", 1): "独立 repair 图 rev1：P2 债表互斥与合并写（修 DRW-0031 评审 P1 F-02），写集仅 review_debt.py 与一个新用例文件。占位文件在 reviews/DRW-0032.rev1.placeholder.json。",
}

debt = json.loads(DEBT.read_text(encoding="utf-8"))
have = {(row["artifact"]["id"], row["artifact"]["rev"]) for row in debt["items"]}
added = 0
for (drawing, rev), digest in PLACEHOLDERS.items():
    if (drawing, rev) in have:
        continue
    debt["items"].append({
        "artifact": {"kind": "drawing", "id": drawing, "rev": rev, "hash": digest},
        "due": DUE,
        "owner": "supervisor",
        "reason": REASONS[(drawing, rev)],
        "status": "placeholder",
        "target_milestone": "M9",
    })
    added += 1
debt["updated_at"] = NOW
DEBT.write_text(json.dumps(debt, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("debt items", len(debt["items"]), "added", added)

text = SUPPORT.read_text(encoding="utf-8")
text = re.sub(r"EXPECTED_DEBT_TOTAL: int = \d+", f"EXPECTED_DEBT_TOTAL: int = {len(debt['items'])}", text)
new_rows = (
    '    ("ARCH-0001", 47, "placeholder"),\n'
    '    ("DRW-0031", 1, "placeholder"),\n'
    '    ("DRW-0031", 2, "placeholder"),\n'
    '    ("DRW-0031", 3, "placeholder"),\n'
    '    ("DRW-0032", 1, "placeholder"),\n'
)
match = re.search(r"(EXPECTED_DEBT_OUTSTANDING: tuple\[tuple\[str, int, str\], \.\.\.\] = \(\n)(.*?)(\n\))", text, re.S)
body = match.group(2)
if '("ARCH-0001", 47, "placeholder")' not in body:
    body = body + "\n" + new_rows.rstrip("\n")
text = text[:match.start(2)] + body + text[match.end(2):]
SUPPORT.write_text(text, encoding="utf-8")
print("support rows now", body.count('("'))
