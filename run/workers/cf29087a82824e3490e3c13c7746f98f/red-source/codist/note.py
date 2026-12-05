"""note / inbox：worker 写、督导按 mtime/size 轮询并接手（REQ-10 / AC-15）。

文件格式（一条 note 一个 JSON 文件，UTF-8 + LF，字段固定）::
    {"schema": "codist/note@1", "note_id": "N-...", "at": "2026-...Z",
     "kind": "contradiction"|"ambiguity"|"risk"|"improvement"|"review",
     "affects_current": true|false, "text": "<非空>"}

目录与状态::
    <root>/inbox/note-<note_id>.json    note 正文（原子 rename 发布）
    <root>/inbox.watermark.json         轮询水位：{文件名: [mtime_ns, size]}
    <root>/inbox.wake.json              唤醒队列：{"pending": [{note_id, at, path}]}
    <root>/inbox.handoff.claims/        每条 note 的原子接手声明（O_CREAT|O_EXCL）
    <root>/inbox.handoff.jsonl          每次接手的只追加记录

- **原子发布**：先写 ``inbox/.tmp-*``（fsync），再用 ``os.link`` 原子发布到最终名；
  读者永远看不到半条 note，``.tmp-*`` 文件被 poll 忽略。
- **廉价轮询**：``poll()`` 只 ``scandir`` + ``stat``，把 ``(mtime_ns, size)`` 与水位比较；
  未变化的文件不打开，超过 ``MAX_NOTE_BYTES`` 的文件只记 ``oversize``、**不整读**，
  只有变化且未超限的才解析；瞬时 IO 错误不推水位，下一轮重试。
- ``affects_current`` 为真才进入 ``inbox.wake.json``；为假只被读一次，不进本轮也不排队。
- **5 秒接手**：``handoff(root, now)`` 的 ``now`` 由调用方注入，延迟 = ``now - note.at``；
  ``<= 5s`` 记 ``within_5s=True``。``post()`` 不等待接手，worker 的下一 step 照跑。
- 本模块不取墙钟：``post`` 用 note 的 ``at``，``handoff`` 用注入的 ``now``。
"""

from __future__ import annotations

import json
import os
import re
import secrets
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

