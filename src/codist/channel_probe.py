"""Worker channel plans and the shared reviewer/worker serial probe."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .canonical import content_hash
from .worker_config import type_map

CHANNELS = frozenset({"dsh", "claude", "codex", "local"})
MIN_GROUPS, MAX_GROUPS = 1, 5
GROUP_FIELDS = ("vendor", "model", "effort", "channel")
Group = Mapping[str, Any]
Transport = Callable[[Group], object]


class ChannelConfigError(ValueError):
    """The tool-owned worker configuration is invalid."""


class WorkerPlanMissing(ChannelConfigError):
    """Neither the role-specific plan nor the legacy default exists."""


class ChannelPriorityError(ValueError):
    """The probe result does not match the configured priority prefix."""


def group_id(group: Group) -> str:
    return content_hash({field: group[field] for field in GROUP_FIELDS})


def ordered_groups(groups: Sequence[Group]) -> tuple[Group, ...]:
    if all(type(group.get("priority")) is int for group in groups):
        return tuple(sorted(groups, key=lambda group: (group["priority"], str(group.get("name", "")))))
    return tuple(groups)


@dataclass(frozen=True, slots=True)
class WorkerPlan:
    groups: tuple[Group, ...]
    config_digest: str

    def verify_selection(self, decision: ProbeResult) -> None:
        tried = tuple(attempt.group_id for attempt in decision.attempts)
        expected = tuple(group_id(group) for group in self.groups)
        if decision.actual_index is None:
            valid = tried == expected and all(not attempt.ok for attempt in decision.attempts)
        else:
            valid = (
                0 <= decision.actual_index < len(self.groups)
                and decision.actual_index + 1 == len(tried)
                and tried == expected[:len(tried)]
                and tuple(attempt.ok for attempt in decision.attempts) == (False,) * (len(tried) - 1) + (True,)
            )
        if not valid:
            raise ChannelPriorityError("E_FIELD_OUT_OF_RANGE: selection does not match the configured priority")


def load_worker_plan(root: Path, worker_type: str) -> WorkerPlan:
    """Read worker/<type>.json, falling back to worker/default.json only if absent."""
    type_map(worker_type)
    for name in (worker_type, "default"):
        path = root / "worker" / f"{name}.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (ValueError, OSError) as exc:
            raise ChannelConfigError(f"E_CHANNEL_CONFIG: cannot read worker/{path.name}") from exc
        return _worker_plan(data, f"worker/{path.name}")
    raise WorkerPlanMissing(f"E_FIELD_MISSING: neither worker/{worker_type}.json nor worker/default.json exists")


def _worker_plan(data: object, source: str) -> WorkerPlan:
    groups = data.get("channels") if isinstance(data, dict) and set(data) == {"channels"} else None
    if not isinstance(groups, list) or not MIN_GROUPS <= len(groups) <= MAX_GROUPS:
        raise ChannelConfigError(f"E_CHANNEL_CONFIG: {source} requires {MIN_GROUPS}–{MAX_GROUPS} channels")
    fields = set(GROUP_FIELDS)
    for index, group in enumerate(groups, start=1):
        if (not isinstance(group, dict) or not fields <= group.keys() <= fields | {"priority"}
                or any(not isinstance(group[field], str) or not group[field].strip() for field in GROUP_FIELDS)
                or group["channel"] not in CHANNELS
                or ("priority" in group and type(group["priority"]) is not int)):
            raise ChannelConfigError(f"E_CHANNEL_CONFIG: invalid channel group {index} in {source}")
    if any("priority" in group for group in groups) and not all("priority" in group for group in groups):
        raise ChannelConfigError(f"E_CHANNEL_CONFIG: {source} must set priority for all groups or for none")
    ordered = ordered_groups(groups)
    ids = [group_id(group) for group in ordered]
    if len(ids) != len(set(ids)):
        raise ChannelConfigError(f"E_CHANNEL_CONFIG: duplicate channel group in {source}")
    return WorkerPlan(tuple(MappingProxyType(group) for group in ordered), content_hash(list(ordered)))


@dataclass(frozen=True, slots=True)
class ProbeAttempt:
    group_id: str
    name: str
    ok: bool
    latency_ms: int
    reason: str


@dataclass(frozen=True, slots=True)
class ProbeResult:
    groups: tuple[Group, ...]
    attempts: tuple[ProbeAttempt, ...]
    actual_index: int | None


def default_transport(group: Group) -> dict[str, Any]:
    """Probe the built-in local transport. Remote transports require an adapter."""
    if group["channel"] == "local":
        return {"ok": True, "latency_ms": 0}
    return {"ok": False, "reason": "transport_unavailable", "latency_ms": 0}


def probe_serial(
    groups: Sequence[Group], transport: Transport, *, identify: Callable[[Group], str] = group_id,
) -> ProbeResult:
    """Probe in priority order, stopping after the first successful transport."""
    ordered = ordered_groups(groups)
    attempts: list[ProbeAttempt] = []
    for index, group in enumerate(ordered):
        try:
            response = transport(group)
        except Exception as exc:
            response = {"ok": False, "reason": f"transport_error:{type(exc).__name__}"}
        if not isinstance(response, dict):
            response = {"ok": False, "reason": "transport_shape"}
        ok = response.get("ok") is True
        latency = response.get("latency_ms", 0)
        attempts.append(ProbeAttempt(
            identify(group), str(group.get("name") or f"group-{index + 1}"), ok,
            latency if type(latency) is int and latency >= 0 else 0,
            "" if ok else str(response.get("reason") or "probe_failed"),
        ))
        if ok:
            return ProbeResult(ordered, tuple(attempts), index)
    return ProbeResult(ordered, tuple(attempts), None)
