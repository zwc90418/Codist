"""Deterministic task preflight and the code review byte-binding authority."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

from .canonical import canonical_bytes, sha256_hex
from .review_schema import is_offset_time

SCHEMA = "codist/code-bundle@1"
STALE = "E_REVIEW_RECORD_STALE"
_TASK = re.compile(r"DRW-[0-9]{4}/T[0-9]{2}")
_BINDING_FIELDS = ("path", "sha256", "bytes_len")


class BundleError(ValueError):
    def __init__(self, code: str, path: str, detail: str) -> None:
        self.code, self.path, self.detail = code, path, detail
        super().__init__(f"{code}: {path}: {detail}")


@dataclass(frozen=True, slots=True)
class FileBinding:
    path: str
    sha256: str
    bytes_len: int


@dataclass(frozen=True, slots=True)
class CodeBundle:
    drawing_id: str
    task_id: str
    files: tuple[FileBinding, ...]
    diff_hash: str
    changed: tuple[str, ...]
    declared: tuple[str, ...]
    code_facts: dict[str, Any]
    at: str
    schema: str = SCHEMA

    @property
    def task(self) -> str:
        return f"{self.drawing_id}/{self.task_id}"

    def to_bytes(self) -> bytes:
        return canonical_bytes(asdict(self)) + b"\n"

    def materials(self) -> dict[str, str]:
        return {"diff": self.diff_hash, **{f"file:{item.path}": item.sha256 for item in self.files}}


def task_path(task: str) -> str:
    if not isinstance(task, str) or not _TASK.fullmatch(task):
        raise BundleError("E_FIELD_OUT_OF_RANGE", "/task", "expected DRW-xxxx/Txx")
    return f"dispatch/{task}/code-bundle.json"


def _relative(path: str) -> str:
    if (not isinstance(path, str) or any(char in path for char in '\\:*?"<>|')
            or any(ord(char) < 32 for char in path)
            or any(not part or part.rstrip(" .") != part for part in path.split("/"))):
        raise BundleError("E_FIELD_OUT_OF_RANGE", "/artifact", f"expected a repository-relative POSIX path: {path!r}")
    return path


def _paths(paths: Iterable[str]) -> tuple[str, ...]:
    if isinstance(paths, (str, bytes, Mapping)) or not isinstance(paths, Iterable):
        raise BundleError("E_FIELD_OUT_OF_RANGE", "/artifact", "expected a collection of repository paths")
    return tuple(sorted({_relative(path) for path in paths}))


def _read(root: Path, relative: str, missing_code: str) -> bytes:
    path = root / relative
    try:
        if path.resolve(strict=True) != path or not path.is_file():
            raise OSError("must be a regular file without path aliases or links")
        return path.read_bytes()
    except (OSError, ValueError, RuntimeError) as exc:
        raise BundleError(missing_code, "/artifact", f"cannot read {relative}: {exc}") from exc


def _binding(relative: str, data: bytes) -> FileBinding:
    return FileBinding(relative, sha256_hex(data), len(data))


def _build(
    root: Path, drawing_id: str, task_id: str, changed: Iterable[str], declared: Iterable[str],
    code_facts: Mapping[str, Any], at: str, *, missing_code: str,
) -> CodeBundle:
    if not isinstance(drawing_id, str) or not isinstance(task_id, str):
        raise BundleError("E_FIELD_OUT_OF_RANGE", "/task", "drawing_id and task_id must be strings")
    manifest = task_path(f"{drawing_id}/{task_id}")
    changed, declared = _paths(changed), _paths(declared)
    if not isinstance(code_facts, Mapping) or not is_offset_time(at):
        raise BundleError("E_FIELD_OUT_OF_RANGE", "/artifact", "expected code facts and an injected offset time")
    if "diff_path" not in code_facts:
        raise BundleError("E_FIELD_MISSING", "/code_facts/diff_path", "task diff evidence is required")
    diff_path = _relative(code_facts["diff_path"])
    materials = {*changed, diff_path}
    if manifest.casefold() in {path.casefold() for path in materials}:
        raise BundleError("E_FIELD_OUT_OF_RANGE", "/artifact", "a bundle cannot review itself")
    paths = materials.union(declared)
    if len(paths) != len({path.casefold() for path in paths}):
        raise BundleError("E_FIELD_OUT_OF_RANGE", "/artifact", "case aliases are not portable repository paths")
    try:
        facts = json.loads(canonical_bytes({**code_facts, "undeclared": sorted(set(changed) - set(declared))}))
    except (TypeError, ValueError, RecursionError) as exc:
        raise BundleError("E_FIELD_OUT_OF_RANGE", "/artifact", "code facts must be canonical JSON") from exc
    files = tuple(_binding(path, _read(root, path, missing_code)) for path in sorted(materials))
    diff_hash = next(item.sha256 for item in files if item.path == diff_path)
    return CodeBundle(drawing_id, task_id, files, diff_hash, changed, declared, facts, at)


def build_bundle(
    root: str | Path, drawing_id: str, task_id: str, changed: Iterable[str], declared: Iterable[str],
    code_facts: Mapping[str, Any], at: str,
) -> CodeBundle:
    """Snapshot changed paths plus the raw task diff named by code_facts.diff_path; declared is the scope baseline."""
    return _build(Path(root).resolve(), drawing_id, task_id, changed, declared, code_facts, at,
                  missing_code="E_FIELD_MISSING")


def verify_bundle(
    root: str | Path, relative: str, *, report_input: Mapping[str, Any] | None = None,
    expected: tuple[str, str, int] | None = None,
) -> tuple[CodeBundle, FileBinding]:
    """Resolve, re-read and bind the exact manifest and materials without writing either."""
    root, relative = Path(root).resolve(), _relative(relative)
    raw = _read(root, relative, STALE if expected is not None or report_input is not None else "E_FIELD_MISSING")
    binding = _binding(relative, raw)
    actual = (binding.path, binding.sha256, binding.bytes_len)
    if expected is not None and actual != expected:
        raise BundleError(STALE, "/input/artifact", f"manifest binding changed: {relative}")
    if report_input is not None and actual != tuple(report_input["artifact"].get(key) for key in _BINDING_FIELDS):
        raise BundleError(STALE, "/input/artifact", f"report no longer binds {relative}")
    try:
        document = json.loads(raw)
        if document["schema"] != SCHEMA or task_path(f"{document['drawing_id']}/{document['task_id']}") != relative:
            raise ValueError("expected codist/code-bundle@1 at the task's canonical path")
        listed = document["files"]
        if not isinstance(listed, list) or any(not isinstance(item, dict) or not isinstance(item.get("path"), str)
                                               for item in listed):
            raise ValueError("expected file bindings")
        rebuilt = _build(root, document["drawing_id"], document["task_id"], document["changed"],
                         document["declared"], document["code_facts"], document["at"], missing_code=STALE)
        before = {item["path"]: item for item in listed}
        for item in rebuilt.files:
            if asdict(item) != before.get(item.path):
                raise BundleError(STALE, "/input/materials", f"reviewed bytes changed: {item.path}")
        if raw != rebuilt.to_bytes():
            raise ValueError("manifest does not match its canonical task snapshot")
    except BundleError:
        raise
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise BundleError("E_FIELD_OUT_OF_RANGE", "/artifact", f"invalid code bundle {relative}: {exc}") from exc
    if report_input is not None:
        artifact = report_input["artifact"]
        if artifact["kind"] != "code":
            raise BundleError("E_FIELD_OUT_OF_RANGE", "/input/artifact/kind", "expected a code artifact")
        if artifact["id"] != rebuilt.task:
            raise BundleError(STALE, "/input/artifact", f"report task does not match {rebuilt.task}")
        if report_input["materials"] != rebuilt.materials():
            raise BundleError(STALE, "/input/materials", f"report materials do not match {relative}")
    return rebuilt, binding
