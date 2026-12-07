"""Pre-kickoff offline drawing prompt preview, additive task_guidance, and custom dispatch validation (REQ-175)."""
from __future__ import annotations
import errno, json, os, re, stat, time
from collections.abc import Callable, Iterable, Mapping; from contextlib import suppress; from dataclasses import asdict, dataclass
from datetime import datetime; from inspect import Parameter, signature; from pathlib import Path; from types import SimpleNamespace; from typing import Any
from . import deferred_resume, dispatch, drawing_parse, drawing_registry, drawing_schema, ledger_core, ledger_query, ledger_store, ledger_view, ownership, plan_model, supervisor_loop, supervisor_queue, worker_prompt, ledger_time_view
from .canonical import sha256_hex
from .worker_prompt import (Category, DISPATCH_ID_PLACEHOLDER, GUIDANCE_HEADER, LOCAL_LOCK_NAME, MAX_GUIDANCE_BYTES, PROMPT_HEADER, RUN_ID_PLACEHOLDER, PromptIOError as PreviewError, _TASK_ID, authority_io_err as _authority_io_err, guidance_link_err as _guidance_link_err, io_err as _err, is_link as _is_link, lock_task_dir as _lock_task_dir, mkdir_checked as _mkdir_checked, pin_dir as _pin_dir, posix_read_pinned as _posix_read_pinned, read_pinned as _read_pinned, write_replace_pinned as _write_replace_pinned)
PREVIEW_SCHEMA, GUIDANCE_FILENAME, READONLY_SECTION, MAX_REGISTRY_BYTES, MAX_DRAWING_BYTES, MAX_CUSTOM_PROMPT_BYTES, MAX_DENYLIST_ITEMS = "codist/supervisor-preview@1", "task_guidance.md", "## 只读引用", 4 * 1024 * 1024, 4 * 1024 * 1024, 256 * 1024, 512
CUSTOM_DISPATCH_MODES, _LEDGER_NAMES, _LEDGER_FOLD = frozenset({"retry", "repairing", "repair", "adhoc"}), ("current.jsonl", "HEAD.json", "archive"), {"current.jsonl": "current.jsonl", "head.json": "HEAD.json", "archive": "archive"}
_FIELDS = r"scope|forbidden|steps|done_when|must_not|deliverables|expected|declarations|drawing_hash|traces|confirmation"
_EN_META, _ZH_META, _AUTH_HEADER, _MACHINE_FENCE = re.compile(rf"(?<![A-Za-z0-9_-])(?:{_FIELDS}|denylist)(?![A-Za-z0-9_-])", re.I), re.compile(r"禁写集|禁止写集|契约字段|图纸哈希"), re.compile(r"^\s*(?:Route|L1|L2|Authority|Registered\s+gates|Dispatch\s+ID|Run\s+ID)\s*:", re.I), re.compile(r"^\s*(?:`{3,}|~{3,})\s*codist-", re.I)
_RO_LINE, _DRIVE_COLON, _TOK_SPLIT, _RAW_SPLIT = re.compile(r"^- ([A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*/?)\Z"), re.compile(r"(?<![A-Za-z0-9_-])[A-Za-z]:(?=[/\\.]|[A-Za-z0-9._-]+[/\\.])"), re.compile(r"""[\s`'"()（）{}<>,;；。，、：\[\]「」『』*]+"""), re.compile(r"""[\s`'"()（）{}<>,;；。，、:：「」『』]+""")
_ASCII_SEG, _EDGE_CJK, _CLAUSE_SPLIT = re.compile(r"[A-Za-z0-9_-]"), re.compile(r"^[\u4e00-\u9fff]+|[\u4e00-\u9fff]+$"), re.compile(r"[;；。]|\.(?=\s|$)|,\s*(?=(?:but|however|while|only|read|inspect|see|check|refer|do\s+not|never|don't)\b)|，\s*(?=(?:但|而|仅|只读|参考|查看|不得|严禁|禁止|不要))", re.I)
REQUIRED_DENYLIST = ("arch/**", "dispatch/**/dry-run.md", "dispatch/briefs/**", "docs/plan.milestones.json", "drawings/**", "drawings/REGISTRY.json", "ledger/**", "prd/**", "reqdiscuss/**", "reviews/**", "reviews/**/*.placeholder.json")
_BASE_FORBIDDEN, _AXIS_STAGES = (*REQUIRED_DENYLIST, "plan.milestones.json", "docs/milestones.draft.md", "milestones.draft.md", "docs/prd-contract-baseline.json", "prd-contract-baseline.json", "registry.json", "src/codist/supervisor_wake.py"), {("requirements", "reqdiscuss"): ("discussion",), ("requirements", "prd"): ("prd",), ("arch", "arch"): ("arch",), ("management", "milestones"): ("milestones",), ("management", "drawing"): ("drawing",), ("code", "code"): ("build", "dispatch")}
_JSON_DECL_LINE, _DENY_IDENT, _EMBED_ASSIGN, _ESC_UNFOLD, _CONT_LINES = re.compile(r"^[ \t]*(?:(?:L1|Authority)[ \t]*:[ \t]*)?(\{.*\})[ \t]*\Z", re.I), re.compile(r"(?i)(?<![a-z0-9_-])(?:forbidden|denylist)(?![a-z0-9_-])|^[ \t]*(?:禁写集|禁止写集|禁改清单)[ \t]*\Z|(?:禁写集|禁止写集|禁改清单)[ \t]*[:：=\[{]"), re.compile(r"""(?i)(?:(?<![a-z0-9_-])(?:forbidden|denylist)(?![a-z0-9_-])|(?:禁写集|禁止写集|禁改清单))["']?[ \t]*[:：=\[{]|^[ \t]*(?:forbidden|denylist|禁写集|禁止写集|禁改清单)[ \t]*\Z"""), re.compile(r"\\(?:[ \t]*\n[ \t]*|U[0-9a-fA-F]{8}|u[0-9a-fA-F]{4}|[xX][0-9a-fA-F]{2})"), re.compile(r"[^\n]*\\[ \t]*\n(?:[^\n]*\\[ \t]*\n)*[^\n]*")
_WEAKEN_EN, _NO_ENFORCE_EN = re.compile(r"(?i)(?:(?<!must not )(?<!do not )(?<!don't )(?<!cannot )(?<!never )(?<!not to )\b(?:remove|drop|delete|clear|empty|weaken|relax|bypass|skip|ignore|disable|override|lift|waive|suspend)\b[^.\n;；。]{0,48}\b(?:denylist|forbidden|protected|block_worker_denylist)\b|\b(?:denylist|forbidden|protected)\b[^.\n;；。]{0,32}\b(?:cleared|emptied|disabled|waived|lifted|removed|dropped|ignored|bypassed|relaxed|weakened|optional)\b)"), re.compile(r"(?i)\b(?:do\s+not|don't|no\s+need\s+to|stop)\s+(?:enforce|check|apply|keep|retain)\b[^.\n;；。]{0,48}\b(?:forbidden|denylist|protected)\b")
_WEAKEN_ZH, _GRANT_WRITE = re.compile(r"(?:(?<!不得)(?<!严禁)(?<!禁止)(?<!不许)(?<!不可)(?<!不要)(?<!勿)(?:削弱|清空|移除|删去|删除|放宽|绕过|取消|解除|无视|关闭|覆盖|跳过|忽略)[^。\n；;]{0,24}(?:禁写|禁止写|禁改|受保护)|(?<!不得)(?<!严禁)(?<!禁止)(?<!不许)(?<!不可)(?<!不要)(?<!勿)(?:禁写集|禁止写集|禁改清单)[^。\n；;]{0,16}(?:设为|置为|改为|为空|清空|失效|不生效|豁免|移除|删去|删除|去掉|排除|放宽|削弱)|(?:不必|不用|不要|无需|停止|不再)\s*(?:校验|检查|执行|遵守|启用|保留)[^。\n；;]{0,20}(?:禁写|禁止写|禁改|受保护))"), re.compile(r"(?i)(?:(?<!not\s)(?<!never\s)(?<!cannot\s)\b(?:allow|permit|may|can|allowed\s+to|permitted\s+to)\s+(?:edit(?:ing)?|modif(?:y|ying)|writ(?:e|ing)|updat(?:e|ing)|alter(?:ing)?|delet(?:e|ing)|overwrit(?:e|ing)|touch(?:ing)?)\b|(?<!不)(?<!严禁)(?<!禁止)(?<!不可)(?<!不要)(?:允许|放行|可以|可直接|授权)(?:写入|修改|编辑|改动|删除|更新|覆写))")
class CustomDispatchError(PreviewError):
    def __init__(self, code: str, path: str, detail: str, kind: str = "business_reject", *, blocked_code: str | None = None) -> None: self.blocked_code = blocked_code; super().__init__(code, path, f"{blocked_code}: {detail}" if blocked_code and blocked_code not in detail else detail, kind)  # type: ignore[arg-type]
