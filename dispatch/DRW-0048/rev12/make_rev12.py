"""生成 DRW-0048 rev12：把 `ledger_store.py` 加进 T03 写集（评审 r2 的 P1-3）。

r2 的第三条 P1：`ledger_store:317` 写入端只检查 `object.kind` 属于全局闭集，随后只把 payload
交给码表校验；于是「`@2/BLOCK_NO_ROUTE` payload + `object.kind='system'`」仍可写入，
而收敛回放又能从 payload 的图号/任务号建立活动阻塞。

用法：py -X utf8 dispatch/DRW-0048/rev12/make_rev12.py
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
OUT = ROOT / "dispatch" / "DRW-0048" / "rev12" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev12.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"

STORE = "src/codist/ledger_store.py"
AUTH = "ledger_store#append"
MODULE = {"id": "ledger_store", "layer": "io", "path_prefix": STORE,
          "responsibility": "账本分段存储与写入入口",
          "change_reason": "T03（REQ-190 / AC-216）：写入端校验封套 kind 与任务级码的 scope 一致"}
D09 = {"id": "D-09", "kind": "artifact", "name": STORE,
       "shape": "写入入口在追加前校验「封套 kind 与码的 scope 一致」：任务级码（含 `BLOCK_NO_ROUTE`）必须配任务封套，非任务封套携带任务级码一律拒 `E_FIELD_OUT_OF_RANGE`；其余写入语义不变。",
       "infrastructure": {"owner": "T03", "reason": "AC-216/c3 的写入端 scope 一致性（评审 r2 P1-3）"},
       "req_refs": ["REQ-190"]}
W18 = {"id": "W-18", "from": "entrypoint:EP-03", "to": AUTH,
       "negative_case": "任务级码配非任务封套仍能写入时，C-02 必须红（与 W-14 shared-by-design：同一条负例覆盖 shapes 与 store 两个写入入口）。",
       "e2e": {"cmd": "{python} -m unittest tests.test_m10_redispatch", "expect_exit": 0},
       "negative": {"cmd": "{python} -m unittest tests.test_m10_redispatch.Redispatch.test_redispatch_guards", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}}


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    block = json.loads(match.group(1))
    if block["revision"] != 11:
        raise SystemExit(f"expected revision 11, got {block['revision']}")
    block["revision"] = 12
    modules = block["architecture"]["modules"]
    if MODULE["id"] not in {item["id"] for item in modules}:
        modules.append(MODULE)
    t03 = next(item for item in block["tasks"] if item["task_id"] == "T03")
    if STORE not in {item["name"] for item in t03["deliverables"]}:
        t03["deliverables"].append(D09)
    if STORE not in {entry["path"] for entry in t03["declarations"]["modified"]}:
        t03["declarations"]["modified"].append(
            {"path": STORE, "reason": "T03：写入端校验封套 kind 与任务级码 scope 一致（评审 r2 P1-3）"})
    if AUTH not in t03["declarations"]["authority_of"]:
        t03["declarations"]["authority_of"].append(AUTH)
    wiring = block["architecture"]["wiring"]
    if W18["id"] not in {edge.get("id") for edge in wiring}:
        wiring.append(W18)
    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": "0" * 64}
    block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
    digest = block["confirmation"]["drawing_hash"]
    placeholder = review_placeholder.make_placeholder(
        "drawing", "DRW-0048", 12, digest,
        reason="DRW-0048 rev12：T03 写集增 ledger_store（写入端 scope 一致性）",
        target_milestone="M10A", created_by="supervisor", at=AT)
    PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text[:match.start()] + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2)
                   + "\n```" + text[match.end():], encoding="utf-8")
    print(json.dumps({"candidate": str(OUT), "revision": 12, "drawing_hash": digest, "at": AT}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
