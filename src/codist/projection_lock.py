"""OS-confirmed stable cross-process projection lock domain (R-30)."""

from __future__ import annotations

import errno
import os
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .canonical import sha256_hex
from .ledger_core import LedgerBusy

_SIDECAR_LOCKS: dict[str, tuple[threading.RLock, list[int]]] = {}
_SIDECAR_GUARD = threading.Lock()
_SIDECAR_DELAYS = (0.01, 0.02, 0.05, 0.05, 0.1, 0.1, 0.2, 0.2, 0.25, 0.25, 0.5, 0.5)


def _windows_user_profile_dir() -> Path:
    """Query the OS user profile directory from the process token (immune to env overrides)."""
    import ctypes
    import ctypes.wintypes as wt

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
    userenv = ctypes.WinDLL("userenv", use_last_error=True)

    kernel32.GetCurrentProcess.restype = wt.HANDLE
    kernel32.CloseHandle.argtypes = [wt.HANDLE]
    kernel32.CloseHandle.restype = wt.BOOL
    advapi32.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
    advapi32.OpenProcessToken.restype = wt.BOOL
    userenv.GetUserProfileDirectoryW.argtypes = [wt.HANDLE, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
    userenv.GetUserProfileDirectoryW.restype = wt.BOOL

    token_query = 0x0008
    token = wt.HANDLE()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(), token_query, ctypes.byref(token)):
        raise OSError(ctypes.get_last_error(), "OpenProcessToken failed")
    try:
        size = wt.DWORD(0)
        userenv.GetUserProfileDirectoryW(token, None, ctypes.byref(size))
        if size.value == 0:
            raise OSError(ctypes.get_last_error(), "GetUserProfileDirectoryW size query failed")
        buf = ctypes.create_unicode_buffer(size.value)
        if not userenv.GetUserProfileDirectoryW(token, buf, ctypes.byref(size)) or not buf.value:
            raise OSError(ctypes.get_last_error(), "GetUserProfileDirectoryW failed")
        return Path(buf.value)
    finally:
        kernel32.CloseHandle(token)


def _posix_user_cache_dir() -> Path:
    """Query the OS user home directory via real UID passwd entry (immune to env overrides)."""
    import pwd

    uid = os.getuid()
    try:
        home = pwd.getpwuid(uid).pw_dir
    except KeyError:
        return Path("/var/tmp") / f"codist-locks-{uid}"
    if home and Path(home).is_absolute():
        return Path(home) / ".cache" / "codist" / "locks"
    return Path("/var/tmp") / f"codist-locks-{uid}"


def lock_dir_root() -> Path:
    """Stable OS-confirmed user lock directory independent of env vars (LOCALAPPDATA/XDG/HOME/TEMP)."""
    if os.name == "nt":
        return _windows_user_profile_dir() / "AppData" / "Local" / "codist" / "locks"
    return _posix_user_cache_dir()


def lock_file_for(lock_path: Path) -> Path:
    digest = sha256_hex(os.path.normcase(str(lock_path.resolve())).encode("utf-8"))[:32]
    return lock_dir_root() / f"codist-sidecar-{digest}.lock"


def _thread_lock_entry(norm_key: str) -> tuple[threading.RLock, list[int]]:
    with _SIDECAR_GUARD:
        entry = _SIDECAR_LOCKS.get(norm_key)
        if entry is None:
            entry = (threading.RLock(), [0])
            _SIDECAR_LOCKS[norm_key] = entry
        return entry


@contextmanager
def sidecar_lock(lock_path: Path) -> Iterator[None]:
    """Serialize projection updates across threads and processes using an OS-confirmed lock domain."""
    resolved = lock_path.resolve()
    tlock, depth = _thread_lock_entry(os.path.normcase(str(resolved)))
    with tlock:
        if depth[0] > 0:
            depth[0] += 1
            try:
                yield
            finally:
                depth[0] -= 1
            return
        host_lock = lock_file_for(resolved)
        host_lock.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(host_lock, os.O_RDWR | os.O_CREAT, 0o644)
        msvcrt = __import__("msvcrt") if os.name == "nt" else None
        fcntl = None if os.name == "nt" else __import__("fcntl")
        acquired = False
        try:
            if os.fstat(fd).st_size == 0:
                os.write(fd, b"\0")
            os.lseek(fd, 0, os.SEEK_SET)
            for delay in (*_SIDECAR_DELAYS, None):
                try:
                    if msvcrt is not None:
                        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    else:
                        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError as exc:
                    if exc.errno not in (errno.EAGAIN, errno.EACCES, errno.EDEADLK):
                        raise
                    if delay is None:
                        raise LedgerBusy(f"投影锁 {resolved.name} 被占用") from exc
                    time.sleep(delay)
            acquired, depth[0] = True, 1
            yield
        finally:
            if acquired:
                depth[0] = 0
                os.lseek(fd, 0, os.SEEK_SET)
                if msvcrt is not None:
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
