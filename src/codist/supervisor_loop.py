"""机器督导单实例守护循环、节流原子心跳、ops.jsonl 轮转与流式日志查询。"""
from __future__ import annotations
import errno, json, os, secrets, signal, stat, struct, threading, time
from collections.abc import Callable, Iterator, Mapping
from contextlib import ExitStack, contextmanager, suppress
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO
from . import agents_config, clock, supervisor_config
from .canonical import canonical_bytes

SUPERVISOR_DIR, HEARTBEAT_SCHEMA = Path("run") / "supervisor", "codist/supervisor-heartbeat@1"
LOCK_FILENAME, HEARTBEAT_FILENAME, OPS_FILENAME, OPS_BACKUP_FILENAME = "supervisor.lock", "heartbeat.json", "ops.jsonl", "ops.jsonl.1"
DEFAULT_OPS_MAX_BYTES, LOG_LEVELS, _LOCK_OFFSET, _TAIL_CHUNK_BYTES = 2 * 1024 * 1024, ("debug", "info", "warn", "error"), 4096, 65536
_Pinned = tuple[Path, int | None, int | None, int | None]
_FileId = tuple[int, int]
class SupervisorLoopError(ValueError):
    def __init__(self, code: str, path: str, message: str) -> None:
        self.code, self.path, self.message = code, path, message
        super().__init__(f"{code}: {path}: {message}")
class SupervisorAlreadyRunningError(SupervisorLoopError):
    def __init__(self, lock_name: str = LOCK_FILENAME) -> None:
        super().__init__("E_SUPERVISOR_ALREADY_RUNNING", "/run/supervisor/supervisor.lock", f"another supervisor instance holds {lock_name}")
class _HeartbeatSharingConflict(OSError): pass
@dataclass(frozen=True, slots=True)
class LoopSummary:
    ticks: int
    heartbeat_writes: int
    stopped_by: str
