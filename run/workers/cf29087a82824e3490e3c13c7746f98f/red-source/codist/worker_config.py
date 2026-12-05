"""Four worker types, draft write scopes, and per-dispatch prompt inputs."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum
from hashlib import sha256
from pathlib import Path
from types import MappingProxyType
from typing import Mapping


class WorkerConfigError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        super().__init__(f"{code}: {detail}")


class WriteAuthority(StrEnum):
    APPEND_DISCUSSION = "append_discussion"
    WRITE_DRAFT = "write_draft"
    WRITE_ACTIVE_CURRENT_CODE = "write_active_current_code"


@dataclass(frozen=True, slots=True)
class WorkerType:
    label: str
    writes: Mapping[str, WriteAuthority]


_TYPE_MAP = MappingProxyType({
    "requirements": WorkerType("需求", MappingProxyType({
        "reqdiscuss": WriteAuthority.APPEND_DISCUSSION,
        "prd": WriteAuthority.WRITE_DRAFT,
    })),
    "arch": WorkerType("架构设计", MappingProxyType({"arch": WriteAuthority.WRITE_DRAFT})),
    "management": WorkerType("工程管理", MappingProxyType({
        "milestones": WriteAuthority.WRITE_DRAFT,
        "drawing": WriteAuthority.WRITE_DRAFT,
    })),
    "code": WorkerType("代码", MappingProxyType({"code": WriteAuthority.WRITE_ACTIVE_CURRENT_CODE})),
})


def type_map(worker_type: str) -> WorkerType:
    if not isinstance(worker_type, str):
        raise WorkerConfigError("E_TYPE_MISMATCH", f"worker_type 必须是字符串：{worker_type!r}")
    if worker_type not in _TYPE_MAP:
        raise WorkerConfigError("E_WORKER_TYPE_UNKNOWN", f"未知 worker_type：{worker_type!r}")
    return _TYPE_MAP[worker_type]


def write_authority(worker_type: str, artifact_kind: str) -> WriteAuthority:
    scope = type_map(worker_type).writes
    if not isinstance(artifact_kind, str):
        raise WorkerConfigError("E_TYPE_MISMATCH", f"artifact_kind 必须是字符串：{artifact_kind!r}")
    if artifact_kind not in scope:
        raise WorkerConfigError(
            "E_WORKER_KIND_MISMATCH",
            f"worker_type {worker_type!r} 不能写 artifact_kind {artifact_kind!r}，仅允许 {sorted(scope)}",
        )
    return scope[artifact_kind]


@dataclass(frozen=True, slots=True)
class TypeDocument:
    text: str
    sha256: str


def load_type_md(worker_type: str, root: str | Path = ".") -> TypeDocument | None:
    type_map(worker_type)
    try:
        raw = (Path(root) / "worker" / f"{worker_type}.md").read_bytes()
    except FileNotFoundError:
        return None
    return TypeDocument(raw.decode("utf-8"), sha256(raw).hexdigest())


def validate_md_binding(inlined_md: str | None, worker_md: object) -> None:
    """Verify the metadata against this request's inline snapshot."""
    expected = None if inlined_md is None else {
        "sha256": sha256(inlined_md.encode("utf-8")).hexdigest(),
    }
    if worker_md != expected:
        raise WorkerConfigError("E_FIELD_OUT_OF_RANGE", "worker_md 与本次提示词内联内容的 sha256 不符")


def prepare_dispatch(
    worker_type: str, artifact_kind: str, stage: str, prompt: str,
    *, root: str | Path = ".", config_digest: str | None = None,
) -> tuple[str, dict[str, object]]:
    """Prepare the prompt and M7 fields for a dispatch whose stage is supplied by the tool."""
    write_authority(worker_type, artifact_kind)
    if not isinstance(stage, str):
        raise WorkerConfigError("E_TYPE_MISMATCH", f"stage 必须是字符串：{stage!r}")
    if config_digest is not None and not isinstance(config_digest, str):
        raise WorkerConfigError("E_TYPE_MISMATCH", "config_digest 必须是字符串")
    document = load_type_md(worker_type, root)
    worker_md = None if document is None else {"sha256": document.sha256}
    validate_md_binding(None if document is None else document.text, worker_md)
    if document is not None:
        prompt += "\n\n## 类型说明（优先级：硬约束 > 项目规则 > 类型 md > skill 教学）\n\n" + document.text
    fields: dict[str, object] = {
        "worker_type": worker_type, "artifact_kind": artifact_kind,
        "stage": stage, "worker_md": worker_md,
    }
    if config_digest is not None:
        fields["config_digest"] = config_digest
    return prompt, fields


_MAP_SOURCE = "worker_config.type_map"
_EVENTS_SOURCE = "worker_runtime.worker_events"
_WORKER_SOURCE = "worker/"
_SKILL_SOURCE = "skills/codist-prd/SKILL.md"
_SKILL_TYPES = re.compile(r"评审的 type 必须与 worker 类型匹配（([^）]+)）")


def _skill_types(matches: list[str]) -> set[str]:
    if len(matches) != 1:
        raise ValueError("找不到唯一的 worker 类型描述")
    labels = {entry.label: name for name, entry in _TYPE_MAP.items()}
    found: set[str] = set()
    for item in matches[0].split("、"):
        label, arrow, kinds = item.strip().partition("→")
        if not arrow or not label.strip() or not kinds.strip():
            raise ValueError(f"worker 类型描述格式错误：{item!r}")
        label = label.strip()
        label = "架构设计" if label == "架构" else label
        name = labels.get(label, label)
        if name in found:
            raise ValueError(f"重复的 worker 类型描述：{label}")
        found.add(name)
    return found


def skill_drift(root: str | Path, events: Mapping[str, object]) -> list[tuple[str, str]]:
    """Compare runtime and configured worker types, plus project declarations when present."""
    root = Path(root)
    sources: dict[str, set[str]] = {_MAP_SOURCE: set(_TYPE_MAP), _EVENTS_SOURCE: set(events)}
    findings: list[tuple[str, str]] = []
    matches: list[str] = []
    try:
        matches = _SKILL_TYPES.findall((root / _SKILL_SOURCE).read_text(encoding="utf-8"))
        skill_types = _skill_types(matches)
    except (OSError, UnicodeError):
        findings.append((_SKILL_SOURCE, "worker 类型漂移，无法读取 skill 描述"))
    except ValueError as exc:
        findings.append((_SKILL_SOURCE, f"worker 类型漂移，{exc}"))
    else:
        sources[_SKILL_SOURCE] = skill_types
    try:
        sources[_WORKER_SOURCE] = {
            path.stem for path in (root / "worker").iterdir()
            if path.suffix == ".md" and path.is_file()
        }
    except FileNotFoundError:
        if matches:
            findings.append((_WORKER_SOURCE, "worker 类型漂移，缺少配置目录"))
        else:
            findings.clear()
    except OSError:
        findings.append((_WORKER_SOURCE, "worker 类型漂移，无法读取配置目录"))
    for name in sorted(set().union(*sources.values())):
        present = [source for source, names in sources.items() if name in names]
        missing = [source for source, names in sources.items() if name not in names]
        if missing:
            outlier = present[0] if len(present) == 1 else missing[0]
            findings.append((outlier, f"worker 类型漂移 {name!r}，有于 {', '.join(present)}，缺于 {', '.join(missing)}"))
    return findings
