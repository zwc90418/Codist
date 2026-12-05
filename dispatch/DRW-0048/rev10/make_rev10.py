"""生成 DRW-0048 rev10：把 `ledger_core.py` 加进 T03 写集（评审 P1-2 的最后一环）。

run3 已让 `ledger_shapes` 拒绝三种非法组合，但拒绝码被 `ledger_core` 包成 `E_SEGMENT_TAMPERED`；
AC-216/c5 要求三个负例断言 `E_FIELD_OUT_OF_RANGE`，所以这一环必须在写集内收口。

rev10 只动四处：模块条目 `ledger_core`（domain，ARCH rev52 已有）、T03 D-08、`declarations.modified`、
authority `ledger_core#validate_payload` + wiring W-16（EP-03 → 该符号）。

用法：py -X utf8 dispatch/DRW-0048/rev10/make_rev10.py
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import drawing_schema, review_placeholder  # noqa: E402

SOURCE = ROOT / "drawings" / "DRW-0048.md"
OUT = ROOT / "dispatch" / "DRW-0048" / "rev10" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev10.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"

CORE = "src/codist/ledger_core.py"
AUTHORITY = "ledger_core#validate_payload"
MODULE = {"id": "ledger_core", "layer": "domain", "path_prefix": CORE,
          "responsibility": "账本写入与分段校验入口",
          "change_reason": "T03（REQ-190 / AC-216）：block_code_table 版本化任务码的拒绝码按契约透出"}
D08 = {"id": "D-08", "kind": "artifact", "name": CORE,
       "shape": "写入校验在遇到 `block_code_table` 的「版本 + 码」契约违规时，把 `E_FIELD_OUT_OF_RANGE` 原样透出（不再统一包装成 `E_SEGMENT_TAMPERED`）；其它形状/篡改类失败仍返回 `E_SEGMENT_TAMPERED`，既有账本测试不变。",
       "infrastructure": {"owner": "T03", "reason": "AC-216/c5 要求三个负例断言 E_FIELD_OUT_OF_RANGE"},
       "req_refs": ["REQ-190"]}
W16 = {"id": "W-16", "from": "entrypoint:EP-03", "to": AUTHORITY,
       "negative_case": "版本化任务码的拒绝被包装成 `E_SEGMENT_TAMPERED` 时，C-05 必须红（与 W-14 shared-by-design：同一条负例同时证明 shapes 与 core 两个入口）。",
       "e2e": {"cmd": "{python} -m unittest tests.test_m10_redispatch", "expect_exit": 0},
       "negative": {"cmd": "{python} -m unittest tests.test_m10_redispatch.Redispatch.test_v1_readable_and_unversioned_ninth_code_rejected", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}}


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    block = json.loads(match.group(1))
    if block["revision"] != 9:
        raise SystemExit(f"expected revision 9, got {block['revision']}")
    block["revision"] = 10

    modules = block["architecture"]["modules"]
    if MODULE["id"] not in {item["id"] for item in modules}:
        modules.append(MODULE)
    t03 = next(item for item in block["tasks"] if item["task_id"] == "T03")
    if CORE not in {item["name"] for item in t03["deliverables"]}:
        t03["deliverables"].append(D08)
    if CORE not in {entry["path"] for entry in t03["declarations"]["modified"]}:
        t03["declarations"]["modified"].append(
            {"path": CORE, "reason": "T03：block_code_table 版本化契约的拒绝码透出（评审 P1-2 收口）"})
    if AUTHORITY not in t03["declarations"]["authority_of"]:
        t03["declarations"]["authority_of"].append(AUTHORITY)
    wiring = block["architecture"]["wiring"]
    if W16["id"] not in {edge.get("id") for edge in wiring}:
        wiring.append(W16)

    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": "0" * 64}
    block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
    digest = block["confirmation"]["drawing_hash"]
    placeholder = review_placeholder.make_placeholder(
        "drawing", "DRW-0048", 10, digest,
        reason="DRW-0048 rev10：T03 写集增 ledger_core（block_code_table 拒绝码按契约透出）",
        target_milestone="M10A", created_by="supervisor", at=AT)
    PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text[:match.start()] + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2)
                   + "\n```" + text[match.end():], encoding="utf-8")
    print(json.dumps({"candidate": str(OUT), "revision": 10, "drawing_hash": digest, "at": AT}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
