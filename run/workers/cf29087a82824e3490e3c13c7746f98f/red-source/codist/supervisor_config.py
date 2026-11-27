"""agents.json 可选 supervisor 段的纯域模型、默认值与严格校验。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

#: 与 worker_config._TYPE_MAP 的四个 worker_type 对齐（domain 不得 import io；接缝测试在 tests/test_supervisor_budget.py）。
WORKER_TYPES = ("requirements", "arch", "management", "code")
TASK_BUDGET_KEYS = ("default", *WORKER_TYPES)
FIELDS = frozenset({
    "task_budget_s", "max_duty_dispatches", "on_breaker", "stall_timeout_s", "tick_s", "heartbeat_s",
})
DEFAULT_TASK_BUDGET_S = 1800
DEFAULT_STALL_TIMEOUT_S = 300
DEFAULT_TICK_S = 2
DEFAULT_HEARTBEAT_S = 5
DEFAULT_ON_BREAKER = "pause"
BREAKER_ACTIONS = ("pause", "continue")


class SupervisorConfigError(ValueError):
    def __init__(self, code: str, path: str, message: str) -> None:
        self.code, self.path, self.message = code, path, message
        super().__init__(f"{code}: {path}: {message}")


@dataclass(frozen=True, slots=True)
class SupervisorConfig:
    task_budget_s: Mapping[str, int]
    max_duty_dispatches: int | None
    on_breaker: str
    stall_timeout_s: int
    tick_s: int
    heartbeat_s: int
    present: bool = False

    def budget_for(self, worker_type: str) -> int:
        if worker_type not in WORKER_TYPES:
            raise SupervisorConfigError(
                "E_FIELD_OUT_OF_RANGE", "/supervisor/worker_type", f"unknown worker_type {worker_type!r}",
            )
        return self.task_budget_s[worker_type]

    def view(self) -> dict[str, Any]:
        return {
            "task_budget_s": dict(self.task_budget_s),
            "max_duty_dispatches": self.max_duty_dispatches,
            "on_breaker": self.on_breaker,
            "stall_timeout_s": self.stall_timeout_s,
            "tick_s": self.tick_s,
            "heartbeat_s": self.heartbeat_s,
        }


def _positive(value: object, path: str, error: Any) -> int:
    if type(value) is not int:
        raise error("E_TYPE_MISMATCH", path, "expected an integer")
    if value < 1:
        raise error("E_FIELD_OUT_OF_RANGE", path, "expected a positive integer")
    return value


def _budget(value: object, path: str, error: Any) -> dict[str, int]:
    if type(value) is int:
        return {"default": _positive(value, path, error)}
    if not isinstance(value, dict):
        raise error("E_TYPE_MISMATCH", path, "expected a positive integer or an object")
    unknown = value.keys() - set(TASK_BUDGET_KEYS)
    if unknown:
        raise error("E_FIELD_OUT_OF_RANGE", path, f"unrecognized task_budget_s key: {', '.join(sorted(unknown))}")
    return {key: _positive(raw, f"{path}/{key}", error) for key, raw in value.items()}


def parse_layer(value: object, label: str = "supervisor", *, error: Any = SupervisorConfigError) -> dict[str, Any]:
    """解析单个 agents.json 层的 supervisor 段，只保留出现的字段。"""
    if not isinstance(value, dict):
        raise error("E_TYPE_MISMATCH", label, "expected a supervisor object")
    unknown = value.keys() - FIELDS
    if unknown:
        raise error("E_FIELD_OUT_OF_RANGE", label, f"unrecognized supervisor field: {', '.join(sorted(unknown))}")
    parsed: dict[str, Any] = {}
    if "task_budget_s" in value:
        parsed["task_budget_s"] = _budget(value["task_budget_s"], f"{label}/task_budget_s", error)
    if "max_duty_dispatches" in value:
        raw = value["max_duty_dispatches"]
        parsed["max_duty_dispatches"] = None if raw is None else _positive(
            raw, f"{label}/max_duty_dispatches", error,
        )
    if "on_breaker" in value:
        raw = value["on_breaker"]
        if raw not in BREAKER_ACTIONS:
            raise error("E_FIELD_OUT_OF_RANGE", f"{label}/on_breaker", "expected pause or continue")
        parsed["on_breaker"] = raw
    for key in ("stall_timeout_s", "tick_s", "heartbeat_s"):
        if key in value:
            parsed[key] = _positive(value[key], f"{label}/{key}", error)
    return parsed


def resolve_layers(base: dict[str, Any] | None = None, project: dict[str, Any] | None = None) -> SupervisorConfig:
    """合并全局与项目级 supervisor 段并套用默认值。"""
    present = base is not None or project is not None
    base, project = base or {}, project or {}
    budget = dict(base.get("task_budget_s") or {})
    budget.update(project.get("task_budget_s") or {})
    default = budget.pop("default", DEFAULT_TASK_BUDGET_S)
    effective = {"default": default} | {worker: budget.get(worker, default) for worker in WORKER_TYPES}

    def choose(key: str, default_value: Any) -> Any:
        if key in project:
            return project[key]
        if key in base:
            return base[key]
        return default_value

    return SupervisorConfig(
        MappingProxyType(effective),
        choose("max_duty_dispatches", None),
        choose("on_breaker", DEFAULT_ON_BREAKER),
        choose("stall_timeout_s", DEFAULT_STALL_TIMEOUT_S),
        choose("tick_s", DEFAULT_TICK_S),
        choose("heartbeat_s", DEFAULT_HEARTBEAT_S),
        present,
    )


def defaults() -> SupervisorConfig:
    return resolve_layers()
