"""停机与阶段简报按日期归档 IO 模块（REQ-177 / AC-203）。"""
from __future__ import annotations

import errno, os, re, stat, threading, time, weakref
from collections.abc import Callable, Mapping, Sequence
from contextlib import ExitStack, contextmanager, suppress
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator, Literal
from zoneinfo import ZoneInfo

from . import codes, gate_adjudication, supervisor_budget, supervisor_queue
from .canonical import sha256_hex

BRIEFS_DIR, BRIEF_TZ = Path("dispatch") / "briefs", ZoneInfo("Asia/Shanghai")
MAX_BRIEF_LINES, MAX_DAILY_BRIEFS, MAX_REASON_CHARS = 30, 999, 120
TRIGGERS: tuple[str, ...] = ("breaker", "blocked", "queue_empty", "stage_close")
Category = Literal["business_reject", "input_error", "conflict", "system_error"]
_PinnedDir = tuple[Path, int | None]

_PRIVATE_KEY_BLOCK = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----")
_PRIVATE_KEY_HEADER = re.compile(r"-----(?:BEGIN|END) [A-Z ]*PRIVATE KEY-----")
_AUTH_BEARER = re.compile(r"Authorization:\s*Bearer\s+\S+", re.IGNORECASE)
_BARE_BEARER = re.compile(r"\bBearer\s+(?!<redacted)\S+", re.IGNORECASE)
_DRIVE_PATH = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/][^\s\"'`<>|;；，,）)\]]*")
_DRIVE_ROOT = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]")
_UNC_PATH = re.compile(r"\\\\[A-Za-z0-9._-]+\\[^\s\"'`<>|;；，,）)\]]*")
_UNC_ROOT = re.compile(r"\\\\[A-Za-z0-9._-]+\\")
_POSIX_ABS = re.compile(r"(?<![A-Za-z0-9_.-])/(?:mnt|home|Users|var|opt|tmp|etc|root|srv|usr)/[^\s\"'`<>|;；，,）)\]]*")
_POSIX_ROOT = re.compile(r"(?<![A-Za-z0-9_.-])/(?:mnt|home|Users|var|opt|tmp|etc|root|srv|usr)/")
_HOST_DESKTOP = re.compile(r"\bDESKTOP-[A-Za-z0-9-]+\b")
_HOST_LOCAL = re.compile(r"\b[A-Za-z0-9][A-Za-z0-9-]*\.(?:local|lan|internal)\b", re.IGNORECASE)
_CREDENTIAL = re.compile(
    r"(?<![A-Za-z0-9_])(?P<key>password|passwd|token|secret|api_key|apikey|access_key|auth_token|client_secret)"
    r"(?P<quote>[\"']?)(?P<sep>\s*[:=])", re.IGNORECASE,
)
_TERMINATORS = frozenset(" \t\r\n&,)]};#`；，。）】")
_PLACEHOLDER_VALUES = frozenset({"", "set", "unset", "***", "…", "..."})
_PLACEHOLDER_TYPES = frozenset({"bytes", "str", "int", "float", "bool", "dict", "list", "Any", "Path", "None"})
_VAR_DOLLAR = re.compile(r"\$(?:\{[A-Za-z_][A-Za-z0-9_]*\}|[A-Za-z_][A-Za-z0-9_]*)\Z")
_VAR_PERCENT = re.compile(r"%[^%]*%\Z")
_SCAN_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    ("E_PORT_SECRET", _AUTH_BEARER, "bearer credential (value not echoed)"), ("E_PORT_SECRET", _BARE_BEARER, "bearer token (value not echoed)"),
    ("E_PORT_SECRET", _PRIVATE_KEY_HEADER, "private key block"), ("E_PORT_PATH", _DRIVE_ROOT, "drive or absolute path"),
    ("E_PORT_PATH", _UNC_ROOT, "UNC path"), ("E_PORT_PATH", _POSIX_ROOT, "POSIX absolute path"),
    ("E_PORT_HOSTNAME", _HOST_DESKTOP, "hostname"), ("E_PORT_HOSTNAME", _HOST_LOCAL, "hostname"),
)
_CODE_PRIORITY = {"E_PORT_SECRET": 0, "E_PORT_PATH": 1, "E_PORT_HOSTNAME": 2}
_DECISION_EVENTS = frozenset({"finding.adjudicated", "proposal.decided", "review.waived", "operator.override", "grant.recorded", "grant.issued", "task.skipped", "task.blocked", "task.unblocked", "task.repairing", "escalation.raised"})
_DELEGATED_SIGN_EVENTS = frozenset({"arch.registered", "milestones.confirmed", "drawing.validated", "prd.registered", "prd.resigned"})

