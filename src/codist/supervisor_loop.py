"""机器督导单实例守护循环、崩溃在途对账接线、节流原子心跳、ops.jsonl 轮转与流式日志查询。"""
from __future__ import annotations
import errno, json, os, secrets, signal, stat, struct, subprocess, threading, time
from collections import Counter; from collections.abc import Callable, Iterator, Mapping; from contextlib import AbstractContextManager, ExitStack, contextmanager, nullcontext, suppress
from dataclasses import dataclass, replace; from datetime import datetime; from pathlib import Path; from typing import Any, BinaryIO
from . import agents_config, clock, ledger_store, supervisor_config, supervisor_lease, supervisor_reconcile, ledger_time_view; from .canonical import canonical_bytes, sha256_hex
SUPERVISOR_DIR, HEARTBEAT_SCHEMA, _RECONCILE_ACTOR = Path("run") / "supervisor", "codist/supervisor-heartbeat@1", {"role": "supervisor", "id": "codist.supervisor"}
LOCK_FILENAME, HEARTBEAT_FILENAME, OPS_FILENAME, OPS_BACKUP_FILENAME = "supervisor.lock", "heartbeat.json", "ops.jsonl", "ops.jsonl.1"
DEFAULT_OPS_MAX_BYTES, LOG_LEVELS, _LOCK_OFFSET, _TAIL_CHUNK_BYTES = 2 * 1024 * 1024, ("debug", "info", "warn", "error"), 4096, 65536
_Pinned, _FileId = tuple[Path, int | None, int | None, int | None], tuple[int, int]
class SupervisorLoopError(ValueError):
    def __init__(self, code: str, path: str, message: str) -> None: self.code, self.path, self.message = code, path, message; super().__init__(f"{code}: {path}: {message}")
class SupervisorAlreadyRunningError(SupervisorLoopError):
    def __init__(self, lock_name: str = LOCK_FILENAME) -> None: super().__init__("E_SUPERVISOR_ALREADY_RUNNING", "/run/supervisor/supervisor.lock", f"another supervisor instance holds {lock_name}")
