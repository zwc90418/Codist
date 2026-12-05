"""rev22 → rev23 机器块重建：只换 pin / scale_hint / 插入 M7 / 改名 M7→M8、M8→M9。

M1…M6、M5B、M5C 的每个字段都从旧块原样搬过来（不手抄字面量），改完再让
``codist.milestones check`` 判。幂等：已经是 rev23 时拒绝执行，避免二次改写。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PATH = Path("docs/MILESTONES.draft.md")
FENCE = "```codist-milestones\n"
CLOSE = "\n```"

NEW_M7 = {
    "id": "M7",
    "title": "worker 运行时：四类 worker、三轴派发、提交门与收据",
    "after": ["M6"],
    "from_state": "派工只有一条通用通道：没有类型映射、没有提交门、没有收据，stage 由 worker 自报",
    "to_state": (
        "REQ-140…152 落地：四类 worker 与类型 md 注入、三轴派发且 stage 由工具给、"
        "提交合同与提交门（只关制品类）、激活前置与幂等、三层预算、收据契约与 codex "
        "自评审边界、教学门，全部离线可跑通"
    ),
    "req_refs": [f"REQ-{n}" for n in range(140, 153)],
}

PRD_PIN = {
    "id": "PRD-0001",
    "rev": 32,
    "hash": "ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a",
}
ARCH_PIN = {
    "id": "ARCH-0001",
    "rev": 18,
    "hash": "fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a",
}
SCALE_HINT = {
    "mode": "target_count",
    "target": 11,
    "derived_count": 11,
    "rationale": (
        "152 条 REQ / 178 条 AC 的规模，加上操作员 2026-11-16 把 M7/M8/M9 按 3 个拆分的"
        "决定：原 percent=10 口径 ceil(100/10)=10 只推出 10 个，与实际 11 个不符，故改用"
        "目标个数口径；不为迁就 percent 而合并里程碑（合并会把督导运行时或代码评审塞回"
        "M7，正是这次拆分要去掉的耦合）。"
    ),
}


def main() -> int:
    raw = PATH.read_bytes()
    text = raw.decode("utf-8")
    if text.count(FENCE) != 1:
        print("E_MS_BLOCK_MISSING/DUPLICATE: 机器块不是恰好一个", file=sys.stderr)
        return 3
    head, rest = text.split(FENCE, 1)
    body, tail = rest.split(CLOSE, 1)
    block = json.loads(body)
    if block["schema"] != "codist/milestones@2":
        print(f"schema={block['schema']} 不是 @2", file=sys.stderr)
        return 3
    if block["prd"]["rev"] == 32 or len(block["milestones"]) == 11:
        print("已经是 rev23 形状，拒绝重复改写", file=sys.stderr)
        return 3
    old = block["milestones"]
    old_ids = [m["id"] for m in old]
    assert old_ids == ["M1", "M2", "M3", "M4", "M5", "M5B", "M5C", "M6", "M7", "M8"], old_ids

    renamed: list[dict] = []
    for item in old:
        if item["id"] == "M7":
            item = {**item, "id": "M8", "after": ["M7"]}
        elif item["id"] == "M8":
            item = {**item, "id": "M9", "after": ["M8"]}
        renamed.append(item)

    index = next(i for i, m in enumerate(renamed) if m["id"] == "M8")
    milestones = renamed[:index] + [dict(NEW_M7)] + renamed[index:]

    block["prd"] = PRD_PIN
    block["milestones"] = milestones
    block["arch"] = ARCH_PIN
    block["scale_hint"] = SCALE_HINT

    dumped = json.dumps(block, ensure_ascii=False, indent=2)
    PATH.write_bytes((head + FENCE + dumped + CLOSE + tail).encode("utf-8"))
    print(f"wrote {PATH}: {len(milestones)} 个里程碑，"
          f"{sum(len(m['req_refs']) for m in milestones)} 条 req 归属")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