class BriefError(ValueError):
    def __init__(self, code: str, path: str, detail: str, kind: Category = "business_reject") -> None:
        self.code, self.path, self.detail, self.kind = code, path, detail, kind
        self.fix = codes.OTHER_CODES[code]["fix"] if code in codes.OTHER_CODES else ""
        super().__init__(f"{code}: {path}: {detail}")

@dataclass(frozen=True, slots=True)
class BriefDecision: seq: int; event_type: str; reason: str; target: str | None = None
@dataclass(frozen=True, slots=True)
class BriefIntent: trigger: str; status: str; next_step: str; registered_at: str; detail: str = ""; extra_decisions: tuple[BriefDecision, ...] = ()
@dataclass(frozen=True, slots=True)
class BriefContext:
    closed_drawings: tuple[str, ...] = (); accepted_tasks: tuple[str, ...] = ()
    active_drawing: str | None = None; pending_drawings: tuple[str, ...] = (); decisions: tuple[BriefDecision, ...] = ()
    gate_todos: tuple[dict[str, Any], ...] = (); gate_escalations: tuple[dict[str, Any], ...] = ()
    rubric_calibrations: tuple[dict[str, Any], ...] = ()
@dataclass(frozen=True, slots=True)
class BriefReceipt: path: str; date: str; sequence: int; trigger: str; line_count: int; sha256: str; at: str

def _check_aware(value: object, path: str = "/clock") -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise BriefError("E_FIELD_OUT_OF_RANGE", path, "injected timezone-aware clock is required", "input_error")
    return value
def _parse_iso(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip(): return None
    try: parsed = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw)
    except ValueError: return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None
def _to_terminator(line: str, index: int) -> int:
    while index < len(line) and line[index] not in _TERMINATORS: index += 1
    return index


def _credential_span(line: str, start: int) -> tuple[int, int, str] | None:
    index = start
    while index < len(line) and line[index] in " \t": index += 1
    if index >= len(line): return None
    char = line[index]
    if char in "\"'":
        if (close := line.find(char, index + 1)) == -1: return index, len(line), line[index + 1:]
        end = _to_terminator(line, close + 1); return index, end, line[index + 1:close] + line[close + 1:end]
    for opener, closer in (("<", ">"), ("{", "}"), ("%", "%")):
        if char == opener:
            close = line.find(closer, index + 1); end = _to_terminator(line, close + 1 if close != -1 else index)
            return index, end, line[index:end]
    if char == "$":
        if index + 1 < len(line) and line[index + 1] == "{":
            close = line.find("}", index + 2); end = _to_terminator(line, close + 1 if close != -1 else index)
        else:
            end = index + 1
            while end < len(line) and (line[end].isalnum() or line[end] == "_"): end += 1
            end = _to_terminator(line, end)
        return index, end, line[index:end]
    end = _to_terminator(line, index); return index, end, line[index:end]


def _is_placeholder(value: str) -> bool:
    return (value in _PLACEHOLDER_VALUES or value in _PLACEHOLDER_TYPES
            or re.fullmatch(r"<[^<>]*>", value) is not None or re.fullmatch(r"\{[^{}]*\}", value) is not None
            or _VAR_DOLLAR.fullmatch(value) is not None or _VAR_PERCENT.fullmatch(value) is not None)


