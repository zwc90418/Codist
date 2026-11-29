"""修 REVIEW-DEBT：给两条 placeholder 条目补真实证据路径，并补登 DRW-0047 rev1。"""

import json
import pathlib
import sys

sys.path.insert(0, "src")

from codist import review_debt

ROOT = pathlib.Path(".")
path = ROOT / "reviews/REVIEW-DEBT.json"
doc = json.loads(path.read_text(encoding="utf-8"))

PATCH = {
    ("drawing", "DRW-0044", 1): "从未激活：引脚停在 PRD rev43 / ARCH rev47，与当前权威不同，督导引脚判据无法放行；"
                                 "其任务（8 条 P2）已由 DRW-0046 承接并完成，本图不再施工。"
                                 "占位见 reviews/DRW-0044.rev1.placeholder.json。",
    ("drawing", "DRW-0046", 1): "rev1 未施工即被 rev2 取代（rev2 把 D-11 从只读改为夹具适配）；"
                                 "施工与验收在 rev2 上完成。占位见 reviews/DRW-0046.rev1.placeholder.json。",
}
for item in doc["items"]:
    key = (item["artifact"]["kind"], item["artifact"]["id"], item["artifact"]["rev"])
    if key in PATCH:
        item["reason"] = PATCH[key]
        print("patched", key)

keys = {(i["artifact"]["kind"], i["artifact"]["id"], i["artifact"]["rev"]) for i in doc["items"]}
if ("drawing", "DRW-0047", 1) not in keys:
    doc["items"].append({
        "artifact": {"kind": "drawing", "id": "DRW-0047", "rev": 1,
                     "hash": "0737f403c3757e5be39ac578aa6e8b910124145ea42b334a0636907a511357db"},
        "status": "placeholder",
        "owner": "supervisor",
        "due": "2026-12-30",
        "target_milestone": "M9",
        "reason": "M9 收口最后一张修复图（评审桥 5 条 + 督导面 8 条），刚注册、施工中；"
                  "占位见 reviews/DRW-0047.rev1.placeholder.json，验收后补 @2 评审记录。",
    })
    print("appended DRW-0047 rev1")

doc["items"].sort(key=lambda it: (it["artifact"]["kind"], it["artifact"]["id"], it["artifact"]["rev"]))
doc["updated_at"] = "2026-11-29T06:12:00+08:00"
path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

findings = review_debt.check(ROOT)
print("review_debt.check findings:", len(findings))
for f in findings[:12]:
    print(" ", f["code"], f["path"], f["message"][:130])