class _HeartbeatSharingConflict(OSError): pass
@dataclass(frozen=True, slots=True)
class LoopSummary: ticks: int; heartbeat_writes: int; stopped_by: str; reconcile: supervisor_reconcile.ReconcileSummary | None = None
def _err(path: str, msg: str, code: str = "E_FIELD_OUT_OF_RANGE") -> SupervisorLoopError: return SupervisorLoopError(code, path, msg)
def _is_replace_sharing_error(exc: OSError) -> bool: return isinstance(exc, _HeartbeatSharingConflict) or getattr(exc, "winerror", None) in (32, 33)
def _root_open_code(exc: OSError) -> str: return "E_FIELD_OUT_OF_RANGE" if (isinstance(exc, (FileNotFoundError, NotADirectoryError)) or exc.errno in (errno.ENOENT, errno.ENOTDIR, errno.ENAMETOOLONG, getattr(errno, "ELOOP", -1)) or getattr(exc, "winerror", None) in (2, 3, 123, 161, 206, 267)) else "E_INTERNAL"
if os.name == "nt":
    import ctypes, msvcrt; from ctypes import wintypes
    _k32, _DW, _HD, _LP, _BL = ctypes.WinDLL("kernel32", use_last_error=True), wintypes.DWORD, wintypes.HANDLE, wintypes.LPVOID, wintypes.BOOL
    for _fn, _at, _rt in (("CreateFileW", (wintypes.LPCWSTR, _DW, _DW, _LP, _DW, _DW, _HD), _HD), ("GetFileInformationByHandle", (_HD, _LP), _BL), ("SetFileInformationByHandle", (_HD, ctypes.c_int, _LP, _DW), _BL), ("OpenProcess", (_DW, _BL, _DW), _HD), ("GetExitCodeProcess", (_HD, ctypes.POINTER(_DW)), _BL), ("CloseHandle", (_HD,), _BL)):
        getattr(_k32, _fn).argtypes, getattr(_k32, _fn).restype = _at, _rt
    _INVALID, _FL_DIR, _FL_NOREPARSE = _HD(-1).value, 0x02000000, 0x00200000
    _WIN_MODES = {"lock": (0xC0000000, 0x03, 4, os.O_RDWR | os.O_BINARY), "append": (0x00100004, 0x07, 4, os.O_WRONLY | os.O_APPEND | os.O_BINARY), "read": (0x80000000, 0x07, 3, os.O_RDONLY | os.O_BINARY)}
    class _RenameInfo(ctypes.Structure): _fields_ = [("Flags", _DW), ("RootDirectory", _HD), ("FileNameLength", _DW), ("FileName", wintypes.WCHAR * 1)]
    def _win_open_info(path: Path, access: int, share: int, disp: int, flags: int, *, want_dir: bool, single_link: bool, logical: str) -> tuple[int, _FileId]:
        if (h := _k32.CreateFileW(str(path), access, share, None, disp, flags | _FL_NOREPARSE, None)) == _INVALID: raise ctypes.WinError(ctypes.get_last_error())
        if not _k32.GetFileInformationByHandle(h, buf := ctypes.create_string_buffer(52)): e = ctypes.get_last_error(); _k32.CloseHandle(h); raise ctypes.WinError(e)
        attrs, vol, nlinks, idx_hi, idx_lo = struct.unpack_from("<I", buf, 0)[0], struct.unpack_from("<I", buf, 28)[0], struct.unpack_from("<I", buf, 40)[0], struct.unpack_from("<I", buf, 44)[0], struct.unpack_from("<I", buf, 48)[0]
        if (attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT) or (bool(attrs & stat.FILE_ATTRIBUTE_DIRECTORY) != want_dir): _k32.CloseHandle(h); raise _err(logical, "symlink or reparse point is not allowed")
        if single_link and not want_dir and nlinks > 1: _k32.CloseHandle(h); raise _err(logical, "hard-linked file is not allowed")
        return h, (vol, (idx_hi << 32) | idx_lo)
    @contextmanager
    def _pin_root_handle(raw: Path) -> Iterator[tuple[Path, _FileId]]:
        try: h, fid = _win_open_info(raw, 0x80000000, 0x03, 3, _FL_DIR, want_dir=True, single_link=False, logical="/project")
        except FileNotFoundError: raise _err("/project", "expected an existing project directory") from None
        except OSError as exc: raise _err("/project", f"invalid project root: {exc}", _root_open_code(exc)) from exc
        try:
            try: resolved = raw.resolve()
            except OSError as exc: raise _err("/project", f"cannot resolve project root: {exc}", _root_open_code(exc)) from exc
            yield resolved, fid
        finally: _k32.CloseHandle(h)
    @contextmanager
    def _pin_dir(root: Path, *, create: bool, expected_root_id: _FileId | None = None) -> Iterator[_Pinned | None]:
        with ExitStack() as stack:
            cur = Path(root)
            for idx, part in enumerate((None, "run", "supervisor")):
                if part is not None and create:
                    try: (cur := cur / part).mkdir(exist_ok=True)
                    except OSError as exc: raise _err("/run/supervisor", f"invalid dir: {exc}") from exc
                elif part is not None: cur = cur / part
                try: h, fid = _win_open_info(cur, 0x80000000, 0x03, 3, _FL_DIR, want_dir=True, single_link=False, logical="/project" if idx == 0 else "/run/supervisor")
                except FileNotFoundError:
                    if not create and idx > 0: yield None; return
                    raise _err("/run/supervisor", "directory not found")
                stack.callback(_k32.CloseHandle, h)
                if idx == 0 and expected_root_id is not None and fid != expected_root_id: raise _err("/project", "project root identity changed")
            yield cur, None, None, None
    def _open_file_fd(pinned: _Pinned, name: str, mode: str, logical: str) -> int:
        a, sh, d, of = _WIN_MODES[mode]; h, _ = _win_open_info(pinned[0] / name, a, sh, d, 0, want_dir=False, single_link=(mode != "read"), logical=logical)
        try: return msvcrt.open_osfhandle(h, of)
        except OSError: _k32.CloseHandle(h); raise
    def _rotate_file(pinned: _Pinned, src_name: str, dst_name: str, logical: str) -> None:
        with suppress(FileNotFoundError): _k32.CloseHandle(_win_open_info(pinned[0] / dst_name, 0x80000000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical)[0])
        nb, off = str((pinned[0] / dst_name).absolute()).encode("utf-16-le"), _RenameInfo.FileName.offset
        buf = ctypes.create_string_buffer(max(ctypes.sizeof(_RenameInfo), off + len(nb) + 2)); ri = _RenameInfo.from_buffer(buf); ri.Flags, ri.FileNameLength = 0x03, len(nb); ctypes.memmove(ctypes.addressof(ri) + off, nb, len(nb))
        for attempt in range(3):
            sh, _ = _win_open_info(pinned[0] / src_name, 0x00010000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical)
            try: ok = bool(_k32.SetFileInformationByHandle(sh, 22, buf, len(buf))); err = None if ok else ctypes.WinError(ctypes.get_last_error())
            finally: _k32.CloseHandle(sh)
            if ok: return
            if err is None or not _is_replace_sharing_error(err) or attempt == 2: raise err if err is not None else OSError("rename failed")
            time.sleep(0.005)
    def _default_is_pid_alive(pid: int) -> str:
        if type(pid) is not int or not (1 <= pid <= 0xFFFFFFFF): return "unknown"
        if not (h := _k32.OpenProcess(0x1000, False, pid)): return "dead" if (err := ctypes.get_last_error()) == 87 else ("alive" if err == 5 else "unknown")
        try: code = _DW(0); return ("alive" if code.value == 259 else "dead") if _k32.GetExitCodeProcess(h, ctypes.byref(code)) else "unknown"
        finally: _k32.CloseHandle(h)
