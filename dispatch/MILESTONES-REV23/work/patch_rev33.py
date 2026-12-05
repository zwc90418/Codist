"""rev23 机器块改钉 PRD rev33（内容与 rev32 逐字相同，只改 revision 与 confirmation）。

只改 `prd` 一个块；`arch`、11 个里程碑、`scale_hint` 一字不动。幂等：已是 rev33 就拒绝。
"""

from __future__ import annotations

import json
from pathlib import Path

PATH = Path("docs/MILESTONES.draft.md")
FENCE = "```codist-milestones\n"
CLOSE = "\n```"

PRD_PIN = {
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
}
ARCH_PIN = {
    "id": "ARCH-0001",
    "rev": 18,
    "hash": "fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a",
}


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    head, rest = text.split(FENCE, 1)
    body, tail = rest.split(CLOSE, 1)
    block = json.loads(body)
    if block["prd"]["rev"] == 33:
        print("已经是 rev33，拒绝重复改写")
        return 3
    if block["prd"]["rev"] != 32 or block["arch"] != ARCH_PIN:
        print(f"前置不符：prd={block['prd']} arch={block['arch']}")
        return 3
    before = {m["id"]: (m["req_refs"], m["after"], m["from_state"], m["to_state"])
              for m in block["milestones"]}
    block["prd"] = PRD_PIN
    after = {m["id"]: (m["req_refs"], m["after"], m["from_state"], m["to_state"])
             for m in block["milestones"]}
    assert before == after, "里程碑内容被改动了"
    PATH.write_bytes((head + FENCE + json.dumps(block, ensure_ascii=False, indent=2)
                      + CLOSE + tail).encode("utf-8"))
    print("pin -> PRD rev33；里程碑与 arch 未变")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
