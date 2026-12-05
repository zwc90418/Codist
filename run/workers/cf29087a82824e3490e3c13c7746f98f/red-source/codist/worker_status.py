"""Local progress files for one worker run, owned by one execution coordinator."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Callable

from .canonical import canonical_bytes

_STATUS = "status.json"
_STREAM = "stream.log"
_Marker = tuple[int, int]


if os.name == "nt":
    import ctypes
    import msvcrt
    from ctypes import wintypes

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                    wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    _kernel.CreateFileW.restype = wintypes.HANDLE
    _kernel.SetFileInformationByHandle.argtypes = (wintypes.HANDLE, ctypes.c_int,
                                                   wintypes.LPVOID, wintypes.DWORD)
    _kernel.SetFileInformationByHandle.restype = wintypes.BOOL
    _kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    _kernel.CloseHandle.restype = wintypes.BOOL

    _GENERIC_READ = 0x80000000
    _DELETE = 0x00010000
    _SHARE_READ_WRITE_DELETE = 0x07
    _OPEN_EXISTING = 3
    _FILE_RENAME_INFO_EX = 22
    _REPLACE_WITH_POSIX_SEMANTICS = 0x03

    class _RenameInfo(ctypes.Structure):
        _fields_ = [("Flags", wintypes.DWORD), ("RootDirectory", wintypes.HANDLE),
                    ("FileNameLength", wintypes.DWORD), ("FileName", wintypes.WCHAR * 1)]

    def _shared_handle(path: Path, access: int) -> int:
        handle = _kernel.CreateFileW(str(path), access, _SHARE_READ_WRITE_DELETE, None, _OPEN_EXISTING, 0, None)
        if handle == wintypes.HANDLE(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        return handle

    def _open_status(path: Path):
        handle = _shared_handle(path, _GENERIC_READ)
        try:
            descriptor = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except OSError:
            _kernel.CloseHandle(handle)
            raise
        return os.fdopen(descriptor, "rb")

    def _replace_status(source: Path, target: Path) -> None:
        """Keep already-open snapshot readers on the old file during replacement."""
        name = str(target.absolute()).encode("utf-16-le")
        name_offset = _RenameInfo.FileName.offset
        buffer_size = max(ctypes.sizeof(_RenameInfo), name_offset + len(name) + ctypes.sizeof(wintypes.WCHAR))
        buffer = ctypes.create_string_buffer(buffer_size)
        info = _RenameInfo.from_buffer(buffer)
        info.Flags = _REPLACE_WITH_POSIX_SEMANTICS
        info.FileNameLength = len(name)
        ctypes.memmove(ctypes.addressof(info) + name_offset, name, len(name))
        handle = _shared_handle(source, _DELETE)
        try:
            if not _kernel.SetFileInformationByHandle(handle, _FILE_RENAME_INFO_EX, buffer, buffer_size):
                raise ctypes.WinError(ctypes.get_last_error())
        finally:
            _kernel.CloseHandle(handle)
else:
    def _open_status(path: Path):
        return path.open("rb")

    _replace_status = os.replace


class Phase(StrEnum):
    STARTUP = "startup"
    EXECUTION = "execution"
    SELF_REVIEW = "self_review"
    FINALIZING = "finalizing"


class StatusInputError(ValueError):
    code = "E_FIELD_OUT_OF_RANGE"


@dataclass(frozen=True, slots=True)
class Status:
    run_id: str
    task_id: str
    worker_type: str
    channel: str
    model: str
    phase: Phase
    self_review_round: int
    started_at: str
    updated_at: str
    stream_bytes: int
    last_activity: str

    def __post_init__(self) -> None:
        try:
            object.__setattr__(self, "phase", Phase(self.phase))
        except ValueError as exc:
            raise StatusInputError("unknown worker phase") from exc
        for name in ("run_id", "task_id", "worker_type", "channel", "model"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise StatusInputError(f"{name} must be a non-empty string")
        for name in ("self_review_round", "stream_bytes"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise StatusInputError(f"{name} must be a non-negative integer")
        for name in ("started_at", "updated_at", "last_activity"):
            try:
                stamp = datetime.fromisoformat(getattr(self, name))
                if stamp.utcoffset() is None:
                    raise ValueError
            except (TypeError, ValueError) as exc:
                raise StatusInputError(f"{name} must be an offset-aware timestamp") from exc


def write_status(run_dir: Path, status: Status) -> None:
    """Publish an already validated snapshot in one same-directory replacement."""
    path = run_dir / _STATUS
    previous = _marker(path)
    payload = canonical_bytes(asdict(status))
    temporary = None
    try:
        with NamedTemporaryFile(dir=run_dir, prefix=f".{_STATUS}.", delete=False) as output:
            temporary = Path(output.name)
            output.write(payload)
        if previous is not None:
            _advance_mtime(temporary, previous[0])
        _replace_status(temporary, path)
    except BaseException:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise


def _read_snapshot(run_dir: Path) -> tuple[Status, _Marker]:
    try:
        with _open_status(run_dir / _STATUS) as source:
            payload = source.read()
            facts = os.fstat(source.fileno())
        return Status(**json.loads(payload)), _file_marker(facts)
    except (TypeError, UnicodeError, json.JSONDecodeError) as exc:
        raise StatusInputError("invalid status.json") from exc


def read_status(run_dir: Path) -> Status:
    """Query status once without opening or inspecting the transcript."""
    return _read_snapshot(run_dir)[0]


class WorkerRunStatus:
    """The caller serializes phase changes and feeds byte chunks as they arrive.

    Each run uses a fresh transcript. last_activity is the latest phase or
    output activity; the injected clock supplies offset-aware timestamps.
    """

    def __init__(self, run_dir: Path, *, run_id: str, task_id: str, worker_type: str,
                 channel: str, model: str, now: Callable[[], datetime]) -> None:
        self._run_dir = run_dir
        self._stream = run_dir / _STREAM
        self._now = now
        stamp = self._timestamp()
        self._status = Status(run_id, task_id, worker_type, channel, model,
                              Phase.STARTUP, 0, stamp, stamp, 0, stamp)
        run_dir.mkdir(parents=True, exist_ok=True)
        if (run_dir / _STATUS).exists():
            raise FileExistsError(run_dir / _STATUS)
        with self._stream.open("xb"):
            pass
        try:
            write_status(run_dir, self._status)
        except BaseException:
            self._stream.unlink()
            raise

    def _timestamp(self) -> str:
        stamp = self._now()
        if not isinstance(stamp, datetime) or stamp.utcoffset() is None:
            raise StatusInputError("clock must return an offset-aware datetime")
        return stamp.isoformat()

    def _publish(self, status: Status) -> None:
        write_status(self._run_dir, status)
        self._status = status

    def set_phase(self, phase: Phase, *, self_review_round: int | None = None) -> None:
        stamp = self._timestamp()
        self._publish(replace(
            self._status, phase=phase, updated_at=stamp, last_activity=stamp,
            self_review_round=self._status.self_review_round if self_review_round is None else self_review_round,
        ))

    def append(self, chunk: bytes) -> None:
        """Commit through the status watermark; undo uncommitted bytes on an I/O failure."""
        if not isinstance(chunk, bytes):
            raise StatusInputError("stream chunk must be bytes")
        if not chunk:
            return
        stamp = self._timestamp()
        previous_size = self._status.stream_bytes
        status = replace(self._status, stream_bytes=previous_size + len(chunk), updated_at=stamp, last_activity=stamp)
        attempted_write = False
        try:
            with self._stream.open("r+b", buffering=0) as output:
                if output.seek(0, os.SEEK_END) != previous_size:
                    raise OSError("worker transcript is not at the committed offset")
                attempted_write = True
                if output.write(chunk) != len(chunk):
                    raise OSError("short write to worker transcript")
            self._publish(status)
        except OSError:
            if attempted_write:
                os.truncate(self._stream, previous_size)
            raise


def _file_marker(facts: os.stat_result) -> _Marker:
    return facts.st_mtime_ns, facts.st_size


def _marker(path: Path) -> _Marker | None:
    try:
        return _file_marker(path.stat())
    except FileNotFoundError:
        return None


def _advance_mtime(path: Path, previous: int) -> None:
    """Separate rapid publications even when the OS clock has not ticked."""
    facts = path.stat()
    if facts.st_mtime_ns > previous:
        return
    for resolution in (100, 2_000_000_000):
        os.utime(path, ns=(facts.st_atime_ns, previous + resolution))
        if path.stat().st_mtime_ns > previous:
            return
    raise OSError("file system cannot advance the worker status mtime")


@dataclass(frozen=True, slots=True)
class WatchUpdate:
    status: Status | None
    appended: bytes


class StatusWatch:
    """Poll one append-only run; start at the end of any existing transcript.

    A poll returns at most the caller's max_bytes. An unread remainder is
    drained on subsequent polls even if no new bytes arrive in the meantime.
    """

    def __init__(self, run_dir: Path) -> None:
        self._run_dir = run_dir
        self._stream = run_dir / _STREAM
        self._status: Status | None = None
        self._status_marker: _Marker | None = None
        self._offset = 0
        self._emit_initial = False
        try:
            self._status, self._status_marker = _read_snapshot(run_dir)
        except FileNotFoundError:
            return
        self._offset = self._status.stream_bytes
        self._emit_initial = True

    def poll(self, *, max_bytes: int) -> WatchUpdate:
        if type(max_bytes) is not int or max_bytes <= 0:
            raise StatusInputError("max_bytes must be a positive integer")
        status = self._status
        status_marker = self._status_marker
        emit = self._emit_initial
        observed = _marker(self._run_dir / _STATUS)
        if observed is not None and observed != status_marker:
            status, status_marker = _read_snapshot(self._run_dir)
            emit = True
        if status is None:
            return WatchUpdate(None, b"")
        stream_marker = _marker(self._stream)
        committed = status.stream_bytes
        if stream_marker is None or not self._offset <= committed <= stream_marker[1]:
            raise OSError("worker transcript is missing or its committed size is inconsistent")
        appended = b""
        if committed > self._offset:
            amount = min(max_bytes, committed - self._offset)
            with self._stream.open("rb", buffering=0) as source:
                source.seek(self._offset)
                appended = source.read(amount)
            if len(appended) != amount:
                raise OSError("worker transcript changed during tail read")
        self._offset += len(appended)
        self._status_marker = status_marker
        self._status = status
        self._emit_initial = False
        return WatchUpdate(status if emit else None, appended)