else:
    @contextmanager
    def _pin_root_handle(raw: Path) -> Iterator[tuple[Path, _FileId]]:
        try: rfd = os.open(raw, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
        except FileNotFoundError: raise _err("/project", "expected an existing project directory") from None
        except OSError as exc: raise _err("/project", f"project root symlink or invalid dir: {exc}", _root_open_code(exc)) from exc
        try:
            try: resolved, st = raw.resolve(), os.fstat(rfd)
            except OSError as exc: raise _err("/project", f"cannot inspect project root: {exc}", _root_open_code(exc)) from exc
            yield resolved, (st.st_dev, st.st_ino)
        finally: os.close(rfd)
    @contextmanager
    def _pin_dir(root: Path, *, create: bool, expected_root_id: _FileId | None = None) -> Iterator[_Pinned | None]:
        o_dir = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with ExitStack() as stack:
            try: root_dfd = os.open(root, o_dir)
            except OSError as exc: raise _err("/run/supervisor", f"invalid root: {exc}") from exc
            stack.callback(os.close, root_dfd); rst = os.fstat(root_dfd)
            if expected_root_id is not None and (rst.st_dev, rst.st_ino) != expected_root_id: raise _err("/project", "project root identity changed")
            cur, dfd, run_dfd = Path(root), root_dfd, None
            for part in ("run", "supervisor"):
                cur = cur / part
                if create:
                    with suppress(FileExistsError): os.mkdir(part, 0o700, dir_fd=dfd)
                try: dfd = os.open(part, o_dir, dir_fd=dfd)
                except FileNotFoundError:
                    if not create: yield None; return
                    raise _err("/run/supervisor", "directory not found")
                except OSError as exc: raise _err("/run/supervisor", f"symlink or invalid dir: {exc}") from exc
                stack.callback(os.close, dfd); run_dfd = dfd if part == "run" else run_dfd
            yield cur, dfd, run_dfd, root_dfd
    def _open_file_fd(pinned: _Pinned, name: str, mode: str, logical: str) -> int:
        try: fd = os.open(name, {"lock": os.O_RDWR | os.O_CREAT, "append": os.O_WRONLY | os.O_CREAT | os.O_APPEND, "read": os.O_RDONLY}[mode] | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), 0o600, dir_fd=pinned[1])
        except OSError as exc:
            if exc.errno in (errno.ELOOP, errno.EISDIR, errno.ENXIO): raise _err(logical, "symlink or special file is not allowed") from exc
            raise
        try:
            if not stat.S_ISREG((st := os.fstat(fd)).st_mode) or (mode != "read" and st.st_nlink > 1): raise _err(logical, "expected single-link regular file")
            return fd
        except BaseException:
            with suppress(OSError): os.close(fd)
            raise
    def _rotate_file(pinned: _Pinned, src_name: str, dst_name: str, logical: str) -> None:
        with suppress(FileNotFoundError):
            if stat.S_ISLNK((st := os.stat(dst_name, dir_fd=pinned[1], follow_symlinks=False)).st_mode) or not stat.S_ISREG(st.st_mode) or st.st_nlink > 1: raise _err(logical, "expected single-link regular file")
        os.replace(src_name, dst_name, src_dir_fd=pinned[1], dst_dir_fd=pinned[1])
    def _default_is_pid_alive(pid: int) -> str:
        if type(pid) is not int or not (1 <= pid <= 0x7FFFFFFF): return "unknown"
        try: os.kill(pid, 0); return "alive"
        except (ProcessLookupError, PermissionError) as exc: return "dead" if isinstance(exc, ProcessLookupError) else "alive"
        except (OSError, OverflowError): return "unknown"
@contextmanager
def pin_project_root(project: str, root: Path | None) -> Iterator[tuple[Path, _FileId]]:
    assert (raw := (Path(project) if project != "current" else root) if (project != "current" or root is not None) else agents_config.project_root(project, None)) is not None
    with _pin_root_handle(raw) as pinned_root: yield pinned_root
def parse_iso_aware(value: object, path: str) -> datetime:
    if not isinstance(value, str) or not value.strip(): raise _err(path, "expected ISO-8601 timestamp with timezone")
    try: parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError as exc: raise _err(path, "expected ISO-8601 timestamp with timezone") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None: raise _err(path, "timestamp must include timezone")
    return parsed
def _format_iso(moment: datetime) -> str:
    if moment.tzinfo is None or moment.utcoffset() is None: raise _err("/clock", "clock must return timezone-aware datetime")
    return moment.isoformat(timespec="milliseconds")
def _write_atomic_pinned(pinned: _Pinned, filename: str, data: bytes, logical: str, *, defer_sharing: bool = False) -> None:
    sup_dir, dfd, _, _ = pinned; tmp, kw = f".{filename}.{os.getpid()}.{secrets.token_hex(4)}.tmp", ({"dir_fd": dfd} if dfd is not None else {})
    src: str | Path = tmp if dfd is not None else (sup_dir / tmp); fd = os.open(src, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0), 0o600, **kw)
    try:
        with os.fdopen(fd, "wb") as handle: handle.write(data); handle.flush(); os.fsync(handle.fileno())
        try: _rotate_file(pinned, tmp, filename, logical)
        except OSError as exc:
            if defer_sharing and _is_replace_sharing_error(exc): raise _HeartbeatSharingConflict(str(exc)) from exc
            raise
    except BaseException:
        with suppress(OSError): os.unlink(src, **kw)
        raise
def validate_log_filters(*, tail: int | None = None, since: str | None = None, level: str | None = None) -> datetime | None:
    if tail is not None and (type(tail) is not int or tail < 1): raise _err("/tail", "expected a positive integer")
    if level is not None and (not isinstance(level, str) or level not in LOG_LEVELS): raise _err("/level", f"expected one of: {', '.join(LOG_LEVELS)}")
    return None if since is None else parse_iso_aware(since, "/since")
def _flock_op(fd: int, *, acquire: bool) -> None:
    if os.name == "nt": os.lseek(fd, _LOCK_OFFSET, os.SEEK_SET); msvcrt.locking(fd, msvcrt.LK_NBLCK if acquire else msvcrt.LK_UNLCK, 1)
    else: import fcntl; fcntl.flock(fd, (fcntl.LOCK_EX | fcntl.LOCK_NB) if acquire else fcntl.LOCK_UN)
def _is_lock_contention(exc: OSError) -> bool:
    return (exc.errno in (errno.EACCES, errno.EDEADLK, errno.EAGAIN) or getattr(exc, "winerror", None) in (32, 33)) if os.name == "nt" else exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES)
