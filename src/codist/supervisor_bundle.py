"""Host-side deterministic code-bundle producer, atomic publisher, and review admission seam."""
from __future__ import annotations
import ctypes, difflib, hashlib, hmac, io, json, os, re, secrets, stat, struct, tempfile, threading, time
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from contextlib import ExitStack, contextmanager, suppress
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator, NamedTuple
from . import arch_clock, arch_headroom, arch_register, code_bundle, drawing_codes, ledger_store, ledger_view, process_tree, ratchet_inputs, review_channel, review_schema, supervisor_loop, supervisor_queue
from .canonical import sha256_hex
DIFF_FILENAME, BUNDLE_FILENAME, _ADMISSION_SCHEMA = "task.diff", "code-bundle.json", "codist/bundle-admission@1"
MAX_REQUEST_BYTES, MAX_FILE_BYTES, MAX_TOTAL_BYTES, MAX_DIFF_BYTES = 65536, 16 * 1024 * 1024, 64 * 1024 * 1024, 16 * 1024 * 1024
MAX_CHANGED_FILES, MAX_SCAN_FILES, MAX_GIT_STDOUT_BYTES, MAX_DIFF_LINES, _GIT_TIMEOUT_S, _GIT_BIN = 256, 200000, 32 * 1024 * 1024, 100000, 15.0, "git"
EXCLUDED_TOP_DIRS, _HANDLED_STATUSES = frozenset({".git", ".codist", "ledger", "reviews", "run"}), frozenset({"completed", "timed_out", "failed", "aborted"})
_REQ_NAME_RE = re.compile(r"review-request-([1-9][0-9]*)\.json\Z")
_PROTO_FILE_RE = re.compile(r"(?:code-bundle\.json|task\.diff|\.bridge-state\.json|review-request-[A-Za-z0-9._-]+\.json|review-result-[A-Za-z0-9._-]+(?:\.rejected)?\.json|\.(?:code-bundle\.json|task\.diff|\.bridge-state\.json|review-result-[A-Za-z0-9._-]+(?:\.rejected)?\.json)\.[0-9A-Za-z._-]+\.tmp)\Z")
_ACTIVE_LOCK, _HOOK_INSTALLED, _TLS_ADMITTED, _POSIX_EXEC = threading.Lock(), False, threading.local(), (os.name != "nt")
_ACTIVE_PRODUCERS: dict[tuple[Path, str, str, str], BundleProducer] = {}; _DEFAULT_FACTS_PROVIDER: Callable[[Path, str], Mapping[str, Any]] | None = None; _HOST_STATE_BASE: Path | None = None
class FileEntry(NamedTuple): sha256: str; size: int; fs_mode: str; git_mode: str | None = None; blob_oid: str | None = None; raw: bytes | None = None; snap_file: str | None = None
class RoundBaseline(NamedTuple): root: Path; mode: str; files: Mapping[str, FileEntry]; task: str | None = None; snap_dir: Path | None = None; snap_tmp: Any = None
class AdmittedRequest(NamedTuple): path: Path; task: str; dispatch_id: str; run_id: str; round_num: int; review_type: str; request_sha256: str; at: str
class PublishedBundle(NamedTuple): bundle: code_bundle.CodeBundle; binding: code_bundle.FileBinding; diff_path: str; diff_bytes: bytes; bundle_bytes: bytes
def _err(code: str, path: str, detail: str) -> code_bundle.BundleError: return code_bundle.BundleError(code, path, detail)
def _task_parts(task: str) -> tuple[str, str]: code_bundle.task_path(task); drw, tid = task.split("/", 1); return drw, tid
def _mode_changed(b: FileEntry | None, a: FileEntry) -> bool: return (("100644", "100644") if b is None else (b.fs_mode, b.git_mode or "100644")) != (a.fs_mode, a.git_mode or "100644")
def _norm_at(at: str | datetime) -> tuple[str, datetime]:
    if isinstance(at, datetime) and at.tzinfo is not None and at.utcoffset() is not None: return at.isoformat(), at
    if isinstance(at, str) and review_schema.is_offset_time(at): return at, datetime.fromisoformat(at.replace("Z", "+00:00"))
    raise _err("E_FIELD_OUT_OF_RANGE", "/at", "timestamp requires timezone / offset ISO-8601")
def _validate_root(root: str | Path) -> Path:
    try: st = (raw := Path(root)).lstat()
    except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/root", f"invalid root: {exc}") from exc
    if supervisor_loop._is_link(st) or not stat.S_ISDIR(st.st_mode): raise _err("E_FIELD_OUT_OF_RANGE", "/root", "root must be a non-link directory")
    return raw.resolve(strict=True)
def _is_excluded(rel: str, task: str | None) -> bool:
    if not (parts := rel.split("/")) or parts[0] in EXCLUDED_TOP_DIRS or "__pycache__" in parts: return True
    if task is None or not rel.startswith(prefix := f"dispatch/{task}/"): return False
    return (rest := rel[len(prefix):]) == "review-runs" or rest.startswith("review-runs/") or ("/" not in rest and _PROTO_FILE_RE.fullmatch(rest) is not None)
