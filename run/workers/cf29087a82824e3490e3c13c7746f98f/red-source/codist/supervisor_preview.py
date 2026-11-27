"""Pre-kickoff offline drawing prompt preview and additive task_guidance management (REQ-175)."""
from __future__ import annotations

import re, time
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from . import (deferred_resume, drawing_parse, drawing_registry, drawing_schema, ledger_core, ledger_query,
               ledger_store, ledger_view, ownership, supervisor_queue, worker_prompt)
from .canonical import sha256_hex
from .worker_prompt import (
    Category, DISPATCH_ID_PLACEHOLDER, GUIDANCE_HEADER, LOCAL_LOCK_NAME, MAX_GUIDANCE_BYTES, PROMPT_HEADER, RUN_ID_PLACEHOLDER, PromptIOError as PreviewError,
    authority_io_err as _authority_io_err, guidance_link_err as _guidance_link_err, io_err as _err, is_link as _is_link, lock_task_dir as _lock_task_dir,
    mkdir_checked as _mkdir_checked, pin_dir as _pin_dir, posix_read_pinned as _posix_read_pinned, read_pinned as _read_pinned, write_replace_pinned as _write_replace_pinned,
)
PREVIEW_SCHEMA, GUIDANCE_FILENAME, READONLY_SECTION = "codist/supervisor-preview@1", "task_guidance.md", "## 只读引用"
_TASK_ID = re.compile(r"T[0-9]+")
_FIELDS = r"scope|forbidden|steps|done_when|must_not|deliverables|expected|declarations|drawing_hash|traces|confirmation"
_EN_META = re.compile(rf"(?<![A-Za-z0-9_-])(?:{_FIELDS}|denylist)(?![A-Za-z0-9_-])", re.I)
_ZH_META = re.compile(r"禁写集|禁止写集|契约字段|图纸哈希")
_AUTH_HEADER = re.compile(r"^\s*(?:Route|L1|L2|Authority|Registered\s+gates|Dispatch\s+ID|Run\s+ID)\s*:", re.I)
_MACHINE_FENCE, _RO_LINE = re.compile(r"^\s*(?:`{3,}|~{3,})\s*codist-", re.I), re.compile(r"^- ([A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*/?)\Z")
_TOK_SPLIT = re.compile(r"""[\s`'"()（）{}<>,;；。，、:：\[\]「」『』*]+""")
_RAW_SPLIT, _EDGE_CJK = re.compile(r"""[\s`'"()（）{}<>,;；。，、:：「」『』]+"""), re.compile(r"^[\u4e00-\u9fff]+|[\u4e00-\u9fff]+$")
_BASE_FORBIDDEN = (
    "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "reqdiscuss/**", "docs/plan.milestones.json", "plan.milestones.json",
    "docs/milestones.draft.md", "milestones.draft.md", "docs/prd-contract-baseline.json", "prd-contract-baseline.json", "drawings/registry.json",
    "registry.json", "dispatch/**/dry-run.md", "reviews/**/*.placeholder.json", "dispatch/briefs/**", "src/codist/supervisor_wake.py",
)

@dataclass(frozen=True, slots=True)
class TaskPreview:
    task_id: str; target: str; kind: str; title: str; route: dict[str, Any]; l1_bytes: int
    guidance_path: str; has_guidance: bool; guidance_sha256: str | None; prompt: str; prompt_sha256: str
@dataclass(frozen=True, slots=True)
class DrawingPreview:
    drawing_id: str; revision: int; drawing_hash: str; milestone: str | None
    prd: dict[str, Any]; arch: dict[str, Any]; at: str; tasks: tuple[TaskPreview, ...]; schema: str = PREVIEW_SCHEMA
    def document(self) -> dict[str, Any]: return {**asdict(self), "ok": True}
@dataclass(frozen=True, slots=True)
class GuidanceReceipt:
    drawing_id: str; revision: int; task_id: str; target: str; guidance_path: str
    guidance_sha256: str; drawing_hash_before: str; drawing_hash_after: str; hash_unchanged: bool; at: str

def render_preview_text(preview: DrawingPreview) -> str:
    rows = [f"\n## {i.task_id} [{i.kind}] {i.title} (guidance={'yes' if i.has_guidance else 'no'})\n{i.prompt.rstrip(chr(10))}" for i in preview.tasks]
    return "\n".join([f"# Preview {preview.drawing_id} rev{preview.revision} ({preview.drawing_hash})", *rows])

def _norm_path(raw: str) -> str:
    return re.sub(r"^(?:\./)+", "", raw.strip().replace("\\", "/").lower()).rstrip("/")

def _protected_patterns(block: Mapping[str, Any]) -> tuple[str, ...]:
    pats: set[str] = set()
    for raw in (*_BASE_FORBIDDEN, *(block.get("forbidden") or ())):
        if isinstance(raw, str) and (p := _norm_path(raw)):
            pats.update((p, *([p.replace("/**/", "/")] if "/**/" in p else ()), *([p[3:]] if p.startswith("**/") else ()),
                         *([f"**/{p}"] if "/" not in p and not any(c in p for c in "*?[") else ())))
    return tuple(sorted(pats))

