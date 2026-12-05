"""单任务软预算 task_budget_s 督导介入（kill/extend）、失联安全垫与值班熔断纯域状态机。"""
from __future__ import annotations
import json, os, re, secrets, stat, time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager, suppress
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo
from .canonical import canonical_bytes
from .codes import OTHER_CODES
from .supervisor_config import BREAKER_ACTIONS, WORKER_TYPES, SupervisorConfig
from .worker_budget import budget_exceeded
SCHEMA, WAKE_SCHEMA, BRIEF_SCHEMA = "codist/supervisor-budget@1", "codist/supervisor-wake@1", "codist/supervisor-breaker-brief@1"
BUDGET_PATH, WAKE_PATH, BRIEF_PATH = Path("run/supervisor/budget.json"), Path("run/supervisor/wake_packet.json"), Path("run/supervisor/breaker_brief.md")
INTERVENE_ACTIONS, ACTIVE_RUN_STATES = ("kill", "extend"), ("running", "wake_pending", "awaiting_intervention")
RUN_STATES, DUTY_STATES = ("running", "wake_pending", "awaiting_intervention", "killed", "reclaimed_unreachable", "completed"), ("running", "draining_to_pause", "paused")
DEFAULT_GRACE_S, DEFAULT_STREAM_TAIL_BYTES, MAX_STREAM_TAIL_BYTES, MAX_BUDGET_SECONDS = 120, 4096, 65536, 365 * 24 * 3600
ACTION_ERROR, RANGE_ERROR, BUDGET_TZ, _SAFE_TOKEN = "E_SUPERVISOR_BUDGET_ACTION", "E_FIELD_OUT_OF_RANGE", ZoneInfo("Asia/Shanghai"), re.compile(r"^[A-Za-z0-9._:/-]+$")
Category, RunStatus, DutyStatus = Literal["business_reject", "input_error", "conflict", "system_error"], Literal["running", "wake_pending", "awaiting_intervention", "killed", "reclaimed_unreachable", "completed"], Literal["running", "draining_to_pause", "paused"]
_Pinned, _BUDGET_LOGICAL, _WAKE_LOGICAL, _BRIEF_LOGICAL, _LOCK_LOGICAL = tuple[Path, int | None], "/run/supervisor/budget.json", "/run/supervisor/wake_packet.json", "/run/supervisor/breaker_brief.md", "/run/supervisor/budget.lock"
class BudgetError(ValueError):
    def __init__(self, code: str, path: str, detail: str, kind: Category = "input_error") -> None:
        self.code, self.path, self.detail, self.kind, self.fix = code, path, detail, kind, OTHER_CODES[code]["fix"] if code in OTHER_CODES else ""; super().__init__(f"{code}: {path}: {detail}")
if os.name == "nt":
    import ctypes, msvcrt
    from ctypes import wintypes
    _k32, _DW, _HD, _LP, _BL = ctypes.WinDLL("kernel32", use_last_error=True), wintypes.DWORD, wintypes.HANDLE, wintypes.LPVOID, wintypes.BOOL
    for _fn, _at, _rt in (("CreateFileW", (wintypes.LPCWSTR, _DW, _DW, _LP, _DW, _DW, _HD), _HD), ("GetFileInformationByHandle", (_HD, _LP), _BL), ("SetFileInformationByHandle", (_HD, ctypes.c_int, _LP, _DW), _BL), ("CloseHandle", (_HD,), _BL)):
        getattr(_k32, _fn).argtypes, getattr(_k32, _fn).restype = _at, _rt
    _INV, _FL_DIR, _FL_NRP = _HD(-1).value, 0x02000000, 0x00200000
    class _RenameInfo(ctypes.Structure): _fields_ = [("Flags", _DW), ("RootDirectory", _HD), ("FileNameLength", _DW), ("FileName", wintypes.WCHAR * 1)]
    def _win_open(path: Path, access: int, share: int, disp: int, flags: int, *, want_dir: bool, single_link: bool, logical: str) -> int:
        if (h := _k32.CreateFileW(str(path), access, share, None, disp, flags | _FL_NRP, None)) == _INV: raise ctypes.WinError(ctypes.get_last_error())
        if not _k32.GetFileInformationByHandle(h, buf := ctypes.create_string_buffer(52)): err = ctypes.get_last_error(); _k32.CloseHandle(h); raise ctypes.WinError(err)
        attrs, nlinks = int.from_bytes(buf[:4], "little"), int.from_bytes(buf[40:44], "little")
        if (attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT) or (bool(attrs & stat.FILE_ATTRIBUTE_DIRECTORY) != want_dir) or (single_link and not want_dir and nlinks > 1): _k32.CloseHandle(h); raise BudgetError(ACTION_ERROR, logical, "symlink, non-regular or hard-linked path rejected")
        return h
    def _win_mark_delete(h: int) -> None:
        if _k32.SetFileInformationByHandle(h, 21, ctypes.byref(_DW(0x03)), 4) or _k32.SetFileInformationByHandle(h, 4, ctypes.byref(_DW(1)), 4): return
        err = ctypes.get_last_error()
        if not (_k32.GetFileInformationByHandle(h, buf := ctypes.create_string_buffer(52)) and int.from_bytes(buf[40:44], "little") == 0): raise ctypes.WinError(err)
    @contextmanager
    def _pin_dir(root: Path, *, create: bool) -> Iterator[_Pinned | None]:
        with ExitStack() as stack:
            cur = Path(root)
            for idx, part in enumerate((None, "run", "supervisor")):
                if part is not None:
                    cur = cur / part
                    if create:
                        with suppress(FileExistsError): cur.mkdir()
                try: h = _win_open(cur, 0x80000000, 0x03, 3, _FL_DIR, want_dir=True, single_link=False, logical="/run/supervisor")
                except FileNotFoundError:
                    if not create and idx > 0: yield None; return
                    raise BudgetError(ACTION_ERROR, "/run/supervisor", "directory not found")
                stack.callback(_k32.CloseHandle, h)
            yield cur, None
    def _open_fd(pinned: _Pinned, name: str, mode: str, logical: str) -> int:
        a, sh, d, of, sl = {"read": (0x80000000, 0x07, 3, os.O_RDONLY | os.O_BINARY, False), "lock": (0xC0000000, 0x03, 4, os.O_RDWR | os.O_BINARY, True), "excl": (0x40000000, 0x03, 1, os.O_WRONLY | os.O_BINARY, True)}[mode]
        h = _win_open(pinned[0] / name, a, sh, d, 0, want_dir=False, single_link=sl, logical=logical)
        try: return msvcrt.open_osfhandle(h, of)
        except OSError: _k32.CloseHandle(h); raise
    def _replace_pinned(pinned: _Pinned, src: str, dst: str, logical: str) -> None:
        with suppress(FileNotFoundError): _k32.CloseHandle(_win_open(pinned[0] / dst, 0x80000000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical))
        nb, off = str((pinned[0] / dst).absolute()).encode("utf-16-le"), _RenameInfo.FileName.offset; buf = ctypes.create_string_buffer(max(ctypes.sizeof(_RenameInfo), off + len(nb) + 2)); ri = _RenameInfo.from_buffer(buf); ri.Flags, ri.FileNameLength = 0x03, len(nb); ctypes.memmove(ctypes.addressof(ri) + off, nb, len(nb))
        sh = _win_open(pinned[0] / src, 0x00010000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical)
        try:
            if not _k32.SetFileInformationByHandle(sh, 22, buf, len(buf)): raise ctypes.WinError(ctypes.get_last_error())
        finally: _k32.CloseHandle(sh)
    def _unlink_pinned(pinned: _Pinned, name: str, logical: str) -> None:
        try: h = _win_open(pinned[0] / name, 0x00010000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical)
        except FileNotFoundError: return
        try: _win_mark_delete(h)
        finally: _k32.CloseHandle(h)
    def _unlink_if_matches(pinned: _Pinned, name: str, logical: str, predicate: Callable[[bytes], bool]) -> None:
        try: h = _win_open(pinned[0] / name, 0x80010000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical)
        except FileNotFoundError: return
        try: fd = msvcrt.open_osfhandle(h, os.O_RDONLY | os.O_BINARY)
        except OSError: _k32.CloseHandle(h); raise
        with os.fdopen(fd, "rb") as handle:
            if predicate(handle.read()): _win_mark_delete(h)
