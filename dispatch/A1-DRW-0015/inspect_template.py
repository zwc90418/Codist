"""只读探针：把一份已注册 @7 图纸的步骤/交付物/wiring 形状抽出来当模板。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document  # noqa: E402


def main(argv: list[str]) -> int:
    name = argv[1] if len(argv) > 1 else "DRW-0014"
    block, findings = read_document(ROOT / "drawings" / f"{name}.md")
    print("findings", findings)
    print("schema", block.get("schema"), "revision", block.get("revision"))
    print("confirmation", json.dumps(block.get("confirmation"), ensure_ascii=False))
    for task in block.get("tasks") or []:
        print("=" * 60)
        print(task.get("task_id"), task.get("kind"), task.get("touches"))
        for step in task.get("steps") or []:
            print(json.dumps(step, ensure_ascii=False))
        print("expected:", json.dumps(task.get("expected"), ensure_ascii=False))
        print("deliverables:", json.dumps(task.get("deliverables"), ensure_ascii=False))
    print("#" * 60)
    for edge in block["architecture"].get("wiring") or []:
        print(json.dumps(edge, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
