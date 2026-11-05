"""只读探针：列出目标模块的顶层导入与主要公开符号（给人核对 wiring 用）。"""
from __future__ import annotations

import ast
import pathlib

TARGETS = [
    "arch", "arch_schema", "arch_snapshot", "arch_model", "arch_layers",
    "milestones", "plan_model", "arch_impact", "impact", "dispatch", "closure",
    "review_placeholder", "review_debt", "prd", "ledger_core", "drawing_codes",
    "drawing_arch_pin",
]


def main() -> int:
    for name in TARGETS:
        path = pathlib.Path("src") / "codist" / f"{name}.py"
        if not path.exists():
            print(f"{name}: MISSING")
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        internal = sorted({
            node.module.split(".")[-1]
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.module
            and node.module.startswith("codist")
        })
        funcs = [node.name for node in tree.body if isinstance(node, ast.FunctionDef)]
        print(f"{name}: imports=[{', '.join(internal)}]")
        print(f"  defs={funcs}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