SCHEMA = "codist/note@1"
INBOX = "inbox"
WATERMARK = "inbox.watermark.json"
WAKE = "inbox.wake.json"
HANDOFF_LOG = "inbox.handoff.jsonl"
CLAIMS = "inbox.handoff.claims"
KINDS = frozenset({"contradiction", "ambiguity", "risk", "improvement", "review"})
MAX_NOTE_BYTES = 64 * 1024
HANDOFF_SECONDS = 5.0
_NOTE_ID = re.compile(r"N-[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
_NOTE_FILE = re.compile(r"note-(N-[A-Za-z0-9][A-Za-z0-9._-]{0,63})\.json\Z")
_WRITE_LOCK = threading.Lock()
_QUEUE_LOCK = threading.RLock()


class NoteError(RuntimeError):
    """带分类的 note 拒绝；``kind`` 是 ``invalid_input`` / ``conflict`` / ``io``。"""

    def __init__(self, kind: str, detail: str) -> None:
        self.kind = kind
        self.detail = detail
        super().__init__(f"{kind}: {detail}")


@dataclass(frozen=True, slots=True)
class Note:
    """一条 note；``at`` 是发布时刻（UTC ISO-8601，可注入）。"""

    note_id: str
    at: str
    kind: str
    affects_current: bool
    text: str

    def as_dict(self) -> dict[str, object]:
        return {
            "schema": SCHEMA,
            "note_id": self.note_id,
            "at": self.at,
            "kind": self.kind,
            "affects_current": self.affects_current,
            "text": self.text,
        }


@dataclass(frozen=True, slots=True)
class Skipped:
    """轮询跳过的一格：文件名 + 原因（``oversize`` / ``invalid``）。"""

    name: str
    reason: str
    detail: str = ""


@dataclass(frozen=True, slots=True)
class Poll:
    """一次轮询结果；``wake`` 是本次新增里 ``affects_current`` 为真的条目。"""

    notes: tuple[Note, ...]
    wake: tuple[Note, ...]
    skipped: tuple[Skipped, ...]
    scanned: int


@dataclass(frozen=True, slots=True)
class Handoff:
    """一次接手；延迟由 ``posted_at`` 与 ``handed_off_at`` 派生，不存 duration。"""

    note_id: str
    posted_at: str
    handed_off_at: str
    latency_s: float
    within_5s: bool


def _parse_at(value: object, name: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise NoteError("invalid_input", f"{name} 必须是 UTC ISO-8601 字符串")
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise NoteError("invalid_input", f"{name} 不是合法 ISO-8601：{value!r}") from exc
    if parsed.tzinfo is None:
        raise NoteError("invalid_input", f"{name} 必须带时区：{value!r}")
    return parsed

def validate_note(note: Note) -> None:
    """note 的稳定格式：id/kind/at/text 全部显式校验，不合格即拒。"""
    if not isinstance(note, Note):
        raise NoteError("invalid_input", "note 必须是 Note")
    if _NOTE_ID.fullmatch(note.note_id) is None:
        raise NoteError("invalid_input", f"note_id 不合法：{note.note_id!r}")
    if note.kind not in KINDS:
        raise NoteError("invalid_input", f"kind 必须是 {sorted(KINDS)} 之一：{note.kind!r}")
    if type(note.affects_current) is not bool:
        raise NoteError("invalid_input", "affects_current 必须是布尔值")
    if not isinstance(note.text, str) or not note.text.strip():
        raise NoteError("invalid_input", "text 必须是非空字符串")
    _parse_at(note.at, "note.at")

def note_from_dict(data: object) -> Note:
    """从 JSON 对象还原并校验一条 note；多/少字段都拒。"""
    if not isinstance(data, dict):
        raise NoteError("invalid_input", "note 必须是 JSON 对象")
    required = {"schema", "note_id", "at", "kind", "affects_current", "text"}
    if set(data) != required:
        raise NoteError("invalid_input", f"note 字段不匹配：{sorted(set(data) ^ required)}")
    if data["schema"] != SCHEMA:
        raise NoteError("invalid_input", f"note schema 必须是 {SCHEMA!r}")
    note = Note(
        note_id=data["note_id"] if isinstance(data["note_id"], str) else "",
        at=data["at"] if isinstance(data["at"], str) else "",
        kind=data["kind"] if isinstance(data["kind"], str) else "",
        affects_current=data["affects_current"],  # validate 检查 bool
        text=data["text"] if isinstance(data["text"], str) else "",
    )
    validate_note(note)
    return note

def new_note_id(at: str) -> str:
    """由时间戳派生稳定前缀 + 随机尾，避免同一毫秒覆盖。"""
    compact = re.sub(r"[^0-9A-Za-z]", "", at)
    return f"N-{compact}-{secrets.token_hex(3)}"

def _inbox(root: Path) -> Path:
    return Path(root) / INBOX

def _write_bytes_atomic(path: Path, data: bytes, *, exclusive: bool = False) -> None:
    # 同进程的 poll/handoff 可能并发写水位/唤醒文件；锁住 rename/link 这一段，
    # 避免 Windows 上两个 os.replace 同时指向同一目标时的共享冲突。
    with _WRITE_LOCK:
        _write_bytes_atomic_locked(path, data, exclusive=exclusive)

def _write_bytes_atomic_locked(path: Path, data: bytes, *, exclusive: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".tmp-{path.name}-{os.getpid()}-{secrets.token_hex(4)}")
    try:
        with temporary.open("wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if exclusive:
            # 硬链接的创建是原子的“目标不存在才成功”，不会覆盖并发写者的 note。
            os.link(temporary, path)
        else:
            os.replace(temporary, path)
    except FileExistsError as exc:
        raise NoteError("conflict", f"{path.name} 已存在") from exc
    except OSError as exc:
        raise NoteError("io", f"写 {path.name} 失败：{exc}") from exc
    finally:
        if exclusive:
            temporary.unlink(missing_ok=True)


def _write_json_atomic(path: Path, data: object) -> None:
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    _write_bytes_atomic(path, (payload + "\n").encode("utf-8"))


def post(root: str | Path, note: Note) -> Path:
    """原子发布一条 note；同 id 已存在即拒（不覆盖、不合并）。"""
    validate_note(note)
    inbox = _inbox(Path(root))
    try:
        inbox.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise NoteError("io", f"建 inbox 失败：{exc}") from exc
    target = inbox / f"note-{note.note_id}.json"
    if target.exists():
        raise NoteError("conflict", f"note 已存在：{note.note_id}")
    data = json.dumps(note.as_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    payload = (data + "\n").encode("utf-8")
    if len(payload) > MAX_NOTE_BYTES:
        raise NoteError("invalid_input", f"note 超过 {MAX_NOTE_BYTES} 字节，拒绝发布")
    _write_bytes_atomic(target, payload, exclusive=True)
    return target


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _watermark(root: Path) -> dict[str, list[int]]:
    data = _read_json(Path(root) / WATERMARK)
    result: dict[str, list[int]] = {}
    for name, value in data.items():
        if (
            isinstance(name, str) and isinstance(value, list) and len(value) == 2
            and all(type(item) is int and item >= 0 for item in value)
        ):
            result[name] = value
    return result


def _entries(inbox: Path) -> list[tuple[str, int, int, str]]:
    if not inbox.is_dir():
        return []
    found: list[tuple[str, int, int, str]] = []
    with os.scandir(inbox) as iterator:
        for entry in iterator:
            if not entry.name.endswith(".json") or entry.name.startswith(".tmp-"):
                continue
            try:
                if not entry.is_file(follow_symlinks=False):
                    continue
                stat = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            found.append((entry.name, stat.st_mtime_ns, stat.st_size, entry.path))
    found.sort(key=lambda item: (item[1], item[0]))
    return found


def _load_note(path: Path, name: str) -> Note:
    match = _NOTE_FILE.fullmatch(name)
    if match is None:
        raise NoteError("invalid_input", f"note 文件名不合法：{name}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, UnicodeError) as exc:
        raise NoteError("invalid_input", f"note JSON 不合法：{exc}") from exc
    note = note_from_dict(data)
    if note.note_id != match[1]:
        raise NoteError("invalid_input", f"文件名与 note_id 不一致：{name}")
    return note


def _merge_wake(root: Path, notes: tuple[Note, ...]) -> None:
    with _QUEUE_LOCK:
        path = Path(root) / WAKE
        current = _read_json(path)
        pending = current.get("pending")
        rows = [row for row in pending if isinstance(row, dict)] if isinstance(pending, list) else []
        seen = {row.get("note_id") for row in rows}
        for note in notes:
            if note.note_id in seen:
                continue
            rows.append({"note_id": note.note_id, "at": note.at,
                         "path": f"{INBOX}/note-{note.note_id}.json"})
        _write_json_atomic(path, {"schema": "codist/note-wake@1", "pending": rows})

def poll(root: str | Path, *, max_bytes: int = MAX_NOTE_BYTES) -> Poll:
    """按 mtime/size 轮询 inbox；只解析新增/变化且未超限的文件。

    返回的 ``notes`` 是**本轮新读到**的条目（含 ``affects_current=false``，只作审计）；
    只有 ``wake`` 会进入督导的处理队列，为假的条目不进本轮也不排队。
    """
    if type(max_bytes) is not int or max_bytes <= 0:
        raise NoteError("invalid_input", "max_bytes 必须是正整数")
    root = Path(root)
    inbox = _inbox(root)
    watermark = _watermark(root)
    changed: list[tuple[str, int, int, str]] = []
    scanned = 0
    for name, mtime_ns, size, path in _entries(inbox):
        scanned += 1
        if watermark.get(name) == [mtime_ns, size]:
            continue
        changed.append((name, mtime_ns, size, path))
        watermark[name] = [mtime_ns, size]
    notes: list[Note] = []
    skipped: list[Skipped] = []
    retry: set[str] = set()
    for name, _mtime, size, path in changed:
        if size > max_bytes:
            skipped.append(Skipped(name, "oversize", f"{size} > {max_bytes}"))
            continue
        try:
            notes.append(_load_note(Path(path), name))
        except OSError as exc:
            # 共享冲突等瞬时 IO 错误不推水位：下一次 poll 还会重试这条 note。
            skipped.append(Skipped(name, "io", str(exc)))
            retry.add(name)
        except NoteError as exc:
            skipped.append(Skipped(name, "invalid", exc.detail))
    for name in retry:
        watermark.pop(name, None)
    wake = tuple(note for note in notes if note.affects_current)
    if changed:
        # 先入唤醒队列再推水位：若入队失败，下一次 poll 还会重读并重试；入队按
        # note_id 去重，水位失败重读也不会重复排队。
        if wake:
            _merge_wake(root, wake)
        _write_json_atomic(root / WATERMARK, watermark)
    return Poll(tuple(notes), wake, tuple(skipped), scanned)


def pending(root: str | Path) -> tuple[dict, ...]:
    """只读唤醒队列（不改水位、不读 note 正文）。"""
    data = _read_json(Path(root) / WAKE)
    rows = data.get("pending")
    return tuple(row for row in rows if isinstance(row, dict)) if isinstance(rows, list) else ()

def _claim(root: Path, note_id: str, posted_at: str, now: str) -> bool:
    """原子占用一条 note；claim 文件就是接手事实，日志写失败不丢 note。"""
    directory = root / CLAIMS
    record = {"schema": "codist/note-handoff@1", "note_id": note_id, "posted_at": posted_at, "handed_off_at": now}
    temporary = directory / f".tmp-{note_id}-{secrets.token_hex(4)}.claim"
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with temporary.open("wb") as handle:
            handle.write((json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, directory / f"{note_id}.claim")
        except FileExistsError:
            return False
    except OSError as exc:
        raise NoteError("io", f"写接手声明失败：{exc}") from exc
    finally:
        temporary.unlink(missing_ok=True)
    return True
def _drop_from_wake(root: Path, note_ids: set[str]) -> None:
    """从当前唤醒队列移除指定 id，保留并发期间新加入的条目。"""
    with _QUEUE_LOCK:
        data = _read_json(root / WAKE)
        pending = data.get("pending")
        kept = [row for row in pending if isinstance(row, dict) and row.get("note_id") not in note_ids] \
            if isinstance(pending, list) else []
        _write_json_atomic(root / WAKE, {"schema": "codist/note-wake@1", "pending": kept})
def handoff(root: str | Path, now: str) -> Handoff | None:
    """督导接手最早的一条唤醒 note；claim 原子去重，延迟由 ``now - note.at`` 派生。"""
    root = Path(root)
    handed_off = _parse_at(now, "handoff.now")
    poll(root)
    dropped: set[str] = set()
    winner: tuple[str, str, datetime] | None = None
    for first in list(pending(root)):
        note_id, posted_at = first.get("note_id"), first.get("at")
        if not isinstance(note_id, str) or not isinstance(posted_at, str):
            raise NoteError("invalid_input", "唤醒队列条目缺 note_id/at")
        posted = _parse_at(posted_at, "note.at")
        if handed_off < posted:
            raise NoteError("invalid_input", "接手时间早于 note 发布时间（时间倒序）")
        if not _claim(root, note_id, posted_at, now):
            dropped.add(note_id)
            continue
        winner = (note_id, posted_at, posted)
        break
    if winner is None:
        if dropped:
            _drop_from_wake(root, dropped)
        return None
    note_id, posted_at, posted = winner
    latency = (handed_off - posted).total_seconds()
    record = {"schema": "codist/note-handoff@1", "note_id": note_id, "posted_at": posted_at, "handed_off_at": now}
    try:
        with (root / HANDOFF_LOG).open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True,
                                    separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    except OSError:
        pass  # claim 已是接手事实；日志只做审计，不因它把已接手的 note 判失败
    _drop_from_wake(root, {note_id} | dropped)
    return Handoff(note_id, posted_at, now, latency, latency <= HANDOFF_SECONDS)