class SupervisorLock:
    """操作系统级单实例排他锁：Windows 钉住不共享删除目录句柄，POSIX 持有目录 fd 并核验三级身份。"""
    def __init__(self, root: Path, *, now_fn: Callable[[], datetime] | None = None, expected_root_id: _FileId | None = None) -> None:
        self.root, self.path, self._now, self._expected_root_id = Path(root), Path(root) / SUPERVISOR_DIR / LOCK_FILENAME, (clock.utc_now if now_fn is None else now_fn), expected_root_id
        self._fd = self._stack = self.pinned = None
    def verify_live(self) -> _Pinned:
        if self._fd is None or self.pinned is None: raise _err("/run/supervisor/supervisor.lock", "lock not held", "E_INTERNAL")
        _, dfd, run_dfd, root_dfd = self.pinned
        if dfd is not None and run_dfd is not None and root_dfd is not None:
            try:
                for hfd, name, pfd in ((run_dfd, "run", root_dfd), (dfd, "supervisor", run_dfd), (self._fd, LOCK_FILENAME, dfd)):
                    s1, s2 = os.fstat(hfd), os.stat(name, dir_fd=pfd, follow_symlinks=False)
                    if (s1.st_dev, s1.st_ino) != (s2.st_dev, s2.st_ino): raise _err("/run/supervisor/supervisor.lock", f"identity changed for {name}", "E_INTERNAL")
            except OSError as exc: raise _err("/run/supervisor/supervisor.lock", f"lock identity check failed: {exc}", "E_INTERNAL") from exc
        return self.pinned
    def acquire(self) -> None:
        if self._fd is not None: raise SupervisorAlreadyRunningError(self.path.name)
        stack, fd, locked = ExitStack(), None, False
        try:
            pinned = stack.enter_context(_pin_dir(self.root, create=True, expected_root_id=self._expected_root_id)); assert pinned is not None
            fd = _open_file_fd(pinned, LOCK_FILENAME, "lock", "/run/supervisor/supervisor.lock")
            try: _flock_op(fd, acquire=True); locked = True
            except OSError as exc:
                if _is_lock_contention(exc): raise SupervisorAlreadyRunningError(self.path.name) from exc
                raise _err("/run/supervisor/supervisor.lock", f"lock failure: {exc}", "E_INTERNAL") from exc
            self._fd, self._stack, self.pinned = fd, stack, pinned; self.verify_live()
            os.lseek(fd, 0, os.SEEK_SET); os.ftruncate(fd, 0); os.write(fd, canonical_bytes({"pid": os.getpid(), "started_at": _format_iso(self._now())}) + b"\n"); os.fsync(fd)
        except BaseException:
            self._fd = self._stack = self.pinned = None
            if locked and fd is not None:
                with suppress(OSError): _flock_op(fd, acquire=False)
            _close_fds(fd); stack.close(); raise
    def release(self) -> None:
        fd, stack = self._fd, self._stack; self._fd = self._stack = self.pinned = None
        try:
            if fd is not None:
                with suppress(OSError): _flock_op(fd, acquire=False)
                os.close(fd)
        finally: stack.close() if stack is not None else None
    def __enter__(self) -> SupervisorLock: self.acquire(); return self
    def __exit__(self, *exc: object) -> None: self.release()
def _tail_bytes_fitting(pinned: _Pinned, filename: str, max_bytes: int, logical: str) -> bytes:
    with os.fdopen(_open_file_fd(pinned, filename, "read", logical), "rb") as handle:
        if (size := handle.seek(0, os.SEEK_END)) == 0: return b""
        handle.seek(size - (read_len := min(size, max_bytes + 1))); buf = handle.read(read_len)
        if size > max_bytes and ((nl := buf.find(b"\n")) < 0 or not (buf := buf[nl + 1:])): return b""
        return b"" if (end := buf.rfind(b"\n")) < 0 else buf[:end + 1]