def _redact_credentials_line(line: str) -> str:
    out, pos = [], 0
    for match in _CREDENTIAL.finditer(line):
        if match.start() < pos or (span := _credential_span(line, match.end())) is None: continue
        if _is_placeholder(span[2]): continue
        out.extend((line[pos:match.start()], "<redacted-secret>")); pos = span[1]
    return line if pos == 0 else "".join((*out, line[pos:]))


def sanitize_text(text: str) -> str:
    """脱敏凭据、token、私钥、本机绝对路径与主机名，保留可读上下文。"""
    cleaned = _BARE_BEARER.sub("<redacted-secret>", _AUTH_BEARER.sub("<redacted-secret>", _PRIVATE_KEY_HEADER.sub("<redacted-secret>", _PRIVATE_KEY_BLOCK.sub("<redacted-secret>", text))))
    cleaned = "\n".join(_redact_credentials_line(line) for line in cleaned.splitlines())
    for pat, repl in ((_UNC_PATH, "<redacted-path>"), (_UNC_ROOT, "<redacted-path>"), (_DRIVE_PATH, "<redacted-path>"), (_DRIVE_ROOT, "<redacted-path>"), (_POSIX_ABS, "<redacted-path>"), (_POSIX_ROOT, "<redacted-path>"), (_HOST_DESKTOP, "<redacted-host>"), (_HOST_LOCAL, "<redacted-host>")):
        cleaned = pat.sub(repl, cleaned)
    return cleaned

def scan_portable(text: str) -> list[tuple[str, int, str]]:
    """终盘扫描：发现任何残留凭据、路径或主机名即返回命中清单（绝不回显敏感值）。"""
    findings: list[tuple[str, int, str]] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        matched: set[str] = set()
        for code, pattern, detail in _SCAN_RULES:
            if code not in matched and pattern.search(line): matched.add(code); findings.append((code, line_no, detail))
        if "E_PORT_SECRET" not in matched:
            for match in _CREDENTIAL.finditer(line):
                if (span := _credential_span(line, match.end())) is not None and not _is_placeholder(span[2]):
                    findings.append(("E_PORT_SECRET", line_no, "plaintext credential (value not echoed)")); break
    return findings

def assert_portable(text: str, *, logical: str = "/brief") -> None:
    """fail-closed 终盘门禁：任何敏感残留即拒写并报对应 E_PORT_* 码。"""
    if not (hits := scan_portable(text)): return
    hits.sort(key=lambda item: (_CODE_PRIORITY.get(item[0], 99), item[1]))
    code, line_no, detail = hits[0]
    raise BriefError(code, logical, f"line {line_no}: {detail}", "business_reject")

def _single_line(value: str, *, sanitize: bool, max_chars: int = 200) -> str:
    flat = " ".join(value.replace("\r", "\n").split())
    if sanitize: flat = " ".join(sanitize_text(flat).split())
    return flat if len(flat) <= max_chars else flat[: max_chars - 1].rstrip() + "…"

def _extract_reason(event: Mapping[str, Any]) -> str:
    payload = event.get("payload") if isinstance(event.get("payload"), Mapping) else {}
    for key in ("reason", "rationale", "summary", "decision", "verdict", "authorization", "capability_ref"):
        if isinstance(val := payload.get(key), str) and val.strip(): return val.strip()
    if isinstance(conf := payload.get("confirmation"), Mapping):
        for key in ("reason", "capability_ref"):
            if isinstance(val := conf.get(key), str) and val.strip(): return val.strip()
    return str(event.get("type") or "decision")

def _is_delegated_sign(event: Mapping[str, Any]) -> bool:
    if event.get("type") not in _DELEGATED_SIGN_EVENTS: return False
    payload = event.get("payload") if isinstance(event.get("payload"), Mapping) else {}
    conf = payload.get("confirmation") if isinstance(payload.get("confirmation"), Mapping) else {}
    return payload.get("confirmed_by") == "supervisor" or conf.get("by") == "supervisor" or bool(payload.get("capability_ref") or conf.get("capability_ref"))


