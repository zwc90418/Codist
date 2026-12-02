"""Host-exclusive admission authority, three-state managed dispatch classifier, material keys, and shared round claims."""
from __future__ import annotations
import ctypes, enum, hashlib, hmac, json, os, secrets, stat, struct, subprocess, tempfile, threading
from collections.abc import Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager, suppress
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable, NamedTuple
from . import code_bundle, ledger_store, review_channel, supervisor_judge, supervisor_loop, supervisor_queue
from .canonical import canonical_bytes, sha256_hex
ADMISSION_SCHEMA, MANAGED_SCHEMA, BASELINE_SCHEMA, ADMIT_TOKEN_SCHEMA = "codist/bundle-admission@1", "codist/bundle-managed@1", "codist/bundle-baseline@1", "codist/bundle-admit-token@1"
ROUND_BIND_SCHEMA, ROUND_CLAIM_SCHEMA, ROUND_COMPLETE_SCHEMA, PUBLISH_SCHEMA = "codist/bundle-round-bind@1", "codist/bundle-round-claim@1", "codist/bundle-round-complete@1", "codist/bundle-publish@1"
MAX_STATE_BYTES, MAX_BASELINE_BYTES, MATERIAL_KEY_VERSION, _MAX_LOCKED_FILES = 65536, 16 * 1024 * 1024, 2, 64
HOST_ENV_SCRUB, _HANDLED_RECEIPT_STATUSES = frozenset({"CODIST_BUNDLE_STATE_DIR", "CODIST_HOST_KEY", "CODIST_HOST_STATE_DIR"}), frozenset({"completed", "timed_out", "failed", "aborted"})
_GATE_LEDGER_PREFIXES = ("arch.", "drawing.", "prd.", "milestone.", "ratchet.", "debt.", "grant.")
_GATE_CONFIG_FILES = (".codist/agents.json", "arch/ARCH-0001.md", "arch/ratchet.json", "arch/clock-allowlist.json", "prd/REGISTRY.json")
_HOST_STATE_BASE: Path | None = None; _STATE_LOCK = threading.Lock(); _KEY_LOCKS: dict[Path, list[Any]] = {}; _KNOWN_KEY_FPS: dict[Path, str] = {}; _ADMITTED_KEYS: dict[Path, set[tuple[str, str, str, str]]] = {}
class ManagedState(str, enum.Enum): UNMANAGED = "unmanaged"; MANAGED = "managed"; CONFLICT = "conflict"
class RoundClaimResult(NamedTuple): claimed: bool; record: dict[str, Any]; completion: dict[str, Any] | None = None
def _err(code: str, path: str, detail: str) -> code_bundle.BundleError: return code_bundle.BundleError(code, path, detail)
def state_name(prefix: str, *parts: str) -> str: return f"{prefix}-{sha256_hex('\0'.join(parts).encode('utf-8'))[:32]}.json"
def repo_identity(root: Path) -> str: return sha256_hex(str(root.resolve()).encode("utf-8"))[:24]
def verified_ledger_events(root: Path) -> list[dict[str, Any]]:
    ld = ledger_store.Ledger(root); ld._require_current(); scanned = ld._scan(); ld._verify_scanned(scanned)
    if os.path.lexists(ld.head_path) and (not (head := ld._read_head()) or head != ld._head_from_scan(scanned)): raise ValueError("E_HEAD_MISMATCH: HEAD does not match verified ledger tail")
    return [ev for _, recs in scanned for ev in recs]
def win_handle_identity(handle: int | None) -> tuple[int, int] | None:
    if handle is None or not review_channel._win_k32().GetFileInformationByHandle(handle, buf := ctypes.create_string_buffer(52)): return None
    attrs, vol, hi, lo = struct.unpack_from("<I", buf, 0)[0], struct.unpack_from("<I", buf, 28)[0], *struct.unpack_from("<II", buf, 44)
    return None if (attrs & 0x400) or not (attrs & 0x10) else (vol, (hi << 32) | lo)
def verify_chain(chain: Sequence[tuple[Path, tuple[int, int]]], logical: str, detail: str, *, code: str = "E_FIELD_OUT_OF_RANGE") -> None:
    if any(review_channel._is_reparse_link(p) or review_channel._dir_changed(p, ident) for p, ident in chain): raise _err(code, logical, detail)
def _open_seg_posix(dfd: int, seg: str, flags: int, logical: str) -> int:
    try: return os.open(seg, flags, dir_fd=dfd)
    except FileNotFoundError:
        try:
            with suppress(FileExistsError): os.mkdir(seg, 0o700, dir_fd=dfd)
            return os.open(seg, flags, dir_fd=dfd)
        except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", logical, f"cannot open pinned dir: {exc}") from exc
    except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", logical, f"cannot open pinned dir: {exc}") from exc
