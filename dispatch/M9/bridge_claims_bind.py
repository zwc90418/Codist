"""给 bridge 文档的 20 条条款写判定并补齐 kind/text/full_digest/section_digest 绑定。"""

import json
from pathlib import Path

from codist import claims_store

DOC_KEY = "codist/2026-11-29-review-execution-bridge"
VERDICTS = {
    "#01": ("out_of_scope", "背景叙述：记录实测证据与调查结论，不是可执行需求", None),
    "#02": ("prd", "决策条款：评审执行位置移到宿主，落成 REQ-182", "REQ-182"),
    "#03": ("out_of_scope", "边界叙述：明确不做的事与 M10 顺延，不构成新需求", None),
    "#04": ("out_of_scope", "取舍记录：操作员拒绝「忽略规则的跳过态」，理由已冻结，不构成新需求", None),
}

documents = [doc for doc in claims_store.document_claims("reqdiscuss/codist")
             if str(doc.get("id", "")).startswith(DOC_KEY)]
path = Path("reqdiscuss/codist/claims.json")
data = json.loads(path.read_text(encoding="utf-8"))
claims = data["claims"]

bound = 0
for document in documents:
    claim_id = document["id"]
    tag = "#" + document["anchor"].rsplit("#", 1)[-1]
    verdict, reason, target = VERDICTS[tag]
    entry = claims.get(claim_id) or {"anchor": document["anchor"], "digest": document["digest"]}
    entry.update({
        "anchor": document["anchor"],
        "digest": document["digest"],
        "kind": document["kind"],
        "text": document["text"],
        "full_digest": document["full_digest"],
        "section_digest": document["section_digest"],
        "verdict": verdict,
        "reason": reason,
    })
    if document["kind"] == "heading":
        entry["basis"] = "section"
    if target:
        entry["target"] = target
    else:
        entry.pop("target", None)
    claims[claim_id] = entry
    bound += 1

data["claims"] = claims
path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8", newline="\n")
print("bound", bound, "of", len(documents))
