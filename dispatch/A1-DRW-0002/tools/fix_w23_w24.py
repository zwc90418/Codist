from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document
from codist.drawing_schema import drawing_hash

MD = ROOT / "drawings" / "DRW-0002.md"
text = MD.read_text(encoding="utf-8")
block, _ = read_document(str(MD))

TEST = "{python} -m unittest tests.test_negative_cli.NegativeCliTest."
for edge in block["architecture"]["wiring"]:
    if edge["id"] == "W-23":
        edge["to"] = "ledger_core#LedgerError"
        edge["negative"] = {
            "cmd": TEST + "test_plan_check_missing_segment_is_coded",
            "expect_exit": 0,
            "error_code": "E_SEGMENT_TAMPERED",
        }
        edge["negative_case"] = (
            "plan --check 在账本缺段时经 ledger_store 抛 ledger_core 的 LedgerError，"
            "退出 2 且 stderr 首行 E_SEGMENT_TAMPERED；测试在临时副本里删 current.jsonl 后跑真入口"
        )
    elif edge["id"] == "W-24":
        edge["to"] = "ledger_core#verify_chain"
        edge["negative"] = {
            "cmd": TEST + "test_milestones_check_tampered_chain_is_coded",
            "expect_exit": 0,
            "error_code": "E_SEGMENT_TAMPERED",
        }
        edge["negative_case"] = (
            "milestones check 经 verified_events → verify_chain；测试篡改一条事件的 hash 后"
            "跑真入口，退出 2 且 stderr 首行 E_SEGMENT_TAMPERED"
        )

t09 = next(t for t in block["tasks"] if t["task_id"] == "T09")
auth = t09["declarations"]["authority_of"]
for symbol in ("ledger_core#verify_chain", "ledger_core#LedgerError"):
    if symbol not in auth:
        auth.append(symbol)

old = (
    "r1 复审后改了一处收据形态：CLI 负例不再用 shell 管道，改由可执行测试入口\n"
    "`tests/test_negative_cli.py` 在子进程里捕获 returncode 与独立 stdout 首行；\n"
    "W-23/W-24 改接真实调用链 `ledger_core#verify_chain`，负例用坏链夹具。\n"
)
new = (
    "r1/r2 复审后改了两处收据形态：CLI 负例不再用 shell 管道，改由可执行测试入口\n"
    "`tests/test_negative_cli.py` 在子进程里捕获 returncode 与独立 stdout 首行；\n"
    "W-23 接 `ledger_core#LedgerError`（plan 的账本错误路径），W-24 接\n"
    "`ledger_core#verify_chain`（milestones 的 verified_events 路径），负例都跑真入口。\n"
    "例外：portability 的拒绝码在计数摘要之后的任意行，故 T06 C-05 断言任意行 `E_PORT_*`，\n"
    "其余负例仍是首行码。\n"
)
if old in text:
    text = text.replace(old, new, 1)
elif "r1/r2 复审后" not in text:
    marker = "真实干跑逐条记在"
    text = text.replace(marker, new + "\n" + marker, 1)

block.pop("confirmation", None)
digest = drawing_hash(block)
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-17T23:59:00+08:00",
    "capability_ref": "operator@2026-11-17T19:25+08:00:A1-continue-DRW-0002#milestone-override",
    "drawing_hash": digest,
}
start = text.index("```codist-drawing\n") + len("```codist-drawing\n")
end = text.rindex("\n```")
MD.write_text(
    text[:start] + json.dumps(block, ensure_ascii=False, indent=2) + text[end:],
    encoding="utf-8",
    newline="\n",
)
print("digest", digest)
