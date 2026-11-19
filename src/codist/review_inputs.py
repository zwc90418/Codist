"""Input readers used by the review model."""

from __future__ import annotations

from pathlib import Path


def _artifact_path(root: str | Path, artifact: str) -> Path:
    path = Path(artifact)
    return path if path.is_absolute() else Path(root) / path


def read_draft_text(root: str | Path, artifact: str) -> str:
    return _artifact_path(root, artifact).read_text(encoding="utf-8")