def _err(path: str, msg: str, code: str = "E_FIELD_OUT_OF_RANGE") -> SupervisorLoopError: return SupervisorLoopError(code, path, msg)
def _is_replace_sharing_error(exc: OSError) -> bool: return isinstance(exc, _HeartbeatSharingConflict) or getattr(exc, "winerror", None) in (32, 33)
if os.name == "nt":
    import ctypes, msvcrt
    from ctypes import wintypes
    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    for _fn, _at, _rt in (
        ("CreateFileW", (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE), wintypes.HANDLE),
        ("GetFileInformationByHandle", (wintypes.HANDLE, wintypes.LPVOID), wintypes.BOOL),
        ("SetFileInformationByHandle", (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD), wintypes.BOOL),
        ("CloseHandle", (wintypes.HANDLE,), wintypes.BOOL),
    ): getattr(_k32, _fn).argtypes, getattr(_k32, _fn).restype = _at, _rt
    _INVALID, _FL_DIR, _FL_NOREPARSE = wintypes.HANDLE(-1).value, 0x02000000, 0x00200000
    _WIN_MODES = {"lock": (0xC0000000, 0x03, 4, os.O_RDWR | os.O_BINARY), "append": (0x00100004, 0x07, 4, os.O_WRONLY | os.O_APPEND | os.O_BINARY), "read": (0x80000000, 0x07, 3, os.O_RDONLY | os.O_BINARY)}
    class _RenameInfo(ctypes.Structure):
        _fields_ = [("Flags", wintypes.DWORD), ("RootDirectory", wintypes.HANDLE), ("FileNameLength", wintypes.DWORD), ("FileName", wintypes.WCHAR * 1)]
    def _win_open_info(path: Path, access: int, share: int, disp: int, flags: int, *, want_dir: bool, single_link: bool, logical: str) -> tuple[int, _FileId]:
        h = _k32.CreateFileW(str(path), access, share, None, disp, flags | _FL_NOREPARSE, None)
        if h == _INVALID: raise ctypes.WinError(ctypes.get_last_error())
        buf = ctypes.create_string_buffer(52)
        if not _k32.GetFileInformationByHandle(h, buf): e = ctypes.get_last_error(); _k32.CloseHandle(h); raise ctypes.WinError(e)
        attrs, vol, nlinks, idx_hi, idx_lo = struct.unpack_from("<I", buf, 0)[0], struct.unpack_from("<I", buf, 28)[0], struct.unpack_from("<I", buf, 40)[0], struct.unpack_from("<I", buf, 44)[0], struct.unpack_from("<I", buf, 48)[0]
        if (attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT) or (bool(attrs & stat.FILE_ATTRIBUTE_DIRECTORY) != want_dir): _k32.CloseHandle(h); raise _err(logical, "symlink or reparse point is not allowed")
        if single_link and not want_dir and nlinks > 1: _k32.CloseHandle(h); raise _err(logical, "hard-linked file is not allowed")
        return h, (vol, (idx_hi << 32) | idx_lo)
    @contextmanager
    def _pin_root_handle(raw: Path) -> Iterator[tuple[Path, _FileId]]:
        try: h, fid = _win_open_info(raw, 0x80000000, 0x03, 3, _FL_DIR, want_dir=True, single_link=False, logical="/project")
        except FileNotFoundError: raise _err("/project", "expected an existing project directory") from None
        except OSError as exc: raise _err("/project", f"invalid project root: {exc}") from exc
        try: yield raw.resolve(), fid
        finally: _k32.CloseHandle(h)
    @contextmanager
    def _pin_dir(root: Path, *, create: bool, expected_root_id: _FileId | None = None) -> Iterator[_Pinned | None]:
        with ExitStack() as stack:
            cur = Path(root)
            for idx, part in enumerate((None, "run", "supervisor")):
                if part is not None:
                    cur = cur / part
                    if create:
                        try: cur.mkdir(exist_ok=True)
                        except OSError as exc: raise _err("/run/supervisor", f"invalid dir: {exc}") from exc
                try: h, fid = _win_open_info(cur, 0x80000000, 0x03, 3, _FL_DIR, want_dir=True, single_link=False, logical="/project" if idx == 0 else "/run/supervisor")
                except FileNotFoundError:
                    if not create and idx > 0: yield None; return
                    raise _err("/run/supervisor", "directory not found")
                stack.callback(_k32.CloseHandle, h)
                if idx == 0 and expected_root_id is not None and fid != expected_root_id: raise _err("/project", "project root identity changed")
            yield cur, None, None, None
    def _open_file_fd(pinned: _Pinned, name: str, mode: str, logical: str) -> int:
        a, sh, d, of = _WIN_MODES[mode]
        h, _ = _win_open_info(pinned[0] / name, a, sh, d, 0, want_dir=False, single_link=(mode != "read"), logical=logical)
        try: return msvcrt.open_osfhandle(h, of)
        except OSError: _k32.CloseHandle(h); raise
    def _rotate_file(pinned: _Pinned, src_name: str, dst_name: str, logical: str) -> None:
        with suppress(FileNotFoundError): _k32.CloseHandle(_win_open_info(pinned[0] / dst_name, 0x80000000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical)[0])
        nb, off = str((pinned[0] / dst_name).absolute()).encode("utf-16-le"), _RenameInfo.FileName.offset
        buf = ctypes.create_string_buffer(max(ctypes.sizeof(_RenameInfo), off + len(nb) + 2))
        ri = _RenameInfo.from_buffer(buf); ri.Flags, ri.FileNameLength = 0x03, len(nb)
        ctypes.memmove(ctypes.addressof(ri) + off, nb, len(nb))
        for attempt in range(3):
            sh, _ = _win_open_info(pinned[0] / src_name, 0x00010000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical)
            try:
                if _k32.SetFileInformationByHandle(sh, 22, buf, len(buf)): return
                err = ctypes.WinError(ctypes.get_last_error())
            finally: _k32.CloseHandle(sh)
            if not _is_replace_sharing_error(err) or attempt == 2: raise err
            time.sleep(0.005)
