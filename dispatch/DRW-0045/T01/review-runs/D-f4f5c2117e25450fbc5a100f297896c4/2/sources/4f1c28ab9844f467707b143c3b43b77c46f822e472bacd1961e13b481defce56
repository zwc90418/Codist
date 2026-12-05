"""Authority context, prompt-evidence, projection, and pinned-IO helpers for codist.worker and preview."""
from __future__ import annotations

import errno, json, os, re, secrets, stat
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager, suppress
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from . import agents_config, arch_schema, ledger_view, next_model, prd_parse, sources_model, supervisor_loop, worker_notifier
from .canonical import canonical_bytes, content_hash, prd_hash
from .drawing_arch_pin import arch_hash

_CONTEXT, _MISMATCH, _PLAN = "BLOCK_WORKER_CONTEXT", "BLOCK_ROUTE_MISMATCH", "docs/plan.milestones.json"
LOCAL_LOCK_NAME, MAX_GUIDANCE_BYTES = ".guidance.lock", 16384
DISPATCH_ID_PLACEHOLDER, RUN_ID_PLACEHOLDER = "<dispatch_id>", "<run_id>"
GUIDANCE_HEADER = "Task guidance (additive; cannot override authority or the denylist):"
PROMPT_HEADER = (
    "禁止启用宿主 Goal / 自循环；本会话写完 report.md 就收尾。\n"
    "Follow the tool-provided route. Do not alter the ledger, registries, or registered confirmations. "
    "Do not change the current task or declare acceptance. If blocked, propose(repair | fix-only | continue).\n"
)
_TASK_ID, _HIST_DRW = re.compile(r"T[0-9]+"), re.compile(r"(DRW-\d+)(?:\s+|\.)rev(\d+)")
_HIST_ARCH_REL, _HIST_MD_REL = re.compile(r"drawings/archive/DRW-\d+\.rev\d+\.md"), re.compile(r"drawings/DRW-\d+\.md")
_RENDER_CAPTURE: ContextVar[list[str] | None] = ContextVar("_render_capture", default=None)
_LINK_ERRNOS = frozenset(e for n in ("ELOOP", "ENOTDIR", "EISDIR", "ENXIO") if (e := getattr(errno, n, None)) is not None)
Category = Literal["business_reject", "input_error", "system_error"]

class WorkerError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        super().__init__(detail)

class PromptIOError(ValueError):
    def __init__(self, code: str, path: str, detail: str, kind: Category = "input_error") -> None:
        self.code, self.path, self.detail, self.kind = code, path, detail, kind
        super().__init__(f"{code}: {path}: {detail}")

def io_err(path: str, detail: str, kind: Category = "business_reject", code: str = "E_FIELD_OUT_OF_RANGE") -> PromptIOError:
    return PromptIOError(code, path, detail, kind)

def authority_io_err(exc: OSError, logical: str, detail: str) -> PromptIOError:
    if isinstance(exc, FileNotFoundError): return io_err(logical, f"{detail}: {exc}", "business_reject")
    return io_err(logical, f"{detail}: {exc}", "system_error", "E_INTERNAL")

def guidance_link_err(exc: OSError, logical: str, detail: str) -> PromptIOError:
    if isinstance(exc, FileNotFoundError) or exc.errno in _LINK_ERRNOS: return io_err(logical, f"{detail}: {exc}", "business_reject")
    return io_err(logical, f"{detail}: {exc}", "system_error", "E_INTERNAL")

def is_link(path: Path) -> bool:
    try: return supervisor_loop._is_link(path.lstat())
    except (FileNotFoundError, NotADirectoryError): return False
    except OSError as exc: raise guidance_link_err(exc, str(path), "cannot stat path") from exc

def mkdir_checked(fn: Callable[[], None], logical: str) -> None:
    try: fn()
    except FileExistsError: pass
    except OSError as exc: raise authority_io_err(exc, logical, "cannot create directory") from exc

