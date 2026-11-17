"""DRW-0003 rev17 第三轮：处理 codex r2 的 P1（R17-02/03/04）。

- 移除 EP-03/W-14（@7 无法表达纯外部消费，不能用本地消费者伪造出边）；
  T07 C-03 改为账本链离线测试，真实账本由 C-05 覆盖。
- EP-04 回到 full 入口；C-08 跑 full（注册后幂等），负例仍覆盖冻结门。
- T03 C-01 同时跑六种情形的行为证据 + 真拒绝输出。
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
    arch = block["architecture"]

    # R17-04：不再声明纯外部消费入口；C-03 用离线账本链测试，真实账本由 C-05 比较。
    arch["entrypoints"] = [e for e in arch["entrypoints"] if e.get("id") != "EP-03"]
    arch["wiring"] = [w for w in arch["wiring"] if w.get("id") != "W-14"]

    # R17-03：EP-04 是真实注册入口（full）；C-08 在注册后幂等复跑，负例覆盖冻结门。
    for entry in arch["entrypoints"]:
        if entry.get("id") == "EP-04":
            entry["invoke"] = "{python} -m codist.drawing check --stage full drawings/DRW-0003.md"
            entry["e2e"] = {
                "cmd": "{python} -m codist.drawing check --stage full drawings/DRW-0003.md",
                "expect_exit": 0,
            }
            entry["resolution_by"] = ["T06"]

    tasks = {task["task_id"]: task for task in block["tasks"]}
    t03 = tasks["T03"]
    t03["steps"][0]["run"]["cmd"] = (
        "{python} -m unittest discover -s dispatch/A1-DRW-0003/tools "
        "-t dispatch/A1-DRW-0003/tools -p \"test_closure_*.py\""
    )
    t03["steps"][0]["do"] = (
        "真跑六种收口情形：缺口/冻结/未知里程碑/输入缺失/证据退出码/重复收口，"
        "外加一次 E_* + fix 输出"
    )
    t03["steps"][0]["expect"] = (
        "test_closure_* 共 7 条退出 0：六种情形各命中自己的退出码与码面文本，"
        "malformed 拒绝的 stderr 首行含 E_REVIEW_DEBT_SHAPE 且带 fix:"
    )
    t03["steps"][0]["action"] = t03["steps"][0]["do"]
    t03["expected"][0]["assert"] = (
        "C-01 全绿：六种情形的行为证据（test_closure_codes_behavior）与真拒绝输出"
        "（E_REVIEW_DEBT_SHAPE + fix）同命令跑通；C-03 同时证明码面六种情形未新增"
    )

    t07 = tasks["T07"]
    if not any(item.get("name") == "tests/test_ledger_e2e.py" for item in t07["deliverables"]):
        t07["deliverables"].append(
            {
                "id": f"D-{len(t07['deliverables']) + 1:02d}",
                "kind": "artifact",
                "name": "tests/test_ledger_e2e.py",
                "shape": "既有账本链 e2e 回归：篡改/缺段/HEAD 不一致；T07 C-03 复跑，不新建",
                "req_refs": ["REQ-56"],
                "infrastructure": {
                    "owner": "T07",
                    "reason": "既有回归测试，T07 只复跑；不是本图新建",
                },
            }
        )
    for step in t07["steps"]:
        if step["run"]["id"] == "C-03":
            step["do"] = "账本链校验的离线收据：篡改/缺段/HEAD 不一致必须被拒"
            step["expect"] = (
                "tests.test_ledger_e2e 退出 0，篡改与缺段各自由 E_SEGMENT_TAMPERED 拒绝；"
                "本仓真实账本的前后比较见 C-05"
            )
            step["action"] = "账本链校验（离线收据）"
            step["run"]["cmd"] = "{python} -m unittest tests.test_ledger_e2e"
        if step["run"]["id"] == "C-08":
            step["run"]["cmd"] = (
                "{python} -m codist.drawing check --stage full drawings/DRW-0003.md"
            )
            step["do"] = "注册后从 drawing 入口幂等复跑 full：冻结门在真实注册路径上"
            step["expect"] = (
                "codist.drawing check --stage full drawings/DRW-0003.md 退出 0，"
                "EP-04 的 e2e 在已注册内容上可复跑"
            )
            step["action"] = "drawing 注册入口复跑（EP-04 e2e）"

    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    TARGET.write_bytes((head + MARKER + rendered + "\n```" + tail).encode("utf-8"))
    print(drawing_hash(block))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
