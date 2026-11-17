"""DRW-0003 rev17 第五轮：处理 codex r4 的 2 P1 + 1 P2。

- W-11/W-13 的 from 改为真实的 drawing 注册入口 EP-04（attached checks 的挂载点），
  不再写 closure#main 的假边。
- C-03 把“HEAD 哈希不符可恢复”和“HEAD 序号越界拒绝”分开；D-03/D-04 限定真实覆盖。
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
    wiring = {w["id"]: w for w in arch["wiring"]}

    # W-11/W-13 的真实挂载点是 drawing.check_file 的 run_attached_checks（EP-04 full），
    # 不是 closure#main 自己。
    wiring["W-11"]["from"] = "entrypoint:EP-04"
    wiring["W-11"]["e2e"]["cmd"] = FULL
    wiring["W-11"]["negative_case"] = (
        "读不到 milestone.closed 时按未收口处理；未收口图的 PRD 变更仍报 "
        "E_PRD_HASH_MISMATCH（已收口图的历史 pin 不追溯）"
    )
    wiring["W-11"]["negative"]["cmd"] = "{python} -m unittest tests.test_prd_revision_closed"
    wiring["W-11"]["negative"]["expect_exit"] = 0
    wiring["W-11"]["negative"]["error_code"] = "E_PRD_HASH_MISMATCH"

    wiring["W-13"]["from"] = "entrypoint:EP-04"
    wiring["W-13"]["e2e"]["cmd"] = FULL
    wiring["W-13"]["negative_case"] = (
        "drawing 注册时声明闭集未登记的键被拒（E_DECL_UNKNOWN），不进入注册"
    )

    for entry in arch["entrypoints"]:
        if entry.get("id") == "EP-04":
            entry["resolution_by"] = ["T06"]
        if entry.get("id") == "EP-01":
            entry["resolution_by"] = ["T05", "T03"]

    tasks = {task["task_id"]: task for task in block["tasks"]}
    t07 = tasks["T07"]
    for step in t07["steps"]:
        if step["run"]["id"] == "C-03":
            step["do"] = (
                "账本链校验的离线收据：篡改/缺段/HEAD 序号越界必须被拒"
            )
            step["expect"] = (
                "tests.test_ledger_e2e 与 tests.test_ledger_recover 退出 0："
                "篡改/缺段/HEAD 序号越界各自由 E_SEGMENT_TAMPERED 拒绝；"
                "HEAD 哈希不符但可恢复的缓存异常按恢复成功处理，不混为拒绝"
            )
    for deliverable in t07["deliverables"]:
        if deliverable.get("name") == "tests/test_ledger_e2e.py":
            deliverable["shape"] = (
                "既有账本链 e2e 回归：空/非空 current 的轮转链路与篡改拒绝；"
                "T07 C-03 复跑，不新建"
            )
        if deliverable.get("name") == "tests/test_ledger_recover.py":
            deliverable["shape"] = (
                "既有账本恢复回归：缺段/HEAD 序号越界/可恢复的 HEAD 哈希不符；"
                "T07 C-03 复跑，不新建"
            )

    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    TARGET.write_bytes((head + MARKER + rendered + "\n```" + tail).encode("utf-8"))
    print(drawing_hash(block))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
