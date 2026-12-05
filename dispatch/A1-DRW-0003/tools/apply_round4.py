"""DRW-0003 rev17 第四轮：处理 codex r3 的 3 P1 + 1 P2。

- W-15 删除：冻结实现在 drawing 模块内直接扫事件，不经过 prd_revision.closed_milestones。
- W-09 的 e2e 改 full（注册后幂等），与 EP-04 一致。
- C-03 的账本链证据加入 tests.test_ledger_recover；如实登记为 T07 交付物。
- T03 C-03 文案限定为码表/文档一致性。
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
FULL = "{python} -m codist.drawing check --stage full drawings/DRW-0003.md"


def main() -> int:
    text = TARGET.read_bytes().decode("utf-8")
    head, rest = text.split(MARKER, 1)
    body, tail = rest.split("\n```", 1)
    block = json.loads(body)
    arch = block["architecture"]

    # R17-03B：冻结门在 drawing 模块内直接扫事件；W-15 是假调用边，删除。
    arch["wiring"] = [w for w in arch["wiring"] if w.get("id") != "W-15"]
    for entry in arch["entrypoints"]:
        if entry.get("id") == "EP-04":
            entry.pop("resolution_by", None)
    wiring = {w["id"]: w for w in arch["wiring"]}
    # R17-03A：W-09 的 e2e 也走 full（注册后幂等），不再用 list 绕过冻结门。
    wiring["W-09"]["e2e"]["cmd"] = FULL
    wiring["W-09"]["negative_case"] = (
        "已收口里程碑里的图再注册新 revision 被拒（E_MILESTONE_NOT_READY），"
        "且不写新产物/新事件"
    )

    tasks = {task["task_id"]: task for task in block["tasks"]}
    t03 = tasks["T03"]
    # C-03 只声称码表与文档一致性，不再冒充六种行为。
    for step in t03["steps"]:
        if step["run"]["id"] == "C-03":
            step["do"] = "码面回归：码表与 docs/DRAWING-CODES.md 仍互相投影，六种情形未新增码"
            step["expect"] = (
                "tests.test_drawing_codes_have_fix 退出 0，码表与固定文档的码面一致；"
                "六种情形的行为证据归 C-01"
            )
            step["action"] = "码面回归：码表与文档一致性"
    t03["deliverables"][1]["shape"] = (
        "不改：码表与 docs/DRAWING-CODES.md 的相互投影；六种情形是否真的输出码与 fix 由 "
        "C-01 的行为测试证明，本文件只证码面登记完整"
    )

    t07 = tasks["T07"]
    for step in t07["steps"]:
        if step["run"]["id"] == "C-03":
            step["do"] = "账本链校验的离线收据：篡改/缺段/HEAD 不一致必须被拒"
            step["expect"] = (
                "tests.test_ledger_e2e 与 tests.test_ledger_recover 退出 0，"
                "篡改/缺段/HEAD 不一致各自由 E_SEGMENT_TAMPERED 拒绝；"
                "本仓真实账本的前后比较见 C-05"
            )
            step["action"] = "账本链校验（离线收据）"
            step["run"]["cmd"] = (
                "{python} -m unittest tests.test_ledger_e2e tests.test_ledger_recover"
            )
    if not any(item.get("name") == "tests/test_ledger_recover.py" for item in t07["deliverables"]):
        t07["deliverables"].append(
            {
                "id": f"D-{len(t07['deliverables']) + 1:02d}",
                "kind": "artifact",
                "name": "tests/test_ledger_recover.py",
                "shape": "既有账本恢复回归：缺段/HEAD 不一致/篡改；T07 C-03 复跑，不新建",
                "req_refs": ["REQ-56"],
                "infrastructure": {
                    "owner": "T07",
                    "reason": "既有回归测试，T07 只复跑；不是本图新建",
                },
            }
        )
    t07["expected"] = [
        item for item in t07["expected"] if item.get("run") != "C-08"
    ] + [
        {
            "id": "X-04",
            "kind": "machine",
            "run": "C-08",
            "assert": "C-08 全绿：注册后 full 幂等复跑，冻结门在真实注册入口上",
        }
    ]

    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    TARGET.write_bytes((head + MARKER + rendered + "\n```" + tail).encode("utf-8"))
    print(drawing_hash(block))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
