"""生成 DRW-0048 rev7 候选稿：新增 T05（repair）修 r5 短确认评审的唯一 P1。

r5 发现：`doctor.py` 的写集门把 `created` 与 `modified` 合并成一组路径，
于是声明为 **modified** 的 `src/codist/*.py` 在读取前消失时按 0 行计算、可判绿。
修法：`modified` 源文件缺失 → 该项失败（点名文件）；`created` 缺失仍按 0 行、不阻断。

用法（仓库根）：py -X utf8 dispatch/DRW-0048/rev7/make_rev7.py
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
OUT = ROOT / "dispatch" / "DRW-0048" / "rev7" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev7.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"

DOCTOR = "src/codist/doctor.py"
NEW_TEST = "tests/test_m10_preflight_margin.py"
CASE = "tests.test_m10_preflight_margin.Margin.test_write_set_margin_rejects_missing_modified_source"

T05 = {
    "task_id": "T05",
    "title": "预检写集门：声明为 modified 的源文件缺失必须拒绝",
    "kind": "repair",
    "depends_on": ["T04"],
    "order_reason": "独立只读评审 r5 认定：写集门把 created 与 modified 混成一组，modified 的 src/codist/*.py 缺失时按 0 行算可判绿。只改 doctor.py 的写集门并新建一条离线用例，与 T03 的写集不重叠，可并行。",
    "prerequisite": ["prd_registered(PRD-0001,51)", "milestone_confirmed(M10A)"],
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-01",
         "assert": "写集里声明为 modified 的 src/codist/*.py 若不落盘，write-set-margin 判红并点名该文件、整体退出 2；同一次里声明为 created 的缺失文件仍按 0 行、不阻断。"},
        {"id": "X-02", "kind": "machine", "run": "C-02",
         "assert": "既有预检套件、worker 入口套件、适配器套件零回归；治理范围仍只判 src/codist/*.py。"},
    ],
    "must_not": [
        "不得放宽治理范围，也不得把「读不到」重新变成「按 0 行」",
        "不得删除或弱化既有断言，只许新增用例",
        "不得改 arch 基线、账本、图纸、评审记录、配置或 run/ 运行目录",
        "不得执行任何 Git 写操作",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": DOCTOR,
         "shape": "写集门区分 created 与 modified：modified 的治理内路径缺失或不可读即失败并点名；created 缺失按 0 行；其余判据与文案不变。",
         "infrastructure": {"owner": "T05", "reason": "只修写集门一处语义"},
         "req_refs": ["REQ-192"]},
        {"id": "D-02", "kind": "artifact", "name": NEW_TEST,
         "shape": f"新建离线套件：`Margin.test_write_set_margin_rejects_missing_modified_source` 断言 modified 缺失即红且点名、created 缺失不阻断。",
         "infrastructure": {"owner": "T05", "reason": "这条语义的离线证据"},
         "req_refs": ["REQ-192"]},
    ],
    "done_when": {
        "evidence": ["C-01", "C-02"],
        "fail": ["任一 case 为红，或为过测试删改既有断言",
                 "改门禁判据、码表、账本、图纸、评审记录或计划",
                 "执行 Git 写操作"],
    },
    "traces": {
        "prd": {"hash": "7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7",
                "id": "PRD-0001", "rev": 51},
        "req_refs": ["REQ-192"],
        "ac_refs": ["AC-218"],
    },
    "touches": [],
    "declarations": {
        "authority_of": ["doctor#preflight"],
        "owners": [],
        "writes": [],
        "created": [NEW_TEST],
        "modified": [
            {"path": DOCTOR, "reason": "T05：写集门区分 created/modified，缺失 modified 源文件即拒"},
        ],
        "contracts": [{"name": "codist/drawing@7", "version": "7", "breaking": False}],
        "time": {"clock": "全部用例注入固定时钟，不读系统墙钟", "tz": "Asia/Shanghai",
                 "snapshot": "同一工作区与写集声明下，判定结果与错误码完全确定性重放"},
        "determinism": {"sort_keys": True, "clock": "注入时钟",
                        "input_hash": "写集路径按 canonical 键序比较"},
        "error_taxonomy": ["business_reject", "input_error", "system_fault", "timeout"],
    },
    "steps": [
        {"n": 1, "intent": "green",
         "do": "构造「声明 modified、但文件不在」的写集，另带一个声明 created 且缺失的文件；从真实预检入口判定。",
         "expect": "C-01 退出 0：`AC-218/c1`；modified 缺失项报 `E_FIELD_OUT_OF_RANGE` 并点名该路径，created 缺失项按 0 行不阻断。",
         "run": {"id": "C-01", "cmd": "{python} -m unittest " + CASE, "expect_exit": 0}},
        {"n": 2, "intent": "green",
         "do": "跑完整离线套件与两条既有回归。",
         "expect": "C-02 退出 0：`AC-218/c2` 与 `AC-218/c3` 随整包执行而绿；预检、worker 入口、适配器三套零回归，治理范围未变。",
         "run": {"id": "C-02", "cmd": "{python} -m unittest tests.test_m10_preflight", "expect_exit": 0}},
    ],
}

W13 = {
    "id": "W-13",
    "from": "entrypoint:EP-04",
    "to": "doctor#preflight",
    "negative_case": "声明为 modified 的 src/codist/*.py 缺失时预检仍判绿，C-01 必须红。",
    "e2e": {"cmd": "{python} -m unittest tests.test_m10_preflight_margin", "expect_exit": 0},
    "negative": {"cmd": "{python} -m unittest " + CASE, "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"},
}

text = SOURCE.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
if not match:
    raise SystemExit("machine block not found")
block = json.loads(match.group(1))
if block["revision"] != 6:
    raise SystemExit(f"expected revision 6, got {block['revision']}")

block["revision"] = 7
if block["tasks"][-1]["task_id"] != "T05":
    block["tasks"].append(T05)
if W13["id"] not in {edge.get("id") for edge in block["architecture"]["wiring"]}:
    block["architecture"]["wiring"].append(W13)
# EP-04 的调用链现在穿过 T05 属主的 doctor#preflight：按 @5 的有序数组声明解析归属。
for entry in block["architecture"]["entrypoints"]:
    if entry.get("id") == "EP-04":
        entry["resolution_by"] = ["T05"]

block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": "0" * 64}
block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
digest = block["confirmation"]["drawing_hash"]

placeholder = review_placeholder.make_placeholder(
    "drawing", "DRW-0048", 7, digest,
    reason="DRW-0048 rev7：新增 T05 repair（写集门：modified 源文件缺失必须拒绝，r5 唯一 P1）",
    target_milestone="M10A", created_by="supervisor", at=AT,
)
PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(text[:match.start()] + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2)
               + "\n```" + text[match.end():], encoding="utf-8")
print(json.dumps({"candidate": str(OUT), "revision": 7, "drawing_hash": digest, "at": AT}, ensure_ascii=False, indent=2))
