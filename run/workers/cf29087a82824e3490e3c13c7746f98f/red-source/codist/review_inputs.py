"""Input readers used by the review model."""

from __future__ import annotations

import json
import os
import re
import stat
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from . import prd_parse
from .canonical import prd_hash

_PRD_ID = re.compile(r"PRD-[0-9]+\Z")
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def _artifact_path(root: str | Path, artifact: str) -> Path:
    path = Path(artifact)
    return path if path.is_absolute() else Path(root) / path


def read_draft_text(root: str | Path, artifact: str) -> str:
    return _artifact_path(root, artifact).read_text(encoding="utf-8")


def _is_reparse_link(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        return os.name == "nt" and bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except FileNotFoundError:
        return False
    except OSError:
        return True


def _safe_repo_file(root: Path, relative: str) -> Path | None:
    resolved_root = root.resolve()
    path = resolved_root / relative
    if not path.is_relative_to(resolved_root) or ".." in path.parts:
        return None
    if any(_is_reparse_link(item) for item in (path, *path.parents) if item.is_relative_to(resolved_root)):
        return None
    try:
        if not path.is_file() or not path.resolve().is_relative_to(resolved_root):
            return None
    except (OSError, RuntimeError):
        return None
    return path


def _read_prd_block(root: Path, prd_id: str, prd_rev: Any, expected_hash: str) -> Mapping[str, Any] | None:
    if not isinstance(prd_id, str) or not _PRD_ID.fullmatch(prd_id):
        return None
    if type(prd_rev) is not int or prd_rev < 1:
        return None
    if not isinstance(expected_hash, str) or not _HEX64.fullmatch(expected_hash):
        return None
    candidates = ((f"prd/{prd_id}.rev{prd_rev}.json", True), (f"prd/{prd_id}.md", False))
    for relative, is_json in candidates:
        path = _safe_repo_file(root, relative)
        if path is None:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if is_json:
            try:
                data = json.loads(raw)
            except (ValueError, RecursionError):
                continue
            if not isinstance(data, dict):
                continue
            if "prd_hash" in data and data["prd_hash"] != expected_hash:
                continue
            block = data.get("machine") if isinstance(data.get("machine"), dict) else data
        else:
            try:
                block, findings = prd_parse.parse_document(raw)
            except (TypeError, ValueError):
                continue
            if not isinstance(block, dict) or findings:
                continue
        if block.get("prd_id") != prd_id or type(block.get("revision")) is not int or block["revision"] != prd_rev:
            continue
        try:
            if prd_hash(block) != expected_hash:
                continue
        except (TypeError, ValueError, RecursionError):
            continue
        return block
    return None


def trace_anchors(root: str | Path, traces: Any, drawing: Any = None) -> tuple[str, ...]:
    """Resolve verified PRD source_refs anchors bound to drawing.prd; return () on any miss, mismatch, or bad shape."""
    if not isinstance(traces, Mapping) or not isinstance(drawing, Mapping):
        return ()
    raw_reqs = traces.get("req_refs")
    if not isinstance(raw_reqs, list) or not raw_reqs or any(not isinstance(item, str) or not item.strip() for item in raw_reqs):
        return ()
    req_refs = {item.strip() for item in raw_reqs}
    drawing_prd = drawing.get("prd")
    if not isinstance(drawing_prd, Mapping) or type(drawing_prd.get("rev")) is not int or drawing_prd["rev"] < 1:
        return ()
    if "prd" in traces:
        trace_prd = traces["prd"]
        if not isinstance(trace_prd, Mapping) or any(
            type(trace_prd.get(key)) is not type(drawing_prd.get(key)) or trace_prd.get(key) != drawing_prd.get(key)
            for key in ("id", "rev", "hash")
        ):
            return ()
    block = _read_prd_block(Path(root), drawing_prd.get("id", ""), drawing_prd.get("rev"), drawing_prd.get("hash", ""))
    if not isinstance(block, Mapping):
        return ()
    requirements = block.get("requirements")
    if not isinstance(requirements, list):
        return ()
    anchors: set[str] = set()
    for req in requirements:
        if not isinstance(req, Mapping):
            return ()
        req_id = req.get("req_id")
        if not isinstance(req_id, str) or not req_id.strip():
            return ()
        if req_id not in req_refs:
            continue
        refs = req.get("source_refs")
        if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
            return ()
        anchors.update(ref.strip() for ref in refs)
    return tuple(sorted(anchors))
