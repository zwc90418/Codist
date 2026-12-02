"""Pure full-tree snapshot identity and drift comparison for AC-211 (domain layer)."""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import Any

from .canonical import canonical_bytes, sha256_hex

SCHEMA = "codist/waiver-snapshot@1"
EXCLUDED_DIRS = frozenset({".git", "__pycache__", ".pytest_cache"})
EXCLUDED_TOP = frozenset({"ledger", "run"})
EXCLUDED_FILES = frozenset({".lock"})
DEFAULT_WORKSPACE = (".waiver-tmp/",)
_HEX64 = re.compile(r"[0-9a-f]{64}")
_PROJECTION_RE = re.compile(r"^docs/closure/M[0-9]+[A-Z]?\.json$")


def _key(path: str, fold_case: bool) -> str:
    return path.casefold() if fold_case else path


def normalize_rel(raw: Any, *, allow_dir: bool = False) -> str | None:
    if not isinstance(raw, str): return None
    text = raw.strip().replace("\\", "/")
    is_dir = allow_dir and text.endswith("/")
    if not text or text.startswith("/") or ":" in text or "\x00" in text: return None
    parts = [p for p in text.split("/") if p and p != "."]
    if not parts or ".." in parts: return None
    return "/".join(parts) + ("/" if is_dir else "")


def is_excluded(
    rel: str,
    *,
    is_dir: bool = False,
    extra_excluded: Collection[str] = (),
    skip_projections: bool = False,
    temp_prefixes: Collection[str] = (),
    fold_case: bool = False,
) -> bool:
    if not isinstance(rel, str) or not rel: return True
    parts = rel.split("/")
    kparts = [part.casefold() for part in parts] if fold_case else parts
    dir_parts = kparts if is_dir else kparts[:-1]
    if any(p in EXCLUDED_DIRS for p in dir_parts) or (dir_parts and dir_parts[0] in EXCLUDED_TOP):
        return True
    if not is_dir and kparts[-1] in EXCLUDED_FILES:
        return True
    krel = _key(rel, fold_case)
    if any((is_dir and krel == (kp := _key(pref, fold_case)).rstrip("/")) or krel.startswith(_key(pref, fold_case)) for pref in temp_prefixes):
        return True
    if not is_dir and skip_projections and _PROJECTION_RE.fullmatch(rel) is not None:
        return True
    return not is_dir and krel in {_key(p, fold_case) for p in extra_excluded}


def normalize_workspace(paths: Iterable[str] = ()) -> tuple[str, ...]:
    return tuple(sorted({p for raw in (*DEFAULT_WORKSPACE, *paths) if (p := normalize_rel(raw, allow_dir=True)) is not None}))


def in_writable(path: str, writable: Collection[str], *, fold_case: bool = False) -> bool:
    p = _key(path, fold_case)
    return any(p == (wk := _key(w, fold_case)) or (wk.endswith("/") and p.startswith(wk)) for w in writable)


def locked_in_writable(before: Mapping[str, str], writable: Collection[str], *, fold_case: bool = True) -> tuple[str, ...]:
    ws = tuple(p for raw in writable if (p := normalize_rel(raw, allow_dir=True)) is not None)
    expanded = tuple(sorted({*(w.rstrip("/") for w in ws), *(w.rstrip("/") + "/" for w in ws)}))
    return tuple(sorted(path for path in before if in_writable(path, expanded, fold_case=fold_case)))


def identity_digest(files: Mapping[str, str], source_map: Mapping[str, str] | None = None) -> str:
    if not files: return ""
    norm_files: dict[str, str] = {}
    for key in sorted(files):
        val = files[key]
        if type(key) is not str or type(val) is not str or _HEX64.fullmatch(val) is None: return ""
        norm_files[key] = val
    norm_map = {str(k): str(v) for k, v in sorted((source_map or {}).items())}
    return sha256_hex(canonical_bytes({"files": norm_files, "source_map": norm_map}))


def diff(before: Mapping[str, str], after: Mapping[str, str], writable: Collection[str] = (), *, fold_case: bool = False) -> list[str]:
    ws = tuple(p for raw in writable if (p := normalize_rel(raw, allow_dir=True)) is not None)
    before_keys = {_key(k, fold_case) for k in before}
    return [path for path in sorted(before.keys() | after.keys())
            if before.get(path) != after.get(path) and not (_key(path, fold_case) not in before_keys and in_writable(path, ws, fold_case=fold_case))]


def same_snapshot(a: Any, b: Any) -> bool:
    return type(a) is str and type(b) is str and _HEX64.fullmatch(a) is not None and a == b


def review_report_paths(events: Sequence[Mapping[str, Any]]) -> frozenset[str]:
    return frozenset(norm for ev in events if isinstance(ev, Mapping) and ev.get("type") == "review.received" and (ev.get("actor") or {}).get("role") == "reviewer"
                     if (norm := normalize_rel(((ev.get("payload") or {}).get("report") or {}).get("path"))) is not None)