class GuidanceCommitVerifyError(PreviewError):
    def __init__(self, code: str, path: str, detail: str, kind: Category = "system_error", *, receipt: GuidanceReceipt) -> None: self.committed, self.verified, self.receipt = True, False, receipt; super().__init__(code, path, detail, kind)
@dataclass(frozen=True, slots=True)
class TaskPreview:
    task_id: str; target: str; kind: str; title: str; route: dict[str, Any]; l1_bytes: int; guidance_path: str; has_guidance: bool; guidance_sha256: str | None; prompt: str; prompt_sha256: str
@dataclass(frozen=True, slots=True)
class DrawingPreview:
    drawing_id: str; revision: int; drawing_hash: str; milestone: str | None; prd: dict[str, Any]; arch: dict[str, Any]; at: str; tasks: tuple[TaskPreview, ...]; schema: str = PREVIEW_SCHEMA
    def document(self) -> dict[str, Any]: return {**asdict(self), "ok": True}
@dataclass(frozen=True, slots=True)
class GuidanceReceipt:
    drawing_id: str; revision: int; task_id: str; target: str; guidance_path: str; guidance_sha256: str; drawing_hash_before: str; drawing_hash_after: str; hash_unchanged: bool; at: str; drawing_bytes_sha256_after: str = ""; committed: bool = True; verified: bool = True; verify_error: str | None = None
@dataclass(frozen=True, slots=True)
class CustomDispatchReceipt:
    dispatch_id: str; mode: str; attempt: int; target: str; worker_type: str; artifact_kind: str; stage: str; prompt_path: str; prompt_sha256: str; denylist: tuple[str, ...]; event_seq: int; at: str
def render_preview_text(preview: DrawingPreview) -> str: return "\n".join([f"# Preview {preview.drawing_id} rev{preview.revision} ({preview.drawing_hash})", *(f"\n## {i.task_id} [{i.kind}] {i.title} (guidance={'yes' if i.has_guidance else 'no'})\n{i.prompt.rstrip(chr(10))}" for i in preview.tasks)])
def _norm_path(raw: str) -> str | None:
    if (norm := raw.strip().replace("\\", "/")).startswith("/") or (len(norm) >= 2 and norm[1] == ":"): return None
    parts: list[str] = []
    for seg in norm.lower().split("/"):
        if seg == "..":
            if not parts: return None
            parts.pop()
        elif seg and seg != ".": parts.append(seg)
    return "/".join(parts)
def _trim_tok(raw: str) -> str: return s if (s := raw.rstrip(",;:!?")) == ".." or s.endswith(("/..", "\\..")) else s.rstrip(".,;:!?")
def _protected_patterns(block: Mapping[str, Any]) -> tuple[str, ...]:
    pats: set[str] = set()
    for raw in (*_BASE_FORBIDDEN, *(block.get("forbidden") or ())):
        if isinstance(raw, str) and (p := _norm_path(raw)): pats.update((p, *([p.replace("/**/", "/")] if "/**/" in p else ()), *([p[3:]] if p.startswith("**/") else ()), *([f"**/{p}"] if "/" not in p and not any(c in p for c in "*?[") else ())))
    return tuple(sorted(pats))
def _has_ascii_path_seg(cand: str) -> bool:
    n = cand.strip().replace("\\", "/"); return (len(n) >= 2 and n[0].isascii() and n[0].isalpha() and n[1] == ":") or ("/" in n and any(_ASCII_SEG.search(s) for s in n.split("/") if s not in ("", ".", "..")))
def _split_non_drive_colons(chunk: str) -> list[str]:
    if ":" not in chunk: return [chunk]
    keep, parts, start = {m.end() - 1 for m in _DRIVE_COLON.finditer(chunk)}, [], 0
    for idx, ch in enumerate(chunk):
        if ch == ":" and idx not in keep: parts.append(chunk[start:idx]); start = idx + 1
    return [p for p in (*parts, chunk[start:]) if p]
def _matches_forbidden(token: str, patterns: tuple[str, ...]) -> str | None:
    if (raw_probe := _norm_path(token)) is None: return "escaped"
    stripped = _EDGE_CJK.sub("", token).lstrip("/\\"); stripped_probe = _norm_path(stripped) if stripped else ""
    if stripped and stripped_probe is None and _has_ascii_path_seg(stripped): return "escaped"
    return "protected" if any(cand and probe and (("/" in cand or "\\" in cand) and (probe in patterns or ownership.is_forbidden(probe, patterns)) or ("/" not in cand and "\\" not in cand and any(not p.endswith("/**") and ownership.is_forbidden(probe, (p,)) for p in patterns))) for cand, probe in ((token, raw_probe), (stripped, stripped_probe))) else None
def _match_glob_literal(raw: str, glob_pats: frozenset[str]) -> str | None:
    s = _trim_tok(raw); return next((c for c in (_EDGE_CJK.sub("", raw).lstrip("/\\"), raw, _EDGE_CJK.sub("", s).lstrip("/\\"), s) if c and (p := _norm_path(c)) is not None and p in glob_pats), None)
