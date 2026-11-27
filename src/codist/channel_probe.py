"""Worker channel plans and the shared reviewer/worker serial probe."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from .canonical import content_hash
from .clock import utc_now
from .worker_config import type_map

CHANNELS = frozenset({"dsh", "claude", "codex", "local"})
MIN_GROUPS, MAX_GROUPS = 1, 5
GROUP_FIELDS = ("vendor", "model", "effort", "channel")
Group = Mapping[str, Any]
Transport = Callable[[Group], object]

#: 真探针：组内最多 1 + PROBE_RETRIES 次；退避 3s、10s；单次 45s；整组墙钟 180s。
PROBE_RETRIES, PROBE_BACKOFF_S = 2, (3, 10)
PROBE_TIMEOUT_S, PROBE_WALL_S = 45, 180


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


# --------------------------------------------------------------------------- #
# 真探针：错误分类、组内重试与脱敏留证
# --------------------------------------------------------------------------- #

_STATUS = re.compile(r"\b([45]\d{2})\b")
_CODE_POINTS = {"auth": ("unauthorized", "forbidden", "authentication", "api key", "invalid key", "permission denied"),
                "command": ("not found", "no such file", "is not recognized", "command not found"),
                "model": ("model not found", "no such model", "unsupported model", "invalid model", "model does not exist"),
                "sandbox": ("executionpolicy", "unauthorizedaccess", "sandbox", "permission denied"),
                "timeout": ("timed out", "timeout", "etimedout"),
                "connection": ("eof", "connection reset", "connection refused", "connection closed", "reset by peer",
                               "getaddrinfo", "name resolution", "dns", "socket hang up", "econnreset", "econnrefused")}
_TRANSIENT_HINTS = ("eof", "connection reset", "connection refused", "connection closed", "reset by peer", "timed out",
                    "timeout", "getaddrinfo", "name resolution", "dns", "429", "rate limit", "too many requests",
                    "overloaded", "temporarily unavailable", "service unavailable", "econnreset", "econnrefused",
                    "etimedout", "socket hang up")
_TERMINAL_HINTS = ("not found", "no such file", "is not recognized", "unauthorized", "forbidden", "authentication",
                   "invalid api key", "permission denied", "executionpolicy", "unauthorizedaccess", "sandbox")
_SECRET = re.compile(r"(?i)\b(sk-[\w-]{8,}|bearer\s+[\w.~+/=-]{8,}|api[_-]?key[=: ]+[\w.~+/=-]{8,}|[0-9a-f]{32,})\b")


def _codes(text: str) -> set[int]:
    return {int(code) for code in _STATUS.findall(text)}


def _hits(text: str, hints: tuple[str, ...]) -> bool:
    return any(hint in text for hint in hints)


def classify_probe_error(exit_code: int | None, stderr: str) -> str:
    """分 ``transient`` / ``terminal``：终态不重试，判不出来按 transient。"""
    text = (stderr or "").lower()
    codes = _codes(text)
    if codes & {401, 403} or _hits(text, _CODE_POINTS["auth"]):
        return "terminal"
    if any(400 <= code < 500 and code != 429 for code in codes):
        return "terminal"
    if any(code == 429 or 500 <= code < 600 for code in codes) or _hits(text, _TRANSIENT_HINTS):
        return "transient"
    if _hits(text, _TERMINAL_HINTS):
        return "terminal"
    return "transient"


def _reason_kind(exit_code: int | None, text: str) -> str:
    low = (text or "").lower()
    codes = _codes(low)
    if codes & {401, 403} or _hits(low, _CODE_POINTS["auth"]):
        return "auth"
    if codes & {400, 404, 422} or _hits(low, _CODE_POINTS["model"]):
        return "model"
    for kind in ("command", "sandbox", "timeout", "connection"):
        if _hits(low, _CODE_POINTS[kind]):
            return kind
    return "server" if any(code == 429 or 500 <= code < 600 for code in codes) else ("connection" if codes else "unknown")


def _elapsed_ms(clock: Callable[[], float], started: float) -> int:
    return max(0, int(round((clock() - started) * 1000)))


def probe_with_retries(
    attempt: Callable[[], object], *, sleep: Callable[[float], object] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """Probe one group at most 1 + PROBE_RETRIES times; ``attempt`` returns ``{ok, exit_code, stderr}``."""
    started, tries, exit_code, text, kind = clock(), 0, None, "", "unknown"
    while tries <= PROBE_RETRIES:
        if tries:
            pause = PROBE_BACKOFF_S[min(tries - 1, len(PROBE_BACKOFF_S) - 1)]
            if clock() - started + pause > PROBE_WALL_S:
                break
            sleep(pause)
        tries += 1
        try:
            response = attempt()
        except Exception as exc:  # noqa: BLE001 - 任何异常都只是这次探测没成功
            response = {"ok": False, "stderr": f"{type(exc).__name__}: {exc}"}
        if isinstance(response, Mapping) and response.get("ok") is True:
            return {"ok": True, "reason": "", "latency_ms": _elapsed_ms(clock, started), "attempts": tries, "class": ""}
        exit_code = response.get("exit_code") if isinstance(response, Mapping) else None
        raw = response.get("stderr") if isinstance(response, Mapping) else ""
        text = raw if isinstance(raw, str) else ""
        kind = classify_probe_error(exit_code, text)
        if kind == "terminal":
            return {"ok": False, "reason": f"terminal:{_reason_kind(exit_code, text)}",
                    "latency_ms": _elapsed_ms(clock, started), "attempts": tries, "class": "terminal"}
        if clock() - started >= PROBE_WALL_S:
            break
    return {"ok": False, "reason": f"transient_exhausted:{_reason_kind(exit_code, text)}",
            "latency_ms": _elapsed_ms(clock, started), "attempts": tries, "class": "transient"}


def redact_excerpt(text: str, *, limit: int = 200) -> str:
    """脱敏后的探测摘要：去掉家目录、token/密钥与长十六进制串。"""
    home = str(Path.home())
    cleaned = (text or "").replace(home, "~").replace(home.replace("\\", "/"), "~")
    return " ".join(_SECRET.sub("[redacted]", cleaned).split())[:limit]


def record_probe(
    path: Path, *, channel: str, model: str, group_id: str, attempt: int, verdict: str,
    exit_code: int | None, latency_ms: int, excerpt: str,
) -> None:
    """Append one sanitized probe attempt; logging never changes the verdict."""
    row = {"at": utc_now().isoformat(timespec="seconds"), "channel": channel, "model": model,
           "group_id": group_id, "attempt": attempt, "latency_ms": latency_ms, "verdict": verdict,
           "class": "" if verdict == "ok" else classify_probe_error(exit_code, excerpt),
           "excerpt": redact_excerpt(excerpt)}
    with suppress(OSError):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