def _matches_forbidden(token: str, patterns: tuple[str, ...]) -> bool:
    for cand in (token, _EDGE_CJK.sub("", token)):
        if not (probe := _norm_path(cand)): continue
        if ("/" in cand or "\\" in cand) and (probe in patterns or ownership.is_forbidden(probe, patterns)): return True
        if "/" not in cand and "\\" not in cand and any(not p.endswith("/**") and ownership.is_forbidden(probe, (p,)) for p in patterns): return True
    return False
def _match_glob_literal(raw: str, glob_pats: frozenset[str]) -> str | None:
    s = raw.rstrip(".,;:!?")
    return next((c for c in (raw, _EDGE_CJK.sub("", raw), s, _EDGE_CJK.sub("", s)) if _norm_path(c) in glob_pats), None)
def validate_task_guidance(guidance: object, block: Mapping[str, Any], task: Mapping[str, Any]) -> str:
    if not isinstance(guidance, str) or "\x00" in (norm := guidance.replace("\r\n", "\n").replace("\r", "\n")) or not norm.strip():
        raise _err("/task_guidance", "task_guidance must be non-empty UTF-8 text without NUL", "input_error")
    try: raw_in, raw_out = guidance.encode("utf-8"), (final_text := norm.strip() + "\n").encode("utf-8")
    except UnicodeEncodeError as exc: raise _err("/task_guidance", f"invalid UTF-8: {exc}", "input_error") from exc
    if len(raw_in) > MAX_GUIDANCE_BYTES or len(raw_out) > MAX_GUIDANCE_BYTES: raise _err("/task_guidance", f"task_guidance exceeds {MAX_GUIDANCE_BYTES} bytes", "input_error")
    lines, pats = norm.splitlines(), _protected_patterns(block)
    glob_pats, split = frozenset(p for p in pats if any(c in p for c in "*?[")), next((i for i, l in enumerate(lines) if l.strip() == READONLY_SECTION), len(lines))
    for line in lines[:split]:
        if _AUTH_HEADER.match(line) or _MACHINE_FENCE.match(line): raise _err("/task_guidance", "task_guidance 正文禁止伪造提示词权威段头或机器围栏")
        if _ZH_META.search(line) or _EN_META.search(line): raise _err("/task_guidance", "task_guidance 正文禁止出现契约元字段标识符或中文同义词")
        for raw in (t for t in _RAW_SPLIT.split(line) if t):
            if hit := _match_glob_literal(raw, glob_pats): raise _err("/task_guidance", f"task_guidance 正文禁止出现受保护路径（请放入 {READONLY_SECTION}）：{hit}")
        for tok in (t.rstrip(".,;:!?") for t in _TOK_SPLIT.split(line) if t):
            if tok and _matches_forbidden(tok, pats): raise _err("/task_guidance", f"task_guidance 正文禁止出现受保护路径（请放入 {READONLY_SECTION}）：{tok}")
    for line in lines[split + 1:]:
        if not line.strip(): continue
        m = _RO_LINE.fullmatch(line)
        if m is None or not (("/" in (p := m.group(1)) or "." in p) and all(s and s not in (".", "..") for s in p.rstrip("/").split("/"))):
            raise _err("/task_guidance", f"{READONLY_SECTION} 仅允许每行一条 `- <仓库相对路径>`：{line.strip()}")
    return final_text

