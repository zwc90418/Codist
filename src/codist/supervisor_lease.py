"""仓外督导租约存储、单会话单项目隔离、epoch 防伪与 capability.denied 账本留痕（REQ-180 / AC-206）。"""
from __future__ import annotations
import errno, hmac, json, os, re, secrets, stat, threading, time, weakref
from collections.abc import Callable, Iterator, Mapping
from contextlib import ExitStack, contextmanager, suppress
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal
from zoneinfo import ZoneInfo
from . import codes, ledger_core, ledger_store
from .canonical import canonical_bytes, sha256_hex
LEASE_SCHEMA, LEASE_FILENAME, RUNTIME_DIRNAME, RUNTIME_LOCK_NAME = "codist/supervisor-lease@1", "lease.json", "runtime", ".lease.lock"
LEASE_TZ, MAX_LEASE_BYTES, DEFAULT_LOCK_TIMEOUT_S = ZoneInfo("Asia/Shanghai"), 65536, 2.0
VALIDATOR_ACTOR, SCOPE_DRIFT, RANGE_ERROR = {"role": "validator", "id": "codist.supervisor"}, "E_SCOPE_DRIFT", "E_FIELD_OUT_OF_RANGE"
ENV_ROLE, ENV_SESSION, ENV_EPOCH, ENV_KEY, ENV_ACTOR = "CODIST_SUPERVISOR_ROLE", "CODIST_SUPERVISOR_SESSION_ID", "CODIST_SUPERVISOR_EPOCH", "CODIST_SUPERVISOR_LEASE_KEY", "CODIST_SUPERVISOR_ACTOR_ID"
ENV_KEYS = (ENV_ROLE, ENV_SESSION, ENV_EPOCH, ENV_KEY, ENV_ACTOR)
LEASE_FIELDS = frozenset({"schema", "project_id", "supervisor_pid", "session_id", "epoch", "lease_key", "updated_at"})
_PROJECT_ID_RE, _SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z"), re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@/-]{0,127}\Z")
_COMMAND_RE, _LEASE_KEY_RE = re.compile(r"^[a-z][a-z0-9_.-]{0,63}\Z"), re.compile(r"^[A-Za-z0-9._-]{16,256}\Z")
Category = Literal["business_reject", "input_error", "conflict", "system_error"]
_Pinned = tuple[Path, int | None]
_LOCKS_GUARD, _LOCKS = threading.Lock(), weakref.WeakValueDictionary()

@dataclass(frozen=True, slots=True)
class LeaseDenial:
    code: str; path: str; attempted_type: str; actor_role: str; actor_id: str; reason: str; kind: Category = "business_reject"
    def ledger_payload(self) -> dict[str, str]: return {"attempted_type": self.attempted_type, "actor_role": self.actor_role, "actor_id": self.actor_id, "reason": self.reason}

class LeaseError(ValueError):
    def __init__(self, code: str, path: str, detail: str, kind: Category = "business_reject", *, denial: LeaseDenial | None = None) -> None:
        self.code, self.path, self.detail, self.kind, self.denial = code, path, detail, kind, denial
        self.fix = codes.OTHER_CODES[code]["fix"] if code in codes.OTHER_CODES else (codes.CODES[code].fix if code in codes.CODES else "")
        super().__init__(f"{code}: {path}: {detail}")

@dataclass(frozen=True, slots=True)
class LeaseRecord:
    supervisor_pid: int; session_id: str; epoch: int; lease_key: str; project_id: str; updated_at: str; schema: str = LEASE_SCHEMA
    def __repr__(self) -> str: return f"LeaseRecord(project_id={self.project_id!r}, supervisor_pid={self.supervisor_pid!r}, session_id={self.session_id!r}, epoch={self.epoch!r}, lease_key='[redacted]', updated_at={self.updated_at!r})"
    def document(self) -> dict[str, Any]: return {"schema": self.schema, "project_id": self.project_id, "supervisor_pid": self.supervisor_pid, "session_id": self.session_id, "epoch": self.epoch, "lease_key": self.lease_key, "updated_at": self.updated_at}
    def public_view(self) -> dict[str, Any]: return {"schema": self.schema, "project_id": self.project_id, "supervisor_pid": self.supervisor_pid, "session_id": self.session_id, "epoch": self.epoch, "updated_at": self.updated_at}