def extract_context(
    events: Sequence[Mapping[str, Any]], *, pending_drawings: Sequence[str] = (),
    active_drawing: str | None = None, at: datetime | None = None,
) -> BriefContext:
    """从账本事件与队列快照确定性提取简报五项所需的只读上下文。"""
    cutoff = None if at is None else _check_aware(at)
    filtered = [ev for ev in events if cutoff is None or ((m := _parse_iso(ev.get("at"))) is not None and m <= cutoff)]
    facts = supervisor_queue.drawing_facts(filtered)  # type: ignore[arg-type]
    accepted, decisions = set(), []
    for ev in filtered:
        etype, payload = ev.get("type"), ev.get("payload") if isinstance(ev.get("payload"), Mapping) else {}
        obj = ev.get("object") if isinstance(ev.get("object"), Mapping) else {}
        if etype == "task.accepted":
            tid = obj.get("id") if isinstance(obj.get("id"), str) else (
                f"{payload.get('drawing_id')}/{payload.get('task_id')}" if payload.get("drawing_id") and payload.get("task_id") else None
            )
            if tid: accepted.add(tid)
        if (etype in _DECISION_EVENTS or _is_delegated_sign(ev)) and type(seq := ev.get("seq")) is int and seq >= 1:
            decisions.append(BriefDecision(seq, str(etype), _extract_reason(ev), obj.get("id") if isinstance(obj.get("id"), str) else None))
    decisions.sort(key=lambda item: (item.seq, item.event_type))
    resolved_active = active_drawing if active_drawing is not None else (facts.active.drawing_id if facts.active is not None else None)
    gate_todos = tuple(gate_adjudication.gate_wrong_todos(filtered, at=cutoff))
    gate_escalations = tuple(gate_adjudication.brief_escalations(filtered, at=cutoff))
    calibrations = tuple(gate_adjudication.rubric_calibrations(filtered, at=cutoff))
    return BriefContext(
        tuple(sorted(facts.closed.keys())), tuple(sorted(accepted)), resolved_active,
        tuple(str(i) for i in pending_drawings if str(i).strip()), tuple(decisions),
        gate_todos, gate_escalations, calibrations,
    )