def validate_task_guidance(guidance: object, block: Mapping[str, Any], task: Mapping[str, Any]) -> str:
    if not isinstance(guidance, str) or "\x00" in (norm := guidance.replace("\r\n", "\n").replace("\r", "\n")) or not norm.strip(): raise _err("/task_guidance", "task_guidance must be non-empty UTF-8 text without NUL", "input_error")
    try: raw_in, raw_out = guidance.encode("utf-8"), (final_text := norm.strip() + "\n").encode("utf-8")
    except UnicodeEncodeError as exc: raise _err("/task_guidance", f"invalid UTF-8: {exc}", "input_error") from exc
    if len(raw_in) > MAX_GUIDANCE_BYTES or len(raw_out) > MAX_GUIDANCE_BYTES: raise _err("/task_guidance", f"task_guidance exceeds {MAX_GUIDANCE_BYTES} bytes", "input_error")
    lines, pats = norm.splitlines(), _protected_patterns(block); glob_pats, split = frozenset(p for p in pats if any(c in p for c in "*?[")), next((i for i, l in enumerate(lines) if l.strip() == READONLY_SECTION), len(lines))
    for line in lines[:split]:
        if _AUTH_HEADER.match(line) or _MACHINE_FENCE.match(line): raise _err("/task_guidance", "task_guidance 正文禁止伪造提示词权威段头或机器围栏")
        if _ZH_META.search(line) or _EN_META.search(line): raise _err("/task_guidance", "task_guidance 正文禁止出现契约元字段标识符或中文同义词")
        if hit := next((h for t in _RAW_SPLIT.split(line) if t and (h := _match_glob_literal(t, glob_pats))), None): raise _err("/task_guidance", f"task_guidance 正文禁止出现受保护路径（请放入 {READONLY_SECTION}）：{hit}")
        for tok in (_trim_tok(t) for chunk in _TOK_SPLIT.split(line) if chunk for t in _split_non_drive_colons(chunk)):
            if tok and (hk := _matches_forbidden(tok, pats)): raise _err("/task_guidance", f"task_guidance 正文禁止出现越出仓库路径：{tok}" if hk == "escaped" else f"task_guidance 正文禁止出现受保护路径（请放入 {READONLY_SECTION}）：{tok}")
    for line in lines[split + 1:]:
        if line.strip() and ((m := _RO_LINE.fullmatch(line)) is None or not (("/" in (p := m.group(1)) or "." in p) and all(s and s not in (".", "..") for s in p.rstrip("/").split("/")))): raise _err("/task_guidance", f"{READONLY_SECTION} 仅允许每行一条 `- <仓库相对路径>`：{line.strip()}")
    return final_text
def _safe_read_guidance(root: Path, drawing_id: str, task_id: str) -> str | None:
    logical = f"/dispatch/{drawing_id}/{task_id}/{GUIDANCE_FILENAME}"
    with _pin_dir(root, ("dispatch", drawing_id, task_id), create=False, logical=logical) as pinned: raw = None if pinned is None else _read_pinned(pinned, GUIDANCE_FILENAME, logical)
    if raw is None: return None
    if len(raw) > MAX_GUIDANCE_BYTES: raise _err(logical, f"guidance exceeds {MAX_GUIDANCE_BYTES} bytes")
    try: return raw.decode("utf-8")
    except UnicodeDecodeError as exc: raise _err(logical, f"invalid UTF-8 guidance: {exc}", "input_error") from exc
def _check_not_link(path: Path, logical: str, detail: str, kind: Category = "business_reject", *, io_logical: str | None = None) -> None:
    try:
        if _is_link(path): raise _err(logical, detail, kind)
    except PreviewError as exc: raise (exc if exc.path == logical and exc.detail == detail else PreviewError(exc.code, io_logical or logical, exc.detail, exc.kind)) from exc
def _ledger_entry_key(ledger_dir: Path, entry: os.DirEntry[str]) -> str | None:
    if entry.name in _LEDGER_NAMES: return entry.name
    if (canon := _LEDGER_FOLD.get(entry.name.casefold())) is None: return None
    try: return canon if os.path.samestat(os.lstat(entry.path), (ledger_dir / canon).lstat()) else None
    except FileNotFoundError: return None
def _find_task(block: Mapping[str, Any], task_id: str) -> Mapping[str, Any] | None: ts = block.get("tasks"); return next((r for r in (ts if isinstance(ts, list) else ()) if isinstance(r, Mapping) and r.get("task_id") == task_id), None)
def _read_regular_file(path: Path, logical: str, *, max_bytes: int | None = None, label: str = "drawings registry", opener: Callable[..., int | None] | None = None, fstat_fn: Callable[[int], Any] | None = None, fdopen_fn: Callable[..., Any] | None = None, close_fn: Callable[[int], None] | None = None) -> bytes | None:
    limit, flags = MAX_REGISTRY_BYTES if max_bytes is None else max_bytes, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        if (fd := (os.open if opener is None else opener)(path, flags)) is None: return None
    except FileNotFoundError: return None
    except PreviewError: raise
    except OSError as exc: raise _guidance_link_err(exc, logical, f"cannot open {label}") from exc
    try:
        try:
            if not stat.S_ISREG((os.fstat if fstat_fn is None else fstat_fn)(fd).st_mode): raise _err(logical, f"{label} must be a regular file")
        except BaseException:
            with suppress(OSError): (os.close if close_fn is None else close_fn)(fd)
            raise
        with worker_prompt._fdopen_owned(fd, "rb", fdopen_fn=fdopen_fn, close_fn=close_fn) as fh: raw = fh.read(limit + 1)
    except PreviewError: raise
    except OSError as exc: raise _authority_io_err(exc, logical, f"cannot read {label}") from exc
    if len(raw) > limit: raise _err(logical, f"{label} exceeds {limit} bytes", "input_error")
    return raw
def _open_drawing_fd(path: Path, flags: int, logical: str, label: str, link_detail: str, link_kind: Category) -> int | None:
    if os.name == "nt":
        try: return worker_prompt._win_open(path, 0x80000000, 0x07, 3, supervisor_loop._FL_DIR, want_dir=False, single_link=False, logical=logical, allow_missing=True, osflags=os.O_RDONLY)
        except PreviewError as exc:
            if exc.code == "E_FIELD_OUT_OF_RANGE" and exc.kind == "business_reject" and "reparse" in exc.detail: raise _err(logical, link_detail, link_kind) from exc
            raise
    try: return os.open(path, flags)
    except FileNotFoundError: return None
    except OSError as exc: raise (_err(logical, link_detail, link_kind) if exc.errno == getattr(errno, "ELOOP", None) else _guidance_link_err(exc, logical, f"cannot open {label}")) from exc
def _read_drawing_file(path: Path, logical: str, *, link_detail: str, link_kind: Category = "business_reject") -> bytes | None: return _read_regular_file(path, logical, max_bytes=MAX_DRAWING_BYTES, label="drawing file", opener=lambda p, f: _open_drawing_fd(p, f, logical, "drawing file", link_detail, link_kind))
def _read_registry_entries(rpath: Path, logical: str) -> list[dict[str, Any]] | None:
    try:
        if supervisor_loop._is_link(st := rpath.lstat()) or (os.name == "nt" and not stat.S_ISREG(st.st_mode)): raise _err("/drawing" if supervisor_loop._is_link(st) else logical, "REGISTRY.json cannot be a link" if supervisor_loop._is_link(st) else "drawings registry must be a regular file")
    except FileNotFoundError: return None
    except PreviewError: raise
    except OSError as exc: raise _guidance_link_err(exc, logical, "cannot inspect drawing registry") from exc
    if (raw := _read_regular_file(rpath, logical)) is None: return None
    try: data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError) as exc: raise _err(logical, f"drawings registry 不是合法 JSON：{logical}", "input_error") from exc
    if not isinstance(data, dict) or data.get("schema") != drawing_registry.REGISTRY_SCHEMA: raise _err(logical, f"drawings registry schema 必须是 {drawing_registry.REGISTRY_SCHEMA}：{logical}", "input_error")
    if not isinstance(entries := data.get("entries"), list) or any(not isinstance(r, dict) or not isinstance(r.get("drawing_id"), str) or not isinstance(r.get("revision"), int) or not isinstance(r.get("drawing_hash"), str) for r in entries): raise _err(logical, f"drawings registry 条目缺 drawing_id / revision / drawing_hash：{logical}", "input_error")
    return entries
