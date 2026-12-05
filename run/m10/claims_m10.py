"""M10 讨论文档 290 条条款的判定（2026-11-29）。

把 ``codist.claims init`` 建出的骨架补齐为完整条目（text/kind/digests + 判定）：
- #01/#17/#21 的三个锚点整体判 out_of_scope（非独立需求 / 移出 M10 / 决定记录）；
- 其余 19 个锚点的条款判 prd，回指该锚点预占的 REQ-183..REQ-201。

幂等：只覆盖 ``2026-11-29-m10-release.md`` 的条款，其他文档原样保留。
"""

from __future__ import annotations

import json
from pathlib import Path

from codist import claims_store

ROOT = Path(__file__).resolve().parents[2]
CLAIMS = ROOT / "reqdiscuss/codist/claims.json"
DOC = "2026-11-29-m10-release.md"
PREFIX = "codist/2026-11-29-m10-release#"

OUT_OF_SCOPE = {
    1: "随锚点 #01 判为非独立需求：本节是来源、排期边界与「明确不做」清单，不承载单独 REQ。",
    17: "随锚点 #17 判为 out_of_scope：操作员 2026-11-29 决定把样例项目移出 M10，0.1.1 首图，0.1.0 发布判据另行改写。",
    21: "随锚点 #21 判为操作员决定记录：Q1–Q7 与六项追加决定已落进各节正文，本节不承载单独 REQ。",
}

REQ_MAP = {n: f"REQ-{n + 181}" for n in range(2, 17)}
REQ_MAP.update({18: "REQ-198", 19: "REQ-199", 20: "REQ-200", 22: "REQ-201"})


def main() -> None:
    documents = [c for c in claims_store.document_claims(ROOT / "reqdiscuss/codist") if c["file"] == DOC]
    document = json.loads(CLAIMS.read_text(encoding="utf-8"))
    claims = document["claims"]
    updated = 0
    for item in documents:
        claim_id, anchor = item["id"], item["anchor"]
        number = int(anchor.rsplit("#", 1)[1])
        entry = {
            "anchor": anchor,
            "digest": item["digest"],
            "full_digest": item["full_digest"],
            "kind": item["kind"],
            "section_digest": item["section_digest"],
            "text": item["text"],
        }
        if number in OUT_OF_SCOPE:
            entry["verdict"] = "out_of_scope"
            entry["reason"] = OUT_OF_SCOPE[number]
        else:
            entry["verdict"] = "prd"
            entry["target"] = REQ_MAP[number]
        claims[claim_id] = entry
        updated += 1
    CLAIMS.write_text(
        json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"更新 {updated} 条条款判定；claims 共 {len(claims)} 条")


if __name__ == "__main__":
    main()
