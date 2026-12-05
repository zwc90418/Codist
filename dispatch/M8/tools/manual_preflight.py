"""修补单的派工前置（F05 的 route 轴之外的等价判定）。

为什么需要它：`codist.next preflight` 的 route 轴把"目标任务是当前任务 / 三轴一致"当硬门，
而 M8 收口前图纸任务已全部受理，`next` 的 stage 是 **close**，于是**任何**修补单都会被 route 轴拦下
（这是 F05 自己的 P1 判定的延伸：order 模式只豁免 dispatch 阶段）。在 order 模式学会自述阶段之前，
用本脚本把**仍然适用**的两轴判死：回归命令里的测试模块必须存在、写集必须 ⊆ `order.write` 且不撞 `no_write`。

用法：py -X utf8 dispatch/M8/tools/manual_preflight.py dispatch/M8/REPAIR-01/F02/prompt.md
"""

from __future__ import annotations

import fnmatch
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HEADER = re.compile(r"<!--\s*preflight:(?P<body>.*?)-->")
TEST = re.compile(r"tests\.(test_[A-Za-z0-9_]+)")


def parse_header(path: Path) -> dict[str, str]:
    for line in path.read_text(encoding="utf-8").splitlines()[:10]:
        match = HEADER.search(line)
        if match:
            fields = {}
            for part in match.group("body").split():
                key, _, value = part.partition("=")
                fields[key] = value
            return fields
    raise SystemExit("找不到机器头")


def blocked(path: str, reason: str, fix: str) -> dict[str, str]:
    return {"code": "E_MANUAL_PREFLIGHT", "path": path, "message": reason, "fix": fix}


def main() -> int:
    prompt = ROOT / sys.argv[1]
    head = parse_header(prompt)
    blocks: list[dict[str, str]] = []
    if "order" not in head:
        raise SystemExit("本脚本只判 order= 模式（图纸任务请用 codist.next preflight）")
    order = json.loads((ROOT / head["order"]).read_text(encoding="utf-8"))
    if order.get("task") != head.get("task"):
        blocks.append(blocked(head["order"], f"order.task={order.get('task')!r} 与机器头 {head.get('task')!r} 不一致",
                              "改 order.json 或机器头，别让两份权威打架"))
    write = [item for item in head.get("write", "").split(",") if item]
    allowed = list(order.get("write") or ())
    for path in write:
        if path not in allowed:
            blocks.append(blocked(path, f"写集 {path} 不在 order.write 里", f"要么改 order.write，要么别写 {path}"))
    for path in write:
        for deny in order.get("no_write") or ():
            if fnmatch.fnmatch(path, deny) or path == deny or (deny.endswith("/**") and path.startswith(deny[:-2])):
                blocks.append(blocked(path, f"写集 {path} 命中 no_write {deny}", "从写集里去掉，或先改单"))
    text = prompt.read_text(encoding="utf-8")
    for module in sorted(set(TEST.findall(text))):
        relative = f"tests/{module}.py"
        if relative in write:
            continue  # 本任务自己新建的测试文件，存在性由交付保证
        if not (ROOT / relative).exists():
            blocks.append(blocked(relative, f"回归命令引用的 tests.{module} 不存在",
                                  "改成真实存在的测试模块，或先建它"))
    print(json.dumps({"ok": not blocks, "task": head.get("task"), "write": write,
                      "blocks": blocks}, ensure_ascii=False, indent=2))
    return 0 if not blocks else 2


if __name__ == "__main__":
    raise SystemExit(main())
