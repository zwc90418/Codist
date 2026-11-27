"""只读分析：各 CLI 模块的 argparse 构造形态，决定静态重建器要支持哪些写法。"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "src" / "codist"


def functions_with(node: ast.AST) -> list[str]:
    names: list[str] = []

    def visit(current: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(current):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                names.append(f"{prefix}{child.name}")
                visit(child, f"{prefix}{child.name}.")
            else:
                visit(child, prefix)

    visit(node, "")
    return names


def main() -> int:
    for path in sorted(SRC.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        if not any(
            isinstance(node, ast.FunctionDef) and node.name == "main" for node in tree.body
        ):
            continue
        scopes: dict[str, set[str]] = {}
        creators: dict[str, set[str]] = {}
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef):
                continue
            for child in ast.walk(node):
                if isinstance(child, ast.Assign) and isinstance(child.value, ast.Call):
                    func = child.value.func
                    name = (
                        func.attr
                        if isinstance(func, ast.Attribute)
                        else func.id if isinstance(func, ast.Name) else ""
                    )
                    target = child.targets[0]
                    key = ast.unparse(target) if hasattr(ast, "unparse") else "?"
                    if name in ("ArgumentParser",):
                        creators.setdefault("parser", set()).add(node.name)
                    if name in ("add_subparsers", "add_parser", "add_argument"):
                        scopes.setdefault(node.name, set()).add(name)
        fns = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
        print(path.stem, "| funcs:", sorted(fns), "| argparse calls in:", sorted(scopes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