def _safe_read_guidance(root: Path, drawing_id: str, task_id: str) -> str | None:
    logical = f"/dispatch/{drawing_id}/{task_id}/{GUIDANCE_FILENAME}"
    with _pin_dir(root, ("dispatch", drawing_id, task_id), create=False, logical=logical) as pinned:
        raw = None if pinned is None else _read_pinned(pinned, GUIDANCE_FILENAME, logical)
    if raw is None: return None
    if len(raw) > MAX_GUIDANCE_BYTES: raise _err(logical, f"guidance exceeds {MAX_GUIDANCE_BYTES} bytes")
    try: return raw.decode("utf-8")
    except UnicodeDecodeError as exc: raise _err(logical, f"invalid UTF-8 guidance: {exc}", "input_error") from exc

class PreviewService:
    def __init__(self, root: str | Path, *, now_fn: Callable[[], datetime] | None = None) -> None:
        if _is_link(raw_root := Path(root)): raise _err("/root", "project root symlink or reparse point rejected")
        try: ok_dir = raw_root.is_dir()
        except OSError as exc: raise _authority_io_err(exc, "/root", "cannot inspect project root") from exc
        if not ok_dir: raise _err("/root", "project root must be an existing directory", "input_error")
        self.root, self.now_fn = raw_root.resolve(), now_fn
    def _resolve_now(self, now: datetime | None) -> datetime:
        c = now if now is not None else (self.now_fn() if self.now_fn is not None else None)
        if not isinstance(c, datetime) or c.tzinfo is None or c.utcoffset() is None: raise _err("/now", "an injected timezone-aware clock is required", "input_error")
        return c
    def _load_events(self, at: datetime) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        if _is_link(ledger_dir := self.root / "ledger"): raise _err("/ledger", "ledger directory cannot be a link")
        if not ledger_dir.exists() or ledger_store.empty_skeleton(self.root): return [], []
        for attempt in range(3):
            try: return ledger_query.load_verified_events(self.root, now=at)
            except OSError as exc: raise _authority_io_err(exc, "/ledger", "ledger I/O error") from exc
            except (ledger_core.LedgerError, ValueError, RecursionError) as exc:
                if isinstance(exc.__cause__, OSError) and not isinstance(exc.__cause__, FileNotFoundError): raise _authority_io_err(exc.__cause__, "/ledger", "ledger I/O error") from exc
                if attempt < 2 and isinstance(exc, ledger_core.LedgerError): time.sleep(0.005); continue
                raise _err("/ledger", f"ledger verification failed: {exc}", "input_error" if isinstance(exc, RecursionError) else "business_reject") from exc
        raise AssertionError("unreachable")
    def _read_drawing_source(self, path: Path, pin: supervisor_queue.DrawingPin, *, strict_same_rev: bool, expected_sha: str | None = None) -> tuple[dict[str, Any], Path, str] | None:
        if _is_link(path): raise _err("/drawing", "drawing file cannot be a link")
        try: raw = path.read_bytes()
        except FileNotFoundError: return None
        except OSError as exc: raise _authority_io_err(exc, "/drawing", "cannot read drawing file") from exc
        raw_sha = sha256_hex(raw)
        if expected_sha is not None and raw_sha != expected_sha: raise _err("/drawing", "registered drawing bytes changed before guidance commit")
        try:
            blk, err = drawing_parse.parse_document(raw.decode("utf-8"))
            h = None if (blk is None or err or (blk.get("drawing_id"), blk.get("revision")) != (pin.drawing_id, pin.revision)) else drawing_schema.drawing_hash(blk)
        except (UnicodeError, ValueError, TypeError, RecursionError) as exc: raise _err("/drawing", f"cannot parse drawing file: {exc}", "input_error") from exc
        if h is None or (h != pin.drawing_hash and not strict_same_rev): return None
        if h != pin.drawing_hash: raise _err("/drawing", f"{pin.drawing_id} rev{pin.revision} working drawing hash mismatch")
        return blk, path, raw_sha
    def _load_registered_drawing(self, drawing_id: object, at: datetime, *, expected_pin: supervisor_queue.DrawingPin | None = None,
                                 snapshot: tuple[list[dict[str, Any]], list[dict[str, Any]]] | None = None) -> tuple[Any, ...]:
        if not isinstance(drawing_id, str) or not supervisor_queue.DRAWING_ID.fullmatch(drawing_id): raise _err("/drawing", f"{drawing_id!r} is not a valid drawing id", "input_error")
        verified, events = self._load_events(at) if snapshot is None else snapshot
        reg_map = supervisor_queue.drawing_facts(events).registered
        pin = (reg_map.get((expected_pin.drawing_id, expected_pin.revision)) if expected_pin is not None
               else max((p for p in reg_map.values() if p.drawing_id == drawing_id), key=lambda p: p.revision, default=None))
        if pin is None or (expected_pin is not None and pin != expected_pin): raise _err("/drawing", f"{drawing_id} is not registered at {at.isoformat()}")
        ddir, rpath = self.root / "drawings", self.root / drawing_registry.REGISTRY_PATH
        if _is_link(ddir) or _is_link(rpath): raise _err("/drawing", "drawings directory or REGISTRY.json cannot be a link")
        if rpath.exists():
            try: entry = drawing_registry.find_entry(drawing_registry.load_registry(self.root), pin.drawing_id, pin.revision)
            except OSError as exc: raise _authority_io_err(exc, "/drawing", "cannot read drawing registry") from exc
            except (RuntimeError, UnicodeError, ValueError, RecursionError) as exc: raise _err("/drawing", str(exc), "input_error") from exc
            if entry is None or entry.get("drawing_hash") != pin.drawing_hash: raise _err("/drawing", f"{drawing_id} rev{pin.revision} registry hash mismatch")
        loaded = self._read_drawing_source(ddir / f"{pin.drawing_id}.md", pin, strict_same_rev=True)
        if loaded is None:
            if _is_link(adir := ddir / "archive"): raise _err("/drawing", "drawings archive directory cannot be a link")
            loaded = self._read_drawing_source(adir / f"{pin.drawing_id}.rev{pin.revision}.md", pin, strict_same_rev=False)
        if loaded is None or not isinstance(loaded[0].get("tasks"), list) or not loaded[0]["tasks"]: raise _err("/drawing", f"registered drawing source unavailable for {drawing_id}")
        block, src_path, src_sha = loaded
        prd_pin, arch_pin = block.get("prd"), ((block.get("architecture") or {}).get("arch") if isinstance(block.get("architecture"), Mapping) else None)
        if not isinstance(prd_pin, Mapping) or not isinstance(arch_pin, Mapping): raise _err("/drawing/pins", "drawing must declare PRD and ARCH pins")
        pk, ak = (prd_pin.get("id"), prd_pin.get("rev"), prd_pin.get("hash")), (arch_pin.get("arch_id"), arch_pin.get("revision"), arch_pin.get("hash"))
        if not (any(e["type"] == "prd.registered" and (e["payload"].get("prd_id"), e["payload"].get("revision"), e["payload"].get("prd_hash")) == pk for e in events)
                and any(e["type"] == "arch.registered" and (e["payload"].get("arch_id"), e["payload"].get("revision"), e["payload"].get("arch_hash")) == ak for e in events)):
            raise _err("/drawing/pins", "drawing PRD/ARCH pin is not registered in ledger")
        try: prd, arch = worker_prompt.load_registered_pins(self.root, prd_pin, arch_pin)
        except OSError as exc: raise _authority_io_err(exc, "/drawing/pins", "cannot read authority pin") from exc
        except (worker_prompt.WorkerError, KeyError, TypeError, AttributeError) as exc:
            raise _err("/drawing/pins", str(exc), "business_reject" if isinstance(exc, worker_prompt.WorkerError) else "input_error") from exc
        return pin, block, prd, arch, verified, events, (src_path, src_sha)
    def _render_preview(self, drawing_id: str, at: datetime, *, dispatch_id: str = DISPATCH_ID_PLACEHOLDER, run_id: str = RUN_ID_PLACEHOLDER,
                        rel_run_dir: str | None = None, expected_pin: supervisor_queue.DrawingPin | None = None, only_task: str | None = None) -> DrawingPreview:
        pin, block, prd, arch, verified, events, _ = self._load_registered_drawing(drawing_id, at, expected_pin=expected_pin)
        rows = worker_prompt.project_drawing_tasks(self.root, pin.drawing_id, pin.revision, pin.drawing_hash, block, verified, events, now=at, only_task=only_task)
        previews: list[TaskPreview] = []
        for row in rows:
            tid, task = row["task_id"], row["task"]
            try: ev = worker_prompt.code_evidence(prd, arch, block, task)
            except (worker_prompt.WorkerError, KeyError, TypeError, AttributeError) as exc:
                raise _err(f"/tasks/{tid}", str(exc), "business_reject" if isinstance(exc, worker_prompt.WorkerError) else "input_error") from exc
            grel, graw = f"dispatch/{row['target']}/{GUIDANCE_FILENAME}", _safe_read_guidance(self.root, pin.drawing_id, tid)
            if graw is not None: validate_task_guidance(graw, block, task)
            prompt = worker_prompt.render_worker_prompt(row["route"], row["l1"], row["l2"], {**ev, "forbidden": row["forbidden"]},
                                                        dispatch_id=dispatch_id, run_id=run_id, rel_run_dir=rel_run_dir, gates=row["gates"], guidance=graw)
            gsha = None if graw is None else sha256_hex(graw.encode("utf-8"))
            previews.append(TaskPreview(tid, row["target"], row["kind"], str(task.get("title") or ""), row["route"],
                                        len(row["l1"]), grel, graw is not None, gsha, prompt, sha256_hex(prompt.encode("utf-8"))))
        return DrawingPreview(pin.drawing_id, pin.revision, pin.drawing_hash, block.get("milestone"),
                              dict(block["prd"]), dict(block["architecture"]["arch"]), at.isoformat(), tuple(previews))
    def preview_drawing(self, drawing_id: str, *, now: datetime | None = None) -> DrawingPreview: return self._render_preview(drawing_id, self._resolve_now(now))
    def _validate_active_bound(self, guidance: str = "", *, now: datetime | None = None) -> tuple[str, supervisor_queue.DrawingPin, str]:
        at = self._resolve_now(now)
        verified, events = self._load_events(at)
        if (active := supervisor_queue.drawing_facts(events).active) is None: raise _err("/drawing", "no active registered drawing")
        pin, block, _, _, _, _, _ = self._load_registered_drawing(active.drawing_id, at, expected_pin=active, snapshot=(verified, events))
        _, _, tfd, valid_act = ledger_view._drawing(events)
        scopes = deferred_resume.task_scopes(verified, {e["seq"] for e in events})
        if not (tid := ledger_view._task_snapshot(events, {"id": pin.drawing_id, "rev": pin.revision}, scopes, tfd, valid_act)[0]): raise _err("/task_id", "no active task for guidance validation")
        if (disk := _safe_read_guidance(self.root, pin.drawing_id, tid)) is None and not guidance: return "", pin, tid
        if disk != guidance: raise _err("/task_guidance", "task_guidance changed or unreadable during dispatch preparation")
        ts = block.get("tasks"); validate_task_guidance(disk, block, next((r for r in (ts if isinstance(ts, list) else ()) if isinstance(r, Mapping) and r.get("task_id") == tid), {}))
        return disk, pin, tid
    def validate_active_guidance(self, guidance: str = "", *, now: datetime | None = None) -> str: return self._validate_active_bound(guidance, now=now)[0]
    def write_task_guidance(self, drawing_id: str, task_id: str, guidance: str, *, now: datetime | None = None) -> GuidanceReceipt:
        at = self._resolve_now(now)
        if not isinstance(task_id, str) or not _TASK_ID.fullmatch(task_id): raise _err("/task_id", f"invalid task id {task_id!r}", "input_error")
        pin, block, _, _, _, _, (src_path, src_sha) = self._load_registered_drawing(drawing_id, at)
        ts = block.get("tasks"); task = next((r for r in (ts if isinstance(ts, list) else ()) if isinstance(r, Mapping) and r.get("task_id") == task_id), None)
        if task is None: raise _err("/task_id", f"task {task_id} not found in {drawing_id}")
        raw, rel = validate_task_guidance(guidance, block, task).encode("utf-8"), f"dispatch/{pin.drawing_id}/{task_id}/{GUIDANCE_FILENAME}"
        def check_source() -> None:
            if self._read_drawing_source(src_path, pin, strict_same_rev=True, expected_sha=src_sha) is None: raise _err("/drawing", "registered drawing source changed before guidance commit")
        with _pin_dir(self.root, ("dispatch", pin.drawing_id, task_id), create=True, logical=f"/{rel}") as pinned:
            assert pinned is not None
            with _lock_task_dir(pinned, f"/dispatch/{pin.drawing_id}/{task_id}/{LOCAL_LOCK_NAME}"):
                check_source()
                _write_replace_pinned(pinned, GUIDANCE_FILENAME, raw, f"/{rel}", check_source)
        return GuidanceReceipt(pin.drawing_id, pin.revision, task_id, f"{pin.drawing_id}/{task_id}", rel,
                               sha256_hex(raw), pin.drawing_hash, pin.drawing_hash, True, at.isoformat())