@contextmanager
def pin_dir(root: Path, segments: Sequence[str], *, win_hid_fn: Callable[[int | None], tuple[int, int] | None] | None = None) -> Iterator[tuple[Path, review_channel._DirectoryLease, list[tuple[Path, tuple[int, int]]]]]:
    hid_fn = win_handle_identity if win_hid_fn is None else win_hid_fn
    with ExitStack() as stack:
        if os.name != "nt":
            flags, cur = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), root
            try: dfd = os.open(root, flags); stack.callback(os.close, dfd); rst = os.fstat(dfd)
            except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/root", f"cannot open pinned root: {exc}") from exc
            if not stat.S_ISDIR(rst.st_mode): raise _err("E_FIELD_OUT_OF_RANGE", "/root", "root not a directory")
            chain = [(root, (rst.st_dev, rst.st_ino))]
            for seg in segments:
                cur, logical = cur / seg, f"/{(cur / seg).relative_to(root).as_posix()}"; cfd = _open_seg_posix(dfd, seg, flags, logical); stack.callback(os.close, cfd)
                fst, pst = os.fstat(cfd), os.stat(seg, dir_fd=dfd, follow_symlinks=False)
                if not stat.S_ISDIR(fst.st_mode) or (fst.st_dev, fst.st_ino) != (pst.st_dev, pst.st_ino): raise _err("E_FIELD_OUT_OF_RANGE", logical, "publish directory identity mismatch")
                chain.append((cur, (fst.st_dev, fst.st_ino))); dfd = cfd
            yield cur, review_channel._DirectoryLease(fd=dfd, identity=chain[-1][1]), chain; return
        cur, leaf, chain = root, None, []
        for idx, seg in enumerate((None, *segments)):
            if seg is not None: cur = cur / seg; (cur.mkdir(exist_ok=True) if not os.path.lexists(cur) else None)
            logical = f"/{cur.relative_to(root).as_posix()}" if idx else "/root"
            ident, prob = (None, "symlink or reparse link") if review_channel._is_reparse_link(cur) else review_channel._bind_directory(cur)
            lease, lprob = (None, prob) if ident is None else review_channel._lease_directory(cur)
            if ident is None or lease is None: raise _err("E_FIELD_OUT_OF_RANGE", logical, prob if ident is None else lprob)
            stack.callback(lease.close); h_id = hid_fn(lease.handle)
            if h_id is None or h_id != (ident[0] & 0xFFFFFFFF, ident[1]) or (lease.identity is not None and lease.identity != ident) or review_channel._dir_changed(cur, ident): raise _err("E_FIELD_OUT_OF_RANGE", logical, "publish directory handle identity mismatch")
            lease.identity = ident; chain.append((cur, ident)); leaf = lease
        if leaf is None or cur.resolve(strict=True) != root.joinpath(*segments): raise _err("E_FIELD_OUT_OF_RANGE", "/dispatch", "pinned dir escaped root")
        yield cur, leaf, chain
def write_pinned_file(target_dir: Path, lease: review_channel._DirectoryLease, chain: Sequence[tuple[Path, tuple[int, int]]], logical_prefix: str, filename: str, data: bytes, *, exclusive: bool = False) -> bool:
    if not filename or any(ch in filename for ch in "/\\:") or filename in (".", ".."): raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"invalid filename: {filename!r}")
    target, logical, tmp_name, created = target_dir / filename, f"{logical_prefix}/{filename}", f".{filename}.{os.getpid()}.{secrets.token_hex(4)}.tmp", False
    if not exclusive and os.path.lexists(target) and (review_channel._is_reparse_link(target) or not stat.S_ISREG((tst := target.lstat()).st_mode) or tst.st_nlink > 1): raise _err("E_FIELD_OUT_OF_RANGE", logical, "publish target must be regular single-link file")
    try:
        verify_chain(chain, logical, "publish dir changed before write")
        fd = lease.open_target(target_dir, tmp_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0), 0o600); created = True
        with os.fdopen(fd, "wb") as fh: fh.write(data); fh.flush(); os.fsync(fh.fileno())
        verify_chain(chain, logical, "publish boundary changed before commit")
        if review_channel._is_reparse_link(target): raise _err("E_FIELD_OUT_OF_RANGE", logical, "publish target became link")
        if exclusive:
            try: os.link(tmp_name, filename, src_dir_fd=lease.fd, dst_dir_fd=lease.fd) if lease.fd is not None else os.link(target_dir / tmp_name, target)
            except FileExistsError: return False
        else: os.replace(tmp_name, filename, src_dir_fd=lease.fd, dst_dir_fd=lease.fd) if lease.fd is not None else os.replace(target_dir / tmp_name, target); created = False
        verify_chain(chain, logical, "publish dir changed after commit"); return True
    finally:
        if created:
            with suppress(OSError): os.unlink(tmp_name, dir_fd=lease.fd) if lease.fd is not None else (target_dir / tmp_name).unlink(missing_ok=True)
