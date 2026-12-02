"""reviewer 通道与宿主评审桥：1–5 组串行探针、三段退避、代码评审复用及 HostReview（DRW-0019/T02、REQ-182）。"""
from __future__ import annotations
import ctypes, hashlib, importlib, json, os, re, secrets, stat, struct, subprocess, sys, tarfile, tempfile, threading, time, weakref
from collections.abc import Collection, Iterator, Mapping
from contextlib import ExitStack, contextmanager, suppress
from contextvars import ContextVar
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable
from . import channel_probe, clock, process_tree, review_lenses
from .codes import CODE_REVIEW_FINDING_CODES, is_known
CONFIG_NAME, REUSE_NAME, CLOCK_NAME, REPORT_DIR, FAILED_SUFFIX = "reviewers.json", "review-reuse.json", "review-clock.json", "reviews", ".review.failed.json"
CONFIG_SCHEMA, REUSE_SCHEMA, CLOCK_SCHEMA, FAILED_SCHEMA, PROBE_PLAN_SCHEMA = "codist/reviewers@1", "codist/review-reuse@1", "codist/review-clock@1", "codist/review.failed@1", "codist/review-probe@1"
MIN_GROUPS, MAX_GROUPS, MAX_ATTEMPTS, MAX_WALL_S, DEFAULT_PROMPT = channel_probe.MIN_GROUPS, channel_probe.MAX_GROUPS, 6, 900, "src/codist/prompts/review.md"
RETRY_AFTER: tuple[int, int, int] = (900, 3600, 10800)
REASONS, CODES = ("no_channel", "timeout", "malformed_report", "input_incomplete", "aborted"), frozenset({"E_DOC_BOM", "E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE", "E_SCHEMA_UNKNOWN", "E_SEGMENT_TAMPERED", "E_TYPE_MISMATCH"})
_HEX64, _SAFE_ID = re.compile(r"[0-9a-f]{64}\Z"), re.compile(r"[^A-Za-z0-9._-]+")
BRIDGE_RESULT_SCHEMA, BRIDGE_MAX_RECEIPT_BYTES = "codist/review-bridge-result@1", 65536
_BRIDGE_STATE_NAME, _BRIDGE_STATE_SCHEMA = ".bridge-state.json", "codist/review-bridge-state@1"
_BRIDGE_REQ_RE, _BRIDGE_ROUND_RE = re.compile(r"review-request-([A-Za-z0-9._-]+)\.json\Z"), re.compile(r"[1-9][0-9]*\Z")
_BRIDGE_RES_RE, _COMMIT_RE, _PKG_DIR = re.compile(r"review-result-([1-9][0-9]*)\.json\Z"), re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?\Z"), Path(__file__).resolve().parent
_BRIDGE_FIELDS, _BRIDGE_RESTRICTED_FIELDS, _BRIDGE_MAX_REQ_BYTES, _BRIDGE_MAX_HASH_BYTES = frozenset({"task", "dispatch_id", "run_id", "round", "type"}), frozenset({"group", "channel", "provider", "model", "effort", "rubric", "report", "report_path", "waive"}), 65536, 1024 * 1024
_BRIDGE_MAX_SCAN_PER_POLL, _BRIDGE_MAX_DIR_ENTRIES, _BRIDGE_MAX_SEEN_FILES, _BRIDGE_MAX_PENDING_RECEIPTS, _BRIDGE_MAX_SNAP_BYTES, _BRIDGE_MAX_SNAP_FILES = 32, 128, 128, 32, 32 * 1024 * 1024, 1024
_BRIDGE_MAX_EVIDENCE_BYTES = 32 * 1024 * 1024
_BRIDGE_INPUT_CODES = frozenset({"E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE", "E_TYPE_MISMATCH", "E_DOC_BOM", "E_SCHEMA_UNKNOWN", "E_CMD_NOT_PORTABLE"})
_LAST_PROBE_REFUSAL, _BRIDGE_HOOK_LOCK, _BRIDGE_HOOKED, _BRIDGE_CTX, _BRIDGE_CANCEL = threading.local(), threading.Lock(), set(), ContextVar("_codist_bridge_ctx", default=(None, "")), ContextVar("_codist_bridge_cancel", default=None)
def _check_reject_codes(known_codes: Collection[str]) -> None:
    if missing := sorted(code for code in CODES if not is_known(code, known_codes)): raise ValueError(f"review_channel 用了未登记的码：{missing}")
def _one_line(message: Any) -> str: return " ".join(str(message).split())
def _result(ok: bool, *, code: str = "", message: str = "", payload: dict[str, Any] | None = None) -> dict:
    if not ok and code not in CODES: raise ValueError(f"review_channel 拒绝码不在本模块闭集：{code!r}")
    return {"ok": bool(ok), "code": str(code), "message": _one_line(message), "payload": payload if isinstance(payload, dict) else {}}
def _refuse(code: str, message: str, payload: dict[str, Any] | None = None) -> dict:
    if getattr(_LAST_PROBE_REFUSAL, "reason", "") != "unsafe_channel_argv": _LAST_PROBE_REFUSAL.reason = str(payload.get("reason") or "") if isinstance(payload, dict) else ""
    return _result(False, code=code, message=message, payload=payload)
def _finding(code: str, path: str, message: str) -> dict[str, str]: return {"code": code, "path": path, "message": _one_line(message)}
def _findings_refusal(findings: list[dict[str, str]], *, payload: dict[str, Any] | None = None) -> dict: return _refuse(findings[0]["code"], "；".join(f"{item['path']} {item['message']}" for item in findings), payload)
def _is_int(value: Any) -> bool: return isinstance(value, int) and not isinstance(value, bool)
def _is_hex64(value: Any) -> bool: return isinstance(value, str) and _HEX64.fullmatch(value) is not None
def _sha256(data: bytes) -> str: return hashlib.sha256(data).hexdigest()
def _canonical(data: Any) -> str: return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
def _is_reparse_link(path: Path) -> bool:
    """符号链接 / Windows junction / 其它 reparse point：写入边界一律不跟随。"""
    try:
        if path.is_symlink(): return True
    except OSError: return True
    if os.name != "nt": return False
    try: attributes = path.lstat().st_file_attributes
    except (OSError, AttributeError): return False
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
def _dir_identity(path: Path) -> tuple[int, int] | None:
    try: info = path.stat(follow_symlinks=False)
    except OSError: return None
    return (info.st_dev, info.st_ino)
def _dir_changed(path: Path, identity: tuple[int, int] | None) -> bool:
    return identity is None or _dir_identity(path) != identity
def _bind_directory(path: Path) -> tuple[tuple[int, int] | None, str]:
    """把写入绑定到一个**已验真实目录**；链接/junction/替换一律拒。"""
    if _is_reparse_link(path): return None, f"{path} 是符号链接/junction：失败记录不得写进链接目标"
    try: info = path.stat(follow_symlinks=False)
    except OSError as exc: return None, f"{path} 无法 stat：{exc}"
    if not stat.S_ISDIR(info.st_mode): return None, f"{path} 不是目录"
    identity = (info.st_dev, info.st_ino)
    if _is_reparse_link(path): return None, f"{path} 在绑定期间变成符号链接/junction"
    if _dir_changed(path, identity): return None, f"{path} 在绑定期间被替换"
    return identity, ""
def _win_k32() -> Any:
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateFileW.argtypes, k32.CreateFileW.restype = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE], wintypes.HANDLE
    k32.GetFileInformationByHandle.argtypes, k32.GetFileInformationByHandle.restype = [wintypes.HANDLE, wintypes.LPVOID], wintypes.BOOL
    k32.GetFileType.argtypes, k32.GetFileType.restype, k32.CloseHandle.argtypes, k32.CloseHandle.restype = [wintypes.HANDLE], wintypes.DWORD, [wintypes.HANDLE], wintypes.BOOL
    return k32
class _DirectoryLease:
    """目录租约：Windows 不共享删除句柄 / POSIX O_DIRECTORY fd。"""
    def __init__(self, *, handle: int | None = None, fd: int | None = None, identity: tuple[int, int] | None = None) -> None:
        self.handle, self.fd, self.identity = handle, fd, identity
    def open_target(self, container: Path, name: str, flags: int, mode: int = 0o644) -> int:
        return os.open(name, flags, mode, dir_fd=self.fd) if self.fd is not None else os.open(container / name, flags, mode)
    def close(self) -> None:
        if self.handle is not None: _win_k32().CloseHandle(self.handle); self.handle = None
        if self.fd is not None: os.close(self.fd); self.fd = None
def _lease_directory(path: Path) -> tuple[_DirectoryLease | None, str]:
    """打开并持有目录租约；打不开就 fail-closed（不猜“写的时候还没被换”）。"""
    if os.name == "nt":
        k32 = _win_k32()
        handle = k32.CreateFileW(str(path), 0x80000000, 0x03, None, 3, 0x02200000, None)
        if handle is None or handle == ctypes.c_void_p(-1).value: return None, f"无法打开目录句柄：{ctypes.get_last_error()}"
        buf = ctypes.create_string_buffer(52)
        if not k32.GetFileInformationByHandle(handle, buf) or ((attrs := struct.unpack_from("<I", buf, 0)[0]) & 0x400) or not (attrs & 0x10):
            k32.CloseHandle(handle); return None, "目录句柄无效或为符号链接/junction"
        return _DirectoryLease(handle=handle), ""
    try: fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc: return None, f"无法打开目录：{exc}"
    try: info = os.fstat(fd)
    except OSError as exc: os.close(fd); return None, f"无法核对目录身份：{exc}"
    return _DirectoryLease(fd=fd, identity=(info.st_dev, info.st_ino)), ""
def _parse_offset(value: Any) -> datetime | None:
    """带时区的 ISO-8601；没有时区就判不了窗口（fail-closed）。"""
    if not isinstance(value, str) or not value.strip(): return None
    try: parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError: return None
    return None if parsed.tzinfo is None or parsed.utcoffset() is None else parsed
def _read_json(path: Path, *, optional: bool = False, strict_io: bool = False) -> tuple[Any, bytes, tuple[str, str] | None]:
    """读取并保留同一份 UTF-8 JSON 快照；旧调用方保留原 I/O 拒绝码。"""
    try: raw = path.read_bytes()
    except OSError as exc:
        if optional and isinstance(exc, FileNotFoundError): return None, b"", None
        return None, b"", ("E_INTERNAL" if strict_io else "E_FIELD_MISSING", f"读不到 {path.name}：{exc.__class__.__name__}: {exc}")
    if raw.startswith(b"\xef\xbb\xbf"): return None, raw, ("E_DOC_BOM", f"{path.name} 带 UTF-8 BOM：机器文件必须无 BOM")
    try: data = json.loads(raw.decode("utf-8"))
    except UnicodeError as exc: return None, raw, ("E_TYPE_MISMATCH", f"{path.name} 不是 UTF-8：{exc}")
    except ValueError as exc: return None, raw, ("E_TYPE_MISMATCH", f"{path.name} 不是合法 JSON：{exc}")
    if not isinstance(data, dict): return None, raw, ("E_TYPE_MISMATCH", f"{path.name} 顶层必须是 JSON 对象，实际 {data.__class__.__name__}")
    return data, raw, None
def _schema_problem(data: dict[str, Any], expected: str) -> tuple[str, str] | None:
    if "schema" not in data: return "E_FIELD_MISSING", f"缺 schema（必须是 {expected}）"
    if data.get("schema") != expected: return "E_SCHEMA_UNKNOWN", f"schema={data.get('schema')!r} 不是 {expected}"
    return None
def _channel_findings(channel: Any, path: str, *, allow_probe_defaults: bool) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    if not isinstance(channel, dict): return [_finding("E_TYPE_MISMATCH", path, f"通道必须是对象，实际 {channel.__class__.__name__}")]
    for key in ("name", "kind", "model", "effort"):
        if key not in channel and (key != "name" or not allow_probe_defaults): findings.append(_finding("E_FIELD_MISSING", f"{path}/{key}", f"通道缺必填字段 {key}"))
        elif key in channel and (not isinstance(channel[key], str) or not channel[key].strip()): findings.append(_finding("E_TYPE_MISMATCH", f"{path}/{key}", f"{key} 必须是非空字符串"))
    if "provider" in channel and (not isinstance(channel["provider"], str) or not channel["provider"].strip()): findings.append(_finding("E_TYPE_MISMATCH", f"{path}/provider", "provider 必须是非空字符串"))
    if "timeout_s" not in channel and not allow_probe_defaults: findings.append(_finding("E_FIELD_MISSING", f"{path}/timeout_s", "通道缺必填字段 timeout_s"))
    elif "timeout_s" in channel and not _is_int(channel["timeout_s"]): findings.append(_finding("E_TYPE_MISMATCH", f"{path}/timeout_s", "timeout_s 必须是整数秒"))
    elif "timeout_s" in channel and channel["timeout_s"] < 1: findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"{path}/timeout_s", "timeout_s 必须 ≥1 秒"))
    if "priority" not in channel: findings.append(_finding("E_FIELD_MISSING", f"{path}/priority", "通道缺必填字段 priority"))
    elif not _is_int(channel["priority"]): findings.append(_finding("E_TYPE_MISMATCH", f"{path}/priority", f"priority 期望整数（越小越先探），实际 {channel['priority']!r}"))
    elif channel["priority"] < 1: findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"{path}/priority", "priority 必须 ≥1"))
    spec = channel.get("probe")
    if spec is not None:
        if not isinstance(spec, dict): findings.append(_finding("E_TYPE_MISMATCH", f"{path}/probe", "通道 probe 声明必须是对象"))
        else:
            if "ok" in spec and not isinstance(spec["ok"], bool): findings.append(_finding("E_TYPE_MISMATCH", f"{path}/probe/ok", "probe.ok 必须是布尔"))
            if "transport" in spec and not isinstance(spec["transport"], str): findings.append(_finding("E_TYPE_MISMATCH", f"{path}/probe/transport", "probe.transport 必须是字符串"))
            if "latency_ms" in spec and (not _is_int(spec["latency_ms"]) or spec["latency_ms"] < 0): findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"{path}/probe/latency_ms", "probe.latency_ms 必须是非负整数毫秒"))
    return findings
def config_findings(data: dict[str, Any], *, allow_probe_defaults: bool = False) -> list[dict[str, str]]:
    """校验 ``reviewers.json``；旧直调探针可省略有默认值的 ``name`` 和 ``timeout_s``。"""
    findings: list[dict[str, str]] = []
    if problem := _schema_problem(data, CONFIG_SCHEMA): findings.append(_finding(problem[0], "/schema", problem[1]))
    channels = data.get("channels")
    if "channels" not in data: findings.append(_finding("E_FIELD_MISSING", "/channels", "缺 channels 数组"))
    elif not isinstance(channels, list): findings.append(_finding("E_TYPE_MISMATCH", "/channels", f"channels 期望数组，实际 {channels.__class__.__name__}"))
    else:
        if not (MIN_GROUPS <= len(channels) <= MAX_GROUPS): findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/channels", f"通道必须是 {MIN_GROUPS}–{MAX_GROUPS} 组，实际 {len(channels)} 组"))
        priorities: set[int] = set()
        for index, channel in enumerate(channels):
            path = f"/channels/{index}"
            findings.extend(_channel_findings(channel, path, allow_probe_defaults=allow_probe_defaults))
            if isinstance(channel, dict) and _is_int(channel.get("priority")):
                priority = channel["priority"]
                if priority in priorities: findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"{path}/priority", f"priority={priority} 重复：1–5 组的优先级必须唯一"))
                priorities.add(priority)
    probe = data.get("probe")
    if probe is not None:
        if not isinstance(probe, dict): findings.append(_finding("E_TYPE_MISMATCH", "/probe", "probe 配置必须是对象"))
        else:
            for key, low, high in (("timeout_s", 1, MAX_WALL_S), ("cache_s", 0, 86400)):
                if key not in probe: continue
                if not _is_int(probe[key]): findings.append(_finding("E_TYPE_MISMATCH", f"/probe/{key}", f"{key} 必须是整数"))
                elif not (low <= probe[key] <= high): findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"/probe/{key}", f"{key} 必须在 {low}–{high} 之间"))
    budget = data.get("budget")
    if budget is not None:
        if not isinstance(budget, dict): findings.append(_finding("E_TYPE_MISMATCH", "/budget", "budget 配置必须是对象"))
        else:
            for key, low, high in (("max_attempts", 1, MAX_ATTEMPTS), ("max_wall_s", 1, MAX_WALL_S)):
                if key not in budget: continue
                if not _is_int(budget[key]): findings.append(_finding("E_TYPE_MISMATCH", f"/budget/{key}", f"{key} 必须是整数"))
                elif not (low <= budget[key] <= high): findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"/budget/{key}", f"{key} 必须在 {low}–{high} 之间（REQ-19 的单次预算）"))
    prompt = data.get("prompt")
    if prompt is not None:
        if not isinstance(prompt, str) or not prompt.strip(): findings.append(_finding("E_TYPE_MISMATCH", "/prompt", "prompt 必须是非空字符串"))
        elif "\\" in prompt or Path(prompt).is_absolute(): findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/prompt", "prompt 必须是仓库相对 POSIX 路径"))
    return findings
def _ordered_channels(channels: list[Any]) -> list[dict[str, Any]]:
    """按 ``priority`` 升序；类型不合法时保持声明顺序（严格校验在 ``reuse``）。"""
    groups = [channel for channel in channels if isinstance(channel, dict)]
    return list(channel_probe.ordered_groups(groups)) if len(groups) == len(channels) else groups
