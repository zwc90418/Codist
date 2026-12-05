"""M5 D0 校验器：加载 PRD rev22 机器块与评审记录，直接调用机器判据。

用法：``py -3.12 dispatch/M5/D0/validate.py``；0 findings 才算完成。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.canonical import prd_hash  # noqa: E402
from codist.checklist import (  # noqa: E402
    review_record_arch_fit,
    review_record_atomicity,
    review_record_blind_extraction,
    review_record_capabilities,
)
from codist.drawing_parse import parse_document as parse_drawing  # noqa: E402
from codist.evaluate import _produced  # noqa: E402
from codist.prd_duplicates import atomicity_candidates  # noqa: E402  (派工 §4 的 import 行把它写在 checklist，实际定义在 prd_duplicates)
from codist.prd_parse import parse_document  # noqa: E402

RECORD = ROOT / "reviews" / "PRD-0001.rev22.review.json"


def main() -> int:
    block, prd_findings = parse_document(
        (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8"))
    if block is None or prd_findings:
        print(json.dumps({"stage": "prd", "findings": prd_findings}, ensure_ascii=False))
        return 1
    record = json.loads(RECORD.read_text(encoding="utf-8"))

    findings: list[dict[str, str]] = []

    # 记录自述与产物一致性（注册口同款判定）。
    if record.get("schema") != "codist/prd-review@1":
        findings.append({"code": "E_FIELD_OUT_OF_RANGE", "path": "/schema",
                         "message": "schema 必须是 codist/prd-review@1"})
    artifact = record.get("artifact") or {}
    if artifact.get("kind") != "prd" or artifact.get("id") != block.get("prd_id") \
            or artifact.get("rev") != block.get("revision"):
        findings.append({"code": "E_DECISION_INCOMPLETE", "path": "/artifact",
                         "message": "artifact 与 PRD id/rev 不一致"})
    if artifact.get("hash") != prd_hash(block):
        findings.append({"code": "E_PRD_HASH_MISMATCH", "path": "/artifact/hash",
                         "message": "artifact.hash 不等于 PRD 机器块重算值"})

    requirements = block["requirements"]
    req_ids = [row["req_id"] for row in requirements]

    findings += review_record_atomicity(record, atomicity_candidates(requirements))
    findings += review_record_arch_fit(record, req_ids)

    drawings = []
    for path in sorted((ROOT / "drawings").glob("DRW-*.md")):
        dblock, dfindings = parse_drawing(path.read_text(encoding="utf-8"))
        if dblock is None or dfindings:
            findings.append({"code": "E_BLOCK_MISSING", "path": str(path),
                             "message": "图纸机器块不可解析"})
            continue
        drawings.append(dblock)
    produced = _produced(drawings)
    findings += review_record_capabilities(record, produced)

    # 注册前：registered=False（rev22 尚未注册）。
    findings += review_record_blind_extraction(record, registered=False)

    # REQ-89 非专家问答（注册口 review_gate_architecture 会判，这里一并跑）。
    from codist.arch_review import minimal_mode, novice_choice  # noqa: E402

    novice = record.get("architecture_novice")
    findings += novice_choice(novice)
    findings += minimal_mode(novice)

    print(f"prd: {block.get('prd_id')} rev{block.get('revision')} hash={prd_hash(block)}")
    print(f"record: {RECORD.relative_to(ROOT).as_posix()}")
    print(f"requirements: {len(requirements)}  acceptance: {len(block['acceptance'])}")
    print(f"drawings: {len(drawings)}  produced: {sorted(produced)}")
    print(f"atomicity_candidates: {len(atomicity_candidates(requirements))}  "
          f"verdicts: {len(record.get('architecture', {}).get('verdicts', []))}")
    print(f"FINDINGS: {len(findings)}")
    for item in findings:
        print(f"  {item['code']} {item['path']}: {item['message']}")
    return 0 if not findings else 2


if __name__ == "__main__":
    raise SystemExit(main())
