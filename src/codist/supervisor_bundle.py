"""Host-side deterministic code-bundle producer, atomic publisher, and review admission seam."""
from __future__ import annotations
import difflib, hashlib, io, json, os, re, secrets, shlex, stat, sys, tempfile, threading, time; from typing import Any, NamedTuple
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence; from contextlib import ExitStack, contextmanager, nullcontext, suppress
from dataclasses import asdict; from datetime import datetime; from pathlib import Path
from . import arch_clock, arch_headroom, arch_register, code_bundle, drawing_codes, ledger_view, process_tree, ratchet_inputs, review_channel, review_schema, supervisor_bundle_state as _state, supervisor_judge, supervisor_loop, supervisor_queue, supervisor_reconcile, supervisor_resume
from .canonical import canonical_bytes, sha256_hex
DIFF_FILENAME, BUNDLE_FILENAME, _GIT_TIMEOUT_S, _GIT_BIN, EXCLUDED_TOP_DIRS, _HANDLED_STATUSES = "task.diff", "code-bundle.json", 15.0, "git", frozenset({".git", ".codist", "ledger", "reviews", "run"}), frozenset({"completed", "timed_out", "failed", "aborted"})
MAX_REQUEST_BYTES, MAX_FILE_BYTES, MAX_TOTAL_BYTES, MAX_DIFF_BYTES, MAX_GATE_OUT_BYTES, MAX_CHANGED_FILES, MAX_SCAN_FILES, MAX_GIT_STDOUT_BYTES, MAX_DIFF_LINES = 65536, 16 * 1024 * 1024, 64 * 1024 * 1024, 16 * 1024 * 1024, 16 * 1024 * 1024, 256, 200000, 32 * 1024 * 1024, 100000
_REQ_NAME_RE, _HEX64_RE, _PROTO_FILE_RE = re.compile(r"review-request-([1-9][0-9]*)\.json\Z"), re.compile(r"[0-9a-f]{64}\Z"), re.compile(r"(?:code-bundle\.json|task\.diff|\.bridge-state\.json|review-request-[A-Za-z0-9._-]+\.json|review-result-[A-Za-z0-9._-]+(?:\.rejected)?\.json|\.(?:code-bundle\.json|task\.diff|\.bridge-state\.json|review-result-[A-Za-z0-9._-]+(?:\.rejected)?\.json)\.[0-9A-Za-z._-]+\.tmp)\Z"); _ACTIVE_LOCK, _HOOK_INSTALLED, _TLS_ADMITTED, _POSIX_EXEC = threading.Lock(), False, threading.local(), os.name != "nt"
_CUMULATIVE_AUTH, _CUMULATIVE_STAGE, _CUMULATIVE_ID = "codist/bundle-cumulative-authorization@2", "codist/bundle-cumulative-stage@1", ("task", "bundle_sha256", "dispatch_id", "run_id"); _ACTIVE_PRODUCERS: dict[tuple[Path, str, str, str], BundleProducer] = {}; _PUBLISH_LOCKS: dict[tuple[Path, str], threading.Lock] = {}; _HOST_STATE_BASE: Path | None = None
_ORIG_RUN_GATE, ManagedState, _fail_tuple, _state_name, _win_handle_identity, _verify_chain, _write_pinned_file, _read_pinned_file = process_tree.run_registered_gate, _state.ManagedState, _state.fail_tuple, _state.state_name, _state.win_handle_identity, _state.verify_chain, _state.write_pinned_file, _state.read_pinned_file
class FileEntry(NamedTuple): sha256: str; size: int; fs_mode: str; git_mode: str | None = None; blob_oid: str | None = None; raw: bytes | None = None; snap_file: str | None = None
class RoundBaseline(NamedTuple): root: Path; mode: str; files: Mapping[str, FileEntry]; task: str | None = None; snap_dir: Path | None = None; snap_tmp: Any = None
class AdmittedRequest(NamedTuple): path: Path; task: str; dispatch_id: str; run_id: str; round_num: int; review_type: str; request_sha256: str; at: str; host_token: object = None
class PublishedBundle(NamedTuple): bundle: code_bundle.CodeBundle; binding: code_bundle.FileBinding; diff_path: str; diff_bytes: bytes; bundle_bytes: bytes
_err = code_bundle.BundleError; _report_path = lambda dispatch_id, rd: f"reviews/{dispatch_id}.json" if rd == 1 else f"reviews/{dispatch_id}-r{rd}.json"
def _reject_if(condition: bool, path: str, detail: str, code: str = "E_FIELD_OUT_OF_RANGE") -> None:
    if condition: raise _err(code, path, detail)
def _task_parts(task: str) -> tuple[str, str]: code_bundle.task_path(task); return tuple(task.split("/", 1))  # type: ignore[return-value]
def _mode_changed(b: FileEntry | None, a: FileEntry) -> bool: return (("100644", "100644") if b is None else (b.fs_mode, b.git_mode or "100644")) != (a.fs_mode, a.git_mode or "100644")
def _make_state(root: Path, state: _state.HostBundleState | None = None) -> _state.HostBundleState:
    if state is not None and state.root != root.resolve(): raise _err("E_FIELD_OUT_OF_RANGE", "/root", "host bundle state root mismatch")
    return _state.HostBundleState(root.resolve(), base=_HOST_STATE_BASE) if state is None or (state.base is None and _HOST_STATE_BASE is not None) else state
_host_state_dir, _pin_dir, _load_admission, _claim_admission, _verify_consumer_report = (lambda root: _make_state(root).state_dir(create=True)), (lambda root, segments: _state.pin_dir(root, segments, win_hid_fn=_win_handle_identity)), (lambda root, task, dispatch_id, run_id, req_sha: _make_state(root).load_admission(task, dispatch_id, run_id, req_sha)), (lambda st, *args, **kwargs: st.claim_admission(*args, **kwargs)), (lambda root, report_rel, published, pub_sha: _state.verify_consumer_report(root, report_rel, published.binding, pub_sha))
classify_managed_dispatch = _is_managed_dispatch = lambda root, task, dispatch_id, run_id, *, events=None, state=None: _make_state(Path(root).resolve(), state).classify_managed_dispatch(task, dispatch_id, run_id, events=events)
def _norm_at(at: str | datetime) -> tuple[str, datetime]:
    if isinstance(at, datetime) and at.tzinfo is not None and at.utcoffset() is not None: return at.isoformat(), at
    if isinstance(at, str) and review_schema.is_offset_time(at): return at, datetime.fromisoformat(at.replace("Z", "+00:00"))
    raise _err("E_FIELD_OUT_OF_RANGE", "/at", "timestamp requires timezone / offset ISO-8601")
def _validate_root(root: str | Path) -> Path:
    try: st = (raw := Path(root)).lstat()
    except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/root", f"invalid root: {exc}") from exc
    _reject_if(supervisor_loop._is_link(st) or not stat.S_ISDIR(st.st_mode), "/root", "root must be a non-link directory"); return raw.resolve(strict=True)
def _is_excluded(rel: str, task: str | None, *, git_mode: bool = False) -> bool: return (parts := rel.split("/"))[0] in EXCLUDED_TOP_DIRS or (not git_mode and "__pycache__" in parts) or (task is not None and rel.startswith(prefix := f"dispatch/{task}/") and ((rest := rel[len(prefix):]) == "review-runs" or rest.startswith("review-runs/") or ("/" not in rest and _PROTO_FILE_RE.fullmatch(rest) is not None)))
def _inspect_file(root: Path, rel: str, *, limit: int = MAX_FILE_BYTES, single_link: bool = False, git_mode: str | None = None, index_oid: str | None = None, baseline_entry: FileEntry | None = None, raw_budget_left: int | None = None, snap_dir: Path | None = None) -> tuple[FileEntry | None, int]:
    try:
        for idx, part in enumerate(parts := rel.split("/")):
            _reject_if(not part or part in (".", "..") or "\\" in part or ":" in part, "/artifact", f"unsafe path: {rel!r}"); st = (cur := (cur if idx else root) / part).lstat()
            _reject_if(supervisor_loop._is_link(st) or (idx == len(parts) - 1 and (not stat.S_ISREG(st.st_mode) or (single_link and st.st_nlink > 1))), "/artifact", f"invalid file or link: {rel}")
            if idx < len(parts) - 1 and not stat.S_ISDIR(st.st_mode): return None, 0
    except FileNotFoundError: return None, 0
    except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"cannot inspect {rel}: {exc}") from exc
    _reject_if(not cur.resolve(strict=True).is_relative_to(root) or st.st_size > limit, "/artifact", f"out of bounds or over budget: {rel}")
    with cur.open("rb") as fh:
        _reject_if(((fst := os.fstat(fh.fileno())).st_dev, fst.st_ino) != (st.st_dev, st.st_ino) or not stat.S_ISREG(fst.st_mode) or fst.st_size > limit, "/artifact", f"file changed while reading: {rel}")
        fs_mode, total = ("100755" if _POSIX_EXEC and fst.st_mode & 0o111 else "100644"), 0; h256, hgit = hashlib.sha256(), ((hashlib.sha256 if len(index_oid) == 64 else hashlib.sha1)(f"blob {fst.st_size}\0".encode("ascii")) if index_oid else None)
        while chunk := fh.read(min(65536, limit + 1 - total)):
            _reject_if((total := total + len(chunk)) > limit, "/artifact", f"file exceeds byte budget: {rel}"); h256.update(chunk); (hgit.update(chunk) if hgit is not None else None)
        entry = FileEntry(h256.hexdigest(), total, fs_mode, git_mode, index_oid if hgit is not None and total == fst.st_size and hgit.hexdigest() == index_oid else None)
        if entry.blob_oid is not None: return entry, 0
        if baseline_entry is not None and (baseline_entry.sha256, baseline_entry.size) == (entry.sha256, total) and not _mode_changed(baseline_entry, entry): return entry, 0
        if snap_dir is not None and (target := snap_dir / (snap_name := f"{entry.sha256}.bin")).exists(): return entry._replace(snap_file=snap_name), 0
        _reject_if(raw_budget_left is not None and total > raw_budget_left, "/artifact", f"workspace exceeds {'snapshot' if snap_dir else 'raw byte'} budget: {rel}"); fh.seek(0); raw = fh.read(total + 1)
        _reject_if((len(raw), sha256_hex(raw)) != (total, entry.sha256), "/artifact", f"file drifted during snapshot: {rel}", code_bundle.STALE)
    if snap_dir is None: return entry._replace(raw=raw), total
    tmp_snap = snap_dir / f".{entry.sha256}.{secrets.token_hex(4)}.tmp"
    try:
        with tmp_snap.open("xb") as sfh: sfh.write(raw)
        with suppress(FileExistsError): os.link(tmp_snap, target)
    finally: tmp_snap.unlink(missing_ok=True)
    return entry._replace(snap_file=snap_name), total