def _inspect_file(root: Path, rel: str, *, limit: int = MAX_FILE_BYTES, single_link: bool = False, git_mode: str | None = None, index_oid: str | None = None, baseline_entry: FileEntry | None = None, raw_budget_left: int | None = None, snap_dir: Path | None = None) -> tuple[FileEntry | None, int]:
    cur, st, parts = root, None, rel.split("/")
    for idx, part in enumerate(parts):
        if not part or part in (".", "..") or "\\" in part or ":" in part: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"unsafe path: {rel!r}")
        try: st = (cur := cur / part).lstat()
        except FileNotFoundError: return None, 0
        except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"cannot inspect {rel}: {exc}") from exc
        if supervisor_loop._is_link(st) or (idx == len(parts) - 1 and (not stat.S_ISREG(st.st_mode) or (single_link and st.st_nlink > 1))): raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"invalid file or link: {rel}")
        if idx < len(parts) - 1 and not stat.S_ISDIR(st.st_mode): return None, 0
    if st is None or not cur.resolve(strict=True).is_relative_to(root) or st.st_size > limit: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"out of bounds or over budget: {rel}")
    with cur.open("rb") as fh:
        if ((fst := os.fstat(fh.fileno())).st_dev, fst.st_ino) != (st.st_dev, st.st_ino) or not stat.S_ISREG(fst.st_mode) or fst.st_size > limit: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"file changed while reading: {rel}")
        fs_mode, h256, hgit = ("100755" if _POSIX_EXEC and (fst.st_mode & 0o111) else "100644"), hashlib.sha256(), ((hashlib.sha256 if len(index_oid) == 64 else hashlib.sha1)(f"blob {fst.st_size}\0".encode("ascii")) if index_oid else None)
        buf_cap = 0 if snap_dir is not None else (limit if raw_budget_left is None else min(limit, max(0, raw_budget_left))); chunks: list[bytes] | None = [] if (snap_dir is None and fst.st_size <= buf_cap) else None; total = 0
        while chunk := fh.read(min(65536, limit + 1 - total)):
            if (total := total + len(chunk)) > limit: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"file exceeds byte budget: {rel}")
            h256.update(chunk); (hgit.update(chunk) if hgit is not None else None)
            if chunks is not None: chunks.append(chunk) if total <= buf_cap else (chunks := None)
        digest = h256.hexdigest()
        if hgit is not None and total == fst.st_size and hgit.hexdigest() == index_oid: return FileEntry(digest, total, fs_mode, git_mode, index_oid), 0
        if baseline_entry is not None and (baseline_entry.sha256, baseline_entry.size) == (digest, total) and not _mode_changed(baseline_entry, FileEntry(digest, total, fs_mode, git_mode)): return FileEntry(digest, total, fs_mode, git_mode), 0
        if snap_dir is not None:
            if (target := snap_dir / (snap_name := f"{digest}.bin")).exists(): return FileEntry(digest, total, fs_mode, git_mode, snap_file=snap_name), 0
            if raw_budget_left is not None and total > raw_budget_left: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"workspace exceeds snapshot budget: {rel}")
            fh.seek(0); tmp_snap, hchk, copied = snap_dir / f".{digest}.{secrets.token_hex(4)}.tmp", hashlib.sha256(), 0
            try:
                with tmp_snap.open("xb") as sfh:
                    while chunk := fh.read(65536):
                        if (copied := copied + len(chunk)) > limit: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"file grew during snapshot: {rel}")
                        hchk.update(chunk); sfh.write(chunk)
                if (copied, hchk.hexdigest()) != (total, digest): raise _err(code_bundle.STALE, "/artifact", f"file drifted during snapshot: {rel}")
                with suppress(FileExistsError): os.link(tmp_snap, target)
            finally: tmp_snap.unlink(missing_ok=True)
            return FileEntry(digest, total, fs_mode, git_mode, snap_file=snap_name), total
    if chunks is None: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"workspace exceeds raw byte budget: {rel}")
    return FileEntry(digest, total, fs_mode, git_mode, raw=b"".join(chunks)), total
def _read_regular_file(root: Path, rel: str, *, limit: int = MAX_FILE_BYTES, single_link: bool = False) -> bytes | None: return None if (e := _inspect_file(root, rel, limit=limit, single_link=single_link)[0]) is None else e.raw
def _git(root: Path, args: Sequence[str], *, ok_codes: tuple[int, ...] = (0,), timeout_s: float | None = None) -> tuple[int, bytes]:
    with tempfile.TemporaryDirectory(prefix="codist-git-") as td:
        pin, pout, perr = (b := Path(td)) / "in", b / "out", b / "err"; pin.write_bytes(b""); ctrl, done, over = process_tree.TreeControl(), threading.Event(), threading.Event()
        def _watch(dl: float = time.monotonic() + (_GIT_TIMEOUT_S if timeout_s is None else timeout_s)) -> None:
            while not done.wait(0.05):
                with suppress(OSError):
                    if pout.exists() and pout.stat().st_size > MAX_GIT_STDOUT_BYTES: over.set(); ctrl.cancel(); return
                if time.monotonic() >= dl: ctrl.cancel(); return
        (wt := threading.Thread(target=_watch, daemon=True)).start()
        try: res = process_tree.run_process((_GIT_BIN, *args), cwd=root, prompt_file=pin, stdout=pout, stderr=perr, timeout=None, control=ctrl)
        except OSError as exc: raise _err("E_INTERNAL", "/worktree", f"git failed: {exc}") from exc
        finally: done.set(); wt.join(1.0)
        if over.is_set() or (pout.exists() and pout.stat().st_size > MAX_GIT_STDOUT_BYTES): raise _err("E_FIELD_OUT_OF_RANGE", "/worktree", f"git stdout exceeds {MAX_GIT_STDOUT_BYTES} bytes")
        if res.timed_out or res.exit_code not in ok_codes: raise _err("E_INTERNAL", "/worktree", f"git {' '.join(args)} {'timed out' if res.timed_out else f'exited {res.exit_code}'}")
        return res.exit_code, pout.read_bytes()
def _is_git_root(root: Path) -> bool: return os.path.lexists(root / ".git") and (r1 := _git(root, ["rev-parse", "--is-inside-work-tree"], ok_codes=(0, 128)))[0] == 0 and r1[1].strip() == b"true" and (r2 := _git(root, ["rev-parse", "--show-toplevel"], ok_codes=(0, 128)))[0] == 0 and Path(r2[1].decode("utf-8", "surrogateescape").strip()).resolve() == root
def _git_tracked(root: Path, task: str | None) -> dict[str, tuple[str, str]]:
    tracked: dict[str, tuple[str, str]] = {}
    for entry in _git(root, ["ls-files", "-s", "-z"])[1].split(b"\0"):
        if not entry or b"\t" not in entry or len(parts := (meta := entry.split(b"\t", 1))[0].split(b" ")) < 2 or _is_excluded(rel := meta[1].decode("utf-8", "surrogateescape").replace("\\", "/"), task): continue
        if (mode := parts[0].decode("ascii", "replace")) not in ("100644", "100755"): raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"unsupported git mode {mode}: {rel}")
        tracked[rel] = (mode, parts[1].decode("ascii", "replace"))
    return tracked
def _scan_worktree(root: Path, task: str | None, *, git_mode: bool, baseline_files: Mapping[str, FileEntry] | None = None, snap_dir: Path | None = None) -> dict[str, FileEntry]:
    tracked, snapshot, scanned, used_bytes = (_git_tracked(root, task) if git_mode else {}), {}, 0, 0
    def _on_err(exc: OSError) -> None:
        with suppress(ValueError, OSError):
            if exc.filename and (rel := Path(exc.filename).resolve(strict=False).relative_to(root).as_posix()) not in ("", ".") and _is_excluded(rel, task): return
        raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"cannot scan directory: {exc}") from exc
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=_on_err):
        parent, kept = Path(directory), []
        for name in sorted(dirs):
            if _is_excluded(rel := (child := parent / name).relative_to(root).as_posix(), task): continue
            try:
                if supervisor_loop._is_link(child.lstat()): raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"symlink dir not allowed: {rel}")
            except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"cannot inspect dir {rel}: {exc}") from exc
            kept.append(name)
        dirs[:] = kept
        for name in sorted(files):
            if _is_excluded(rel := (parent / name).relative_to(root).as_posix(), task): continue
            if (scanned := scanned + 1) > MAX_SCAN_FILES: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"workspace exceeds scan limit ({MAX_SCAN_FILES})")
            t_mode, t_oid = tracked.get(rel, (None, None)); got, cost = _inspect_file(root, rel, git_mode=t_mode, index_oid=(t_oid if baseline_files is None else None), baseline_entry=(None if baseline_files is None else baseline_files.get(rel)), raw_budget_left=MAX_TOTAL_BYTES - used_bytes, snap_dir=snap_dir)
            if got is not None: used_bytes += cost; snapshot[rel] = got
    return snapshot
