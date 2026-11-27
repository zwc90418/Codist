"""Input readers used by the checklist strategy layer."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
from typing import Any


BASELINE_PATH = "docs/capability-baseline.json"
CODIST_SRC = Path(__file__).resolve().parents[1]
PACKAGE_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*$")


def package_installed(name: str) -> bool:
    if not isinstance(name, str) or PACKAGE_PATTERN.fullmatch(name) is None:
        return False
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, AttributeError, ValueError):
        return False


def read_baseline_json(root: str | Path = ".") -> Any:
    return json.loads((Path(root) / BASELINE_PATH).read_text(encoding="utf-8"))


def source_paths(root: str | Path | None = None) -> list[Path]:
    base = Path(root) / "src" / "codist" if root is not None else CODIST_SRC / "codist"
    return sorted(base.glob("*.py"))


def read_source(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def read_manual_text(root: str | Path, relative_path: str) -> str:
    return (Path(root) / relative_path).read_text(encoding="utf-8")
