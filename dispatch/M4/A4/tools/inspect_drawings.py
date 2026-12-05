"""只读探针：列出每张已注册图声明的模块 / handover / 任务 AC 认领。"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path("src").resolve()))

from codist.drawing_parse import parse_document  # noqa: E402


def main() -> int:
    for path in sorted(pathlib.Path("drawings").glob("DRW-*.md")):
        block, findings = parse_document(path.read_text(encoding="utf-8"))
        if block is None:
            print(f"{path.name}: PARSE FAIL {findings}")
            continue
        arch = block.get("architecture") if isinstance(block.get("architecture"), dict) else {}
        modules = [m.get("id") for m in arch.get("modules") or []]
        handover = [h.get("module") for h in block.get("handover") or []]
        print(f"{block['drawing_id']} rev{block['revision']} schema={block['schema']} "
              f"milestone={block.get('milestone')}")
        print(f"  modules: {', '.join(modules)}")
        if handover:
            print(f"  handover: {', '.join(handover)}")
        for task in block.get("tasks") or []:
            traces = task.get("traces") or {}
            print(f"  {task.get('task_id')} {task.get('kind')} "
                  f"ac={traces.get('ac_refs')}")
    print(json.dumps({"count": len(list(pathlib.Path('drawings').glob('DRW-*.md')))},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