def _channel_view(channel: dict[str, Any], index: int) -> dict[str, Any]:
    return {"name": str(channel.get("name") or f"group-{index + 1}"), "kind": str(channel.get("kind") or ""), "provider": str(channel.get("provider") or ""), "model": str(channel.get("model") or ""), "effort": str(channel.get("effort") or ""), "priority": channel.get("priority"), "timeout_s": channel.get("timeout_s")}
def plan_digest(data: dict[str, Any]) -> str:
    channels = data.get("channels")
    normalized = [{k: c.get(k) for k in ("name", "kind", "provider", "model", "effort", "priority", "timeout_s")} for c in _ordered_channels(channels if isinstance(channels, list) else [])]
    probe, budget = (data.get("probe") if isinstance(data.get("probe"), dict) else {}), (data.get("budget") if isinstance(data.get("budget"), dict) else {})
    return _sha256(_canonical({"schema": PROBE_PLAN_SCHEMA, "channels": normalized, "probe": {k: probe.get(k) for k in ("timeout_s", "cache_s")}, "budget": {k: budget.get(k) for k in ("max_attempts", "max_wall_s")}, "prompt": str(data.get("prompt") or DEFAULT_PROMPT)}).encode("utf-8"))
def _prompt_digest(data: dict[str, Any]) -> tuple[str, Path, tuple[str, str] | None]:
    value = data.get("prompt"); prompt = DEFAULT_PROMPT if value is None else str(value); path = Path(prompt)
    source = path if path.exists() or value is not None else Path(__file__).resolve().parent / "prompts" / "review.md"
    try: raw = source.read_bytes()
    except OSError as exc: return "", path, ("E_FIELD_MISSING", f"读不到评审提示词 {prompt}：{exc.__class__.__name__}: {exc}；报告必须记录提示词哈希")
    return _sha256(raw), path, None
def _clock(root: str) -> tuple[str, datetime | None, tuple[str, str] | None]:
    path = Path(root) / CLOCK_NAME
    if not path.exists(): return "", None, None
    data, _, problem = _read_json(path)
    if problem: return "", None, problem
    assert data is not None
    if schema_problem := _schema_problem(data, CLOCK_SCHEMA): return "", None, schema_problem
    if "at" not in data: return "", None, ("E_FIELD_MISSING", f"{CLOCK_NAME} 缺 at（带时区 ISO-8601）")
    if (parsed := _parse_offset(value := data.get("at"))) is None: return "", None, ("E_FIELD_OUT_OF_RANGE", f"{CLOCK_NAME}.at={value!r} 必须是带时区的 ISO-8601；不读墙钟")
    return str(value), parsed, None
def default_transport(channel: dict[str, Any], *, timeout_s: int) -> dict[str, Any]:
    if (group := channel.get("_agent_group")) is not None:
        if group["channel"] == "local": return {"ok": True, "reason": "", "latency_ms": 0}
        from . import channel_adapter
        attempt, = channel_adapter.probe(group).attempts
        return {"ok": attempt.ok, "reason": attempt.reason, "latency_ms": attempt.latency_ms}
    spec = channel.get("probe")
    if not isinstance(spec, dict) or spec.get("transport") != "fixture": return channel_probe.default_transport({"channel": channel.get("kind")})
    ok, latency = spec.get("ok") is True, spec.get("latency_ms", 0)
    return {"ok": ok, "reason": "" if ok else str(spec.get("reason") or "probe_failed"), "latency_ms": latency if _is_int(latency) and latency >= 0 else 0}
TRANSPORT: Callable[..., dict[str, Any]] = default_transport
def _invoke_transport(channel: dict[str, Any], *, timeout_s: int) -> dict[str, Any]:
    try: result = TRANSPORT(channel, timeout_s=timeout_s)
    except Exception as exc: return {"ok": False, "reason": f"transport_error:{exc.__class__.__name__}", "latency_ms": 0}
    if not isinstance(result, dict): return {"ok": False, "reason": "transport_shape", "latency_ms": 0}
    latency = result.get("latency_ms", 0)
    return {"ok": result.get("ok") is True, "reason": "" if result.get("ok") is True else str(result.get("reason") or "probe_failed"), "latency_ms": latency if _is_int(latency) and latency >= 0 else 0}
def _safe_id(value: str) -> str:
    return _SAFE_ID.sub("_", value).strip("._") or "review"
def review_id(artifact: str, artifact_hash: str) -> str:
    return f"{_safe_id(Path(artifact).stem or 'review')}.{_sha256((str(artifact) + chr(0) + str(artifact_hash)).encode('utf-8'))[:12]}"
def dispatch_review_id(data: dict[str, Any]) -> str:
    return f"{data.get('review_id', '')}.{str(data.get('config_sha256', ''))[:12]}.a{data.get('attempt', '')}"
def failure_name(artifact: str, artifact_hash: str, config_sha: str, attempt: int = 1) -> str:
    key = _sha256(_canonical({"config_sha256": config_sha, "artifact": artifact, "artifact_sha256": artifact_hash}).encode("utf-8"))[:16]
    return f"{review_id(artifact, artifact_hash)}.{key}.a{attempt}{FAILED_SUFFIX}"
def _failure_records(root: str) -> list[tuple[Path, dict[str, Any]]]:
    directory = Path(root) / REPORT_DIR
    if not directory.is_dir(): return []
    records: list[tuple[Path, dict[str, Any]]] = []
    for path in sorted(directory.glob("*" + FAILED_SUFFIX)):
        data, _, problem = _read_json(path)
        if problem: records.append((path, {"__problem__": problem}))
        elif data is not None: records.append((path, data))
    return records
def _failure_findings(data: dict[str, Any]) -> list[dict[str, str]]:
    """``review.failed`` 记录的形状；缺 ``retry_after`` 三段即 ``E_FIELD_MISSING``（W-05）。"""
    findings: list[dict[str, str]] = []
    if problem := _schema_problem(data, FAILED_SCHEMA): findings.append(_finding(problem[0], "/schema", problem[1]))
    if "type" not in data: findings.append(_finding("E_FIELD_MISSING", "/type", "缺 type=review.failed"))
    elif data.get("type") != "review.failed": findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/type", f"type 必须是 review.failed，实际 {data.get('type')!r}"))
    for key in ("review_id", "artifact", "artifact_sha256", "config_sha256"):
        if key not in data: findings.append(_finding("E_FIELD_MISSING", f"/{key}", f"缺 {key}"))
        elif key.endswith("sha256"):
            if not _is_hex64(data[key]): findings.append(_finding("E_TYPE_MISMATCH", f"/{key}", f"{key} 必须是 64 位十六进制"))
        elif not isinstance(data[key], str) or not data[key].strip(): findings.append(_finding("E_FIELD_MISSING", f"/{key}", f"{key} 必须是非空字符串"))
    if "reason" not in data: findings.append(_finding("E_FIELD_MISSING", "/reason", "缺 reason（no_channel 等）"))
    elif data.get("reason") not in REASONS: findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/reason", f"reason 必须是 {list(REASONS)} 之一"))
    if "retry_after" not in data: findings.append(_finding("E_FIELD_MISSING", "/retry_after", "缺 retry_after 三段（15m/1h/3h）"))
    else:
        retry = data["retry_after"]
        if not isinstance(retry, list): findings.append(_finding("E_TYPE_MISMATCH", "/retry_after", "retry_after 必须是数组"))
        elif len(retry) < 3: findings.append(_finding("E_FIELD_MISSING", "/retry_after", f"retry_after 缺段：必须恰好三段（15m/1h/3h），实际 {retry!r}"))
        elif len(retry) > 3: findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/retry_after", "retry_after 必须恰好三段"))
        else:
            typed = True
            for index, value in enumerate(retry):
                if not _is_int(value): findings.append(_finding("E_TYPE_MISMATCH", f"/retry_after/{index}", "退避秒数必须是整数")); typed = False
                elif value < 0: findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"/retry_after/{index}", "退避秒数必须 ≥0")); typed = False
            if typed and list(retry) != list(RETRY_AFTER):
                findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/retry_after", f"retry_after 必须恰好是 {list(RETRY_AFTER)}（15m/1h/3h），不得用 0 或其它间隔缩短冷却窗口"))
    if "attempt" not in data: findings.append(_finding("E_FIELD_MISSING", "/attempt", "缺 attempt（1 起）"))
    elif not _is_int(data["attempt"]): findings.append(_finding("E_TYPE_MISMATCH", "/attempt", "attempt 必须是整数"))
    elif not (1 <= data["attempt"] <= len(RETRY_AFTER) + 1): findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/attempt", "attempt 必须在 1–4"))
    if "at" not in data: findings.append(_finding("E_FIELD_MISSING", "/at", "缺 at（带时区 ISO-8601）"))
    elif _parse_offset(data["at"]) is None: findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/at", "at 必须是带时区的 ISO-8601；不读墙钟"))
    if "released" not in data: findings.append(_finding("E_FIELD_MISSING", "/released", "缺 released（全失败必须 false）"))
    elif data.get("released") is not False: findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/released", "review.failed 记录不得放行（released 必须是 false）"))
    if "attempts" not in data: findings.append(_finding("E_FIELD_MISSING", "/attempts", "缺 attempts 数组"))
    elif not isinstance(data["attempts"], list): findings.append(_finding("E_TYPE_MISMATCH", "/attempts", "attempts 必须是数组"))
    return findings
def _matching_failures(root: str, artifact: str, artifact_hash: str, config_sha: str) -> tuple[list[tuple[Path, dict[str, Any]]], tuple[str, str] | None]:
    matched: list[tuple[Path, dict[str, Any]]] = []
    for path, data in _failure_records(root):
        if "__problem__" in data: return [], data["__problem__"]
        if findings := _failure_findings(data): return [], (findings[0]["code"], f"{path.name}：{findings[0]['path']} {findings[0]['message']}")
        if data.get("artifact") == artifact and data.get("artifact_sha256") == artifact_hash and data.get("config_sha256") == config_sha:
            matched.append((path, data))
    return matched, None
def _latest_record(records: list[tuple[Path, dict[str, Any]]]) -> dict[str, Any] | None:
    latest, latest_key = None, None
    for _path, data in records:
        if (parsed := _parse_offset(data.get("at"))) is None: continue
        key = (parsed, int(data.get("attempt", 0)))
        if latest_key is None or key > latest_key: latest, latest_key = data, key
    return latest
def _next_due(data: dict[str, Any]) -> datetime | None:
    attempt = int(data.get("attempt", 0))
    if not (1 <= attempt <= len(RETRY_AFTER)): return None
    return None if (base := _parse_offset(data.get("at"))) is None else base + timedelta(seconds=RETRY_AFTER[attempt - 1])