def read_pinned_file(target_dir: Path, lease: review_channel._DirectoryLease, chain: Sequence[tuple[Path, tuple[int, int]]], logical_prefix: str, filename: str, *, limit: int, single_link: bool = True) -> bytes:
    logical = f"{logical_prefix}/{filename}"; verify_chain(chain, logical, "publish dir changed before readback", code=code_bundle.STALE)
    try: fd = lease.open_target(target_dir, filename, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc: raise _err(code_bundle.STALE, logical, f"pinned readback failed: {exc}") from exc
    with os.fdopen(fd, "rb") as fh:
        if not stat.S_ISREG((fst := os.fstat(fh.fileno())).st_mode) or (single_link and fst.st_nlink > 1) or fst.st_size > limit or len(data := fh.read(limit + 1)) > limit: raise _err(code_bundle.STALE, logical, "pinned readback invalid or over limit")
    verify_chain(chain, logical, "publish dir changed during readback", code=code_bundle.STALE); return data
def backup_publish_targets(task_dir: Path, lease: review_channel._DirectoryLease, chain: Sequence[tuple[Path, tuple[int, int]]], logical_prefix: str, specs: Sequence[tuple[str, int]]) -> list[tuple[str, bytes | None, int]]:
    out: list[tuple[str, bytes | None, int]] = []
    for fn, lim in specs:
        if not os.path.lexists(p := task_dir / fn): out.append((fn, None, lim)); continue
        if review_channel._is_reparse_link(p) or not stat.S_ISREG((tst := p.lstat()).st_mode) or tst.st_nlink > 1: raise _err("E_FIELD_OUT_OF_RANGE", f"{logical_prefix}/{fn}", "publish target must be regular single-link file")
        out.append((fn, read_pinned_file(task_dir, lease, chain, logical_prefix, fn, limit=lim, single_link=True), lim))
    return out
def restore_publish_targets(task_dir: Path, lease: review_channel._DirectoryLease, chain: Sequence[tuple[Path, tuple[int, int]]], logical_prefix: str, backups: Sequence[tuple[str, bytes | None, int]], exc: BaseException) -> None:
    errs: list[str] = []
    for fn, prev, lim in reversed(backups):
        try:
            if prev is not None:
                write_pinned_file(task_dir, lease, chain, logical_prefix, fn, prev)
                if read_pinned_file(task_dir, lease, chain, logical_prefix, fn, limit=lim, single_link=True) != prev: errs.append(f"{fn}: readback mismatch")
            else:
                (task_dir / fn).unlink(missing_ok=True)
                if os.path.lexists(task_dir / fn): errs.append(f"{fn}: unlink failed")
        except Exception as r_exc: errs.append(f"{fn}: {r_exc}")
    if errs: raise _err(exc.code if isinstance(exc, code_bundle.BundleError) else "E_INTERNAL", exc.path if isinstance(exc, code_bundle.BundleError) else logical_prefix, f"{exc.detail if isinstance(exc, code_bundle.BundleError) else f'publish failed ({exc})'}; rollback_failed({'; '.join(errs)})") from exc
def lock_tree_readonly(tree_root: Path) -> None:
    if os.name != "nt":
        for dp, _ds, fs in os.walk(tree_root, topdown=False, followlinks=False):
            p = Path(dp); [os.chmod(fp, stat.S_IMODE(fp.lstat().st_mode) & ~0o222) for fn in fs for fp in (p / fn,)]; os.chmod(p, 0o555)
        return
    for dp, _ds, fs in os.walk(tree_root, followlinks=False): [os.chmod(Path(dp) / fn, stat.S_IREAD) for fn in fs]
    if (res := subprocess.run(["icacls", str(tree_root), "/deny", "*S-1-1-0:(OI)(CI)(WD,AD,WEA,WA,DC,DE)"], capture_output=True, text=True, check=False)).returncode != 0: raise _err("E_INTERNAL", "/gate-snapshot", f"failed to lock snapshot read-only: {res.stderr.strip()}")
def unlock_tree_writable(tree_root: Path) -> None:
    if not tree_root.exists(): return
    if os.name != "nt":
        for dp, _ds, fs in os.walk(tree_root, topdown=True, followlinks=False):
            p = Path(dp); (os.chmod(p, 0o700) if p.exists() else None)
            for fn in fs:
                with suppress(OSError): os.chmod(p / fn, 0o600)
        return
    with suppress(OSError): subprocess.run(["icacls", str(tree_root), "/remove:d", "*S-1-1-0"], capture_output=True, check=False)
    for dp, _ds, fs in os.walk(tree_root, topdown=True, followlinks=False):
        for q in (Path(dp), *(Path(dp) / fn for fn in fs)):
            with suppress(OSError): os.chmod(q, stat.S_IWRITE | stat.S_IREAD)
def sanitized_child_env(base_env: Mapping[str, str] | None = None, *, temp_dir: Path | None = None) -> dict[str, str]:
    src, scrub = (os.environ if base_env is None else base_env), ({k.upper() for k in HOST_ENV_SCRUB} if os.name == "nt" else HOST_ENV_SCRUB)
    env = {k: v for k, v in src.items() if (k.upper() if os.name == "nt" else k) not in scrub}; env["PYTHONDONTWRITEBYTECODE"] = "1"
    if temp_dir is not None: td = str(temp_dir.resolve()); env.update(TEMP=td, TMP=td, TMPDIR=td, CODIST_GATE_OUT_DIR=td)
    return env
def _mkdir_priv(p: Path, *, parents: bool = False) -> None:
    p.mkdir(parents=parents, exist_ok=True)
    with suppress(OSError): (os.chmod(p, 0o700) if os.name != "nt" else None)
def host_state_dir(root: Path, *, base: Path | None = None, create: bool = True) -> Path:
    resolved_root = root.resolve()
    raw_base = base if base is not None else (_HOST_STATE_BASE if _HOST_STATE_BASE is not None else Path(os.environ.get("CODIST_BUNDLE_STATE_DIR") or (Path(tempfile.gettempdir()) / "codist-host-bundle-state")))
    if create: _mkdir_priv(raw_base, parents=True)
    if not raw_base.exists(): st_dir = raw_base.resolve(strict=False) / repo_identity(resolved_root)
    else:
        if supervisor_loop._is_link(raw_base.lstat()): raise _err("E_FIELD_OUT_OF_RANGE", "/host-state", "host state base must not be a link")
        st_dir = raw_base.resolve(strict=True) / repo_identity(resolved_root)
        if create: _mkdir_priv(st_dir)
        if os.path.lexists(st_dir) and supervisor_loop._is_link(st_dir.lstat()): raise _err("E_FIELD_OUT_OF_RANGE", "/host-state", "host state dir must not be a link")
    if st_dir.is_relative_to(resolved_root): raise _err("E_FIELD_OUT_OF_RANGE", "/root", "host state dir must reside outside workspace")
    return st_dir
def _win_open_handle(path: Path, access: int, share: int, flags: int) -> int | None:
    h = review_channel._win_k32().CreateFileW(str(path), access, share, None, 3, flags, None)
    return None if h == ctypes.c_void_p(-1).value else h
def _win_open_exclusive_handles(st_dir: Path, key_path: Path) -> tuple[int, int]:
    if (hk := _win_open_handle(key_path, 0x80000000, 0, 0x00200000)) is None: raise _err(code_bundle.STALE, "/host-state", f"cannot exclusively lock host.key: winerr={ctypes.get_last_error()}")
    if (hd := _win_open_handle(st_dir, 0x00000001, 0x03, 0x02200000)) is None: err = ctypes.get_last_error(); review_channel._win_k32().CloseHandle(hk); raise _err(code_bundle.STALE, "/host-state", f"cannot lock host state dir: winerr={err}")
    return hk, hd
def _win_pin_readonly_file(hold: list[Any], path: Path, *, required: bool = False) -> None:
    if os.name != "nt" or path in hold[5] or not path.is_file(): return
    if len(hold[5]) >= _MAX_LOCKED_FILES or (hf := _win_open_handle(path, 0x80000000, 0x01, 0x00200000)) is None:
        if required: raise _err(code_bundle.STALE, "/host-state", f"cannot pin host state file {path.name}")
        return
    hold[5][path] = hf
def _release_hold(st_dir: Path) -> None:
    if (hold := _KEY_LOCKS.get(st_dir)) is None: return
    hold[4] -= 1
    if hold[4] <= 0:
        _KEY_LOCKS.pop(st_dir, None)
        if os.name == "nt": k32 = review_channel._win_k32(); [k32.CloseHandle(h) for h in (*hold[5].values(), hold[2], hold[3]) if h is not None]
def _scan_dispatch_events(events: Sequence[Mapping[str, Any]], task: str, dispatch_id: str, run_id: str) -> tuple[bool, bool, bool, bool]:
    req_ok, start_ok, ended, bad = False, False, False, False
    for ev in events:
        if not isinstance(ev, Mapping) or not isinstance(et := ev.get("type"), str) or not et.startswith("dispatch."): continue
        obj, p = ev.get("object"), ev.get("payload")
        obj_did = obj.get("id") if isinstance(obj, Mapping) and obj.get("kind") == "dispatch" else None
        pay_did = p.get("dispatch_id") if isinstance(p, Mapping) else None
        pay_rid = p.get("runner", {}).get("run_id") if isinstance(p, Mapping) and isinstance(p.get("runner"), Mapping) else None
        if dispatch_id not in (obj_did, pay_did) and pay_rid != run_id: continue
        if et == "dispatch.requested":
            if obj_did == dispatch_id and pay_did == dispatch_id and isinstance(p, Mapping) and p.get("kind") == "worker" and p.get("worker_type") == "code" and p.get("target") == task and pay_rid == run_id: req_ok = True
            else: bad = True
        elif et == "dispatch.started":
            if obj_did == dispatch_id and pay_did == dispatch_id and pay_rid == run_id: start_ok = True
            else: bad = True
        elif et in ("dispatch.ended", "dispatch.reconciled"): ended = True
    return req_ok, start_ok, ended, bad
def _read_regular_bytes(root: Path, rel: str, *, limit: int = MAX_BASELINE_BYTES) -> bytes | None:
    cur, parts = root, rel.split("/")
    for idx, part in enumerate(parts):
        if not part or part in (".", "..") or "\\" in part or ":" in part: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"unsafe path: {rel!r}")
        try: st = (cur := cur / part).lstat()
        except FileNotFoundError: return None
        except OSError as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"cannot inspect {rel}: {exc}") from exc
        if supervisor_loop._is_link(st) or (idx == len(parts) - 1 and not stat.S_ISREG(st.st_mode)): raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"invalid config/input file: {rel}")
        if idx < len(parts) - 1 and not stat.S_ISDIR(st.st_mode): return None
    if not cur.resolve(strict=True).is_relative_to(root) or st.st_size > limit: raise _err("E_FIELD_OUT_OF_RANGE", "/artifact", f"out of bounds or over limit: {rel}")
    return cur.read_bytes()
