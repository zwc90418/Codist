"""Map ``tests/test_*.py`` class.method -> error codes it asserts, by AST (read-only)."""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

CODE_RE = re.compile(r"\b[EW]_[A-Z0-9_]+\b")


def codes_in(node: ast.AST) -> list[str]:
    found: list[str] = []
    for child in ast.walk(node):
        if isinstance(child, ast.Constant) and isinstance(child.value, str):
            found.extend(CODE_RE.findall(child.value))
    seen: list[str] = []
    for code in found:
        if code not in seen:
            seen.append(code)
    return seen


def main(paths: list[str]) -> int:
    for path in paths:
        tree = ast.parse(Path(path).read_text(encoding="utf-8"))
        print("=" * 78)
        print(path)
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            print(" ", node.name)
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name.startswith("test"):
                    print(f"    {child.name}: {','.join(codes_in(child))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