def _ws_fp(entries: Mapping[str, FileEntry]) -> str: return sha256_hex(json.dumps([[p, e.sha256, e.size, e.fs_mode, e.git_mode] for p, e in sorted(entries.items())], separators=(",", ":")).encode("utf-8"))
def capture_baseline(root: str | Path, *, task: str | None = None) -> RoundBaseline:
    resolved = _validate_root(root); (None if task is None else _task_parts(task)); mode = "git" if _is_git_root(resolved) else "fs"; snap_tmp = tempfile.TemporaryDirectory(prefix="codist-base-snap-")
    try: return RoundBaseline(resolved, mode, _scan_worktree(resolved, task, git_mode=(mode == "git"), snap_dir=Path(snap_tmp.name)), task, Path(snap_tmp.name), snap_tmp)
    except BaseException: snap_tmp.cleanup(); raise
def resolve_declared_paths(root: str | Path, task: str, *, events: Sequence[Mapping[str, Any]]) -> tuple[str, ...]:
    resolved, (drawing_id, task_id) = _validate_root(root), _task_parts(task)
    if not events or (pin := supervisor_queue.drawing_facts(list(events)).active) is None or pin.drawing_id != drawing_id: raise _err("E_FIELD_OUT_OF_RANGE", "/drawing", f"no verified active pin for {drawing_id}")
    try: block = ledger_view._registered_contract(resolved, asdict(pin))
    except (ValueError, OSError) as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/drawing", f"registered drawing verification failed: {exc}") from exc
    if not isinstance(task_doc := next((t for t in block.get("tasks", ()) if isinstance(t, Mapping) and t.get("task_id") == task_id), None), Mapping): raise _err("E_FIELD_OUT_OF_RANGE", "/task", f"task {task_id} not in registered {drawing_id}")
    decl = task_doc.get("declarations") if isinstance(task_doc.get("declarations"), Mapping) else {}
    return tuple(sorted({raw.strip() for key in ("writes", "created", "modified") for item in (decl.get(key) if isinstance(decl.get(key), (list, tuple)) else ()) if isinstance(raw := (item if isinstance(item, str) else item.get("path") if isinstance(item, Mapping) else None), str) and raw.strip() and "*" not in raw}))
def _baseline_bytes(root: Path, rel: str, entry: FileEntry, snap_dir: Path | None) -> bytes:
    if entry.raw is not None: return entry.raw
    data = (snap_dir / entry.snap_file).read_bytes() if (entry.snap_file and snap_dir is not None) else (_git(root, ["cat-file", "blob", entry.blob_oid])[1] if entry.blob_oid else None)
    if data is None or (len(data), sha256_hex(data)) != (entry.size, entry.sha256): raise _err(code_bundle.STALE, "/changed", f"baseline bytes unavailable or mismatch: {rel}")
    return data
def _bounded_lines(data: bytes, cap: int, rel: str) -> list[str]:
    lines: list[str] = []
    with io.TextIOWrapper(io.BytesIO(data), encoding="utf-8", newline="") as rdr:
        for ln in rdr:
            if len(lines) >= cap: raise _err("E_FIELD_OUT_OF_RANGE", "/diff", f"diff lines exceed {MAX_DIFF_LINES}: {rel}")
            lines.append(ln)
    return lines
def _format_file_diff(rel: str, before: bytes | None, after: bytes, *, budget: int) -> bytes:
    if budget <= 0 or (before is None and len(after) > budget): raise _err("E_FIELD_OUT_OF_RANGE", "/diff", f"task.diff exceeds {MAX_DIFF_BYTES} bytes")
    from_name, to_name = ("/dev/null" if before is None else f"a/{rel}"), f"b/{rel}"
    try: old_lines = [] if before is None else _bounded_lines(before, MAX_DIFF_LINES, rel); new_lines = _bounded_lines(after, MAX_DIFF_LINES - len(old_lines), rel)
    except UnicodeDecodeError:
        out = f"--- {from_name}\n+++ {to_name}\n@@ -0,0 +0,0 @@\nBinary files differ (before={'none' if before is None else sha256_hex(before)}, after={sha256_hex(after)})\n".encode("utf-8")
        if len(out) > budget: raise _err("E_FIELD_OUT_OF_RANGE", "/diff", f"task.diff exceeds {MAX_DIFF_BYTES} bytes")
        return out
    parts, used = [], 0
    for ln in difflib.unified_diff(old_lines, new_lines, fromfile=from_name, tofile=to_name, lineterm="\n"):
        if (used := used + len(part := (ln if ln.endswith("\n") else ln + "\n\\ No newline at end of file\n").encode("utf-8"))) > budget: raise _err("E_FIELD_OUT_OF_RANGE", "/diff", f"task.diff exceeds {MAX_DIFF_BYTES} bytes")
        parts.append(part)
    if len(out := b"".join(parts) if parts else f"--- {from_name}\n+++ {to_name}\n@@ -0,0 +0,0 @@\n".encode("utf-8")) > budget: raise _err("E_FIELD_OUT_OF_RANGE", "/diff", f"task.diff exceeds {MAX_DIFF_BYTES} bytes")
    return out
