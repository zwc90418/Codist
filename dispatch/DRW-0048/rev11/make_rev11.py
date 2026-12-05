"""生成 DRW-0048 rev11：新增 T06（repair）修 `tests/test_worker_contract.py` 的 M9 夹具。

背景：T05 把「声明为 modified 的源文件缺失」判红后，`tests.test_worker_contract` 里
`test_m9_all_16_tasks_fit_l1_and_prepare_cleanly` 的 12 个子例报
「declared modified source file is missing」——该夹具把真图纸拷进 temp 根但**没有落盘声明的文件**，
是夹具不完整，不是产品缺陷（真仓库里这些文件都在）。

修法：夹具在 temp 根里按声明路径落盘（空文件即可），断言不变。写集只有该测试文件。

用法：py -X utf8 dispatch/DRW-0048/rev11/make_rev11.py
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
OUT = ROOT / "dispatch" / "DRW-0048" / "rev11" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev11.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"

TEST = "tests/test_worker_contract.py"
CASE = "tests.test_worker_contract.L1BudgetContract.test_m9_all_16_tasks_fit_l1_and_prepare_cleanly"

T06 = {
    "task_id": "T06",
    "title": "M9 契约夹具补齐声明文件：让 write-set-margin 的「modified 缺失」判定不再误伤离线夹具",
    "kind": "repair",
    "depends_on": ["T05"],
    "order_reason": "T05 把缺失的 modified 源文件判红后，M9 契约夹具（把真图纸拷进 temp 根、不落盘声明文件）出现 12 个子例报错；夹具不完整，补落盘即可，不改任何判据。",
    "prerequisite": ["prd_registered(PRD-0001,51)", "milestone_confirmed(M10A)"],
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-01",
         "assert": "`tests.test_worker_contract` 182 例全绿（含 `test_m9_all_16_tasks_fit_l1_and_prepare_cleanly` 的 12 个子例），断言不变。"},
        {"id": "X-02", "kind": "machine", "run": "C-02",
         "assert": "预检与 worker 入口两条既有套件零回归。"},
    ],
    "must_not": [
        "不得放宽 write-set-margin 判据，不得把缺失 modified 重新当 0 行",
        "不得删改既有断言或跳过子例",
        "不得改图纸、账本、PRD、ARCH、评审记录或配置",
        "不得执行任何 Git 写操作",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": TEST,
         "shape": "M9 契约夹具在 temp 根里按图纸声明的 `modified` 路径落盘空文件（≤400 行），使预检的写集门只判真实内容；断言与子例数量不变。",
         "infrastructure": {"owner": "T06", "reason": "夹具不完整导致的误伤，属测试侧修正"},
         "req_refs": ["REQ-192"]},
    ],
    "done_when": {"evidence": ["C-01", "C-02"],
                  "fail": ["任一 case 为红，或为过测试删改既有断言",
                           "改门禁判据、账本、图纸、评审记录或计划",
                           "执行 Git 写操作"]},
    "traces": {"prd": {"hash": "7f839cd52383df2d494fbef45d2a08d3a981fe85ae3e88cd2d7dd4ae0d3feca7",
                       "id": "PRD-0001", "rev": 51},
               "req_refs": ["REQ-192"], "ac_refs": ["AC-218"]},
    "touches": [],
    "declarations": {
        "authority_of": ["worker#prepare"],
        "owners": [], "writes": [], "created": [],
        "modified": [{"path": TEST, "reason": "T06：M9 契约夹具按声明落盘 modified 文件"}],
        "contracts": [{"name": "codist/drawing@7", "version": "7", "breaking": False}],
        "time": {"clock": "全部用例注入固定时钟，不读系统墙钟", "tz": "Asia/Shanghai",
                 "snapshot": "同一夹具下 `worker.prepare` 结果确定性重放"},
        "determinism": {"sort_keys": True, "clock": "注入时钟", "input_hash": "声明路径按 canonical 键序"},
        "error_taxonomy": ["business_reject", "input_error", "system_fault", "timeout"],
    },
    "steps": [
        {"n": 1, "intent": "green",
         "do": "跑完整 M9 契约套件（含 16 任务 prepare 子例）。",
         "expect": "C-01 退出 0：`AC-218/c1`；`test_m9_all_16_tasks_fit_l1_and_prepare_cleanly` 的 12 个子例全部通过，断言未改。",
         "run": {"id": "C-01", "cmd": "{python} -m unittest " + CASE, "expect_exit": 0}},
        {"n": 2, "intent": "green",
         "do": "跑预检与 worker 入口两条既有套件。",
         "expect": "C-02 退出 0：`AC-218/c2` 与 `AC-218/c3` 随整包执行而绿，零回归。",
         "run": {"id": "C-02", "cmd": "{python} -m unittest tests.test_m10_preflight", "expect_exit": 0}},
    ],
}

W17 = {"id": "W-17", "from": "entrypoint:EP-04", "to": "worker#prepare",
       "negative_case": "夹具不落盘声明文件时 prepare 报 write-set-margin，C-01 必须红。",
       "e2e": {"cmd": "{python} -m unittest tests.test_worker_contract", "expect_exit": 0},
       "negative": {"cmd": "{python} -m unittest " + CASE, "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"}}


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    block = json.loads(match.group(1))
    if block["revision"] != 10:
        raise SystemExit(f"expected revision 10, got {block['revision']}")
    block["revision"] = 11
    if block["tasks"][-1]["task_id"] != "T06":
        block["tasks"].append(T06)
    wiring = block["architecture"]["wiring"]
    if W17["id"] not in {edge.get("id") for edge in wiring}:
        wiring.append(W17)
    for entry in block["architecture"]["entrypoints"]:
        if entry.get("id") == "EP-04":
            entry["resolution_by"] = ["T05", "T06"]

    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": "0" * 64}
    block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
    digest = block["confirmation"]["drawing_hash"]
    placeholder = review_placeholder.make_placeholder(
        "drawing", "DRW-0048", 11, digest,
        reason="DRW-0048 rev11：新增 T06 repair（M9 契约夹具补落盘声明文件，修 T05 判红后的 12 个子例）",
        target_milestone="M10A", created_by="supervisor", at=AT)
    PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text[:match.start()] + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2)
                   + "\n```" + text[match.end():], encoding="utf-8")
    print(json.dumps({"candidate": str(OUT), "revision": 11, "drawing_hash": digest, "at": AT}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