def drawing_pin_info(root: Path, task: str, *, events: Sequence[Mapping[str, Any]] | None = None) -> dict[str, Any] | None:
    if events is None:
        if not (root / "ledger").exists(): return None
        try: events = verified_ledger_events(root)
        except Exception as exc: raise _err(code_bundle.STALE, "/ledger", f"unverifiable ledger for drawing pin: {exc}") from exc
    return None if not events or (pin := supervisor_queue.drawing_facts(list(events)).active) is None else asdict(pin)
def gate_inputs_digest(root: Path, *, gates: Sequence[Mapping[str, Any]], events: Sequence[Mapping[str, Any]] | None = None) -> str:
    cfg_entries = [[rel, None, 0] if (raw := _read_regular_bytes(root, rel)) is None else [rel, sha256_hex(raw), len(raw)] for rel in _GATE_CONFIG_FILES]
    ledger_gate_rows: list[list[Any]] | None = None
    if events is None and (root / "ledger").exists():
        try: events = verified_ledger_events(root)
        except Exception as exc: raise _err(code_bundle.STALE, "/ledger", f"unverifiable ledger for gate inputs: {exc}") from exc
    if events is not None: ledger_gate_rows = [[ev.get("seq"), ev.get("type"), ev.get("hash")] for ev in events if isinstance(ev, Mapping) and isinstance(ev.get("type"), str) and ev["type"].startswith(_GATE_LEDGER_PREFIXES)]
    norm_gates = [dict(sorted((str(k), v) for k, v in g.items())) for g in gates]
    return sha256_hex(canonical_bytes({"v": MATERIAL_KEY_VERSION, "gates": norm_gates, "configs": cfg_entries, "ledger_gate_events": ledger_gate_rows}))
def compute_material_key(*, baseline_mode: str, baseline_digest: str, snapshot_digest: str, changes: Sequence[Sequence[Any]], diff_bytes: bytes, drawing_pin: Mapping[str, Any] | None, declared: Sequence[str], gate_inputs: str) -> str:
    return sha256_hex(canonical_bytes({"v": MATERIAL_KEY_VERSION, "baseline_mode": baseline_mode, "baseline_digest": baseline_digest, "snapshot_digest": snapshot_digest, "changes": [list(r) for r in sorted(changes, key=lambda r: r[0])], "diff_sha256": sha256_hex(diff_bytes), "diff_len": len(diff_bytes), "drawing_pin": dict(drawing_pin) if drawing_pin is not None else None, "declared_sha256": sha256_hex(canonical_bytes(sorted(set(declared)))), "gate_inputs_digest": gate_inputs}))
def _sign_body(key: bytes, body: Mapping[str, Any]) -> str: return hmac.new(key, canonical_bytes(dict(body)), hashlib.sha256).hexdigest()
def sign_admit_token(st: HostBundleState, *, task: str, dispatch_id: str, run_id: str, round_num: int, request_sha256: str, at: str, allow_create: bool = True) -> str:
    return _sign_body(st.host_key(allow_create=allow_create), {"schema": ADMIT_TOKEN_SCHEMA, "repo_id": st.repo_id, "task": task, "dispatch_id": dispatch_id, "run_id": run_id, "round": round_num, "request_sha256": request_sha256, "at": at})