def render_brief(intent: BriefIntent, context: BriefContext, *, at: datetime, sanitize: bool = True) -> str:
    """渲染单次 ≤30 行五项正文简报并执行不可绕过的终盘脱敏扫描。"""
    moment = _check_aware(at).astimezone(BRIEF_TZ)
    if intent.trigger not in TRIGGERS:
        raise BriefError("E_FIELD_OUT_OF_RANGE", "/trigger", f"unknown brief trigger {intent.trigger!r}", "input_error")
    day, stamp = moment.strftime("%Y-%m-%d"), moment.isoformat(timespec="seconds")
    clean = lambda text, limit=200: _single_line(text, sanitize=sanitize, max_chars=limit)
    closed_text = "、".join(clean(d, 40) for d in context.closed_drawings) if context.closed_drawings else "无"
    acc_preview = "、".join(clean(t, 40) for t in context.accepted_tasks[:5]) + (f" 等 {len(context.accepted_tasks)} 项" if len(context.accepted_tasks) > 5 else "")
    acc_part = f"{len(context.accepted_tasks)} 项（{acc_preview}）" if context.accepted_tasks else "0 项"
    active_text = clean(context.active_drawing, 40) if context.active_drawing else "无"
    pending_text = "、".join(clean(d, 40) for d in context.pending_drawings) if context.pending_drawings else "无"
    status_line = clean(intent.status, 180) + (f"; {clean(intent.detail, 120)}" if intent.detail else "")
    adj_items = (
        *(BriefDecision(max(e["adjudication_seqs"]), "gate.escalation", f"升级：{e['code']} gate_wrong 累计 {e['count']} 次 (owner={e['owner']} due={e['due']})", e["code"]) for e in context.gate_escalations),
        *(BriefDecision(t["adjudication_seq"], "gate.todo", f"待办：{t['code']} owner={t['owner']} due={t['due']} {t['reason']}", t["artifact_ref"]) for t in context.gate_todos),
        *(BriefDecision(c["adjudication_seq"], "rubric.calibration", f"校准：{c['code']} review_wrong {c['reason']}", c["artifact_ref"]) for c in context.rubric_calibrations),
    )
    ordered = sorted({(i.seq, i.event_type): i for i in (*context.decisions, *intent.extra_decisions, *adj_items)}.values(), key=lambda i: (0 if i.event_type == "gate.escalation" else 1, i.seq, i.event_type))
    header = [
        f"# 督导简报 {day}（{stamp}）", f"- 触发类型：{intent.trigger}",
        f"- 1. 当期完成：图纸 {len(context.closed_drawings)} 张（{closed_text}）；accepted 任务 {acc_part}",
        f"- 2. 队列进度：激活 {active_text}；待建 {len(context.pending_drawings)} 张（{pending_text}）",
    ]
    tail = [f"- 4. 当前运行状态：{status_line}", f"- 5. 下一步：{clean(intent.next_step, 200)}"]
    if not ordered: body = ["- 3. 代裁决与代签：无"]
    else:
        max_detail = MAX_BRIEF_LINES - len(header) - len(tail) - 1
        shown, omitted = (ordered, 0) if len(ordered) <= max_detail else (ordered[: max_detail - 1], len(ordered) - (max_detail - 1))
        body = ["- 3. 代裁决与代签（按 seq 升序）：", *[f"  - seq={i.seq} [{clean(i.event_type, 32)}{f'/{clean(i.target, 48)}' if i.target else ''}] {clean(i.reason, MAX_REASON_CHARS)}" for i in shown]]
        if omitted: body.append(f"  - ...（其余 {omitted} 项按 seq 省略，详见账本）")
    lines = [*header, *body, *tail]
    if len(lines) > MAX_BRIEF_LINES: raise BriefError("E_FIELD_OUT_OF_RANGE", "/brief", f"rendered brief exceeds {MAX_BRIEF_LINES} lines")
    rendered = "\n".join(lines) + "\n"; assert_portable(rendered, logical="/brief"); return rendered


def _is_link_stat(st: os.stat_result) -> bool:
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


