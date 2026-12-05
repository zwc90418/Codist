"""r2 文本修复：只改 M7 的 from_state / to_state（codex-r1 MS23-01/02/03）。

其余字段一律不碰：改完再跑 check，并与 rev22 投影复核既有里程碑未动。
"""

from __future__ import annotations

import json
from pathlib import Path

PATH = Path("docs/MILESTONES.draft.md")
FENCE = "```codist-milestones\n"
CLOSE = "\n```"

FROM_STATE = (
    "M6 已有全局评审通道与探针，codist.next 也能判阶段；缺的是派发合同的强制约束："
    "没有类型映射、没有提交门、没有机器收据 schema"
)
TO_STATE = (
    "REQ-140…152 落地：四类 worker 与类型 md 注入、三轴派发且 stage 由工具给、"
    "提交合同与提交门（只关制品类）、只读干跑成功路径、激活前置与幂等、"
    "按类型 agent 通道与优先级探针及 dispatch.deferred、三层预算、"
    "收据契约与配置决定的自评审边界、worker 只申请不自裁、教学门，全部离线可跑通"
)


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    head, rest = text.split(FENCE, 1)
    body, tail = rest.split(CLOSE, 1)
    block = json.loads(body)
    m7 = next((m for m in block["milestones"] if m["id"] == "M7"), None)
    if m7 is None:
        print("没有 M7", flush=True)
        return 3
    m7["from_state"] = FROM_STATE
    m7["to_state"] = TO_STATE
    PATH.write_bytes((head + FENCE + json.dumps(block, ensure_ascii=False, indent=2)
                      + CLOSE + tail).encode("utf-8"))
    print("patched M7 from_state/to_state")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
