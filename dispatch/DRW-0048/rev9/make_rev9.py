"""生成 DRW-0048 rev9：把 `ledger_shapes.py` 与 `supervisor_converge.py` 也交给 T03。

依据 `dispatch/DRW-0048/T03/astra-r1.md` 的两条 P1：
  - [P1-2] `ledger_shapes` 只判版本值已知，不判「版本 + 码」组合；无版本/@1 的第九码能过账本入口；
  - [P1-3] `supervisor_converge` 的档四回放只认旧八码，`@2/BLOCK_NO_ROUTE` 事件不计入 `active_blocks`。

两条都属 AC-216/c3（「从 ledger_shapes 校验的显式 block_code_table 读版本常量…每码档四例」），
而 T03 是 AC-216 的属主；评审把这两处接缝标为「超出 T03 写集，应由督导安排」，
所以这里**扩 T03 写集**，而不是另开修复任务（AC 的属主与交付应当同一）。

rev9 只动四处：
  1. `architecture.modules` 增 `supervisor_converge`（domain，ARCH rev52 已有同 id/layer）；
  2. T03 交付物增 D-06（`src/codist/ledger_shapes.py`）、D-07（`src/codist/supervisor_converge.py`）；
  3. T03 `declarations.modified` 增两条；
  4. T03 `declarations.authority_of` 增 `ledger_shapes#block_code_table_violations`、
     `supervisor_converge#active_block_codes`，并加 wiring `W-14`/`W-15`（EP-03 → 两个符号）。

用法（仓库根）：py -X utf8 dispatch/DRW-0048/rev9/make_rev9.py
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
OUT = ROOT / "dispatch" / "DRW-0048" / "rev9" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev9.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"

SHAPES = "src/codist/ledger_shapes.py"
CONVERGE = "src/codist/supervisor_converge.py"
AUTHORITIES = ("ledger_shapes#block_code_table_violations", "supervisor_converge#active_block_codes")

MODULE = {
    "id": "supervisor_converge",
    "layer": "domain",
    "path_prefix": CONVERGE,
    "responsibility": "收敛守卫：档四回放、活动阻塞与重派拦截",
    "change_reason": "T03（REQ-190 / AC-216）：档四回放按事件的显式 block_code_table 版本取任务码子集",
}

D06 = {
    "id": "D-06",
    "kind": "artifact",
    "name": SHAPES,
    "shape": "新增 `block_code_table_violations(value)`：按显式 `block_code_table` 校验「版本 + 码」组合——`@1` 只允许既有八码、`@2` 才允许 `BLOCK_NO_ROUTE` 且仅 task scope，缺版本/未知版本一律拒；写入入口复用同一判定，错误码仍是版本化的 `E_FIELD_OUT_OF_RANGE`，旧记录回放不受影响。",
    "infrastructure": {"owner": "T03", "reason": "AC-216/c3 的账本入口校验（评审 P1-2）"},
    "req_refs": ["REQ-190"],
}
D07 = {
    "id": "D-07",
    "kind": "artifact",
    "name": CONVERGE,
    "shape": "新增 `active_block_codes(events)`：按每条 `task.blocked` 的显式 `block_code_table` 版本取合法码子集，`@2/BLOCK_NO_ROUTE` 计入 `active_blocks`；收敛守卫据此拒绝重派，旧八码行为不变。",
    "infrastructure": {"owner": "T03", "reason": "AC-216/c3 的档四回放（评审 P1-3）"},
    "req_refs": ["REQ-190"],
}

WIRING = (
    {"id": "W-14", "from": "entrypoint:EP-03", "to": AUTHORITIES[0],
     "negative_case": "同一条命令即可证明两条边（shared-by-design：C-05 同时覆盖裁决与账本入口）：@1 或无版本的第九码能被写入账本、或未知版本报出非 `E_FIELD_OUT_OF_RANGE` 的码时，C-05 必须红。",
     "e2e": {"cmd": "{python} -m unittest tests.test_m10_redispatch", "expect_exit": 0},
     "negative": {"cmd": "{python} -m unittest tests.test_m10_redispatch.Redispatch.test_v1_readable_and_unversioned_ninth_code_rejected", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}},
    {"id": "W-15", "from": "entrypoint:EP-03", "to": AUTHORITIES[1],
     "negative_case": "合法 `@2/BLOCK_NO_ROUTE` 事件不进 `active_blocks`、或旧八码被误判时，C-03 必须红。",
     "e2e": {"cmd": "{python} -m unittest tests.test_m10_redispatch.Redispatch.test_block_no_route", "expect_exit": 0},
     "negative": {"cmd": "{python} -m unittest tests.test_m10_redispatch.Redispatch.test_redispatch_guards", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}},
)


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    if not match:
        raise SystemExit("machine block not found")
    block = json.loads(match.group(1))
    if block["revision"] != 8:
        raise SystemExit(f"expected revision 8, got {block['revision']}")

    block["revision"] = 9
    modules = block["architecture"]["modules"]
    if MODULE["id"] not in {item["id"] for item in modules}:
        modules.append(MODULE)

    t03 = next(item for item in block["tasks"] if item["task_id"] == "T03")
    names = {item["name"] for item in t03["deliverables"]}
    for deliverable in (D06, D07):
        if deliverable["name"] not in names:
            t03["deliverables"].append(deliverable)
    declared = {entry["path"] for entry in t03["declarations"]["modified"]}
    for path, reason in ((SHAPES, "T03：账本入口按显式版本校验「版本 + 码」组合（评审 P1-2）"),
                         (CONVERGE, "T03：档四回放按显式版本取任务码子集（评审 P1-3）")):
        if path not in declared:
            t03["declarations"]["modified"].append({"path": path, "reason": reason})
    for authority in AUTHORITIES:
        if authority not in t03["declarations"]["authority_of"]:
            t03["declarations"]["authority_of"].append(authority)

    wiring = block["architecture"]["wiring"]
    ids = {edge.get("id") for edge in wiring}
    for edge in WIRING:
        if edge["id"] not in ids:
            wiring.append(edge)

    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": "0" * 64}
    block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
    digest = block["confirmation"]["drawing_hash"]

    placeholder = review_placeholder.make_placeholder(
        "drawing", "DRW-0048", 9, digest,
        reason="DRW-0048 rev9：T03 写集增 ledger_shapes / supervisor_converge（评审 P1-2/P1-3 的账本与档四接缝）",
        target_milestone="M10A", created_by="supervisor", at=AT,
    )
    PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text[:match.start()] + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2)
                   + "\n```" + text[match.end():], encoding="utf-8")
    print(json.dumps({"candidate": str(OUT), "revision": 9, "drawing_hash": digest, "at": AT}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