def _fdopen_owned(fd: int, mode: str, *, fdopen_fn: Callable[..., Any] | None = None, close_fn: Callable[[int], None] | None = None) -> Any:
    try: return (os.fdopen if fdopen_fn is None else fdopen_fn)(fd, mode)
    except BaseException:
        with suppress(OSError): (os.close if close_fn is None else close_fn)(fd)
        raise

def posix_read_pinned(pinned: tuple[Path, int | None], name: str, logical: str, *, opener: Callable[..., int] = os.open,
                      fstat_fn: Callable[[int], Any] = os.fstat, fdopen_fn: Callable[..., Any] = os.fdopen,
                      close_fn: Callable[[int], None] = os.close) -> bytes | None:
    try: fd = opener(name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), dir_fd=pinned[1])
    except FileNotFoundError: return None
    except OSError as exc: raise guidance_link_err(exc, logical, "cannot open guidance") from exc
    try:
        try:
            st = fstat_fn(fd)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink > 1: raise io_err(logical, "expected single-link regular file")
        except BaseException:
            with suppress(OSError): close_fn(fd)
            raise
        with _fdopen_owned(fd, "rb", fdopen_fn=fdopen_fn, close_fn=close_fn) as fh:
            return fh.read(MAX_GUIDANCE_BYTES + 1)
    except OSError as exc: raise authority_io_err(exc, logical, "cannot read guidance") from exc

if os.name == "nt":
    import msvcrt

    def _win_open(path: Path, access: int, share: int, disp: int, flags: int, *, want_dir: bool, single_link: bool,
                  logical: str, allow_missing: bool = False, osflags: int | None = None) -> int | None:
        try: h = supervisor_loop._win_open_info(path, access, share, disp, flags, want_dir=want_dir, single_link=single_link, logical=logical)[0]
        except FileNotFoundError:
            if allow_missing: return None
            raise io_err(logical, "directory not found" if want_dir else "file not found") from None
        except supervisor_loop.SupervisorLoopError as exc: raise io_err(logical, exc.message) from exc
        except OSError as exc: raise guidance_link_err(exc, logical, "cannot open path") from exc
        if osflags is None: return h
        try: return msvcrt.open_osfhandle(h, osflags | os.O_BINARY)
        except OSError as exc:
            supervisor_loop._k32.CloseHandle(h)
            raise authority_io_err(exc, logical, "cannot wrap file handle") from exc

    @contextmanager
    def pin_dir(root: Path, parts: tuple[str, ...], *, create: bool, logical: str) -> Iterator[tuple[Path, int | None] | None]:
        with ExitStack() as stack:
            cur = Path(root)
            for idx, part in enumerate((None, *parts)):
                if part is not None:
                    cur = cur / part
                    if create: mkdir_checked(cur.mkdir, logical)
                h = _win_open(cur, 0x80000000, 0x03, 3, supervisor_loop._FL_DIR, want_dir=True, single_link=False, logical=logical, allow_missing=(not create and idx > 0))
                if h is None:
                    yield None
                    return
                stack.callback(supervisor_loop._k32.CloseHandle, h)
            yield cur, None

    def read_pinned(pinned: tuple[Path, int | None], name: str, logical: str) -> bytes | None:
        fd = _win_open(pinned[0] / name, 0x80000000, 0x07, 3, 0, want_dir=False, single_link=True, logical=logical, allow_missing=True, osflags=os.O_RDONLY)
        if fd is None: return None
        try:
            with _fdopen_owned(fd, "rb") as fh: return fh.read(MAX_GUIDANCE_BYTES + 1)
        except OSError as exc: raise authority_io_err(exc, logical, "cannot read guidance") from exc