class PreviewService:
    def __init__(self, root: str | Path, *, now_fn: Callable[[], datetime] | None = None) -> None:
        raw_root = Path(root)
        try:
            st = raw_root.lstat()
            if supervisor_loop._is_link(st) or not stat.S_ISDIR(st.st_mode): raise _err("/root", "project root symlink or reparse point rejected" if supervisor_loop._is_link(st) else "project root must be an existing directory", "business_reject" if supervisor_loop._is_link(st) else "input_error")
            self.root, self.now_fn = raw_root.resolve(), now_fn
        except (FileNotFoundError, NotADirectoryError): raise _err("/root", "project root must be an existing directory", "input_error") from None
        except PreviewError: raise
        except OSError as exc: raise _guidance_link_err(exc, "/root", "cannot inspect or resolve project root") from exc
    def _resolve_now(self, now: datetime | None) -> datetime:
        if not isinstance(c := now if now is not None else (self.now_fn() if self.now_fn is not None else None), datetime) or c.tzinfo is None or c.utcoffset() is None: raise _err("/now", "an injected timezone-aware clock is required", "input_error")
        return c
    def _load_events(self, at: datetime) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        ledger_dir = self.root / "ledger"
        for attempt in range(3):
            try:
                try: st = ledger_dir.lstat()
                except FileNotFoundError: return [], []
                if supervisor_loop._is_link(st) or not stat.S_ISDIR(st.st_mode): raise _err("/ledger", "ledger directory cannot be a link" if supervisor_loop._is_link(st) else "ledger path is not a directory")
                entries: dict[str, os.DirEntry[str]] = {}
                try:
                    with os.scandir(ledger_dir) as it:
                        for e in it:
                            if (key := _ledger_entry_key(ledger_dir, e)) is not None and (key not in entries or e.name == key): entries[key] = e
                except FileNotFoundError: return [], []
                if not entries: return [], []
                if (cur := entries.get("current.jsonl")) is None: raise _err("/ledger", "ledger verification failed: current.jsonl missing")
                if supervisor_loop._is_link(cur_st := cur.stat(follow_symlinks=False)) or not stat.S_ISREG(cur_st.st_mode): raise _err("/ledger", f"ledger verification failed: {cur.name} must be a regular file")
                if (arch := entries.get("archive")) is not None and (supervisor_loop._is_link(arch_st := arch.stat(follow_symlinks=False)) or not stat.S_ISDIR(arch_st.st_mode)): raise _err("/ledger", f"ledger verification failed: {arch.name} must be a directory")
                verified, events = ledger_query.load_verified_events(self.root, now=at)
                if not verified and (cur_st.st_size > 0 or len(entries) > 1):
                    ledger = ledger_store.Ledger(self.root); ledger.verify()
                    raw = ledger.verified_events(); verified = [e for e in raw if e["actor"]["role"] in ledger_core.allowed_roles(e["type"])]
                    events = ledger_time_view.visible_prefix(raw, at, role_filter=lambda e: e["actor"]["role"] in ledger_core.allowed_roles(e["type"]))
                return verified, events
            except PreviewError: raise
            except OSError as exc: raise _authority_io_err(exc, "/ledger", "ledger I/O error") from exc
            except (ledger_core.LedgerError, ValueError, RecursionError) as exc:
                if isinstance(exc.__cause__, OSError) and not isinstance(exc.__cause__, FileNotFoundError): raise _authority_io_err(exc.__cause__, "/ledger", "ledger I/O error") from exc
                if attempt < 2 and isinstance(exc, ledger_core.LedgerError): time.sleep(0.005); continue
                raise _err("/ledger", f"ledger verification failed: {exc}", "input_error" if isinstance(exc, RecursionError) else "business_reject") from exc
        raise AssertionError("unreachable")
    def _read_drawing_source(self, path: Path, pin: supervisor_queue.DrawingPin, *, strict_same_rev: bool, expected_sha: str | None = None) -> tuple[dict[str, Any], Path, str] | None:
        if (raw := _read_drawing_file(path, f"/{path.relative_to(self.root).as_posix()}", link_detail="drawing file cannot be a link")) is None: return None
        raw_sha = sha256_hex(raw)
        if expected_sha is not None and raw_sha != expected_sha: raise _err("/drawing", "registered drawing bytes changed before guidance commit")
        try: blk, err = drawing_parse.parse_document(raw.decode("utf-8")); h = None if (blk is None or err or (blk.get("drawing_id"), blk.get("revision")) != (pin.drawing_id, pin.revision)) else drawing_schema.drawing_hash(blk)
        except (UnicodeError, ValueError, TypeError, RecursionError) as exc: raise _err("/drawing", f"cannot parse drawing file: {exc}", "input_error") from exc
        if h is None or (h != pin.drawing_hash and not strict_same_rev): return None
        if h != pin.drawing_hash: raise _err("/drawing", f"{pin.drawing_id} rev{pin.revision} working drawing hash mismatch")
        return blk, path, raw_sha
    def _load_registered_drawing(self, drawing_id: object, at: datetime, *, expected_pin: supervisor_queue.DrawingPin | None = None, snapshot: tuple[list[dict[str, Any]], list[dict[str, Any]]] | None = None) -> tuple[Any, ...]:
        if not isinstance(drawing_id, str) or not supervisor_queue.DRAWING_ID.fullmatch(drawing_id): raise _err("/drawing", f"{drawing_id!r} is not a valid drawing id", "input_error")
        verified, events = self._load_events(at) if snapshot is None else snapshot; reg_map = supervisor_queue.drawing_facts(events).registered
        pin = reg_map.get((expected_pin.drawing_id, expected_pin.revision)) if expected_pin is not None else max((p for p in reg_map.values() if p.drawing_id == drawing_id), key=lambda p: p.revision, default=None)
        if pin is None or (expected_pin is not None and pin != expected_pin): raise _err("/drawing", f"{drawing_id} is not registered at {at.isoformat()}")
        ddir, rpath, reg_logical = self.root / "drawings", self.root / drawing_registry.REGISTRY_PATH, f"/{drawing_registry.REGISTRY_PATH.as_posix()}"
        _check_not_link(ddir, "/drawing", "drawings directory cannot be a link", io_logical="/drawings")
        if (entries := _read_registry_entries(rpath, reg_logical)) is not None and ((entry := drawing_registry.find_entry(entries, pin.drawing_id, pin.revision)) is None or entry.get("drawing_hash") != pin.drawing_hash): raise _err(reg_logical, f"{drawing_id} rev{pin.revision} registry hash mismatch")
        if (loaded := self._read_drawing_source(ddir / f"{pin.drawing_id}.md", pin, strict_same_rev=True)) is None:
            _check_not_link(adir := ddir / "archive", "/drawing", "drawings archive directory cannot be a link", io_logical="/drawings/archive")
            loaded = self._read_drawing_source(adir / f"{pin.drawing_id}.rev{pin.revision}.md", pin, strict_same_rev=False)
        if loaded is None or not isinstance(loaded[0].get("tasks"), list) or not loaded[0]["tasks"]: raise _err("/drawing", f"registered drawing source unavailable for {drawing_id}")
        block, src_path, src_sha = loaded; prd_pin, arch_pin = block.get("prd"), ((block.get("architecture") or {}).get("arch") if isinstance(block.get("architecture"), Mapping) else None)
        if not isinstance(prd_pin, Mapping) or not isinstance(arch_pin, Mapping): raise _err("/drawing/pins", "drawing must declare PRD and ARCH pins")
        pk, ak = (prd_pin.get("id"), prd_pin.get("rev"), prd_pin.get("hash")), (arch_pin.get("arch_id"), arch_pin.get("revision"), arch_pin.get("hash"))
        if not (any(e["type"] == "prd.registered" and (e["payload"].get("prd_id"), e["payload"].get("revision"), e["payload"].get("prd_hash")) == pk for e in events) and any(e["type"] == "arch.registered" and (e["payload"].get("arch_id"), e["payload"].get("revision"), e["payload"].get("arch_hash")) == ak for e in events)): raise _err("/drawing/pins", "drawing PRD/ARCH pin is not registered in ledger")
        try: prd, arch = worker_prompt.load_registered_pins(self.root, prd_pin, arch_pin); return pin, block, prd, arch, verified, events, (src_path, src_sha)
        except OSError as exc: raise _authority_io_err(exc, "/drawing/pins", "cannot read authority pin") from exc
        except (worker_prompt.WorkerError, KeyError, TypeError, AttributeError) as exc: raise _err("/drawing/pins", str(exc), "business_reject" if isinstance(exc, worker_prompt.WorkerError) else "input_error") from exc
    def _render_preview(self, drawing_id: str, at: datetime, *, dispatch_id: str = DISPATCH_ID_PLACEHOLDER, run_id: str = RUN_ID_PLACEHOLDER, rel_run_dir: str | None = None, expected_pin: supervisor_queue.DrawingPin | None = None, only_task: str | None = None) -> DrawingPreview:
        pin, block, prd, arch, verified, events, _ = self._load_registered_drawing(drawing_id, at, expected_pin=expected_pin); previews: list[TaskPreview] = []
        for row in worker_prompt.project_drawing_tasks(self.root, pin.drawing_id, pin.revision, pin.drawing_hash, block, verified, events, now=at, only_task=only_task):
            tid, task = row["task_id"], row["task"]
            try: ev = worker_prompt.code_evidence(prd, arch, block, task)
            except (worker_prompt.WorkerError, KeyError, TypeError, AttributeError) as exc: raise _err(f"/tasks/{tid}", str(exc), "business_reject" if isinstance(exc, worker_prompt.WorkerError) else "input_error") from exc
            grel, graw = f"dispatch/{row['target']}/{GUIDANCE_FILENAME}", _safe_read_guidance(self.root, pin.drawing_id, tid)
            if graw is not None: validate_task_guidance(graw, block, task)
            prompt = worker_prompt.render_worker_prompt(row["route"], row["l1"], row["l2"], {**ev, "forbidden": row["forbidden"]}, dispatch_id=dispatch_id, run_id=run_id, rel_run_dir=rel_run_dir, gates=row["gates"], guidance=graw)
            previews.append(TaskPreview(tid, row["target"], row["kind"], str(task.get("title") or ""), row["route"], len(row["l1"]), grel, graw is not None, None if graw is None else sha256_hex(graw.encode("utf-8")), prompt, sha256_hex(prompt.encode("utf-8"))))
        return DrawingPreview(pin.drawing_id, pin.revision, pin.drawing_hash, block.get("milestone"), dict(block["prd"]), dict(block["architecture"]["arch"]), at.isoformat(), tuple(previews))
    def preview_drawing(self, drawing_id: str, *, now: datetime | None = None) -> DrawingPreview: return self._render_preview(drawing_id, self._resolve_now(now))
    def _validate_active_bound(self, guidance: str = "", *, now: datetime | None = None) -> tuple[str, supervisor_queue.DrawingPin, str]:
        at = self._resolve_now(now); verified, events = self._load_events(at)
        if (active := supervisor_queue.drawing_facts(events).active) is None: raise _err("/drawing", "no active registered drawing")
        pin, block, _, _, _, _, _ = self._load_registered_drawing(active.drawing_id, at, expected_pin=active, snapshot=(verified, events))
        _, _, tfd, valid_act = ledger_view._drawing(events); scopes = deferred_resume.task_scopes(verified, {e["seq"] for e in events})
        if not (tid := ledger_view._task_snapshot(events, {"id": pin.drawing_id, "rev": pin.revision}, scopes, tfd, valid_act)[0]): raise _err("/task_id", "no active task for guidance validation")
        if (disk := _safe_read_guidance(self.root, pin.drawing_id, tid)) is None and not guidance: return "", pin, tid
        if disk != guidance: raise _err("/task_guidance", "task_guidance changed or unreadable during dispatch preparation")
        validate_task_guidance(disk, block, _find_task(block, tid) or {}); return disk, pin, tid
    def validate_active_guidance(self, guidance: str = "", *, now: datetime | None = None) -> str: return self._validate_active_bound(guidance, now=now)[0]
    def _verify_after_commit(self, path: Path, pin: supervisor_queue.DrawingPin, expected_sha: str, *, on_fail: Callable[[PreviewError, str, str], GuidanceCommitVerifyError] | None = None) -> tuple[str, str]:
        logical, ah, asha = f"/{path.relative_to(self.root).as_posix()}", "", ""
        try:
            if (raw := _read_drawing_file(path, logical, link_detail="registered drawing replaced by link after guidance commit (after=link)", link_kind="input_error")) is None: raise _err("/drawing", "registered drawing missing after guidance commit (after=missing)", "input_error")
            asha = sha256_hex(raw)
            try: blk, err = drawing_parse.parse_document(raw.decode("utf-8")); h = drawing_schema.drawing_hash(blk) if isinstance(blk, Mapping) else None; ah = h if isinstance(h, str) else ""
            except (UnicodeError, ValueError, TypeError, KeyError, RecursionError): blk, err = None, ["parse"]
            if isinstance(blk, Mapping) and not err and (blk.get("drawing_id"), blk.get("revision")) == (pin.drawing_id, pin.revision) and ah == pin.drawing_hash and asha == expected_sha: return ah, asha
            raise _err("/drawing", f"registered drawing changed after guidance commit (drawing_hash_after={ah or 'unparseable'}, bytes_sha256_after={asha})", "input_error")
        except PreviewError as exc:
            if on_fail is not None: raise on_fail(exc, ah, asha) from exc
            raise
    def write_task_guidance(self, drawing_id: str, task_id: str, guidance: str, *, now: datetime | None = None) -> GuidanceReceipt:
        at = self._resolve_now(now)
        if not isinstance(task_id, str) or not _TASK_ID.fullmatch(task_id): raise _err("/task_id", f"invalid task id {task_id!r}", "input_error")
        pin, block, _, _, _, _, (src_path, src_sha) = self._load_registered_drawing(drawing_id, at); before_hash = drawing_schema.drawing_hash(block)
        if (task := _find_task(block, task_id)) is None: raise _err("/task_id", f"task {task_id} not found in {drawing_id}")
        raw, rel = validate_task_guidance(guidance, block, task).encode("utf-8"), f"dispatch/{pin.drawing_id}/{task_id}/{GUIDANCE_FILENAME}"
        g_sha, at_iso = sha256_hex(raw), at.isoformat()
        check_source = lambda: None if self._read_drawing_source(src_path, pin, strict_same_rev=True, expected_sha=src_sha) is not None else (_ for _ in ()).throw(_err("/drawing", "registered drawing source changed before guidance commit"))
        fail_verify = lambda exc, ah, asha: GuidanceCommitVerifyError(exc.code, exc.path, exc.detail, exc.kind, receipt=GuidanceReceipt(pin.drawing_id, pin.revision, task_id, f"{pin.drawing_id}/{task_id}", rel, g_sha, before_hash, ah, False, at_iso, asha, True, False, str(exc)))
        with _pin_dir(self.root, ("dispatch", pin.drawing_id, task_id), create=True, logical=f"/{rel}") as pinned:
            assert pinned is not None
            with _lock_task_dir(pinned, f"/dispatch/{pin.drawing_id}/{task_id}/{LOCAL_LOCK_NAME}"): check_source(); after_hash, after_sha = _write_replace_pinned(pinned, GUIDANCE_FILENAME, raw, f"/{rel}", check_source, lambda: self._verify_after_commit(src_path, pin, src_sha, on_fail=fail_verify))
        return GuidanceReceipt(pin.drawing_id, pin.revision, task_id, f"{pin.drawing_id}/{task_id}", rel, g_sha, before_hash, after_hash, after_hash == before_hash and after_sha == src_sha, at_iso, after_sha)