class OpsLog:
    """run/supervisor/ops.jsonl 稳定键序写入与单份 .1 自动轮转。"""
    def __init__(self, root: Path, *, max_bytes: int = DEFAULT_OPS_MAX_BYTES) -> None:
        if type(max_bytes) is not int or max_bytes < 1: raise _err("/ops_max_bytes", "expected a positive integer")
        self.root, self.max_bytes, self.path, self.backup_path = Path(root), max_bytes, Path(root) / SUPERVISOR_DIR / OPS_FILENAME, Path(root) / SUPERVISOR_DIR / OPS_BACKUP_FILENAME
    def _trim_backup_if_oversized(self, pin: _Pinned) -> None:
        try: bfd = _open_file_fd(pin, OPS_BACKUP_FILENAME, "read", "/run/supervisor/ops.jsonl.1")
        except FileNotFoundError: return
        with os.fdopen(bfd, "rb") as handle: oversized = os.fstat(handle.fileno()).st_size > self.max_bytes
        if oversized: _write_atomic_pinned(pin, OPS_BACKUP_FILENAME, _tail_bytes_fitting(pin, OPS_BACKUP_FILENAME, self.max_bytes, "/run/supervisor/ops.jsonl.1"), "/run/supervisor/ops.jsonl.1")
    def append(self, level: str, event: str, *, at: datetime, data: Mapping[str, Any] | None = None, pinned: _Pinned | None = None) -> dict[str, Any]:
        if level not in LOG_LEVELS: raise _err("/level", f"unknown log level {level!r}")
        entry: dict[str, Any] = {"at": _format_iso(at), "event": event, "level": level} | ({"data": dict(data)} if data else {}); line = canonical_bytes(entry) + b"\n"
        if len(line) > self.max_bytes:
            entry = {"at": entry["at"], "event": event, "level": level, "truncated": True}; line = canonical_bytes(entry) + b"\n"
            if len(line) > self.max_bytes: raise _err("/ops_max_bytes", "single log entry exceeds max_bytes")
        with ExitStack() as stack:
            pin = pinned if pinned is not None else stack.enter_context(_pin_dir(self.root, create=True)); assert pin is not None
            fd = _open_file_fd(pin, OPS_FILENAME, "append", "/run/supervisor/ops.jsonl"); size = os.fstat(fd).st_size
            if size > self.max_bytes:
                os.close(fd); trimmed = _tail_bytes_fitting(pin, OPS_FILENAME, self.max_bytes, "/run/supervisor/ops.jsonl")
                _rotate_file(pin, OPS_FILENAME, OPS_BACKUP_FILENAME, "/run/supervisor/ops.jsonl.1"); _write_atomic_pinned(pin, OPS_BACKUP_FILENAME, trimmed, "/run/supervisor/ops.jsonl.1"); _write_atomic_pinned(pin, OPS_FILENAME, line, "/run/supervisor/ops.jsonl"); return entry
            if size > 0 and size + len(line) > self.max_bytes:
                os.close(fd); _rotate_file(pin, OPS_FILENAME, OPS_BACKUP_FILENAME, "/run/supervisor/ops.jsonl.1"); fd = _open_file_fd(pin, OPS_FILENAME, "append", "/run/supervisor/ops.jsonl")
            with os.fdopen(fd, "ab") as handle: handle.write(line); handle.flush(); os.fsync(handle.fileno())
            self._trim_backup_if_oversized(pin)
        return entry
def _iter_handle_lines_reverse(handle: BinaryIO, chunk_size: int = _TAIL_CHUNK_BYTES) -> Iterator[bytes]:
    pos, carry = handle.seek(0, os.SEEK_END), b""
    while pos > 0:
        sz = min(pos, chunk_size); pos -= sz; handle.seek(pos); parts = (handle.read(sz) + carry).split(b"\n"); carry = parts[0]; yield from (raw for raw in reversed(parts[1:]) if raw)
    if carry: yield carry
def _match_record(raw: bytes, level: str | None, since_dt: datetime | None) -> dict[str, Any] | None:
    try: rec = json.loads(raw.decode("utf-8")); return None if (not isinstance(rec, dict) or (level is not None and rec.get("level") != level) or (since_dt is not None and parse_iso_aware(rec.get("at"), "/at") < since_dt)) else rec
    except (UnicodeError, ValueError, SupervisorLoopError): return None
def _close_fds(*fds: int | None) -> None:
    for fd in (f for f in fds if f is not None): os.close(fd)
def _open_log_pair(pinned: _Pinned) -> list[int]:
    for attempt in range(4):
        cur_fd = cur_id = bak_fd = bak_id = None
        try:
            with suppress(FileNotFoundError): cur_fd = _open_file_fd(pinned, OPS_FILENAME, "read", "/run/supervisor/ops.jsonl"); st = os.fstat(cur_fd); cur_id = (st.st_dev, st.st_ino)
            with suppress(FileNotFoundError): bak_fd = _open_file_fd(pinned, OPS_BACKUP_FILENAME, "read", "/run/supervisor/ops.jsonl.1"); st = os.fstat(bak_fd); bak_id = (st.st_dev, st.st_ino)
            if cur_id is not None and bak_id == cur_id and attempt < 3: _close_fds(cur_fd, bak_fd); continue
            if cur_id is not None and bak_id == cur_id: _close_fds(bak_fd); bak_fd = None
            return [fd for fd in (cur_fd, bak_fd) if fd is not None]
        except BaseException: _close_fds(cur_fd, bak_fd); raise
    return []
def read_heartbeat(root: Path) -> dict[str, Any] | None:
    with _pin_dir(Path(root), create=False) as pinned:
        if pinned is None: return None
        try: fd = _open_file_fd(pinned, HEARTBEAT_FILENAME, "read", "/run/supervisor/heartbeat.json")
        except FileNotFoundError: return None
        with os.fdopen(fd, "rb") as handle: return data if isinstance((data := json.loads(handle.read().decode("utf-8"))), dict) else None
def read_ops_logs(root: Path, *, tail: int | None = None, since: str | None = None, level: str | None = None, chunk_size: int = _TAIL_CHUNK_BYTES, expected_root_id: _FileId | None = None) -> list[dict[str, Any]]:
    since_dt = validate_log_filters(tail=tail, since=since, level=level)
    if type(chunk_size) is not int or chunk_size < 1: raise _err("/chunk_size", "expected a positive integer")
    matched: list[dict[str, Any]] = []
    with _pin_dir(Path(root), create=False, expected_root_id=expected_root_id) as pinned:
        if pinned is None: return []
        fds = _open_log_pair(pinned)
        try:
            while fds:
                with os.fdopen(fds.pop(0), "rb") as handle:
                    for raw in _iter_handle_lines_reverse(handle, chunk_size=chunk_size):
                        if (rec := _match_record(raw, level, since_dt)) is not None:
                            matched.append(rec)
                            if tail is not None and len(matched) >= tail: return matched[::-1]
        finally: _close_fds(*fds)
    return matched[::-1]
