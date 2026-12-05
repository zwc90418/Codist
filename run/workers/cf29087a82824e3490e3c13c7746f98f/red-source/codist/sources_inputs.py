"""Input readers for the requirements-source model."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


SOURCES_DIR = "reqdiscuss"
COVERAGE_NAME = "coverage.json"
HEADING = re.compile(r"^(?P<level>#{2,4})\s+(?P<title>\S.*?)\s*$")


def project_dirs(root: str | Path) -> list[Path]:
    base = Path(root) / SOURCES_DIR
    if not base.is_dir():
        return []
    return sorted(path for path in base.iterdir() if path.is_dir())


def document_paths(directory: str | Path) -> list[Path]:
    return sorted(Path(directory).glob("*.md"))


def read_document_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def read_coverage_json(directory: str | Path) -> tuple[bool, Any]:
    path = Path(directory) / COVERAGE_NAME
    if not path.exists():
        return False, None
    return True, json.loads(read_document_text(path))


def anchors_from_text(path: Path, project: str, text: str) -> list[dict[str, Any]]:
    prefix = f"{project}/" if project else ""
    anchors: list[dict[str, Any]] = []
    in_fence = False
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING.match(line)
        if match is None:
            continue
        anchors.append(
            {
                "id": f"{prefix}{path.stem}#{len(anchors) + 1:02d}",
                "project": project,
                "file": path.name,
                "level": len(match.group("level")),
                "title": match.group("title"),
                "line": number,
            }
        )
    return anchors
