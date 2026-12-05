"""只读探针：量最长顶层函数与最长文件，给 `ceilings` 一个可核的实际值。"""
from __future__ import annotations

import ast
import pathlib

MODULES = [
    "arch", "arch_schema", "arch_snapshot", "arch_model", "arch_layers", "milestones",
    "plan_model", "arch_impact", "impact", "dispatch", "closure", "review_placeholder",
    "review_debt", "prd", "ledger_core", "drawing_codes", "prd_revision", "claims",
    "sources", "ledger", "drawing",
]


def main() -> int:
    worst: list[tuple[int, str, str]] = []
    files: list[tuple[int, str]] = []
    for name in MODULES:
        path = pathlib.Path("src") / "codist" / f"{name}.py"
        text = path.read_text(encoding="utf-8")
        files.append((len(text.splitlines()), name))
        tree = ast.parse(text)
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                worst.append((node.end_lineno - node.lineno + 1, name, node.name))
    worst.sort(reverse=True)
    files.sort(reverse=True)
    print("longest functions:", worst[:5])
    print("longest files:", files[:5])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