@dataclass(frozen=True, slots=True)
class CallerIdentity:
    role: str; session_id: str | None = None; epoch: int | None = None; lease_key: str | None = None; actor_id: str | None = None
    def __repr__(self) -> str: return f"CallerIdentity(role={self.role!r}, session_id={self.session_id!r}, epoch={self.epoch!r}, lease_key={'[redacted]' if self.lease_key else None!r}, actor_id={self.actor_id!r})"

def prepare_owner_handoff(baseline: dict[str, str], pending: Mapping[str, str], replacements: Mapping[str, bytes],
                          read_fingerprint: Callable[[str], str]) -> dict[str, str] | None:
    """Prepare replacements, allowing replay after a partial owner transfer."""
    current = {path: read_fingerprint(path) for path in replacements}
    if any(value not in (baseline.get(path), pending.get(path)) for path, value in current.items()):
        return None
    baseline.update(current)
    return {path: "file:" + sha256_hex(raw) for path, raw in replacements.items()}

def confirm_owner_handoff(expected: dict[str, str], read_fingerprint: Callable[[str], str]) -> dict[str, str]:
    for path, fingerprint in expected.items():
        if read_fingerprint(path) != fingerprint:
            raise OSError(f"Failed to update protected file {path}")
    return expected
def _is_link_stat(st: os.stat_result) -> bool: return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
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
        if (attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT) or (bool(attrs & stat.FILE_ATTRIBUTE_DIRECTORY) != want_dir) or (single_link and not want_dir and nlinks > 1):
            _k32.CloseHandle(h); raise LeaseError(RANGE_ERROR, logical, "symlink, reparse point, or non-regular lease path rejected")
        return h
    @contextmanager
    def _pin_path(base: Path, parts: tuple[str, ...], *, create: bool, logical: str) -> Iterator[_Pinned | None]:
        with ExitStack() as stack:
            cur = Path(base)
            if create:
                try: cur.mkdir(parents=True, exist_ok=True)
                except OSError as exc: raise LeaseError(RANGE_ERROR, logical, f"cannot create lease base: {exc}", "system_error") from exc
            for idx, part in enumerate((None, *parts)):
                if part is not None:
                    cur = cur / part
                    if create:
                        with suppress(FileExistsError): cur.mkdir()
                try: h = _win_open(cur, 0x80000000, 0x03, 3, _FL_DIR, want_dir=True, single_link=False, logical=logical)
                except FileNotFoundError:
                    if not create: yield None; return
                    raise LeaseError(RANGE_ERROR, logical, f"lease directory missing: {part or base.name}") from None
                except LeaseError: raise
                except OSError as exc: raise LeaseError(RANGE_ERROR, logical, f"invalid lease directory: {exc}", "system_error") from exc
                stack.callback(_k32.CloseHandle, h)
            yield cur, None
    def _open_fd(pinned: _Pinned, name: str, mode: str, logical: str) -> int:
        a, sh, d, of, sl = {"read": (0x80000000, 0x07, 3, os.O_RDONLY | os.O_BINARY, False), "lock": (0xC0000000, 0x03, 4, os.O_RDWR | os.O_BINARY, True), "excl": (0x40000000, 0x03, 1, os.O_WRONLY | os.O_BINARY, True)}[mode]
        h = _win_open(pinned[0] / name, a, sh, d, 0, want_dir=False, single_link=sl, logical=logical)
        try: return msvcrt.open_osfhandle(h, of)
        except OSError: _k32.CloseHandle(h); raise
    def _replace_pinned(pinned: _Pinned, src: str, dst: str, logical: str) -> None:
        with suppress(FileNotFoundError): _k32.CloseHandle(_win_open(pinned[0] / dst, 0x80000000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical))
        nb, off = str((pinned[0] / dst).absolute()).encode("utf-16-le"), _RenameInfo.FileName.offset
        buf = ctypes.create_string_buffer(max(ctypes.sizeof(_RenameInfo), off + len(nb) + 2)); ri = _RenameInfo.from_buffer(buf)
        ri.Flags, ri.FileNameLength = 0x03, len(nb); ctypes.memmove(ctypes.addressof(ri) + off, nb, len(nb))
        for attempt in range(3):
            sh = _win_open(pinned[0] / src, 0x00010000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical)
            try: ok = bool(_k32.SetFileInformationByHandle(sh, 22, buf, len(buf))); err = None if ok else ctypes.WinError(ctypes.get_last_error())
            finally: _k32.CloseHandle(sh)
            if ok: return
            if err is None or getattr(err, "winerror", None) not in (32, 33) or attempt == 2: raise err if err is not None else OSError("rename failed")
            time.sleep(0.005)
    def _unlink_pinned(pinned: _Pinned, name: str) -> None:
        with suppress(OSError): (pinned[0] / name).unlink()