def _read_regular_file(root: Path, rel: str, *, limit: int = MAX_FILE_BYTES, single_link: bool = False) -> bytes | None: return None if (e := _inspect_file(root, rel, limit=limit, single_link=single_link)[0]) is None else e.raw
def _run_watched(argv: tuple[str, ...], *, cwd: Path, pin: Path, pout: Path, perr: Path, timeout_s: float, over_fn: Callable[[], bool], env: Mapping[str, str] | None = None) -> tuple[process_tree.ProcessResult, bool]:
    ctrl, done, over, dl = process_tree.TreeControl(), threading.Event(), threading.Event(), time.monotonic() + timeout_s
    def _watch() -> None:
        while not done.wait(0.05):
            with suppress(OSError): over.set() if over_fn() else None
            if over.is_set() or time.monotonic() >= dl: ctrl.cancel(); return
    (wt := threading.Thread(target=_watch, daemon=True)).start()
    try: return process_tree.run_process(argv, cwd=cwd, prompt_file=pin, stdout=pout, stderr=perr, timeout=None, control=ctrl, env=env), over.is_set()
    finally: done.set(); wt.join(1.0)
def _git(root: Path, args: Sequence[str], *, ok_codes: tuple[int, ...] = (0,), timeout_s: float | None = None, reject_stderr: bool = False) -> tuple[int, bytes]:
    with tempfile.TemporaryDirectory(prefix="codist-git-") as td:
        pin, pout, perr = (b := Path(td)) / "in", b / "out", b / "err"; pin.write_bytes(b"")
        try: res, over = _run_watched((_GIT_BIN, *args), cwd=root, pin=pin, pout=pout, perr=perr, timeout_s=(_GIT_TIMEOUT_S if timeout_s is None else timeout_s), over_fn=lambda: pout.exists() and pout.stat().st_size > MAX_GIT_STDOUT_BYTES)
        except OSError as exc: raise _err("E_INTERNAL", "/worktree", f"git failed: {exc}") from exc
        _reject_if(over or (pout.exists() and pout.stat().st_size > MAX_GIT_STDOUT_BYTES), "/worktree", f"git stdout exceeds {MAX_GIT_STDOUT_BYTES} bytes")
        if res.timed_out or res.exit_code not in ok_codes: raise _err("E_INTERNAL", "/worktree", f"git {' '.join(args)} {'timed out' if res.timed_out else f'exited {res.exit_code}'}")
        _reject_if((size := perr.stat().st_size if reject_stderr else 0) > 0, "/worktree", f"git untracked enumeration wrote to stderr ({size} bytes, text redacted)"); return res.exit_code, pout.read_bytes()
def _is_git_root(root: Path) -> bool: return os.path.lexists(root / ".git") and (r1 := _git(root, ["rev-parse", "--is-inside-work-tree"], ok_codes=(0, 128)))[0] == 0 and r1[1].strip() == b"true" and (r2 := _git(root, ["rev-parse", "--show-toplevel"], ok_codes=(0, 128)))[0] == 0 and Path(r2[1].decode("utf-8", "surrogateescape").strip()).resolve() == root
def _git_candidates(root: Path, task: str | None) -> dict[str, tuple[str | None, str | None]]:
    candidates: dict[str, tuple[str | None, str | None]] = {}
    for indexed, flags in ((True, ("-s",)), (False, ("--others", "--exclude-standard", "--", ".", *(f":(exclude){name}" for name in sorted(EXCLUDED_TOP_DIRS)), *((f":(exclude)dispatch/{task}/review-runs",) if task is not None else ())))):
        for match in re.finditer(rb"[^\x00]+", _git(root, ["ls-files", "-z", *flags], reject_stderr=not indexed)[1]):
            meta, _, name = match[0].partition(b"\t") if indexed else (b"", b"", match[0])
            if not name or (indexed and b" " not in meta) or _is_excluded(rel := name.decode("utf-8", "surrogateescape"), task, git_mode=True): continue
            mode, oid, *_ = meta.decode("ascii", "replace").split(" ", 2) if indexed else (None, None)
            if indexed and mode not in ("100644", "100755"): raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"unsupported git mode {mode}: {rel}")
            if indexed or rel not in candidates: candidates[rel] = (mode, oid); _reject_if(len(candidates) > MAX_SCAN_FILES, "/artifact", f"workspace exceeds scan limit ({MAX_SCAN_FILES})")
    return candidates
def _walk_files(root: Path, task: str | None) -> Iterator[str]:
    def _on_err(exc: OSError) -> None: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"cannot scan directory: {exc}") from exc
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=_on_err):
        parent = Path(directory).relative_to(root); dirs[:] = sorted(name for name in dirs if not _is_excluded((parent / name).as_posix(), task))
        try: linked = next((parent / name for name in dirs if supervisor_loop._is_link((root / parent / name).lstat())), None)
        except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"cannot inspect directory: {exc}") from exc
        if linked is not None: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"symlink dir not allowed: {linked.as_posix()}")
        yield from (rel for name in sorted(files) if not _is_excluded(rel := (parent / name).as_posix(), task))
def _scan_worktree(root: Path, task: str | None, *, git_mode: bool, baseline_files: Mapping[str, FileEntry] | None = None, snap_dir: Path | None = None) -> dict[str, FileEntry]:
    git_paths, snapshot, used_bytes = (_git_candidates(root, task) if git_mode else {}), {}, 0
    for scanned, rel in enumerate(sorted(git_paths) if git_mode else _walk_files(root, task), 1):
        _reject_if(scanned > MAX_SCAN_FILES, "/artifact", f"workspace exceeds scan limit ({MAX_SCAN_FILES})"); t_mode, t_oid = git_paths.get(rel, (None, None)); got, cost = _inspect_file(root, rel, git_mode=t_mode, index_oid=(t_oid if baseline_files is None else None), baseline_entry=(None if baseline_files is None else baseline_files.get(rel)), raw_budget_left=MAX_TOTAL_BYTES - used_bytes, snap_dir=snap_dir)
        if got is not None: used_bytes += cost; snapshot[rel] = got
        elif git_mode: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"enumerated file is unavailable: {rel}")
    return snapshot
def _ws_fp(entries: Mapping[str, FileEntry]) -> str: return sha256_hex(json.dumps([[p, e.sha256, e.size, e.fs_mode, e.git_mode] for p, e in sorted(entries.items())], separators=(",", ":")).encode("utf-8"))
def capture_baseline(root: str | Path, *, task: str | None = None) -> RoundBaseline:
    resolved = _validate_root(root); (None if task is None else _task_parts(task)); mode = "git" if _is_git_root(resolved) else "fs"; snap_tmp = tempfile.TemporaryDirectory(prefix="codist-base-snap-")
    try: return RoundBaseline(resolved, mode, _scan_worktree(resolved, task, git_mode=(mode == "git"), snap_dir=Path(snap_tmp.name)), task, Path(snap_tmp.name), snap_tmp)
    except BaseException: snap_tmp.cleanup(); raise