if os.name == "nt":
    import ctypes, msvcrt
    from ctypes import wintypes

    _k32, _DW, _HD, _LP, _BL = ctypes.WinDLL("kernel32", use_last_error=True), wintypes.DWORD, wintypes.HANDLE, wintypes.LPVOID, wintypes.BOOL
    for _fn, _at, _rt in (("CreateFileW", (wintypes.LPCWSTR, _DW, _DW, _LP, _DW, _DW, _HD), _HD), ("GetFileInformationByHandle", (_HD, _LP), _BL), ("CloseHandle", (_HD,), _BL)):
        getattr(_k32, _fn).argtypes, getattr(_k32, _fn).restype = _at, _rt
    _INV, _FL_DIR, _FL_NRP = _HD(-1).value, 0x02000000, 0x00200000

    def _win_open_checked(path: Path, access: int, share: int, disp: int, flags: int, *, want_dir: bool, logical: str) -> int:
        if (handle := _k32.CreateFileW(str(path), access, share, None, disp, flags | _FL_NRP, None)) == _INV: raise ctypes.WinError(ctypes.get_last_error())
        if not _k32.GetFileInformationByHandle(handle, buf := ctypes.create_string_buffer(52)):
            err = ctypes.get_last_error(); _k32.CloseHandle(handle); raise ctypes.WinError(err)
        attrs, nlinks = int.from_bytes(buf[:4], "little"), int.from_bytes(buf[40:44], "little")
        if (attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT) or (bool(attrs & stat.FILE_ATTRIBUTE_DIRECTORY) != want_dir) or (not want_dir and nlinks > 1):
            _k32.CloseHandle(handle); raise BriefError("E_FIELD_OUT_OF_RANGE", logical, "symlink, junction, or non-regular path rejected")
        return handle

    @contextmanager
    def _pin_briefs_dir(root: Path) -> Iterator[_PinnedDir]:
        with ExitStack() as stack:
            cur = Path(root)
            for idx, part in enumerate((None, "dispatch", "briefs")):
                logical = "/root" if idx == 0 else ("/dispatch" if idx == 1 else "/dispatch/briefs")
                if part is not None:
                    cur = cur / part
                    try: cur.mkdir()
                    except FileExistsError: pass
                    except OSError as exc: raise BriefError("E_FIELD_OUT_OF_RANGE", logical, f"cannot create directory: {exc}") from exc
                try: h = _win_open_checked(cur, 0x80000000, 0x03, 3, _FL_DIR, want_dir=True, logical=logical)
                except BriefError: raise
                except OSError as exc: raise BriefError("E_FIELD_OUT_OF_RANGE", logical, f"invalid directory: {exc}") from exc
                stack.callback(_k32.CloseHandle, h)
            yield cur, None

    def _create_excl_fd(pinned: _PinnedDir, name: str, logical: str) -> int:
        handle = _win_open_checked(pinned[0] / name, 0x40000000, 0x01, 1, 0, want_dir=False, logical=logical)
        try: return msvcrt.open_osfhandle(handle, os.O_WRONLY | os.O_BINARY)
        except OSError: _k32.CloseHandle(handle); raise

    def _inspect_entry(pinned: _PinnedDir, name: str, logical: str) -> None:
        if _is_link_stat(st := (pinned[0] / name).lstat()) or not stat.S_ISREG(st.st_mode):
            raise BriefError("E_FIELD_OUT_OF_RANGE", logical, "symlink or non-regular brief file rejected")

    def _unlink_new(pinned: _PinnedDir, name: str) -> None:
        with suppress(OSError): (pinned[0] / name).unlink()
else:
    @contextmanager
    def _pin_briefs_dir(root: Path) -> Iterator[_PinnedDir]:
        o_dir = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with ExitStack() as stack:
            try: dfd = os.open(root, o_dir)
            except OSError as exc: raise BriefError("E_FIELD_OUT_OF_RANGE", "/root", f"invalid root: {exc}") from exc
            stack.callback(os.close, dfd); cur = Path(root)
            for part in ("dispatch", "briefs"):
                logical = f"/{(cur / part).relative_to(root).as_posix()}"; cur = cur / part
                with suppress(FileExistsError): os.mkdir(part, 0o700, dir_fd=dfd)
                try: dfd = os.open(part, o_dir, dir_fd=dfd)
                except OSError as exc: raise BriefError("E_FIELD_OUT_OF_RANGE", logical, f"symlink or invalid dir: {exc}") from exc
                stack.callback(os.close, dfd)
            yield cur, dfd

    def _create_excl_fd(pinned: _PinnedDir, name: str, logical: str) -> int:
        fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=pinned[1])
        if not stat.S_ISREG((st := os.fstat(fd)).st_mode) or st.st_nlink > 1:
            os.close(fd); raise BriefError("E_FIELD_OUT_OF_RANGE", logical, "expected single-link regular brief file")
        return fd

    def _inspect_entry(pinned: _PinnedDir, name: str, logical: str) -> None:
        if _is_link_stat(st := os.stat(name, dir_fd=pinned[1], follow_symlinks=False)) or not stat.S_ISREG(st.st_mode):
            raise BriefError("E_FIELD_OUT_OF_RANGE", logical, "symlink or non-regular brief file rejected")

    def _unlink_new(pinned: _PinnedDir, name: str) -> None:
        with suppress(OSError): os.unlink(name, dir_fd=pinned[1])