def _extract_snapshot(resolved: Path, baseline: RoundBaseline, *, task: str) -> tuple[tuple[str, ...], bytes, dict[str, tuple[str, int]], dict[str, bytes], dict[str, FileEntry], str]:
    if resolved != baseline.root: raise _err("E_FIELD_OUT_OF_RANGE", "/root", "baseline root mismatch")
    current, changed, chunks, bindings, after_raw, diff_len = _scan_worktree(resolved, task, git_mode=(baseline.mode == "git"), baseline_files=baseline.files), [], [], {}, {}, 0
    for rel in sorted(set(current) | set(baseline.files)):
        if _is_excluded(rel, task): continue
        b_item, a_item = baseline.files.get(rel), current.get(rel)
        if a_item is None or _mode_changed(b_item, a_item): raise _err("E_FIELD_OUT_OF_RANGE", "/changed", f"deleted or mode-changed file not supported: {rel}")
        if b_item is not None and (b_item.sha256, b_item.size) == (a_item.sha256, a_item.size): continue
        if len(changed) + 1 > MAX_CHANGED_FILES: raise _err("E_FIELD_OUT_OF_RANGE", "/changed", f"changed file count exceeds {MAX_CHANGED_FILES}")
        if a_item.raw is None: raise _err(code_bundle.STALE, "/changed", f"missing after bytes: {rel}")
        chunk = _format_file_diff(rel, None if b_item is None else _baseline_bytes(resolved, rel, b_item, baseline.snap_dir), a_item.raw, budget=MAX_DIFF_BYTES - diff_len); diff_len += len(chunk); changed.append(rel); chunks.append(chunk); bindings[rel] = (a_item.sha256, a_item.size); after_raw[rel] = a_item.raw
    if not changed: raise _err("E_FIELD_OUT_OF_RANGE", "/changed", "no real workspace changes since round baseline")
    return tuple(changed), b"".join(chunks), bindings, after_raw, current, _ws_fp(current)
def extract_real_changes(root: str | Path, baseline: RoundBaseline, *, task: str) -> tuple[tuple[str, ...], bytes, dict[str, tuple[str, int]]]: return _extract_snapshot(_validate_root(root), baseline, task=(_task_parts(task) and task))[:3]
@contextmanager
def _materialize_snapshot(root: Path, task: str, after_raw: Mapping[str, bytes], diff_bytes: bytes, current: Mapping[str, FileEntry], *, full: bool) -> Iterator[Path]:
    with tempfile.TemporaryDirectory(prefix="codist-bundle-snap-") as td:
        snap = Path(td).resolve(); _put = lambda rel, data: ((dst := snap / rel).parent.mkdir(parents=True, exist_ok=True), dst.write_bytes(data)); _put(f"dispatch/{task}/{DIFF_FILENAME}", diff_bytes)
        for rel, data in after_raw.items(): _put(rel, data)
        if full:
            for rel, e in current.items():
                if rel not in after_raw:
                    if (raw := _read_regular_file(root, rel)) is None or (len(raw), sha256_hex(raw)) != (e.size, e.sha256): raise _err(code_bundle.STALE, "/input/materials", f"material drifted while snapshotting: {rel}")
                    _put(rel, raw)
            if (cfg := _read_regular_file(root, ".codist/agents.json")) is not None: _put(".codist/agents.json", cfg)
            if (ld := root / "ledger").is_dir() and not supervisor_loop._is_link(ld.lstat()):
                for dp, ds, fs in os.walk(ld, followlinks=False):
                    if any(supervisor_loop._is_link((Path(dp) / dn).lstat()) for dn in ds): raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", "symlink in ledger")
                    for fn in fs:
                        if (raw := _read_regular_file(root, rel := (Path(dp) / fn).relative_to(root).as_posix())) is not None: _put(rel, raw)
        yield snap
def _win_handle_identity(handle: int | None) -> tuple[int, int] | None:
    if handle is None or not review_channel._win_k32().GetFileInformationByHandle(handle, buf := ctypes.create_string_buffer(52)): return None
    attrs, vol, hi, lo = struct.unpack_from("<I", buf, 0)[0], struct.unpack_from("<I", buf, 28)[0], *struct.unpack_from("<II", buf, 44)
    return None if (attrs & 0x400) or not (attrs & 0x10) else (vol, (hi << 32) | lo)
def _verify_chain(chain: Sequence[tuple[Path, tuple[int, int]]], logical: str, detail: str, *, code: str = "E_FIELD_OUT_OF_RANGE") -> None:
    if any(review_channel._is_reparse_link(p) or review_channel._dir_changed(p, ident) for p, ident in chain): raise _err(code, logical, detail)
def _open_seg_posix(dfd: int, seg: str, flags: int, logical: str) -> int:
    try: return os.open(seg, flags, dir_fd=dfd)
    except FileNotFoundError:
        try:
            with suppress(FileExistsError): os.mkdir(seg, 0o755, dir_fd=dfd)
            return os.open(seg, flags, dir_fd=dfd)
        except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", logical, f"cannot open pinned dir: {exc}") from exc
    except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", logical, f"cannot open pinned dir: {exc}") from exc
@contextmanager
def _pin_dir(root: Path, segments: Sequence[str]) -> Iterator[tuple[Path, review_channel._DirectoryLease, list[tuple[Path, tuple[int, int]]]]]:
    with ExitStack() as stack:
        if os.name != "nt":
            flags, cur = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), root
            try: dfd = os.open(root, flags); stack.callback(os.close, dfd); rst = os.fstat(dfd)
            except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/root", f"cannot open pinned root: {exc}") from exc
            if not stat.S_ISDIR(rst.st_mode): raise _err("E_FIELD_OUT_OF_RANGE", "/root", "root not a directory")
            chain = [(root, (rst.st_dev, rst.st_ino))]
            for seg in segments:
                cur, logical = cur / seg, f"/{(cur / seg).relative_to(root).as_posix()}"; cfd = _open_seg_posix(dfd, seg, flags, logical); stack.callback(os.close, cfd); fst, pst = os.fstat(cfd), os.stat(seg, dir_fd=dfd, follow_symlinks=False)
                if not stat.S_ISDIR(fst.st_mode) or (fst.st_dev, fst.st_ino) != (pst.st_dev, pst.st_ino): raise _err("E_FIELD_OUT_OF_RANGE", logical, "publish directory identity mismatch")
                chain.append((cur, (fst.st_dev, fst.st_ino))); dfd = cfd
            yield cur, review_channel._DirectoryLease(fd=dfd, identity=chain[-1][1]), chain; return
        cur, leaf, chain = root, None, []
        for idx, seg in enumerate((None, *segments)):
            if seg is not None: cur = cur / seg; (cur.mkdir(exist_ok=True) if not os.path.lexists(cur) else None)
            logical = f"/{cur.relative_to(root).as_posix()}" if idx else "/root"; ident, prob = (None, "symlink or reparse link") if review_channel._is_reparse_link(cur) else review_channel._bind_directory(cur); lease, lprob = (None, prob) if ident is None else review_channel._lease_directory(cur)
            if ident is None or lease is None: raise _err("E_FIELD_OUT_OF_RANGE", logical, prob if ident is None else lprob)
            stack.callback(lease.close); h_id = _win_handle_identity(lease.handle)
            if h_id is None or h_id != (ident[0] & 0xFFFFFFFF, ident[1]) or (lease.identity is not None and lease.identity != ident) or review_channel._dir_changed(cur, ident): raise _err("E_FIELD_OUT_OF_RANGE", logical, "publish directory handle identity mismatch")
            lease.identity = ident; chain.append((cur, ident)); leaf = lease
        if leaf is None or cur.resolve(strict=True) != root.joinpath(*segments): raise _err("E_FIELD_OUT_OF_RANGE", "/dispatch", "pinned dir escaped root")
        yield cur, leaf, chain