def verify_admit_token(st: HostBundleState, token: Any, *, task: str, dispatch_id: str, run_id: str, round_num: int, request_sha256: str, at: str) -> bool:
    if not isinstance(token, str) or len(token) != 64 or any(c not in "0123456789abcdef" for c in token): return False
    if not os.path.lexists(st.state_dir(create=False) / "host.key"): st.check_round_consistency(task, dispatch_id, run_id, round_num=round_num, req_sha=request_sha256); return False
    return hmac.compare_digest(token, sign_admit_token(st, task=task, dispatch_id=dispatch_id, run_id=run_id, round_num=round_num, request_sha256=request_sha256, at=at, allow_create=False))
def read_bounded(path: Path, cap: int) -> bytes:
    if not path.is_file(): return b""
    with path.open("rb") as fh: return fh.read(cap)
def fail_tuple(code: str, path: str, msg: str) -> tuple[int, str, str, bool, bool, str, str, bool]: return 2, json.dumps([{"code": code, "path": path, "message": msg}], ensure_ascii=False), f"{code}: {path}: {msg}", False, False, "", "", True
def verify_consumer_report(root: Path, report_rel: str, binding: code_bundle.FileBinding, pub_sha: str) -> None:
    rep_sha, doc = review_channel._read_report_binding(root, report_rel)
    if rep_sha is None or doc is None or (pub_sha and rep_sha != pub_sha) or not isinstance(inp := doc.get("input"), Mapping): raise _err(code_bundle.STALE, "/input/artifact", f"review report missing or unreadable: {report_rel}")
    if not isinstance(art := inp.get("artifact"), Mapping) or art.get("kind") != "code" or not all(isinstance(art.get(k), str) for k in ("id", "path", "sha256")) or type(art.get("bytes_len")) is not int: raise _err(code_bundle.STALE, "/input/artifact", f"malformed report input.artifact: {report_rel}")
    if not isinstance(mats := inp.get("materials"), Mapping) or not all(isinstance(k, str) and isinstance(v, str) for k, v in mats.items()): raise _err(code_bundle.STALE, "/input/materials", f"malformed report input.materials: {report_rel}")
    code_bundle.verify_bundle(root, binding.path, expected=(binding.path, binding.sha256, binding.bytes_len), report_input=inp)