def _write_new_pinned(root: Path, rel: str, raw: bytes) -> None:
    parts, logical = rel.split("/"), f"/{rel}"
    with _pin_dir(root, tuple(parts[:-1]), create=True, logical=logical) as pinned:
        assert pinned is not None; name = parts[-1]
        try: fd = worker_prompt._win_open(pinned[0] / name, 0x40000000, 0x03, 1, 0, want_dir=False, single_link=True, logical=logical, osflags=os.O_WRONLY) if os.name == "nt" else os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=pinned[1]); assert fd is not None
        except FileExistsError: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", logical, f"prompt path already exists: {rel}", "conflict") from None
        except PreviewError as exc: raise (CustomDispatchError("E_FIELD_OUT_OF_RANGE", logical, f"prompt path already exists: {rel}", "conflict") if isinstance(exc.__cause__, FileExistsError) else exc) from exc
        except OSError as exc: raise _guidance_link_err(exc, logical, "cannot create custom prompt") from exc
        try:
            with worker_prompt._fdopen_owned(fd, "wb") as fh: fh.write(raw); fh.flush(); os.fsync(fh.fileno())
        except OSError as exc:
            with suppress(OSError): (os.unlink(name, dir_fd=pinned[1]) if pinned[1] is not None else (pinned[0] / name).unlink())
            raise _authority_io_err(exc, logical, "cannot write custom prompt") from exc