def _write_pinned_file(target_dir: Path, lease: review_channel._DirectoryLease, chain: Sequence[tuple[Path, tuple[int, int]]], logical_prefix: str, filename: str, data: bytes, *, exclusive: bool = False) -> bool:
    if not filename or any(ch in filename for ch in "/\\:") or filename in (".", ".."): raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"invalid filename: {filename!r}")
    target, logical, tmp_name, created = target_dir / filename, f"{logical_prefix}/{filename}", f".{filename}.{os.getpid()}.{secrets.token_hex(4)}.tmp", False
    if not exclusive and os.path.lexists(target) and (review_channel._is_reparse_link(target) or not stat.S_ISREG((tst := target.lstat()).st_mode) or tst.st_nlink > 1): raise _err("E_FIELD_OUT_OF_RANGE", logical, "publish target must be regular single-link file")
    try:
        _verify_chain(chain, logical, "publish dir changed before write")
        fd = lease.open_target(target_dir, tmp_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0), 0o600); created = True
        with os.fdopen(fd, "wb") as fh: fh.write(data); fh.flush(); os.fsync(fh.fileno())
        _verify_chain(chain, logical, "publish boundary changed before commit")
        if review_channel._is_reparse_link(target): raise _err("E_FIELD_OUT_OF_RANGE", logical, "publish target became link")
        if exclusive:
            try: os.link(tmp_name, filename, src_dir_fd=lease.fd, dst_dir_fd=lease.fd) if lease.fd is not None else os.link(target_dir / tmp_name, target)
            except FileExistsError: return False
        else: os.replace(tmp_name, filename, src_dir_fd=lease.fd, dst_dir_fd=lease.fd) if lease.fd is not None else os.replace(target_dir / tmp_name, target); created = False
        _verify_chain(chain, logical, "publish dir changed after commit"); return True
    finally:
        if created:
            with suppress(OSError): os.unlink(tmp_name, dir_fd=lease.fd) if lease.fd is not None else (target_dir / tmp_name).unlink(missing_ok=True)