else:
    @contextmanager
    def _pin_root_handle(raw: Path) -> Iterator[tuple[Path, _FileId]]:
        o_dir = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try: rfd = os.open(raw, o_dir)
        except FileNotFoundError: raise _err("/project", "expected an existing project directory") from None
        except OSError as exc: raise _err("/project", f"project root symlink or invalid dir: {exc}") from exc
        try: st = os.fstat(rfd); yield raw.resolve(), (st.st_dev, st.st_ino)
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
                stack.callback(os.close, dfd)
                if part == "run": run_dfd = dfd
            yield cur, dfd, run_dfd, root_dfd
    def _open_file_fd(pinned: _Pinned, name: str, mode: str, logical: str) -> int:
        flags = {"lock": os.O_RDWR | os.O_CREAT, "append": os.O_WRONLY | os.O_CREAT | os.O_APPEND, "read": os.O_RDONLY}[mode]
        try: fd = os.open(name, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), 0o600, dir_fd=pinned[1])
        except OSError as exc:
            if exc.errno in (errno.ELOOP, errno.EISDIR, errno.ENXIO): raise _err(logical, "symlink or special file is not allowed") from exc
            raise
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or (mode != "read" and st.st_nlink > 1): os.close(fd); raise _err(logical, "expected single-link regular file")
        return fd
    def _rotate_file(pinned: _Pinned, src_name: str, dst_name: str, logical: str) -> None:
        with suppress(FileNotFoundError):
            st = os.stat(dst_name, dir_fd=pinned[1], follow_symlinks=False)
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode) or st.st_nlink > 1: raise _err(logical, "expected single-link regular file")
        os.replace(src_name, dst_name, src_dir_fd=pinned[1], dst_dir_fd=pinned[1])
@contextmanager
def pin_project_root(project: str, root: Path | None) -> Iterator[tuple[Path, _FileId]]:
    raw = (Path(project) if project != "current" else root) if (project != "current" or root is not None) else agents_config.project_root(project, None)
    assert raw is not None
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
    sup_dir, dfd, _, _ = pinned
    tmp, kw = f".{filename}.{os.getpid()}.{secrets.token_hex(4)}.tmp", ({"dir_fd": dfd} if dfd is not None else {})
    src: str | Path = tmp if dfd is not None else (sup_dir / tmp)
    fd = os.open(src, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0), 0o600, **kw)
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
    else:
        import fcntl
        fcntl.flock(fd, (fcntl.LOCK_EX | fcntl.LOCK_NB) if acquire else fcntl.LOCK_UN)
def _is_lock_contention(exc: OSError) -> bool:
    if os.name == "nt": return exc.errno in (errno.EACCES, errno.EDEADLK, errno.EAGAIN) or getattr(exc, "winerror", None) in (32, 33)
    return exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES)
class SupervisorLock:
    """操作系统级单实例排他锁：Windows 钉住不共享删除目录句柄，POSIX 持有目录 fd 并核验三级身份。"""
    def __init__(self, root: Path, *, now_fn: Callable[[], datetime] | None = None, expected_root_id: _FileId | None = None) -> None:
        self.root, self.path = Path(root), Path(root) / SUPERVISOR_DIR / LOCK_FILENAME
        self._now, self._expected_root_id = (clock.utc_now if now_fn is None else now_fn), expected_root_id
        self._fd, self._stack, self.pinned = None, None, None
    def verify_live(self) -> _Pinned:
        if self._fd is None or self.pinned is None: raise _err("/run/supervisor/supervisor.lock", "lock not held", "E_INTERNAL")
        _, dfd, run_dfd, root_dfd = self.pinned
        if dfd is not None and run_dfd is not None and root_dfd is not None:
            try:
                for held_fd, name, parent_dfd in ((run_dfd, "run", root_dfd), (dfd, "supervisor", run_dfd), (self._fd, LOCK_FILENAME, dfd)):
                    s1, s2 = os.fstat(held_fd), os.stat(name, dir_fd=parent_dfd, follow_symlinks=False)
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
            os.lseek(fd, 0, os.SEEK_SET); os.ftruncate(fd, 0)
            os.write(fd, canonical_bytes({"pid": os.getpid(), "started_at": _format_iso(self._now())}) + b"\n"); os.fsync(fd)
        except BaseException:
            self._fd = self._stack = self.pinned = None
            if locked and fd is not None:
                with suppress(OSError): _flock_op(fd, acquire=False)
            if fd is not None: os.close(fd)
            stack.close(); raise
    def release(self) -> None:
        fd, stack = self._fd, self._stack
        self._fd = self._stack = self.pinned = None
        try:
            if fd is not None:
                try:
                    with suppress(OSError): _flock_op(fd, acquire=False)
                finally: os.close(fd)
        finally:
            if stack is not None: stack.close()
    def __enter__(self) -> SupervisorLock: self.acquire(); return self
    def __exit__(self, *exc: object) -> None: self.release()