class HostBundleState:
    """Host-exclusive credential store, managed classifier, and single-round claim authority."""
    def __init__(self, root: str | Path, *, base: Path | None = None) -> None:
        self.root, self.base = Path(root).resolve(), base; self.repo_id = repo_identity(self.root)
    def state_dir(self, *, create: bool = True) -> Path: return host_state_dir(self.root, base=self.base, create=create)
    def blob_dir(self, *, create: bool = True) -> Path:
        bd = self.state_dir(create=create) / "blobs"; (_mkdir_priv(bd) if create else None); return bd
    def store_blob(self, digest: str, data: bytes) -> str:
        name = f"{digest}.bin"
        with pin_dir(self.blob_dir(create=True), ()) as (bd, lease, chain):
            if not os.path.lexists(bd / name): write_pinned_file(bd, lease, chain, "/host-blobs", name, data, exclusive=True)
        return name
    def host_key(self, *, allow_create: bool = False) -> bytes:
        st_dir = self.state_dir(create=allow_create)
        with _STATE_LOCK:
            if (hold := _KEY_LOCKS.get(st_dir)) is not None:
                if not st_dir.is_dir() or supervisor_loop._is_link(st_dir.lstat()): raise _err(code_bundle.STALE, "/host-state", "host state dir lost while locked")
                return hold[0]
            known_fp = _KNOWN_KEY_FPS.get(st_dir)
        key_path = st_dir / "host.key"
        if not os.path.lexists(key_path):
            if known_fp is not None or not allow_create: raise _err(code_bundle.STALE, "/host-state", "host trust key missing or rolled back")
            with pin_dir(st_dir, ()) as (sd, lease, chain): write_pinned_file(sd, lease, chain, "/host-state", "host.key", secrets.token_bytes(32), exclusive=True)
        with pin_dir(st_dir, ()) as (sd, lease, chain): key = read_pinned_file(sd, lease, chain, "/host-state", "host.key", limit=64, single_link=False)
        if len(key) != 32: raise _err(code_bundle.STALE, "/host-state", "invalid host trust key")
        fp = sha256_hex(key)
        with _STATE_LOCK:
            if (prev := _KNOWN_KEY_FPS.get(st_dir)) is not None and prev != fp: raise _err(code_bundle.STALE, "/host-state", "host trust key replaced or rolled back")
            _KNOWN_KEY_FPS[st_dir] = fp
        return key
    @contextmanager
    def lock_key_for_child(self, *, allow_create: bool = True, protected_files: Sequence[str] = ()) -> Iterator[None]:
        st_dir, key = self.state_dir(create=allow_create), self.host_key(allow_create=allow_create); fp = sha256_hex(key)
        with _STATE_LOCK:
            if (hold := _KEY_LOCKS.get(st_dir)) is not None: hold[4] += 1
            else: hk, hd = _win_open_exclusive_handles(st_dir, st_dir / "host.key") if os.name == "nt" else (None, None); hold = [key, fp, hk, hd, 1, {}]; _KEY_LOCKS[st_dir] = hold
            try: [_win_pin_readonly_file(hold, st_dir / fn, required=True) for fn in protected_files]
            except BaseException: _release_hold(st_dir); raise
        try: yield
        finally:
            with _STATE_LOCK: _release_hold(st_dir)
    def _write_signed(self, filename: str, body: Mapping[str, Any], *, exclusive: bool = True, allow_create_key: bool = True, pin_lock: bool = False) -> bool:
        st_dir, key = self.state_dir(create=True), self.host_key(allow_create=allow_create_key); full = {**body, "repo_id": self.repo_id}
        data = (json.dumps({**full, "mac": _sign_body(key, full)}, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        with pin_dir(st_dir, ()) as (sd, lease, chain): ok = write_pinned_file(sd, lease, chain, "/host-state", filename, data, exclusive=exclusive)
        if ok and pin_lock:
            with _STATE_LOCK:
                if (hold := _KEY_LOCKS.get(st_dir)) is not None: _win_pin_readonly_file(hold, st_dir / filename, required=True)
        return ok
    def _read_signed(self, filename: str, *, expected_schema: str, limit: int = MAX_STATE_BYTES) -> dict[str, Any] | None:
        st_dir = self.state_dir(create=False)
        if not st_dir.is_dir() or not os.path.lexists(st_dir / filename): return None
        with pin_dir(st_dir, ()) as (sd, lease, chain): raw = read_pinned_file(sd, lease, chain, "/host-state", filename, limit=limit, single_link=False)
        try: doc = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError) as exc: raise _err(code_bundle.STALE, "/host-state", f"corrupt host state record {filename}: {exc}") from exc
        if not isinstance(doc, dict) or not isinstance(mac := doc.get("mac"), str): raise _err(code_bundle.STALE, "/host-state", f"unsigned host state record {filename}")
        body, key = {k: v for k, v in doc.items() if k != "mac"}, self.host_key(allow_create=False)
        if not hmac.compare_digest(mac, _sign_body(key, body)) or body.get("schema") != expected_schema or body.get("repo_id") != self.repo_id: raise _err(code_bundle.STALE, "/host-state", f"host state record authentication failed: {filename}")
        return body
    def classify_managed_dispatch(self, task: str, dispatch_id: str, run_id: str, *, events: Sequence[Mapping[str, Any]] | None = None, allow_uncommitted: bool = False) -> ManagedState:
        if not all(isinstance(v, str) and v.strip() for v in (task, dispatch_id, run_id)): return ManagedState.CONFLICT
        host_matched, has_committed = False, False
        try:
            st_dir = self.state_dir(create=False)
            with _STATE_LOCK: known_fp = _KNOWN_KEY_FPS.get(st_dir)
            if known_fp is not None: self.host_key(allow_create=False)
            if st_dir.is_dir():
                mreg_name = state_name("mreg", task, dispatch_id, run_id)
                for fname in (state_name("md", dispatch_id), state_name("mr", run_id), state_name("m", task, dispatch_id, run_id), mreg_name):
                    if os.path.lexists(st_dir / fname):
                        rec = self._read_signed(fname, expected_schema=MANAGED_SCHEMA)
                        if rec is None or (rec.get("task"), rec.get("dispatch_id"), rec.get("run_id")) != (task, dispatch_id, run_id): return ManagedState.CONFLICT
                        host_matched, has_committed = True, (has_committed or fname == mreg_name)
        except code_bundle.BundleError: return ManagedState.CONFLICT
        if events is None:
            cur_seg = self.root / "ledger" / "current.jsonl"
            if not cur_seg.is_file() or supervisor_loop._is_link(cur_seg.lstat()): return ManagedState.CONFLICT
            try: events = verified_ledger_events(self.root)
            except Exception: return ManagedState.CONFLICT
        if not events: return ManagedState.CONFLICT
        req_ok, start_ok, ended, bad = _scan_dispatch_events(events, task, dispatch_id, run_id)
        return ManagedState.CONFLICT if (bad or ((start_ok or ended) and not req_ok)) else (ManagedState.MANAGED if (req_ok or (has_committed if allow_uncommitted else host_matched)) else ManagedState.UNMANAGED)
    def register_managed_dispatch(self, task: str, dispatch_id: str, run_id: str, *, baseline_doc: Mapping[str, Any] | None = None) -> bool:
        body, commit_name = {"schema": MANAGED_SCHEMA, "task": task, "dispatch_id": dispatch_id, "run_id": run_id}, state_name("mreg", task, dispatch_id, run_id)
        if os.path.lexists(self.state_dir(create=True) / commit_name): return False
        for fname in (state_name("md", dispatch_id), state_name("mr", run_id), state_name("m", task, dispatch_id, run_id)):
            if not self._write_signed(fname, body, exclusive=True, allow_create_key=True, pin_lock=True) and ((prev := self._read_signed(fname, expected_schema=MANAGED_SCHEMA)) is None or (prev.get("task"), prev.get("dispatch_id"), prev.get("run_id")) != (task, dispatch_id, run_id)): return False
        if baseline_doc is not None:
            bl_name, bl_body = state_name("bl", task, dispatch_id, run_id), {"schema": BASELINE_SCHEMA, "task": task, "dispatch_id": dispatch_id, "run_id": run_id, **baseline_doc}
            if not self._write_signed(bl_name, bl_body, exclusive=True, allow_create_key=True, pin_lock=True) and ((prev_bl := self._read_signed(bl_name, expected_schema=BASELINE_SCHEMA, limit=MAX_BASELINE_BYTES)) is None or canonical_bytes({k: v for k, v in prev_bl.items() if k != "repo_id"}) != canonical_bytes(bl_body)): return False
        return self._write_signed(commit_name, body, exclusive=True, allow_create_key=True, pin_lock=True)
    def load_persisted_baseline(self, task: str, dispatch_id: str, run_id: str) -> dict[str, Any] | None:
        if (mreg := self._read_signed(state_name("mreg", task, dispatch_id, run_id), expected_schema=MANAGED_SCHEMA)) is None: return None
        if (mreg.get("task"), mreg.get("dispatch_id"), mreg.get("run_id")) != (task, dispatch_id, run_id): raise _err(code_bundle.STALE, "/host-state", "committed managed record identity mismatch")
        if (doc := self._read_signed(state_name("bl", task, dispatch_id, run_id), expected_schema=BASELINE_SCHEMA, limit=MAX_BASELINE_BYTES)) is not None and (doc.get("task"), doc.get("dispatch_id"), doc.get("run_id")) != (task, dispatch_id, run_id): raise _err(code_bundle.STALE, "/host-state", "persisted baseline identity mismatch")
        return doc
    def load_admission(self, task: str, dispatch_id: str, run_id: str, req_sha: str) -> dict[str, Any] | None:
        if (doc := self._read_signed(state_name("adm", task, dispatch_id, run_id, req_sha), expected_schema=ADMISSION_SCHEMA)) is not None and ((doc.get("task"), doc.get("dispatch_id"), doc.get("run_id"), doc.get("request_sha256")) != (task, dispatch_id, run_id, req_sha) or not isinstance(doc.get("material_key"), str) or not isinstance(doc.get("at"), str) or not isinstance(doc.get("code_facts"), dict)): raise _err(code_bundle.STALE, "/request", "admission record authentication failed")
        return doc
    def check_round_consistency(self, task: str, dispatch_id: str, run_id: str, *, round_num: int | None = None, req_sha: str | None = None) -> tuple[dict[str, Any] | None, dict[str, Any] | None, dict[str, Any] | None]:
        st_dir = self.state_dir(create=False)
        with _STATE_LOCK: known_fp, was_admitted = _KNOWN_KEY_FPS.get(st_dir), (req_sha is not None and (task, dispatch_id, run_id, req_sha) in _ADMITTED_KEYS.get(st_dir, ()))
        if known_fp is not None: self.host_key(allow_create=False)
        adm = self.load_admission(task, dispatch_id, run_id, req_sha) if req_sha is not None else None
        if adm is None and was_admitted: raise _err(code_bundle.STALE, "/request", "first-binding admission missing or rolled back")
        rd = self.load_round_claim(task, dispatch_id, run_id, round_num) if round_num is not None else None
        rdc = self.load_round_completion(task, dispatch_id, run_id, round_num) if round_num is not None else None
        if rdc is not None and rd is None: raise _err(code_bundle.STALE, "/round", "orphan round completion exists without round claim")
        if rd is not None and rdc is not None and (rd.get("request_sha256"), rd.get("material_key"), rd.get("bundle_sha256")) != (rdc.get("request_sha256"), rdc.get("material_key"), rdc.get("bundle_sha256")): raise _err(code_bundle.STALE, "/round", "round claim and completion record mismatch")
        if rd is not None and ((req_sha is not None and rd.get("request_sha256") != req_sha) or adm is None or rd.get("material_key") != adm.get("material_key")): raise _err(code_bundle.STALE, "/request", "round claim inconsistent with first-binding admission or request")
        if round_num is not None:
            rcpt = self.root / "dispatch" / task / f"review-result-{round_num}.json"
            has_rcpt = os.path.lexists(rcpt) and isinstance(d := review_channel.read_bridge_receipt(rcpt)[0], Mapping) and (d.get("bound_dispatch_id"), d.get("bound_run_id"), d.get("round")) == (dispatch_id, run_id, round_num) and d.get("status") in _HANDLED_RECEIPT_STATUSES
            has_rep = os.path.lexists(self.root / "reviews" / (f"{dispatch_id}.json" if round_num == 1 else f"{dispatch_id}-r{round_num}.json"))
            has_lrev = False
            if round_num == 1 and (self.root / "ledger" / "current.jsonl").is_file():
                try: evs = verified_ledger_events(self.root)
                except Exception as exc: raise _err(code_bundle.STALE, "/ledger", f"unverifiable ledger during consistency check: {exc}") from exc
                has_lrev = any(ev.get("type") == "review.requested" and isinstance(p := ev.get("payload"), Mapping) and p.get("dispatch_id") == dispatch_id for ev in evs)
            if (has_rcpt or has_rep or has_lrev) and (adm is None or rd is None): raise _err(code_bundle.STALE, "/request", "review evidence exists without matching admission and round claim")
        if adm is None and os.path.lexists(bundle_path := self.root / code_bundle.task_path(task)):
            if supervisor_loop._is_link(bundle_path.lstat()) or not bundle_path.is_file(): raise _err(code_bundle.STALE, "/request", "existing bundle path is not a regular file")
            disk_sha = sha256_hex(bundle_path.read_bytes()); pub = self._read_signed(state_name("pub", task, disk_sha), expected_schema=PUBLISH_SCHEMA)
            if pub is None or (pub.get("task"), pub.get("bundle_sha256")) != (task, disk_sha): raise _err(code_bundle.STALE, "/request", "existing bundle unaccounted for by host admission state")
            if isinstance(prev_req := pub.get("request_sha256"), str) and prev_req and ((pub.get("dispatch_id"), pub.get("run_id"), prev_req) == (dispatch_id, run_id, req_sha) or self.load_admission(task, pub["dispatch_id"], pub["run_id"], prev_req) is None): raise _err(code_bundle.STALE, "/request", "first-binding admission missing for previously published bundle")
        return adm, rd, rdc
    def check_active_dispatch_ledger(self, task: str, dispatch_id: str, run_id: str, *, require_present: bool = True) -> None:
        if not (cur_seg := self.root / "ledger" / "current.jsonl").is_file() or supervisor_loop._is_link(cur_seg.lstat()):
            if require_present: raise _err("E_FIELD_OUT_OF_RANGE", "/ledger", "ledger required for active dispatch authorization")
            return
        try: evs = verified_ledger_events(self.root)
        except Exception as exc: raise _err("E_FIELD_OUT_OF_RANGE", "/ledger", f"unverifiable ledger: {exc}") from exc
        req_ok, start_ok, ended, bad = _scan_dispatch_events(evs, task, dispatch_id, run_id)
        if not (req_ok or start_ok or ended or bad):
            if require_present: raise _err("E_FIELD_OUT_OF_RANGE", "/dispatch", "dispatch not found in verified ledger")
            return
        if bad or ended or not (req_ok and start_ok): raise _err("E_FIELD_OUT_OF_RANGE", "/dispatch", "dispatch not active (unstarted, ended, reconciled, or identity mismatch)")
        pin, att = supervisor_queue.drawing_facts(evs).active, supervisor_judge.resident_attempts(evs)[1].get(task)
        if pin is None or pin.drawing_id != task.split("/", 1)[0] or att is None or att.pin != pin or att.request["payload"].get("dispatch_id") != dispatch_id or att.request["payload"].get("runner", {}).get("run_id") != run_id or att.refusal or att.phase is not supervisor_judge.AttemptPhase.IN_FLIGHT: raise _err("E_FIELD_OUT_OF_RANGE", "/dispatch", "dispatch is not the active resident attempt or drawing pin mismatch")
    def bind_round_request(self, task: str, dispatch_id: str, run_id: str, round_num: int, request_sha256: str) -> None:
        rb_name, body = state_name("rb", task, dispatch_id, run_id, str(round_num)), {"schema": ROUND_BIND_SCHEMA, "task": task, "dispatch_id": dispatch_id, "run_id": run_id, "round": round_num, "request_sha256": request_sha256}
        if not self._write_signed(rb_name, body, exclusive=True, allow_create_key=True, pin_lock=True) and ((prev := self._read_signed(rb_name, expected_schema=ROUND_BIND_SCHEMA)) is None or (prev.get("task"), prev.get("dispatch_id"), prev.get("run_id"), prev.get("round"), prev.get("request_sha256")) != (task, dispatch_id, run_id, round_num, request_sha256)): raise _err(code_bundle.STALE, "/round", "round already bound to different request bytes")
    def claim_admission(self, task: str, dispatch_id: str, run_id: str, req_sha: str, material_key: str, at_iso: str, facts: Mapping[str, Any], *, round_num: int | None = None, review_type: str = "code") -> dict[str, Any]:
        body, st_dir = {"schema": ADMISSION_SCHEMA, "task": task, "dispatch_id": dispatch_id, "run_id": run_id, "round": round_num, "review_type": review_type, "request_sha256": req_sha, "material_key": material_key, "snap_key": material_key, "at": at_iso, "code_facts": dict(facts)}, self.state_dir(create=True)
        winner = body if self._write_signed(state_name("adm", task, dispatch_id, run_id, req_sha), body, exclusive=True, allow_create_key=True, pin_lock=True) else self.load_admission(task, dispatch_id, run_id, req_sha)
        if winner is None or winner["material_key"] != material_key: raise _err(code_bundle.STALE, "/input/materials", "competing admission mismatch")
        with _STATE_LOCK: _ADMITTED_KEYS.setdefault(st_dir, set()).add((task, dispatch_id, run_id, req_sha))
        return winner
    def record_published_bundle(self, task: str, dispatch_id: str, run_id: str, bundle_sha256: str, *, request_sha256: str = "") -> None:
        self._write_signed(state_name("pub", task, bundle_sha256), {"schema": PUBLISH_SCHEMA, "task": task, "dispatch_id": dispatch_id, "run_id": run_id, "bundle_sha256": bundle_sha256, "request_sha256": request_sha256}, exclusive=True, allow_create_key=True)
    def load_round_claim(self, task: str, dispatch_id: str, run_id: str, round_num: int) -> dict[str, Any] | None:
        if (doc := self._read_signed(state_name("rd", task, dispatch_id, run_id, str(round_num)), expected_schema=ROUND_CLAIM_SCHEMA)) is not None and (doc.get("task"), doc.get("dispatch_id"), doc.get("run_id"), doc.get("round")) != (task, dispatch_id, run_id, round_num): raise _err(code_bundle.STALE, "/round", "round claim record corrupted or mismatched")
        return doc
    def load_round_completion(self, task: str, dispatch_id: str, run_id: str, round_num: int) -> dict[str, Any] | None:
        if (doc := self._read_signed(state_name("rdc", task, dispatch_id, run_id, str(round_num)), expected_schema=ROUND_COMPLETE_SCHEMA)) is not None and (doc.get("task"), doc.get("dispatch_id"), doc.get("run_id"), doc.get("round")) != (task, dispatch_id, run_id, round_num): raise _err(code_bundle.STALE, "/round", "round completion record corrupted or mismatched")
        return doc
    def round_claimed(self, task: str, dispatch_id: str, run_id: str, round_num: int) -> bool:
        return (st_dir := self.state_dir(create=False)).is_dir() and any(os.path.lexists(st_dir / state_name(p, task, dispatch_id, run_id, str(round_num))) for p in ("rd", "rdc"))
    def claim_round_invocation(self, task: str, dispatch_id: str, run_id: str, round_num: int, *, request_sha256: str, material_key: str, bundle_sha256: str, at_iso: str) -> RoundClaimResult:
        rd_name, body = state_name("rd", task, dispatch_id, run_id, str(round_num)), {"schema": ROUND_CLAIM_SCHEMA, "task": task, "dispatch_id": dispatch_id, "run_id": run_id, "round": round_num, "request_sha256": request_sha256, "material_key": material_key, "bundle_sha256": bundle_sha256, "at": at_iso}
        if not os.path.lexists(self.state_dir(create=True) / rd_name) and self.load_round_completion(task, dispatch_id, run_id, round_num) is not None: raise _err(code_bundle.STALE, "/round", "orphan round completion exists without round claim")
        if self._write_signed(rd_name, body, exclusive=True, allow_create_key=True, pin_lock=True): return RoundClaimResult(True, body, None)
        if (existing := self.load_round_claim(task, dispatch_id, run_id, round_num)) is None or existing.get("request_sha256") != request_sha256 or existing.get("material_key") != material_key: raise _err(code_bundle.STALE, "/round", "round claim missing or mismatched after contention")
        if (comp := self.load_round_completion(task, dispatch_id, run_id, round_num)) is None or (comp.get("request_sha256"), comp.get("material_key")) != (request_sha256, material_key): raise _err(code_bundle.STALE, "/round", "round launch claim exists with unknown or mismatched outcome; refusing auto-reinvoke")
        return RoundClaimResult(False, existing, comp)
    def complete_round_invocation(self, task: str, dispatch_id: str, run_id: str, round_num: int, *, request_sha256: str, material_key: str, bundle_sha256: str, outcome: str, report_rel: str = "", report_sha256: str = "") -> None:
        self._write_signed(state_name("rdc", task, dispatch_id, run_id, str(round_num)), {"schema": ROUND_COMPLETE_SCHEMA, "task": task, "dispatch_id": dispatch_id, "run_id": run_id, "round": round_num, "request_sha256": request_sha256, "material_key": material_key, "bundle_sha256": bundle_sha256, "outcome": outcome, "report_rel": report_rel, "report_sha256": report_sha256}, exclusive=True, allow_create_key=False, pin_lock=True)