def _read_pinned_file(target_dir: Path, lease: review_channel._DirectoryLease, chain: Sequence[tuple[Path, tuple[int, int]]], logical_prefix: str, filename: str, *, limit: int, single_link: bool = True) -> bytes:
    logical = f"{logical_prefix}/{filename}"; _verify_chain(chain, logical, "publish dir changed before readback", code=code_bundle.STALE)
    try: fd = lease.open_target(target_dir, filename, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc: raise _err(code_bundle.STALE, logical, f"pinned readback failed: {exc}") from exc
    with os.fdopen(fd, "rb") as fh:
        if not stat.S_ISREG((fst := os.fstat(fh.fileno())).st_mode) or (single_link and fst.st_nlink > 1) or fst.st_size > limit or len(data := fh.read(limit + 1)) > limit: raise _err(code_bundle.STALE, logical, "pinned readback invalid or over limit")
    _verify_chain(chain, logical, "publish dir changed during readback", code=code_bundle.STALE); return data
def _host_state_dir(root: Path) -> Path:
    (base := _HOST_STATE_BASE or Path(os.environ.get("CODIST_BUNDLE_STATE_DIR") or (Path(tempfile.gettempdir()) / "codist-host-bundle-state"))).mkdir(parents=True, exist_ok=True); (st_dir := base.resolve(strict=True) / sha256_hex(str(root).encode("utf-8"))[:24]).mkdir(exist_ok=True)
    if st_dir.is_relative_to(root): raise _err("E_FIELD_OUT_OF_RANGE", "/root", "host state dir must reside outside workspace")
    return st_dir
def _host_key(state_dir: Path) -> bytes:
    with _pin_dir(state_dir, ()) as (sd, lease, chain):
        if not os.path.lexists(sd / "host.key"): _write_pinned_file(sd, lease, chain, "/host-state", "host.key", secrets.token_bytes(32), exclusive=True)
        if len(key := _read_pinned_file(sd, lease, chain, "/host-state", "host.key", limit=64, single_link=False)) != 32: raise _err(code_bundle.STALE, "/request", "invalid host trust key")
        return key
def _snap_key(diff_bytes: bytes, bindings: Mapping[str, tuple[str, int]]) -> str: return sha256_hex(json.dumps({"diff": sha256_hex(diff_bytes), "files": [[p, h, n] for p, (h, n) in sorted(bindings.items())]}, separators=(",", ":")).encode("utf-8"))
def _state_name(prefix: str, *parts: str) -> str: return f"{prefix}-{sha256_hex('\0'.join(parts).encode('utf-8'))[:32]}.json"
def _sign_body(key: bytes, body: Mapping[str, Any]) -> str: return hmac.new(key, json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"), hashlib.sha256).hexdigest()
def _load_admission(root: Path, task: str, dispatch_id: str, run_id: str, req_sha: str) -> dict[str, Any] | None:
    if not os.path.lexists((st_dir := _host_state_dir(root)) / (name := _state_name("adm", task, dispatch_id, run_id, req_sha))): return None
    with _pin_dir(st_dir, ()) as (sd, lease, chain): raw = _read_pinned_file(sd, lease, chain, "/host-state", name, limit=MAX_REQUEST_BYTES, single_link=False)
    try: doc = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError) as exc: raise _err(code_bundle.STALE, "/request", f"corrupt admission record: {exc}") from exc
    if not isinstance(doc, dict) or not isinstance(mac := doc.get("mac"), str) or not hmac.compare_digest(mac, _sign_body(_host_key(st_dir), body := {k: v for k, v in doc.items() if k != "mac"})) or body.get("schema") != _ADMISSION_SCHEMA or (body.get("task"), body.get("dispatch_id"), body.get("run_id"), body.get("request_sha256")) != (task, dispatch_id, run_id, req_sha) or not isinstance(body.get("snap_key"), str) or not isinstance(body.get("at"), str) or not isinstance(body.get("code_facts"), dict): raise _err(code_bundle.STALE, "/request", "admission record authentication failed")
    return body
def _claim_admission(root: Path, task: str, dispatch_id: str, run_id: str, req_sha: str, snap_key: str, at_iso: str, facts: Mapping[str, Any]) -> dict[str, Any]:
    st_dir, name = _host_state_dir(root), _state_name("adm", task, dispatch_id, run_id, req_sha); body = {"schema": _ADMISSION_SCHEMA, "task": task, "dispatch_id": dispatch_id, "run_id": run_id, "request_sha256": req_sha, "snap_key": snap_key, "at": at_iso, "code_facts": dict(facts)}; data = (json.dumps({**body, "mac": _sign_body(_host_key(st_dir), body)}, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    with _pin_dir(st_dir, ()) as (sd, lease, chain):
        if _write_pinned_file(sd, lease, chain, "/host-state", name, data, exclusive=True): return body
    if (winner := _load_admission(root, task, dispatch_id, run_id, req_sha)) is None or winner["snap_key"] != snap_key: raise _err(code_bundle.STALE, "/input/materials", "competing admission mismatch")
    return winner
def _is_managed_dispatch(root: Path, task: str, dispatch_id: str, run_id: str, *, events: Sequence[Mapping[str, Any]] | None = None) -> bool:
    if os.path.lexists(_host_state_dir(root) / _state_name("m", task, dispatch_id, run_id)): return True
    if events is None:
        if not (root / "ledger").exists(): return False
        try: events = ledger_store.Ledger(root).verified_events()
        except Exception: return True
    return any(ev.get("type") == "dispatch.requested" and isinstance(o := ev.get("object"), Mapping) and (o.get("kind"), o.get("id")) == ("dispatch", dispatch_id) and isinstance(p := ev.get("payload"), Mapping) and (p.get("dispatch_id"), p.get("target"), p.get("worker_type")) == (dispatch_id, task, "code") and isinstance(r := p.get("runner"), Mapping) and r.get("run_id") == run_id for ev in events)
def _claim_host_marker(root: Path, prefix: str, *parts: str) -> bool:
    with _pin_dir(_host_state_dir(root), ()) as (sd, lease, chain): return _write_pinned_file(sd, lease, chain, "/host-state", _state_name(prefix, *parts), (json.dumps(list(parts), ensure_ascii=False) + "\n").encode("utf-8"), exclusive=True)
def _disk_round_handled(root: Path, task: str, dispatch_id: str, run_id: str, round_num: int) -> bool: return os.path.lexists(_host_state_dir(root) / _state_name("rd", task, dispatch_id, run_id, str(round_num))) or bool(os.path.lexists(p := root / "dispatch" / task / f"review-result-{round_num}.json") and isinstance(d := review_channel.read_bridge_receipt(p)[0], Mapping) and (d.get("bound_dispatch_id"), d.get("bound_run_id"), d.get("round")) == (dispatch_id, run_id, round_num) and d.get("status") in _HANDLED_STATUSES)
def admit_review_request(root: str | Path, request_path: str | Path, *, task: str, dispatch_id: str, run_id: str, max_rounds: int, at: str | datetime, handled_rounds: Collection[int] = ()) -> AdmittedRequest:
    resolved, (at_iso, _) = _validate_root(root), _norm_at(at); _task_parts(task)
    if type(max_rounds) is not int or max_rounds < 1 or not isinstance(dispatch_id, str) or not dispatch_id.strip() or not isinstance(run_id, str) or not run_id.strip(): raise _err("E_FIELD_OUT_OF_RANGE", "/identity", "valid dispatch_id, run_id, and positive max_rounds required")
    req_path = Path(request_path) if Path(request_path).is_absolute() else resolved / request_path
    if (match := _REQ_NAME_RE.fullmatch(req_path.name)) is None or req_path.parent != resolved / "dispatch" / task: raise _err("E_FIELD_OUT_OF_RANGE", "/request", f"invalid request path: {req_path.name!r}")
    if (raw := _read_regular_file(resolved, f"dispatch/{task}/{req_path.name}", limit=MAX_REQUEST_BYTES, single_link=True)) is None: raise _err("E_FIELD_MISSING", "/request", f"missing self-review request: {req_path.name}")
    if raw.startswith(b"\xef\xbb\xbf"): raise _err("E_FIELD_OUT_OF_RANGE", "/request", "request must not contain UTF-8 BOM")
    try: payload = json.loads(raw.decode("utf-8")); json.dumps(payload, ensure_ascii=False).encode("utf-8")
    except (UnicodeError, ValueError, RecursionError) as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/request", f"invalid JSON: {exc}") from exc
    if not isinstance(payload, dict): raise _err("E_FIELD_OUT_OF_RANGE", "/request", "request must be a JSON object")
    if (miss := next((f for f in ("task", "dispatch_id", "run_id", "round") if f not in payload), None)) is not None: raise _err("E_FIELD_MISSING", f"/{miss}", f"missing required field {miss}")
    if (payload["task"], payload["dispatch_id"], payload["run_id"]) != (task, dispatch_id, run_id): raise _err("E_FIELD_OUT_OF_RANGE", "/identity", "request identity mismatch")
    if type(req_round := payload["round"]) is not int or req_round < 1 or req_round != int(match.group(1)) or req_round > max_rounds or req_round in handled_rounds or _disk_round_handled(resolved, task, dispatch_id, run_id, req_round): raise _err("E_FIELD_OUT_OF_RANGE", "/round", f"invalid or duplicate round {req_round!r} (max={max_rounds})")
    if not isinstance(req_type := payload.get("type", "code"), str) or req_type != "code": raise _err("E_FIELD_OUT_OF_RANGE", "/type", f"unsupported type: {req_type!r}")
    return AdmittedRequest(req_path, task, dispatch_id, run_id, req_round, req_type, sha256_hex(raw), at_iso)
def _collect_default_facts(root: Path, *, gates: Sequence[Mapping[str, Any]] = (), at_dt: datetime) -> dict[str, Any]:
    facts: dict[str, Any] = {}
    if os.path.lexists(arch_file := root / "arch" / "ARCH-0001.md"):
        findings: list[dict[str, Any]] = [{"severity": "block"}] if (supervisor_loop._is_link(arch_file.lstat()) or not arch_file.is_file()) else arch_clock.check_seal(root)
        if not findings:
            try:
                text = arch_file.read_bytes().decode("utf-8")
                with arch_headroom.check_line_limit(ratchet_inputs.effective_line_limit(root)):
                    block, findings = arch_register.load_text(text, root, require_confirmation=False, path=None)
                    if block is not None and not drawing_codes.is_blocking(findings): findings.extend(arch_register.check_block(block, root, text=text, events=ledger_store.Ledger(root).verified_events(), allow_planned_on_disk=True, today=at_dt.date()))
            except (OSError, UnicodeError, RuntimeError, ValueError): findings = [{"severity": "block"}]
        facts["arch_check"] = {"exit": 2 if drawing_codes.is_blocking(findings) else 0}
    if green := [g for g in gates if g.get("expect_exit", 0) == 0]: facts["tests"] = {"exit": next((c for c in (process_tree.run_registered_gate(root, g, 120)[0] for g in green) if c != 0), 0)}
    return facts
def publish_bundle(root: str | Path, *, task: str, baseline: RoundBaseline, declared: Iterable[str], at: str | datetime, code_facts: Mapping[str, Any] | None = None, _snap_data: tuple[tuple[str, ...], bytes, dict[str, tuple[str, int]], dict[str, bytes], dict[str, FileEntry], str] | None = None) -> PublishedBundle:
    resolved, (at_iso, _), (drawing_id, task_id) = _validate_root(root), _norm_at(at), _task_parts(task); changed, diff_bytes, material_bindings, after_raw, current, ws_fp = _snap_data if _snap_data is not None else _extract_snapshot(resolved, baseline, task=task); diff_rel, manifest_rel = f"dispatch/{task}/{DIFF_FILENAME}", code_bundle.task_path(task)
    expected_materials, facts = {**material_bindings, diff_rel: (sha256_hex(diff_bytes), len(diff_bytes))}, ({k: v for k, v in (code_facts or {}).items() if k != "undeclared"} | {"diff_path": diff_rel})
    with _materialize_snapshot(resolved, task, after_raw, diff_bytes, current, full=False) as snap_root: built = code_bundle.build_bundle(snap_root, drawing_id, task_id, changed, declared, facts, at_iso)
    if built.diff_hash != expected_materials[diff_rel][0] or {i.path: (i.sha256, i.bytes_len) for i in built.files} != expected_materials or _ws_fp(_scan_worktree(resolved, task, git_mode=(baseline.mode == "git"), baseline_files=baseline.files)) != ws_fp: raise _err(code_bundle.STALE, "/input/materials", "workspace paths or bytes drifted before manifest commit")
    bundle_bytes = built.to_bytes()
    with _pin_dir(resolved, ("dispatch", drawing_id, task_id)) as (task_dir, lease, chain):
        _write_pinned_file(task_dir, lease, chain, f"/dispatch/{task}", DIFF_FILENAME, diff_bytes); _write_pinned_file(task_dir, lease, chain, f"/dispatch/{task}", BUNDLE_FILENAME, bundle_bytes)
        if _read_pinned_file(task_dir, lease, chain, f"/dispatch/{task}", BUNDLE_FILENAME, limit=MAX_FILE_BYTES) != bundle_bytes: raise _err(code_bundle.STALE, "/input/artifact", "manifest bytes drifted on pinned readback")
        verified, binding = code_bundle.verify_bundle(resolved, manifest_rel); _verify_chain(chain, "/dispatch", "task dir changed during readback", code=code_bundle.STALE)
    if (binding.sha256, binding.bytes_len, verified.diff_hash) != (sha256_hex(bundle_bytes), len(bundle_bytes), expected_materials[diff_rel][0]) or {i.path: (i.sha256, i.bytes_len) for i in verified.files} != expected_materials or _ws_fp(_scan_worktree(resolved, task, git_mode=(baseline.mode == "git"), baseline_files=baseline.files)) != ws_fp: raise _err(code_bundle.STALE, "/input/materials", "workspace drifted between publish and readback")
    return PublishedBundle(verified, binding, diff_rel, diff_bytes, bundle_bytes)
class BundleProducer:
    def __init__(self, root: str | Path, *, task: str, dispatch_id: str, run_id: str, baseline: RoundBaseline, declared: Iterable[str], max_rounds: int = 3, gates: Sequence[Mapping[str, Any]] = (), facts_provider: Callable[[Path, str], Mapping[str, Any]] | None = None) -> None:
        self.root, self.task, self.dispatch_id, self.run_id, self.baseline = _validate_root(root), (_task_parts(task) and task), dispatch_id, run_id, baseline
        self.declared, self.max_rounds, self.gates, self.facts_provider, self.handled_rounds = tuple(sorted(set(declared))), max_rounds, tuple(gates), facts_provider, set()
    def produce(self, *, at: str | datetime, code_facts: Mapping[str, Any] | None = None, request_sha256: str | None = None) -> PublishedBundle:
        snap_data = _extract_snapshot(self.root, self.baseline, task=self.task); snap = _snap_key(snap_data[1], snap_data[2])
        if request_sha256 and (rec := _load_admission(self.root, self.task, self.dispatch_id, self.run_id, request_sha256)) is not None:
            if rec["snap_key"] != snap: raise _err(code_bundle.STALE, "/input/materials", "materials changed since request admission")
            return publish_bundle(self.root, task=self.task, baseline=self.baseline, declared=self.declared, at=rec["at"], code_facts=rec["code_facts"], _snap_data=snap_data)
        at_iso, at_dt = _norm_at(at); provider = self.facts_provider or _DEFAULT_FACTS_PROVIDER
        if code_facts is not None: facts = dict(code_facts)
        else:
            with _materialize_snapshot(self.root, self.task, snap_data[3], snap_data[1], snap_data[4], full=True) as snap_root: facts = dict(provider(snap_root, self.task)) if provider is not None else _collect_default_facts(snap_root, gates=self.gates, at_dt=at_dt)
            if _ws_fp(_scan_worktree(self.root, self.task, git_mode=(self.baseline.mode == "git"), baseline_files=self.baseline.files)) != snap_data[5]: raise _err(code_bundle.STALE, "/input/materials", "materials changed during host gate execution")
        if request_sha256: winner = _claim_admission(self.root, self.task, self.dispatch_id, self.run_id, request_sha256, snap, at_iso, facts); at_iso, facts = winner["at"], winner["code_facts"]
        return publish_bundle(self.root, task=self.task, baseline=self.baseline, declared=self.declared, at=at_iso, code_facts=facts, _snap_data=snap_data)
    def handle_request(self, request_path: str | Path, *, at: str | datetime, invoke_review: Callable[[PublishedBundle, AdmittedRequest], Any] | None = None, code_facts: Mapping[str, Any] | None = None) -> tuple[PublishedBundle, Any]:
        admitted = admit_review_request(self.root, request_path, task=self.task, dispatch_id=self.dispatch_id, run_id=self.run_id, max_rounds=self.max_rounds, at=at, handled_rounds=self.handled_rounds)
        published = self.produce(at=admitted.at, code_facts=code_facts, request_sha256=admitted.request_sha256)
        if not _claim_host_marker(self.root, "rd", self.task, self.dispatch_id, self.run_id, str(admitted.round_num)): raise _err("E_FIELD_OUT_OF_RANGE", "/round", f"duplicate delivery for round {admitted.round_num}")
        self.handled_rounds.add(admitted.round_num); return published, (invoke_review(published, admitted) if invoke_review is not None else None)
def _verify_consumer_report(root: Path, report_rel: str, published: PublishedBundle, pub_sha: str) -> None:
    rep_sha, doc = review_channel._read_report_binding(root, report_rel)
    if rep_sha is None or doc is None or (pub_sha and rep_sha != pub_sha) or not isinstance(inp := doc.get("input"), Mapping): raise _err(code_bundle.STALE, "/input/artifact", f"review report missing or unreadable: {report_rel}")
    if not isinstance(art := inp.get("artifact"), Mapping) or art.get("kind") != "code" or not all(isinstance(art.get(k), str) for k in ("id", "path", "sha256")) or type(art.get("bytes_len")) is not int: raise _err(code_bundle.STALE, "/input/artifact", f"malformed report input.artifact: {report_rel}")
    if not isinstance(mats := inp.get("materials"), Mapping) or not all(isinstance(k, str) and isinstance(v, str) for k, v in mats.items()): raise _err(code_bundle.STALE, "/input/materials", f"malformed report input.materials: {report_rel}")
    code_bundle.verify_bundle(root, published.binding.path, expected=(published.binding.path, published.binding.sha256, published.binding.bytes_len), report_input=inp)
def _fail_tuple(code: str, path: str, msg: str) -> tuple[int, str, str, bool, bool, str, str, bool]: return 2, json.dumps([{"code": code, "path": path, "message": msg}], ensure_ascii=False), f"{code}: {path}: {msg}", False, False, "", "", True
def _install_host_review_hook() -> None:
    global _HOOK_INSTALLED
    with _ACTIVE_LOCK:
        if _HOOK_INSTALLED: return
        orig_proc, orig_val, orig_run = review_channel.HostReview._process_request, review_channel.HostReview._validate_request, review_channel.HostReview._run_review
        def _wrapped_proc(self: Any, path: Path, *, from_poll: bool) -> Any:
            _TLS_ADMITTED.reqs = {}
            try: return orig_proc(self, path, from_poll=from_poll)
            finally: _TLS_ADMITTED.reqs = {}
        def _wrapped_val(self: Any, raw: bytes | None, read_err: str, suffix: str) -> Any:
            res = orig_val(self, raw, read_err, suffix)
            if not res[6] and res[0] is not None and raw is not None and isinstance(reqs := getattr(_TLS_ADMITTED, "reqs", None), dict): reqs[(id(self), res[0])] = AdmittedRequest(self.task_dir / f"review-request-{res[0]}.json", self.task, self.dispatch_id, self.run_id, res[0], res[1], sha256_hex(raw), "")
            return res
        def _wrapped_run(self: Any, review_args: list[str], started: datetime, report_rel: str, *, prior_sha: str = "") -> Any:
            root_r, key = self.root.resolve(), (self.root.resolve(), self.task, self.dispatch_id, self.run_id)
            with _ACTIVE_LOCK: producer = _ACTIVE_PRODUCERS.get(key)
            if producer is None: return _fail_tuple("E_FIELD_OUT_OF_RANGE", "/dispatch", "managed dispatch missing active bundle producer") if _is_managed_dispatch(root_r, self.task, self.dispatch_id, self.run_id) else orig_run(self, review_args, started, report_rel, prior_sha=prior_sha)
            rd = next((int(review_args[i + 1]) for i, tok in enumerate(review_args) if tok == "--self-review-round" and i + 1 < len(review_args) and review_args[i + 1].isdigit()), 1)
            admitted = reqs.pop((id(self), rd), None) if isinstance(reqs := getattr(_TLS_ADMITTED, "reqs", None), dict) else None
            if admitted is None or (admitted.task, admitted.dispatch_id, admitted.run_id) != (self.task, self.dispatch_id, self.run_id) or not admitted.request_sha256: return _fail_tuple("E_FIELD_MISSING", "/request", "missing admitted self-review request")
            try:
                published = producer.produce(at=started, request_sha256=admitted.request_sha256); res = orig_run(self, review_args, started, report_rel, prior_sha=prior_sha)
                if res[0] == 0: _verify_consumer_report(self.root, report_rel, published, res[6])
                return res
            except code_bundle.BundleError as exc: return _fail_tuple(exc.code, exc.path, exc.detail)
        review_channel.HostReview._process_request, review_channel.HostReview._validate_request, review_channel.HostReview._run_review, _HOOK_INSTALLED = _wrapped_proc, _wrapped_val, _wrapped_run, True  # type: ignore[method-assign]
def wrap_execute(root: str | Path, run: Any, execute: Callable[..., Any], *, store: Any = None, facts_provider: Callable[[Path, str], Mapping[str, Any]] | None = None) -> Callable[..., Any]:
    route = getattr(run, "route", None) or {}; target, dispatch_id, run_id = route.get("target"), getattr(run, "dispatch_id", None), getattr(run, "run_id", None)
    if route.get("worker_type") != "code" or not target or not dispatch_id or not run_id: return execute
    _task_parts(target); resolved, events = _validate_root(root), (store.verified_events() if store is not None else ()); declared = resolve_declared_paths(resolved, target, events=events); _install_host_review_hook(); key = (resolved, target, dispatch_id, run_id)
    with _ACTIVE_LOCK:
        if key in _ACTIVE_PRODUCERS or _is_managed_dispatch(resolved, target, dispatch_id, run_id, events=events) or not _claim_host_marker(resolved, "m", target, dispatch_id, run_id): raise _err("E_FIELD_OUT_OF_RANGE", "/dispatch", f"duplicate bundle producer for {dispatch_id}")
    producer = BundleProducer(resolved, task=target, dispatch_id=dispatch_id, run_id=run_id, baseline=capture_baseline(resolved, task=target), declared=declared, gates=getattr(run, "gates", ()), facts_provider=facts_provider)
    def _wrapped(exec_run: Any, now_fn: Any, *, started: Any = None, control: Any = None) -> Any:
        with _ACTIVE_LOCK:
            if key in _ACTIVE_PRODUCERS: raise _err("E_FIELD_OUT_OF_RANGE", "/dispatch", f"duplicate active bundle producer for {dispatch_id}")
            _ACTIVE_PRODUCERS[key] = producer
        try: return execute(exec_run, now_fn, started=started, control=control)
        finally:
            with _ACTIVE_LOCK: _ACTIVE_PRODUCERS.pop(key, None) if _ACTIVE_PRODUCERS.get(key) is producer else None
    return _wrapped