def _is_link(st: os.stat_result) -> bool: return supervisor_lease.is_link_stat(st)
def _read_safe_bytes(root: Path, parts: tuple[str, ...], logical: str, *, code: str = "E_TYPE_MISMATCH", limit: int = 65536) -> tuple[bytes, _FileId] | None:
    cur, base = root, root.resolve()
    for idx, part in enumerate(parts):
        try: st = (cur := cur / part).lstat()
        except FileNotFoundError: return None
        if _is_link(st) or (idx < len(parts) - 1 and not stat.S_ISDIR(st.st_mode)) or (idx == len(parts) - 1 and not stat.S_ISREG(st.st_mode)) or not cur.resolve().is_relative_to(base): raise _err(logical, "symlink or out-of-root file is not allowed", code)
    with cur.open("rb") as fh: fst = os.fstat(fh.fileno()); data = fh.read(limit + 1)
    if len(data) > limit or (fst.st_dev, fst.st_ino) != (st.st_dev, st.st_ino): raise _err(logical, "oversized or replaced evidence", code)
    return data, (fst.st_dev, fst.st_ino)
def _git_ro(root: Path, args: list[str], *, ok_codes: tuple[int, ...] = (0,)) -> subprocess.CompletedProcess[bytes]:
    try: proc = subprocess.run(["git", *args], cwd=root, capture_output=True, check=False, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc: raise _err("/worktree", f"git diff capture failed: {exc}", "E_INTERNAL") from exc
    if proc.returncode not in ok_codes: raise _err("/worktree", f"git {' '.join(args)} exited {proc.returncode}", "E_INTERNAL")
    return proc
def _default_worktree_diff(root: Path) -> bytes:
    wt, res = _git_ro(root, ["rev-parse", "--is-inside-work-tree"], ok_codes=(0, 128)), root.resolve()
    if wt.returncode == 128 and b"not a git repository (or any " in wt.stderr.lower() and not os.environ.get("GIT_DIR") and not any(os.path.lexists(p / ".git") for p in (res, *res.parents)): return b""
    if wt.returncode != 0 or wt.stdout.strip() != b"true": raise _err("/worktree", f"git worktree detection failed: {wt.stderr.decode('utf-8', 'replace').strip() or 'not in worktree'}", "E_INTERNAL")
    staged = _git_ro(root, ["diff", "--binary", "--cached", *(["HEAD"] if _git_ro(root, ["rev-parse", "--verify", "HEAD"], ok_codes=(0, 128)).returncode == 0 else []), "--", "."]).stdout
    unstaged = _git_ro(root, ["diff", "--binary", "--", "."]).stdout
    untracked = _git_ro(root, ["ls-files", "--others", "--exclude-standard", "-z", "--", ".", ":(exclude)run", ":(exclude)ledger", ":(exclude).codist"]).stdout
    untracked_diff = b"".join(_git_ro(root, ["diff", "--no-index", "--binary", "--", os.devnull, rel], ok_codes=(0, 1)).stdout for rel in sorted(p for p in untracked.decode("utf-8", "surrogateescape").split("\0") if p))
    return supervisor_reconcile.assemble_worktree_patch(staged, unstaged, untracked_diff)
def _write_subdir_atomic(sup_dir: Path, subdir: str, filename: str, data: bytes, *, exclusive: bool = False) -> str:
    pdir = sup_dir / subdir
    if pdir.exists() and (_is_link(pdir.lstat()) or not pdir.is_dir()): raise _err(f"/run/supervisor/{subdir}", f"{subdir} dir must not be a symlink")
    pdir.mkdir(exist_ok=True); target = pdir / filename
    if target.exists() and (_is_link(target.lstat()) or not target.is_file()): raise _err(f"/run/supervisor/{subdir}/{filename}", "target must be a regular file")
    tmp = pdir / f".{filename}.{os.getpid()}.{secrets.token_hex(4)}.tmp"; fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        with os.fdopen(fd, "wb") as handle: handle.write(data); handle.flush(); os.fsync(handle.fileno())
        (os.link if exclusive else os.replace)(tmp, target)
    finally:
        with suppress(OSError): tmp.unlink()
    return f"run/supervisor/{subdir}/{filename}"
def write_inflight_meta(root: Path, dispatch_id: str, *, run_id: str | None = None, pid: int | None = None, inbox_dir: str | None = None, exclusive: bool = False) -> Path:
    try: data = supervisor_reconcile.serialize_inflight_meta(supervisor_reconcile.InflightMeta(dispatch_id, run_id, pid, inbox_dir))
    except supervisor_reconcile.ReconcileError as exc: raise SupervisorLoopError(exc.code, exc.path, exc.message) from exc
    with _pin_dir(Path(root), create=True) as pinned: assert pinned is not None; return Path(root) / _write_subdir_atomic(pinned[0], "inflight", f"{dispatch_id}.json", data, exclusive=exclusive)
def read_inflight_meta(root: Path, did: str, run_id: str | None) -> supervisor_reconcile.InflightMeta | None:
    path = f"run/supervisor/inflight/{supervisor_reconcile.validate_safe_token(did, '/dispatch_id')}.json"
    if (raw := _read_safe_bytes(root, tuple(path.split("/")), f"/{path}")) is None: return supervisor_reconcile.InflightMeta(did) if run_id is None else None
    meta = supervisor_reconcile.parse_inflight_meta(raw[0], expected_dispatch_id=did, path=f"/{path}")
    if run_id is not None and meta.run_id not in (None, run_id): raise _err(f"/{path}/run_id", "inflight run_id does not match dispatch runner", "E_TYPE_MISMATCH")
    return replace(meta, run_id=supervisor_reconcile.validate_safe_token(run_id, "/runner/run_id")) if run_id is not None else meta
def _find_envelope(root: Path, did: str, meta: supervisor_reconcile.InflightMeta | None) -> supervisor_reconcile.EnvelopeSnapshot | None:
    parts = supervisor_reconcile.inbox_rel_parts(meta); rel_dir = "/".join(parts); return next((supervisor_reconcile.EnvelopeSnapshot(rid, f"{rel_dir}/{rid}.done.json", *got) for rid in supervisor_reconcile.candidate_run_ids(did, meta) if (got := _read_safe_bytes(root, (*parts, f"{rid}.done.json"), f"/{rel_dir}/{rid}.done.json")) is not None), None)
def _reconcile_startup(root: Path, now_fn: Callable[[], datetime], pinned: _Pinned, ops_log: OpsLog, is_pid_alive: Callable[[int], bool | str], diff_provider: Callable[[Path], bytes]) -> supervisor_reconcile.ReconcileSummary:
    if not (ldir := root / "ledger").is_dir() or ledger_store.empty_skeleton(root) or ((cseg := ldir / "current.jsonl").is_file() and cseg.stat().st_size == 0 and not (ldir / "archive").exists()): return supervisor_reconcile.ReconcileSummary(0, 0, 0, 0, ())
    inflight: dict[str, supervisor_reconcile.InflightMeta] = {}; envelopes: dict[str, supervisor_reconcile.EnvelopeSnapshot] = {}; pstates: dict[str, str] = {}
    try:
        if not (orphans := supervisor_reconcile.find_orphans(visible := ledger_time_view.visible_prefix(raw := (store := ledger_store.Ledger(root, retry_busy=True, clock_source=now_fn)).verified_events(), obs_at := now_fn()))): return supervisor_reconcile.ReconcileSummary(0, 0, 0, 0, ())
        for o in orphans:
            if ledger_time_view.classify_suffix(raw, visible, same_write=lambda r, d=o.dispatch_id: r["type"] in (supervisor_reconcile.ledger_core.DISPATCH_ENDED, supervisor_reconcile.ledger_core.DISPATCH_RECONCILED) and (r.get("payload") or {}).get("dispatch_id") == d, relevant=lambda _: False)[0] != "clear" or (meta := read_inflight_meta(root, did := o.dispatch_id, o.run_id)) is None: continue
            if (snap := _find_envelope(root, did, inflight.setdefault(did, meta))) is not None: envelopes[did] = snap; continue
            with suppress(OSError, OverflowError):
                if o.channel != "dsh" and meta.pid is not None: pstates[did] = supervisor_reconcile.normalize_process_state(is_pid_alive(meta.pid))
            if pstates.get(did) == "dead" and (snap := _find_envelope(root, did, meta)) is not None: envelopes[did] = snap
        diff_bytes = diff_provider(root) if any(state == "dead" and did not in envelopes for did, state in pstates.items()) else b""
        with store.locked():
            gate_at, _, physical = store.gate_view(lambda: ledger_time_view.completion_at(obs_at, now_fn()))
            actions = supervisor_reconcile.SupervisorReconcile().plan_startup(physical, gate_at, envelopes=envelopes, inflight=inflight, process_states=pstates)
            patches = {a.dispatch_id: (_write_subdir_atomic(pinned[0], "patches", Path(a.patch_relpath).name, diff_bytes), sha256_hex(diff_bytes)) for a in actions if diff_bytes and a.archive_patch and a.patch_relpath is not None}
            for a in actions:
                if a.event_type is not None: store.append(a.event_type, _RECONCILE_ACTOR, a.obj, a.payload, at=store.legacy_stamp(a.event_at), locked=True)  # type: ignore[arg-type]
    except (supervisor_reconcile.ReconcileError, SupervisorLoopError, ledger_time_view.EventTimeError) as exc:
        ops_log.append("error", "supervisor.reconcile_rejected", at=now_fn(), data={"code": exc.code, "message": exc.message, "path": exc.path}, pinned=pinned); raise SupervisorLoopError(exc.code, exc.path, exc.message) from exc
    for a in actions: ops_log.append("warn" if a.kind == "record_reconciled" else "info", "supervisor.reconcile_kept" if a.kind == "keep_running" else "supervisor.reconciled", at=obs_at, data={"dispatch_id": a.dispatch_id, "kind": a.kind, "reason": a.reason} | ({"patch_path": patches[a.dispatch_id][0], "patch_sha256": patches[a.dispatch_id][1]} if a.dispatch_id in patches else {}), pinned=pinned)
    counts = Counter(a.kind for a in actions); return supervisor_reconcile.ReconcileSummary(len(orphans), counts["record_ended"], counts["record_reconciled"], counts["keep_running"], tuple(p[0] for p in patches.values()))
@contextmanager
def _signal_guard(handler: Callable[[int, object], None], enabled: bool) -> Iterator[None]:
    if not enabled or threading.current_thread() is not threading.main_thread(): yield; return
    prev: dict[int, Any] = {}
    for name in (("SIGINT", "SIGTERM", "SIGBREAK") if os.name == "nt" else ("SIGINT", "SIGTERM")):
        if (sig := getattr(signal, name, None)) is not None:
            with suppress(OSError, ValueError): prev[int(sig)] = signal.signal(sig, handler)
    try: yield
    finally:
        for sig, old in prev.items():
            with suppress(OSError, ValueError): signal.signal(sig, old)
class SupervisorLoop:
    """单实例 2s tick 守护主循环：排他锁、冷启动在途对账、优雅停机、节流原子心跳与诊断日志。"""
    def __init__(self, root: Path, config: supervisor_config.SupervisorConfig, *, now_fn: Callable[[], datetime] | None = None, sleep_fn: Callable[[float], None] | None = None, stop_check: Callable[[], bool] | None = None, on_startup: Callable[[datetime], None] | None = None, on_tick: Callable[[int, datetime], None] | None = None, lifetime: Callable | None = None, startup_context: Callable[[], AbstractContextManager[None]] | None = None, ops_max_bytes: int = DEFAULT_OPS_MAX_BYTES, install_signals: bool = True, expected_root_id: _FileId | None = None, is_pid_alive: Callable[[int], bool | str] | None = None, diff_provider: Callable[[Path], bytes] | None = None) -> None:
        self.root, self.config, self._now, self._sleep, self._stop_check = Path(root), config, (clock.utc_now if now_fn is None else now_fn), sleep_fn, stop_check
        self._on_startup, self._on_tick, self._install_signals, self._is_pid_alive, self._diff_provider = on_startup, on_tick, install_signals, (_default_is_pid_alive if is_pid_alive is None else is_pid_alive), (_default_worktree_diff if diff_provider is None else diff_provider)
        self.lock, self.ops_log = SupervisorLock(self.root, now_fn=self._now, expected_root_id=expected_root_id), OpsLog(self.root, max_bytes=ops_max_bytes)
        self._stop_cause: str | None = None; self._ticks = self._heartbeat_writes = 0; self._last_heartbeat_at: datetime | None = None; self._lifetime, self._startup_context = lifetime, startup_context
    def request_stop(self, signum: int = 0) -> None: self._stop_cause = "signal" if self._stop_cause is None else self._stop_cause
    def _stop_reason(self, max_ticks: int | None) -> str | None:
        if self._stop_cause is None: self._stop_cause = "stop_check" if (self._stop_check is not None and self._stop_check()) else ("max_ticks" if (max_ticks is not None and self._ticks >= max_ticks) else None)
        return self._stop_cause
    def _maybe_write_heartbeat(self, tick_at: datetime, pinned: _Pinned) -> bool:
        if self._last_heartbeat_at is not None and (tick_at - self._last_heartbeat_at).total_seconds() < self.config.heartbeat_s: return False
        payload = {"heartbeat_s": self.config.heartbeat_s, "pid": os.getpid(), "schema": HEARTBEAT_SCHEMA, "state": "running", "tick": self._ticks, "tick_s": self.config.tick_s, "updated_at": _format_iso(tick_at)}
        try: _write_atomic_pinned(pinned, HEARTBEAT_FILENAME, canonical_bytes(payload) + b"\n", "/run/supervisor/heartbeat.json", defer_sharing=True)
        except _HeartbeatSharingConflict: self.ops_log.append("warn", "supervisor.heartbeat_deferred", at=tick_at, data={"tick": self._ticks}, pinned=pinned); return False
        except OSError as exc: raise _err("/run/supervisor/heartbeat.json", f"heartbeat write failed: {exc}", "E_INTERNAL") from exc
        self._last_heartbeat_at, self._heartbeat_writes = tick_at, self._heartbeat_writes + 1; self.ops_log.append("info", "supervisor.heartbeat", at=tick_at, data={"tick": self._ticks}, pinned=pinned); return True
    def _wait_next_tick(self, max_ticks: int | None) -> None:
        if self._sleep is not None: self._sleep(float(self.config.tick_s)); return
        deadline = time.monotonic() + float(self.config.tick_s)
        while self._stop_reason(max_ticks) is None and (rem := deadline - time.monotonic()) > 0.0: time.sleep(min(rem, 0.05))
    def run(self, *, max_ticks: int | None = None) -> LoopSummary:
        if max_ticks is not None and (type(max_ticks) is not int or max_ticks < 1): raise _err("/max-ticks", "expected a positive integer")
        self._stop_cause, self._ticks, self._heartbeat_writes, self._last_heartbeat_at = None, 0, 0, None
        with _signal_guard(lambda sig, _f: self.request_stop(sig), self._install_signals), self.lock, (self._lifetime or nullcontext)():
            pinned, start_at = self.lock.verify_live(), self._now(); self.ops_log.append("info", "supervisor.started", at=start_at, data={"heartbeat_s": self.config.heartbeat_s, "pid": os.getpid(), "tick_s": self.config.tick_s}, pinned=pinned)
            with (self._startup_context or nullcontext)(): reconcile = _reconcile_startup(self.root, self._now, pinned, self.ops_log, self._is_pid_alive, self._diff_provider)
            if self._on_startup is not None: self._on_startup(start_at)
            while (reason := self._stop_reason(max_ticks)) is None:
                pinned, self._ticks, tick_at = self.lock.verify_live(), self._ticks + 1, self._now()
                if self._on_tick is not None: self._on_tick(self._ticks, tick_at)
                self._maybe_write_heartbeat(tick_at, pinned); self.ops_log.append("debug", "supervisor.tick", at=tick_at, data={"tick": self._ticks}, pinned=pinned)
                if (reason := self._stop_reason(max_ticks)) is not None: break
                self._wait_next_tick(max_ticks)
            stopped_by = reason or "signal"; self.ops_log.append("info", "supervisor.stopped", at=self._now(), data={"heartbeat_writes": self._heartbeat_writes, "reason": stopped_by, "ticks": self._ticks}, pinned=self.lock.verify_live()); return LoopSummary(self._ticks, self._heartbeat_writes, stopped_by, reconcile)
