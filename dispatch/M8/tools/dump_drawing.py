"""把一张已注册图纸的机器块结构打印出来（键名/类型/小样本），当 M8a 图的模板参照。"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "M8A"


def shape(value, depth=0, maxdepth=3):
    pad = "  " * depth
    if isinstance(value, dict):
        lines = []
        for k, v in value.items():
            if isinstance(v, (dict, list)) and depth < maxdepth:
                lines.append(f"{pad}{k}:")
                lines.extend(shape(v, depth + 1, maxdepth))
            else:
                s = json.dumps(v, ensure_ascii=False)
                lines.append(f"{pad}{k} = {s[:150]}")
        return lines
    if isinstance(value, list):
        lines = [f"{pad}[{len(value)} items]"]
        if value and depth < maxdepth:
            lines.extend(shape(value[0], depth + 1, maxdepth))
        return lines
    return [f"{pad}{json.dumps(value, ensure_ascii=False)[:150]}"]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    target = sys.argv[1] if len(sys.argv) > 1 else "drawings/DRW-0022.md"
    text = (ROOT / target).read_text(encoding="utf-8")
    m = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    if not m:
        m = re.search(r"```[a-z-]*drawing[a-z-]*\n(.*?)\n```", text, re.S)
    block = json.loads(m.group(1))
    lines = [f"# {target}", f"schema={block.get('schema')} revision={block.get('revision')}",
             f"tasks={len(block.get('tasks') or [])}", "", "== top =="]
    top = {k: v for k, v in block.items() if k != "tasks"}
    lines.extend(shape(top, 0, 3))
    lines.append("")
    lines.append("== task[0] ==")
    lines.extend(shape(block["tasks"][0], 0, 3))
    lines.append("")
    lines.append("== task ids / kinds / titles ==")
    for t in block["tasks"]:
        lines.append(f"{t['task_id']} {t['kind']:10} {t['title'][:60]}")
    (OUT / "template-shape.txt").write_text("\n".join(lines), encoding="utf-8")
    print(f"ok -> {OUT / 'template-shape.txt'} ({len(lines)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