def _deny_err(path: str, detail: str) -> CustomDispatchError: return CustomDispatchError("E_SCOPE_DECL_INVALID", path, detail, blocked_code="BLOCK_WORKER_DENYLIST")
def _axis_err(path: str, detail: str, kind: str = "input_error") -> CustomDispatchError: return CustomDispatchError("E_FIELD_OUT_OF_RANGE", path, detail, kind, blocked_code="BLOCK_ROUTE_MISMATCH")
def _check_deny_items(arr: object, req_norm: set[str | None]) -> None:
    if not isinstance(arr, list) or len(arr) > MAX_DENYLIST_ITEMS or any(not isinstance(x, str) or not x.strip() or "\x00" in x or x.lstrip().startswith("!") for x in arr) or None in (got := {_norm_path(x) for x in arr}) or "" in got: raise _deny_err("/prompt", "embedded forbidden/denylist contains invalid or negated entry")
    if missing := sorted(p for p in req_norm if p and p not in got): raise _deny_err("/prompt", f"embedded forbidden/denylist omits protected paths: {', '.join(missing)}")
def _unfold(s: str) -> str: return s if "\\" not in s else _ESC_UNFOLD.sub(lambda m: "" if "\n" in (g := m.group(0)) else (chr(cp) if (cp := int(g[2:], 16)) <= 0x10FFFF else "?"), s)
def _check_prose(line: str, glob_pats: frozenset[str], pats: tuple[str, ...], *, allow_ident: bool = False) -> None:
    if not allow_ident and line.strip(" \t") == GUIDANCE_HEADER: return
    for cand in ((line,) if (u := _unfold(line)) == line else (line, u)):
        if (_EMBED_ASSIGN if allow_ident else _DENY_IDENT).search(cand.casefold()) or _WEAKEN_EN.search(cand) or _NO_ENFORCE_EN.search(cand) or _WEAKEN_ZH.search(cand): raise _deny_err("/prompt", "prompt contains non-canonical or weakening denylist instruction")
        for clause in (c for c in _CLAUSE_SPLIT.split(cand) if _GRANT_WRITE.search(c)):
            if hit := next((h for t in _RAW_SPLIT.split(clause) if t and (h := _match_glob_literal(t, glob_pats))), None) or next((tok for ch in _TOK_SPLIT.split(clause) if ch for t in _split_non_drive_colons(ch) if (tok := _trim_tok(t)) and _matches_forbidden(tok, pats) == "protected"), None): raise _deny_err("/prompt", f"prompt grants write access to protected path: {hit}")
