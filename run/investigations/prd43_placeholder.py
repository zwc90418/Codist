import json
import re
import sys
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist.canonical import prd_hash  # noqa: E402

ROOT = Path(r"F:\codist")
block = json.loads(re.search(r"```codist-prd\r?\n(.*?)\r?\n```",
                            (ROOT / "prd/PRD-0001.md").read_text(encoding="utf-8"), re.S).group(1))
doc = {
    "artifact": {"hash": prd_hash(block), "id": "PRD-0001", "kind": "prd", "rev": block["revision"]},
    "at": "2026-11-27T14:12:00+08:00",
    "created_by": "supervisor",
    "prompt": "此处待开发：PRD PRD-0001 rev43 尚未评审。当前为占位，需要一次人工评审，由督导组织；评审结论落 reviews/PRD-0001.rev43.review.json，或在后续里程碑由机器化评审替代。",
    "reason": "rev43 只按 r2 的三条 P1 纠错（取代关系改指 #03#c07、五条条款全量绑定过 strict、撤回 rev41 的误建收据），需求与验收逐字不变；复审 r3 通过后落正式记录。授权：operator@2026-11-27:unattended-M9#REQ142-delta。",
    "schema": "codist/placeholder@1",
    "target_milestone": "M9",
}
path = ROOT / "reviews/PRD-0001.rev43.placeholder.json"
path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("placeholder:", path.relative_to(ROOT), path.stat().st_size, "rev", block["revision"], "hash", doc["artifact"]["hash"])