def _tail_bytes_fitting(pinned: _Pinned, filename: str, max_bytes: int, logical: str) -> bytes:
    with os.fdopen(_open_file_fd(pinned, filename, "read", logical), "rb") as handle:
        size = handle.seek(0, os.SEEK_END)
        if size == 0: return b""
        read_len = min(size, max_bytes + 1); handle.seek(size - read_len); buf = handle.read(read_len)
        if size > max_bytes:
            if (nl := buf.find(b"\n")) < 0: return b""
            buf = buf[nl + 1:]
        return b"" if (end := buf.rfind(b"\n")) < 0 else buf[:end + 1]
class OpsLog:
    """run/supervisor/ops.jsonl 稳定键序写入与单份 .1 自动轮转。"""
    def __init__(self, root: Path, *, max_bytes: int = DEFAULT_OPS_MAX_BYTES) -> None:
        if type(max_bytes) is not int or max_bytes < 1: raise _err("/ops_max_bytes", "expected a positive integer")
        self.root, self.max_bytes = Path(root), max_bytes
        self.path, self.backup_path = self.root / SUPERVISOR_DIR / OPS_FILENAME, self.root / SUPERVISOR_DIR / OPS_BACKUP_FILENAME
    def _trim_backup_if_oversized(self, pin: _Pinned) -> None:
        try: bfd = _open_file_fd(pin, OPS_BACKUP_FILENAME, "read", "/run/supervisor/ops.jsonl.1")
        except FileNotFoundError: return
        try: bsize = os.fstat(bfd).st_size
        finally: os.close(bfd)
        if bsize > self.max_bytes:
            _write_atomic_pinned(pin, OPS_BACKUP_FILENAME, _tail_bytes_fitting(pin, OPS_BACKUP_FILENAME, self.max_bytes, "/run/supervisor/ops.jsonl.1"), "/run/supervisor/ops.jsonl.1")
    def append(self, level: str, event: str, *, at: datetime, data: Mapping[str, Any] | None = None, pinned: _Pinned | None = None) -> dict[str, Any]:
        if level not in LOG_LEVELS: raise _err("/level", f"unknown log level {level!r}")
        entry: dict[str, Any] = {"at": _format_iso(at), "event": event, "level": level} | ({"data": dict(data)} if data else {})
        line = canonical_bytes(entry) + b"\n"
        if len(line) > self.max_bytes:
            entry = {"at": entry["at"], "event": event, "level": level, "truncated": True}
            line = canonical_bytes(entry) + b"\n"
            if len(line) > self.max_bytes: raise _err("/ops_max_bytes", "single log entry exceeds max_bytes")
        with ExitStack() as stack:
            pin = pinned if pinned is not None else stack.enter_context(_pin_dir(self.root, create=True)); assert pin is not None
            fd = _open_file_fd(pin, OPS_FILENAME, "append", "/run/supervisor/ops.jsonl"); size = os.fstat(fd).st_size
            if size > self.max_bytes:
                os.close(fd); trimmed = _tail_bytes_fitting(pin, OPS_FILENAME, self.max_bytes, "/run/supervisor/ops.jsonl")
                _rotate_file(pin, OPS_FILENAME, OPS_BACKUP_FILENAME, "/run/supervisor/ops.jsonl.1")
                _write_atomic_pinned(pin, OPS_BACKUP_FILENAME, trimmed, "/run/supervisor/ops.jsonl.1")
                _write_atomic_pinned(pin, OPS_FILENAME, line, "/run/supervisor/ops.jsonl"); return entry
            if size > 0 and size + len(line) > self.max_bytes:
                os.close(fd); _rotate_file(pin, OPS_FILENAME, OPS_BACKUP_FILENAME, "/run/supervisor/ops.jsonl.1")
                fd = _open_file_fd(pin, OPS_FILENAME, "append", "/run/supervisor/ops.jsonl")
            with os.fdopen(fd, "ab") as handle: handle.write(line); handle.flush(); os.fsync(handle.fileno())
            self._trim_backup_if_oversized(pin)
        return entry
