"""给 bridge 讨论文档的全部条款写判定（保留 init 生成的绑定字段）。"""

import json
from pathlib import Path

DOC = "codist/2026-11-29-review-execution-bridge"
path = Path("reqdiscuss/codist/claims.json")
document = json.loads(path.read_text(encoding="utf-8"))
claims = document["claims"]

VERDICTS = {
    "#01": ("out_of_scope", "背景叙述：记录实测证据与调查结论，不是可执行需求", None),
    "#02": ("prd", "决策条款：评审执行位置移到宿主，落成 REQ-182", "REQ-182"),
    "#03": ("out_of_scope", "边界叙述：明确不做的事与 M10 顺延，不构成新需求", None),
    "#04": ("out_of_scope", "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求", None),
}
count = 0
for key, value in claims.items():
    if DOC not in key:
        continue
    tag = "#" + value["anchor"].rsplit("#", 1)[-1]
    if tag not in VERDICTS:
        raise SystemExit(f"未判定锚点 {key}")
    verdict, reason, target = VERDICTS[tag]
    value["verdict"] = verdict
    value["reason"] = reason
    if target:
        value["target"] = target
    else:
        value.pop("target", None)
    count += 1
path.write_text(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8", newline="\n")
print("judged", count)