_WRITE_LOCKS_GUARD, _WRITE_LOCKS, _WAKE_LOCK_LOGICAL = threading.Lock(), weakref.WeakValueDictionary(), "/run/supervisor/budget.lock"

@contextmanager
def brief_wake_lock(root: str | Path, *, timeout_s: float = 2.0) -> Iterator[None]:
    """与 wake_packet.json 共享互斥锁（进程内按 root 串行 + 跨进程锁定 run/supervisor/budget.lock）。"""
    key, limit = Path(root).resolve(), max(0.0, float(timeout_s))
    with _WRITE_LOCKS_GUARD:
        tlock = _WRITE_LOCKS.get(key)
        if tlock is None: tlock = threading.Lock(); _WRITE_LOCKS[key] = tlock
    if not tlock.acquire(timeout=limit): raise BriefError("E_FIELD_OUT_OF_RANGE", _WAKE_LOCK_LOGICAL, "brief/wake lock unavailable", "conflict")
    try:
        try:
            with supervisor_budget._pin_dir(Path(root), create=True) as pinned:
                assert pinned is not None
                with os.fdopen(supervisor_budget._open_fd(pinned, "budget.lock", "lock", _WAKE_LOCK_LOGICAL), "r+b") as handle:
                    locked, deadline = False, time.monotonic() + limit
                    while not locked:
                        try:
                            if os.name == "nt": handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                            else: import fcntl; fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                            locked = True
                        except OSError as exc:
                            if time.monotonic() >= deadline: raise BriefError("E_FIELD_OUT_OF_RANGE", _WAKE_LOCK_LOGICAL, "brief/wake lock unavailable", "conflict") from exc
                            time.sleep(0.01)
                    try: yield
                    finally:
                        with suppress(OSError):
                            if locked and os.name == "nt": handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                            elif locked: import fcntl; fcntl.flock(handle, fcntl.LOCK_UN)
        except supervisor_budget.BudgetError as exc: raise BriefError("E_FIELD_OUT_OF_RANGE", exc.path, exc.detail, exc.kind) from exc
        except OSError as exc: raise BriefError("E_FIELD_OUT_OF_RANGE", _WAKE_LOCK_LOGICAL, f"cannot lock wake channel: {exc}", "system_error") from exc
    finally: tlock.release()