def _iter_handle_lines_reverse(handle: BinaryIO, chunk_size: int = _TAIL_CHUNK_BYTES) -> Iterator[bytes]:
    pos, carry = handle.seek(0, os.SEEK_END), b""
    while pos > 0:
        sz = min(pos, chunk_size); pos -= sz; handle.seek(pos)
        parts = (handle.read(sz) + carry).split(b"\n"); carry = parts[0]
        yield from (raw for raw in reversed(parts[1:]) if raw)
    if carry: yield carry
def _match_record(raw: bytes, level: str | None, since_dt: datetime | None) -> dict[str, Any] | None:
    try:
        rec = json.loads(raw.decode("utf-8"))
        if not isinstance(rec, dict) or (level is not None and rec.get("level") != level): return None
        return None if since_dt is not None and parse_iso_aware(rec.get("at"), "/at") < since_dt else rec
    except (UnicodeError, ValueError, SupervisorLoopError): return None
def _open_log_pair(pinned: _Pinned) -> list[int]:
    for attempt in range(4):
        cur_fd = cur_id = bak_fd = bak_id = None
        try:
            with suppress(FileNotFoundError):
                cur_fd = _open_file_fd(pinned, OPS_FILENAME, "read", "/run/supervisor/ops.jsonl")
                st = os.fstat(cur_fd); cur_id = (st.st_dev, st.st_ino)
            with suppress(FileNotFoundError):
                bak_fd = _open_file_fd(pinned, OPS_BACKUP_FILENAME, "read", "/run/supervisor/ops.jsonl.1")
                st = os.fstat(bak_fd); bak_id = (st.st_dev, st.st_ino)
            if cur_id is not None and bak_id == cur_id and attempt < 3:
                for fd in (cur_fd, bak_fd):
                    if fd is not None: os.close(fd)
                continue
            if cur_id is not None and bak_id == cur_id and bak_fd is not None: os.close(bak_fd); bak_fd = None
            return [fd for fd in (cur_fd, bak_fd) if fd is not None]
        except BaseException:
            for fd in (cur_fd, bak_fd):
                if fd is not None: os.close(fd)
            raise
    return []