else:
    @contextmanager
    def _pin_path(base: Path, parts: tuple[str, ...], *, create: bool, logical: str) -> Iterator[_Pinned | None]:
        o_dir = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with ExitStack() as stack:
            cur = Path(base)
            if create:
                try: cur.mkdir(parents=True, exist_ok=True)
                except OSError as exc: raise LeaseError(RANGE_ERROR, logical, f"cannot create lease base: {exc}", "system_error") from exc
            try: dfd = os.open(cur, o_dir)
            except FileNotFoundError:
                if not create: yield None; return
                raise LeaseError(RANGE_ERROR, logical, "lease base directory not found") from None
            except OSError as exc: raise LeaseError(RANGE_ERROR, logical, f"symlink or invalid base dir: {exc}") from exc
            stack.callback(os.close, dfd)
            for part in parts:
                cur = cur / part
                if create:
                    with suppress(FileExistsError): os.mkdir(part, 0o700, dir_fd=dfd)
                try: dfd = os.open(part, o_dir, dir_fd=dfd)
                except FileNotFoundError:
                    if not create: yield None; return
                    raise LeaseError(RANGE_ERROR, logical, f"lease directory missing: {part}") from None
                except OSError as exc: raise LeaseError(RANGE_ERROR, logical, f"symlink or invalid lease dir: {exc}") from exc
                stack.callback(os.close, dfd)
            yield cur, dfd
    def _open_fd(pinned: _Pinned, name: str, mode: str, logical: str) -> int:
        flags = {"read": os.O_RDONLY | getattr(os, "O_NONBLOCK", 0), "lock": os.O_RDWR | os.O_CREAT, "excl": os.O_WRONLY | os.O_CREAT | os.O_EXCL}[mode] | getattr(os, "O_NOFOLLOW", 0)
        try: fd = os.open(name, flags, 0o600, dir_fd=pinned[1])
        except OSError as exc:
            if exc.errno in (errno.ELOOP, errno.EISDIR, errno.ENXIO): raise LeaseError(RANGE_ERROR, logical, "symlink or special lease file rejected") from exc
            raise
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or (mode != "read" and st.st_nlink > 1): os.close(fd); raise LeaseError(RANGE_ERROR, logical, "expected single-link regular lease file")
        return fd
    def _replace_pinned(pinned: _Pinned, src: str, dst: str, logical: str) -> None:
        with suppress(FileNotFoundError):
            st = os.stat(dst, dir_fd=pinned[1], follow_symlinks=False)
            if _is_link_stat(st) or not stat.S_ISREG(st.st_mode) or st.st_nlink > 1: raise LeaseError(RANGE_ERROR, logical, "expected single-link regular lease file")
        os.replace(src, dst, src_dir_fd=pinned[1], dst_dir_fd=pinned[1])
    def _unlink_pinned(pinned: _Pinned, name: str) -> None:
        with suppress(OSError): os.unlink(name, dir_fd=pinned[1])

def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    if len(result := dict(pairs)) != len(pairs): raise ValueError("duplicate JSON member")
    return result
def _check_aware(value: object, path: str = "/clock") -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None: raise LeaseError(RANGE_ERROR, path, "injected timezone-aware clock is required", "input_error")
    return value