def validated_prepare(prepare_fn: Callable[..., Any]) -> Callable[..., Any]:
    def _prepare(root: Path, now: Callable[[], datetime], *, dispatch_id: str, run_id: str, guidance: str = "") -> Any:
        svc = PreviewService(root)
        verified, pin1, task1 = svc._validate_active_bound(guidance, now=now())
        with worker_prompt.capture_rendered_prompts() as rendered_prompts:
            prepared = prepare_fn(root, now, dispatch_id=dispatch_id, run_id=run_id, guidance=verified)
        at2 = now()
        verified2, pin2, task2 = svc._validate_active_bound(verified, now=at2)
        if (pin1, task1, verified) != (pin2, task2, verified2): raise _err("/drawing", "active drawing pin or guidance changed during dispatch preparation")
        prompt = getattr(prepared, "prompt", None)
        if not isinstance(prompt, str) or not prompt: raise _err("/prompt", "prepared dispatch must provide a text prompt")
        if not rendered_prompts or prompt not in rendered_prompts: raise _err("/prompt", "dispatched prompt was not produced by shared render_worker_prompt")
        rel_dir = prepared.run_dir.relative_to(prepared.root).as_posix() if hasattr(prepared, "run_dir") and hasattr(prepared, "root") else None
        preview = svc._render_preview(pin1.drawing_id, at2, dispatch_id=dispatch_id, run_id=run_id, rel_run_dir=rel_dir, expected_pin=pin1, only_task=task1)
        if next((t.prompt for t in preview.tasks if t.task_id == task1), None) != prompt: raise _err("/prompt", "dispatched prompt diverged from preview source")
        return prepared
    return _prepare
def preview_drawing(root: str | Path, drawing_id: str, *, now: datetime) -> DrawingPreview: return PreviewService(root).preview_drawing(drawing_id, now=now)
def write_task_guidance(root: str | Path, drawing_id: str, task_id: str, guidance: str, *, now: datetime) -> GuidanceReceipt:
    return PreviewService(root).write_task_guidance(drawing_id, task_id, guidance, now=now)
