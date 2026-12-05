"""给 DRW-0048 rev1 登记 REVIEW-DEBT 覆盖条目（注册后 review_debt 门要求）。

DRW-0048 是首图：图纸侧只有占位，独立图审随 T01–T04 施工轮按 code 评审落盘；
PRD 侧 rev51 已有全版独立评审记录（reviews/PRD-0001.rev51.review.json，pass-with-notes）。
"""

import json
import pathlib
import sys

sys.path.insert(0, "src")

from codist import review_debt

ROOT = pathlib.Path(".")
PATH = ROOT / "reviews/REVIEW-DEBT.json"
doc = json.loads(PATH.read_text(encoding="utf-8"))

ITEM = {
    "artifact": {
        "kind": "drawing",
        "id": "DRW-0048",
        "rev": 1,
        "hash": "c9b986559bb1eb06fc5c32fe43381ae03c6de7be1f385c941482ae54b1fffaec",
    },
    "status": "placeholder",
    "owner": "supervisor",
    "due": "2026-12-31",
    "target_milestone": "M10A",
    "reason": (
        "DRW-0048 rev1（M10 首图）注册 seq 1308 时只有 reviews/DRW-0048.rev1.placeholder.json；"
        "图纸侧独立评审随 T01–T04 施工轮按 code 评审落盘（到期 M10A 收口）；"
        "PRD 侧依赖已由 reviews/PRD-0001.rev51.review.json（pass-with-notes，202/228 全覆盖）承担。"
    ),
}

items = doc.get("items") or []
if any(
    isinstance(item, dict)
    and item.get("artifact", {}).get("id") == "DRW-0048"
    and item.get("artifact", {}).get("rev") == 1
    for item in items
):
    print("already registered")
else:
    items.append(ITEM)
    doc["items"] = items
    doc["note"] = (doc.get("note", "") + " 2026-11-29：补登 M10 首图 DRW-0048 rev1 覆盖条目。").strip()
    PATH.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("added, total:", len(items))

findings = review_debt.check(ROOT)
print("review_debt.check findings:", len(findings))
for item in findings[:12]:
    print(" ", item["code"], item["path"], item["message"][:140])