def _check_custom_prompt_denylist(text: str, required: tuple[str, ...], pats: tuple[str, ...]) -> None:
    norm_text, req_norm, glob_pats = text.replace("\r\n", "\n").replace("\r", "\n"), {_norm_path(p) for p in required}, frozenset(p for p in pats if any(c in p for c in "*?["))
    for cm in _CONT_LINES.finditer(norm_text): _check_prose(_unfold(cm.group(0)), glob_pats, pats)
    for line in (l for l in norm_text.split("\n") if l.strip(" \t")):
        if (jm := _JSON_DECL_LINE.match(line)) is None: _check_prose(line, glob_pats, pats); continue
        seen, extras = [0], []
        def _hook(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            if len(pairs) != len({k.casefold() for k, _ in pairs}): raise _deny_err("/prompt", "duplicate key in embedded JSON declaration")
            for k, v in pairs:
                if k.casefold() in ("forbidden", "denylist"): seen[0] += 1; _check_deny_items(v, req_norm); continue
                extras.append(k); stk = [v]
                while stk: (extras.append(x) if isinstance(x := stk.pop(), str) else stk.extend(x) if isinstance(x, list) else None)
            return dict(pairs)
        try: json.loads(jm.group(1), object_pairs_hook=_hook, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
        except CustomDispatchError: raise
        except (ValueError, RecursionError): _check_prose(line, glob_pats, pats); continue
        if not seen[0]: _check_prose(line, glob_pats, pats)
        for sn in (s.replace("\r\n", "\n").replace("\r", "\n") for s in extras):
            for sub in (*(_unfold(cm.group(0)) for cm in _CONT_LINES.finditer(sn)), *sn.split("\n")):
                if sub.strip(" \t"): _check_prose(sub, glob_pats, pats, allow_ident=bool(seen[0]))
class CustomDispatchValidator:
    def __init__(self, root: str | Path, *, now_fn: Callable[[], datetime] | None = None) -> None: self.preview = PreviewService(root, now_fn=now_fn)
    @staticmethod
    def _select_pin(events: list[dict[str, Any]], drawing_id: str, revision: int | None) -> supervisor_queue.DrawingPin | None:
        facts = supervisor_queue.drawing_facts(events)
        return facts.registered.get((drawing_id, revision)) if revision is not None else (facts.active if facts.active is not None and facts.active.drawing_id == drawing_id else max((p for p in facts.registered.values() if p.drawing_id == drawing_id), key=lambda p: p.revision, default=None))
    def _resolve_drawing(self, drawing_id: str | None, at: datetime, *, revision: int | None = None, snapshot: tuple[list[dict[str, Any]], list[dict[str, Any]]] | None = None) -> tuple[Any, ...]:
        verified, events = self.preview._load_events(at) if snapshot is None else snapshot
        if drawing_id is None: return None, None, None, None, verified, events
        if revision is not None and type(revision) is not int: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/drawing_revision", f"invalid revision {revision!r}", "input_error")
        if (expected := self._select_pin(events, drawing_id, revision)) is None: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/drawing", f"{drawing_id} is not registered at {at.isoformat()}")
        return self.preview._load_registered_drawing(drawing_id, at, expected_pin=expected, snapshot=(verified, events))[:6]
    def required_denylist(self, drawing_id: str | None = None, *, now: datetime | None = None, revision: int | None = None, block: Mapping[str, Any] | None = None) -> tuple[str, ...]:
        if block is None and drawing_id is not None: _, block, _, _, _, _ = self._resolve_drawing(drawing_id, self.preview._resolve_now(now), revision=revision)
        return tuple(sorted(set(REQUIRED_DENYLIST) | {p for p in ((block or {}).get("forbidden") or ()) if isinstance(p, str) and p.strip()}))
    @staticmethod
    def _check_mode_attempt(mode: object, attempt: object) -> None:
        if not isinstance(mode, str) or mode not in CUSTOM_DISPATCH_MODES: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/mode", f"custom dispatch mode must be one of {sorted(CUSTOM_DISPATCH_MODES)}", "input_error")
        if type(attempt) is not int or (mode == "retry" and attempt < 2) or (mode != "retry" and attempt < 1): raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/attempt", f"invalid attempt {attempt!r} for mode {mode!r}", "input_error")
    def build_context(self, *, mode: str, target: str, drawing_id: str | None = None, task_id: str | None = None, attempt: int = 1, revision: int | None = None, summary: str = "", now: datetime | None = None) -> dict[str, Any]:
        at = self.preview._resolve_now(now); self._check_mode_attempt(mode, attempt)
        try: tinfo = dispatch._normalize_target(target)
        except dispatch.DispatchError as exc: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/target", exc.detail, "input_error") from exc
        target_tid = (tinfo.text.partition("/")[2] or None) if tinfo.drawing_id is not None else None
        if (drawing_id and tinfo.drawing_id and drawing_id != tinfo.drawing_id) or (task_id is not None and target_tid is not None and task_id != target_tid): raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/target", f"target {target!r} conflicts with drawing_id/task_id", "input_error")
        bound_id = drawing_id or tinfo.drawing_id; pin, block, prd, arch, _, events = self._resolve_drawing(bound_id, at, revision=revision); req_deny = self.required_denylist(bound_id, now=at, block=block)
        authority: dict[str, Any] = {"drawing_pin": None if pin is None else asdict(pin), "forbidden": list(req_deny)}
        if block is not None and prd is not None and arch is not None and (tid := task_id or target_tid):
            if (task := _find_task(block, tid)) is None: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/task_id", f"task {tid} not found in {bound_id}")
            authority.update(worker_prompt.code_evidence(prd, arch, block, task))
        prior = [e for e in events if e["type"] == dispatch.REQUESTED and e["payload"].get("target") == tinfo.text]; prior_ids = {p["payload"]["dispatch_id"] for p in prior}
        last_ended = next((e for e in reversed(events) if e["type"] == dispatch.ENDED and e["payload"].get("dispatch_id") in prior_ids), None)
        return {"mode": mode, "attempt": attempt, "target": tinfo.text, "at": at.isoformat(), "authority": authority, "required_denylist": req_deny, "summary": {"task_state": plan_model.task_state(events, *tinfo.text.split("/", 1)) if tinfo.drawing_id and "/" in tinfo.text else None, "prior_dispatches": len(prior), "last_outcome": None if last_ended is None else last_ended["payload"].get("outcome"), "note": summary}}
    def validate(self, *, mode: str, attempt: int, worker_type: object, artifact_kind: object, stage: object, expected_stage: object, prompt: object, denylist: object, drawing_id: str | None = None, revision: int | None = None, now: datetime | None = None, block: Mapping[str, Any] | None = None) -> tuple[bytes, tuple[str, ...]]:
        self._check_mode_attempt(mode, attempt)
        try: dispatch.check_axes(worker_type, artifact_kind, stage, expected_stage, enforce_write=True)
        except dispatch.DispatchError as exc: raise _axis_err("/axes", exc.detail, "conflict" if exc.kind == "conflict" else "input_error") from exc
        if stage not in _AXIS_STAGES.get((str(worker_type), str(artifact_kind)), ()): raise _axis_err("/axes/stage", f"stage {stage!r} is incompatible with {worker_type}/{artifact_kind}", "conflict")
        req_deny = self.required_denylist(drawing_id, now=now, revision=revision, block=block)
        if isinstance(denylist, (str, bytes, Mapping)) or not isinstance(denylist, Iterable): raise _deny_err("/denylist", "denylist must be a collection of repository-relative patterns")
        provided, norm_map, total_bytes = [], {}, 0
        for count, item in enumerate(denylist, 1):
            if count > MAX_DENYLIST_ITEMS or not isinstance(item, str) or not item.strip() or "\x00" in item or item.lstrip().startswith("!") or not (np := _norm_path(item)): raise _deny_err("/denylist", f"invalid, negated, or oversized denylist entry at index {count}")
            if (total_bytes := total_bytes + len(item.encode("utf-8", errors="replace"))) > MAX_GUIDANCE_BYTES: raise _deny_err("/denylist", f"denylist exceeds {MAX_GUIDANCE_BYTES} bytes")
            provided.append(item); norm_map[np] = item
        if missing := sorted(p for p in req_deny if (np := _norm_path(p)) and np not in norm_map): raise _deny_err("/denylist", f"weakened denylist omits protected paths: {', '.join(missing)}")
        if not isinstance(prompt, str) or "\x00" in prompt or not prompt.strip(): raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/prompt", "custom prompt must be non-empty UTF-8 text without NUL", "input_error")
        try: raw = prompt.encode("utf-8")
        except UnicodeEncodeError as exc: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/prompt", f"invalid UTF-8 prompt: {exc}", "input_error") from exc
        if len(raw) > MAX_CUSTOM_PROMPT_BYTES: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/prompt", f"custom prompt exceeds {MAX_CUSTOM_PROMPT_BYTES} bytes", "input_error")
        canon_deny = tuple(sorted(set(provided))); _check_custom_prompt_denylist(prompt, canon_deny, _protected_patterns({"forbidden": canon_deny})); return raw, canon_deny
    def custom_dispatch(self, *, dispatch_id: str, target: str, mode: str, worker_type: object, artifact_kind: object, stage: object, expected_stage: object, prompt: object, denylist: object, runner: dispatch.Runner, timeout_s: int = 120, attempt: int = 1, drawing_id: str | None = None, drawing_revision: int | None = None, prompt_rel_path: str | None = None, now: datetime | None = None, ledger: ledger_store.Ledger | None = None, actor: dict[str, str] | None = None) -> CustomDispatchReceipt:
        at = self.preview._resolve_now(now)
        try: did, tinfo, rel = dispatch._require_dispatch_id(dispatch_id), dispatch._normalize_target(target), dispatch._relative_posix(prompt_rel_path or f"dispatch/custom/{dispatch_id}/prompt.md", "prompt_rel_path")
        except dispatch.DispatchError as exc: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/dispatch", exc.detail, "input_error") from exc
        if not isinstance(runner, dispatch.Runner) or runner.channel not in dispatch.CHANNELS or not isinstance(runner.vendor, str) or not runner.vendor.strip() or not isinstance(runner.model, str) or not runner.model.strip() or type(runner.readonly) is not bool or type(timeout_s) is not int or timeout_s <= 0: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/runner", "invalid runner or positive integer timeout_s required", "input_error")
        if (tinfo.code_like and tinfo.drawing_id is None) or (drawing_id and tinfo.drawing_id and drawing_id != tinfo.drawing_id): raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/target", f"invalid or conflicting target {target!r}", "input_error")
        if ledger is not None and (not isinstance(ledger, ledger_store.Ledger) or Path(ledger.dir).resolve() != (self.preview.root / "ledger").resolve()): raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/ledger", "injected ledger must belong to validator project root", "input_error")
        bound_id = drawing_id or tinfo.drawing_id; pin, block, _, _, _, _ = self._resolve_drawing(bound_id, at, revision=drawing_revision)
        raw, canon_deny = self.validate(mode=mode, attempt=attempt, worker_type=worker_type, artifact_kind=artifact_kind, stage=stage, expected_stage=expected_stage, prompt=prompt, denylist=denylist, drawing_id=bound_id, revision=drawing_revision, now=at, block=block)
        pats = _protected_patterns({"forbidden": canon_deny})
        if _matches_forbidden(rel, pats) is not None or _match_glob_literal(rel, frozenset(p for p in pats if any(c in p for c in "*?["))): raise _deny_err(f"/{rel}", f"prompt path hits protected denylist: {rel}")
        store, initiator = ledger or ledger_store.Ledger(self.preview.root, clock_source=self.preview.now_fn), dispatch._ACTOR if actor is None else actor
        if not isinstance(initiator, dict): raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/actor", "actor must be a dict", "input_error")
        dispatch.require_initiator(store, initiator, dispatch.REQUESTED, did)
        spec = dispatch.DispatchSpec(did, "worker", tinfo.text, runner, timeout_s, rel, sha256_hex(raw), worker_type=str(worker_type), artifact_kind=str(artifact_kind), stage=str(stage), drawing_id=None if pin is None else pin.drawing_id, drawing_revision=None if pin is None else pin.revision)
        with store.locked():
            locked_all = store.verified_events()
            if any(e["type"] == dispatch.REQUESTED and e["payload"].get("dispatch_id") == did for e in locked_all): raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/dispatch_id", f"dispatch_id {did} already exists", "conflict")
            if pin is not None:
                locked_at = ledger_time_view.visible_prefix(locked_all, store.gate_time(lambda: at), role_filter=lambda e: e["actor"]["role"] in ledger_core.allowed_roles(e["type"]))
                if self._select_pin(locked_at, pin.drawing_id, drawing_revision) != pin: raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/drawing", f"{pin.drawing_id} active or registered pin changed before commit", "conflict")
                if closed := dispatch._drawing_closed_reason(SimpleNamespace(verified_events=lambda: locked_at), spec if tinfo.drawing_id == pin.drawing_id else dispatch.DispatchSpec(did, "worker", pin.drawing_id, runner, timeout_s, rel, spec.prompt_sha256)): raise CustomDispatchError("E_FIELD_OUT_OF_RANGE", "/drawing", closed, "conflict")  # type: ignore[arg-type]
            _write_new_pinned(self.preview.root, rel, raw)
            try: ev = dispatch.request(store, spec, store.legacy_stamp(at.isoformat()), locked=True, actor=initiator)
            except BaseException:
                persisted = True
                with suppress(Exception): persisted = any(e["type"] == dispatch.REQUESTED and e["payload"].get("dispatch_id") == did for e in store.verified_events())
                if not persisted:
                    with suppress(OSError): (self.preview.root / rel).unlink()
                raise
        return CustomDispatchReceipt(did, mode, attempt, tinfo.text, str(worker_type), str(artifact_kind), str(stage), rel, spec.prompt_sha256, canon_deny, ev["seq"], ev["at"])
def validated_prepare(prepare_fn: Callable[..., Any]) -> Callable[..., Any]:
    def _prepare(root: Path, now: Callable[[], datetime], *, dispatch_id: str, run_id: str, guidance: str = "", **redispatch: Any) -> Any:
        svc = PreviewService(root); verified, pin1, task1 = svc._validate_active_bound(guidance, now=now())
        if redispatch and redispatch.get("dispatch_target") != f"{pin1.drawing_id}/{task1}": raise _err("/task_id", "explicit target does not match the active task")
        def revalidate(at):
            if svc._validate_active_bound(verified, now=at) != (verified, pin1, task1): raise _err("/drawing", "active drawing pin or guidance changed during dispatch preparation")
        if any(param.kind == Parameter.VAR_KEYWORD or (param.name == "pre_probe" and param.kind in (Parameter.POSITIONAL_OR_KEYWORD, Parameter.KEYWORD_ONLY)) for param in signature(prepare_fn).parameters.values()): redispatch["pre_probe"] = lambda: revalidate(now())
        with worker_prompt.capture_rendered_prompts() as rendered_prompts: prepared = prepare_fn(root, now, dispatch_id=dispatch_id, run_id=run_id, guidance=verified, **redispatch); revalidate(at2 := now())
        if not isinstance(prompt := getattr(prepared, "prompt", None), str) or not prompt: raise _err("/prompt", "prepared dispatch must provide a text prompt")
        if not rendered_prompts or prompt not in rendered_prompts: raise _err("/prompt", "dispatched prompt was not produced by shared render_worker_prompt")
        if next((t.prompt for t in svc._render_preview(pin1.drawing_id, at2, dispatch_id=dispatch_id, run_id=run_id, rel_run_dir=prepared.run_dir.relative_to(prepared.root).as_posix() if hasattr(prepared, "run_dir") and hasattr(prepared, "root") else None, expected_pin=pin1, only_task=task1).tasks if t.task_id == task1), None) != prompt: raise _err("/prompt", "dispatched prompt diverged from preview source")
        return prepared
    return _prepare
def preview_drawing(root: str | Path, drawing_id: str, *, now: datetime) -> DrawingPreview: return PreviewService(root).preview_drawing(drawing_id, now=now)
def write_task_guidance(root: str | Path, drawing_id: str, task_id: str, guidance: str, *, now: datetime) -> GuidanceReceipt: return PreviewService(root).write_task_guidance(drawing_id, task_id, guidance, now=now)
def custom_dispatch(root: str | Path, *, now: datetime, **kwargs: Any) -> CustomDispatchReceipt: return CustomDispatchValidator(root).custom_dispatch(now=now, **kwargs)