else:
    @contextmanager
    def _pin_dir(root: Path, *, create: bool) -> Iterator[_Pinned | None]:
        o_dir = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with ExitStack() as stack:
            try: dfd = os.open(root, o_dir)
            except OSError as exc: raise BudgetError(ACTION_ERROR, "/root", f"invalid root: {exc}") from exc
            stack.callback(os.close, dfd); cur = Path(root)
            for part in ("run", "supervisor"):
                cur = cur / part
                if create:
                    with suppress(FileExistsError): os.mkdir(part, 0o700, dir_fd=dfd)
                try: dfd = os.open(part, o_dir, dir_fd=dfd)
                except FileNotFoundError:
                    if not create: yield None; return
                    raise BudgetError(ACTION_ERROR, "/run/supervisor", "directory not found")
                except OSError as exc: raise BudgetError(ACTION_ERROR, "/run/supervisor", f"symlink or invalid dir: {exc}") from exc
                stack.callback(os.close, dfd)
            yield cur, dfd
    def _open_fd(pinned: _Pinned, name: str, mode: str, logical: str) -> int:
        fd = os.open(name, {"read": os.O_RDONLY, "lock": os.O_RDWR | os.O_CREAT, "excl": os.O_WRONLY | os.O_CREAT | os.O_EXCL}[mode] | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=pinned[1]); st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or (mode != "read" and st.st_nlink > 1): os.close(fd); raise BudgetError(ACTION_ERROR, logical, "expected single-link regular file")
        return fd
    def _replace_pinned(pinned: _Pinned, src: str, dst: str, logical: str) -> None:
        with suppress(FileNotFoundError):
            if stat.S_ISLNK((st := os.stat(dst, dir_fd=pinned[1], follow_symlinks=False)).st_mode) or not stat.S_ISREG(st.st_mode) or st.st_nlink > 1: raise BudgetError(ACTION_ERROR, logical, "expected single-link regular file")
        os.replace(src, dst, src_dir_fd=pinned[1], dst_dir_fd=pinned[1])
    def _unlink_pinned(pinned: _Pinned, name: str, logical: str) -> None:
        with suppress(FileNotFoundError):
            if stat.S_ISLNK((st := os.stat(name, dir_fd=pinned[1], follow_symlinks=False)).st_mode) or not stat.S_ISREG(st.st_mode): raise BudgetError(ACTION_ERROR, logical, "refusing to unlink non-regular file")
            os.unlink(name, dir_fd=pinned[1])
    def _unlink_if_matches(pinned: _Pinned, name: str, logical: str, predicate: Callable[[bytes], bool]) -> None:
        try: fd = _open_fd(pinned, name, "read", logical)
        except FileNotFoundError: return
        with os.fdopen(fd, "rb") as handle:
            st1, dfd = os.fstat(handle.fileno()), pinned[1]
            if not predicate(handle.read()): return
            tmp = f".{name}.{os.getpid()}.{secrets.token_hex(4)}.del"
            try: os.rename(name, tmp, src_dir_fd=dfd, dst_dir_fd=dfd)
            except FileNotFoundError: return
            st2 = os.stat(tmp, dir_fd=dfd, follow_symlinks=False)
            if (st1.st_dev, st1.st_ino) == (st2.st_dev, st2.st_ino): os.unlink(tmp, dir_fd=dfd)
            else:
                with suppress(FileExistsError): os.link(tmp, name, src_dir_fd=dfd, dst_dir_fd=dfd)
                os.unlink(tmp, dir_fd=dfd)
@dataclass(frozen=True, slots=True)
class InterveneCommand: action: Literal["kill", "extend"]; extra_seconds: int | None = None
@dataclass(frozen=True, slots=True)
class RunBudgetState:
    dispatch_id: str; run_id: str; target: str; worker_type: str; started_at: str; base_budget_s: int; timeout_s: int; grace_s: int = DEFAULT_GRACE_S; extra_seconds: int = 0; status: RunStatus = "running"; wake_id: str | None = None; wake_requested_at: str | None = None; pending_action: Literal["kill"] | None = None; last_intervene_at: str | None = None; last_action: Literal["kill", "extend"] | None = None; last_extra_seconds: int | None = None; last_idempotency_key: str | None = None; extensions: int = 0; last_wake_id: str | None = None; pending_clear_wake_id: str | None = None
    effective_budget_s = property(lambda self: self.base_budget_s + self.extra_seconds)
    is_active = property(lambda self: self.status in ACTIVE_RUN_STATES)
    def document(self) -> dict[str, Any]: return asdict(self) | {"effective_budget_s": self.effective_budget_s}
