"""给 M9 的 5 张图纸（6 个注册版本）补 REVIEW-DEBT 覆盖条目。

收口检查要求：每张已注册图纸都要在债务清单里有条目（要么登记债务，要么写明已评审）。
现状：DRW-0042/0043/0044/0045/0046(rev1,rev2) 都不在清单里 → E_REVIEW_DEBT_COVERAGE。

每条的写法：
- 已施工并验收的（0042/0043/0045/0046-rev2）：status=reviewed，reason 指向真实存在的 code 评审记录 +
  收口 seq；遗留 P2 已转 DRW-0047 的写明。
- 未施工的（0044、0046-rev1）：status=placeholder，reason 说明它从未激活/已被承接；
  placeholder 文档由注册流水线落过，校验要求哈希一致。
"""

import json
import pathlib
import sys

sys.path.insert(0, "src")

from codist import review_debt

ROOT = pathlib.Path(".")
path = ROOT / "reviews/REVIEW-DEBT.json"
doc = json.loads(path.read_text(encoding="utf-8"))

NEW = [
    {
        "artifact": {"kind": "drawing", "id": "DRW-0042", "rev": 1,
                     "hash": "79211b2abaf1316bad321e5ffecd48ce56e12993a8a60b1221e63b3eddcf4fa6"},
        "status": "reviewed",
        "owner": "supervisor",
        "due": "2026-12-30",
        "target_milestone": "M9",
        "reason": "DRW-0042/T01 验收：code 评审 reviews/D-7b71a743f7dc4374b2d8c8e84ca1daf2-r3.json"
                  "（pass-with-notes）后收口（ledger seq 1110）；其 6 条 P2 已核销，"
                  "遗留 1 条（D-7b71a743 F-02）转入 DRW-0047。",
    },
    {
        "artifact": {"kind": "drawing", "id": "DRW-0043", "rev": 1,
                     "hash": "954297193e1285e21221b72c57a37d12a164694dd1dea3ff2f552f6a43446ac1"},
        "status": "reviewed",
        "owner": "supervisor",
        "due": "2026-12-30",
        "target_milestone": "M9",
        "reason": "DRW-0043/T02 验收：code 评审 reviews/D-0ab6efd0d27d43439388702548df2334-r2.json"
                  "（pass-with-notes）后收口（ledger seq 1127）；其 3 条 P2 已核销，"
                  "遗留 1 条（D-0ab6efd0 F-02）转入 DRW-0047。",
    },
    {
        "artifact": {"kind": "drawing", "id": "DRW-0044", "rev": 1,
                     "hash": "22a7b350a26cf3918fa40c47470cabace809030b51d812460d5b3e56ba2224b3"},
        "status": "placeholder",
        "owner": "supervisor",
        "due": "2026-12-30",
        "target_milestone": "M9",
        "reason": "从未激活：引脚停在 PRD rev43 / ARCH rev47，与当前权威不同，督导引脚判据无法放行；"
                  "其任务（8 条 P2）已由 DRW-0046 承接并完成，本图不再施工。",
    },
    {
        "artifact": {"kind": "drawing", "id": "DRW-0045", "rev": 1,
                     "hash": "826e1503e76f26962cd97b947214f5a7c7ea21d9eb9546fe2486519a6213f7b8"},
        "status": "reviewed",
        "owner": "supervisor",
        "due": "2026-12-30",
        "target_milestone": "M9",
        "reason": "DRW-0045/T01 验收：宿主桥自审 reviews/D-512b3c0c18644bf48171c724d97a4343.json"
                  "（pass-with-notes）后收口（ledger seq 1173）；5 条 handoff P2 落在 DRW-0045 债务条目下，"
                  "由 DRW-0047 收尾。",
    },
    {
        "artifact": {"kind": "drawing", "id": "DRW-0046", "rev": 1,
                     "hash": "48a2b2d54f006700d81dc752d39904ddf57681e5efdd3b674031eecbd2c9b5cd"},
        "status": "placeholder",
        "owner": "supervisor",
        "due": "2026-12-30",
        "target_milestone": "M9",
        "reason": "rev1 未施工即被 rev2 取代（rev2 把 D-11 从只读改为夹具适配）；施工与验收在 rev2 上完成。",
    },
    {
        "artifact": {"kind": "drawing", "id": "DRW-0046", "rev": 2,
                     "hash": "c1222be1a42d3e9810282ec2f856f63cd26a738866e1f2f13cd44193550d90f9"},
        "status": "reviewed",
        "owner": "supervisor",
        "due": "2026-12-30",
        "target_milestone": "M9",
        "reason": "DRW-0046/T01 验收：三轮宿主桥自审 reviews/D-dd7c057b2afd41d895c55381572186db-r3.json"
                  "（pass-with-notes，0 P0/P1/P2）后收口（ledger seq 1188）；8 条 P2 已核销。",
    },
]

existing = {(item["artifact"]["kind"], item["artifact"]["id"], item["artifact"]["rev"]) for item in doc["items"]}
added = 0
for item in NEW:
    key = (item["artifact"]["kind"], item["artifact"]["id"], item["artifact"]["rev"])
    if key in existing:
        print("skip existing", key)
        continue
    doc["items"].append(item)
    added += 1

doc["items"].sort(key=lambda it: (it["artifact"]["kind"], it["artifact"]["id"], it["artifact"]["rev"]))
doc["updated_at"] = "2026-11-29T06:10:00+08:00"
doc["note"] = doc.get("note", "") + " 2026-11-29：补登 M9 的 DRW-0042/0043/0044/0045/0046(re1,rev2) 覆盖条目。"
path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("added:", added, "total items:", len(doc["items"]))

findings = review_debt.check(ROOT)
print("review_debt.check findings:", len(findings))
for f in findings[:12]:
    print(" ", f["code"], f["path"], f["message"][:130])