else:
    @contextmanager
    def pin_dir(root: Path, parts: tuple[str, ...], *, create: bool, logical: str) -> Iterator[tuple[Path, int | None] | None]:
        o_dir = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        with ExitStack() as stack:
            try: dfd = os.open(root, o_dir)
            except OSError as exc: raise guidance_link_err(exc, logical, "invalid root") from exc
            stack.callback(os.close, dfd)
            cur = Path(root)
            for part in parts:
                cur = cur / part
                if create: mkdir_checked(lambda p=part, d=dfd: os.mkdir(p, 0o700, dir_fd=d), logical)
                try: dfd = os.open(part, o_dir, dir_fd=dfd)
                except FileNotFoundError:
                    if not create:
                        yield None
                        return
                    raise io_err(logical, "directory not found") from None
                except OSError as exc: raise guidance_link_err(exc, logical, "symlink or invalid dir") from exc
                stack.callback(os.close, dfd)
            yield cur, dfd

    read_pinned = posix_read_pinned

@contextmanager
def lock_task_dir(pinned: tuple[Path, int | None], logical: str) -> Iterator[None]:
    try: fd = supervisor_loop._open_file_fd((pinned[0], pinned[1], None, None), LOCAL_LOCK_NAME, "lock", logical)
    except supervisor_loop.SupervisorLoopError as exc: raise io_err(logical, exc.message) from exc
    except OSError as exc: raise guidance_link_err(exc, logical, "symlink or invalid lock file") from exc
    locked = False
    try:
        try:
            if os.fstat(fd).st_size == 0: os.write(fd, b"\0")
        except OSError as exc: raise authority_io_err(exc, logical, "cannot prepare lock file") from exc
        try:
            supervisor_loop._flock_op(fd, acquire=True)
            locked = True
        except OSError as exc:
            detail = "task guidance lock busy" if supervisor_loop._is_lock_contention(exc) else f"task guidance lock failure: {exc}"
            raise io_err(logical, detail, "system_error", "E_INTERNAL") from exc
        yield
    finally:
        with suppress(OSError):
            if locked: supervisor_loop._flock_op(fd, acquire=False)
        with suppress(OSError): os.close(fd)