@dataclass(frozen=True, slots=True)
class SoftBudgetDecision: action: Literal["continue", "wake", "wake_pending", "awaiting", "kill_pending", "killed", "reclaim_unreachable", "terminal"]; reclaim: bool; reason: str; state: RunBudgetState; wake_packet: dict[str, Any] | None = None
@dataclass(frozen=True, slots=True)
class InterveneResult: action: Literal["kill", "extend"]; reclaim: bool; state: RunBudgetState; effective_budget_s: int; extra_seconds: int | None = None; replayed: bool = False
@dataclass(frozen=True, slots=True)
class DutyBreakerState:
    dispatches: int = 0; max_duty_dispatches: int | None = None; on_breaker: Literal["pause", "continue"] = "pause"; status: DutyStatus = "running"; breaker_trips: int = 0; last_trip_at: str | None = None; last_brief: dict[str, Any] | None = None; last_dispatch_id: str | None = None
    def document(self) -> dict[str, Any]: return asdict(self)
@dataclass(frozen=True, slots=True)
class BreakerDecision: action: Literal["continue", "drain_and_pause", "pause", "reset_and_continue"]; allow_next_dispatch: bool; tripped: bool; state: DutyBreakerState; brief: dict[str, Any] | None = None
@dataclass(frozen=True, slots=True)
class BudgetSnapshot:
    epoch: int = 0; updated_at: str | None = None; active: RunBudgetState | None = None; duty: DutyBreakerState = DutyBreakerState()
    def document(self) -> dict[str, Any]: return {"schema": SCHEMA, "epoch": self.epoch, "updated_at": self.updated_at, "active": self.active.document() if self.active is not None else None, "duty": self.duty.document()}
def _unique_keys(pairs: list[tuple[str, object]]) -> dict[str, Any]:
    if len(result := dict(pairs)) != len(pairs): raise ValueError("duplicate JSON member")
    return result
def _check_now(value: object, path: str = "/clock") -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None: raise BudgetError(RANGE_ERROR, path, "clock must return a timezone-aware datetime")
    return value
