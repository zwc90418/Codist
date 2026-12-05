"""只读：打印 ARCH-0001 当前工作稿的机器块层表与模块表。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def block_of(text: str, kind: str) -> dict:
    marker = "```" + kind + "\n"
    start = text.index(marker) + len(marker)
    end = text.index("\n```", start)
    return json.loads(text[start:end])


def main() -> None:
    text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    block = block_of(text, "codist-arch")
    print("schema", block.get("schema"))
    print("arch_id", block.get("arch_id"), "revision", block.get("revision"))
    print("top keys", sorted(block))
    print("LAYERS")
    for layer in block.get("layers") or []:
        print(" ", json.dumps(layer, ensure_ascii=False, sort_keys=True))
    print("MODULES")
    for module in block.get("modules") or []:
        print(" ", json.dumps(module, ensure_ascii=False, sort_keys=True))
    print("ENTRYPOINTS")
    for entry in block.get("entrypoints") or []:
        print(" ", json.dumps(entry, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
