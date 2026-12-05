"""只读诊断：为 claims 机械迁移量尺寸。不写任何权威文件。

用法（在 F:\\codist 下）：
    $env:PYTHONPATH="F:\\codist\\src"; py -X utf8 dispatch/M9/CLAIMS-MIGRATION/analysis.py
"""

from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from codist import claims_check, claims_store, prd_parse  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
DIR = ROOT / "reqdiscuss" / "codist"
CLAIMS = DIR / "claims.json"


def main() -> int:
    data = claims_store.load(CLAIMS)
    claims = data["claims"]
    documents = claims_store.document_claims(DIR)
    doc_by_id = {item["id"]: item for item in documents}
    requirements = {
        item["req_id"]: [r for r in item.get("source_refs") or [] if isinstance(r, str)]
        for item in prd_parse.parse_document(
            (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
        )[0]["requirements"]
    }

    print(f"claims 条目 {len(claims)}；当前切出条款 {len(documents)}；schema {data.get('schema')}")
    fields = collections.Counter()
    for entry in claims.values():
        for key in entry:
            fields[key] += 1
    print("字段出现次数：", dict(fields))

    findings = claims_check.check_strict(claims, documents, requirements)
    by_code = collections.Counter(item["code"] for item in findings)
    print("strict findings：", dict(by_code), "合计", len(findings))

    # 按文档聚合
    per_doc = collections.defaultdict(collections.Counter)
    for item in findings:
        doc = item["path"].split("#")[0]
        per_doc[doc][item["code"]] += 1
    print("\n按文档（前 15）：")
    for doc, counter in sorted(per_doc.items(), key=lambda kv: -sum(kv[1].values()))[:15]:
        print(f"  {doc}: {dict(counter)}")

    # 可机械迁移 vs 残差：比较 entry.text 与当前条款 text
    migratable, mismatch, no_text, missing_entry = 0, [], 0, 0
    digest_mismatch: list[str] = []
    for item in documents:
        entry = claims.get(item["id"])
        if not isinstance(entry, dict):
            missing_entry += 1
            continue
        old = entry.get("text")
        if entry.get("digest") != item.get("digest"):
            digest_mismatch.append(item["id"])
            continue
        if not isinstance(old, str):
            no_text += 1
            migratable += 1          # digest 相同 => 正文没变，可安全补齐
        elif old == item["text"]:
            migratable += 1
        else:
            mismatch.append(item["id"])
    print(f"\n可机械迁移（digest 相同）{migratable}（其中缺 text {no_text}）；"
          f"text 不同（残差）{len(mismatch)}；digest 漂移（需重判）{len(digest_mismatch)}；"
          f"文档有条款但 claims 无条目 {missing_entry}")
    for cid in digest_mismatch:
        print("  digest 漂移:", cid)
    for cid in mismatch[:10]:
        print("  残差:", cid, "|", (claims[cid].get("text") or "")[:60].replace("\n", " "))
    for cid in mismatch[10:]:
        print("  残差:", cid)

    # 文档里有、claims 里没条目的
    absent = [item["id"] for item in documents if item["id"] not in claims]
    if absent:
        print(f"\n缺条目 {len(absent)} 条：")
        for cid in absent[:20]:
            print("  ", cid)

    # 14 条无人认领的 REQ
    claimed = set()
    for item in documents:
        entry = claims.get(item["id"])
        if not isinstance(entry, dict):
            continue
        if entry.get("verdict") == "prd" and entry.get("target") in requirements:
            claimed.add(entry["target"])
    unclaimed = [req for req in sorted(requirements) if req not in claimed]
    print(f"\n无人认领 REQ {len(unclaimed)} 条：")
    for req in unclaimed:
        print(f"  {req}  source_refs={requirements[req]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