def _check_iso(value: object, path: str, *, code: str = RANGE_ERROR) -> str:
    if not isinstance(value, str) or not value.strip(): raise BudgetError(code, path, "expected an offset-aware ISO-8601 timestamp")
    try: parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError as exc: raise BudgetError(code, path, "expected an offset-aware ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None: raise BudgetError(code, path, "timestamp must include timezone information")
    return value
def _check_int(value: object, path: str, *, minimum: int, maximum: int | None = None, code: str = RANGE_ERROR) -> int:
    if type(value) is not int or value < minimum or (maximum is not None and value > maximum): raise BudgetError(code, path, f"expected integer >= {minimum}")
    return value
def _check_token(value: object, path: str, *, code: str = RANGE_ERROR) -> str:
    if not isinstance(value, str) or not value.strip() or ".." in value or not _SAFE_TOKEN.fullmatch(value): raise BudgetError(code, path, "expected a safe non-empty identifier")
    return value
def _check_rel_posix(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\\" in value or ":" in value or value.startswith("/") or not (parts := [p for p in value.split("/") if p]) or any(p in (".", "..") for p in parts): raise BudgetError(RANGE_ERROR, path, "expected a safe relative POSIX path")
    return "/".join(parts)
def parse_positive_int_arg(raw: object, path: str) -> int:
    if type(raw) is int: return _check_int(raw, path, minimum=1, maximum=MAX_BUDGET_SECONDS)
    if isinstance(raw, str) and raw.isascii() and raw.isdigit():
        try: return _check_int(int(raw), path, minimum=1, maximum=MAX_BUDGET_SECONDS)
        except ValueError as exc: raise BudgetError(RANGE_ERROR, path, "expected a positive integer") from exc
    raise BudgetError(RANGE_ERROR, path, "expected a positive integer")
def validate_intervene_args(action: object, extra_seconds: object = None) -> InterveneCommand:
    if not isinstance(action, str) or action not in INTERVENE_ACTIONS: raise BudgetError(RANGE_ERROR, "/action", "expected --action kill or --action extend")
    if action == "kill":
        if extra_seconds is not None: raise BudgetError(RANGE_ERROR, "/extra-seconds", "--extra-seconds is only allowed with --action extend")
        return InterveneCommand("kill", None)
    if extra_seconds is None: raise BudgetError(RANGE_ERROR, "/extra-seconds", "--action extend requires a positive integer --extra-seconds")
    return InterveneCommand("extend", parse_positive_int_arg(extra_seconds, "/extra-seconds"))
def read_stream_tail(raw: bytes, *, max_bytes: int = DEFAULT_STREAM_TAIL_BYTES) -> tuple[str, bool]:
    if not isinstance(raw, (bytes, bytearray)): raise BudgetError(RANGE_ERROR, "/stream", "stream content must be bytes")
    if type(max_bytes) is not int or not (1 <= max_bytes <= MAX_STREAM_TAIL_BYTES): raise BudgetError(RANGE_ERROR, "/tail_bytes", f"expected integer in 1..{MAX_STREAM_TAIL_BYTES}")
    if len(data := bytes(raw)) <= max_bytes: return data.decode("utf-8", errors="replace"), False
    sliced, drop = data[-max_bytes:], 0
    while drop < min(3, len(sliced)) and (sliced[drop] & 0xC0) == 0x80: drop += 1
    return sliced[drop:].decode("utf-8", errors="replace"), True
def build_intervention_wake_packet(state: RunBudgetState, *, at: datetime, status_snapshot: Mapping[str, Any] | None = None, stream_bytes: bytes = b"", evidence_paths: Sequence[str] | None = None, tail_bytes: int = DEFAULT_STREAM_TAIL_BYTES) -> dict[str, Any]:
    moment, (tail_text, truncated) = _check_now(at), read_stream_tail(stream_bytes, max_bytes=tail_bytes); return {"schema": WAKE_SCHEMA, "stage": "dispatch", "trigger": "soft_budget", "at": moment.astimezone(BUDGET_TZ).isoformat(), "target": state.target, "dispatch_id": state.dispatch_id, "run_id": state.run_id, "wake_id": state.wake_id, "worker_type": state.worker_type, "reason": "task_budget_s exceeded; worker kept alive awaiting supervisor intervene (kill|extend)", "actions": ["kill", "extend"], "evidence": [_check_rel_posix(item, "/evidence") for item in (evidence_paths or (f"run/{state.run_id}/status.json", f"run/{state.run_id}/stream.log"))], "budget": {"base_budget_s": state.base_budget_s, "effective_budget_s": state.effective_budget_s, "extra_seconds": state.extra_seconds, "grace_s": state.grace_s, "started_at": state.started_at, "timeout_s": state.timeout_s}, "status": dict(status_snapshot) if status_snapshot is not None else None, "stream_tail": tail_text, "stream_tail_truncated": truncated}
def build_breaker_brief(*, mode: Literal["pause", "continue"], dispatches: int, max_duty_dispatches: int, breaker_trips: int, at: datetime, in_flight_draining: bool, reset_to: int | None = None, settled_at: str | None = None, summary: Mapping[str, Any] | None = None) -> dict[str, Any]: return ({"schema": BRIEF_SCHEMA, "mode": mode, "dispatches": dispatches, "max_duty_dispatches": max_duty_dispatches, "breaker_trips": breaker_trips, "at": _check_now(at).astimezone(BUDGET_TZ).isoformat(), "in_flight_draining": in_flight_draining, "next_action": "await_operator_resume" if mode == "pause" else "continue_duty"} | ({"reset_to": reset_to} if reset_to is not None else {}) | ({"settled_at": settled_at} if settled_at is not None else {}) | ({"summary": dict(summary)} if summary else {}))
def render_breaker_brief(brief: Mapping[str, Any]) -> str: return "\n".join([f"# 值班熔断简报（{brief.get('at', '')}）", "", f"- 运行状态：{'熔断暂停（等待人工放行）' if brief.get('mode', 'pause') == 'pause' else '熔断留痕并重置计数续跑'}", f"- 本轮派发：{brief.get('dispatches')} / {brief.get('max_duty_dispatches')}（累计触发 #{brief.get('breaker_trips')}）", f"- 在途收尾：{'收尾中' if brief.get('in_flight_draining') else '已收尾'}", f"- 下一步：{brief.get('next_action')}"] + ([f"- 计数重置：{brief['reset_to']}"] if "reset_to" in brief else [])) + "\n"
def _parse_run_state(raw: object) -> RunBudgetState | None:
    if raw is None: return None
    if not isinstance(raw, dict) or set(raw) != {"dispatch_id", "run_id", "target", "worker_type", "started_at", "base_budget_s", "timeout_s", "grace_s", "extra_seconds", "status", "wake_id", "wake_requested_at", "pending_action", "last_intervene_at", "last_action", "last_extra_seconds", "last_idempotency_key", "extensions", "last_wake_id", "pending_clear_wake_id", "effective_budget_s"}: raise BudgetError(ACTION_ERROR, "/active", "invalid active budget fields")
    wt, st, la, pa = raw["worker_type"], raw["status"], raw["last_action"], raw["pending_action"]
    if wt not in WORKER_TYPES or st not in RUN_STATES or (la is not None and la not in INTERVENE_ACTIONS) or (pa not in (None, "kill")): raise BudgetError(ACTION_ERROR, "/active", "invalid active enum value")
    base, extra = _check_int(raw["base_budget_s"], "/active/base_budget_s", minimum=1, maximum=MAX_BUDGET_SECONDS, code=ACTION_ERROR), _check_int(raw["extra_seconds"], "/active/extra_seconds", minimum=0, maximum=MAX_BUDGET_SECONDS, code=ACTION_ERROR)
    if _check_int(raw["effective_budget_s"], "/active/effective_budget_s", minimum=1, maximum=MAX_BUDGET_SECONDS, code=ACTION_ERROR) != base + extra: raise BudgetError(ACTION_ERROR, "/active/effective_budget_s", "effective_budget_s mismatch")
    wid, wat = (None if raw["wake_id"] is None else _check_token(raw["wake_id"], "/active/wake_id", code=ACTION_ERROR)), (None if raw["wake_requested_at"] is None else _check_iso(raw["wake_requested_at"], "/active/wake_requested_at", code=ACTION_ERROR))
    if st == "awaiting_intervention" and (wat is None or wid is None): raise BudgetError(ACTION_ERROR, "/active/wake_requested_at", "awaiting_intervention requires wake_id and wake_requested_at")
    return RunBudgetState(_check_token(raw["dispatch_id"], "/active/dispatch_id", code=ACTION_ERROR), _check_token(raw["run_id"], "/active/run_id", code=ACTION_ERROR), _check_token(raw["target"], "/active/target", code=ACTION_ERROR), wt, _check_iso(raw["started_at"], "/active/started_at", code=ACTION_ERROR), base, _check_int(raw["timeout_s"], "/active/timeout_s", minimum=1, maximum=MAX_BUDGET_SECONDS, code=ACTION_ERROR), _check_int(raw["grace_s"], "/active/grace_s", minimum=1, maximum=MAX_BUDGET_SECONDS, code=ACTION_ERROR), extra, st, wid, wat, pa, None if raw["last_intervene_at"] is None else _check_iso(raw["last_intervene_at"], "/active/last_intervene_at", code=ACTION_ERROR), la, None if raw["last_extra_seconds"] is None else _check_int(raw["last_extra_seconds"], "/active/last_extra_seconds", minimum=1, maximum=MAX_BUDGET_SECONDS, code=ACTION_ERROR), None if raw["last_idempotency_key"] is None else _check_token(raw["last_idempotency_key"], "/active/last_idempotency_key", code=ACTION_ERROR), _check_int(raw["extensions"], "/active/extensions", minimum=0, code=ACTION_ERROR), None if raw["last_wake_id"] is None else _check_token(raw["last_wake_id"], "/active/last_wake_id", code=ACTION_ERROR), None if raw["pending_clear_wake_id"] is None else _check_token(raw["pending_clear_wake_id"], "/active/pending_clear_wake_id", code=ACTION_ERROR))
def _parse_duty_state(raw: object) -> DutyBreakerState:
    if not isinstance(raw, dict) or set(raw) != {"dispatches", "max_duty_dispatches", "on_breaker", "status", "breaker_trips", "last_trip_at", "last_brief", "last_dispatch_id"} or raw["on_breaker"] not in BREAKER_ACTIONS or raw["status"] not in DUTY_STATES or (raw["last_brief"] is not None and not isinstance(raw["last_brief"], dict)): raise BudgetError(ACTION_ERROR, "/duty", "invalid duty state")
    return DutyBreakerState(_check_int(raw["dispatches"], "/duty/dispatches", minimum=0, code=ACTION_ERROR), None if raw["max_duty_dispatches"] is None else _check_int(raw["max_duty_dispatches"], "/duty/max_duty_dispatches", minimum=1, code=ACTION_ERROR), raw["on_breaker"], raw["status"], _check_int(raw["breaker_trips"], "/duty/breaker_trips", minimum=0, code=ACTION_ERROR), None if raw["last_trip_at"] is None else _check_iso(raw["last_trip_at"], "/duty/last_trip_at", code=ACTION_ERROR), dict(raw["last_brief"]) if raw["last_brief"] is not None else None, None if raw["last_dispatch_id"] is None else _check_token(raw["last_dispatch_id"], "/duty/last_dispatch_id", code=ACTION_ERROR))
def _read_pinned(pinned: _Pinned, name: str, logical: str) -> bytes | None:
    try: fd = _open_fd(pinned, name, "read", logical)
    except FileNotFoundError: return None
    except OSError as exc: raise BudgetError(ACTION_ERROR, logical, str(exc), "system_error") from exc
    with os.fdopen(fd, "rb") as handle: return handle.read()
def _write_pinned(pinned: _Pinned, name: str, payload: Mapping[str, Any] | bytes, logical: str) -> None:
    raw, tmp = (payload if isinstance(payload, bytes) else canonical_bytes(dict(payload)) + b"\n"), f".{name}.{os.getpid()}.{secrets.token_hex(4)}.tmp"; fd = _open_fd(pinned, tmp, "excl", logical)
    try:
        with os.fdopen(fd, "wb") as handle: handle.write(raw); handle.flush(); os.fsync(handle.fileno())
        _replace_pinned(pinned, tmp, name, logical)
    except BaseException:
        with suppress(OSError, BudgetError): _unlink_pinned(pinned, tmp, logical)
        raise
def _wake_matches(packet: object, dispatch_id: str, wake_id: str) -> bool: return isinstance(packet, dict) and packet.get("schema") == WAKE_SCHEMA and packet.get("trigger") == "soft_budget" and packet.get("dispatch_id") == dispatch_id and packet.get("wake_id") == wake_id
def _read_wake_pinned(pinned: _Pinned) -> dict[str, Any] | None:
    if (raw := _read_pinned(pinned, "wake_packet.json", _WAKE_LOGICAL)) is None: return None
    try: data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
    except (UnicodeError, ValueError, RecursionError) as exc: raise BudgetError(ACTION_ERROR, _WAKE_LOGICAL, f"existing wake_packet.json invalid: {exc}", "conflict") from exc
    if not isinstance(data, dict): raise BudgetError(ACTION_ERROR, _WAKE_LOGICAL, "existing wake_packet.json invalid", "conflict")
    return data
def _publish_wake_pinned(pinned: _Pinned, state: RunBudgetState, packet: Mapping[str, Any]) -> dict[str, Any]:
    assert state.wake_id is not None
    if (existing := _read_wake_pinned(pinned)) is not None:
        if not _wake_matches(existing, state.dispatch_id, state.wake_id): raise BudgetError(ACTION_ERROR, _WAKE_LOGICAL, "unrelated wake_packet.json already exists", "conflict")
        if any(existing.get(k) != packet.get(k) for k in ("run_id", "target", "worker_type", "actions")): raise BudgetError(ACTION_ERROR, _WAKE_LOGICAL, "conflicting wake_packet.json for same wake_id", "conflict")
        return existing
    _write_pinned(pinned, "wake_packet.json", packet, _WAKE_LOGICAL); return dict(packet)
def _clear_matching_wake(pinned: _Pinned, dispatch_id: str, wake_id: str | None) -> None:
    if wake_id is None: return
    def matches(raw: bytes) -> bool:
        try: return _wake_matches(json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys), dispatch_id, wake_id)
        except (UnicodeError, ValueError, RecursionError): return False
    _unlink_if_matches(pinned, "wake_packet.json", _WAKE_LOGICAL, matches)
def _check_timedelta_safe(started_at: str, seconds: int, path: str) -> None:
    try: datetime.fromisoformat(started_at[:-1] + "+00:00" if started_at.endswith("Z") else started_at) + timedelta(seconds=seconds)
    except OverflowError as exc: raise BudgetError(RANGE_ERROR, path, "budget overflows datetime") from exc
def _advance_duty(duty: DutyBreakerState, *, in_flight: bool, moment: datetime, summary: Mapping[str, Any] | None, dispatch_id: str | None = None) -> tuple[DutyBreakerState, BreakerDecision]:
    if duty.status != "running": raise BudgetError(ACTION_ERROR, "/duty", f"duty breaker is {duty.status}; new dispatch rejected", "business_reject")
    count, limit, ldid = duty.dispatches + 1, duty.max_duty_dispatches, (dispatch_id or duty.last_dispatch_id)
    if limit is None or count < limit: updated = replace(duty, dispatches=count, status="running", last_dispatch_id=ldid); return updated, BreakerDecision("continue", True, False, updated, None)
    trips, stamp = duty.breaker_trips + 1, moment.astimezone(BUDGET_TZ).isoformat()
    if duty.on_breaker == "pause":
        brief = build_breaker_brief(mode="pause", dispatches=count, max_duty_dispatches=limit, breaker_trips=trips, at=moment, in_flight_draining=in_flight, summary=summary); updated = replace(duty, dispatches=count, status="draining_to_pause" if in_flight else "paused", breaker_trips=trips, last_trip_at=stamp, last_brief=brief, last_dispatch_id=ldid)
        return updated, BreakerDecision("drain_and_pause" if in_flight else "pause", False, True, updated, brief)
    brief = build_breaker_brief(mode="continue", dispatches=count, max_duty_dispatches=limit, breaker_trips=trips, at=moment, in_flight_draining=False, reset_to=0, summary=summary); updated = replace(duty, dispatches=0, status="running", breaker_trips=trips, last_trip_at=stamp, last_brief=brief, last_dispatch_id=ldid)
    return updated, BreakerDecision("reset_and_continue", True, True, updated, brief)
class SupervisorBudget:
    """单任务软预算水位判定、kill/extend 介入状态转移、失联安全垫与值班熔断器。"""
    def __init__(self, root: Path, config: SupervisorConfig, *, now_fn: Callable[[], datetime]) -> None:
        self.root, self.config, self.now_fn = Path(root), config, now_fn; self.path, self.wake_path = self.root / BUDGET_PATH, self.root / WAKE_PATH
    @contextmanager
    def _locked(self) -> Iterator[_Pinned]:
        with _pin_dir(self.root, create=True) as pinned:
            assert pinned is not None
            try: fd = _open_fd(pinned, "budget.lock", "lock", _LOCK_LOGICAL)
            except OSError as exc: raise BudgetError(ACTION_ERROR, _LOCK_LOGICAL, str(exc), "system_error") from exc
            with os.fdopen(fd, "r+b") as handle:
                locked, deadline = False, time.monotonic() + 2.0
                while not locked:
                    try:
                        if os.name == "nt": import msvcrt; handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                        else: import fcntl; fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        locked = True
                    except OSError as exc:
                        if time.monotonic() >= deadline: raise BudgetError(ACTION_ERROR, _LOCK_LOGICAL, "budget lock unavailable", "conflict") from exc
                        time.sleep(0.01)
                try: yield pinned
                finally:
                    with suppress(OSError):
                        if locked and os.name == "nt": import msvcrt; handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                        elif locked: import fcntl; fcntl.flock(handle, fcntl.LOCK_UN)
    def _load(self, pinned: _Pinned) -> BudgetSnapshot:
        if (raw := _read_pinned(pinned, "budget.json", _BUDGET_LOGICAL)) is None: return BudgetSnapshot(duty=DutyBreakerState(max_duty_dispatches=self.config.max_duty_dispatches, on_breaker=self.config.on_breaker))  # type: ignore[arg-type]
        try: data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
        except (UnicodeError, ValueError, RecursionError) as exc: raise BudgetError(ACTION_ERROR, _BUDGET_LOGICAL, f"corrupt budget.json: {exc}") from exc
        if not isinstance(data, dict) or set(data) != {"schema", "epoch", "updated_at", "active", "duty"} or data["schema"] != SCHEMA: raise BudgetError(ACTION_ERROR, _BUDGET_LOGICAL, "invalid budget.json schema or fields")
        return BudgetSnapshot(_check_int(data["epoch"], "/epoch", minimum=1, code=ACTION_ERROR), _check_iso(data["updated_at"], "/updated_at", code=ACTION_ERROR), _parse_run_state(data["active"]), _parse_duty_state(data["duty"]))
    def read(self) -> BudgetSnapshot:
        with _pin_dir(self.root, create=False) as pinned: return BudgetSnapshot(duty=DutyBreakerState(max_duty_dispatches=self.config.max_duty_dispatches, on_breaker=self.config.on_breaker)) if pinned is None else self._load(pinned)  # type: ignore[arg-type]
    def effective_budget_for(self, dispatch_id: str | None, worker_type: str) -> int: active = self.read().active; return active.effective_budget_s if (active is not None and (dispatch_id is None or active.dispatch_id == dispatch_id)) else self.config.budget_for(worker_type)
    def write_wake(self, packet: Mapping[str, Any], *, replace_wake: tuple[str, str] | None = None) -> None:
        with self._locked() as pinned:
            if (existing := _read_wake_pinned(pinned)) is not None and existing != dict(packet) and not (replace_wake is not None and _wake_matches(existing, *replace_wake)): raise BudgetError(ACTION_ERROR, _WAKE_LOGICAL, "unrelated wake_packet.json already exists", "conflict")
            _write_pinned(pinned, "wake_packet.json", packet, _WAKE_LOGICAL)
    def write_brief(self, brief: Mapping[str, Any]) -> str:
        with self._locked() as pinned: _write_pinned(pinned, BRIEF_PATH.name, render_breaker_brief(brief).encode("utf-8"), _BRIEF_LOGICAL); return BRIEF_PATH.as_posix()
    def _save(self, pinned: _Pinned, before: BudgetSnapshot, active: RunBudgetState | None, duty: DutyBreakerState, at: datetime) -> BudgetSnapshot: snapshot = BudgetSnapshot(before.epoch + 1, _check_now(at).astimezone(BUDGET_TZ).isoformat(), active, duty); _write_pinned(pinned, "budget.json", snapshot.document(), _BUDGET_LOGICAL); return snapshot
    def _flush_clear(self, pinned: _Pinned, snap: BudgetSnapshot, moment: datetime) -> BudgetSnapshot:
        if snap.active is None or snap.active.pending_clear_wake_id is None: return snap
        _clear_matching_wake(pinned, snap.active.dispatch_id, snap.active.pending_clear_wake_id); return self._save(pinned, snap, replace(snap.active, pending_clear_wake_id=None), snap.duty, moment)
    def flush_pending_clear(self, *, now: datetime | None = None) -> None:
        if (act := self.read().active) is not None and act.pending_clear_wake_id is not None:
            with self._locked() as pinned: self._flush_clear(pinned, self._load(pinned), _check_now(self.now_fn() if now is None else now))
    def prepare_run(self, *, dispatch_id: str, run_id: str, target: str, worker_type: str, started_at: str, timeout_s: int, grace_s: int = DEFAULT_GRACE_S) -> RunBudgetState:
        base, t_s, g_s, iso = _check_int(self.config.budget_for(worker_type), "/task_budget_s", minimum=1, maximum=MAX_BUDGET_SECONDS), _check_int(timeout_s, "/timeout_s", minimum=1, maximum=MAX_BUDGET_SECONDS), _check_int(grace_s, "/grace_s", minimum=1, maximum=MAX_BUDGET_SECONDS), _check_iso(started_at, "/started_at")
        _check_timedelta_safe(iso, max(base, t_s), "/task_budget_s"); return RunBudgetState(_check_token(dispatch_id, "/dispatch_id"), _check_token(run_id, "/run_id"), _check_token(target, "/target"), worker_type, iso, base, t_s, g_s)
    def start_run(self, *, dispatch_id: str, run_id: str, target: str, worker_type: str, started_at: str, timeout_s: int, grace_s: int = DEFAULT_GRACE_S, now: datetime | None = None, replace_stale: bool = False, summary: Mapping[str, Any] | None = None) -> tuple[RunBudgetState, BreakerDecision]:
        moment, state = _check_now(self.now_fn() if now is None else now), self.prepare_run(dispatch_id=dispatch_id, run_id=run_id, target=target, worker_type=worker_type, started_at=started_at, timeout_s=timeout_s, grace_s=grace_s)
        with self._locked() as pinned:
            before = self._flush_clear(pinned, self._load(pinned), moment)
            if before.duty.last_dispatch_id == dispatch_id or (before.active is not None and before.active.dispatch_id == dispatch_id):
                act = before.active if (before.active is not None and before.active.dispatch_id == dispatch_id) else state
                if before.active != act: self._save(pinned, before, act, before.duty, moment)
                return act, BreakerDecision("continue", before.duty.status == "running", False, before.duty, before.duty.last_brief)
            if before.active is not None and before.active.is_active and not replace_stale: raise BudgetError(ACTION_ERROR, "/active", f"active run {before.active.dispatch_id} already tracked", "conflict")
            updated_duty, dec = _advance_duty(replace(before.duty, max_duty_dispatches=self.config.max_duty_dispatches, on_breaker=self.config.on_breaker), in_flight=True, moment=moment, summary=summary, dispatch_id=dispatch_id)  # type: ignore[arg-type]
            self._save(pinned, before, state, updated_duty, moment); return state, dec
    def begin_run(self, *, dispatch_id: str, run_id: str, target: str, worker_type: str, started_at: str, timeout_s: int, grace_s: int = DEFAULT_GRACE_S, now: datetime | None = None, replace_stale: bool = False) -> RunBudgetState:
        moment, state = _check_now(self.now_fn() if now is None else now), self.prepare_run(dispatch_id=dispatch_id, run_id=run_id, target=target, worker_type=worker_type, started_at=started_at, timeout_s=timeout_s, grace_s=grace_s)
        with self._locked() as pinned:
            before = self._flush_clear(pinned, self._load(pinned), moment)
            if before.active is not None and before.active.is_active and not (replace_stale and before.active.dispatch_id != dispatch_id): raise BudgetError(ACTION_ERROR, "/active", f"active run {before.active.dispatch_id} already tracked", "conflict")
            self._save(pinned, before, state, before.duty, moment); return state
    def evaluate(self, *, now: datetime | None = None, status_snapshot: Mapping[str, Any] | None = None, stream_bytes: bytes = b"", evidence_paths: Sequence[str] | None = None, tail_bytes: int = DEFAULT_STREAM_TAIL_BYTES, write_wake: bool = True) -> SoftBudgetDecision:
        with self._locked() as pinned:
            moment = _check_now(self.now_fn() if now is None else now); before = self._flush_clear(pinned, self._load(pinned), moment); active = before.active
            if active is None: raise BudgetError(ACTION_ERROR, "/active", "no active run tracked", "business_reject")
            if active.status in ("killed", "reclaimed_unreachable", "completed"): return SoftBudgetDecision("terminal" if active.status == "completed" else active.status, active.status != "completed", {"killed": "killed_by_supervisor_intervene", "reclaimed_unreachable": "supervisor_unreachable_and_timeout_reached", "completed": "run_completed"}[active.status], active)
            if active.pending_action == "kill": return SoftBudgetDecision("kill_pending", True, "kill_requested_by_supervisor_intervene", active)
            if active.status in ("running", "wake_pending"):
                if active.status == "running" and not budget_exceeded(active.started_at, active.effective_budget_s, now=moment): return SoftBudgetDecision("continue", False, "within_soft_budget", active)
                pending = replace(active, status="wake_pending", wake_id=active.wake_id or f"{active.dispatch_id}:w{active.extensions + 1}", wake_requested_at=None)
                packet = build_intervention_wake_packet(pending, at=moment, status_snapshot=status_snapshot, stream_bytes=stream_bytes, evidence_paths=evidence_paths, tail_bytes=tail_bytes); saved = self._save(pinned, before, pending, before.duty, moment)
                if not write_wake: return SoftBudgetDecision("wake_pending", False, "soft_budget_wake_pending", pending, wake_packet=packet)
                published = _publish_wake_pinned(pinned, pending, packet); confirmed = replace(pending, status="awaiting_intervention", wake_requested_at=moment.astimezone(BUDGET_TZ).isoformat())
                self._save(pinned, saved, confirmed, saved.duty, moment); return SoftBudgetDecision("wake", False, "soft_budget_exceeded", confirmed, wake_packet=published)
            assert active.wake_requested_at is not None; grace_elapsed, timeout_reached = budget_exceeded(active.wake_requested_at, active.grace_s, now=moment), budget_exceeded(active.started_at, active.timeout_s, now=moment)
            if grace_elapsed and timeout_reached: updated = replace(active, status="reclaimed_unreachable"); self._save(pinned, before, updated, before.duty, moment); return SoftBudgetDecision("reclaim_unreachable", True, "supervisor_unreachable_and_timeout_reached", updated)
            return SoftBudgetDecision("awaiting", False, "grace_elapsed_before_timeout" if grace_elapsed else ("timeout_reached_within_grace" if timeout_reached else "awaiting_supervisor_intervene"), active)
    def confirm_wake_published(self, wake_id: str, *, now: datetime | None = None) -> RunBudgetState:
        with self._locked() as pinned:
            moment = _check_now(self.now_fn() if now is None else now); before = self._load(pinned); active = before.active
            if active is None or active.status != "wake_pending" or active.wake_id != wake_id: raise BudgetError(ACTION_ERROR, "/wake-id", "no matching wake_pending run to confirm", "conflict")
            if not _wake_matches(_read_wake_pinned(pinned), active.dispatch_id, wake_id): raise BudgetError(ACTION_ERROR, _WAKE_LOGICAL, "matching wake_packet.json not published on disk", "conflict")
            updated = replace(active, status="awaiting_intervention", wake_requested_at=moment.astimezone(BUDGET_TZ).isoformat()); self._save(pinned, before, updated, before.duty, moment); return updated
    def intervene(self, *, action: object, extra_seconds: object = None, dispatch_id: str | None = None, wake_id: str | None = None, idempotency_key: str | None = None, confirm_kill: bool = True, now: datetime | None = None) -> InterveneResult:
        cmd, moment, did, wid, ikey = validate_intervene_args(action, extra_seconds), _check_now(self.now_fn() if now is None else now), _check_token(dispatch_id, "/dispatch-id"), _check_token(wake_id, "/wake-id"), _check_token(idempotency_key, "/idempotency-key")
        with self._locked() as pinned:
            before = self._flush_clear(pinned, self._load(pinned), moment); active = before.active
            if active is None: raise BudgetError(ACTION_ERROR, "/active", "no active in-flight run available for intervention", "business_reject")
            if active.dispatch_id != did: raise BudgetError(ACTION_ERROR, "/dispatch-id", f"active dispatch is {active.dispatch_id}, not {did}", "conflict")
            if active.last_idempotency_key == ikey:
                if active.last_action == cmd.action and active.last_extra_seconds == cmd.extra_seconds and active.last_wake_id == wid: return InterveneResult(cmd.action, cmd.action == "kill", active, active.effective_budget_s, cmd.extra_seconds, replayed=True)
                raise BudgetError(ACTION_ERROR, "/idempotency-key", "idempotency key reused with conflicting parameters", "conflict")
            if active.pending_action == "kill": raise BudgetError(ACTION_ERROR, "/active", "kill is already pending reclamation", "conflict")
            if active.status != "awaiting_intervention": raise BudgetError(ACTION_ERROR, "/active", f"intervention requires awaiting_intervention, not {active.status}", "business_reject")
            if active.wake_id != wid: raise BudgetError(ACTION_ERROR, "/wake-id", f"active wake_id is {active.wake_id}, not {wid}", "conflict")
            stamp = moment.astimezone(BUDGET_TZ).isoformat()
            if cmd.action == "kill":
                updated = replace(active, status="killed" if confirm_kill else active.status, pending_action=None if confirm_kill else "kill", last_action="kill", last_extra_seconds=None, last_intervene_at=stamp, last_idempotency_key=ikey, last_wake_id=wid, pending_clear_wake_id=wid if confirm_kill else active.pending_clear_wake_id)
                saved = self._save(pinned, before, updated, before.duty, moment); saved = self._flush_clear(pinned, saved, moment) if confirm_kill else saved
                assert saved.active is not None; return InterveneResult("kill", True, saved.active, saved.active.effective_budget_s, None)
            assert cmd.extra_seconds is not None; new_extra, new_effective = active.extra_seconds + cmd.extra_seconds, active.base_budget_s + active.extra_seconds + cmd.extra_seconds
            if new_effective > MAX_BUDGET_SECONDS: raise BudgetError(RANGE_ERROR, "/extra-seconds", f"cumulative budget exceeds {MAX_BUDGET_SECONDS}s")
            _check_timedelta_safe(active.started_at, new_effective, "/extra-seconds")
            updated = replace(active, extra_seconds=new_extra, status="running", wake_id=None, wake_requested_at=None, pending_action=None, last_action="extend", last_extra_seconds=cmd.extra_seconds, last_intervene_at=stamp, last_idempotency_key=ikey, extensions=active.extensions + 1, last_wake_id=wid, pending_clear_wake_id=wid)
            saved = self._flush_clear(pinned, self._save(pinned, before, updated, before.duty, moment), moment); assert saved.active is not None; return InterveneResult("extend", False, saved.active, saved.active.effective_budget_s, cmd.extra_seconds)
    def confirm_killed(self, dispatch_id: str, *, now: datetime | None = None) -> RunBudgetState:
        with self._locked() as pinned:
            moment = _check_now(self.now_fn() if now is None else now); before = self._flush_clear(pinned, self._load(pinned), moment); active = before.active
            if active is None or active.dispatch_id != dispatch_id: raise BudgetError(ACTION_ERROR, "/dispatch-id", "no matching active dispatch to confirm killed", "conflict")
            if active.status == "killed": return active
            if not active.is_active: raise BudgetError(ACTION_ERROR, "/active", f"cannot mark {active.status} run as killed", "conflict")
            saved = self._flush_clear(pinned, self._save(pinned, before, replace(active, status="killed", pending_action=None, last_action="kill", last_intervene_at=moment.astimezone(BUDGET_TZ).isoformat(), pending_clear_wake_id=active.wake_id or active.pending_clear_wake_id), before.duty, moment), moment); assert saved.active is not None; return saved.active
    def complete_run(self, *, dispatch_id: str | None = None, now: datetime | None = None, clear_wake: bool = True) -> RunBudgetState:
        with self._locked() as pinned:
            moment = _check_now(self.now_fn() if now is None else now); before = self._flush_clear(pinned, self._load(pinned), moment) if clear_wake else self._load(pinned); active = before.active
            if active is None: raise BudgetError(ACTION_ERROR, "/active", "no active run tracked", "business_reject")
            if dispatch_id is not None and active.dispatch_id != dispatch_id: raise BudgetError(ACTION_ERROR, "/dispatch-id", f"active dispatch is {active.dispatch_id}, not {dispatch_id}", "conflict")
            if active.status == "completed": return active
            if not active.is_active: raise BudgetError(ACTION_ERROR, "/active", f"cannot complete terminal run in status {active.status}", "conflict")
            saved = self._save(pinned, before, replace(active, status="completed", wake_id=None, wake_requested_at=None, pending_action=None, pending_clear_wake_id=(active.wake_id or active.pending_clear_wake_id) if clear_wake else None), before.duty, moment)
            saved = self._flush_clear(pinned, saved, moment) if clear_wake else saved; assert saved.active is not None; return saved.active
    def can_dispatch(self) -> bool: return self.read().duty.status == "running"
    def record_dispatch(self, *, in_flight: bool = True, now: datetime | None = None, summary: Mapping[str, Any] | None = None) -> BreakerDecision:
        with self._locked() as pinned:
            before, moment = self._load(pinned), _check_now(self.now_fn() if now is None else now); updated, dec = _advance_duty(replace(before.duty, max_duty_dispatches=self.config.max_duty_dispatches, on_breaker=self.config.on_breaker), in_flight=in_flight, moment=moment, summary=summary)  # type: ignore[arg-type]
            self._save(pinned, before, before.active, updated, moment); return dec
    def on_inflight_settled(self, *, now: datetime | None = None, summary: Mapping[str, Any] | None = None) -> BreakerDecision:
        with self._locked() as pinned:
            before, moment = self._load(pinned), _check_now(self.now_fn() if now is None else now); duty = before.duty
            if duty.status == "draining_to_pause":
                merged = dict(duty.last_brief or {}) | {"in_flight_draining": False, "settled_at": moment.astimezone(BUDGET_TZ).isoformat()} | ({"summary": dict(summary)} if summary else {})
                updated = replace(duty, status="paused", last_brief=merged); self._save(pinned, before, before.active, updated, moment); return BreakerDecision("pause", False, True, updated, merged)
            return BreakerDecision("pause", False, False, duty, duty.last_brief) if duty.status == "paused" else BreakerDecision("continue", True, False, duty, None)
    def resume_duty(self, *, now: datetime | None = None) -> DutyBreakerState:
        with self._locked() as pinned:
            before, moment = self._load(pinned), _check_now(self.now_fn() if now is None else now); updated = replace(before.duty, dispatches=0, max_duty_dispatches=self.config.max_duty_dispatches, on_breaker=self.config.on_breaker, status="running")  # type: ignore[arg-type]
            self._save(pinned, before, before.active, updated, moment); return updated