def read_heartbeat(root: Path) -> dict[str, Any] | None:
    with _pin_dir(Path(root), create=False) as pinned:
        if pinned is None: return None
        try: fd = _open_file_fd(pinned, HEARTBEAT_FILENAME, "read", "/run/supervisor/heartbeat.json")
        except FileNotFoundError: return None
        with os.fdopen(fd, "rb") as handle:
            data = json.loads(handle.read().decode("utf-8"))
            return data if isinstance(data, dict) else None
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
        finally:
            for fd in fds: os.close(fd)
    return matched[::-1]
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
    """单实例 2s tick 守护主循环：排他锁、优雅停机、节流原子心跳与诊断日志。"""
    def __init__(
        self, root: Path, config: supervisor_config.SupervisorConfig, *,
        now_fn: Callable[[], datetime] | None = None, sleep_fn: Callable[[float], None] | None = None,
        stop_check: Callable[[], bool] | None = None, on_startup: Callable[[datetime], None] | None = None,
        on_tick: Callable[[int, datetime], None] | None = None, ops_max_bytes: int = DEFAULT_OPS_MAX_BYTES,
        install_signals: bool = True, expected_root_id: _FileId | None = None,
    ) -> None:
        self.root, self.config = Path(root), config
        self._now, self._sleep, self._stop_check = (clock.utc_now if now_fn is None else now_fn), sleep_fn, stop_check
        self._on_startup, self._on_tick, self._install_signals = on_startup, on_tick, install_signals
        self.lock = SupervisorLock(self.root, now_fn=self._now, expected_root_id=expected_root_id)
        self.ops_log = OpsLog(self.root, max_bytes=ops_max_bytes)
        self._stop_cause: str | None = None; self._ticks = self._heartbeat_writes = 0; self._last_heartbeat_at: datetime | None = None
    def request_stop(self, signum: int = 0) -> None:
        del signum
        if self._stop_cause is None: self._stop_cause = "signal"
    def _stop_reason(self, max_ticks: int | None) -> str | None:
        if self._stop_cause is not None: return self._stop_cause
        if self._stop_check is not None and self._stop_check(): self._stop_cause = "stop_check"
        elif max_ticks is not None and self._ticks >= max_ticks: self._stop_cause = "max_ticks"
        return self._stop_cause
    def _maybe_write_heartbeat(self, tick_at: datetime, pinned: _Pinned) -> bool:
        if self._last_heartbeat_at is not None and (tick_at - self._last_heartbeat_at).total_seconds() < self.config.heartbeat_s: return False
        payload = {"heartbeat_s": self.config.heartbeat_s, "pid": os.getpid(), "schema": HEARTBEAT_SCHEMA,
                   "state": "running", "tick": self._ticks, "tick_s": self.config.tick_s, "updated_at": _format_iso(tick_at)}
        try: _write_atomic_pinned(pinned, HEARTBEAT_FILENAME, canonical_bytes(payload) + b"\n", "/run/supervisor/heartbeat.json", defer_sharing=True)
        except _HeartbeatSharingConflict:
            self.ops_log.append("warn", "supervisor.heartbeat_deferred", at=tick_at, data={"tick": self._ticks}, pinned=pinned); return False
        except OSError as exc: raise _err("/run/supervisor/heartbeat.json", f"heartbeat write failed: {exc}", "E_INTERNAL") from exc
        self._last_heartbeat_at, self._heartbeat_writes = tick_at, self._heartbeat_writes + 1
        self.ops_log.append("info", "supervisor.heartbeat", at=tick_at, data={"tick": self._ticks}, pinned=pinned); return True
    def _wait_next_tick(self, max_ticks: int | None) -> None:
        if self._sleep is not None: self._sleep(float(self.config.tick_s)); return
        deadline = time.monotonic() + float(self.config.tick_s)
        while self._stop_reason(max_ticks) is None and (rem := deadline - time.monotonic()) > 0.0: time.sleep(min(rem, 0.05))
    def run(self, *, max_ticks: int | None = None) -> LoopSummary:
        if max_ticks is not None and (type(max_ticks) is not int or max_ticks < 1): raise _err("/max-ticks", "expected a positive integer")
        self._stop_cause, self._ticks, self._heartbeat_writes, self._last_heartbeat_at = None, 0, 0, None
        with _signal_guard(lambda sig, _f: self.request_stop(sig), self._install_signals), self.lock:
            pinned, start_at = self.lock.verify_live(), self._now()
            self.ops_log.append("info", "supervisor.started", at=start_at, data={"heartbeat_s": self.config.heartbeat_s, "pid": os.getpid(), "tick_s": self.config.tick_s}, pinned=pinned)
            if self._on_startup is not None: self._on_startup(start_at)
            while (reason := self._stop_reason(max_ticks)) is None:
                pinned, self._ticks, tick_at = self.lock.verify_live(), self._ticks + 1, self._now()
                if self._on_tick is not None: self._on_tick(self._ticks, tick_at)
                self._maybe_write_heartbeat(tick_at, pinned)
                self.ops_log.append("debug", "supervisor.tick", at=tick_at, data={"tick": self._ticks}, pinned=pinned)
                if (reason := self._stop_reason(max_ticks)) is not None: break
                self._wait_next_tick(max_ticks)
            stopped_by = reason or "signal"
            self.ops_log.append("info", "supervisor.stopped", at=self._now(), data={"heartbeat_writes": self._heartbeat_writes, "reason": stopped_by, "ticks": self._ticks}, pinned=self.lock.verify_live())
            return LoopSummary(self._ticks, self._heartbeat_writes, stopped_by)