class BriefWriter:
    """四类触发意图登记、在途收尾后原子归档 dispatch/briefs/YYYY-MM-DD[-NN].md。"""
    def __init__(self, root: str | Path, *, now_fn: Callable[[], datetime] | None = None) -> None:
        self.root, self._clock, self._pending = Path(root), now_fn, []
    @property
    def pending(self) -> tuple[BriefIntent, ...]: return tuple(self._pending)
    @property
    def has_pending(self) -> bool: return bool(self._pending)
    def _resolve_at(self, now: datetime | None) -> datetime:
        return _check_aware(now if now is not None else (self._clock() if self._clock is not None else None))
    def register_intent(
        self, trigger: str, *, status: str, next_step: str, now: datetime | None = None,
        detail: str = "", decisions: Sequence[BriefDecision] = (),
    ) -> BriefIntent:
        if trigger not in TRIGGERS: raise BriefError("E_FIELD_OUT_OF_RANGE", "/trigger", f"unknown brief trigger {trigger!r}", "input_error")
        if not isinstance(status, str) or not status.strip(): raise BriefError("E_FIELD_OUT_OF_RANGE", "/status", "status must be non-empty", "input_error")
        if not isinstance(next_step, str) or not next_step.strip(): raise BriefError("E_FIELD_OUT_OF_RANGE", "/next_step", "next_step must be non-empty", "input_error")
        stamp = self._resolve_at(now).astimezone(BRIEF_TZ).isoformat(timespec="seconds")
        intent = BriefIntent(trigger, status.strip(), next_step.strip(), stamp, detail.strip(), tuple(decisions))
        for existing in self._pending:
            if (existing.trigger, existing.status, existing.next_step, existing.detail) == (intent.trigger, intent.status, intent.next_step, intent.detail): return existing
        self._pending.append(intent); return intent
    def _write_rendered(self, rendered: str, *, trigger: str, moment: datetime) -> BriefReceipt:
        assert_portable(rendered, logical="/brief")
        lines = rendered.splitlines()
        if not lines or len(lines) > MAX_BRIEF_LINES: raise BriefError("E_FIELD_OUT_OF_RANGE", "/brief", f"rendered brief must be 1..{MAX_BRIEF_LINES} lines")
        raw, day = rendered.encode("utf-8"), moment.strftime("%Y-%m-%d")
        pattern = re.compile(rf"^{re.escape(day)}(?:-([0-9]{{2,}}))?\.md\Z", re.IGNORECASE if os.name == "nt" else 0)
        with brief_wake_lock(self.root), _pin_briefs_dir(self.root) as pinned:
            max_seq = 0
            for entry in sorted(os.listdir(pinned[0])):
                if (match := pattern.fullmatch(entry)) is None: continue
                _inspect_entry(pinned, entry, f"/dispatch/briefs/{entry}")
                max_seq = max(max_seq, 1 if match.group(1) is None else int(match.group(1)))
            for seq in range(1 if max_seq == 0 else max_seq + 1, MAX_DAILY_BRIEFS + 1):
                filename = f"{day}.md" if seq == 1 else f"{day}-{seq:02d}.md"; logical = f"/dispatch/briefs/{filename}"
                try: fd = _create_excl_fd(pinned, filename, logical)
                except FileExistsError: _inspect_entry(pinned, filename, logical); continue
                except OSError as exc:
                    if exc.errno == errno.EEXIST or getattr(exc, "winerror", None) in (80, 183): _inspect_entry(pinned, filename, logical); continue
                    raise BriefError("E_FIELD_OUT_OF_RANGE", logical, f"cannot create brief: {exc}", "system_error") from exc
                try:
                    with os.fdopen(fd, "wb") as handle: handle.write(raw); handle.flush(); os.fsync(handle.fileno())
                except BaseException: _unlink_new(pinned, filename); raise
                return BriefReceipt(f"{BRIEFS_DIR.as_posix()}/{filename}", day, seq, trigger, len(lines), sha256_hex(raw), moment.isoformat(timespec="seconds"))
        raise BriefError("E_FIELD_OUT_OF_RANGE", "/dispatch/briefs", f"daily brief limit {MAX_DAILY_BRIEFS} exceeded", "conflict")
    def write_brief(self, intent: BriefIntent, context: BriefContext, *, now: datetime | None = None, sanitize: bool = True) -> BriefReceipt:
        moment = self._resolve_at(now).astimezone(BRIEF_TZ)
        return self._write_rendered(render_brief(intent, context, at=moment, sanitize=sanitize), trigger=intent.trigger, moment=moment)
    def flush_after_inflight(
        self, *, in_flight: bool, events: Sequence[Mapping[str, Any]] = (),
        pending_drawings: Sequence[str] = (), active_drawing: str | None = None,
        now: datetime | None = None, sanitize: bool = True,
    ) -> tuple[BriefReceipt, ...]:
        if in_flight or not self._pending: return ()
        moment = self._resolve_at(now).astimezone(BRIEF_TZ)
        context = extract_context(events, pending_drawings=pending_drawings, active_drawing=active_drawing, at=moment)
        prepared = [(intent, render_brief(intent, context, at=moment, sanitize=sanitize)) for intent in self._pending]
        receipts: list[BriefReceipt] = []
        for intent, rendered in prepared:
            receipts.append(self._write_rendered(rendered, trigger=intent.trigger, moment=moment))
            self._pending.pop(0)
        return tuple(receipts)
