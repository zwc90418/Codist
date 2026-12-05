"""DRW-0003 rev17 第六轮：R17-08 把 W-11 接到真实 check_milestone 挂载点。"""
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

    wiring = {w["id"]: w for w in block["architecture"]["wiring"]}
    wiring["W-11"]["to"] = "prd_revision#check_milestone"
    wiring["W-11"]["negative_case"] = (
        "前置里程碑未收口（读取不可证）时注册门拒（E_MILESTONE_NOT_READY）；"
        "已收口图的历史 pin 不追溯由 tests.test_prd_revision_closed 独立验收"
    )
    wiring["W-11"]["negative"]["cmd"] = (
        "{python} -m unittest "
        "tests.test_prd_revision.MilestoneGateTest.test_unreadable_prerequisite_is_not_ready"
    )
    wiring["W-11"]["negative"]["expect_exit"] = 0
    wiring["W-11"]["negative"]["error_code"] = "E_MILESTONE_NOT_READY"

    for task in block["tasks"]:
        if task["task_id"] == "T06":
            authority = task["declarations"]["authority_of"]
            task["declarations"]["authority_of"] = [
                "prd_revision#check_milestone" if item == "prd_revision#closed_milestones" else item
                for item in authority
            ]

    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    TARGET.write_bytes((head + MARKER + rendered + "\n```" + tail).encode("utf-8"))
    print(drawing_hash(block))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