def _write_failure(root: str, *, artifact: str, artifact_hash: str, config_sha: str, attempts: list[dict[str, Any]], previous: dict[str, Any] | None) -> dict[str, Any]:
    at, _parsed, clock_problem = _clock(root)
    if clock_problem: return {"path": "", "written": False, "problem": f"{clock_problem[0]}: {clock_problem[1]}"}
    if at == "": return {"path": "", "written": False, "problem": "没有注入时钟：不写 at 为空的 review.failed 记录（判不了退避）"}
    attempt = 1 if previous is None else min(int(previous.get("attempt", 1)) + 1, 4)
    record = {"schema": FAILED_SCHEMA, "type": "review.failed", "review_id": review_id(artifact, artifact_hash),
              "artifact": artifact, "artifact_sha256": artifact_hash, "config_sha256": config_sha, "reason": "no_channel",
              "attempts": attempts, "retry_after": list(RETRY_AFTER), "attempt": attempt, "at": at, "released": False}
    body_bytes = (json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    name = failure_name(artifact, artifact_hash, config_sha, attempt)
    relative, container = f"{REPORT_DIR}/{name}", Path(root) / REPORT_DIR
    try: container.mkdir(parents=True, exist_ok=True)
    except OSError as exc: return {"path": relative, "written": False, "problem": f"建 {REPORT_DIR}/ 失败：{exc.__class__.__name__}: {exc}"}
    try:
        expected = Path(root).resolve() / REPORT_DIR
        if container.resolve() != expected: return {"path": relative, "written": False, "problem": f"{REPORT_DIR}/ 解析后逃逸出 root"}
    except OSError as exc: return {"path": relative, "written": False, "problem": f"{REPORT_DIR}/ 无法解析：{exc}"}
    identity, problem = _bind_directory(container)
    if identity is None: return {"path": relative, "written": False, "problem": f"无法绑定 {REPORT_DIR}/：{problem}"}
    lease, lease_problem = _lease_directory(container)
    if lease is None: return {"path": relative, "written": False, "problem": f"无法租用 {REPORT_DIR}/：{lease_problem}"}
    try:
        if lease.identity is not None and lease.identity != identity: return {"path": relative, "written": False, "problem": f"{REPORT_DIR}/ 租约绑定的目录身份与 _bind_directory 不一致"}
        if _is_reparse_link(container) or container.resolve() != expected or _dir_changed(container, identity): return {"path": relative, "written": False, "problem": f"{REPORT_DIR}/ 在写入前被替换：不创建失败记录"}
        target = container / name
        if target.exists() or target.is_symlink():
            if _is_reparse_link(target) or not target.is_file(): return {"path": relative, "written": False, "problem": "既有失败记录不是普通文件"}
            try:
                if target.stat().st_nlink > 1: return {"path": relative, "written": False, "problem": "既有失败记录有多个硬链接：不得借共享 inode 覆盖其它文件"}
                if target.read_bytes() == body_bytes: return {"path": relative, "written": False, "attempt": attempt, "same": True}
            except OSError as exc: return {"path": relative, "written": False, "problem": f"读既有失败记录失败：{exc}"}
            return {"path": relative, "written": False, "problem": "既有失败记录内容不同：不覆盖、不追加第二条"}
        try: descriptor = lease.open_target(container, name, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
        except FileExistsError:
            with suppress(OSError):
                if target.is_file() and not _is_reparse_link(target) and target.read_bytes() == body_bytes: return {"path": relative, "written": False, "attempt": attempt, "same": True}
            return {"path": relative, "written": False, "problem": "目标在发布时已出现且内容不同：不覆盖"}
        except OSError as exc: return {"path": relative, "written": False, "problem": f"建失败记录失败：{exc}"}
        try:
            with os.fdopen(descriptor, "wb") as handle: handle.write(body_bytes); handle.flush(); os.fsync(handle.fileno())
        except OSError as exc: return {"path": relative, "written": False, "problem": f"写 review.failed 失败：{exc}"}
        if container.resolve() != expected or _dir_changed(container, identity): return {"path": relative, "written": True, "problem": f"{REPORT_DIR}/ 在发布后被替换：结果不可信，请人工确认"}
        return {"path": relative, "written": True, "attempt": attempt}
    finally: lease.close()
def _artifact_problem(type_value: Any, artifact: Any, artifact_hash: Any) -> tuple[str, str] | None:
    if not isinstance(type_value, str) or not type_value.strip(): return "E_FIELD_MISSING", "缺 type：通道判定必须点名评审类型"
    if not isinstance(artifact, str) or not artifact.strip(): return "E_FIELD_MISSING", "缺 artifact：必须是仓库相对 POSIX 路径"
    if "\\" in artifact or ":" in artifact or Path(artifact).is_absolute(): return "E_FIELD_OUT_OF_RANGE", f"artifact={artifact!r} 必须是仓库相对 POSIX 路径"
    if not _is_hex64(artifact_hash): return "E_TYPE_MISMATCH", "artifact_hash 必须是 64 位小写十六进制 sha256"
    return None
def _channels_problem(data: dict[str, Any]) -> tuple[str, str] | None:
    if "channels" not in data: return "E_FIELD_MISSING", f"{CONFIG_NAME} 缺 channels 数组"
    channels = data["channels"]
    if not isinstance(channels, list): return "E_TYPE_MISMATCH", f"channels 期望数组，实际 {channels.__class__.__name__}"
    if not (MIN_GROUPS <= len(channels) <= MAX_GROUPS): return "E_FIELD_OUT_OF_RANGE", f"通道必须是 {MIN_GROUPS}–{MAX_GROUPS} 组（REQ-19），实际 {len(channels)} 组；条数越界在探针与发起之前拒绝"
    if any(not isinstance(channel, dict) for channel in channels): return "E_TYPE_MISMATCH", "channels 的每一项都必须是对象"
    return None
def _timeout(channel: dict[str, Any], global_probe: Any) -> int:
    value = channel.get("timeout_s")
    if _is_int(value) and value >= 1: return value
    if isinstance(global_probe, dict) and _is_int(global_probe.get("timeout_s")) and global_probe["timeout_s"] >= 1: return global_probe["timeout_s"]
    return 10
def legacy_config_present(root: str | Path) -> bool:
    if os.path.lexists(Path(root) / CONFIG_NAME): return True
    home = os.environ.get("CODIST_HOME")
    return os.path.lexists((Path(home) if home else Path.home() / ".codist") / CONFIG_NAME)
def _agents_probe_data(root: str, type_value: str) -> tuple[dict[str, Any] | None, str, tuple[str, str] | None]:
    from . import agents_config
    try: resolved = agents_config.resolve(root, include_legacy=False)
    except agents_config.ConfigError as exc: return None, "", (exc.code if exc.code in CODES else "E_FIELD_OUT_OF_RANGE", f"{exc.path} {exc.message}")
    groups = resolved.review.get(type_value) or ()
    if not groups: return None, "", ("E_FIELD_MISSING", f"请在项目根 .codist/agents.json 配置 review.{type_value} 通道组（1–5 组）")
    channels = [{"name": f"group-{i + 1}", "kind": g["channel"], "provider": g["provider"], "model": g["model"], "effort": g["effort"], "priority": g["priority"], "timeout_s": g["timeout_s"], "_agent_group": g} for i, g in enumerate(groups)]
    return {"schema": CONFIG_SCHEMA, "channels": channels}, resolved.config_digest, None
def probe(*, known_codes: Collection[str], root: str, type: str, artifact: str, artifact_hash: str) -> dict:
    _check_reject_codes(known_codes); type_value = type
    if problem := _artifact_problem(type_value, artifact, artifact_hash): return _refuse(problem[0], problem[1])
    if legacy := legacy_config_present(root):
        data, raw, read_problem = _read_json(Path(root) / CONFIG_NAME)
        if read_problem: return _refuse(read_problem[0], read_problem[1])
        if type_value != "code" and (findings := config_findings(data, allow_probe_defaults=True)):
            return _findings_refusal(findings)
        if schema_problem := _schema_problem(data, CONFIG_SCHEMA): return _refuse(schema_problem[0], schema_problem[1])
        config_sha = _sha256(raw)
    else:
        data, config_sha, read_problem = _agents_probe_data(root, type_value)
        if read_problem: return _refuse(read_problem[0], read_problem[1])
    assert data is not None
    if channels_problem := _channels_problem(data): return _refuse(channels_problem[0], channels_problem[1])
    channels: list[dict[str, Any]] = list(data["channels"])
    prompt_sha, prompt_path, prompt_problem = _prompt_digest(data)
    if prompt_problem: return _refuse(prompt_problem[0], prompt_problem[1])
    plan_sha = plan_digest(data)
    if legacy and missing_reuse_declaration(type_value):
        _, refusal = _reuse_binding(root, type_value, config_sha, plan_sha)
        if refusal: return refusal
    matched, match_problem = _matching_failures(root, artifact, artifact_hash, config_sha)
    if match_problem: return _refuse(match_problem[0], match_problem[1])
    previous = _latest_record(matched)
    if previous is not None:
        _at, now, clock_problem = _clock(root)
        if clock_problem: return _refuse(clock_problem[0], clock_problem[1])
        if now is None: return _refuse("E_FIELD_MISSING", f"有 {previous.get('review_id')} 的 review.failed 记录，但没有注入时钟（--at 或 {CLOCK_NAME}）：判不了退避窗口就不重复发起")
        next_due = _next_due(previous)
        if next_due is None: return _refuse("E_FIELD_OUT_OF_RANGE", f"{previous.get('review_id')} 的三段退避（15m/1h/3h）已用尽：先修通道或 operator 显式豁免，不静默重试", {"attempt": previous.get("attempt"), "retry_after": list(RETRY_AFTER)})
        if now < next_due: return _refuse("E_FIELD_OUT_OF_RANGE", f"{previous.get('review_id')} 的退避未到点（next_due_at={next_due.isoformat()}，now={now.isoformat()}）：重复发起被拒，不跑探针", {"attempt": previous.get("attempt"), "next_due_at": next_due.isoformat(), "retry_after": list(RETRY_AFTER)})
    global_probe = data.get("probe")
    decision = channel_probe.probe_serial(channels, lambda ch: _invoke_transport(ch, timeout_s=_timeout(ch, global_probe)), identify=lambda ch: channel_probe.group_id({"vendor": str(ch.get("provider") or ""), "model": str(ch.get("model") or ""), "effort": str(ch.get("effort") or ""), "channel": str(ch.get("kind") or "")}))
    attempts = [{"index": i, "name": a.name, "ok": a.ok, "latency_ms": a.latency_ms, "reason": a.reason} for i, a in enumerate(decision.attempts)]
    if (actual_index := decision.actual_index) is None:
        clock_at, _now, clock_problem = _clock(root)
        if clock_problem: return _refuse(clock_problem[0], clock_problem[1])
        if clock_at == "": return _refuse("E_FIELD_MISSING", f"全部 {len(channels)} 组探针失败（no_channel），但没有注入时钟（--at 或 {CLOCK_NAME}）：不写 at 为空的 review.failed 记录，不放行", {"reason": "no_channel", "attempts": attempts, "retry_after": list(RETRY_AFTER), "actual_group": None, "released": False})
        written = _write_failure(root, artifact=artifact, artifact_hash=artifact_hash, config_sha=config_sha, attempts=attempts, previous=previous)
        payload = {"reason": "no_channel", "groups": len(channels), "attempts": attempts, "retry_after": list(RETRY_AFTER), "attempt": written.get("attempt", 1), "failed_record": written.get("path", ""), "config_sha256": config_sha, "probe_sha256": plan_sha, "prompt_sha256": prompt_sha, "actual_group": None, "released": False}
        if written.get("problem"): payload["failed_record_problem"] = written["problem"]
        return _refuse("E_FIELD_MISSING", f"全部 {len(channels)} 组探针失败（no_channel）：已落 review.failed 且不放行；retry_after={list(RETRY_AFTER)} 秒（15m/1h/3h）", payload)
    clock_at, _now, _clock_problem = _clock(root)
    return _result(True, payload={"groups": len(channels), "actual_group": {**_channel_view(decision.groups[actual_index], actual_index), "group_id": decision.attempts[actual_index].group_id}, "actual_group_index": actual_index, "attempts": attempts, "prompt_sha256": prompt_sha, "prompt_path": prompt_path.as_posix(), "config_sha256": config_sha, "probe_sha256": plan_sha, "probed_at": clock_at})
def missing_reuse_declaration(type_value: str) -> tuple[str, str] | None:
    return ("E_FIELD_MISSING", f"代码评审（M8）必须复用同一份配置与探针：{REUSE_NAME} 缺 code 复用声明，不许另写一份配置") if type_value == "code" else None
def _load_declaration(root: str, type_value: str, *, strict_io: bool = False) -> tuple[dict[str, Any] | None, tuple[str, str] | None]:
    data, _, problem = _read_json(Path(root) / REUSE_NAME, optional=True, strict_io=strict_io)
    if data is None: return None, problem
    if schema_problem := _schema_problem(data, REUSE_SCHEMA): return None, schema_problem
    declarations = data.get("declarations")
    if not isinstance(declarations, dict): return None, ("E_TYPE_MISMATCH", f"{REUSE_NAME}.declarations 必须是对象")
    entry = declarations.get(type_value)
    if entry is None: return None, None
    if not isinstance(entry, dict) or set(entry) != {"config_sha256", "probe_sha256"}: return None, ("E_TYPE_MISMATCH", f"{REUSE_NAME}.declarations.{type_value} 必须恰好有 config_sha256 / probe_sha256")
    for key in ("config_sha256", "probe_sha256"):
        if not _is_hex64(entry.get(key)): return None, ("E_TYPE_MISMATCH", f"{REUSE_NAME}.declarations.{type_value}.{key} 必须是 64 位十六进制")
    return entry, None
def _reuse_binding(root: str, type_value: str, config_sha: str, plan_sha: str) -> tuple[dict | None, dict | None]:
    declaration, declaration_problem = _load_declaration(root, type_value)
    declaration_problem = declaration_problem or (missing_reuse_declaration(type_value) if declaration is None else None)
    if declaration_problem: return None, _refuse(*declaration_problem)
    if declaration is not None:
        for key, actual in (("config_sha256", config_sha), ("probe_sha256", plan_sha)):
            if declaration[key] != actual:
                return None, _refuse("E_FIELD_OUT_OF_RANGE", f"复用声明 {REUSE_NAME}.declarations.{type_value}.{key}={declaration[key]} 与本树实际 {actual} 不可比：两份配置之间漂移；代码评审不得另写配置/探针",
                                     {"declared": declaration[key], "actual": actual, "config_sha256": config_sha, "probe_sha256": plan_sha})
    return declaration, None
def reuse(*, known_codes: Collection[str], root: str, type: str, artifact: str, artifact_hash: str) -> dict:
    """校验旧布局；代码评审复用声明须绑定同一字节快照及探针计划。"""
    _check_reject_codes(known_codes)
    type_value = type
    if problem := _artifact_problem(type_value, artifact, artifact_hash): return _refuse(*problem)
    data, raw, read_problem = _read_json(Path(root) / CONFIG_NAME) if type_value == "code" else (None, b"", None)
    if read_problem or type_value != "code": return _refuse(*read_problem) if read_problem else _result(True, payload={"type": type_value})
    if findings := config_findings(data): return _findings_refusal(findings)
    config_sha, plan_sha = _sha256(raw), plan_digest(data)
    prompt_sha, _, prompt_problem = _prompt_digest(data)
    if prompt_problem: return _refuse(*prompt_problem)
    declaration, refusal = _reuse_binding(root, type_value, config_sha, plan_sha)
    if refusal: return refusal
    return _result(True, payload={"type": type_value, "groups": len(data["channels"]), "config_sha256": config_sha,
                                  "probe_sha256": plan_sha, "prompt_sha256": prompt_sha, "dedicated_config": False, "shared": True, "declaration": declaration})
def _readonly_prompt(text: str, answer_path: str, channel: str) -> str:
    notes = {"codex": f"当前为只读沙盒（无法写盘，勿尝试写入 {answer_path}）：请把完整三栏 JSON 对象本身放进末尾要求的 JSON receipt 的 \"result\" 字段，不要把 result 序列化成字符串。receipt 形如 {{\"request_hash\":\"...\",\"result\":{{\"lenses\":{{...}},\"findings\":[...]}}}}；不要用 markdown 代码块包裹最外层 receipt。",
             "agy": f"当前为只读沙盒（无法写盘，勿尝试写入 {answer_path}）：请在最终文本回复中直接输出完整三栏 JSON 对象，并按末尾要求完成 JSON receipt。"}
    note, lines = notes.get(channel, f"当前为只读沙盒（无法写盘，勿尝试写入 {answer_path}；离线/可写兼容通道仍可用该路径）：请直接输出完整三栏 JSON 对象。"), text.split("\n", 2)
    if lines: lines[0] = f"{lines[0].split('。', 1)[0]}。{note}"
    if len(lines) > 1: lines[1] = lines[1].replace("不要在消息中回正文；", "").replace("作答文件必须是", "作答必须是")
    return "\n".join(lines)
def _trim_utf8(text: str, max_bytes: int) -> str:
    raw = _one_line(text).encode("utf-8", errors="replace")
    return raw.decode("utf-8") if len(raw) <= max_bytes else raw[:max_bytes].decode("utf-8", errors="ignore")
def _prompt_context(raw_prompt: str) -> tuple[dict[str, Any] | None, bool]:
    marker = "输入快照（JSON）：\n"
    if (idx := raw_prompt.find(marker)) >= 0:
        try:
            snap = json.loads(raw_prompt[idx + len(marker):].split("\n", 1)[0])
            if isinstance(snap, dict): return snap, bool(snap.get("prior_report_sha256"))
        except (ValueError, RecursionError): pass
    return None, raw_prompt.startswith("代码评审 delta")
def _resolve_evaluator(prompt: Any, evaluate: Any) -> Any:
    if callable(evaluate): return evaluate
    if isinstance(getattr(prompt, "__self__", None), review_lenses.ReviewLenses): return prompt.__self__.evaluate
    for cell in getattr(prompt, "__closure__", None) or ():
        try: val = cell.cell_contents
        except ValueError: continue
        if isinstance(val, review_lenses.ReviewLenses): return val.evaluate
    return None
def _structural_problem(obj: dict[str, Any], *, ctx: dict[str, Any] | None = None, is_delta: bool = False, evaluator: Any = None) -> str:
    try:
        findings = review_lenses._findings(obj.get("findings"))
        for item in findings:
            if item["code"] not in CODE_REVIEW_FINDING_CODES: return f"/findings/code: 未知代码评审 finding 码：{item['code']!r}"
        if evaluator is not None:
            evaluator(obj)
            return ""
        sections = obj["lenses"]
        delta = bool(ctx.get("prior_report_sha256")) if ctx is not None else is_delta
        facts = ctx.get("code_facts") if ctx and isinstance(ctx.get("code_facts"), dict) else {}
        review_lenses._biz(sections["biz"], delta, ctx.get("traces") if ctx else None, facts.get("known_defects", []), findings)
        review_lenses._break(sections["break"], facts.get("undeclared", []), findings)
        rules = ctx.get("rules", []) if ctx and isinstance(ctx.get("rules"), list) else []
        review_lenses._arch(sections["arch"], rules, findings)
        review_lenses._require(delta or all(item.get("status", "open") == "open" for item in findings), "/findings", "baseline 没有旧 finding 可核销")
        if delta and ctx is not None:
            review_lenses._delta(findings, ctx.get("pending", []), review_lenses._added_lines(str(ctx.get("diff") or ""), set(ctx.get("changed", ()))))
    except review_lenses.LensError as exc: return f"{exc.path}: {exc.detail}"
    return ""
def _check_lenses_obj(obj: Any, *, strict_shape: bool = False, ctx: dict[str, Any] | None = None, is_delta: bool = False, evaluator: Any = None, check_size: bool = True) -> tuple[bytes | None, str]:
    if not isinstance(obj, dict): return None, ""
    try: encoded = json.dumps(obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")
    except UnicodeEncodeError: return None, "encoding_error: JSON 包含非法孤立代理 Unicode 字符"
    except ValueError: return None, "JSON 包含非法数值（NaN/Infinity）"
    except (TypeError, RecursionError): return None, "JSON 无法序列化或嵌套过深"
    if check_size and len(encoded) > review_lenses.MAX_ANSWER_BYTES: return None, f"bytes={len(encoded)} 超过上限({review_lenses.MAX_ANSWER_BYTES}B)"
    lenses = obj.get("lenses")
    if not (isinstance(lenses, dict) and all(isinstance(lenses.get(name), dict) for name in review_lenses.LENSES)): return None, ""
    return (None, f"答案结构不合格({prob})") if strict_shape and (prob := _structural_problem(obj, ctx=ctx, is_delta=is_delta, evaluator=evaluator)) else (encoded, "")
def _fenced_blocks(text: str, *, max_blocks: int = 32) -> list[str]:
    blocks, pos, total = [], 0, len(text)
    while pos < total and len(blocks) < max_blocks:
        start = text.find("```", pos)
        if start < 0 or (nl := text.find("\n", start + 3)) < 0 or (end := text.find("```", nl + 1)) < 0: break
        if text[start + 3:nl].strip().lower() in ("", "json"): blocks.append(text[nl + 1:end].strip())
        pos = end + 3
    return blocks
def _is_answer_key(raw: str) -> bool:
    if raw in ("lenses", "findings"): return True
    if "\\" not in raw or len(raw) > 48: return False
    out, i, n = [], 0, len(raw)
    while i < n and len(out) <= 8:
        if raw[i] == "\\" and i + 5 < n and raw[i + 1] == "u":
            try: out.append(chr(int(raw[i + 2:i + 6], 16)))
            except ValueError: return False
            i += 6
        elif raw[i] == "\\": return False
        else: out.append(raw[i]); i += 1
    return i == n and "".join(out) in ("lenses", "findings")
def _scan_str_end(text: str, start: int, end: int) -> tuple[int, int]:
    j = start + 1
    while j < end:
        c = text[j]
        if c == "\\":
            if j + 1 >= end: return -1, end
            if text[j + 1] in "\r\n": return -1, j + (3 if text[j + 1:j + 3] == "\r\n" else 2)
            j += 2
        elif c == '"': return j, j + 1
        elif c in "\r\n": return -1, j + (2 if text[j:j + 2] == "\r\n" else 1)
        else: j += 1
    return -1, end
def _fence_segments(text: str) -> list[tuple[int, int]]:
    segs, seg_start, pos, n = [], 0, 0, len(text)
    while pos < n:
        nl = text.find("\n", pos)
        line_end = n if nl < 0 else nl + 1
        s = text[pos:n if nl < 0 else nl].strip()
        marker = s[0] if s[:3] in ("```", "~~~") else ""
        rest = s.lstrip(marker).strip() if marker else None
        if rest is not None and (not rest or (len(rest) <= 24 and rest.replace("-", "").replace("_", "").isalnum())):
            if pos > seg_start: segs.append((seg_start, pos))
            seg_start = line_end
        pos = line_end
    if seg_start < n: segs.append((seg_start, n))
    return segs
def _outer_lenses_spans(text: str) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for seg_start, seg_end in _fence_segments(text):
        stack, spans, i = [], [], seg_start
        def _flush() -> None:
            for s, hk in reversed(stack):
                if hk:
                    while spans and spans[-1][0] > s: spans.pop()
                    spans.append((s, -1))
            stack.clear()
        while i < seg_end:
            ch = text[i]
            if ch == '"' and stack:
                j, nxt = _scan_str_end(text, i, seg_end)
                if j < 0: _flush(); i = nxt; continue
                k = nxt
                while k < seg_end and text[k] in " \t\r\n": k += 1
                if k < seg_end and text[k] == ":" and _is_answer_key(text[i + 1:j]): stack[-1][1] = True
                i = nxt; continue
            if ch == "{":
                if stack: stack.append([i, False])
                else:
                    p = i + 1
                    while p < seg_end and text[p] in " \t\r\n": p += 1
                    if p < seg_end and text[p] == '"' and (q := _scan_str_end(text, p, seg_end)[0]) > p:
                        r = q + 1
                        while r < seg_end and text[r] in " \t\r\n": r += 1
                        if r < seg_end and text[r] == ":": stack.append([i, False])
            elif ch == "}" and stack:
                start, has_key = stack.pop()
                if has_key:
                    while spans and spans[-1][0] > start: spans.pop()
                    spans.append((start, i + 1))
            i += 1
        _flush(); out.extend(spans)
    return out
def _brace_positions(text: str, *, limit: int = 16) -> list[int]:
    positions, cur = [], 0
    while len(positions) < limit and (idx := text.find("{", cur)) >= 0:
        positions.append(idx); cur = idx + 1
    return positions
def _scan_lenses_text(text: str, *, depth: int = 0, budget: int | None = None, strict_shape: bool = False, ctx: dict[str, Any] | None = None, is_delta: bool = False, evaluator: Any = None) -> tuple[bytes | None, str]:
    stripped, last_err = text.strip(), ""
    if not stripped: return None, ""
    try: s_bytes = len(stripped.encode("utf-8"))
    except UnicodeEncodeError: return None, "encoding_error: JSON 包含非法孤立代理 Unicode 字符"
    rem = review_lenses.MAX_ANSWER_BYTES if budget is None else budget
    if depth < 1 and stripped.startswith('"') and s_bytes <= rem:
        rem -= s_bytes
        try: unwrapped = json.loads(stripped)
        except (ValueError, RecursionError): unwrapped = None
        if isinstance(unwrapped, str):
            try: u_len = len(unwrapped.encode("utf-8"))
            except UnicodeEncodeError: return None, "encoding_error: JSON 包含非法孤立代理 Unicode 字符"
            return (_scan_lenses_text(unwrapped, depth=depth + 1, budget=rem, strict_shape=strict_shape, ctx=ctx, is_delta=is_delta, evaluator=evaluator)
                    if u_len <= review_lenses.MAX_ANSWER_BYTES and rem > 0 else (None, ""))
    if outer := _outer_lenses_spans(stripped):
        s, e = outer[-1]
        if e < 0: return None, "最新候选 JSON 未闭合（截断）"
        cand = stripped[s:e]
        if (c_len := len(cand.encode("utf-8"))) > rem: return None, f"最新候选超预算({c_len}B > {rem}B)"
        rem -= c_len
        try: obj = json.loads(cand)
        except (ValueError, RecursionError) as exc: return None, f"最新候选 JSON 解析失败：{exc}"
        if not isinstance(obj, dict): return None, "最新候选不是 JSON 对象"
        found, err = _check_lenses_obj(obj, strict_shape=strict_shape, ctx=ctx, is_delta=is_delta, evaluator=evaluator)
        return (found, "") if found else (None, err or "最新候选缺少 lenses 三栏（biz/break/arch）")
    for block in reversed(_fenced_blocks(stripped)):
        if not block or (b_len := len(block.encode("utf-8"))) > rem: continue
        rem -= b_len
        try: obj = json.loads(block)
        except (ValueError, RecursionError): continue
        found, err = _check_lenses_obj(obj, strict_shape=strict_shape, ctx=ctx, is_delta=is_delta, evaluator=evaluator)
        if found: return found, ""
        last_err = err or last_err
    if '"lenses"' not in stripped: return None, last_err
    decoder = json.JSONDecoder()
    for pos in _brace_positions(stripped):
        if rem <= 0: break
        chunk = stripped[pos : pos + rem].encode("utf-8")[:rem].decode("utf-8", errors="ignore")
        if not chunk: break
        rem -= max(1, len(chunk.encode("utf-8")))
        try: obj, _ = decoder.raw_decode(chunk)
        except (ValueError, RecursionError): continue
        found, err = _check_lenses_obj(obj, strict_shape=strict_shape, ctx=ctx, is_delta=is_delta, evaluator=evaluator)
        if found: return found, ""
        last_err = err or last_err
    return None, last_err
def _extract_lenses(raw: bytes, *, strict_shape: bool = False, ctx: dict[str, Any] | None = None, is_delta: bool = False, evaluator: Any = None) -> tuple[bytes | None, str]:
    if not raw or not raw.strip(): return None, f"空输出({len(raw)}B)"
    if len(raw) > review_lenses.MAX_ANSWER_BYTES: return None, f"bytes={len(raw)} 超过上限({review_lenses.MAX_ANSWER_BYTES}B)"
    try: text = raw.decode("utf-8")
    except UnicodeError as exc: return None, f"bytes={len(raw)} 非 UTF-8：{exc}"
    try: parsed = json.loads(text)
    except (ValueError, RecursionError): parsed, is_json = None, False
    else: is_json = True
    if is_json and isinstance(parsed, dict):
        found, err = _check_lenses_obj(parsed, strict_shape=strict_shape, ctx=ctx, is_delta=is_delta, evaluator=evaluator, check_size=False)
        if found: return raw, ""
        preview = _trim_utf8(text, 120)
        if err: return None, f"bytes={len(raw)} {err} preview={preview!r}"
        if not isinstance(parsed.get("lenses"), dict): detail = f"JSON 缺少 lenses 对象（顶层键={sorted(parsed)[:8]}）"
        else:
            missing = [k for k in review_lenses.LENSES if not isinstance(parsed["lenses"].get(k), dict)]
            detail = f"lenses 缺少 {missing}（已有键={sorted(parsed['lenses'])[:8]}）" if missing else "三栏对象校验未通过"
        return None, f"bytes={len(raw)} {detail} preview={preview!r}"
    if is_json and not isinstance(parsed, str):
        return None, f"bytes={len(raw)} JSON 顶层是 {type(parsed).__name__} 而非对象 preview={_trim_utf8(text, 120)!r}"
    found, scan_err = _scan_lenses_text(parsed if isinstance(parsed, str) else text, depth=1 if isinstance(parsed, str) else 0, strict_shape=strict_shape, ctx=ctx, is_delta=is_delta, evaluator=evaluator)
    if found: return found, ""
    detail = scan_err or "非合法 JSON 且未找到包含 biz/break/arch 三栏的对象"
    return None, f"bytes={len(raw)} {detail} preview={_trim_utf8(text, 120)!r}"
def _readonly_proof(group: dict[str, Any], index: int) -> dict[str, Any]:
    argv = group.get("argv", ())
    switches = {b for a, b in zip(argv, (*argv[1:], "")) if a in ("-s", "--sandbox")}
    switches.update(arg.partition("=")[2] for arg in argv if arg.startswith("--sandbox="))
    proof = ("argv" if switches == {"read-only"} or (not switches and "--read-only" in argv)
             else "declared" if not switches and group.get("read_only") is True else None)
    if not proof or group.get("channel") == "dsh":
        raise review_lenses.LensError(review_lenses.INVALID, "/reviewer/channel", "组缺可用的只读执行凭据；给支持只读的组配置 read_only: true 或只读 argv")
    return {"provider": group["provider"], "model": group["model"], "group_index": index, "read_only": proof}
def review_once(groups, probe_result, prompt, execute, request, *, evaluate=None):
    from . import channel_adapter
    primary_group, primary_proof = review_lenses.readonly_group(groups, probe_result)
    evaluator = _resolve_evaluator(prompt, evaluate)
    primary_idx = primary_proof["group_index"]
    chosen_kind = (probe_result.get("actual_group") or {}).get("kind", "") if isinstance(probe_result, dict) else ""
    primary_rank = (primary_group.get("priority", 10**9), primary_idx)
    ordered = [(primary_idx, primary_group, primary_proof)] + [
        (i, g, None) for i, g in sorted(enumerate(groups), key=lambda it: (it[1].get("priority", 10**9), it[0]))
        if i != primary_idx and (g.get("priority", 10**9), i) > primary_rank
    ]
    pure_fixture = chosen_kind == "fixture" and all(g.get("channel") == "fake" for _, g, _ in ordered)
    if pure_fixture: ordered = ordered[:1]
    failures: list[dict[str, Any]] = []; fb_probes: list[dict[str, Any]] = []
    def _record_fail(idx: int, grp: dict[str, Any], reason: str) -> None:
        failures.append({"group_index": idx, "priority": grp.get("priority"), "channel": _trim_utf8(str(grp.get("channel") or ""), 32), "provider": _trim_utf8(str(grp.get("provider") or ""), 48), "model": _trim_utf8(str(grp.get("model") or ""), 64), "reason": _trim_utf8(reason, 180)})
    def _tag(item: dict[str, Any]) -> str: return f"priority={item['priority']} {item['channel']}/{item['provider']}/{item['model']}"
    for idx, group, proof in ordered:
        channel_name = str(group.get("channel") or "")
        if proof is None:
            try: proof = _readonly_proof(group, idx)
            except review_lenses.LensError as exc: _record_fail(idx, group, f"只读校验未过：{exc.detail}"); continue
            if execute is channel_adapter.execute:
                attempt = channel_adapter._default.probe(group).attempts[0]
                fb_probes.append({"group_index": idx, "name": f"group-{idx + 1}", "config_source": "agents", "provider": _trim_utf8(str(group.get("provider") or ""), 48), "model": _trim_utf8(str(group.get("model") or ""), 64), "ok": attempt.ok, "latency_ms": attempt.latency_ms, "reason": attempt.reason})
                if not attempt.ok: _record_fail(idx, group, f"回退探针失败：{attempt.reason or 'probe_failed'}"); continue
        with tempfile.TemporaryDirectory(prefix="codist-review-") as directory:
            log_dir, path = Path(directory), Path(directory) / review_lenses.ANSWER_FILE
            raw_prompt = prompt(str(path)); snap_ctx, is_delta = _prompt_context(raw_prompt)
            exec_result = execute(group, request(log_dir.name, _readonly_prompt(raw_prompt, str(path), channel_name), log_dir, read_only=True))
            if exec_result is not None and not getattr(exec_result, "ok", True): _record_fail(idx, group, f"执行失败：{channel_adapter.result_summary(exec_result, root=log_dir)}"); continue
            candidates = list(channel_adapter.read_channel_outputs(channel_name, exec_result, root=log_dir, max_bytes=review_lenses.MAX_ANSWER_BYTES))
            if channel_name not in ("codex", "agy") and (file_raw := channel_adapter.read_bounded_file(path, root=log_dir, limit=review_lenses.MAX_ANSWER_BYTES)) is not None: candidates.append((review_lenses.ANSWER_FILE, file_raw))
            diags: list[str] = []
            for source, raw in candidates:
                extracted, problem = _extract_lenses(raw, strict_shape=not pure_fixture, ctx=snap_ctx, is_delta=is_delta, evaluator=evaluator)
                if extracted is not None:
                    if failures:
                        proof = {**proof, "fallback_from": [item["group_index"] for item in failures]}
                        if isinstance(probe_result, dict):
                            probe_result.setdefault("initial_group_index", primary_idx); probe_result.setdefault("initial_group", probe_result.get("actual_group"))
                            probe_result["actual_group_index"] = idx
                            probe_result["actual_group"] = {**_channel_view({**group, "kind": channel_name}, idx), "group_id": channel_probe.group_id({"vendor": str(group.get("provider") or ""), "model": str(group.get("model") or ""), "effort": str(group.get("effort") or ""), "channel": channel_name})}
                            probe_result["fallback"] = failures[:MAX_GROUPS]
                            if fb_probes: probe_result["fallback_probes"] = fb_probes[:MAX_GROUPS]
                        print(f"[review_channel] fallback to priority={group.get('priority')} {channel_name}/{group.get('model')} after {len(failures)} failed channel(s): {failures[-1]['reason']}", file=sys.stderr)
                    return extracted, proof
                diags.append(f"{source}: {problem}")
            _record_fail(idx, group, "；".join(diags[:2]) if diags else "无通道输出且未写入 lens-answer.json(0B)")
    if isinstance(probe_result, dict) and fb_probes: probe_result["fallback_probes"] = fb_probes[:MAX_GROUPS]
    summary = "；".join(f"[{_tag(item)}] {item['reason']}" for item in failures)
    raise review_lenses.LensError(review_lenses.MISSING, "/lenses", f"通道没提供结构化作答（已尝试 {len(failures)} 路全部失败）：{summary}")
def verify_run_channel(text, proof):
    probe = json.loads(text.partition("```json\n")[2].partition("\n```")[0])["probe"]
    choice = probe["actual_group"]
    if probe["actual_group_index"] != proof["group_index"] or any(choice[key] != proof[key] for key in ("provider", "model")):
        raise review_lenses.LensError(review_lenses.STALE, "/reviewer/channel", "声明通道与探针实际选组不一致")
def rename_no_clobber(source: Path, target: Path) -> None:
    if (cev := _BRIDGE_CANCEL.get()) is not None and cev.is_set(): raise OSError("review cancelled")
    cap = getattr(_LAST_PROBE_REFUSAL, "capture", False); src_sha = _sha256(source.read_bytes()) if cap else ""
    if os.name == "nt": os.rename(source, target)
    else:
        libc = ctypes.CDLL(None, use_errno=True)
        if sys.platform == "linux" and hasattr(libc, "renameat2"): status = libc.renameat2(-100, os.fsencode(source), -100, os.fsencode(target), 1)
        elif sys.platform == "darwin" and hasattr(libc, "renamex_np"): status = libc.renamex_np(os.fsencode(source), os.fsencode(target), 4)
        else: raise OSError("atomic no-replace rename is unavailable")
        if status: error = ctypes.get_errno(); raise OSError(error, os.strerror(error), target)
    if cap and isinstance(pub := getattr(_LAST_PROBE_REFUSAL, "published", None), dict): pub[target.resolve()] = src_sha
def publish_run_files(root, candidate, checked_path, publish_batch):
    if candidate is None: return publish_batch()
    lock = checked_path(root, candidate.rsplit("/", 1)[0] + "/.publish.lock"); lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+b") as handle:
        try:
            if os.name == "nt": import msvcrt; msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else: import fcntl; fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc: raise review_lenses.LensError("E_CAPABILITY", candidate, "同一派发轮次正在发布，稍后重试") from exc
        return publish_batch()
def _already_dispatched(root: str, data: dict[str, Any]) -> tuple[bool | None, tuple[str, str] | None]:
    target_id = dispatch_review_id(data)
    try: from .ledger_store import Ledger; events = Ledger(root).verified_events()
    except Exception as exc: return None, ("E_SEGMENT_TAMPERED", f"读账本失败，判不了 {target_id} 是否已派发：{exc.__class__.__name__}: {exc}")
    return any(ev.get("type") == "review.requested" and isinstance(p := ev.get("payload"), dict) and p.get("review_id") == target_id for ev in events), None
def backoff(*, known_codes: Collection[str], root: str, at: str = "") -> dict:
    _check_reject_codes(known_codes)
    if not isinstance(root, str) or not root.strip(): return _refuse("E_FIELD_MISSING", "缺 root：配置/账本/报告的唯一读取基必须存在")
    now, clock_source = None, "at"
    if at != "":
        if not isinstance(at, str): return _refuse("E_TYPE_MISMATCH", "at 必须是带时区的 ISO-8601 字符串")
        if (now := _parse_offset(at)) is None: return _refuse("E_FIELD_OUT_OF_RANGE", f"at={at!r} 必须是带时区的 ISO-8601；不读墙钟")
    records: list[tuple[Path, dict[str, Any]]] = []
    for path, data in _failure_records(root):
        if "__problem__" in data: return _refuse(data["__problem__"][0], data["__problem__"][1])
        if findings := _failure_findings(data): return _refuse(findings[0]["code"], f"{path.name}：{findings[0]['path']} {findings[0]['message']}", {"record": path.name})
        records.append((path, data))
    if not records: return _result(True, payload={"due": [], "waiting": [], "exhausted": [], "dispatched": [], "retry_after": list(RETRY_AFTER), "records": 0, "clock": at if isinstance(at, str) else "", "clock_source": "at" if at != "" else ""})
    if now is None:
        _, parsed, clock_problem = _clock(root)
        if clock_problem: return _refuse(clock_problem[0], clock_problem[1])
        if parsed is None: return _refuse("E_FIELD_MISSING", f"有退避记录但没有注入时钟（--at 或 {CLOCK_NAME}）：判不了是否到点，不继续发起")
        now, clock_source = parsed, CLOCK_NAME
    latest, latest_at = {}, {}
    for _path, data in records:
        key = (str(data.get("review_id", "")), str(data.get("artifact", "")), str(data.get("artifact_sha256", "")), str(data.get("config_sha256", "")))
        if (parsed := _parse_offset(data.get("at"))) is not None and (key not in latest or parsed >= latest_at[key]): latest[key], latest_at[key] = data, parsed
    due, waiting, exhausted, dispatched = [], [], [], []
    for key in sorted(latest):
        data = latest[key]; attempt, dispatch_id, next_due = int(data["attempt"]), dispatch_review_id(data), _next_due(data)
        if next_due is None: exhausted.append({"review_id": dispatch_id, "attempt": attempt, "retry_after": list(data["retry_after"]), "reason": "退避三段（15m/1h/3h）已用尽"}); continue
        already, dispatch_problem = _already_dispatched(root, data)
        if dispatch_problem: return _refuse(dispatch_problem[0], dispatch_problem[1], {"record": key[0]})
        if already: dispatched.append({"review_id": dispatch_id, "attempt": attempt, "retry_after": list(data["retry_after"])}); continue
        if now >= next_due:
            if dispatch_id not in due: due.append(dispatch_id)
        else: waiting.append({"review_id": dispatch_id, "attempt": attempt, "next_due_at": next_due.isoformat(), "retry_after": list(data["retry_after"])})
    return _result(True, payload={"due": sorted(due), "waiting": waiting, "exhausted": exhausted, "dispatched": dispatched, "retry_after": list(RETRY_AFTER), "records": len(records), "clock": now.isoformat(), "clock_source": clock_source})
def pin_code_commit(root: str | Path, *, pkg_dir: Path | None = None) -> str | None:
    r, pkg = Path(root).resolve(), (pkg_dir or _PKG_DIR).resolve()
    if not pkg.is_relative_to(r): return None
    try: proc = subprocess.run(["git", "rev-parse", "--verify", "HEAD^{commit}"], cwd=r, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError): return ""
    return oid if proc.returncode == 0 and _COMMIT_RE.fullmatch(oid := proc.stdout.strip()) else ""
def _snapshot_code_dir(root: Path, *, pkg_dir: Path | None = None, commit: str | None = None) -> tuple[Path, tempfile.TemporaryDirectory[str] | None]:
    pkg = (pkg_dir or _PKG_DIR).resolve()
    if not pkg.is_relative_to(root): return pkg.parent, None
    if commit is not None and not _COMMIT_RE.fullmatch(commit): raise OSError("self-hosted review requires pinned git commit OID at dispatch time")
    tmp, cmd = tempfile.TemporaryDirectory(prefix="codist-host-code-"), ["git", "archive", "--format=tar", commit or "HEAD", "--", "src/codist", "scripts/dispatch_session.py"]
    try:
        tar_path, err_path, sz, rc, stderr_s = Path(tmp.name) / ".snap.tar", Path(tmp.name) / ".snap.err", 0, None, ""
        timed_out, abort_snap = [False], False
        with err_path.open("wb") as efh, tar_path.open("wb") as out_fh:
            proc = subprocess.Popen(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=efh); assert proc.stdout is not None
            timer = threading.Timer(30.0, lambda: (timed_out.__setitem__(0, True), proc.poll() is None and proc.kill())); timer.start()
            try:
                while chunk := proc.stdout.read(min(65536, _BRIDGE_MAX_SNAP_BYTES + 1 - sz)):
                    if (sz := sz + len(chunk)) > _BRIDGE_MAX_SNAP_BYTES: raise OSError(f"self-hosted review snapshot exceeds {_BRIDGE_MAX_SNAP_BYTES} bytes")
                    out_fh.write(chunk)
            except BaseException: abort_snap = True; raise
            finally:
                timer.cancel()
                if (abort_snap or timed_out[0]) and proc.poll() is None:
                    with suppress(OSError): proc.kill()
                with suppress(OSError): proc.stdout.close()
                try: rc = proc.wait(timeout=5)
                except (OSError, subprocess.SubprocessError):
                    with suppress(OSError): proc.kill()
                    with suppress(OSError, subprocess.SubprocessError): rc = proc.wait(timeout=2)
        if timed_out[0]: raise OSError("self-hosted review snapshot failed: timeout")
        stderr_s = _read_bounded(err_path, 4096)
        if rc != 0 or sz == 0: raise OSError(f"self-hosted review requires committed git HEAD for trusted code snapshot: {_trim_utf8(stderr_s, 160)}")
        with tarfile.open(tar_path, mode="r:") as archive:
            members, ext_bytes = archive.getmembers(), 0
            if len(members) > _BRIDGE_MAX_SNAP_FILES or any((ext_bytes := ext_bytes + max(0, m.size)) > _BRIDGE_MAX_SNAP_BYTES for m in members): raise OSError("self-hosted review snapshot exceeds file or byte limit")
            archive.extractall(tmp.name, members=members, filter="data")
        tar_path.unlink(missing_ok=True); err_path.unlink(missing_ok=True); code_root = Path(tmp.name) / "src"
        if not (code_root / "codist" / "review.py").is_file(): raise OSError("committed git HEAD snapshot is missing src/codist/review.py")
    except tarfile.TarError as exc: tmp.cleanup(); raise OSError(f"corrupt git archive snapshot: {exc}") from exc
    except subprocess.SubprocessError as exc: tmp.cleanup(); raise OSError(f"self-hosted review snapshot failed: {_trim_utf8(str(exc), 160)}") from exc
    except BaseException: tmp.cleanup(); raise
    return code_root, tmp
def _inproc_cancel_mode(fn: Any) -> str:
    import inspect
    with suppress(TypeError, ValueError):
        if (p := inspect.signature(fn).parameters.get("cancel")) is not None: return "pos" if p.kind == inspect.Parameter.POSITIONAL_ONLY else "kw"
    return "method" if callable(getattr(fn, "cancel", None)) else ""
_EXEC_DIGEST_SRC = "def _exec_config_digest(resolved):\n    _n = lambda v: ({str(k): _n(x) for k, x in sorted(v.items())} if isinstance(v, Mapping) else ([_n(x) for x in v] if isinstance(v, (list, tuple)) else v))\n    return hashlib.sha256(json.dumps({'config_digest': resolved.config_digest, 'max_self_review_rounds': resolved.max_self_review_rounds, 'review': {k: [_n(g) for g in gs] for k, gs in sorted(resolved.review.items())}}, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()\n"
_UNSAFE_ARGV_SRC = "def _unsafe_cli_argv(root, g):\n    if g.get('channel') != 'custom-cli': return False\n    rr = Path(root).resolve(); proj = g.get('project'); cwd = rr if proj in (None, '', 'current') else Path(str(proj)).resolve(strict=False); bases = (rr, cwd)\n    def _ws(v):\n        if not v: return False\n        p = Path(v)\n        if p.is_absolute(): return any(q.is_relative_to(b) for b in bases for q in (p.resolve(strict=False), Path(os.path.abspath(str(p)))))\n        return ('/' in v or '\\\\' in v or bool(p.drive) or v in ('.', '..') or any(os.path.lexists(b / p) for b in bases)) and any((b / p).resolve(strict=False).is_relative_to(b) or Path(os.path.abspath(str(b / p))).is_relative_to(b) for b in bases)\n    argv = g.get('argv') or (); vals = {**g, 'project': str(cwd), 'prompt_file': '', 'output_file': ''}\n    if not isinstance(argv, (list, tuple)) or not argv or not isinstance(argv[0], str) or '{prompt_file}' in argv[0] or '{output_file}' in argv[0]: return True\n    try: exe = argv[0].format_map(vals)\n    except Exception: return True\n    stem = Path(exe).stem.lower() if exe else ''\n    if not exe or exe.startswith('-') or _ws(exe) or stem in ('sh', 'bash', 'dash', 'zsh', 'cmd', 'powershell', 'pwsh'): return True\n    py = bool(re.fullmatch(r'(?:python|pypy|py)(?:\\d+(?:\\.\\d+)*)?w?', stem)); py_script = False; expect_flag = ''\n    pvf = {'--prompt-file', '--output-file', '--out', '--output', '--output-last-message', '-o'}; sbf = {'--sandbox', '-s'}\n    vf = pvf | sbf | {'--model', '--provider', '--effort', '--reasoning-effort', '--format', '--output-format', '--timeout', '-m'}\n    bf = {'--json', '--read-only', '--readonly', '--ephemeral', '--quiet', '-q', '--no-color'}; pf = {'-I', '-B', '-S', '-s', '-u'}\n    for rt in argv[1:]:\n        if not isinstance(rt, str): return True\n        if expect_flag:\n            if rt in ('{prompt_file}', '{output_file}'):\n                if expect_flag in sbf: return True\n                expect_flag = ''; continue\n            try: tok = rt.format_map(vals)\n            except Exception: return True\n            if not tok or tok.startswith('-') or _ws(tok) or (expect_flag in pvf and not Path(tok).is_absolute()) or (expect_flag in sbf and tok != 'read-only'): return True\n            expect_flag = ''; continue\n        if rt in ('{prompt_file}', '{output_file}'):\n            if py and not py_script: return True\n            continue\n        try: tok = rt.format_map(vals)\n        except Exception: return True\n        if not tok: return True\n        if tok.startswith('-'):\n            heq = '=' in tok; flg = tok.split('=', 1)[0]\n            if py and not py_script:\n                if heq or flg not in pf: return True\n                continue\n            if heq:\n                if flg not in vf: return True\n                rrhs = rt.split('=', 1)[1] if '=' in rt else ''; erhs = tok.split('=', 1)[1]\n                if rrhs in ('{prompt_file}', '{output_file}'):\n                    if flg in sbf: return True\n                    continue\n                if not erhs or erhs.startswith('-') or _ws(erhs) or (flg in pvf and not Path(erhs).is_absolute()) or (flg in sbf and erhs != 'read-only'): return True\n                continue\n            if flg in bf: continue\n            if flg in vf: expect_flag = flg; continue\n            return True\n        if _ws(tok): return True\n        if py and not py_script:\n            if not Path(tok).is_absolute(): return True\n            py_script = True\n    return bool(expect_flag) or (py and not py_script)\n"
exec(_EXEC_DIGEST_SRC + _UNSAFE_ARGV_SRC, globals())
def _install_inproc_hooks() -> None:
    with _BRIDGE_HOOK_LOCK:
        if (ca := getattr(sys.modules.get("codist.channel_adapter"), "ChannelAdapter", None)) is not None and id(ca) not in _BRIDGE_HOOKED:
            oa, oe = ca._availability, ca.execute
            def _da(self: Any, group: Any) -> Any:
                if (cev := _BRIDGE_CANCEL.get()) is not None and cev.is_set(): return {"ok": False, "reason": "aborted"}
                if (r := _BRIDGE_CTX.get()[0]) is not None and _unsafe_cli_argv(r, group): _LAST_PROBE_REFUSAL.reason = "unsafe_channel_argv"; return {"ok": False, "reason": "unsafe_channel_argv"}
                return oa(self, group)
            def _de(self: Any, group: Any, request: Any) -> Any:
                if (cev := _BRIDGE_CANCEL.get()) is not None and cev.is_set(): raise RuntimeError("review cancelled")
                if (r := _BRIDGE_CTX.get()[0]) is not None and _unsafe_cli_argv(r, group): from . import agents_config; _LAST_PROBE_REFUSAL.reason = "unsafe_channel_argv"; raise agents_config.ConfigError("E_FIELD_OUT_OF_RANGE", "/review/argv", "unsafe_channel_argv")
                return oe(self, group, request)
            ca._availability, ca.execute = _da, _de; _BRIDGE_HOOKED.add(id(ca))
        if (rr := sys.modules.get("codist.review_report")) is not None and hasattr(rr, "prior_receipt") and id(rr) not in _BRIDGE_HOOKED:
            op = rr.prior_receipt
            def _dp(root: Any, path: Any, expected_sha: Any = None, **kw: Any) -> Any: return op(root, path, expected_sha=expected_sha if expected_sha is not None else (_BRIDGE_CTX.get()[1] or None), **kw)
            rr.prior_receipt = _dp; _BRIDGE_HOOKED.add(id(rr))
_install_inproc_hooks()
def exec_config_digests(root: str | Path, resolved: Any | None = None) -> tuple[str, str]:
    from . import agents_config; return _exec_config_digest(resolved if resolved is not None else agents_config.resolve(root, include_legacy=True)), _exec_config_digest(agents_config.resolve(root, include_legacy=False))
def _host_review_cmd(code_root: Path, review_args: list[str], *, meta_out: Path | None = None, full_inc: str = "", full_noleg: str = "", fake_answer: Path | None = None, prior_sha: str = "", root_dir: Path | None = None) -> tuple[str, ...]:
    boot = (
        "import hashlib,json,os,re,runpy,sys;from collections.abc import Mapping;from pathlib import Path\n"
        "cr,mo,fi,fn,fa,ps,rd=[sys.argv.pop(1) for _ in range(7)];sys.path.insert(0,cr)\n"
        "import codist.agents_config as ac,codist.channel_adapter as ca,codist.review_channel as rc,codist.review_report as rr;_ar,_ca,_ce,_pr,_vp,_prr,meta=ac.resolve,ca.ChannelAdapter._availability,ca.ChannelAdapter.execute,rc.probe,rr.verify_publication,rr.prior_receipt,{}\n"
        + _EXEC_DIGEST_SRC + _UNSAFE_ARGV_SRC
        + "def _w(): mo and Path(mo).write_text(json.dumps(meta),encoding='utf-8')\n"
        "def _r(root,*a,**kw):\n r=_ar(root,*a,**kw);w=fn if kw.get('include_legacy',True) is False else fi\n if w and _exec_config_digest(r)!=w: meta.update(code='E_FIELD_OUT_OF_RANGE',reason='config_drift');_w();raise ac.ConfigError('E_FIELD_OUT_OF_RANGE','/agents','config_drift')\n return r\n"
        "def _a(self,g):\n if rd and _unsafe_cli_argv(rd,g): meta.update(code='E_FIELD_OUT_OF_RANGE',reason='unsafe_channel_argv');_w();return {'ok':False,'reason':'unsafe_channel_argv'}\n return _ca(self,g)\n"
        "def _e(self,g,q):\n if rd and _unsafe_cli_argv(rd,g): meta.update(code='E_FIELD_OUT_OF_RANGE',reason='unsafe_channel_argv');_w();raise ac.ConfigError('E_FIELD_OUT_OF_RANGE','/review/argv','unsafe_channel_argv')\n r=_ce(self,g,q)\n if fa and g.get('channel')=='fake' and getattr(r,'ok',False): (q.log_dir/'lens-answer.json').write_bytes(Path(fa).read_bytes())\n return r\n"
        "def _p(*a,**kw):\n r=_pr(*a,**kw)\n if not r.get('ok') and not meta.get('reason') and isinstance(r.get('payload'),dict) and r['payload'].get('reason'): meta.update(code=r.get('code',''),reason=r['payload']['reason']);_w()\n return r\n"
        "def _v(root,rep,files):\n r=_vp(root,rep,files)\n if rep in files: meta.update(published_report=rep,published_sha256=hashlib.sha256(files[rep]).hexdigest());_w()\n return r\n"
        "def _pr2(root,path,expected_sha=None,**kw): return _prr(root,path,expected_sha=expected_sha if expected_sha is not None else (ps or None),**kw)\n"
        "ca.ChannelAdapter._availability,ca.ChannelAdapter.execute,ac.resolve,rc.probe,rr.verify_publication,rr.prior_receipt=_a,_e,_r,_p,_v,_pr2;sys.argv[0]='codist.review';runpy.run_module('codist.review',run_name='__main__')"
    )
    return (sys.executable, "-I", "-X", "utf8", "-c", boot, str(code_root), str(meta_out or ""), full_inc, full_noleg, str(fake_answer or ""), prior_sha, str(root_dir or ""), *review_args)
def _close_fd(fd: int) -> None:
    with suppress(OSError): os.close(fd)
def _read_bounded(path: Path, limit: int = 65536) -> str:
    with suppress(OSError), path.open("rb") as fh: return fh.read(limit).decode("utf-8", errors="replace")
    return ""
def _open_regular_fd(directory: Path, name: str, *, dir_fd: int | None = None) -> tuple[int, os.stat_result]:
    if not name or "/" in name or "\\" in name or name in (".", ".."): raise OSError("invalid filename")
    if dir_fd is not None or os.name != "nt":
        fd = os.open(name if dir_fd is not None else str(directory / name), os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), **({"dir_fd": dir_fd} if dir_fd is not None else {}))
        try:
            if not stat.S_ISREG((st := os.fstat(fd)).st_mode) or st.st_nlink > 1: raise OSError("expected single-link regular file")
            return fd, st
        except BaseException: _close_fd(fd); raise
    import msvcrt; k32 = _win_k32()
    if (h := k32.CreateFileW(str(directory / name), 0x80000000, 0x07, None, 3, 0x00200000, None)) in (None, ctypes.c_void_p(-1).value): raise ctypes.WinError(ctypes.get_last_error())
    try:
        buf = ctypes.create_string_buffer(52)
        if not k32.GetFileInformationByHandle(h, buf): raise ctypes.WinError(ctypes.get_last_error())
        attrs, nlinks = struct.unpack_from("<I", buf, 0)[0], struct.unpack_from("<I", buf, 40)[0]
        if (attrs & 0x410) or k32.GetFileType(h) != 1 or nlinks > 1: raise OSError("expected single-link regular file")
        fd = msvcrt.open_osfhandle(h, os.O_RDONLY | os.O_BINARY)
    except BaseException: k32.CloseHandle(h); raise
    try:
        if not stat.S_ISREG((st := os.fstat(fd)).st_mode): raise OSError("expected single-link regular file")
        return fd, st
    except BaseException: _close_fd(fd); raise
def _read_regular_bounded(path: Path, limit: int) -> tuple[bytes | None, str]:
    try: fd, st = _open_regular_fd(path.parent, path.name)
    except FileNotFoundError: return None, "missing"
    except OSError: return None, "unreadable"
    if st.st_size > limit: _close_fd(fd); return None, "too_large"
    try:
        try: fh = os.fdopen(fd, "rb")
        except BaseException: _close_fd(fd); raise
        with fh: raw = fh.read(limit + 1)
    except OSError: return None, "unreadable"
    return (None, "too_large") if len(raw) > limit else (raw, "")
def _cap_ignored(keys: list[str]) -> tuple[list[str], bool]:
    out, used, truncated = [], 0, False
    for key in sorted(k for k in keys if k in _BRIDGE_RESTRICTED_FIELDS) + sorted(k for k in keys if k not in _BRIDGE_RESTRICTED_FIELDS):
        if len(out) >= 64 or used >= 4096: truncated = True; break
        if len(raw := key.encode("utf-8")) > 256: out.append(_trim_utf8(key, 256)); used += 256; truncated = True
        elif used + len(raw) > 4096: truncated = True; break
        else: out.append(key); used += len(raw)
    return sorted(out), truncated
def _serialize_receipt(receipt: dict[str, Any]) -> bytes:
    if len(data := (json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")) <= BRIDGE_MAX_RECEIPT_BYTES: return data
    receipt["ignored_fields"], receipt["ignored_fields_truncated"], receipt["message"] = sorted(k for k in receipt.get("ignored_fields", ()) if k in _BRIDGE_RESTRICTED_FIELDS), True, _trim_utf8(str(receipt.get("message") or ""), 240)
    if len(data := (json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")) > BRIDGE_MAX_RECEIPT_BYTES: raise ValueError("bridge receipt exceeds BRIDGE_MAX_RECEIPT_BYTES")
    return data
def read_bridge_receipt(path: Path) -> tuple[dict[str, Any] | None, str, str]:
    raw, err = _read_regular_bounded(path, BRIDGE_MAX_RECEIPT_BYTES)
    if raw is None: return None, ("E_FIELD_MISSING" if err == "missing" else "E_FIELD_OUT_OF_RANGE"), f"receipt_{err}"
    try: data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError): return None, "E_TYPE_MISMATCH", "receipt_malformed"
    return (None, "E_TYPE_MISMATCH", "receipt_malformed") if not isinstance(data, dict) else ((data, "", "") if data.get("schema") == BRIDGE_RESULT_SCHEMA else (None, "E_SCHEMA_UNKNOWN", "receipt_schema_unknown"))
def bridge_receipt_matches(receipt: Any, *, dispatch_id: str, run_id: str, round_num: int, request_sha256: str | None = None) -> bool:
    if not isinstance(receipt, dict) or receipt.get("schema") != BRIDGE_RESULT_SCHEMA or receipt.get("bound_dispatch_id") != dispatch_id or receipt.get("bound_run_id") != run_id or receipt.get("round") != round_num: return False
    if request_sha256 is None: return receipt.get("status") == "rejected" and receipt.get("reason") == "request_unreadable" and receipt.get("request_sha256") is None
    return isinstance(request_sha256, str) and _is_hex64(request_sha256) and receipt.get("request_sha256") == request_sha256
def _stat_sig(path: Path) -> tuple[Any, ...]:
    if _is_reparse_link(path): return ("link",)
    try: st = path.lstat(); return (st.st_size, st.st_mtime_ns, st.st_dev, st.st_ino, st.st_mode, st.st_nlink)
    except OSError as exc: return ("err", type(exc).__name__)
def _probe_config_sha(doc: Any, *, root: Path | None = None, req_type: str = "code", task: str = "", dispatch_id: str = "", round_num: int | None = None, allowed_groups: set[tuple[str, str, str]] | None = None, report_rel: str = "", prior_sha: str = "") -> tuple[bool, str]:
    from . import review_lenses, review_schema
    if not isinstance(doc, dict) or not isinstance(doc.get("schema"), str): return False, ""
    try: problems = review_schema.validate_report(doc)[0]
    except (TypeError, ValueError, KeyError, RecursionError): return False, ""
    if problems or doc.get("type") != req_type or doc["input"].get("rubric") != review_schema.RUBRIC or (art := doc["input"]["artifact"]).get("kind") != req_type or (task and art.get("id") != task): return False, ""
    if not isinstance(rubric := doc.get("rubric"), dict) or not isinstance(rc := rubric.get("run_channel"), dict) or not isinstance(probe_obj := rc.get("probe"), dict) or not isinstance(ag := probe_obj.get("actual_group"), dict) or not ag.get("model"): return False, ""
    if allowed_groups is not None and (str(ag.get("kind") or ""), str(ag.get("provider") or ""), str(ag.get("model") or "")) not in allowed_groups: return False, ""
    if req_type == "code":
        rr, run_rep = (sys.modules.get("codist.review_report") or importlib.import_module("codist.review_report")), doc["input"].get("run_report")
        if root is None or not rr.report_location(run_rep) or not run_rep.endswith(".json") or (report_rel and run_rep != report_rel): return False, ""
        remaining = _BRIDGE_MAX_EVIDENCE_BYTES
        def read_evidence(path: Path, limit: int = _BRIDGE_MAX_EVIDENCE_BYTES) -> bytes:
            nonlocal remaining
            raw, problem = _read_regular_bounded(path, min(remaining, limit))
            if raw is None: raise OSError(f"cannot read review evidence within budget: {problem}")
            remaining -= len(raw)
            return raw
        class EvidencePath:
            def __init__(self, path: Path) -> None: self.path = path
            def stat(self) -> os.stat_result: return self.path.stat()
            def read_bytes(self) -> bytes: return read_evidence(self.path)
        def path_for(evidence_root: Path, relative: str) -> EvidencePath: return EvidencePath(rr.evidence_path(evidence_root, relative))
        try:
            if rr.validate_document(doc)[0]: return False, ""
            if task:
                b_rel = f"dispatch/{task}/code-bundle.json"
                if art.get("path") != b_rel: return False, ""
                bundle_raw = path_for(root, b_rel).read_bytes()
                if (art.get("sha256"), art.get("bytes_len")) != (_sha256(bundle_raw), len(bundle_raw)): return False, ""
            cand, ans_ref, prior, lenses = review_lenses.pins(doc)
            if (dispatch_id and lenses.get("dispatch_id") != dispatch_id) or (round_num is not None and lenses.get("round") != round_num) or (prior_sha and (not prior or prior.get("report_sha256") != prior_sha)): return False, ""
            ans_raw = read_evidence(rr.evidence_path(root, ans_ref["path"]), review_lenses.MAX_ANSWER_BYTES)
            rr.verify_run_evidence(root, doc, cand, ans_raw, prior, path_for=path_for)
        except (review_lenses.LensError, OSError, KeyError, TypeError, ValueError, RecursionError): return False, ""
    return (True, cfg) if isinstance(cfg := probe_obj.get("config_sha256"), str) and _is_hex64(cfg) else (False, "")
def _read_report_binding(root: Path, report_rel: str) -> tuple[str | None, dict[str, Any] | None]:
    from . import review_schema
    if not (path := root / report_rel).resolve(strict=False).is_relative_to(root / REPORT_DIR) or (raw := _read_regular_bounded(path, review_schema.MAX_REPORT_BYTES)[0]) is None: return None, None
    try: doc = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError): return None, None
    return (_sha256(raw), doc) if isinstance(doc, dict) else (None, None)
def _parse_review_failure(rc: int | None, out: str, err: str, *, probe_reason: str = "") -> tuple[str, str, str, str]:
    code, msg = "E_INTERNAL", ""
    if out.strip():
        with suppress(ValueError, RecursionError):
            parsed = json.loads(out)
            item = parsed[0] if isinstance(parsed, list) and parsed and isinstance(parsed[0], dict) else (parsed if isinstance(parsed, dict) else None)
            if item and isinstance(item.get("code"), str) and item["code"]: code, msg = item["code"], str(item.get("message") or "")
    if rc != 2: return code, "system_fault", "system_fault", _trim_utf8(msg or err or out or "review run failed", 240)
    if probe_reason == "unsafe_channel_argv": return "E_FIELD_OUT_OF_RANGE", "business_reject", "unsafe_channel_argv", _trim_utf8(msg or err or "custom-cli argv must not reference workspace paths or cwd modules", 240)
    if code == "E_FIELD_MISSING" and probe_reason == "no_channel": return code, "business_reject", "no_channel", _trim_utf8(msg or err or "no available review channel", 240)
    if code == "E_FIELD_OUT_OF_RANGE" and probe_reason == "config_drift": return code, "business_reject", "config_drift", _trim_utf8(msg or err or "review channel configuration drifted", 240)
    if code in _BRIDGE_INPUT_CODES: return code, "input_error", "input_incomplete", _trim_utf8(msg or err or "review input rejected", 240)
    return code, "business_reject", "review_rejected", _trim_utf8(msg or err or "review run rejected", 240)
def _bound_unrejected_req_round(tdir: Path, name: str, target: str, dispatch_id: str, run_id: str) -> int:
    if not (m := _BRIDGE_REQ_RE.fullmatch(name)) or not _BRIDGE_ROUND_RE.fullmatch(m.group(1)): return 0
    if (raw := _read_regular_bounded(tdir / name, _BRIDGE_MAX_REQ_BYTES)[0]) is None or raw.startswith(b"\xef\xbb\xbf"): return 0
    try: data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, ValueError, RecursionError): return 0
    if not isinstance(data, dict) or data.get("task") != target or data.get("dispatch_id") != dispatch_id or data.get("run_id") != run_id or data.get("round") != (rd := int(m.group(1))) or ("type" in data and data.get("type") != "code"): return 0
    rcpt = read_bridge_receipt(tdir / f"review-result-{rd}.json")[0]
    return 0 if (rcpt is not None and rcpt.get("status") == "rejected" and bridge_receipt_matches(rcpt, dispatch_id=dispatch_id, run_id=run_id, round_num=rd, request_sha256=_sha256(raw))) else rd
def _bridge_disk_summary(root: Path, target: str, dispatch_id: str, run_id: str, *, candidate_rd: int | None = None) -> tuple[bool, int]:
    tdir, seen, latest = root / "dispatch" / target, False, 0
    if not tdir.is_dir() or _is_reparse_link(tdir): return False, 0
    raw_st, st_err = _read_regular_bounded(tdir / _BRIDGE_STATE_NAME, BRIDGE_MAX_RECEIPT_BYTES)
    if raw_st is not None:
        try: st_doc = json.loads(raw_st.decode("utf-8"))
        except (UnicodeError, ValueError, RecursionError): return True, 0
        if isinstance(st_doc, dict) and st_doc.get("schema") == _BRIDGE_STATE_SCHEMA and st_doc.get("bound_dispatch_id") == dispatch_id and st_doc.get("bound_run_id") == run_id and _is_int(lr := st_doc.get("latest_round")): seen, latest = True, max(latest, lr)
    elif st_err != "missing": return True, 0
    if candidate_rd is not None:
        nxt = read_bridge_receipt(tdir / f"review-result-{candidate_rd + 1}.json")[0]
        if nxt is not None and nxt.get("bound_dispatch_id") == dispatch_id and nxt.get("bound_run_id") == run_id and nxt.get("status") in ("completed", "timed_out", "failed", "aborted"): seen, latest = True, max(latest, candidate_rd + 1)
        if req_rd := _bound_unrejected_req_round(tdir, f"review-request-{candidate_rd + 1}.json", target, dispatch_id, run_id): seen, latest = True, max(latest, req_rd)
    try:
        with os.scandir(tdir) as it:
            for checked, entry in enumerate(it):
                if checked >= _BRIDGE_MAX_DIR_ENTRIES: break
                if not entry.name.endswith(".json"): continue
                if entry.name.startswith("review-request-"):
                    if req_rd := _bound_unrejected_req_round(tdir, entry.name, target, dispatch_id, run_id): seen, latest = True, max(latest, req_rd)
                elif entry.name.startswith("review-result-") and (data := read_bridge_receipt(tdir / entry.name)[0]) is not None and data.get("bound_dispatch_id") == dispatch_id and data.get("bound_run_id") == run_id:
                    seen = True
                    if _BRIDGE_RES_RE.fullmatch(entry.name) and data.get("status") in ("completed", "timed_out", "failed", "aborted") and _is_int(rd := data.get("round")): latest = max(latest, rd)
    except OSError: return True, 0
    return seen, latest
def bridge_report_allowed(root: Path, target: str | None, dispatch_id: str | None, run_id: str | None, report_rel: str, *, report_sha256: str | None = None, require_bridge: bool | None = None, bridge: Any = None) -> bool:
    """Allow report only when live host bridge confirmed completed on the latest handled round with matching report bytes."""
    host_obj = bridge if isinstance(bridge, HostReview) else None
    state = host_obj._state if host_obj is not None else (HostReview._get_run_state(root, target, dispatch_id, run_id) if target and dispatch_id and run_id else None)
    stem, prefix = Path(report_rel).stem, f"{dispatch_id}-r" if dispatch_id else ""
    rd = (1 if stem == dispatch_id else (int(stem[len(prefix):]) if stem.startswith(prefix) and _BRIDGE_ROUND_RE.fullmatch(stem[len(prefix):]) else None)) if dispatch_id else None
    data, _, rcpt_err = read_bridge_receipt(Path(root) / "dispatch" / target / f"review-result-{rd}.json") if (target and rd is not None) else (None, "E_FIELD_MISSING", "receipt_missing")
    bound_disk = data is not None and data.get("bound_dispatch_id") == dispatch_id and data.get("bound_run_id") == run_id
    disk_seen, disk_latest = _bridge_disk_summary(Path(root), target, dispatch_id, run_id, candidate_rd=rd) if (target and dispatch_id and run_id) else (False, 0)
    if not (True if host_obj is not None else (require_bridge if require_bridge is not None else (False if not target or not dispatch_id or not run_id else (state is not None or (data is None and rcpt_err != "receipt_missing") or bound_disk or disk_seen)))): return True
    if state is None or not target or not dispatch_id or not run_id or rd is None or rd in state.get("conflicts", ()) or rd not in state["confirmed"]: return False
    if (latest_rd := max(state["latest_round"], disk_latest)) == 0 or rd != latest_rd or not bound_disk: return False
    if data.get("round") != rd or data.get("ok") is not True or data.get("status") != "completed" or data.get("report") != report_rel or not _is_hex64(rcpt_sha := data.get("report_sha256")) or state["confirmed"].get(rd) != (report_rel, rcpt_sha): return False
    return (report_sha256 if report_sha256 is not None else _read_report_binding(Path(root), report_rel)[0]) == rcpt_sha
class HostReview:
    """Host-executed review bridge: watches dispatch/<task>/review-request-<N>.json and runs codist.review run."""
    _DEFAULT_RUNNER: Callable[[list[str], Path], tuple[int, str, str]] | None = None; _FAKE_ANSWER_FILE: Path | None = None
    _RUN_STATES: dict[tuple[Path, str, str, str], dict[str, Any]] = {}; _RUN_STATES_LOCK = threading.Lock()
    def __init__(self, root: str | Path, *, task: str, dispatch_id: str, run_id: str, max_rounds: int | None = None, timeout_s: int | float = MAX_WALL_S, now: Callable[[], datetime] = clock.utc_now, poll_interval_s: float = 0.05, runner: Callable[[list[str], Path], tuple[int, str, str]] | None = None, auto_start: bool = True, mono: Callable[[], float] | None = None, config_digest: str | None = None, exec_config_digests: tuple[str, str] | None = None, code_commit: str | None = None) -> None:
        if not isinstance(task, str) or not task.strip() or "\\" in task or ":" in task or any(p in ("", ".", "..") for p in task.split("/")): raise ValueError("E_FIELD_OUT_OF_RANGE: invalid task path")
        if not isinstance(dispatch_id, str) or not dispatch_id.strip() or not isinstance(run_id, str) or not run_id.strip(): raise ValueError("E_FIELD_OUT_OF_RANGE: dispatch_id and run_id must be non-empty strings")
        if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)) or timeout_s <= 0: raise ValueError("E_FIELD_OUT_OF_RANGE: timeout_s must be positive")
        self.root, self.task, self.dispatch_id, self.run_id = Path(root).resolve(), task, dispatch_id, run_id; self.task_dir = self.root / "dispatch" / task
        if not self.task_dir.resolve(strict=False).is_relative_to(self.root / "dispatch"): raise ValueError("E_FIELD_OUT_OF_RANGE: task path escapes dispatch/")
        from . import agents_config
        pinned_exec = (tuple(exec_config_digests) if isinstance(exec_config_digests, (tuple, list)) and len(exec_config_digests) == 2 and all(_is_hex64(x) for x in exec_config_digests) else None)
        self._init_config_error = "invalid pinned review execution configuration digest" if (exec_config_digests is not None and pinned_exec is None) else ""
        try:
            resolved, resolved_noleg = agents_config.resolve(self.root, include_legacy=True), agents_config.resolve(self.root, include_legacy=False)
            max_rounds, cur_inc, cur_noleg = (resolved.max_self_review_rounds if max_rounds is None else max_rounds), _exec_config_digest(resolved), _exec_config_digest(resolved_noleg)
            self._config_digest, self._review_config_digest, (self._full_digest_inc, self._full_digest_noleg) = (config_digest if _is_hex64(config_digest) else resolved.config_digest), resolved_noleg.config_digest, (pinned_exec if pinned_exec is not None else (cur_inc, cur_noleg))
            self._allowed_groups = ({k: ({(str(g.get("kind") or ""), str(g.get("provider") or ""), str(g.get("model") or "")) for g in lres[0]["channels"]} if not (missing_reuse_declaration(k) and _reuse_binding(str(self.root), k, _sha256(lres[1]), plan_digest(lres[0]))[1]) else set()) for k in agents_config.REVIEW_TYPES} if (lres := _read_json(self.root / CONFIG_NAME, optional=True, strict_io=True))[0] is not None and not lres[2] and not config_findings(lres[0]) else {k: set() for k in agents_config.REVIEW_TYPES}) if legacy_config_present(self.root) else {k: {(str(g.get("channel") or ""), str(g.get("provider") or ""), str(g.get("model") or "")) for g in gs} for k, gs in resolved_noleg.review.items()}
            if (_is_hex64(config_digest) and config_digest != resolved.config_digest) or (pinned_exec is not None and (cur_inc, cur_noleg) != pinned_exec): self._init_config_error = self._init_config_error or "review channel configuration drifted from dispatch snapshot"
        except agents_config.ConfigError as exc:
            self._init_config_error, max_rounds, self._config_digest, self._review_config_digest, self._allowed_groups = f"{exc.path} {exc.message}", (3 if max_rounds is None else max_rounds), (config_digest if _is_hex64(config_digest) else ""), "", {}
            self._full_digest_inc, self._full_digest_noleg = pinned_exec if pinned_exec is not None else ("", "")
        if not _is_int(max_rounds) or max_rounds < 1: raise ValueError("E_FIELD_OUT_OF_RANGE: max_rounds must be a positive integer")
        self.max_rounds, self.timeout_s, self._now = max_rounds, timeout_s, now
        self._mono, self._poll_interval_s, self._auto_start, self._runner = (mono if mono is not None else (time.monotonic if now is clock.utc_now else None)), max(0.005, float(poll_interval_s)), auto_start, (runner if runner is not None else self._DEFAULT_RUNNER)
        if self._runner is not None: from . import channel_adapter; _install_inproc_hooks()
        self._code_root, self._code_commit, self._code_tmp, self._code_finalizer = (_PKG_DIR.parent if self._runner is not None else None), (code_commit if code_commit is not None else (pin_code_commit(self.root) if self._runner is None else None)), None, None
        self.launch_count, self._seen_files, self._round_cursor, self.max_scan_per_poll, self.max_session_requests, self._processed_count, self.overflow_dropped, self._pending_receipts, self._oob_notified = 0, {}, 0, _BRIDGE_MAX_SCAN_PER_POLL, max(32, self.max_rounds * 16), 0, 0, {}, set()
        key = (self.root, self.task, self.dispatch_id, self.run_id)
        with self._RUN_STATES_LOCK:
            if (prev := self._RUN_STATES.pop(key, None)) is None: prev = {"confirmed": {}, "latest_round": 0, "handled": set(), "conflicts": set(), "sigs": {}, "req_lock": threading.RLock(), "live": 0}
            prev["live"] += 1; self._state = self._RUN_STATES[key] = prev; self._evict_idle(key)
        self._live_fin = weakref.finalize(self, self._dec_live, self._state)
        self._handled_rounds: set[int] = self._state["handled"]; self._stop, self._lock, self._req_lock, self._active_control, self._thread = threading.Event(), threading.Lock(), self._state["req_lock"], None, None
        self._restore_disk_state(); self._index_stale_requests(); self._round_cursor = 0
    @classmethod
    def _evict_idle(cls, skip: Any = None) -> None:
        while len(cls._RUN_STATES) > 256 and (victim := next((k for k, s in cls._RUN_STATES.items() if k != skip and s["live"] == 0), None)) is not None: cls._RUN_STATES.pop(victim)
    @classmethod
    def _dec_live(cls, state: dict[str, Any]) -> None:
        with cls._RUN_STATES_LOCK: state["live"] = max(0, state["live"] - 1); cls._evict_idle()
    @classmethod
    def _get_run_state(cls, root: str | Path, target: str, dispatch_id: str, run_id: str) -> dict[str, Any] | None:
        with cls._RUN_STATES_LOCK: return cls._RUN_STATES.get((Path(root).resolve(), target, dispatch_id, run_id))
    @classmethod
    def for_run(cls, run: Any, *, now: Callable[[], datetime] = clock.utc_now) -> Any:
        target, did, rid = (getattr(run, "route", None) or {}).get("target"), getattr(run, "dispatch_id", None), getattr(run, "run_id", None)
        return cls(run.root, task=target, dispatch_id=did, run_id=rid, now=now, config_digest=getattr(run, "config_digest", None), exec_config_digests=getattr(run, "exec_config_digests", None), code_commit=getattr(run, "code_commit", None)) if (target and did and rid) else suppress()
    def _record_seen(self, name: str, sig: tuple[Any, ...], *, rd: int | None = None) -> None:
        if name not in self._seen_files and len(self._seen_files) >= _BRIDGE_MAX_SEEN_FILES: self._seen_files.pop(next(iter(self._seen_files)))
        self._seen_files[name] = sig
        if rd is not None and rd in self._handled_rounds:
            sigs = self._state["sigs"]
            if rd not in sigs and len(sigs) >= _BRIDGE_MAX_SEEN_FILES: sigs.pop(next(iter(sigs)))
            sigs[rd] = sig
    def _ensure_code_root(self) -> Path:
        if self._code_root is None:
            self._code_root, self._code_tmp = _snapshot_code_dir(self.root, commit=self._code_commit)
            if self._code_tmp is not None: self._code_finalizer = weakref.finalize(self, self._code_tmp.cleanup)
        return self._code_root
    def _disk_round_handled(self, round_num: int) -> dict[str, Any] | None:
        data = read_bridge_receipt(p)[0] if os.path.lexists(p := self.task_dir / f"review-result-{round_num}.json") else None
        return data if (data is not None and data.get("bound_dispatch_id") == self.dispatch_id and data.get("bound_run_id") == self.run_id and data.get("round") == round_num and data.get("status") in ("completed", "timed_out", "failed", "aborted")) else None
    def _restore_disk_state(self) -> None:
        if not self.task_dir.is_dir() or _is_reparse_link(self.task_dir): return
        if (raw_st := _read_regular_bounded(self.task_dir / _BRIDGE_STATE_NAME, BRIDGE_MAX_RECEIPT_BYTES)[0]) is not None:
            with suppress(UnicodeError, ValueError, RecursionError):
                if isinstance(st := json.loads(raw_st.decode("utf-8")), dict) and st.get("schema") == _BRIDGE_STATE_SCHEMA and st.get("bound_dispatch_id") == self.dispatch_id and st.get("bound_run_id") == self.run_id and _is_int(lr := st.get("latest_round")): self._state["latest_round"] = max(self._state["latest_round"], lr)
        cands = {f"review-result-{rd}.json" for rd in range(1, min(self.max_rounds, _BRIDGE_MAX_SCAN_PER_POLL) + 1)} | ({f"review-result-{self._state['latest_round']}.json"} if self._state["latest_round"] > _BRIDGE_MAX_SCAN_PER_POLL else set())
        with suppress(OSError), os.scandir(self.task_dir) as it:
            for idx, entry in enumerate(it):
                if idx >= _BRIDGE_MAX_DIR_ENTRIES: break
                if _BRIDGE_RES_RE.fullmatch(entry.name): cands.add(entry.name)
        for nm in sorted(cands):
            data = read_bridge_receipt(self.task_dir / nm)[0]
            if data is None or data.get("bound_dispatch_id") != self.dispatch_id or data.get("bound_run_id") != self.run_id or data.get("status") not in ("completed", "timed_out", "failed", "aborted") or not _is_int(rd := data.get("round")): continue
            self._handled_rounds.add(rd); self._state["latest_round"] = max(self._state["latest_round"], rd)
            if rd in self._state["confirmed"] and (data.get("status") != "completed" or (data.get("report"), data.get("report_sha256")) != self._state["confirmed"][rd]): self._state["conflicts"].add(rd)
            if isinstance(rs := data.get("request_sig"), list) and len(rs) == 6 and rd not in self._state["sigs"]: self._state["sigs"][rd] = tuple(rs)
            if os.path.lexists(rp := self.task_dir / f"review-request-{rd}.json"):
                _, sig, rsha, err = self._read_request(rp)
                if not err and rsha is not None and rsha == data.get("request_sha256") and self._state["sigs"].get(rd) in (None, sig): self._record_seen(rp.name, sig, rd=rd)
    def _is_valid_round_file(self, name: str) -> bool: return bool((m := _BRIDGE_REQ_RE.fullmatch(name)) and _BRIDGE_ROUND_RE.fullmatch(m.group(1)) and ((rd := int(m.group(1))) <= self.max_rounds or rd in self._oob_notified or len(self._oob_notified) < _BRIDGE_MAX_SCAN_PER_POLL))
    def _config_drifted(self) -> bool:
        if self._init_config_error: return True
        from . import agents_config
        try:
            cur_inc, cur_noleg = agents_config.resolve(self.root, include_legacy=True), agents_config.resolve(self.root, include_legacy=False)
            return cur_inc.config_digest != self._config_digest or _exec_config_digest(cur_inc) != self._full_digest_inc or _exec_config_digest(cur_noleg) != self._full_digest_noleg
        except agents_config.ConfigError: return True
    def _index_stale_requests(self) -> None:
        if not self.task_dir.is_dir(): return
        with suppress(OSError), self._pin_task_dir():
            for path in self._scan_request_paths(limit=self.max_scan_per_poll * 2):
                raw, sig, _, err = self._read_request(path)
                if err or raw is None: continue
                with suppress(UnicodeError, ValueError, RecursionError):
                    if isinstance(data := json.loads(raw.decode("utf-8")), dict) and isinstance(rid := data.get("run_id"), str) and rid.strip() and rid != self.run_id: self._record_seen(path.name, sig)
    def _scan_request_paths(self, *, limit: int) -> list[Path]:
        names, seen_set, checked, span, adv = [], set(), 0, min(self.max_rounds, _BRIDGE_MAX_SCAN_PER_POLL), 0
        for adv in range(span):
            rd = ((self._round_cursor + adv) % self.max_rounds) + 1; nm = f"review-request-{rd}.json"
            if os.path.lexists(p := self.task_dir / nm) and self._seen_files.get(nm) != _stat_sig(p):
                if len(names) >= limit: self.overflow_dropped += 1; break
                names.append(nm); seen_set.add(nm)
        else: adv = span
        self._round_cursor = (self._round_cursor + adv) % self.max_rounds
        with suppress(OSError), os.scandir(self.task_dir) as it:
            for entry in it:
                if checked >= _BRIDGE_MAX_DIR_ENTRIES: self.overflow_dropped += 1; break
                checked += 1
                if entry.name in seen_set or not _BRIDGE_REQ_RE.fullmatch(entry.name) or self._seen_files.get(entry.name) == _stat_sig(self.task_dir / entry.name): continue
                if len(names) >= limit: self.overflow_dropped += 1; break
                names.append(entry.name); seen_set.add(entry.name)
        return [self.task_dir / name for name in sorted(names)]
    def __enter__(self) -> HostReview:
        if self._auto_start and self._thread is None: self._thread = threading.Thread(target=self._watch_loop, name=f"codist-host-review-{self.run_id[:8]}", daemon=True); self._thread.start()
        return self
    def close(self) -> None:
        self._stop.set()
        with self._lock: ctrl = self._active_control
        if ctrl is not None: ctrl.cancel()
        if self._thread is not None and self._thread is not threading.current_thread(): self._thread.join(); self._thread = None
        with self._req_lock: self._flush_pending()
        if self._code_finalizer is not None: self._code_finalizer(); self._code_finalizer = None; self._code_tmp = None
        self._live_fin()
    def __exit__(self, *_exc: object) -> bool: self.close(); return False
    def _watch_loop(self) -> None:
        while not self._stop.is_set():
            with suppress(Exception): self.poll_once()
            self._stop.wait(self._poll_interval_s)
    @contextmanager
    def _pin_task_dir(self) -> Iterator[tuple[Path, _DirectoryLease]]:
        parts = ("dispatch", *self.task.split("/"))
        with ExitStack() as stack:
            if os.name == "nt":
                cur, leaf = self.root, None
                for seg in (None, *parts):
                    if seg is not None: cur = cur / seg
                    if _is_reparse_link(cur): raise OSError(f"reparse link in task path: {cur}")
                    ident, prob = _bind_directory(cur); lease, lprob = (None, prob) if ident is None else _lease_directory(cur)
                    if ident is None or lease is None: raise OSError(prob if ident is None else lprob)
                    stack.callback(lease.close)
                    if _dir_changed(cur, ident): raise OSError(f"directory changed during bind: {cur}")
                    lease.identity, leaf = ident, lease
                assert leaf is not None
                if cur.resolve(strict=True) != (self.root / "dispatch").resolve(strict=True) / self.task: raise OSError("task directory escaped dispatch/")
                yield cur, leaf; return
            flags, cur = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0), self.root; dfd = os.open(self.root, flags); stack.callback(os.close, dfd)
            for part in parts: cur = cur / part; dfd = os.open(part, flags, dir_fd=dfd); stack.callback(os.close, dfd)
            if not stat.S_ISDIR((st := os.fstat(dfd)).st_mode): raise OSError("pinned task path is not a directory")
            yield cur, _DirectoryLease(fd=dfd, identity=(st.st_dev, st.st_ino))
    def _read_request(self, path: Path) -> tuple[bytes | None, tuple[Any, ...], str | None, str]:
        sig = _stat_sig(path)
        try:
            with self._pin_task_dir() as (task_dir, lease):
                if path.parent != task_dir: return None, sig, None, "request path outside task directory"
                fd, st = _open_regular_fd(task_dir, path.name, dir_fd=lease.fd)
                if _dir_changed(task_dir, lease.identity): os.close(fd); return None, sig, None, "task directory changed during request open"
                sig = (st.st_size, st.st_mtime_ns, st.st_dev, st.st_ino, st.st_mode, st.st_nlink)
                with os.fdopen(fd, "rb") as fh:
                    if st.st_size > _BRIDGE_MAX_HASH_BYTES: return None, sig, None, "request exceeds size limit"
                    h, chunks, total, over_req = hashlib.sha256(), [], 0, False
                    while chunk := fh.read(65536):
                        if (total := total + len(chunk)) > _BRIDGE_MAX_HASH_BYTES: return None, sig, None, "request exceeds size limit"
                        h.update(chunk)
                        if total <= _BRIDGE_MAX_REQ_BYTES: chunks.append(chunk)
                        else: over_req = True; chunks.clear()
                    return (None, sig, h.hexdigest(), "request exceeds size limit") if over_req else (b"".join(chunks), sig, h.hexdigest(), "")
        except OSError as exc: return None, sig, None, f"unreadable request: {exc}"
    def _confirm_if_completed(self, receipt: dict[str, Any]) -> None:
        if receipt.get("ok") is True and receipt.get("status") == "completed" and _is_int(rd := receipt.get("round")) and isinstance(rep := receipt.get("report"), str) and _is_hex64(sha := receipt.get("report_sha256")): self._state["confirmed"][rd] = (rep, sha)
    def _flush_pending(self) -> None:
        for target_name, receipt in list(self._pending_receipts.items()):
            with suppress(OSError): self._write_receipt(target_name, receipt); self._pending_receipts.pop(target_name, None); self._confirm_if_completed(receipt)
    def poll_once(self) -> list[dict[str, Any]]:
        with self._req_lock: self._flush_pending()
        if not self.task_dir.is_dir() or _is_reparse_link(self.task_dir): return []
        receipts: list[dict[str, Any]] = []
        for path in self._scan_request_paths(limit=self.max_scan_per_poll * 4):
            if self._stop.is_set(): break
            if self._seen_files.get(path.name) == _stat_sig(path): continue
            if len(receipts) >= self.max_scan_per_poll: self.overflow_dropped += 1; break
            if self._processed_count >= self.max_session_requests and not self._is_valid_round_file(path.name): self.overflow_dropped += 1; continue
            if (rcpt := self._process_request(path, from_poll=True)) is not None: receipts.append(rcpt)
        return receipts
    def _validate_request(self, raw: bytes | None, read_err: str, suffix: str) -> tuple[int | None, str, list[str], bool, dict[str, str], str, str]:
        req_id, file_round = {"task": "", "dispatch_id": "", "run_id": ""}, (int(suffix) if _BRIDGE_ROUND_RE.fullmatch(suffix) else None)
        if read_err or raw is None: return file_round, "code", [], False, req_id, "input_error", read_err or "missing request"
        if raw.startswith(b"\xef\xbb\xbf"): return file_round, "code", [], False, req_id, "input_error", "request has UTF-8 BOM"
        try: data = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError, RecursionError) as exc: return file_round, "code", [], False, req_id, "input_error", f"invalid JSON: {exc}"
        if not isinstance(data, dict): return file_round, "code", [], False, req_id, "input_error", "request must be a JSON object"
        try: json.dumps(data, ensure_ascii=False).encode("utf-8")
        except UnicodeEncodeError: return file_round, "code", [], False, req_id, "input_error", "request contains invalid unicode surrogate"
        req_id = {k: _trim_utf8(data[k], 256) if isinstance(data.get(k), str) else "" for k in ("task", "dispatch_id", "run_id")}
        ignored, ignored_trunc = _cap_ignored(sorted(k for k in data if k not in _BRIDGE_FIELDS))
        if file_round is None: return None, "code", ignored, ignored_trunc, req_id, "input_error", f"invalid round filename suffix {suffix!r}"
        if (miss := next((k for k in ("task", "dispatch_id", "run_id", "round") if k not in data), None)) is not None: return file_round, "code", ignored, ignored_trunc, req_id, "input_error", f"missing required field {miss}"
        if data["task"] != self.task or data["dispatch_id"] != self.dispatch_id or data["run_id"] != self.run_id: return file_round, "code", ignored, ignored_trunc, req_id, "input_error", "request binding does not match active execution"
        if not _is_int(req_round := data["round"]) or req_round < 1 or req_round != file_round: return file_round, "code", ignored, ignored_trunc, req_id, "input_error", "round must be a positive integer matching filename"
        if not isinstance(req_type := (data.get("type", "code") if "type" in data else "code"), str) or req_type != "code": return file_round, _trim_utf8(str(req_type), 64), ignored, ignored_trunc, req_id, "input_error", f"unsupported review type {req_type!r}"
        if req_round > self.max_rounds: return file_round, req_type, ignored, ignored_trunc, req_id, "business_reject", f"round {req_round} exceeds max_self_review_rounds={self.max_rounds}"
        if req_round in self._handled_rounds: return file_round, req_type, ignored, ignored_trunc, req_id, "business_reject", f"duplicate delivery for round {req_round}"
        return file_round, req_type, ignored, ignored_trunc, req_id, "", ""
    def _run_review(self, review_args: list[str], started: datetime, report_rel: str, *, prior_sha: str = "") -> tuple[int | None, str, str, bool, bool, str, str, bool]:
        start_m = self._mono() if self._mono is not None else None
        elapsed = lambda: (self._mono() - start_m) if (self._mono is not None and start_m is not None) else (self._now() - started).total_seconds()
        if self._runner is not None:
            _install_inproc_hooks(); done, box, cancel_ev, cmode, cancel_lock = threading.Event(), {}, threading.Event(), _inproc_cancel_mode(self._runner), threading.Lock()
            def _cancel_inproc() -> None:
                with cancel_lock:
                    if cancel_ev.is_set(): return
                    cancel_ev.set()
                if cmode == "method":
                    def _call_cancel() -> None:
                        with suppress(Exception): self._runner.cancel()
                    threading.Thread(target=_call_cancel, daemon=True).start()
            ctrl = type("_Ctrl", (), {"cancel": staticmethod(_cancel_inproc)})()
            with self._lock: self._active_control = ctrl; (ctrl.cancel() if self._stop.is_set() else None)
            def _inproc() -> None:
                tok, ctok = _BRIDGE_CTX.set((self.root, prior_sha)), _BRIDGE_CANCEL.set(cancel_ev); _LAST_PROBE_REFUSAL.reason, _LAST_PROBE_REFUSAL.capture, _LAST_PROBE_REFUSAL.published = "", True, {}
                try: box["res"] = self._runner(review_args, self.root, cancel_ev) if cmode == "pos" else (self._runner(review_args, self.root, cancel=cancel_ev) if cmode == "kw" else self._runner(review_args, self.root))
                except Exception as exc: box["exc"] = exc
                finally: box["preason"], box["pub_sha"] = str(getattr(_LAST_PROBE_REFUSAL, "reason", "") or ""), str((getattr(_LAST_PROBE_REFUSAL, "published", None) or {}).get((self.root / report_rel).resolve(), "")); _BRIDGE_CANCEL.reset(ctok); _BRIDGE_CTX.reset(tok); _LAST_PROBE_REFUSAL.capture = False; done.set()
            th = threading.Thread(target=_inproc, daemon=True); th.start(); timed_out, aborted = False, False
            try:
                while not done.wait(self._poll_interval_s):
                    if self._stop.is_set(): aborted = True; ctrl.cancel(); break
                    if elapsed() >= self.timeout_s: timed_out = True; ctrl.cancel(); break
                if aborted or timed_out: th.join(1.0 if cmode else 0.5)
                else: th.join(); aborted, timed_out = self._stop.is_set(), (not self._stop.is_set() and elapsed() >= self.timeout_s)
                exited = not th.is_alive()
            finally:
                with self._lock: self._active_control = None if self._active_control is ctrl else self._active_control
            if aborted or timed_out: return None, "", "", timed_out, aborted, "", "", exited
            if "exc" in box: raise box["exc"]
            rc, out, err = box["res"]; return rc, out, err, False, False, box["preason"], box["pub_sha"], True
        code_root, ctrl, done, box = self._ensure_code_root(), process_tree.TreeControl(), threading.Event(), {}
        with self._lock: self._active_control = ctrl; (ctrl.cancel() if self._stop.is_set() else None)
        with tempfile.TemporaryDirectory(prefix="codist-bridge-") as tmp_dir:
            base = Path(tmp_dir); prompt_in, out_log, err_log, meta_out = base / "stdin.txt", base / "stdout.log", base / "stderr.log", base / "probe-meta.json"
            prompt_in.write_bytes(b""); cmd = _host_review_cmd(code_root, review_args, meta_out=meta_out, full_inc=self._full_digest_inc, full_noleg=self._full_digest_noleg, fake_answer=self._FAKE_ANSWER_FILE, prior_sha=prior_sha, root_dir=self.root)
            def _worker() -> None:
                try: box["res"] = process_tree.run_process(cmd, cwd=self.root, prompt_file=prompt_in, stdout=out_log, stderr=err_log, timeout=None, control=ctrl)
                except Exception as exc: box["exc"] = exc
                finally: done.set()
            proc_thread = threading.Thread(target=_worker, daemon=True); proc_thread.start(); timed_out, aborted = False, False
            try:
                while not done.wait(self._poll_interval_s):
                    if self._stop.is_set(): aborted = True; ctrl.cancel(); break
                    if elapsed() >= self.timeout_s: timed_out = True; ctrl.cancel(); break
                proc_thread.join()
            finally:
                with self._lock: self._active_control = None if self._active_control is ctrl else self._active_control
            if not aborted and not timed_out: aborted, timed_out = self._stop.is_set(), (not self._stop.is_set() and elapsed() >= self.timeout_s)
            out, err, preason, pub_sha = _read_bounded(out_log), _read_bounded(err_log), "", ""
            if meta_out.is_file():
                with suppress(OSError, ValueError, RecursionError):
                    if isinstance(meta := json.loads(_read_bounded(meta_out, 4096)), dict): preason, pub_sha = str(meta.get("reason") or ""), (str(meta.get("published_sha256") or "") if meta.get("published_report") == report_rel else "")
            if "exc" in box: return None, out, f"{type(box['exc']).__name__}: {box['exc']}", timed_out, aborted, preason, pub_sha, True
            return (box["res"].exit_code if box.get("res") is not None else None), out, err, timed_out, aborted, preason, pub_sha, True
    def _write_receipt(self, target_name: str, receipt: dict[str, Any]) -> None:
        data, tmp_name = _serialize_receipt(receipt), f".{target_name}.{secrets.token_hex(4)}.tmp"
        with self._pin_task_dir() as (task_dir, lease):
            target, created = task_dir / target_name, False
            try:
                if _is_reparse_link(target) or _dir_changed(task_dir, lease.identity): raise OSError("receipt target invalid")
                fd = lease.open_target(task_dir, tmp_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)); created = True
                with os.fdopen(fd, "wb") as fh: fh.write(data); fh.flush(); os.fsync(fh.fileno())
                if _dir_changed(task_dir, lease.identity) or _is_reparse_link(target): raise OSError("task directory changed before commit")
                os.replace(tmp_name, target_name, src_dir_fd=lease.fd, dst_dir_fd=lease.fd) if lease.fd is not None else os.replace(task_dir / tmp_name, target); created = False
                if _dir_changed(task_dir, lease.identity): raise OSError("task directory changed after commit")
            finally:
                if created:
                    with suppress(OSError): os.unlink(tmp_name, dir_fd=lease.fd) if lease.fd is not None else (task_dir / tmp_name).unlink(missing_ok=True)
    def _publish_receipt(self, target_name: str, receipt: dict[str, Any]) -> None:
        if not target_name: return
        try: self._write_receipt(target_name, receipt); self._pending_receipts.pop(target_name, None); self._confirm_if_completed(receipt)
        except OSError:
            if target_name in self._pending_receipts or len(self._pending_receipts) < _BRIDGE_MAX_PENDING_RECEIPTS: self._pending_receipts[target_name] = receipt
            else:
                if receipt.get("status") == "completed" and (victim := next((k for k, v in self._pending_receipts.items() if v.get("status") != "completed"), None)) is not None: self._pending_receipts.pop(victim); self._pending_receipts[target_name] = receipt
                self.overflow_dropped += 1
    def process_request(self, path: Path) -> dict[str, Any]:
        res = self._process_request(path, from_poll=False); assert res is not None; return res
    def _process_request(self, path: Path, *, from_poll: bool) -> dict[str, Any] | None:
        with self._req_lock:
            match, started = _BRIDGE_REQ_RE.fullmatch(path.name), self._now()
            suffix, stamp = (match.group(1) if match else ""), (started.isoformat() if isinstance(started, datetime) else "")
            file_rd = int(suffix) if _BRIDGE_ROUND_RE.fullmatch(suffix) else None
            prior, cached = (self._disk_round_handled(file_rd) if file_rd is not None else None), None
            if from_poll and prior is not None:
                assert file_rd is not None; cached = self._read_request(path)
                prev_sig = self._seen_files.get(path.name)
                if prev_sig is None: prev_sig = self._state["sigs"].get(file_rd)
                if prev_sig is None and isinstance(rs := prior.get("request_sig"), list) and len(rs) == 6: prev_sig = tuple(rs)
                if not cached[3] and cached[2] is not None and cached[2] == prior.get("request_sha256") and (prev_sig is None or prev_sig == cached[1]):
                    self._handled_rounds.add(file_rd); self._state["latest_round"] = max(self._state["latest_round"], file_rd); self._record_seen(path.name, cached[1], rd=file_rd); return None
            if self._processed_count >= self.max_session_requests:
                self.overflow_dropped += 1; _, sig, req_sha, _ = cached if cached is not None else self._read_request(path)
                receipt = {"schema": BRIDGE_RESULT_SCHEMA, "task": "", "dispatch_id": "", "run_id": "", "bound_task": self.task, "bound_dispatch_id": self.dispatch_id, "bound_run_id": self.run_id, "request_sha256": req_sha, "round": file_rd, "type": "code", "ignored_fields": [], "ignored_fields_truncated": False, "at": stamp, "ok": False, "status": "rejected", "code": "E_FIELD_OUT_OF_RANGE", "error_kind": "business_reject", "reason": "request_unreadable" if req_sha is None else "session_limit_exceeded", "message": f"session request limit ({self.max_session_requests}) exceeded", "report": None, "report_sha256": None, "exit_code": None}
                if file_rd is not None and (file_rd <= self.max_rounds or file_rd in self._oob_notified or len(self._oob_notified) < _BRIDGE_MAX_SCAN_PER_POLL):
                    if file_rd > self.max_rounds: self._oob_notified.add(file_rd)
                    self._publish_receipt(f"review-result-{suffix}.rejected.json" if (file_rd in self._handled_rounds or prior is not None) else f"review-result-{suffix}.json", receipt)
                self._record_seen(path.name, sig, rd=file_rd); return receipt
            self._processed_count += 1; raw, sig, req_sha, read_err = cached if cached is not None else self._read_request(path)
            round_num, req_type, ignored, ignored_trunc, req_id, err_kind, err_msg = self._validate_request(raw, read_err, suffix)
            base = {"schema": BRIDGE_RESULT_SCHEMA, **req_id, "bound_task": self.task, "bound_dispatch_id": self.dispatch_id, "bound_run_id": self.run_id, "request_sha256": req_sha, "round": round_num, "type": req_type, "ignored_fields": ignored, "ignored_fields_truncated": ignored_trunc, "at": stamp, "report_sha256": None}
            if prior is not None:
                assert file_rd is not None; self._handled_rounds.add(file_rd); self._state["latest_round"] = max(self._state["latest_round"], file_rd)
                if not err_msg: err_kind, err_msg = "business_reject", f"duplicate delivery for round {file_rd}"
            if err_msg:
                cold_resubmit = round_num is not None and err_kind == "business_reject" and round_num in self._handled_rounds and round_num not in self._state["confirmed"] and prior is not None and prior.get("status") == "completed"
                receipt = {**base, "ok": False, "status": "rejected", "code": "E_FIELD_OUT_OF_RANGE", "error_kind": err_kind, "reason": "request_unreadable" if req_sha is None else ("cold_recovery_resubmit" if cold_resubmit else "input_incomplete"), "message": _trim_utf8(f"cold recovery: host confirmation lost for round {round_num}; stop and propose via terminal.json (propose_pending)" if cold_resubmit else err_msg, 240), "report": None, "exit_code": None}
                self._publish_receipt(f"review-result-{suffix}.rejected.json" if (round_num is not None and round_num in self._handled_rounds) else (f"review-result-{suffix}.json" if suffix else ""), receipt); self._record_seen(path.name, sig, rd=file_rd); return receipt
            assert round_num is not None
            self._handled_rounds.add(round_num); self._state["latest_round"] = max(self._state["latest_round"], round_num)
            state_doc = {"schema": _BRIDGE_STATE_SCHEMA, "bound_task": self.task, "bound_dispatch_id": self.dispatch_id, "bound_run_id": self.run_id, "latest_round": self._state["latest_round"], "at": stamp}
            tbase = {**base, **({"request_sig": list(sig)} if len(sig) == 6 and all(_is_int(x) for x in sig) else {})}
            def _abort_launch(code: str, kind: str, reason: str, msg: str) -> dict[str, Any]:
                rcpt = {**tbase, "ok": False, "status": "failed", "code": code, "error_kind": kind, "reason": reason, "message": _trim_utf8(msg, 240), "report": None, "exit_code": None}
                self._publish_receipt(f"review-result-{round_num}.json", rcpt); self._publish_receipt(_BRIDGE_STATE_NAME, state_doc); self._record_seen(path.name, sig, rd=round_num); return rcpt
            if round_num >= 2:
                try: self._write_receipt(_BRIDGE_STATE_NAME, state_doc); self._pending_receipts.pop(_BRIDGE_STATE_NAME, None)
                except OSError as exc: return _abort_launch("E_INTERNAL", "system_fault", "state_persist_failed", f"cannot persist bridge state before round {round_num}: {exc}")
            if self._config_drifted(): return _abort_launch("E_FIELD_OUT_OF_RANGE", "business_reject", "config_drift", self._init_config_error or "review channel configuration drifted from dispatch snapshot")
            prior_rel, prior_sha = None, ""
            if round_num > 1 and req_type == "code":
                cand = f"{REPORT_DIR}/{self.dispatch_id}.json" if round_num == 2 else f"{REPORT_DIR}/{self.dispatch_id}-r{round_num - 1}.json"
                if (round_num - 1) not in self._state["conflicts"] and (c := self._state["confirmed"].get(round_num - 1)) is not None and c[0] == cand and _read_report_binding(self.root, cand)[0] == c[1]: prior_rel, prior_sha = cand, c[1]
                elif os.path.lexists(self.root / cand): return _abort_launch("E_FIELD_OUT_OF_RANGE", "business_reject", "prior_unconfirmed", f"prior review {cand} is not host-confirmed; cannot use as delta baseline")
            if self._runner is None:
                try: self._ensure_code_root()
                except (OSError, subprocess.SubprocessError, tarfile.TarError) as exc: return _abort_launch("E_INTERNAL", "system_fault", "snapshot_unavailable", str(exc))
            self.launch_count += 1; report_rel = f"{REPORT_DIR}/{self.dispatch_id}.json" if round_num == 1 else f"{REPORT_DIR}/{self.dispatch_id}-r{round_num}.json"
            args = ["run", "--type", req_type, "--task", self.task, "--root", str(self.root), "--dispatch-id", self.dispatch_id, "--self-review-round", str(round_num), "--report", report_rel, "--json"]
            if prior_rel is not None: args.extend(["--prior-review", prior_rel])
            if isinstance(started, datetime) and started.tzinfo is not None and started.utcoffset() is not None: args.extend(["--at", started.isoformat()])
        try: rc, out, err, timed_out, aborted, preason, pub_sha, exited = self._run_review(args, started, report_rel, prior_sha=prior_sha)
        except Exception as exc: rc, out, err, timed_out, aborted, preason, pub_sha, exited = None, "", f"{type(exc).__name__}: {exc}", False, False, "", "", True
        with self._req_lock:
            if aborted: receipt = {**tbase, "ok": False, "status": "aborted", "code": "E_INTERNAL", "error_kind": "system_fault", "reason": "aborted", "message": "host review session closed" + ("" if exited else "; in-process runner still alive after cancel grace"), "report": None, "exit_code": rc, "runner_exited": exited}
            elif timed_out: receipt = {**tbase, "ok": False, "status": "timed_out", "code": "E_INTERNAL", "error_kind": "system_fault", "reason": "timeout", "message": f"review run exceeded hard timeout ({self.timeout_s}s)" + ("" if exited else "; in-process runner still alive after cancel grace"), "report": None, "exit_code": rc, "runner_exited": exited}
            elif rc == 0:
                report_sha, doc = _read_report_binding(self.root, report_rel); ok_probe, probe_cfg = _probe_config_sha(doc, root=self.root, req_type=req_type, task=self.task, dispatch_id=self.dispatch_id, round_num=round_num, allowed_groups=self._allowed_groups.get(req_type, set()), report_rel=report_rel, prior_sha=prior_sha)
                if report_sha is None or not ok_probe or not _is_hex64(pub_sha) or report_sha != pub_sha:
                    receipt = {**tbase, "ok": False, "status": "failed", "code": "E_SEGMENT_TAMPERED" if (_is_hex64(pub_sha) and report_sha and report_sha != pub_sha) else "E_INTERNAL", "error_kind": "system_fault", "reason": "malformed_report", "message": f"review run report missing, malformed, or digest mismatch for {report_rel}", "report": None, "exit_code": 0}
                elif self._config_drifted() or (not legacy_config_present(self.root) and self._review_config_digest == self._config_digest and probe_cfg and probe_cfg != self._config_digest):
                    receipt = {**tbase, "ok": False, "status": "failed", "code": "E_FIELD_OUT_OF_RANGE", "error_kind": "business_reject", "reason": "config_drift", "message": "review channel configuration drifted during execution", "report": None, "exit_code": 0}
                else: receipt = {**tbase, "ok": True, "status": "completed", "code": "", "error_kind": "", "reason": "", "message": "", "report": report_rel, "report_sha256": pub_sha, "exit_code": 0}
            else:
                fcode, fkind, freason, fmsg = _parse_review_failure(rc, out, err, probe_reason=preason)
                receipt = {**tbase, "ok": False, "status": "failed", "code": fcode, "error_kind": fkind, "reason": freason, "message": fmsg, "report": None, "exit_code": rc}
            self._publish_receipt(f"review-result-{round_num}.json", receipt)
            if round_num == 1: self._publish_receipt(_BRIDGE_STATE_NAME, state_doc)
            self._record_seen(path.name, sig, rd=round_num); return receipt
