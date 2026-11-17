"""DRW-0003 rev17 第二轮：处理 codex r1 的 5 P1 + 1 P2。

在现有 rev17 上原地改机器块与正文；confirmation 由 set_confirmation.py 重签。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from codist.drawing_schema import drawing_hash  # noqa: E402

TARGET = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    __file__).resolve().parents[3] / "drawings" / "DRW-0003.md"
MARKER = "```codist-drawing\n"


def main() -> int:
    text = TARGET.read_bytes().decode("utf-8")
    head, rest = text.split(MARKER, 1)
    body, tail = rest.split("\n```", 1)
    block = json.loads(body)
    assert block["schema"] == "codist/drawing@7" and block["revision"] == 17, (
        block["schema"], block["revision"])

    arch = block["architecture"]
    wiring = {edge["id"]: edge for edge in arch["wiring"]}
    entrypoints = {entry["id"]: entry for entry in arch["entrypoints"]}
    tasks = {task["task_id"]: task for task in block["tasks"]}

    # R17-01：W-05 的真实业务缺口用“缺 manual 记录”的 confirm 用例，exit=2 且不写事件。
    wiring["W-05"]["negative_case"] = "check 未通过（缺 manual 记录）时 confirm 退出 2 且不写事件"
    wiring["W-05"]["negative"]["cmd"] = (
        "{python} -m unittest "
        "tests.test_milestone_close.MilestoneCloseTest.test_confirm_refuses_gaps_without_writing"
    )
    wiring["W-05"]["negative"]["expect_exit"] = 0
    wiring["W-05"]["negative"]["error_code"] = "E_MILESTONE_NOT_READY"

    # R17-04：EP-03 的本地消费者是 closure 入口（它执行 ledger verify --full 并消费结果），
    # 不是 closure_model 的摘要函数；外部账本链属 DRW-0001 的 EP-02。
    wiring["W-14"]["to"] = "closure#main"
    wiring["W-14"]["negative_case"] = (
        "账本链被篡改时 verify --full 拒绝（E_SEGMENT_TAMPERED），closure 不得把该结果当成有效证据；"
        "外部链属主是 DRW-0001 的 EP-02，本图只消费命令"
    )

    # R17-03：冻结门在 drawing 注册入口；补真实入口 EP-04，并把事件消费拆成 W-15。
    ep04 = {
        "id": "EP-04",
        "kind": "cli",
        "created_by": "T04",
        "invoke": "{python} -m codist.drawing check --stage list drawings/DRW-0003.md",
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {
            "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0003.md",
            "expect_exit": 0,
        },
        "resolution_by": ["T06"],
    }
    if "EP-04" not in entrypoints:
        arch["entrypoints"].append(ep04)
    else:
        entrypoints["EP-04"].clear()
        entrypoints["EP-04"].update(ep04)
    wiring["W-09"]["from"] = "entrypoint:EP-04"
    wiring["W-09"]["e2e"]["cmd"] = (
        "{python} -m codist.drawing check --stage list drawings/DRW-0003.md"
    )
    if "W-15" not in wiring:
        wiring["W-15"] = {
            "id": "W-15",
            "from": "drawing#frozen_guard",
            "to": "prd_revision#closed_milestones",
            "negative_case": (
                "缺少 milestone.closed 时按未收口处理；已收口的图再注册必须被拒"
                "（E_MILESTONE_NOT_READY）"
            ),
            "e2e": {
                "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0003.md",
                "expect_exit": 0,
            },
            "negative": {
                "cmd": "{python} -m unittest tests.test_prd_revision_closed",
                "expect_exit": 0,
                "error_code": "E_MILESTONE_NOT_READY",
            },
        }
        arch["wiring"].append(wiring["W-15"])
    # EP-02 的链不再穿过 T04；EP-04 自己没有 resolution_by（创建形式）。
    entrypoints["EP-02"]["resolution_by"] = ["T01"]

    # R17-02：T03 恢复六种情形的码面验收范围，并保留真实拒绝的行为证据。
    t03 = tasks["T03"]
    if not any(step["run"]["id"] == "C-03" for step in t03["steps"]):
        t03["steps"].append(
            {
                "n": 3,
                "do": "码面回归：六种收口拒绝情形仍各有既有码与 fix，不新增码",
                "intent": "green",
                "expect": "tests.test_drawing_codes_have_fix 退出 0，D-01 codes.md 的六种情形都落在既有码表且有 fix",
                "action": "码面回归：六种情形各有既有码与 fix",
                "run": {
                    "id": "C-03",
                    "cmd": "{python} -m unittest tests.test_drawing_codes_have_fix",
                    "expect_exit": 0,
                },
            }
        )
    if "C-03" not in t03["done_when"]["evidence"]:
        t03["done_when"]["evidence"].append("C-03")
    t03["expected"][0]["assert"] = (
        "C-01 全绿：malformed P2 债夹具上的 confirm 真退 2，stderr 首行含 "
        "E_REVIEW_DEBT_SHAPE 且紧跟 fix 行；C-03 同时证明六种情形的码面未新增"
        "（tests.test_drawing_codes_have_fix 退出 0）"
    )
    # C-01 的 do/expect 明确是 confirm，不是 check。
    t03["steps"][0]["do"] = "真跑一次收口拒绝：P2 债形状不成立时 confirm 退出 2"
    t03["steps"][0]["expect"] = (
        "test_closure_reject 退出 0，断言 stderr 首行是 E_REVIEW_DEBT_SHAPE: 且含 fix: 行"
    )
    t03["steps"][0]["action"] = "真跑一次收口拒绝：P2 债形状不成立时 confirm 退出 2"

    # R17-03 续：T07 从 drawing 入口复跑 EP-04 的 e2e，证明冻结门所在的入口可达。
    t07 = tasks["T07"]
    if not any(step["run"]["id"] == "C-08" for step in t07["steps"]):
        t07["steps"].append(
            {
                "n": len(t07["steps"]) + 1,
                "do": "从 drawing 入口复跑本图校验：rev17 的已注册内容可重复校验",
                "intent": "green",
                "expect": "codist.drawing check --stage list drawings/DRW-0003.md 退出 0，EP-04 的 e2e 可复跑",
                "action": "drawing 入口复跑（EP-04 e2e）",
                "run": {
                    "id": "C-08",
                    "cmd": "{python} -m codist.drawing check --stage list drawings/DRW-0003.md",
                    "expect_exit": 0,
                },
            }
        )
    if "C-08" not in t07["done_when"]["evidence"]:
        t07["done_when"]["evidence"].append("C-08")
    if not any(item.get("id") == "X-04" for item in t07["expected"]):
        t07["expected"].append(
            {
                "id": "X-04",
                "kind": "machine",
                "run": "C-08",
                "assert": "C-08 全绿：drawing 入口的 rev17 校验可复跑，冻结门挂在这条入口上",
            }
        )

    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    TARGET.write_bytes((head + MARKER + rendered + "\n```" + tail).encode("utf-8"))
    print(drawing_hash(block))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