def write_replace_pinned(pinned: tuple[Path, int | None], name: str, data: bytes, logical: str,
                         pre_commit: Callable[[], None], post_commit: Callable[[], Any] | None = None) -> Any:
    tmp, dfd, created = f".{name}.{os.getpid()}.{secrets.token_hex(4)}.tmp", pinned[1], False
    try:
        fd = (_win_open(pinned[0] / tmp, 0x40000000, 0x03, 1, 0, want_dir=False, single_link=True, logical=logical, osflags=os.O_WRONLY)
              if os.name == "nt" else os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600, dir_fd=dfd))
        assert fd is not None
        created = True
        with _fdopen_owned(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        pre_commit()
        supervisor_loop._rotate_file((pinned[0], dfd, None, None), tmp, name, logical)
        created = False
        return post_commit() if post_commit is not None else None
    except BaseException as exc:
        if created:
            with suppress(OSError): os.unlink(tmp, dir_fd=dfd) if dfd is not None else (pinned[0] / tmp).unlink()
        if isinstance(exc, PromptIOError): raise
        if isinstance(exc, supervisor_loop.SupervisorLoopError): raise io_err(logical, exc.message) from exc
        if isinstance(exc, OSError): raise authority_io_err(exc, logical, "failed to write task guidance") from exc
        raise

def _read_block(path: Path, parser: Callable[[str], tuple[Any, Any]]) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
        block, findings = parser(text)
    except (UnicodeError, ValueError, TypeError, RecursionError) as exc:
        raise WorkerError(_CONTEXT, f"cannot parse {path.name}: {exc}") from exc
    if block is None or findings: raise WorkerError(_CONTEXT, f"cannot read the machine block in {path.name}")
    return block

def _registered_prd(root: Path, pin: Mapping[str, Any]) -> dict[str, Any]:
    rev = pin["revision"] if "revision" in pin else pin["rev"]
    path = root / "prd" / f"{pin['id']}.rev{rev}.json"
    try: raw = path.read_bytes()
    except FileNotFoundError:
        try: block: Any = _read_block(root / "prd" / f"{pin['id']}.md", prd_parse.parse_document)
        except FileNotFoundError as exc: raise WorkerError(_CONTEXT, f"PRD file not found for {pin['id']}: {exc}") from exc
    else:
        try: block = json.loads(raw)["machine"]
        except (UnicodeDecodeError, ValueError, KeyError, TypeError, RecursionError) as exc:
            raise WorkerError(_CONTEXT, f"invalid PRD snapshot {path.name}: {exc}") from exc
    try: matched = isinstance(block, Mapping) and (block.get("prd_id"), block.get("revision"), prd_hash(block)) == (pin["id"], rev, pin["hash"])
    except (ValueError, TypeError, RecursionError) as exc: raise WorkerError(_CONTEXT, f"invalid PRD block {path.name}: {exc}") from exc
    if not matched: raise WorkerError(_CONTEXT, f"registered PRD pin does not match {path.name}")
    return dict(block)

def _registered_arch(root: Path, pin: Mapping[str, Any]) -> dict[str, Any]:
    aid, rev = pin["id"] if "id" in pin else pin["arch_id"], pin["revision"]
    try:
        try: text = (root / "arch" / f"{aid}.rev{rev}.md").read_text(encoding="utf-8")
        except FileNotFoundError:
            try: text = (root / "arch" / f"{aid}.md").read_text(encoding="utf-8")
            except FileNotFoundError as exc: raise WorkerError(_CONTEXT, f"ARCH file not found for {aid}: {exc}") from exc
        block, findings = arch_schema.parse(text)
        matched = block is not None and not findings and (block.get("arch_id"), block.get("revision"), arch_hash(block)) == (aid, rev, pin["hash"])
    except (UnicodeError, ValueError, TypeError, RecursionError) as exc: raise WorkerError(_CONTEXT, f"cannot parse ARCH file for {aid}: {exc}") from exc
    if not matched: raise WorkerError(_CONTEXT, f"registered ARCH pin does not match {aid}")
    return block

def load_registered_pins(root: Path, prd_pin: Mapping[str, Any], arch_pin: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    return _registered_prd(root, prd_pin), _registered_arch(root, arch_pin)

def _summary(block, keys, pin):
    return {"pin": pin, **{key: block[key] for key in keys if key in block}}

def _requirements(root, facts, prd):
    if not prd and (draft := facts.get("prd_document")):
        prd = prd_parse.parse_document((root / draft).read_text(encoding="utf-8"))[0] or {}
    findings = sources_model.gate_findings(root, prd)
    outstanding, anchors = {item.get("anchor") for item in findings}, []
    for directory in sources_model.project_dirs(root):
        coverage, ordered = sources_model.load_coverage(directory), sources_model.project_anchors(directory)
        for anchor, following in zip(ordered, [*ordered[1:], {}]):
            entry = coverage.get(anchor["id"])
            if anchor["id"] in outstanding or not isinstance(entry, dict) or entry.get("verdict") in (None, "pending", "to_prd"):
                text = (directory / anchor["file"]).read_text(encoding="utf-8").splitlines()
                end = following["line"] - 1 if following.get("file") == anchor["file"] else len(text)
                anchors.append(dict(anchor, body="\n".join(text[anchor["line"] - 1:end])))
    return {"anchors": anchors, "coverage_gaps": findings, "prd_summary": _summary(prd, ("title", "goal", "undecided"), facts["prd"])}

def _linked(prd, req_refs, ac_refs=()):
    requirements = [row for row in prd.get("requirements", ()) if row["req_id"] in req_refs]
    links = set(ac_refs) | {ref for row in requirements for ref in row.get("acceptance", ())}
    acceptance = [row for row in prd.get("acceptance", ()) if row["ac_id"] in links]
    if set(req_refs) != {row["req_id"] for row in requirements} or links != {row["ac_id"] for row in acceptance}:
        raise WorkerError(_CONTEXT, "linked REQ/AC not found in the registered PRD")
    return {"requirements": requirements, "acceptance": acceptance}

def code_evidence(prd: Mapping[str, Any], arch: Mapping[str, Any], block: Mapping[str, Any], task: Mapping[str, Any]) -> dict[str, Any]:
    traces, decl, layout = task["traces"], task["declarations"], block["architecture"]
    paths = ({r["path"] for k in ("modified", "created", "retires") for r in decl.get(k, ()) if "path" in r}
             | {r["name"] for r in task.get("deliverables", ()) if r.get("kind") == "artifact"})
    mids = {s.split("#", 1)[0] for s in decl.get("authority_of", ())}
    local = [r for r in layout.get("modules", ()) if r["id"] in mids
             or any(n == r["path_prefix"] or n.startswith(r["path_prefix"].rstrip("/") + "/") for n in paths)]
    mids.update(r["id"] for r in local)
    modules = [r for r in arch["modules"] if r["id"] in mids]
    comps, layers = {r["component"] for r in modules}, {r["layer"] for r in modules + local}
    return {
        "current_task": task, **_linked(prd, traces.get("req_refs", ()), traces.get("ac_refs", ())),
        "module_constraints": {
            "drawing_modules": local, "arch_modules": modules,
            "components": [r for r in arch["components"] if r["id"] in comps],
            "layers": [r for r in arch["layers"] if r["id"] in layers],
            "forbidden_edges": [r for r in layout.get("forbidden_edges", ()) if r.get("from") in layers | mids or r.get("to") in layers | mids],
        },
    }

def _code_context(root, route, facts, l1):
    drawing, current = l1.get("active_drawing") or {}, l1.get("current_task") or {}
    block, task = facts["active_contract"], facts["current_task"]
    if (current.get("state") != "current" or drawing != {"id": block["drawing_id"], "rev": block["revision"]}
            or current.get("id") != task["task_id"] or task["kind"] != route["task_kind"]):
        raise WorkerError(_MISMATCH, "next target is not the active current_task")
    prd, arch = load_registered_pins(root, l1["pins"]["prd"], l1["pins"]["arch"])
    return code_evidence(prd, arch, block, task)

def _drawing_context(root, facts):
    plan, confirmation = json.loads((root / _PLAN).read_bytes()), facts["milestones"]
    if content_hash(plan) != confirmation["plan_digest"]: raise WorkerError(_CONTEXT, "milestone plan no longer matches its confirmation")
    pins = {kind: {"id": plan[kind]["id"], "revision": plan[kind]["rev"], "hash": plan[kind]["hash"]} for kind in ("prd", "arch")}
    for kind, pin in pins.items():
        if pin != facts[kind]: raise WorkerError(_CONTEXT, f"stale {kind.upper()} pin in confirmed milestone plan; reconfirm the plan")
    if (confirmation["prd_id"], confirmation["prd_rev"], confirmation["arch"]) != (plan["prd"]["id"], plan["prd"]["rev"], plan["arch"]):
        raise WorkerError(_CONTEXT, "milestone plan pins do not match the confirmation event")
    prd, arch = load_registered_pins(root, pins["prd"], pins["arch"])
    milestone = facts["milestone"]
    req_refs = [key for key, value in plan["requirement_milestone"].items() if value == milestone]
    if not req_refs: raise WorkerError(_CONTEXT, f"confirmed plan has no PRD scope for {milestone}")
    pin = {"arch_id": arch["arch_id"], "revision": arch["revision"], "hash": pins["arch"]["hash"]}
    return {"milestone": milestone, **_linked(prd, req_refs), "module_table": arch["modules"],
            "skeleton": {"milestone": milestone, "prd": plan["prd"], "architecture": {"arch": pin}, "scope": {"req_refs": sorted(req_refs)}, "tasks": []}}

def _context(root, route, facts, l1):
    role = route["worker_type"]
    if role == "code": return _code_context(root, route, facts, l1)
    if route["artifact_kind"] == "drawing": return _drawing_context(root, facts)
    prd = _registered_prd(root, facts["prd"]) if facts["prd"] else {}
    if role == "requirements": return _requirements(root, facts, prd)
    arch = _registered_arch(root, facts["arch"]) if facts["arch"] else {}
    prd_summary = _summary(prd, ("title", "goal", "constraints", "out_of_scope"), facts["prd"])
    if role == "arch":
        working = arch or (_read_block(root / "arch" / f"{facts['arch_candidate']['id']}.md", arch_schema.parse) if facts.get("arch_candidate") else None)
        return {"prd_summary": prd_summary, "current_arch": working,
                "directories": sorted(path.name for path in root.iterdir() if path.is_dir() and not path.name.startswith("."))}
    prd_summary["requirements"] = [{key: row[key] for key in ("req_id", "statement")} for row in prd["requirements"]]
    return {"prd_summary": prd_summary, "arch_summary": _summary(arch, ("title", "components", "target_state"), facts["arch"])}

def _projection_io_path(root: Path, exc: OSError, tier: int, drawing_id: str, revision: int) -> str:
    fname, rel = getattr(exc, "filename", None), None
    if isinstance(fname, (str, bytes, os.PathLike)) and fname:
        fpath = Path(os.fsdecode(fname))
        for base, cand in ((root, fpath), (Path(os.path.abspath(root)), Path(os.path.abspath(fpath)))):
            try:
                rel = cand.relative_to(base).as_posix()
                break
            except ValueError: continue
    if rel == "reviews/P2-DEBT.json": return "/reviews/P2-DEBT.json"
    if rel is not None and (_HIST_ARCH_REL.fullmatch(rel) or _HIST_MD_REL.fullmatch(rel)): return f"/{rel}"
    return "/reviews/P2-DEBT.json" if tier == 2 else f"/drawings/{drawing_id}.rev{revision}"

def project_drawing_tasks(root: Path, drawing_id: str, revision: int, drawing_hash: str, block: Mapping[str, Any],
                          verified: list[dict[str, Any]], events: list[dict[str, Any]], *, now: datetime,
                          only_task: str | None = None) -> list[dict[str, Any]]:
    forbidden = sorted(set(block.get("forbidden") or ()))
    reg = {"drawing_id": drawing_id, "revision": revision, "drawing_hash": drawing_hash,
           "prd": dict(block["prd"]), "milestone": block.get("milestone")}
    tasks = raw if isinstance(raw := block.get("tasks"), list) else []
    if only_task is not None:
        tasks = [t for t in tasks if isinstance(t, Mapping) and t.get("task_id") == only_task]
        if not tasks: raise io_err("/task_id", f"task {only_task} not found in {drawing_id}")
    proj_block = block if only_task is None else {**block, "tasks": tasks}
    def _tier(tier: int, tid: str) -> bytes | None:
        try: return ledger_view._project_tier(root, tier, verified, events, now=now, target_override=(reg, proj_block, tid))
        except agents_config.ConfigError as exc:
            raise io_err(exc.path, exc.message, "system_error" if exc.code == "E_INTERNAL" else "input_error", exc.code) from exc
        except ledger_view.ViewInputError as exc: raise io_err("/reviews/P2-DEBT.json", str(exc), "input_error") from exc
        except OSError as exc:
            raise authority_io_err(exc, _projection_io_path(root, exc, tier, drawing_id, revision), "cannot read projection authority") from exc
        except (ValueError, KeyError, TypeError, RecursionError) as exc:
            m = _HIST_DRW.search(str(exc))
            raise io_err(f"/drawings/{m.group(1)}.rev{m.group(2)}" if m else f"/drawings/{drawing_id}.rev{revision}", str(exc), "input_error") from exc
    rows: list[dict[str, Any]] = []
    with ledger_view.ledger_close._p2_snapshot_scope():
        for task in tasks:
            if not isinstance(task, Mapping) or not isinstance(tid := task.get("task_id"), str) or not _TASK_ID.fullmatch(tid) or not isinstance(kind := task.get("kind"), str) or not kind:
                raise io_err("/tasks", f"invalid task entry in {drawing_id}")
            route = {"stage": "dispatch", **next_model.route_fields("dispatch", {"active_contract": {"drawing_id": drawing_id}, "current_task": dict(task)})}
            target = route["target"]
            l1 = _tier(1, tid)
            if l1 is None or len(l1) > ledger_view.L1_MAX_BYTES: raise io_err("/l1", f"L1 exceeds {ledger_view.L1_MAX_BYTES} bytes")
            l2 = _tier(2, tid)
            gates = tuple(s["run"] for s in (task.get("steps") or ()) if isinstance(s, Mapping) and s.get("run"))
            rows.append({"task": task, "task_id": tid, "kind": kind, "target": target, "route": route,
                         "l1": l1, "l2": l2, "gates": gates, "forbidden": forbidden})
    return rows

@contextmanager
def capture_rendered_prompts() -> Iterator[list[str]]:
    captured: list[str] = []
    token = _RENDER_CAPTURE.set(captured)
    try: yield captured
    finally: _RENDER_CAPTURE.reset(token)

def render_worker_prompt(route: Mapping[str, Any], l1: bytes, l2: bytes | Mapping[str, Any] | None, authority: Mapping[str, Any], *,
                         dispatch_id: str | None = None, run_id: str | None = None, rel_run_dir: str | None = None,
                         gates: Sequence[Any] = (), guidance: str | None = None) -> str:
    l2_bytes = l2 if isinstance(l2, bytes) else (canonical_bytes(l2) if l2 else None)
    sections = (("Route", canonical_bytes(route)), ("L1", l1), ("L2", l2_bytes), ("Authority", canonical_bytes(authority)))
    body = PROMPT_HEADER + "".join(f"{k}: {v.decode('utf-8')}\n" for k, v in sections if v is not None)
    if dispatch_id is not None:
        rdir = rel_run_dir if rel_run_dir is not None else f"run/workers/{run_id}"
        tdir = f"dispatch/{route.get('target') or '<task>'}"
        body += (
            f"\nDispatch ID: {dispatch_id}\nRun ID: {run_id}\n"
            f"Self-review is host-executed (never run review in sandbox or set group/model/rubric/report): "
            f"1) write {tdir}/review-request-<round>.json with task, dispatch_id ({dispatch_id}), run_id ({run_id}), round (1..L1.self_review.limit, optional type=code); "
            f"2) wait for {tdir}/review-result-<round>.json (or {tdir}/review-result-<round>.rejected.json) matching bound_dispatch_id={dispatch_id}, bound_run_id={run_id}, round, and request_sha256 (or only when unhashed/unreadable: status==rejected, reason==request_unreadable, request_sha256==null); if status!=completed, stop and propose via {rdir}/terminal.json (propose_pending); "
            f"3) only when status==completed, read its report ({worker_notifier.report_destination(dispatch_id)}; round N>=2: reviews/{dispatch_id}-r<round>.json), fix findings, and request next round. "
            f"In {rdir}/gate-results.json, record a JSON list with one row per registered gate: cmd, exit_code, and output "
            f"(relative to this run directory). Store actual command output under this run directory. Never fabricate release facts.\n"
            f"Registered gates: {canonical_bytes(gates).decode('utf-8')}\n"
            f"If blocked by argue/propose/self-review limit, publish {rdir}/terminal.json with dispatch_id, run_id "
            f"and terminal_state (argue_pending, propose_pending or max_rounds_reached).\n"
        )
    rendered = f"{body}\n{GUIDANCE_HEADER}\n{guidance}\n" if guidance else body
    if (captured := _RENDER_CAPTURE.get()) is not None: captured.append(rendered)
    return rendered