def _check_iso(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip(): raise LeaseError(RANGE_ERROR, path, "expected ISO-8601 timestamp with timezone", "input_error")
    try: parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError as exc: raise LeaseError(RANGE_ERROR, path, "expected ISO-8601 timestamp with timezone", "input_error") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None: raise LeaseError(RANGE_ERROR, path, "timestamp must include timezone", "input_error")
    return value
def _check_pos_int(value: object, path: str) -> int:
    if type(value) is not int or value < 1: raise LeaseError(RANGE_ERROR, path, "expected a positive integer", "input_error")
    return value
def _check_session_id(value: object, path: str = "/lease/session_id") -> str:
    if not isinstance(value, str) or ".." in value or not _SESSION_ID_RE.fullmatch(value): raise LeaseError(RANGE_ERROR, path, "expected a safe non-empty session_id", "input_error")
    return value
def _check_lease_key(value: object, path: str = "/lease/lease_key") -> str:
    if not isinstance(value, str) or not _LEASE_KEY_RE.fullmatch(value): raise LeaseError(RANGE_ERROR, path, "lease_key must be a safe opaque token (>=16 ASCII chars)", "input_error")
    return value
def _check_project_id(value: object, path: str = "/lease/project_id") -> str:
    if not isinstance(value, str) or ".." in value or not _PROJECT_ID_RE.fullmatch(value): raise LeaseError(RANGE_ERROR, path, "expected a safe single-segment project_id", "input_error")
    return value
def _normalize_command(command: object) -> str:
    if not isinstance(command, str) or not _COMMAND_RE.fullmatch(command): raise LeaseError(RANGE_ERROR, "/command", "expected a safe supervisor command name", "input_error")
    return command if command.startswith("supervisor.") else f"supervisor.{command}"
def _safe_actor(role: object, actor_id: object, session_id: object) -> tuple[str, str]:
    r = role.strip() if isinstance(role, str) and role.strip() else "unknown"
    aid = actor_id.strip() if isinstance(actor_id, str) and actor_id.strip() else (session_id.strip() if isinstance(session_id, str) and session_id.strip() else r)
    return r[:64], aid[:128]
def _same_name(a: str, b: str) -> bool: return a.casefold() == b.casefold() if os.name == "nt" else a == b
def resolve_codist_home(codist_home: str | Path | None = None) -> Path:
    raw = str(codist_home) if codist_home is not None else os.environ.get("CODIST_HOME")
    if raw is not None:
        if not raw.strip(): raise LeaseError(RANGE_ERROR, "/codist_home", "CODIST_HOME must not be empty", "input_error")
        return Path(raw)
    return Path.home() / ".codist"

def project_slug(root: str | Path) -> str:
    resolved = Path(root).resolve()
    norm = str(resolved).replace("\\", "/")
    if os.name == "nt": norm = norm.casefold()
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", resolved.name).strip(".-")[:32] or "project"
    return f"{stem}-{sha256_hex(norm.encode('utf-8'))[:16]}"

def caller_from_env(env: Mapping[str, str] | None = None) -> CallerIdentity | None:
    source = os.environ if env is None else env
    if not any(k in source for k in ENV_KEYS): return None
    raw_role, raw_sess, raw_epoch, raw_key, raw_actor = (source.get(k) for k in ENV_KEYS)
    role = raw_role.strip() if isinstance(raw_role, str) and raw_role.strip() else ("supervisor" if any(v is not None for v in (raw_sess, raw_epoch, raw_key)) else "unknown")
    epoch = None if raw_epoch is None else (int(s) if (s := raw_epoch.strip()).isascii() and s.isdigit() and int(s) >= 1 else -1)
    return CallerIdentity(role, raw_sess.strip() if isinstance(raw_sess, str) and raw_sess.strip() else None, epoch, raw_key if isinstance(raw_key, str) and raw_key else None, raw_actor.strip() if isinstance(raw_actor, str) and raw_actor.strip() else None)

def _parse_lease(raw: bytes, logical: str, *, expected_project: str | None = None) -> LeaseRecord:
    if len(raw) > MAX_LEASE_BYTES: raise LeaseError(RANGE_ERROR, logical, f"lease file exceeds {MAX_LEASE_BYTES} bytes")
    try: data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
    except (UnicodeError, ValueError, RecursionError) as exc: raise LeaseError(RANGE_ERROR, logical, f"corrupt lease.json: {exc}") from exc
    if not isinstance(data, dict) or set(data) != LEASE_FIELDS or data.get("schema") != LEASE_SCHEMA:
        raise LeaseError(RANGE_ERROR, logical, "invalid lease.json schema or fields")
    proj = _check_project_id(data["project_id"], f"{logical}/project_id")
    if expected_project is not None and not _same_name(proj, expected_project): raise LeaseError(RANGE_ERROR, logical, f"lease project_id mismatch ({proj!r} != {expected_project!r})")
    return LeaseRecord(_check_pos_int(data["supervisor_pid"], f"{logical}/supervisor_pid"), _check_session_id(data["session_id"], f"{logical}/session_id"), _check_pos_int(data["epoch"], f"{logical}/epoch"), _check_lease_key(data["lease_key"], f"{logical}/lease_key"), proj, _check_iso(data["updated_at"], f"{logical}/updated_at"), LEASE_SCHEMA)

def _read_pinned_bytes(pinned: _Pinned, name: str, logical: str) -> bytes | None:
    try: fd = _open_fd(pinned, name, "read", logical)
    except FileNotFoundError: return None
    except LeaseError: raise
    except OSError as exc: raise LeaseError(RANGE_ERROR, logical, f"cannot read lease file: {exc}", "system_error") from exc
    with os.fdopen(fd, "rb") as handle: data = handle.read(MAX_LEASE_BYTES + 1)
    if len(data) > MAX_LEASE_BYTES: raise LeaseError(RANGE_ERROR, logical, f"lease file exceeds {MAX_LEASE_BYTES} bytes")
    return data

def _write_pinned_atomic(pinned: _Pinned, name: str, doc: Mapping[str, Any], logical: str) -> None:
    raw, tmp = canonical_bytes(dict(doc)) + b"\n", f".{name}.{os.getpid()}.{secrets.token_hex(4)}.tmp"
    fd = _open_fd(pinned, tmp, "excl", logical)
    try:
        with os.fdopen(fd, "wb") as handle: handle.write(raw); handle.flush(); os.fsync(handle.fileno())
        _replace_pinned(pinned, tmp, name, logical)
    except BaseException:
        _unlink_pinned(pinned, tmp); raise

def record_capability_denied(root: str | Path, denial: LeaseDenial, *, now: datetime | Callable[[], datetime], obj: Mapping[str, Any] | None = None, ledger: ledger_store.Ledger | None = None) -> dict[str, Any] | None:
    """经 ledger_store 追加 capability.denied 留痕；尽力而为，绝不掩盖主拒绝、绝不写 lease_key。"""
    at = (lambda: _check_aware(now(), "/now").astimezone(LEASE_TZ).isoformat()) if callable(now) else _check_aware(now, "/now").astimezone(LEASE_TZ).isoformat()
    kind, oid = (obj.get("kind"), obj.get("id")) if isinstance(obj, Mapping) else (None, None)
    audit_obj = {"kind": kind if isinstance(kind, str) and kind in ledger_core.OBJECT_KINDS else "system", "id": oid if isinstance(oid, str) and oid.strip() else "supervisor"}
    store = ledger or ledger_store.Ledger(root)
    try:
        if store._owns_lock():
            stamp = None if store.monotonic_writes() else (at() if callable(at) else at)
            return store.append("capability.denied", VALIDATOR_ACTOR, audit_obj, denial.ledger_payload(), at=stamp, locked=True)
        return store.append_planned("capability.denied", VALIDATOR_ACTOR, audit_obj, denial.ledger_payload(), planned_at=at)
    except (ledger_core.LedgerError, OSError): return None

class LeaseStore:
    """仓外 $CODIST_HOME/runtime/<项目>/lease.json 的原子存储、跨项目会话隔离与防伪核验。"""
    def __init__(self, root: str | Path, *, codist_home: str | Path | None = None, project_id: str | None = None, now_fn: Callable[[], datetime] | None = None, key_fn: Callable[[], str] | None = None, lock_timeout_s: float = DEFAULT_LOCK_TIMEOUT_S) -> None:
        raw_root = Path(root)
        try:
            st = raw_root.lstat()
            if _is_link_stat(st) or not stat.S_ISDIR(st.st_mode): raise LeaseError(RANGE_ERROR, "/root", "project root must be a real directory (no symlinks)")
            self.root = raw_root.resolve()
        except FileNotFoundError: raise LeaseError(RANGE_ERROR, "/root", "project root does not exist", "input_error") from None
        except LeaseError: raise
        except OSError as exc: raise LeaseError(RANGE_ERROR, "/root", f"cannot inspect project root: {exc}", "system_error") from exc
        self._home_override, self._clock = codist_home, now_fn
        self._key_fn = (lambda: secrets.token_hex(32)) if key_fn is None else key_fn
        self._project_id = project_slug(self.root) if project_id is None else _check_project_id(project_id)
        self._lock_timeout_s = max(0.0, float(lock_timeout_s))
    @property
    def home(self) -> Path: return resolve_codist_home(self._home_override)
    @property
    def runtime_root(self) -> Path: return self.home / RUNTIME_DIRNAME
    @property
    def project_id(self) -> str: return self._project_id
    @property
    def path(self) -> Path: return self.runtime_root / self._project_id / LEASE_FILENAME
    def _assert_outside_repo(self, target: Path | None = None) -> None:
        cand, p_abs = Path(os.path.abspath(self.runtime_root if target is None else target)), Path(os.path.abspath(self.root))
        for probe in (cand, cand.resolve()):
            if probe == p_abs or probe.is_relative_to(p_abs) or p_abs.is_relative_to(probe):
                raise LeaseError(RANGE_ERROR, "/lease", "lease storage must reside outside the project worktree under $CODIST_HOME/runtime")
    def has_lease_for_cli(self) -> bool:
        try:
            for probe in (self.home, self.runtime_root, self.runtime_root / self._project_id):
                try: st = probe.lstat()
                except FileNotFoundError: return False
                if _is_link_stat(st) or not stat.S_ISDIR(st.st_mode): return True
            try: (self.runtime_root / self._project_id / LEASE_FILENAME).lstat(); return True
            except FileNotFoundError: return False
        except OSError: return True
    @contextmanager
    def _runtime_locked(self) -> Iterator[_Pinned]:
        self._assert_outside_repo(); key = Path(os.path.abspath(self.runtime_root))
        with _LOCKS_GUARD:
            if (tlock := _LOCKS.get(key)) is None: tlock = threading.Lock(); _LOCKS[key] = tlock
        if not tlock.acquire(timeout=self._lock_timeout_s): raise LeaseError(RANGE_ERROR, "/runtime/.lease.lock", "runtime lease lock unavailable", "conflict")
        try:
            with _pin_path(self.home, (RUNTIME_DIRNAME,), create=True, logical="/runtime") as pinned:
                assert pinned is not None; self._assert_outside_repo(pinned[0])
                try: fd = _open_fd(pinned, RUNTIME_LOCK_NAME, "lock", "/runtime/.lease.lock")
                except LeaseError: raise
                except OSError as exc: raise LeaseError(RANGE_ERROR, "/runtime/.lease.lock", str(exc), "system_error") from exc
                with os.fdopen(fd, "r+b") as handle:
                    locked, deadline = False, time.monotonic() + self._lock_timeout_s
                    while not locked:
                        try:
                            if os.name == "nt": handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                            else: import fcntl; fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                            locked = True
                        except OSError as exc:
                            if time.monotonic() >= deadline: raise LeaseError(RANGE_ERROR, "/runtime/.lease.lock", "runtime lease lock busy", "conflict") from exc
                            time.sleep(0.01)
                    try: yield pinned
                    finally:
                        with suppress(OSError):
                            if locked and os.name == "nt": handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                            elif locked: import fcntl; fcntl.flock(handle, fcntl.LOCK_UN)
        finally: tlock.release()
    def _scan_other_leases(self, runtime_dir: Path) -> dict[str, LeaseRecord]:
        found: dict[str, LeaseRecord] = {}
        try: names = sorted(os.listdir(runtime_dir))
        except OSError as exc: raise LeaseError(RANGE_ERROR, "/runtime", f"cannot scan runtime leases: {exc}", "system_error") from exc
        for name in names:
            if name == RUNTIME_LOCK_NAME or _same_name(name, self._project_id): continue
            st = (runtime_dir / name).lstat()
            if _is_link_stat(st): raise LeaseError(RANGE_ERROR, f"/runtime/{name}", "symlink or reparse point rejected in runtime dir")
            if not stat.S_ISDIR(st.st_mode): continue
            with _pin_path(self.home, (RUNTIME_DIRNAME, name), create=False, logical=f"/runtime/{name}") as sub:
                if sub is not None and (raw := _read_pinned_bytes(sub, LEASE_FILENAME, f"/runtime/{name}/{LEASE_FILENAME}")) is not None:
                    found[name] = _parse_lease(raw, f"/runtime/{name}/{LEASE_FILENAME}", expected_project=name)
        return found
    def active_leases(self) -> dict[str, LeaseRecord]:
        self._assert_outside_repo()
        with _pin_path(self.home, (RUNTIME_DIRNAME,), create=False, logical="/runtime") as rpin:
            if rpin is None: return {}
            leases = self._scan_other_leases(rpin[0])
            if (mine := self.read()) is not None: leases[self._project_id] = mine
            return dict(sorted(leases.items()))
    def read(self) -> LeaseRecord | None:
        self._assert_outside_repo(); logical = f"/runtime/{self._project_id}/{LEASE_FILENAME}"
        with _pin_path(self.home, (RUNTIME_DIRNAME, self._project_id), create=False, logical=logical) as pinned:
            if pinned is None: return None
            self._assert_outside_repo(pinned[0])
            return None if (raw := _read_pinned_bytes(pinned, LEASE_FILENAME, logical)) is None else _parse_lease(raw, logical, expected_project=self._project_id)
    def _commit(self, session_id: str, *, supervisor_pid: int | None, expected_epoch: int | None, now: datetime | None, require_existing: bool, actor_role: str, command: str, current_lease_key: str | None = None, takeover: bool = False) -> LeaseRecord:
        attempted = _normalize_command(command); role, aid = _safe_actor(actor_role, session_id, session_id)
        if role != "supervisor":
            denial = LeaseDenial(SCOPE_DRIFT, "/lease/role", attempted, role, aid, f"role {role!r} is not allowed to invoke {attempted}")
            raise LeaseError(SCOPE_DRIFT, "/lease/role", denial.reason, "business_reject", denial=denial)
        sess = _check_session_id(session_id)
        moment = _check_aware(now if now is not None else (self._clock() if self._clock is not None else None), "/now").astimezone(LEASE_TZ)
        logical = f"/runtime/{self._project_id}/{LEASE_FILENAME}"
        with self._runtime_locked() as rpin:
            for other_id, other in self._scan_other_leases(rpin[0]).items():
                if other.session_id == sess:
                    denial = LeaseDenial(RANGE_ERROR, "/lease/session_id", attempted, role, sess, f"session {sess!r} is already bound to project {other_id}")
                    raise LeaseError(RANGE_ERROR, "/lease/session_id", denial.reason, "business_reject", denial=denial)
            with _pin_path(self.home, (RUNTIME_DIRNAME, self._project_id), create=True, logical=logical) as pdir:
                assert pdir is not None; self._assert_outside_repo(pdir[0])
                existing_raw = _read_pinned_bytes(pdir, LEASE_FILENAME, logical)
                existing = None if existing_raw is None else _parse_lease(existing_raw, logical, expected_project=self._project_id)
                if not require_existing and existing is not None:
                    denial = LeaseDenial(SCOPE_DRIFT, "/lease", attempted, role, sess, "active supervisor lease already exists; use rotate/handover to transfer session", "conflict")
                    raise LeaseError(SCOPE_DRIFT, "/lease", denial.reason, "conflict", denial=denial)
                if require_existing and existing is None:
                    denial = LeaseDenial(SCOPE_DRIFT, "/lease", attempted, role, sess, "no active supervisor lease to rotate")
                    raise LeaseError(SCOPE_DRIFT, "/lease", denial.reason, "business_reject", denial=denial)
                cur_epoch = 0 if existing is None else existing.epoch
                if require_existing and not takeover and expected_epoch is None:
                    denial = LeaseDenial(SCOPE_DRIFT, "/lease/epoch", attempted, role, sess, "rotate requires expected_epoch matching active lease")
                    raise LeaseError(SCOPE_DRIFT, "/lease/epoch", denial.reason, "business_reject", denial=denial)
                if expected_epoch is not None and (type(expected_epoch) is not int or expected_epoch != cur_epoch):
                    denial = LeaseDenial(SCOPE_DRIFT, "/lease/epoch", attempted, role, sess, f"stale or mismatched epoch (expected {expected_epoch}, active {cur_epoch})", "conflict")
                    raise LeaseError(SCOPE_DRIFT, "/lease/epoch", denial.reason, "conflict", denial=denial)
                if require_existing and existing is not None and current_lease_key is not None and not hmac.compare_digest(current_lease_key, existing.lease_key):
                    denial = LeaseDenial(SCOPE_DRIFT, "/lease/lease_key", attempted, role, sess, "invalid current lease_key for rotation")
                    raise LeaseError(SCOPE_DRIFT, "/lease/lease_key", denial.reason, "business_reject", denial=denial)
                pid = (existing.supervisor_pid if existing is not None else os.getpid()) if supervisor_pid is None else _check_pos_int(supervisor_pid, "/lease/supervisor_pid")
                new_key = _check_lease_key(self._key_fn())
                if existing is not None and hmac.compare_digest(new_key, existing.lease_key): raise LeaseError(RANGE_ERROR, "/lease/lease_key", "rotated lease_key must differ from previous lease_key", "conflict")
                record = LeaseRecord(pid, sess, cur_epoch + 1, new_key, self._project_id, moment.isoformat(), LEASE_SCHEMA)
                _write_pinned_atomic(pdir, LEASE_FILENAME, record.document(), logical); return record
    def bind(self, session_id: str, *, supervisor_pid: int | None = None, expected_epoch: int | None = None, now: datetime | None = None, actor_role: str = "supervisor") -> LeaseRecord:
        return self._commit(session_id, supervisor_pid=supervisor_pid, expected_epoch=expected_epoch, now=now, require_existing=False, actor_role=actor_role, command="lease.bind")
    def rotate(self, to_session: str, *, expected_epoch: int | None = None, supervisor_pid: int | None = None, now: datetime | None = None, actor_role: str = "supervisor", current_lease_key: str | None = None, takeover: bool = False) -> LeaseRecord:
        return self._commit(to_session, supervisor_pid=supervisor_pid, expected_epoch=expected_epoch, now=now, require_existing=True, actor_role=actor_role, command="lease.rotate", current_lease_key=current_lease_key, takeover=takeover)
    def verify(self, caller: CallerIdentity | None, *, command: str) -> LeaseRecord:
        attempted = _normalize_command(command)
        def deny(reason: str, role: str, actor_id: str) -> LeaseError:
            return LeaseError(SCOPE_DRIFT, "/lease", reason, "business_reject", denial=LeaseDenial(SCOPE_DRIFT, "/lease", attempted, role, actor_id, reason))
        if caller is None: raise deny("missing supervisor lease credentials", "unknown", "anonymous")
        role, aid = _safe_actor(caller.role, caller.actor_id, caller.session_id)
        if role != "supervisor": raise deny(f"role {role!r} is not allowed to invoke {attempted}", role, aid)
        if (lease := self.read()) is None: raise deny("no active supervisor lease bound for project", role, aid)
        if not isinstance(caller.lease_key, str) or not caller.lease_key: raise deny("missing lease_key", role, aid)
        if not isinstance(caller.session_id, str) or caller.session_id != lease.session_id: raise deny("session_id does not match active supervisor lease", role, aid)
        if type(caller.epoch) is not int or caller.epoch != lease.epoch: raise deny(f"stale or mismatched epoch (got {caller.epoch}, active {lease.epoch})", role, aid)
        if not hmac.compare_digest(caller.lease_key, lease.lease_key): raise deny("invalid lease_key", role, aid)
        return lease
