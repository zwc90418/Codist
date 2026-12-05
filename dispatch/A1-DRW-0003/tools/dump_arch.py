"""只读打印图纸机器块的架构字段，供本轮比对用。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from codist.drawing import read_document  # noqa: E402


def main(argv: list[str]) -> int:
    block, problems = read_document(argv[0])
    if block is None or problems:
        print(problems)
        return 1
    arch = block["architecture"]
    print("layers:", json.dumps(arch["layers"], ensure_ascii=False))
    print("modules:", json.dumps([(m["id"], m["layer"]) for m in arch["modules"]], ensure_ascii=False))
    print("wiring:", json.dumps([(w["from"], w["to"]) for w in arch["wiring"]], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