def _registered_task(root: str | Path, task: str, events: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
    resolved, (drawing_id, task_id) = _validate_root(root), _task_parts(task)
    if not events or (pin := supervisor_queue.drawing_facts(list(events)).active) is None or pin.drawing_id != drawing_id: raise _err("E_FIELD_OUT_OF_RANGE", "/drawing", f"no verified active pin for {drawing_id}")
    try: block = ledger_view._registered_contract(resolved, asdict(pin))
    except (ValueError, OSError) as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/drawing", f"registered drawing verification failed: {exc}") from exc
    _reject_if((task_doc := next((t for t in block.get("tasks", ()) if isinstance(t, Mapping) and t.get("task_id") == task_id), None)) is None, "/task", f"task {task_id} not in registered {drawing_id}"); return task_doc
def _declared_paths(doc: Mapping[str, Any]) -> tuple[str, ...]: return tuple(sorted({raw.strip() for decl in (doc.get("declarations") if isinstance(doc.get("declarations"), Mapping) else {},) for key in ("writes", "created", "modified") for item in (decl.get(key) if isinstance(decl.get(key), (list, tuple)) else ()) if isinstance(raw := (item if isinstance(item, str) else item.get("path") if isinstance(item, Mapping) else None), str) and raw.strip() and "*" not in raw}))
def resolve_declared_paths(root: str | Path, task: str, *, events: Sequence[Mapping[str, Any]]) -> tuple[str, ...]: return _declared_paths(_registered_task(root, task, events))
def _baseline_bytes(root: Path, rel: str, entry: FileEntry, snap_dir: Path | None) -> bytes:
    if entry.raw is not None: return entry.raw
    data = (snap_dir / entry.snap_file).read_bytes() if entry.snap_file and snap_dir is not None and (snap_dir / entry.snap_file).is_file() else (_git(root, ["cat-file", "blob", entry.blob_oid])[1] if entry.blob_oid else None); _reject_if(data is None or (len(data), sha256_hex(data)) != (entry.size, entry.sha256), "/changed", f"baseline bytes unavailable or mismatch: {rel}", code_bundle.STALE); return data
def _bounded_lines(data: bytes, cap: int, rel: str) -> list[str]:
    with io.TextIOWrapper(io.BytesIO(data), encoding="utf-8", newline="") as rdr: lines = [ln for _, ln in zip(range(cap + 1), rdr)]
    _reject_if(len(lines) > cap, "/diff", f"diff lines exceed {MAX_DIFF_LINES}: {rel}"); return lines
def _format_file_diff(rel: str, before: bytes | None, after: bytes, *, budget: int) -> bytes:
    if budget <= 0 or (before is None and len(after) > budget): raise _err("E_FIELD_OUT_OF_RANGE", "/diff", f"task.diff exceeds {MAX_DIFF_BYTES} bytes")
    from_name, to_name = ("/dev/null" if before is None else f"a/{rel}"), f"b/{rel}"; fallback = f"--- {from_name}\n+++ {to_name}\n@@ -0,0 +0,0 @@\n"; parts, used = [], 0
    try: old_lines = [] if before is None else _bounded_lines(before, MAX_DIFF_LINES, rel); new_lines = _bounded_lines(after, MAX_DIFF_LINES - len(old_lines), rel)
    except UnicodeDecodeError: fallback += f"Binary files differ (before={'none' if before is None else sha256_hex(before)}, after={sha256_hex(after)})\n"
    else:
        for ln in difflib.unified_diff(old_lines, new_lines, fromfile=from_name, tofile=to_name, lineterm="\n"):
            part = (ln if ln.endswith("\n") else ln + "\n\\ No newline at end of file\n").encode("utf-8"); _reject_if((used := used + len(part)) > budget, "/diff", f"task.diff exceeds {MAX_DIFF_BYTES} bytes"); parts.append(part)
    _reject_if(len(out := b"".join(parts) if parts else fallback.encode("utf-8")) > budget, "/diff", f"task.diff exceeds {MAX_DIFF_BYTES} bytes"); return out
def _extract_snapshot(resolved: Path, baseline: RoundBaseline, *, task: str) -> tuple[tuple[str, ...], bytes, dict[str, tuple[str, int]], dict[str, bytes], dict[str, FileEntry], str, list[list[Any]]]:
    if resolved != baseline.root: raise _err("E_FIELD_OUT_OF_RANGE", "/root", "baseline root mismatch")
    current, changed, chunks, bindings, after_raw, change_rows, diff_len = _scan_worktree(resolved, task, git_mode=(baseline.mode == "git"), baseline_files=baseline.files), [], [], {}, {}, [], 0
    for rel in sorted(set(current) | set(baseline.files)):
        if _is_excluded(rel, task, git_mode=(baseline.mode == "git")): continue
        if (a_item := current.get(rel)) is None or _mode_changed(b_item := baseline.files.get(rel), a_item): raise _err("E_FIELD_OUT_OF_RANGE", "/changed", f"deleted or mode-changed file not supported: {rel}")
        if b_item is not None and (b_item.sha256, b_item.size) == (a_item.sha256, a_item.size): continue
        _reject_if(len(changed) >= MAX_CHANGED_FILES, "/changed", f"changed file count exceeds {MAX_CHANGED_FILES}"); _reject_if(a_item.raw is None, "/changed", f"missing after bytes: {rel}", code_bundle.STALE)
        chunk = _format_file_diff(rel, None if b_item is None else _baseline_bytes(resolved, rel, b_item, baseline.snap_dir), a_item.raw, budget=MAX_DIFF_BYTES - diff_len); diff_len += len(chunk); changed.append(rel); chunks.append(chunk); bindings[rel] = (a_item.sha256, a_item.size); after_raw[rel] = a_item.raw; change_rows.append([rel, "added" if b_item is None else "modified", None if b_item is None else b_item.sha256, 0 if b_item is None else b_item.size, None if b_item is None else b_item.fs_mode, None if b_item is None else b_item.git_mode, a_item.sha256, a_item.size, a_item.fs_mode, a_item.git_mode])
    _reject_if(not changed, "/changed", "no real workspace changes since round baseline"); return tuple(changed), b"".join(chunks), bindings, after_raw, current, _ws_fp(current), change_rows
def extract_real_changes(root: str | Path, baseline: RoundBaseline, *, task: str) -> tuple[tuple[str, ...], bytes, dict[str, tuple[str, int]]]: return _extract_snapshot(_validate_root(root), baseline, task=(_task_parts(task) and task))[:3]
def _cumulative_events(root: Path) -> list[dict[str, Any]]:
    try: return _state.verified_ledger_events(root)
    except Exception as exc: raise _err(code_bundle.STALE, "/ledger", f"unverifiable ledger for cumulative bundle: {exc}") from exc
def _cumulative_scope(root: Path, task: str) -> tuple[tuple[str, ...], dict[str, Any] | None]: return resolve_declared_paths(root, task, events=(events := _cumulative_events(root))), _state.drawing_pin_info(root, task, events=events)
def _verify_cumulative(st: _state.HostBundleState, task: str, digest: str, current: Mapping[str, FileEntry], declared: tuple[str, ...]) -> PublishedBundle:
    rel, diff_rel = code_bundle.task_path(task), f"dispatch/{task}/{DIFF_FILENAME}"; _reject_if((manifest := _read_regular_file(st.root, rel, single_link=True)) is None or sha256_hex(manifest) != digest, "/artifact", "expected cumulative bundle digest does not match", code_bundle.STALE)
    _reject_if((pub := st._read_signed(_state_name("pub", task, digest), expected_schema=_state.PUBLISH_SCHEMA)) is None or (pub.get("task"), pub.get("bundle_sha256")) != (task, digest), "/artifact", "cumulative bundle has no matching host publication", code_bundle.STALE); _reject_if((diff := _read_regular_file(st.root, diff_rel, limit=MAX_DIFF_BYTES, single_link=True)) is None, "/diff", "cumulative diff is missing", code_bundle.STALE)
    bundle, binding = code_bundle.verify_bundle(st.root, rel, expected=(rel, digest, len(manifest)))
    if not 0 < len(bundle.changed) <= MAX_CHANGED_FILES or bundle.declared != declared or bundle.code_facts["diff_path"] != diff_rel or any(_is_excluded(rel, "/".join(rel.split("/")[1:3])) for rel in bundle.changed) or sum(item.bytes_len for item in bundle.files if item.path != diff_rel) > MAX_TOTAL_BYTES: raise _err(code_bundle.STALE, "/input/materials", "cumulative scope, diff path or size budget mismatch")
    if ({rel: (e.sha256, e.size) for rel in bundle.changed if (e := current.get(rel)) is not None} | {diff_rel: (sha256_hex(diff), len(diff))}) != {item.path: (item.sha256, item.bytes_len) for item in bundle.files}: raise _err(code_bundle.STALE, "/input/materials", "cumulative material outside workspace snapshot or drifted")
    return PublishedBundle(bundle, binding, diff_rel, diff, manifest)
def _stage_body(st, task, head, digest, current, declared, gates, events):
    return {"schema": _CUMULATIVE_STAGE, "task": task, "expected_head": head, "bundle_sha256": _verify_cumulative(st, task, digest, current, declared).binding.sha256, "workspace_fp": _ws_fp(current), "declared": list(declared), "drawing_pin": _state.drawing_pin_info(st.root, task, events=events), "config_inputs_digest": _state.gate_inputs_digest(st.root, gates=gates, events=events)}
def stage_cumulative_bundle(root: str | Path, *, task: str, bundle_sha256: str, state: _state.HostBundleState | None = None) -> str:
    root = _validate_root(root); _task_parts(task)
    if not isinstance(bundle_sha256, str) or not _HEX64_RE.fullmatch(bundle_sha256): raise _err("E_FIELD_OUT_OF_RANGE", "/bundle_sha256", "expected 64 lowercase hex characters")
    st, events = _make_state(root, state), _cumulative_events(root); folded = supervisor_reconcile.fold_dispatch_states(events)
    if folded.in_flight or supervisor_judge.resident_attempts(events, folded)[0].get(task) != "active": raise _err("E_FIELD_OUT_OF_RANGE", "/task", "cumulative staging requires an active task and no in-flight dispatch")
    task_doc, head = _registered_task(root, task, events), events[-1]["hash"]; gates = tuple(step["run"] for step in task_doc.get("steps", ()) if step.get("run"))
    _write_cumulative(st, _state_name("cs", task, head), _stage_body(st, task, head, bundle_sha256, _scan_worktree(root, task, git_mode=_is_git_root(root)), _declared_paths(task_doc), gates, events)); return head
def _write_cumulative(st, name, body, *, pin_lock=False): _reject_if(not st._write_signed(name, body, allow_create_key=False, pin_lock=pin_lock) and st._read_signed(name, expected_schema=body["schema"]) != {**body, "repo_id": st.repo_id}, "/host-state", "conflicting cumulative record", code_bundle.STALE)
def authorize_cumulative_bundle(root: str | Path, *, task: str, bundle_sha256: str, dispatch_id: str, run_id: str, state: _state.HostBundleState | None = None, _staged: Mapping[str, Any] | None = None) -> None:
    root = _validate_root(root); identity = (task, bundle_sha256, dispatch_id, run_id); st = _make_state(root, state)
    _reject_if(not all(isinstance(value, str) and value.strip() for value in (dispatch_id, run_id)), "/identity", "valid dispatch_id and run_id required"); _reject_if(not isinstance(bundle_sha256, str) or not _HEX64_RE.fullmatch(bundle_sha256), "/bundle_sha256", "expected 64 lowercase hex characters")
    if (producer := BundleProducer.recover(root, task=task, dispatch_id=dispatch_id, run_id=run_id, state=st)) is None: raise _err("E_FIELD_MISSING", "/host-state", "missing persisted baseline for cumulative authorization")
    if producer.cumulative_bundle_sha256 is None or producer.cumulative_bundle_sha256 != bundle_sha256: raise _err(code_bundle.STALE, "/host-state", "cumulative digest does not match baseline marker")
    events = _cumulative_events(root); declared = resolve_declared_paths(root, task, events=events); current = _scan_worktree(root, task, git_mode=producer.baseline.mode == "git", baseline_files=producer.baseline.files); materials = _stage_body(st, task, _staged["expected_head"] if _staged else events[-1]["hash"], bundle_sha256, current, declared, producer.gates, events)
    if _staged is not None and _staged != {**materials, "repo_id": st.repo_id}: raise _err(code_bundle.STALE, "/host-state", "staged cumulative materials drifted before worker execution")
    body = {"schema": _CUMULATIVE_AUTH, **dict(zip(_CUMULATIVE_ID, identity, strict=True)), "baseline_digest": producer._baseline_digest, "workspace_fp": materials["workspace_fp"], "declared": materials["declared"], "drawing_pin": materials["drawing_pin"], "gate_inputs_digest": materials["config_inputs_digest"]}; _write_cumulative(st, _state_name("ca", task, dispatch_id, run_id), body, pin_lock=True)
@contextmanager
def _materialize_snapshot(root: Path, task: str, after_raw: Mapping[str, bytes], diff_bytes: bytes, current: Mapping[str, FileEntry], *, full: bool, readonly: bool = False) -> Iterator[Path]:
    with tempfile.TemporaryDirectory(prefix="codist-bundle-snap-") as td, ExitStack() as cleanup:
        snap = Path(td).resolve()
        def _put(rel: str, data: bytes, fs_mode: str | None = None) -> None: dst = snap / rel; dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(data); (os.chmod(dst, 0o755) if _POSIX_EXEC and fs_mode == "100755" else None)
        for rel, data in {f"dispatch/{task}/{DIFF_FILENAME}": diff_bytes, **after_raw}.items(): _put(rel, data, current[rel].fs_mode if rel in current else None)
        if full:
            for rel in sorted(current.keys() - after_raw.keys()):
                _reject_if((entry := _inspect_file(root, rel)[0]) is None or (entry.sha256, entry.size) != (current[rel].sha256, current[rel].size), "/input/materials", f"material drifted while snapshotting: {rel}", code_bundle.STALE); _put(rel, entry.raw, current[rel].fs_mode)
            if (cfg := _read_regular_file(root, ".codist/agents.json")) is not None: _put(".codist/agents.json", cfg)
            if (ld := root / "ledger").is_dir() and not supervisor_loop._is_link(ld.lstat()):
                for dp, ds, fs in os.walk(ld, followlinks=False):
                    if any(supervisor_loop._is_link((Path(dp) / dn).lstat()) for dn in ds): raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", "symlink in ledger")
                    [_put(rel, raw) for fn in fs if (raw := _read_regular_file(root, rel := (Path(dp) / fn).relative_to(root).as_posix())) is not None]
        if readonly: _state.lock_tree_readonly(snap); cleanup.callback(_state.unlock_tree_writable, snap)
        yield snap
def _disk_round_handled(root: Path, task: str, dispatch_id: str, run_id: str, round_num: int, *, state: _state.HostBundleState | None = None) -> bool: return _make_state(root, state).round_claimed(task, dispatch_id, run_id, round_num) or bool(os.path.lexists(p := root / "dispatch" / task / f"review-result-{round_num}.json") and isinstance(d := review_channel.read_bridge_receipt(p)[0], Mapping) and (d.get("bound_dispatch_id"), d.get("bound_run_id"), d.get("round")) == (dispatch_id, run_id, round_num) and d.get("status") in _HANDLED_STATUSES)
def admit_review_request(root: str | Path, request_path: str | Path, *, task: str, dispatch_id: str, run_id: str, max_rounds: int, at: str | datetime, handled_rounds: Collection[int] = (), check_disk_round: bool = True, state: _state.HostBundleState | None = None, allow_create_key: bool = True) -> AdmittedRequest:
    resolved, (at_iso, _) = _validate_root(root), _norm_at(at); _task_parts(task); _reject_if(type(max_rounds) is not int or max_rounds < 1 or any(not isinstance(x, str) or not x.strip() for x in (dispatch_id, run_id)), "/identity", "valid dispatch_id, run_id, and positive max_rounds required")
    if (match := _REQ_NAME_RE.fullmatch((req_path := Path(request_path) if Path(request_path).is_absolute() else resolved / request_path).name)) is None or req_path.parent != resolved / "dispatch" / task: raise _err("E_FIELD_OUT_OF_RANGE", "/request", f"invalid request path: {req_path.name!r}")
    _reject_if((raw := _read_regular_file(resolved, f"dispatch/{task}/{req_path.name}", limit=MAX_REQUEST_BYTES, single_link=True)) is None, "/request", f"missing self-review request: {req_path.name}", "E_FIELD_MISSING"); _reject_if(raw.startswith(b"\xef\xbb\xbf"), "/request", "request must not contain UTF-8 BOM")
    try: payload = json.loads(raw.decode("utf-8")); json.dumps(payload, ensure_ascii=False).encode("utf-8")
    except (UnicodeError, ValueError, RecursionError) as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/request", f"invalid JSON: {exc}") from exc
    _reject_if(not isinstance(payload, dict), "/request", "request must be a JSON object"); _reject_if((miss := next((f for f in ("task", "dispatch_id", "run_id", "round") if f not in payload), None)) is not None, f"/{miss}", f"missing required field {miss}", "E_FIELD_MISSING")
    if (payload["task"], payload["dispatch_id"], payload["run_id"]) != (task, dispatch_id, run_id): raise _err("E_FIELD_OUT_OF_RANGE", "/identity", "request identity mismatch")
    if type(req_round := payload["round"]) is not int or req_round < 1 or req_round != int(match.group(1)) or req_round > max_rounds or req_round in handled_rounds or (check_disk_round and _disk_round_handled(resolved, task, dispatch_id, run_id, req_round, state=state)): raise _err("E_FIELD_OUT_OF_RANGE", "/round", f"invalid or duplicate round {req_round!r} (max={max_rounds})")
    _reject_if(not isinstance(req_type := payload.get("type", "code"), str) or req_type != "code", "/type", f"unsupported type: {req_type!r}"); return AdmittedRequest(req_path, task, dispatch_id, run_id, req_round, req_type, req_sha := sha256_hex(raw), at_iso, _state.sign_admit_token(_make_state(resolved, state), task=task, dispatch_id=dispatch_id, run_id=run_id, round_num=req_round, request_sha256=req_sha, at=at_iso, allow_create=allow_create_key))
def _run_gate_isolated(snap_root: Path, gate: Mapping[str, Any], timeout_s: int, *, gate_out_dir: Path) -> tuple[int, str]:
    interpreter, *args = shlex.split(gate["cmd"]); tag = secrets.token_hex(4)
    if interpreter != "{python}": raise ValueError("registered gate must use {python}")
    pin, pout, perr = gate_out_dir / f"in-{tag}", gate_out_dir / f"out-{tag}", gate_out_dir / f"err-{tag}"; pin.write_bytes(b""); over_fn = lambda: sum(p.lstat().st_size for p in gate_out_dir.rglob("*") if stat.S_ISREG(p.lstat().st_mode)) > MAX_GATE_OUT_BYTES
    env = _state.sanitized_child_env({key: value for key, value in os.environ.items() if key.upper() not in {"PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE"}}, temp_dir=gate_out_dir); env["PYTHONPATH"] = str((module_root if (module_root := snap_root / "src").is_dir() else snap_root).resolve())
    res, over = _run_watched((sys.executable, "-X", "utf8", *args), cwd=snap_root, pin=pin, pout=pout, perr=perr, timeout_s=timeout_s, over_fn=over_fn, env=env); return (2, "gate output exceeded byte budget") if (over or over_fn()) else ((124 if res.timed_out else res.exit_code), (_state.read_bounded(pout, 4096) + _state.read_bounded(perr, 2048)).decode("utf-8", errors="replace"))
def _collect_default_facts(root: Path, *, gates: Sequence[Mapping[str, Any]] = (), at_dt: datetime, gate_out_dir: Path | None = None) -> dict[str, Any]:
    facts: dict[str, Any] = {}; run_gate = process_tree.run_registered_gate if gate_out_dir is None or process_tree.run_registered_gate is not _ORIG_RUN_GATE else lambda r, g, t: _run_gate_isolated(r, g, t, gate_out_dir=gate_out_dir)
    if os.path.lexists(arch_file := root / "arch" / "ARCH-0001.md"):
        findings: list[dict[str, Any]] = [{"severity": "block"}] if (supervisor_loop._is_link(arch_file.lstat()) or not arch_file.is_file()) else arch_clock.check_seal(root)
        if not findings:
            try:
                with arch_headroom.check_line_limit(ratchet_inputs.effective_line_limit(root)):
                    text = arch_file.read_bytes().decode("utf-8"); block, findings = arch_register.load_text(text, root, require_confirmation=False, path=None)
                    if block is not None and not drawing_codes.is_blocking(findings): findings.extend(arch_register.check_block(block, root, text=text, events=_state.verified_ledger_events(root) if (root / "ledger" / "current.jsonl").is_file() else [], allow_planned_on_disk=True, today=at_dt.date()))
            except (OSError, UnicodeError, RuntimeError, ValueError): findings = [{"severity": "block"}]
        facts["arch_check"] = {"exit": 2 if drawing_codes.is_blocking(findings) else 0}
    return facts | ({"tests": {"exit": next((c for c in (run_gate(root, g, 120)[0] for g in green) if c != 0), 0)}} if (green := [g for g in gates if g.get("expect_exit", 0) == 0]) else {})
def publish_bundle(root: str | Path, *, task: str, baseline: RoundBaseline, declared: Iterable[str], at: str | datetime, code_facts: Mapping[str, Any] | None = None, _snap_data: tuple[Any, ...] | None = None, _snap_root: Path | None = None, _adopted: PublishedBundle | None = None) -> PublishedBundle:
    resolved, (at_iso, _), (drawing_id, task_id) = _validate_root(root), _norm_at(at), _task_parts(task); changed, diff_bytes, material_bindings, after_raw, current, ws_fp, *_ = _snap_data if _snap_data is not None else _extract_snapshot(resolved, baseline, task=task); diff_rel, manifest_rel = f"dispatch/{task}/{DIFF_FILENAME}", code_bundle.task_path(task)
    expected_materials, facts = {**material_bindings, diff_rel: (sha256_hex(diff_bytes), len(diff_bytes))}, ({k: v for k, v in (code_facts or {}).items() if k != "undeclared"} | {"diff_path": diff_rel})
    with (nullcontext(_snap_root) if _snap_root is not None else _materialize_snapshot(resolved, task, after_raw, diff_bytes, current, full=False)) as snap_root: built = code_bundle.build_bundle(snap_root, drawing_id, task_id, changed, declared, facts, at_iso); bundle_bytes = built.to_bytes()
    if built.diff_hash != expected_materials[diff_rel][0] or {i.path: (i.sha256, i.bytes_len) for i in built.files} != expected_materials or _ws_fp(_scan_worktree(resolved, task, git_mode=(baseline.mode == "git"), baseline_files=baseline.files)) != ws_fp: raise _err(code_bundle.STALE, "/input/materials", "workspace paths or bytes drifted before manifest commit")
    if _adopted and bundle_bytes != _adopted.bundle_bytes: raise _err(code_bundle.STALE, "/artifact", "rebuilt cumulative bundle bytes differ")
    with _ACTIVE_LOCK: task_lock = _PUBLISH_LOCKS.setdefault((resolved, task), threading.Lock()); logical = f"/dispatch/{task}"
    with task_lock, _pin_dir(resolved, ("dispatch", drawing_id, task_id)) as (task_dir, lease, chain):
        backups = _state.backup_publish_targets(task_dir, lease, chain, logical, ((DIFF_FILENAME, MAX_DIFF_BYTES), (BUNDLE_FILENAME, MAX_FILE_BYTES))) if _adopted is None else []
        try:
            if _adopted is None:
                _write_pinned_file(task_dir, lease, chain, logical, DIFF_FILENAME, diff_bytes)
                if _ws_fp(_scan_worktree(resolved, task, git_mode=(baseline.mode == "git"), baseline_files=baseline.files)) != ws_fp: raise _err(code_bundle.STALE, "/input/materials", "workspace drifted immediately before manifest commit")
                _write_pinned_file(task_dir, lease, chain, logical, BUNDLE_FILENAME, bundle_bytes)
            if _read_pinned_file(task_dir, lease, chain, logical, BUNDLE_FILENAME, limit=MAX_FILE_BYTES) != bundle_bytes or (_adopted and _read_pinned_file(task_dir, lease, chain, logical, DIFF_FILENAME, limit=MAX_DIFF_BYTES) != diff_bytes): raise _err(code_bundle.STALE, "/input/artifact", "bundle or diff bytes drifted on pinned readback")
            verified, binding = code_bundle.verify_bundle(resolved, manifest_rel, expected=(manifest_rel, sha256_hex(bundle_bytes), len(bundle_bytes))); _verify_chain(chain, "/dispatch", "task dir changed during readback", code=code_bundle.STALE)
            if verified.diff_hash != expected_materials[diff_rel][0] or {i.path: (i.sha256, i.bytes_len) for i in verified.files} != expected_materials or _ws_fp(_scan_worktree(resolved, task, git_mode=(baseline.mode == "git"), baseline_files=baseline.files)) != ws_fp: raise _err(code_bundle.STALE, "/input/materials", "workspace drifted between publish and readback")
        except BaseException as exc: _state.restore_publish_targets(task_dir, lease, chain, logical, backups, exc); raise
    return PublishedBundle(verified, binding, diff_rel, diff_bytes, bundle_bytes)
def _verify_handle_review_result(root: Path, dispatch_id: str, rd: int, published: PublishedBundle, result: Any) -> tuple[str, str] | None:
    if not (isinstance(result, tuple) and len(result) >= 2 and type(result[0]) is int and result[0] == 0 and isinstance(result[1], str) and result[1].strip()): return None
    try: jd = json.loads(result[1])
    except (json.JSONDecodeError, TypeError): return None
    if not isinstance(jd, Mapping) or not isinstance(rname := jd.get("report"), str) or not rname.strip() or (rep_rel := (rname if "/" in rname else f"reviews/{rname}")) != _report_path(dispatch_id, rd) or jd.get("sha256", published.binding.sha256) != published.binding.sha256 or not _HEX64_RE.fullmatch(rep_sha := review_channel._read_report_binding(root, rep_rel)[0] or "") or jd.get("report_sha256", rep_sha) != rep_sha: return None
    _verify_consumer_report(root, rep_rel, published, rep_sha); return rep_rel, rep_sha
class BundleProducer:
    cumulative_bundle_sha256 = property(lambda self: self._cumulative_bundle_sha256)
    def __init__(self, root: str | Path, *, task: str, dispatch_id: str, run_id: str, baseline: RoundBaseline, declared: Iterable[str], max_rounds: int = 3, gates: Sequence[Mapping[str, Any]] = (), state: _state.HostBundleState | None = None, cumulative_bundle_sha256: str | None = None) -> None:
        self.root, self.task, self.dispatch_id, self.run_id, self.baseline = _validate_root(root), (_task_parts(task) and task), dispatch_id, run_id, baseline; self.declared, self.max_rounds, self.gates, self.handled_rounds, self._bound_state, self._baseline_digest = tuple(sorted(set(declared))), max_rounds, tuple(gates), set(), state, _ws_fp(baseline.files)
        _reject_if(cumulative_bundle_sha256 is not None and not (isinstance(cumulative_bundle_sha256, str) and _HEX64_RE.fullmatch(cumulative_bundle_sha256)), "/host-state", "invalid cumulative baseline marker", code_bundle.STALE); self._cumulative_bundle_sha256 = cumulative_bundle_sha256
    @classmethod
    def recover(cls, root: str | Path, *, task: str, dispatch_id: str, run_id: str, state: _state.HostBundleState | None = None, max_rounds: int = 3) -> BundleProducer | None:
        resolved = _validate_root(root); _task_parts(task)
        if (doc := (st := _make_state(resolved, state)).load_persisted_baseline(task, dispatch_id, run_id)) is None: return None
        if not isinstance(raw_files := doc.get("files"), Mapping) or doc.get("mode") not in ("git", "fs") or not isinstance(decl := doc.get("declared"), list) or not isinstance(gates := doc.get("gates"), list) or not all(isinstance(gate, Mapping) for gate in gates) or ("cumulative_bundle_sha256" in doc and doc["cumulative_bundle_sha256"] is None): raise _err(code_bundle.STALE, "/host-state", "corrupt persisted baseline")
        if len(files := {rel: FileEntry(r[0], r[1], r[2], r[3], r[4], snap_file=r[5]) for rel, r in raw_files.items() if isinstance(r, list) and len(r) == 6}) != len(raw_files): raise _err(code_bundle.STALE, "/host-state", "corrupt persisted baseline entries")
        return cls(resolved, task=task, dispatch_id=dispatch_id, run_id=run_id, baseline=RoundBaseline(resolved, doc["mode"], files, task, snap_dir=st.blob_dir(create=False)), declared=decl, max_rounds=max_rounds, gates=gates, state=st, cumulative_bundle_sha256=doc.get("cumulative_bundle_sha256"))
    def _snapshot(self, st: _state.HostBundleState, round_num: int) -> tuple[tuple[Any, ...], PublishedBundle | None, str]:
        if (auth := st._read_signed(_state_name("ca", self.task, self.dispatch_id, self.run_id), expected_schema=_CUMULATIVE_AUTH)) is None:
            marker_error = "cumulative baseline marker requires dispatch authorization"; _reject_if(self.cumulative_bundle_sha256 is not None, "/host-state", marker_error, code_bundle.STALE); identity = (self.task, self.dispatch_id, self.run_id); doc = st.load_persisted_baseline(*identity); doc = st._read_signed(_state_name("bl", *identity), expected_schema=_state.BASELINE_SCHEMA, limit=_state.MAX_BASELINE_BYTES) if doc is None else doc; _reject_if(doc is not None and (doc.get("task"), doc.get("dispatch_id"), doc.get("run_id")) != identity, "/host-state", "persisted baseline identity mismatch", code_bundle.STALE); _reject_if(doc is not None and "cumulative_bundle_sha256" in doc, "/host-state", marker_error, code_bundle.STALE)
            snap = _extract_snapshot(self.root, self.baseline, task=self.task); return snap, None, self._material_key(snap)
        _reject_if(self.root != self.baseline.root, "/root", "baseline root mismatch"); _reject_if(round_num != 1, "/round", "cumulative bundle authorization only admits round 1")
        if not isinstance(digest := auth.get("bundle_sha256"), str) or not _HEX64_RE.fullmatch(digest) or tuple(auth.get(field) for field in _CUMULATIVE_ID) != (self.task, digest, self.dispatch_id, self.run_id): raise _err(code_bundle.STALE, "/identity", "cumulative authorization does not match dispatch identity")
        if digest != self.cumulative_bundle_sha256 or (doc := st.load_persisted_baseline(self.task, self.dispatch_id, self.run_id)) is None or doc.get("cumulative_bundle_sha256") != digest: raise _err(code_bundle.STALE, "/host-state", "cumulative authorization does not match baseline marker")
        declared, pin = _cumulative_scope(self.root, self.task); current = _scan_worktree(self.root, self.task, git_mode=self.baseline.mode == "git", baseline_files=self.baseline.files); fingerprint = _ws_fp(current)
        if (auth.get("baseline_digest"), auth.get("workspace_fp"), auth.get("declared"), auth.get("drawing_pin")) != (self._baseline_digest, fingerprint, list(declared), pin) or fingerprint != self._baseline_digest or declared != self.declared: raise _err(code_bundle.STALE, "/input/materials", "cumulative authorization does not match baseline, workspace, declared paths or drawing pin")
        adopted = _verify_cumulative(st, self.task, digest, current, declared); changed = adopted.bundle.changed; bindings = {rel: (current[rel].sha256, current[rel].size) for rel in changed}; snap = (changed, adopted.diff_bytes, bindings, {}, current, fingerprint, [[rel, "adopted", *bindings[rel], current[rel].fs_mode, current[rel].git_mode, digest] for rel in changed]); return snap, adopted, self._material_key(snap, authorization=auth)
    def _material_key(self, snap_data: tuple[Any, ...], *, source_root: Path | None = None, authorization: dict[str, Any] | None = None) -> str:
        src = self.root if source_root is None else source_root; pin, gates_digest = _state.drawing_pin_info(src, self.task), _state.gate_inputs_digest(src, gates=self.gates)
        if authorization is not None and (pin, gates_digest) != (authorization["drawing_pin"], authorization.get("gate_inputs_digest")): raise _err(code_bundle.STALE, "/input/materials", "cumulative gate inputs or drawing pin drifted")
        return _state.compute_material_key(baseline_mode=self.baseline.mode, baseline_digest=self._baseline_digest, snapshot_digest=snap_data[5], changes=snap_data[6], diff_bytes=snap_data[1], drawing_pin=pin, declared=self.declared, gate_inputs=gates_digest)
    def _produce_with_key(self, admitted: AdmittedRequest) -> tuple[PublishedBundle, str, str]:
        if not isinstance(admitted, AdmittedRequest) or (admitted.task, admitted.dispatch_id, admitted.run_id) != (self.task, self.dispatch_id, self.run_id) or not _HEX64_RE.fullmatch(admitted.request_sha256) or type(admitted.round_num) is not int or not (1 <= admitted.round_num <= self.max_rounds) or admitted.review_type != "code" or admitted.path != self.root / "dispatch" / self.task / f"review-request-{admitted.round_num}.json": raise _err("E_FIELD_OUT_OF_RANGE", "/request", "produce requires a host-issued AdmittedRequest matching producer identity")
        if not _state.verify_admit_token(st := _make_state(self.root, self._bound_state), admitted.host_token, task=self.task, dispatch_id=self.dispatch_id, run_id=self.run_id, round_num=admitted.round_num, request_sha256=admitted.request_sha256, at=(at_pair := _norm_at(admitted.at))[0]): raise _err("E_FIELD_OUT_OF_RANGE", "/request", "invalid or tampered host admission token")
        at_iso, at_dt = at_pair; prior = st.check_round_consistency(self.task, self.dispatch_id, self.run_id, round_num=admitted.round_num, req_sha=admitted.request_sha256)[0]; st.bind_round_request(self.task, self.dispatch_id, self.run_id, admitted.round_num, admitted.request_sha256)
        try: snap_data, adopted, mkey = self._snapshot(st, admitted.round_num)
        except code_bundle.BundleError as exc: raise (_err(code_bundle.STALE, "/input/materials", f"materials changed or reverted since request admission: {exc.detail}") if prior is not None else exc) from (exc if prior is not None else exc.__cause__)
        if prior is not None and mkey != prior["material_key"]: raise _err(code_bundle.STALE, "/input/materials", "materials or gate inputs changed since request admission")
        if prior is not None and adopted is None:
            pub = publish_bundle(self.root, task=self.task, baseline=self.baseline, declared=self.declared, at=prior["at"], code_facts=prior["code_facts"], _snap_data=snap_data); st.record_published_bundle(self.task, self.dispatch_id, self.run_id, pub.binding.sha256, request_sha256=admitted.request_sha256); return pub, mkey, snap_data[5]
        with _materialize_snapshot(self.root, self.task, snap_data[3], snap_data[1], snap_data[4], full=True, readonly=True) as snap_root, tempfile.TemporaryDirectory(prefix="codist-gate-out-") as gate_out:
            if self._material_key(snap_data, source_root=snap_root) != mkey: raise _err(code_bundle.STALE, "/input/materials", "gate inputs or ledger drifted during snapshot materialization")
            with st.lock_key_for_child(protected_files=(_state_name("ca", self.task, self.dispatch_id, self.run_id), _state_name("pub", self.task, adopted.binding.sha256)) if adopted else ()): facts = _collect_default_facts(snap_root, gates=self.gates, at_dt=at_dt, gate_out_dir=Path(gate_out))
            unchanged = self._snapshot(st, admitted.round_num)[2] == mkey if adopted else (_ws_fp(_scan_worktree(self.root, self.task, git_mode=self.baseline.mode == "git", baseline_files=self.baseline.files)) == snap_data[5] and self._material_key(snap_data) == mkey)
            _reject_if(not unchanged, "/input/materials", "materials or gate inputs changed during host gate execution", code_bundle.STALE); _reject_if(adopted is not None and canonical_bytes(facts) != canonical_bytes({k: v for k, v in adopted.bundle.code_facts.items() if k not in ("diff_path", "undeclared")}), "/code_facts", "live gate facts differ from the cumulative bundle", code_bundle.STALE)
            publish_args = dict(task=self.task, baseline=self.baseline, declared=self.declared, _snap_data=snap_data, _snap_root=snap_root)
            if adopted: pub = publish_bundle(self.root, **publish_args, at=adopted.bundle.at, code_facts=adopted.bundle.code_facts, _adopted=adopted)
            at_iso, facts = (adopted.bundle.at, adopted.bundle.code_facts) if adopted else (at_iso, facts); winner = _claim_admission(st, self.task, self.dispatch_id, self.run_id, admitted.request_sha256, mkey, at_iso, facts, round_num=admitted.round_num, review_type=admitted.review_type)
            if adopted is None: pub = publish_bundle(self.root, **publish_args, at=winner["at"], code_facts=winner["code_facts"])
        if adopted is None: st.record_published_bundle(self.task, self.dispatch_id, self.run_id, pub.binding.sha256, request_sha256=admitted.request_sha256)
        return pub, mkey, snap_data[5]
    def produce(self, admitted: AdmittedRequest) -> PublishedBundle: return self._produce_with_key(admitted)[0]
    def handle_request(self, request_path: str | Path, *, at: str | datetime, invoke_review: Callable[[PublishedBundle, AdmittedRequest], Any] | None = None) -> tuple[PublishedBundle, Any]:
        st = _make_state(self.root, self._bound_state); admitted = admit_review_request(self.root, request_path, task=self.task, dispatch_id=self.dispatch_id, run_id=self.run_id, max_rounds=self.max_rounds, at=at, handled_rounds=(), check_disk_round=False, state=st)
        _, existing, comp = st.check_round_consistency(self.task, self.dispatch_id, self.run_id, round_num=admitted.round_num, req_sha=admitted.request_sha256)
        if existing is not None:
            if comp is None: raise _err(code_bundle.STALE, "/round", "round launch claim exists with unknown outcome; refusing auto-reinvoke")
            try: _, _, cur_mkey = self._snapshot(st, admitted.round_num)
            except code_bundle.BundleError as exc: raise _err(code_bundle.STALE, "/input/materials", f"materials changed or reverted: {exc.detail}") from exc
            raise _err(code_bundle.STALE, "/input/materials", "materials changed since completed round") if cur_mkey != existing.get("material_key") else _err("E_FIELD_OUT_OF_RANGE", "/round", f"duplicate delivery for round {admitted.round_num}")
        if admitted.round_num in self.handled_rounds or _disk_round_handled(self.root, self.task, self.dispatch_id, self.run_id, admitted.round_num, state=st): raise _err("E_FIELD_OUT_OF_RANGE", "/round", f"duplicate delivery for round {admitted.round_num}")
        st.check_active_dispatch_ledger(self.task, self.dispatch_id, self.run_id); published, mkey, ws_fp = self._produce_with_key(admitted); _verify_before_consumer(self.root, self, published, ws_fp); st.check_active_dispatch_ledger(self.task, self.dispatch_id, self.run_id, require_present=True)
        if not st.claim_round_invocation(self.task, self.dispatch_id, self.run_id, admitted.round_num, request_sha256=admitted.request_sha256, material_key=mkey, bundle_sha256=published.binding.sha256, at_iso=published.bundle.at).claimed: raise _err("E_FIELD_OUT_OF_RANGE", "/round", f"duplicate delivery for round {admitted.round_num}")
        self.handled_rounds.add(admitted.round_num); result = invoke_review(published, admitted) if invoke_review is not None else None
        if (verified := _verify_handle_review_result(self.root, self.dispatch_id, admitted.round_num, published, result)) is not None or invoke_review is None: st.complete_round_invocation(self.task, self.dispatch_id, self.run_id, admitted.round_num, request_sha256=admitted.request_sha256, material_key=mkey, bundle_sha256=published.binding.sha256, outcome="built_only" if verified is None else "completed", report_rel=verified[0] if verified else "", report_sha256=verified[1] if verified else "")
        return published, result
def _verify_before_consumer(root: Path, producer: BundleProducer, published: PublishedBundle, ws_fp: str) -> None:
    binding = published.binding; code_bundle.verify_bundle(root, binding.path, expected=(binding.path, binding.sha256, binding.bytes_len)); _reject_if(_ws_fp(_scan_worktree(root, producer.task, git_mode=producer.baseline.mode == "git", baseline_files=producer.baseline.files)) != ws_fp, "/input/materials", "workspace drifted before consumer invocation", code_bundle.STALE)
_persist_baseline_doc = lambda st, baseline, declared, gates, cumulative_bundle_sha256=None: {"mode": baseline.mode, "declared": list(declared), "gates": [dict(sorted((str(k), v) for k, v in g.items())) for g in gates], "files": {rel: [e.sha256, e.size, e.fs_mode, e.git_mode, e.blob_oid, None if e.blob_oid is not None else st.store_blob(e.sha256, _baseline_bytes(baseline.root, rel, e, baseline.snap_dir))] for rel, e in sorted(baseline.files.items())}, **({"cumulative_bundle_sha256": cumulative_bundle_sha256} if cumulative_bundle_sha256 is not None else {})}
def _rebuild_completed_round(root_r: Path, producer: BundleProducer, st: _state.HostBundleState, rd: int, admitted: AdmittedRequest, existing: Mapping[str, Any], report_rel: str) -> str:
    if existing.get("request_sha256") != admitted.request_sha256 or (comp := st.load_round_completion(producer.task, producer.dispatch_id, producer.run_id, rd)) is None or comp.get("outcome") != "completed" or st.load_admission(producer.task, producer.dispatch_id, producer.run_id, admitted.request_sha256) is None: raise _err(code_bundle.STALE, "/round", "cannot rebuild uncompleted, mismatched, or missing-admission round")
    published, mkey, ws_fp = producer._produce_with_key(admitted); _reject_if(mkey != existing.get("material_key") or published.binding.sha256 != existing.get("bundle_sha256") or comp.get("report_rel") != report_rel, "/round", "rebuilt bundle or completion record mismatch", code_bundle.STALE)
    _verify_before_consumer(root_r, producer, published, ws_fp); _verify_consumer_report(root_r, report_rel, published, str(comp.get("report_sha256") or "")); return str(comp["report_sha256"])
def _cold_replay_proc(host: Any, path: Path) -> dict[str, Any] | None:
    if (m := _REQ_NAME_RE.fullmatch(path.name)) is None: return None
    with _ACTIVE_LOCK: active = (root_r := host.root.resolve(), host.task, host.dispatch_id, host.run_id) in _ACTIVE_PRODUCERS; rd = int(m.group(1)); report_rel = _report_path(host.dispatch_id, rd)
    if active or (st := _make_state(root_r)).classify_managed_dispatch(host.task, host.dispatch_id, host.run_id) is not ManagedState.MANAGED or not (st.round_claimed(host.task, host.dispatch_id, host.run_id, rd) or os.path.lexists(host.task_dir / f"review-result-{rd}.json") or os.path.lexists(root_r / report_rel)): return None
    started = host._now(); base = {"schema": review_channel.BRIDGE_RESULT_SCHEMA, "task": host.task, "dispatch_id": host.dispatch_id, "run_id": host.run_id, "bound_task": host.task, "bound_dispatch_id": host.dispatch_id, "bound_run_id": host.run_id, "round": rd, "type": "code", "ignored_fields": [], "ignored_fields_truncated": False, "at": started.isoformat() if isinstance(started, datetime) else ""}
    try:
        admitted = admit_review_request(root_r, path, task=host.task, dispatch_id=host.dispatch_id, run_id=host.run_id, max_rounds=host.max_rounds, at=started, check_disk_round=False, state=st, allow_create_key=False)
        _reject_if((existing := st.check_round_consistency(host.task, host.dispatch_id, host.run_id, round_num=rd, req_sha=admitted.request_sha256)[1]) is None, "/round", "cold replay missing round claim", code_bundle.STALE)
        if (producer := BundleProducer.recover(root_r, task=host.task, dispatch_id=host.dispatch_id, run_id=host.run_id, state=st, max_rounds=host.max_rounds)) is None: raise _err("E_FIELD_MISSING", "/dispatch", "missing persisted baseline for cold rebuild")
        rcpt = {**base, "request_sha256": admitted.request_sha256, "ok": True, "status": "completed", "code": "", "error_kind": "", "reason": "", "message": "", "report": report_rel, "report_sha256": _rebuild_completed_round(root_r, producer, st, rd, admitted, existing, report_rel), "exit_code": 0}
        (host._publish_receipt(f"review-result-{rd}.json", rcpt) if not os.path.lexists(host.task_dir / f"review-result-{rd}.json") else None); host._confirm_if_completed(rcpt); return rcpt
    except code_bundle.BundleError as exc: return {**base, "request_sha256": None, "ok": False, "status": "failed", "code": exc.code, "error_kind": "business_reject", "reason": "review_rejected", "message": exc.detail[:240], "report": None, "report_sha256": None, "exit_code": 2}
def _cold_recover_host(host: Any) -> list[dict[str, Any]]:
    with _ACTIVE_LOCK: active = (root_r := host.root.resolve(), host.task, host.dispatch_id, host.run_id) in _ACTIVE_PRODUCERS
    if active or _make_state(root_r).classify_managed_dispatch(host.task, host.dispatch_id, host.run_id) is not ManagedState.MANAGED: return []
    requests, receipts = [], []
    for name in host._seen_files:
        if (match := _REQ_NAME_RE.fullmatch(name)) and os.path.lexists(path := host.task_dir / name): requests.append((int(match.group(1)), path))
    for _, path in sorted(requests):
        if (receipt := _cold_replay_proc(host, path)) is not None: receipts.append(receipt)
    return receipts
def _finalize_bridge_completion(host: Any, rcpt: Any) -> None:
    if not isinstance(rcpt, Mapping) or type(rd := rcpt.get("round")) is not int or not isinstance(pcomp := getattr(_TLS_ADMITTED, "pending_comp", None), dict) or (item := pcomp.pop((id(host), rd), None)) is None: return
    st, task, did, rid, req_sha, mkey, published, report_rel, pub_sha = item
    if rcpt.get("ok") is not True or rcpt.get("status") != "completed" or rcpt.get("exit_code") != 0 or rcpt.get("report") != report_rel or rcpt.get("report_sha256") != pub_sha or (rname := f"review-result-{rd}.json") in host._pending_receipts or not review_channel.bridge_receipt_matches(disk := review_channel.read_bridge_receipt(host.task_dir / rname)[0], dispatch_id=did, run_id=rid, round_num=rd, request_sha256=req_sha) or disk.get("ok") is not True or disk.get("status") != "completed" or disk.get("report") != report_rel or disk.get("report_sha256") != pub_sha: return
    with suppress(code_bundle.BundleError): _verify_consumer_report(host.root, report_rel, published, pub_sha); st.complete_round_invocation(task, did, rid, rd, request_sha256=req_sha, material_key=mkey, bundle_sha256=published.binding.sha256, outcome="completed", report_rel=report_rel, report_sha256=pub_sha)
def ensure_host_review_hook() -> None:
    global _HOOK_INSTALLED
    with _ACTIVE_LOCK:
        if _HOOK_INSTALLED: return
        orig_poll, orig_proc, orig_val, orig_run = review_channel.HostReview.poll_once, review_channel.HostReview._process_request, review_channel.HostReview._validate_request, review_channel.HostReview._run_review
        def _wrapped_poll(self: Any) -> list[dict[str, Any]]:
            with self._req_lock: cold_rcpts = ([] if getattr(self, "_codist_cold_recovered", False) else (setattr(self, "_codist_cold_recovered", True) or _cold_recover_host(self)))
            return cold_rcpts + orig_poll(self)
        def _wrapped_proc(self: Any, path: Path, *, from_poll: bool) -> Any:
            if (cold_rcpt := _cold_replay_proc(self, path)) is not None: return cold_rcpt
            try: _TLS_ADMITTED.reqs, _TLS_ADMITTED.pending_comp = {}, {}; rcpt = orig_proc(self, path, from_poll=from_poll); _finalize_bridge_completion(self, rcpt); return rcpt
            finally: _TLS_ADMITTED.reqs, _TLS_ADMITTED.pending_comp = {}, {}
        def _wrapped_val(self: Any, raw: bytes | None, read_err: str, suffix: str) -> Any:
            if not (res := orig_val(self, raw, read_err, suffix))[6] and res[0] is not None and raw is not None and isinstance(reqs := getattr(_TLS_ADMITTED, "reqs", None), dict): reqs[(id(self), res[0])] = (self.task_dir / f"review-request-{res[0]}.json", self.task, self.dispatch_id, self.run_id, res[0], res[1], sha256_hex(raw))
            return res
        def _wrapped_run(self: Any, review_args: list[str], started: datetime, report_rel: str, *, prior_sha: str = "") -> Any:
            root_r, key = self.root.resolve(), (self.root.resolve(), self.task, self.dispatch_id, self.run_id); st = _make_state(root_r)
            if (mstate := st.classify_managed_dispatch(self.task, self.dispatch_id, self.run_id)) is ManagedState.CONFLICT: return _fail_tuple("E_FIELD_OUT_OF_RANGE", "/dispatch", "managed dispatch evidence conflict or missing")
            with _ACTIVE_LOCK: producer = _ACTIVE_PRODUCERS.get(key)
            if cold := (producer is None):
                if mstate is ManagedState.UNMANAGED: return orig_run(self, review_args, started, report_rel, prior_sha=prior_sha)
                try: _reject_if((producer := BundleProducer.recover(root_r, task=self.task, dispatch_id=self.dispatch_id, run_id=self.run_id, state=st, max_rounds=self.max_rounds)) is None, "/dispatch", "managed dispatch missing active bundle producer", "E_FIELD_MISSING")
                except code_bundle.BundleError as exc: return _fail_tuple(exc.code, exc.path, exc.detail)
            rd = next((int(review_args[i + 1]) for i, tok in enumerate(review_args) if tok == "--self-review-round" and i + 1 < len(review_args) and review_args[i + 1].isdigit()), 1)
            if (raw_adm := reqs.pop((id(self), rd), None) if isinstance(reqs := getattr(_TLS_ADMITTED, "reqs", None), dict) else None) is None or raw_adm[1:4] != (self.task, self.dispatch_id, self.run_id) or not raw_adm[6]: return _fail_tuple("E_FIELD_MISSING", "/request", "missing admitted self-review request")
            try:
                at_iso, req_sha = _norm_at(started)[0], raw_adm[6]; adm_rec, existing, _ = st.check_round_consistency(self.task, self.dispatch_id, self.run_id, round_num=rd, req_sha=req_sha)
                if cold and existing is None: return _fail_tuple(code_bundle.STALE, "/round", "cold managed bridge has prior admission without completed round") if adm_rec is not None else _fail_tuple("E_FIELD_MISSING", "/dispatch", "cold managed bridge without active producer or completed round")
                admitted = AdmittedRequest(*raw_adm, at_iso, _state.sign_admit_token(st, task=self.task, dispatch_id=self.dispatch_id, run_id=self.run_id, round_num=rd, request_sha256=req_sha, at=at_iso, allow_create=not cold))
                if existing is not None: return 0, "", "", False, False, "", _rebuild_completed_round(root_r, producer, st, rd, admitted, existing, report_rel), True
                st.check_active_dispatch_ledger(self.task, self.dispatch_id, self.run_id); published, mkey, ws_fp = producer._produce_with_key(admitted); _verify_before_consumer(self.root, producer, published, ws_fp); st.check_active_dispatch_ledger(self.task, self.dispatch_id, self.run_id, require_present=True)
                if not (claim := st.claim_round_invocation(self.task, self.dispatch_id, self.run_id, rd, request_sha256=req_sha, material_key=mkey, bundle_sha256=published.binding.sha256, at_iso=published.bundle.at)).claimed: return 0, "", "", False, False, "", _rebuild_completed_round(root_r, producer, st, rd, admitted, claim.record, report_rel), True
                _verify_before_consumer(self.root, producer, published, ws_fp); res = orig_run(self, review_args, started, report_rel, prior_sha=prior_sha)
                if res[0] == 0 and not res[3] and not res[4] and res[7] and _HEX64_RE.fullmatch(res[6]):
                    _verify_consumer_report(self.root, report_rel, published, res[6])
                    if isinstance(pcomp := getattr(_TLS_ADMITTED, "pending_comp", None), dict): pcomp[(id(self), rd)] = (st, self.task, self.dispatch_id, self.run_id, req_sha, mkey, published, report_rel, res[6])
                return res
            except code_bundle.BundleError as exc: return _fail_tuple(exc.code, exc.path, exc.detail)
        review_channel.HostReview.poll_once, review_channel.HostReview._process_request, review_channel.HostReview._validate_request, review_channel.HostReview._run_review, _HOOK_INSTALLED = _wrapped_poll, _wrapped_proc, _wrapped_val, _wrapped_run, True  # type: ignore[method-assign]
def wrap_execute(root: str | Path, run: Any, execute: Callable[..., Any], *, store: Any = None, state: _state.HostBundleState | None = None) -> Callable[..., Any]:
    route = getattr(run, "route", None) or {}; target, dispatch_id, run_id = route.get("target"), getattr(run, "dispatch_id", None), getattr(run, "run_id", None)
    if route.get("worker_type") != "code" or not target or not dispatch_id or not run_id: return execute
    _task_parts(target); resolved, events = _validate_root(root), (store.verified_events() if store is not None else ()); declared = resolve_declared_paths(resolved, target, events=events); ensure_host_review_hook(); st = _make_state(resolved, state); key = (resolved, target, dispatch_id, run_id)
    with _ACTIVE_LOCK:
        if key in _ACTIVE_PRODUCERS or st.classify_managed_dispatch(target, dispatch_id, run_id, events=events, allow_uncommitted=True) is not ManagedState.UNMANAGED: raise _err("E_FIELD_OUT_OF_RANGE", "/dispatch", f"duplicate or conflicting bundle producer for {dispatch_id}")
    head = events[-1]["hash"]; stage_name = _state_name("cs", target, head); staged = st._read_signed(stage_name, expected_schema=_CUMULATIVE_STAGE); baseline, gates, digest = capture_baseline(resolved, task=target), tuple(getattr(run, "gates", ())), staged.get("bundle_sha256") if staged else None; protected = (_state_name("md", dispatch_id), _state_name("mr", run_id), *(_state_name(prefix, target, dispatch_id, run_id) for prefix in ("m", "bl", "mreg")))
    if staged is not None:
        try: _reject_if(staged != {**_stage_body(st, target, head, digest, baseline.files, declared, gates, events), "repo_id": st.repo_id}, "/host-state", "staged cumulative head, identity or materials drifted", code_bundle.STALE); protected += (_state_name("pub", target, digest),)
        except BaseException: baseline.snap_tmp.cleanup(); raise
    producer = BundleProducer(resolved, task=target, dispatch_id=dispatch_id, run_id=run_id, baseline=baseline, declared=declared, gates=gates, state=st, cumulative_bundle_sha256=digest)
    _reject_if(not st.register_managed_dispatch(target, dispatch_id, run_id, baseline_doc=_persist_baseline_doc(st, baseline, declared, gates, digest)), "/dispatch", f"duplicate bundle producer for {dispatch_id}")
    def _wrapped(exec_run: Any, now_fn: Any, *, started: Any = None, control: Any = None) -> Any:
        with st.lock_key_for_child(protected_files=protected):
            if staged is not None:
                st.check_active_dispatch_ledger(target, dispatch_id, run_id); requested = supervisor_resume.dispatch_event(_cumulative_events(resolved), "dispatch.requested", dispatch_id)
                if requested is None or requested["prev_hash"] != head or st._read_signed(stage_name, expected_schema=_CUMULATIVE_STAGE) != staged: raise _err(code_bundle.STALE, "/ledger", "dispatch request or stage does not match expected head")
                authorize_cumulative_bundle(resolved, task=target, bundle_sha256=digest, dispatch_id=dispatch_id, run_id=run_id, state=st, _staged=staged); (st.state_dir(create=False) / stage_name).unlink()
            with _ACTIVE_LOCK: _reject_if(key in _ACTIVE_PRODUCERS, "/dispatch", f"duplicate active bundle producer for {dispatch_id}"); _ACTIVE_PRODUCERS[key] = producer
            try: return execute(exec_run, now_fn, started=started, control=control)
            finally:
                with _ACTIVE_LOCK: _ACTIVE_PRODUCERS.pop(key)
    return _wrapped
