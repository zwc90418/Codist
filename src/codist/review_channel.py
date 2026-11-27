"""reviewer 通道：1–5 组串行探针、三段退避、代码评审复用与 agents.json 回落（DRW-0019/T02）。

``codist.review`` 在 ``run`` / ``tick`` 里惰性导入本模块并传入拒绝码闭集::

    probe(*, known_codes, root, type, artifact, artifact_hash) -> dict
    reuse(*, known_codes, root, type, artifact, artifact_hash) -> dict
    backoff(*, known_codes, root, at="") -> dict

三个接口统一返回 ``{"ok": bool, "code": "E_...", "message": "单行", "payload": {}}``。
``ok=False`` 时 ``code`` 取自 :data:`CODES`（全部在 ``codist.code_registry.KNOWN_REJECT_CODES``
登记）；``ok=True`` 时 ``backoff.payload.due`` 为数组、``retry_after`` 为 ``(900, 3600, 10800)``。

- **1–5 组与串行探针**：按 ``priority`` 升序逐组探测，首个成功即 ``actual_group``；全失败写
  ``<root>/reviews/<stem>.<artifact_hash[:12]>.<config_hash[:12]>.review.failed.json`` 并拒绝放行，
  退避窗口未到前重复发起直接拒（不跑探针、不写第二条）。
- **代码评审配置**：存在旧版 ``reviewers.json`` 时按 ``review-reuse.json`` 严格绑定
  ``config_sha256`` / ``probe_sha256``；无旧文件时 ``type="code"`` 由 ``agents.json`` 驱动探针。
- **可注入时钟与离线传输**：本模块不读墙钟（时钟取自 ``--at`` 或 ``review-clock.json``），
  默认传输优先读离线夹具，其余走共享适配器/本地传输（可经 :data:`TRANSPORT` 注入）。
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from collections.abc import Collection
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from . import channel_probe, review_lenses
from .codes import CODE_REVIEW_FINDING_CODES, is_known

#: 通道配置与旁路文件的固定名字；``root`` 是命令行原样传入的树根。
CONFIG_NAME = "reviewers.json"
REUSE_NAME = "review-reuse.json"
CLOCK_NAME = "review-clock.json"
REPORT_DIR = "reviews"
FAILED_SUFFIX = ".review.failed.json"

CONFIG_SCHEMA = "codist/reviewers@1"
REUSE_SCHEMA = "codist/review-reuse@1"
CLOCK_SCHEMA = "codist/review-clock@1"
FAILED_SCHEMA = "codist/review.failed@1"
PROBE_PLAN_SCHEMA = "codist/review-probe@1"

#: REQ-19 / AC-27：组数闭集。越界在探针之前拒绝（W-03）。
MIN_GROUPS = channel_probe.MIN_GROUPS
MAX_GROUPS = channel_probe.MAX_GROUPS
#: REQ-19 / AC-28：全失败后的三段退避（秒）；顺序即重试轮次。
RETRY_AFTER: tuple[int, int, int] = (900, 3600, 10800)
#: REQ-19：单次评审预算上限（本模块只校验配置，M6 不睡眠、不造调度器）。
MAX_ATTEMPTS = 6
MAX_WALL_S = 900
#: 评审提示词；报告必须记录它的哈希（AC-27/c4）。仓库相对路径，与 ``--artifact``
#: 同一口径（不从 ``--root`` 解析）。
DEFAULT_PROMPT = "src/codist/prompts/review.md"
#: ``review.failed.reason`` 的闭集（``docs/M6-REVIEW-REQUIREMENTS.md`` §4.3）。
REASONS = ("no_channel", "timeout", "malformed_report", "input_incomplete", "aborted")
#: 本模块会返回的拒绝码；导入时逐个核对 ``code_registry``，不手写第二份码表。
CODES = frozenset(
    {"E_DOC_BOM", "E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE", "E_SCHEMA_UNKNOWN",
     "E_SEGMENT_TAMPERED", "E_TYPE_MISMATCH"}
)
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_SAFE_ID = re.compile(r"[^A-Za-z0-9._-]+")


# --------------------------------------------------------------------------- #
# 返回结构与通用校验
# --------------------------------------------------------------------------- #


def _check_reject_codes(known_codes: Collection[str]) -> None:
    if missing := sorted(code for code in CODES if not is_known(code, known_codes)):
        raise ValueError(f"review_channel 用了未登记的码：{missing}")


def _one_line(message: Any) -> str:
    """首行协议：拒绝/说明必须是单行（``codist.review`` 原样打到 stderr）。"""
    return " ".join(str(message).split())


def _result(ok: bool, *, code: str = "", message: str = "", payload: dict[str, Any] | None = None) -> dict:
    """三个接口共用的返回结构；``ok=False`` 的码必须是登记码。"""
    if not ok and code not in CODES: raise ValueError(f"review_channel 拒绝码不在本模块闭集：{code!r}")
    return {"ok": bool(ok), "code": str(code), "message": _one_line(message), "payload": payload if isinstance(payload, dict) else {}}


def _refuse(code: str, message: str, payload: dict[str, Any] | None = None) -> dict:
    return _result(False, code=code, message=message, payload=payload)


def _finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "path": path, "message": _one_line(message)}


def _findings_refusal(findings: list[dict[str, str]], *, payload: dict[str, Any] | None = None) -> dict:
    """把第一条 finding 的码原样返回；其余说明拼进同一行（不丢信息）。"""
    return _refuse(findings[0]["code"], "；".join(f"{item['path']} {item['message']}" for item in findings), payload)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_hex64(value: Any) -> bool:
    return isinstance(value, str) and _HEX64.fullmatch(value) is not None


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _canonical(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _is_reparse_link(path: Path) -> bool:
    """符号链接 / Windows junction / 其它 reparse point：写入边界一律不跟随。"""
    try:
        if path.is_symlink():
            return True
    except OSError:
        return True
    if os.name != "nt":
        return False
    try:
        attributes = path.lstat().st_file_attributes
    except (OSError, AttributeError):
        return False
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _dir_identity(path: Path) -> tuple[int, int] | None:
    try:
        info = path.stat(follow_symlinks=False)
    except OSError:
        return None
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


class _DirectoryLease:
    """目录租约：Windows 上以“不共享删除”的句柄阻止目录在写入期间被替换。

    Windows 没有 ``dir_fd``；``CreateFileW`` 打开目录并**不**授予
    ``FILE_SHARE_DELETE``，rename/删除/换 junction 都会失败。POSIX 用
    ``O_DIRECTORY`` fd 配合 ``dir_fd`` 绑定后续 ``os.open``。
    """

    def __init__(
        self, *, handle: int | None = None, fd: int | None = None,
        identity: tuple[int, int] | None = None,
    ) -> None:
        self.handle = handle
        self.fd = fd
        self.identity = identity

    def open_target(self, container: Path, name: str, flags: int, mode: int = 0o644) -> int:
        if self.fd is not None:
            return os.open(name, flags, mode, dir_fd=self.fd)
        return os.open(container / name, flags, mode)

    def close(self) -> None:
        if self.handle is not None:
            ctypes.windll.kernel32.CloseHandle(self.handle)
            self.handle = None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


def _lease_directory(path: Path) -> tuple[_DirectoryLease | None, str]:
    """打开并持有目录租约；打不开就 fail-closed（不猜“写的时候还没被换”）。"""
    if os.name == "nt":
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        create = kernel32.CreateFileW
        create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        create.restype = wintypes.HANDLE
        # GENERIC_READ；只共享读写、不共享删除（后者会允许 rename/junction 替换）。
        handle = create(str(path), 0x80000000, 0x00000001 | 0x00000002, None, 3, 0x02000000, None)
        if handle is None or handle == ctypes.c_void_p(-1).value:
            return None, f"无法打开目录句柄：{ctypes.get_last_error()}"
        return _DirectoryLease(handle=handle), ""
    try:
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(path, flags)
    except OSError as exc:
        return None, f"无法打开目录：{exc}"
    try:
        info = os.fstat(fd)
    except OSError as exc:
        os.close(fd)
        return None, f"无法核对目录身份：{exc}"
    return _DirectoryLease(fd=fd, identity=(info.st_dev, info.st_ino)), ""



def _parse_offset(value: Any) -> datetime | None:
    """带时区的 ISO-8601；没有时区就判不了窗口（fail-closed）。"""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed


def _read_json(path: Path, *, optional: bool = False, strict_io: bool = False) -> tuple[Any, bytes, tuple[str, str] | None]:
    """读取并保留同一份 UTF-8 JSON 快照；旧调用方保留原 I/O 拒绝码。"""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        if optional and isinstance(exc, FileNotFoundError):
            return None, b"", None
        return None, b"", ("E_INTERNAL" if strict_io else "E_FIELD_MISSING", f"读不到 {path.name}：{exc.__class__.__name__}: {exc}")
    if raw.startswith(b"\xef\xbb\xbf"):
        return None, raw, ("E_DOC_BOM", f"{path.name} 带 UTF-8 BOM：机器文件必须无 BOM")
    try:
        data = json.loads(raw.decode("utf-8"))
    except UnicodeError as exc:
        return None, raw, ("E_TYPE_MISMATCH", f"{path.name} 不是 UTF-8：{exc}")
    except ValueError as exc:
        return None, raw, ("E_TYPE_MISMATCH", f"{path.name} 不是合法 JSON：{exc}")
    if not isinstance(data, dict):
        return None, raw, ("E_TYPE_MISMATCH", f"{path.name} 顶层必须是 JSON 对象，实际 {data.__class__.__name__}")
    return data, raw, None


def _schema_problem(data: dict[str, Any], expected: str) -> tuple[str, str] | None:
    if "schema" not in data:
        return "E_FIELD_MISSING", f"缺 schema（必须是 {expected}）"
    if data.get("schema") != expected:
        return "E_SCHEMA_UNKNOWN", f"schema={data.get('schema')!r} 不是 {expected}"
    return None


# --------------------------------------------------------------------------- #
# 配置：严格校验（reuse 的 W-04 面）与探针用的宽松读取
# --------------------------------------------------------------------------- #


def _channel_findings(channel: Any, path: str) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    if not isinstance(channel, dict):
        return [_finding("E_TYPE_MISMATCH", path, f"通道必须是对象，实际 {channel.__class__.__name__}")]
    for key in ("name", "kind", "model", "effort"):
        if key not in channel:
            findings.append(_finding("E_FIELD_MISSING", f"{path}/{key}", f"通道缺必填字段 {key}"))
        elif not isinstance(channel[key], str) or not channel[key].strip():
            findings.append(_finding("E_TYPE_MISMATCH", f"{path}/{key}", f"{key} 必须是非空字符串"))
    if "provider" in channel and (not isinstance(channel["provider"], str) or not channel["provider"].strip()):
        findings.append(_finding("E_TYPE_MISMATCH", f"{path}/provider", "provider 必须是非空字符串"))
    if "timeout_s" not in channel:
        findings.append(_finding("E_FIELD_MISSING", f"{path}/timeout_s", "通道缺必填字段 timeout_s"))
    elif not _is_int(channel["timeout_s"]):
        findings.append(_finding("E_TYPE_MISMATCH", f"{path}/timeout_s", "timeout_s 必须是整数秒"))
    elif channel["timeout_s"] < 1:
        findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"{path}/timeout_s", "timeout_s 必须 ≥1 秒"))
    if "priority" not in channel:
        findings.append(_finding("E_FIELD_MISSING", f"{path}/priority", "通道缺必填字段 priority"))
    elif not _is_int(channel["priority"]):
        # W-04 的字段级类型错：priority 期望整数。
        findings.append(_finding("E_TYPE_MISMATCH", f"{path}/priority", f"priority 期望整数（越小越先探），实际 {channel['priority']!r}"))
    elif channel["priority"] < 1:
        findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"{path}/priority", "priority 必须 ≥1"))
    spec = channel.get("probe")
    if spec is not None:
        if not isinstance(spec, dict):
            findings.append(_finding("E_TYPE_MISMATCH", f"{path}/probe", "通道 probe 声明必须是对象"))
        else:
            if "ok" in spec and not isinstance(spec["ok"], bool):
                findings.append(_finding("E_TYPE_MISMATCH", f"{path}/probe/ok", "probe.ok 必须是布尔"))
            if "transport" in spec and not isinstance(spec["transport"], str):
                findings.append(_finding("E_TYPE_MISMATCH", f"{path}/probe/transport", "probe.transport 必须是字符串"))
            if "latency_ms" in spec and (not _is_int(spec["latency_ms"]) or spec["latency_ms"] < 0):
                findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"{path}/probe/latency_ms", "probe.latency_ms 必须是非负整数毫秒"))
    return findings


def config_findings(data: dict[str, Any]) -> list[dict[str, str]]:
    """``reviewers.json`` 的严格形状（``reuse`` 使用；类型错报 ``E_TYPE_MISMATCH``）。"""
    findings: list[dict[str, str]] = []
    if problem := _schema_problem(data, CONFIG_SCHEMA):
        findings.append(_finding(problem[0], "/schema", problem[1]))
    channels = data.get("channels")
    if "channels" not in data:
        findings.append(_finding("E_FIELD_MISSING", "/channels", "缺 channels 数组"))
    elif not isinstance(channels, list):
        findings.append(_finding("E_TYPE_MISMATCH", "/channels", f"channels 期望数组，实际 {channels.__class__.__name__}"))
    else:
        if not (MIN_GROUPS <= len(channels) <= MAX_GROUPS):
            findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/channels", f"通道必须是 {MIN_GROUPS}–{MAX_GROUPS} 组，实际 {len(channels)} 组"))
        priorities: set[int] = set()
        for index, channel in enumerate(channels):
            path = f"/channels/{index}"
            findings.extend(_channel_findings(channel, path))
            if isinstance(channel, dict) and _is_int(channel.get("priority")):
                priority = channel["priority"]
                if priority in priorities:
                    findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"{path}/priority", f"priority={priority} 重复：1–5 组的优先级必须唯一"))
                priorities.add(priority)
    probe = data.get("probe")
    if probe is not None:
        if not isinstance(probe, dict):
            findings.append(_finding("E_TYPE_MISMATCH", "/probe", "probe 配置必须是对象"))
        else:
            for key, low, high in (("timeout_s", 1, MAX_WALL_S), ("cache_s", 0, 86400)):
                if key not in probe:
                    continue
                if not _is_int(probe[key]):
                    findings.append(_finding("E_TYPE_MISMATCH", f"/probe/{key}", f"{key} 必须是整数"))
                elif not (low <= probe[key] <= high):
                    findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"/probe/{key}", f"{key} 必须在 {low}–{high} 之间"))
    budget = data.get("budget")
    if budget is not None:
        if not isinstance(budget, dict):
            findings.append(_finding("E_TYPE_MISMATCH", "/budget", "budget 配置必须是对象"))
        else:
            for key, low, high in (("max_attempts", 1, MAX_ATTEMPTS), ("max_wall_s", 1, MAX_WALL_S)):
                if key not in budget:
                    continue
                if not _is_int(budget[key]):
                    findings.append(_finding("E_TYPE_MISMATCH", f"/budget/{key}", f"{key} 必须是整数"))
                elif not (low <= budget[key] <= high):
                    findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"/budget/{key}", f"{key} 必须在 {low}–{high} 之间（REQ-19 的单次预算）"))
    prompt = data.get("prompt")
    if prompt is not None:
        if not isinstance(prompt, str) or not prompt.strip():
            findings.append(_finding("E_TYPE_MISMATCH", "/prompt", "prompt 必须是非空字符串"))
        elif "\\" in prompt or Path(prompt).is_absolute():
            findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/prompt", "prompt 必须是仓库相对 POSIX 路径"))
    return findings


def _ordered_channels(channels: list[Any]) -> list[dict[str, Any]]:
    """按 ``priority`` 升序；类型不合法时保持声明顺序（严格校验在 ``reuse``）。"""
    groups = [channel for channel in channels if isinstance(channel, dict)]
    return list(channel_probe.ordered_groups(groups)) if len(groups) == len(channels) else groups


def _channel_view(channel: dict[str, Any], index: int) -> dict[str, Any]:
    """报告里记录的“实际组”：kind/provider/model/effort + priority/timeout。"""
    return {"name": str(channel.get("name") or f"group-{index + 1}"), "kind": str(channel.get("kind") or ""),
            "provider": str(channel.get("provider") or ""), "model": str(channel.get("model") or ""),
            "effort": str(channel.get("effort") or ""), "priority": channel.get("priority"), "timeout_s": channel.get("timeout_s")}


def plan_digest(data: dict[str, Any]) -> str:
    """探针计划的稳定摘要：代码评审的复用声明必须指向同一份。"""
    channels = data.get("channels")
    normalized = [{k: c.get(k) for k in ("name", "kind", "provider", "model", "effort", "priority", "timeout_s")}
                  for c in _ordered_channels(channels if isinstance(channels, list) else [])]
    probe = data.get("probe") if isinstance(data.get("probe"), dict) else {}
    budget = data.get("budget") if isinstance(data.get("budget"), dict) else {}
    plan = {"schema": PROBE_PLAN_SCHEMA, "channels": normalized, "probe": {k: probe.get(k) for k in ("timeout_s", "cache_s")},
            "budget": {k: budget.get(k) for k in ("max_attempts", "max_wall_s")}, "prompt": str(data.get("prompt") or DEFAULT_PROMPT)}
    return _sha256(_canonical(plan).encode("utf-8"))


def _prompt_digest(data: dict[str, Any]) -> tuple[str, Path, tuple[str, str] | None]:
    value = data.get("prompt")
    prompt = DEFAULT_PROMPT if value is None else str(value)
    path = Path(prompt)
    source = path if path.exists() or value is not None else Path(__file__).resolve().parent / "prompts" / "review.md"
    try:
        raw = source.read_bytes()
    except OSError as exc:
        return "", path, ("E_FIELD_MISSING", f"读不到评审提示词 {prompt}：{exc.__class__.__name__}: {exc}；报告必须记录提示词哈希")
    return _sha256(raw), path, None


# --------------------------------------------------------------------------- #
# 注入时钟：命令行 ``at`` 优先；``probe`` 没有 ``at`` 形参，只读树根里的时钟文件
# --------------------------------------------------------------------------- #


def _clock(root: str) -> tuple[str, datetime | None, tuple[str, str] | None]:
    """返回 ``(at 原文, 解析值, problem)``；没有时钟文件时 ``("", None, None)``。"""
    path = Path(root) / CLOCK_NAME
    if not path.exists():
        return "", None, None
    data, _, problem = _read_json(path)
    if problem:
        return "", None, problem
    assert data is not None
    schema_problem = _schema_problem(data, CLOCK_SCHEMA)
    if schema_problem:
        return "", None, schema_problem
    value = data.get("at")
    if "at" not in data:
        return "", None, ("E_FIELD_MISSING", f"{CLOCK_NAME} 缺 at（带时区 ISO-8601）")
    parsed = _parse_offset(value)
    if parsed is None:
        return "", None, (
            "E_FIELD_OUT_OF_RANGE",
            f"{CLOCK_NAME}.at={value!r} 必须是带时区的 ISO-8601；不读墙钟",
        )
    return str(value), parsed, None


# --------------------------------------------------------------------------- #
# 探针传输（可注入；默认离线，不做真实网络）
# --------------------------------------------------------------------------- #


def default_transport(channel: dict[str, Any], *, timeout_s: int) -> dict[str, Any]:
    """优先使用离线夹具，其他组按通道名适配共享的默认传输。"""
    if (group := channel.get("_agent_group")) is not None:
        if group["channel"] == "local":
            return {"ok": True, "reason": "", "latency_ms": 0}
        from . import channel_adapter
        attempt, = channel_adapter.probe(group).attempts
        return {"ok": attempt.ok, "reason": attempt.reason, "latency_ms": attempt.latency_ms}
    spec = channel.get("probe")
    if not isinstance(spec, dict) or spec.get("transport") != "fixture":
        return channel_probe.default_transport({"channel": channel.get("kind")})
    ok, latency = spec.get("ok") is True, spec.get("latency_ms", 0)
    return {
        "ok": ok, "reason": "" if ok else str(spec.get("reason") or "probe_failed"),
        "latency_ms": latency if _is_int(latency) and latency >= 0 else 0,
    }


#: 探针传输接缝：测试与真实通道都只替换它，不复制探针循环。
TRANSPORT: Callable[..., dict[str, Any]] = default_transport


def _invoke_transport(channel: dict[str, Any], *, timeout_s: int) -> dict[str, Any]:
    try:
        result = TRANSPORT(channel, timeout_s=timeout_s)
    except Exception as exc:  # noqa: BLE001 - 传输实现坏了也只是该组探针失败
        return {"ok": False, "reason": f"transport_error:{exc.__class__.__name__}", "latency_ms": 0}
    if not isinstance(result, dict):
        return {"ok": False, "reason": "transport_shape", "latency_ms": 0}
    latency = result.get("latency_ms", 0)
    return {
        "ok": result.get("ok") is True,
        "reason": "" if result.get("ok") is True else str(result.get("reason") or "probe_failed"),
        "latency_ms": latency if _is_int(latency) and latency >= 0 else 0,
    }


# --------------------------------------------------------------------------- #
# review.failed 记录（落盘 + 读取 + 三段退避）
# --------------------------------------------------------------------------- #


def _safe_id(value: str) -> str:
    cleaned = _SAFE_ID.sub("_", value).strip("._")
    return cleaned or "review"


def review_id(artifact: str, artifact_hash: str) -> str:
    """失败记录/重试任务的稳定标识：包含完整制品路径与内容哈希。

    只取 stem 会让 ``a/drawing.md`` 与 ``b/drawing.md`` 退化成同一个 ``review_id``，
    ``tick`` 的 due 去重就把两个独立任务合并成一个；这里把 ``(artifact,
    artifact_hash)`` 一起编码，保证不同制品/不同 revision 是不同任务。
    """
    stem = _safe_id(Path(artifact).stem or "review")
    key = _sha256(
        (str(artifact) + "\0" + str(artifact_hash)).encode("utf-8")
    )[:12]
    return f"{stem}.{key}"


def dispatch_review_id(data: dict[str, Any]) -> str:
    """某一轮失败记录派发到 ``tick`` 的标识：``<review_id>.<config>.a<attempt>``。

    请求事件只带 ``review_id`` 一个键，所以配置身份与 attempt 必须编进这个值：
    配置 A 的 ``.a1`` 不会吞掉配置 B 的 ``.a1``；旧一轮的请求也不会吞掉下一轮
    （10:15 的请求与 10:15 失败的 attempt 2 是两个不同的 id）。
    """
    config = str(data.get("config_sha256", ""))[:12]
    return f"{data.get('review_id', '')}.{config}.a{data.get('attempt', '')}"


def failure_name(
    artifact: str, artifact_hash: str, config_sha: str, attempt: int = 1,
) -> str:
    """失败的幂等键 = ``(config, artifact, artifact_hash, attempt)``。

    每次全失败是**一份新记录**（文件名带 attempt），发布用 ``O_EXCL`` 创建：
    不覆盖既有目标、不需要 ``os.replace``/临时文件清理。重放同一轮同内容则幂等
    返回 ``same``；不同内容拒绝覆盖。
    """
    key = _sha256(_canonical({
        "config_sha256": config_sha,
        "artifact": artifact,
        "artifact_sha256": artifact_hash,
    }).encode("utf-8"))[:16]
    return f"{review_id(artifact, artifact_hash)}.{key}.a{attempt}{FAILED_SUFFIX}"


def _failure_records(root: str) -> list[tuple[Path, dict[str, Any]]]:
    directory = Path(root) / REPORT_DIR
    if not directory.is_dir():
        return []
    records: list[tuple[Path, dict[str, Any]]] = []
    for path in sorted(directory.glob("*" + FAILED_SUFFIX)):
        data, _, problem = _read_json(path)
        if problem:
            records.append((path, {"__problem__": problem}))
        elif data is not None:
            records.append((path, data))
    return records


def _failure_findings(data: dict[str, Any]) -> list[dict[str, str]]:
    """``review.failed`` 记录的形状；缺 ``retry_after`` 三段即 ``E_FIELD_MISSING``（W-05）。"""
    findings: list[dict[str, str]] = []
    if problem := _schema_problem(data, FAILED_SCHEMA):
        findings.append(_finding(problem[0], "/schema", problem[1]))
    if "type" not in data:
        findings.append(_finding("E_FIELD_MISSING", "/type", "缺 type=review.failed"))
    elif data.get("type") != "review.failed":
        findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/type", f"type 必须是 review.failed，实际 {data.get('type')!r}"))
    for key in ("review_id", "artifact", "artifact_sha256", "config_sha256"):
        if key not in data:
            findings.append(_finding("E_FIELD_MISSING", f"/{key}", f"缺 {key}"))
        elif key.endswith("sha256"):
            if not _is_hex64(data[key]):
                findings.append(_finding("E_TYPE_MISMATCH", f"/{key}", f"{key} 必须是 64 位十六进制"))
        elif not isinstance(data[key], str) or not data[key].strip():
            findings.append(_finding("E_FIELD_MISSING", f"/{key}", f"{key} 必须是非空字符串"))
    if "reason" not in data:
        findings.append(_finding("E_FIELD_MISSING", "/reason", "缺 reason（no_channel 等）"))
    elif data.get("reason") not in REASONS:
        findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/reason", f"reason 必须是 {list(REASONS)} 之一"))
    if "retry_after" not in data:
        findings.append(_finding("E_FIELD_MISSING", "/retry_after", "缺 retry_after 三段（15m/1h/3h）"))
    else:
        retry = data["retry_after"]
        if not isinstance(retry, list):
            findings.append(_finding("E_TYPE_MISMATCH", "/retry_after", "retry_after 必须是数组"))
        elif len(retry) < 3:
            findings.append(_finding("E_FIELD_MISSING", "/retry_after", f"retry_after 缺段：必须恰好三段（15m/1h/3h），实际 {retry!r}"))
        elif len(retry) > 3:
            findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/retry_after", "retry_after 必须恰好三段"))
        else:
            typed = True
            for index, value in enumerate(retry):
                if not _is_int(value):
                    findings.append(_finding("E_TYPE_MISMATCH", f"/retry_after/{index}", "退避秒数必须是整数"))
                    typed = False
                elif value < 0:
                    findings.append(_finding("E_FIELD_OUT_OF_RANGE", f"/retry_after/{index}", "退避秒数必须 ≥0"))
                    typed = False
            if typed and list(retry) != list(RETRY_AFTER):
                findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/retry_after", f"retry_after 必须恰好是 {list(RETRY_AFTER)}（15m/1h/3h），不得用 0 或其它间隔缩短冷却窗口"))
    if "attempt" not in data:
        findings.append(_finding("E_FIELD_MISSING", "/attempt", "缺 attempt（1 起）"))
    elif not _is_int(data["attempt"]):
        findings.append(_finding("E_TYPE_MISMATCH", "/attempt", "attempt 必须是整数"))
    elif not (1 <= data["attempt"] <= len(RETRY_AFTER) + 1):
        findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/attempt", "attempt 必须在 1–4"))
    if "at" not in data:
        findings.append(_finding("E_FIELD_MISSING", "/at", "缺 at（带时区 ISO-8601）"))
    elif _parse_offset(data["at"]) is None:
        findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/at", "at 必须是带时区的 ISO-8601；不读墙钟"))
    if "released" not in data:
        findings.append(_finding("E_FIELD_MISSING", "/released", "缺 released（全失败必须 false）"))
    elif data.get("released") is not False:
        findings.append(_finding("E_FIELD_OUT_OF_RANGE", "/released", "review.failed 记录不得放行（released 必须是 false）"))
    if "attempts" not in data:
        findings.append(_finding("E_FIELD_MISSING", "/attempts", "缺 attempts 数组"))
    elif not isinstance(data["attempts"], list):
        findings.append(_finding("E_TYPE_MISMATCH", "/attempts", "attempts 必须是数组"))
    return findings


def _matching_failures(
    root: str, artifact: str, artifact_hash: str, config_sha: str
) -> tuple[list[tuple[Path, dict[str, Any]]], tuple[str, str] | None]:
    """同一 ``(config, artifact, artifact_hash)`` 的失败记录；坏记录 fail-closed。"""
    matched: list[tuple[Path, dict[str, Any]]] = []
    for path, data in _failure_records(root):
        if "__problem__" in data:
            return [], data["__problem__"]
        findings = _failure_findings(data)
        if findings:
            first = findings[0]
            return [], (first["code"], f"{path.name}：{first['path']} {first['message']}")
        if (
            data.get("artifact") == artifact
            and data.get("artifact_sha256") == artifact_hash
            and data.get("config_sha256") == config_sha
        ):
            matched.append((path, data))
    return matched, None


def _latest_record(records: list[tuple[Path, dict[str, Any]]]) -> dict[str, Any] | None:
    latest: dict[str, Any] | None = None
    latest_key: tuple[datetime, int] | None = None
    for _path, data in records:
        parsed = _parse_offset(data.get("at"))
        if parsed is None:  # 已由 _failure_findings 拒绝；防御性跳过
            continue
        key = (parsed, int(data.get("attempt", 0)))
        if latest_key is None or key > latest_key:
            latest, latest_key = data, key
    return latest


def _next_due(data: dict[str, Any]) -> datetime | None:
    """``at + RETRY_AFTER[attempt-1]``；attempt 超过三段即退避轮次用尽。

    退避秒数取模块常量而不是记录里的值：即使记录被改写成 ``[0,0,0]``（形状层会拒），
    这里也不会把冷却窗口缩成 0。
    """
    attempt = int(data.get("attempt", 0))
    if not (1 <= attempt <= len(RETRY_AFTER)):
        return None
    base = _parse_offset(data.get("at"))
    if base is None:
        return None
    return base + timedelta(seconds=RETRY_AFTER[attempt - 1])


def _write_failure(root: str, *, artifact: str, artifact_hash: str, config_sha: str, attempts: list[dict[str, Any]], previous: dict[str, Any] | None) -> dict[str, Any]:
    """写一份 ``review.failed`` 记录；每次全失败是一份**新**记录（文件名带 attempt）。"""
    at, _parsed, clock_problem = _clock(root)
    if clock_problem: return {"path": "", "written": False, "problem": f"{clock_problem[0]}: {clock_problem[1]}"}
    if at == "": return {"path": "", "written": False, "problem": "没有注入时钟：不写 at 为空的 review.failed 记录（判不了退避）"}
    attempt = 1 if previous is None else min(int(previous.get("attempt", 1)) + 1, 4)
    record = {"schema": FAILED_SCHEMA, "type": "review.failed", "review_id": review_id(artifact, artifact_hash),
              "artifact": artifact, "artifact_sha256": artifact_hash, "config_sha256": config_sha, "reason": "no_channel",
              "attempts": attempts, "retry_after": list(RETRY_AFTER), "attempt": attempt, "at": at, "released": False}
    body = json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    body_bytes = body.encode("utf-8")
    name = failure_name(artifact, artifact_hash, config_sha, attempt)
    relative = f"{REPORT_DIR}/{name}"
    container = Path(root) / REPORT_DIR
    try:
        container.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return {"path": relative, "written": False, "problem": f"建 {REPORT_DIR}/ 失败：{exc.__class__.__name__}: {exc}"}
    try:
        expected = Path(root).resolve() / REPORT_DIR
        if container.resolve() != expected:
            return {"path": relative, "written": False, "problem": f"{REPORT_DIR}/ 解析后逃逸出 root"}
    except OSError as exc:
        return {"path": relative, "written": False, "problem": f"{REPORT_DIR}/ 无法解析：{exc}"}
    identity, problem = _bind_directory(container)
    if identity is None:
        return {"path": relative, "written": False, "problem": f"无法绑定 {REPORT_DIR}/：{problem}"}
    lease, lease_problem = _lease_directory(container)
    if lease is None:
        return {"path": relative, "written": False, "problem": f"无法租用 {REPORT_DIR}/：{lease_problem}"}
    try:
        if lease.identity is not None and lease.identity != identity:
            return {"path": relative, "written": False, "problem": f"{REPORT_DIR}/ 租约绑定的目录身份与 _bind_directory 不一致"}
        if _is_reparse_link(container) or container.resolve() != expected or _dir_changed(container, identity):
            return {"path": relative, "written": False, "problem": f"{REPORT_DIR}/ 在写入前被替换：不创建失败记录"}
        target = container / name
        if target.exists() or target.is_symlink():
            if _is_reparse_link(target) or not target.is_file():
                return {"path": relative, "written": False, "problem": "既有失败记录不是普通文件"}
            try:
                if target.stat().st_nlink > 1:
                    return {"path": relative, "written": False, "problem": "既有失败记录有多个硬链接：不得借共享 inode 覆盖其它文件"}
                if target.read_bytes() == body_bytes:
                    return {"path": relative, "written": False, "attempt": attempt, "same": True}
            except OSError as exc:
                return {"path": relative, "written": False, "problem": f"读既有失败记录失败：{exc}"}
            return {"path": relative, "written": False, "problem": "既有失败记录内容不同：不覆盖、不追加第二条"}
        try:
            descriptor = lease.open_target(container, name, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
        except FileExistsError:
            try:
                if target.is_file() and not _is_reparse_link(target) and target.read_bytes() == body_bytes:
                    return {"path": relative, "written": False, "attempt": attempt, "same": True}
            except OSError:
                pass
            return {"path": relative, "written": False, "problem": "目标在发布时已出现且内容不同：不覆盖"}
        except OSError as exc:
            return {"path": relative, "written": False, "problem": f"建失败记录失败：{exc}"}
        try:
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(body_bytes)
                handle.flush()
                os.fsync(handle.fileno())
        except OSError as exc:
            return {"path": relative, "written": False, "problem": f"写 review.failed 失败：{exc}"}
        if container.resolve() != expected or _dir_changed(container, identity):
            # 写入完成但目录身份变化：不删除已写文件（可能不在预期目录），只报告不可信。
            return {"path": relative, "written": True, "problem": f"{REPORT_DIR}/ 在发布后被替换：结果不可信，请人工确认"}
        return {"path": relative, "written": True, "attempt": attempt}
    finally:
        lease.close()


# --------------------------------------------------------------------------- #
# probe：1–5 组串行探针、首个成功即用、全失败不放行
# --------------------------------------------------------------------------- #


def _artifact_problem(type_value: Any, artifact: Any, artifact_hash: Any) -> tuple[str, str] | None:
    if not isinstance(type_value, str) or not type_value.strip():
        return "E_FIELD_MISSING", "缺 type：通道判定必须点名评审类型"
    if not isinstance(artifact, str) or not artifact.strip():
        return "E_FIELD_MISSING", "缺 artifact：必须是仓库相对 POSIX 路径"
    if "\\" in artifact or ":" in artifact or Path(artifact).is_absolute():
        return "E_FIELD_OUT_OF_RANGE", f"artifact={artifact!r} 必须是仓库相对 POSIX 路径"
    if not _is_hex64(artifact_hash):
        return "E_TYPE_MISMATCH", "artifact_hash 必须是 64 位小写十六进制 sha256"
    return None


def _channels_problem(data: dict[str, Any]) -> tuple[str, str] | None:
    if "channels" not in data:
        return "E_FIELD_MISSING", f"{CONFIG_NAME} 缺 channels 数组"
    channels = data["channels"]
    if not isinstance(channels, list):
        return "E_TYPE_MISMATCH", (
            f"channels 期望数组，实际 {channels.__class__.__name__}"
        )
    if not (MIN_GROUPS <= len(channels) <= MAX_GROUPS):
        return "E_FIELD_OUT_OF_RANGE", (
            f"通道必须是 {MIN_GROUPS}–{MAX_GROUPS} 组（REQ-19），实际 {len(channels)} 组；"
            "条数越界在探针与发起之前拒绝"
        )
    if any(not isinstance(channel, dict) for channel in channels):
        return "E_TYPE_MISMATCH", "channels 的每一项都必须是对象"
    return None


def _timeout(channel: dict[str, Any], global_probe: Any) -> int:
    value = channel.get("timeout_s")
    if _is_int(value) and value >= 1:
        return value
    if isinstance(global_probe, dict) and _is_int(global_probe.get("timeout_s")) \
            and global_probe["timeout_s"] >= 1:
        return global_probe["timeout_s"]
    return 10


def legacy_config_present(root: str | Path) -> bool:
    """旧版 ``reviewers.json`` 在仓库根或 ``CODIST_HOME`` 任一处存在即为真。"""
    if os.path.lexists(Path(root) / CONFIG_NAME):
        return True
    home = os.environ.get("CODIST_HOME")
    return os.path.lexists((Path(home) if home else Path.home() / ".codist") / CONFIG_NAME)


def _agents_probe_data(root: str, type_value: str) -> tuple[dict[str, Any] | None, str, tuple[str, str] | None]:
    from . import agents_config

    try:
        resolved = agents_config.resolve(root, include_legacy=False)
    except agents_config.ConfigError as exc:
        return None, "", (exc.code if exc.code in CODES else "E_FIELD_OUT_OF_RANGE", f"{exc.path} {exc.message}")
    groups = resolved.review.get(type_value) or ()
    if not groups:
        return None, "", ("E_FIELD_MISSING", f"agents.json 缺 review.{type_value} 通道组")
    channels = [{
        "name": f"group-{index + 1}", "kind": group["channel"], "provider": group["provider"], "model": group["model"],
        "effort": group["effort"], "priority": group["priority"], "timeout_s": group["timeout_s"], "_agent_group": group,
    } for index, group in enumerate(groups)]
    return {"schema": CONFIG_SCHEMA, "channels": channels}, resolved.config_digest, None


def probe(*, known_codes: Collection[str], root: str, type: str, artifact: str, artifact_hash: str) -> dict:
    """跑一轮通道探针；第一个成功即用，全失败落 ``review.failed`` 并拒绝放行。"""
    _check_reject_codes(known_codes)
    type_value = type
    if problem := _artifact_problem(type_value, artifact, artifact_hash):
        return _refuse(problem[0], problem[1])
    legacy = type_value != "code" or legacy_config_present(root)
    if legacy:
        data, raw, read_problem = _read_json(Path(root) / CONFIG_NAME)
        if read_problem:
            return _refuse(read_problem[0], read_problem[1])
        assert data is not None
        if schema_problem := _schema_problem(data, CONFIG_SCHEMA):
            return _refuse(schema_problem[0], schema_problem[1])
        config_sha = _sha256(raw)
    else:
        data, config_sha, read_problem = _agents_probe_data(root, type_value)
        if read_problem:
            return _refuse(read_problem[0], read_problem[1])
        assert data is not None
    if channels_problem := _channels_problem(data):
        return _refuse(channels_problem[0], channels_problem[1])
    channels: list[dict[str, Any]] = list(data["channels"])
    prompt_sha, prompt_path, prompt_problem = _prompt_digest(data)
    if prompt_problem:
        return _refuse(prompt_problem[0], prompt_problem[1])
    plan_sha = plan_digest(data)
    if legacy and missing_reuse_declaration(type_value):
        _, refusal = _reuse_binding(root, type_value, config_sha, plan_sha)
        if refusal:
            return refusal

    # 未到点的重复发起先拒：不跑探针、不写第二条失败记录（AC-28/c2）。
    matched, match_problem = _matching_failures(root, artifact, artifact_hash, config_sha)
    if match_problem:
        return _refuse(match_problem[0], match_problem[1])
    previous = _latest_record(matched)
    if previous is not None:
        _at, now, clock_problem = _clock(root)
        if clock_problem:
            return _refuse(clock_problem[0], clock_problem[1])
        if now is None:
            return _refuse("E_FIELD_MISSING", f"有 {previous.get('review_id')} 的 review.failed 记录，但没有注入时钟（--at 或 {CLOCK_NAME}）：判不了退避窗口就不重复发起")
        next_due = _next_due(previous)
        if next_due is None:
            return _refuse("E_FIELD_OUT_OF_RANGE", f"{previous.get('review_id')} 的三段退避（15m/1h/3h）已用尽：先修通道或 operator 显式豁免，不静默重试",
                           {"attempt": previous.get("attempt"), "retry_after": list(RETRY_AFTER)})
        if now < next_due:
            return _refuse("E_FIELD_OUT_OF_RANGE", f"{previous.get('review_id')} 的退避未到点（next_due_at={next_due.isoformat()}，now={now.isoformat()}）：重复发起被拒，不跑探针",
                           {"attempt": previous.get("attempt"), "next_due_at": next_due.isoformat(), "retry_after": list(RETRY_AFTER)})

    global_probe = data.get("probe")
    decision = channel_probe.probe_serial(
        channels, lambda channel: _invoke_transport(channel, timeout_s=_timeout(channel, global_probe)),
        identify=lambda channel: channel_probe.group_id({"vendor": str(channel.get("provider") or ""), "model": str(channel.get("model") or ""),
                                                         "effort": str(channel.get("effort") or ""), "channel": str(channel.get("kind") or "")}),
    )
    attempts = [{"index": index, "name": attempt.name, "ok": attempt.ok, "latency_ms": attempt.latency_ms, "reason": attempt.reason}
                for index, attempt in enumerate(decision.attempts)]
    actual_index = decision.actual_index

    if actual_index is None:
        # 全失败：落 review.failed（不放行），只产生 retry_after；不造常驻调度器。
        # 没有注入时钟就不写 at 为空的记录：那不是可重试的退避事实。
        clock_at, _now, clock_problem = _clock(root)
        if clock_problem:
            return _refuse(clock_problem[0], clock_problem[1])
        if clock_at == "":
            return _refuse("E_FIELD_MISSING", f"全部 {len(channels)} 组探针失败（no_channel），但没有注入时钟（--at 或 {CLOCK_NAME}）：不写 at 为空的 review.failed 记录，不放行",
                           {"reason": "no_channel", "attempts": attempts, "retry_after": list(RETRY_AFTER), "actual_group": None, "released": False})
        written = _write_failure(root, artifact=artifact, artifact_hash=artifact_hash, config_sha=config_sha, attempts=attempts, previous=previous)
        payload = {"reason": "no_channel", "groups": len(channels), "attempts": attempts, "retry_after": list(RETRY_AFTER),
                   "attempt": written.get("attempt", 1), "failed_record": written.get("path", ""), "config_sha256": config_sha,
                   "probe_sha256": plan_sha, "prompt_sha256": prompt_sha, "actual_group": None, "released": False}
        if written.get("problem"):
            payload["failed_record_problem"] = written["problem"]
        return _refuse("E_FIELD_MISSING", f"全部 {len(channels)} 组探针失败（no_channel）：已落 review.failed 且不放行；retry_after={list(RETRY_AFTER)} 秒（15m/1h/3h）", payload)

    clock_at, _now, _clock_problem = _clock(root)
    payload = {"groups": len(channels), "actual_group": {**_channel_view(decision.groups[actual_index], actual_index), "group_id": decision.attempts[actual_index].group_id},
               "actual_group_index": actual_index, "attempts": attempts, "prompt_sha256": prompt_sha, "prompt_path": prompt_path.as_posix(),
               "config_sha256": config_sha, "probe_sha256": plan_sha, "probed_at": clock_at}
    return _result(True, payload=payload)


# --------------------------------------------------------------------------- #
# reuse：严格配置校验 + 代码评审（M8）复用声明
# --------------------------------------------------------------------------- #


def missing_reuse_declaration(type_value: str) -> tuple[str, str] | None:
    return ("E_FIELD_MISSING", f"代码评审（M8）必须复用同一份配置与探针：{REUSE_NAME} 缺 code 复用声明，"
            "不许另写一份配置") if type_value == "code" else None


def _load_declaration(root: str, type_value: str, *, strict_io: bool = False) -> tuple[dict[str, Any] | None, tuple[str, str] | None]:
    data, _, problem = _read_json(Path(root) / REUSE_NAME, optional=True, strict_io=strict_io)
    if data is None:
        return None, problem
    if schema_problem := _schema_problem(data, REUSE_SCHEMA):
        return None, schema_problem
    declarations = data.get("declarations")
    if not isinstance(declarations, dict):
        return None, ("E_TYPE_MISMATCH", f"{REUSE_NAME}.declarations 必须是对象")
    entry = declarations.get(type_value)
    if entry is None:
        return None, None
    if not isinstance(entry, dict) or set(entry) != {"config_sha256", "probe_sha256"}:
        return None, ("E_TYPE_MISMATCH", f"{REUSE_NAME}.declarations.{type_value} 必须恰好有 config_sha256 / probe_sha256")
    for key in ("config_sha256", "probe_sha256"):
        if not _is_hex64(entry.get(key)):
            return None, ("E_TYPE_MISMATCH", f"{REUSE_NAME}.declarations.{type_value}.{key} 必须是 64 位十六进制")
    return entry, None


def _reuse_binding(root: str, type_value: str, config_sha: str, plan_sha: str) -> tuple[dict | None, dict | None]:
    declaration, declaration_problem = _load_declaration(root, type_value)
    declaration_problem = declaration_problem or (missing_reuse_declaration(type_value) if declaration is None else None)
    if declaration_problem:
        return None, _refuse(*declaration_problem)
    if declaration is not None:
        for key, actual in (("config_sha256", config_sha), ("probe_sha256", plan_sha)):
            if declaration[key] != actual:
                return None, _refuse(
                    "E_FIELD_OUT_OF_RANGE",
                    f"复用声明 {REUSE_NAME}.declarations.{type_value}.{key}={declaration[key]} 与本树实际 {actual} 不可比：两份配置之间漂移；代码评审不得另写配置/探针",
                    {"declared": declaration[key], "actual": actual, "config_sha256": config_sha, "probe_sha256": plan_sha},
                )
    return declaration, None


def reuse(*, known_codes: Collection[str], root: str, type: str, artifact: str, artifact_hash: str) -> dict:
    """校验旧布局；代码评审复用声明须绑定同一字节快照及探针计划。"""
    _check_reject_codes(known_codes)
    type_value = type
    if problem := _artifact_problem(type_value, artifact, artifact_hash):
        return _refuse(*problem)
    data, raw, read_problem = _read_json(Path(root) / CONFIG_NAME)
    if read_problem:
        return _refuse(*read_problem)
    if findings := config_findings(data):
        return _findings_refusal(findings)
    config_sha, plan_sha = _sha256(raw), plan_digest(data)
    prompt_sha, _, prompt_problem = _prompt_digest(data)
    if prompt_problem:
        return _refuse(*prompt_problem)
    declaration, refusal = _reuse_binding(root, type_value, config_sha, plan_sha)
    if refusal:
        return refusal
    return _result(True, payload={"type": type_value, "groups": len(data["channels"]), "config_sha256": config_sha,
                                  "probe_sha256": plan_sha, "prompt_sha256": prompt_sha, "dedicated_config": False,
                                  "shared": True, "declaration": declaration})


# --------------------------------------------------------------------------- #
# backoff：全失败后的 15m / 1h / 3h 三段；只产生 retry_after，不调度
# --------------------------------------------------------------------------- #


def _readonly_prompt(text: str, answer_path: str, channel: str) -> str:
    notes = {
        "codex": (f"当前为只读沙盒（无法写盘，勿尝试写入 {answer_path}）：请把完整三栏 JSON 对象本身放进末尾要求的 JSON receipt 的 \"result\" 字段，"
                  "不要把 result 序列化成字符串。receipt 形如 "
                  '{"request_hash":"...","result":{"lenses":{...},"findings":[...]}}；不要用 markdown 代码块包裹最外层 receipt。'),
        "agy": f"当前为只读沙盒（无法写盘，勿尝试写入 {answer_path}）：请在最终文本回复中直接输出完整三栏 JSON 对象，并按末尾要求完成 JSON receipt。",
    }
    note = notes.get(channel, f"当前为只读沙盒（无法写盘，勿尝试写入 {answer_path}；离线/可写兼容通道仍可用该路径）：请直接输出完整三栏 JSON 对象。")
    lines = text.split("\n", 2)
    if lines:
        lines[0] = f"{lines[0].split('。', 1)[0]}。{note}"
    if len(lines) > 1:
        lines[1] = lines[1].replace("不要在消息中回正文；", "").replace("作答文件必须是", "作答必须是")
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
    if pure_fixture:
        ordered = ordered[:1]
    failures: list[dict[str, Any]] = []
    fb_probes: list[dict[str, Any]] = []
    def _record_fail(idx: int, grp: dict[str, Any], reason: str) -> None:
        failures.append({"group_index": idx, "priority": grp.get("priority"), "channel": _trim_utf8(str(grp.get("channel") or ""), 32),
                         "provider": _trim_utf8(str(grp.get("provider") or ""), 48), "model": _trim_utf8(str(grp.get("model") or ""), 64),
                         "reason": _trim_utf8(reason, 180)})
    def _tag(item: dict[str, Any]) -> str:
        return f"priority={item['priority']} {item['channel']}/{item['provider']}/{item['model']}"
    for idx, group, proof in ordered:
        channel_name = str(group.get("channel") or "")
        if proof is None:
            try:
                proof = _readonly_proof(group, idx)
            except review_lenses.LensError as exc:
                _record_fail(idx, group, f"只读校验未过：{exc.detail}")
                continue
            if execute is channel_adapter.execute:
                attempt = channel_adapter._default.probe(group).attempts[0]
                fb_probes.append({"group_index": idx, "name": f"group-{idx + 1}", "config_source": "agents",
                                  "provider": _trim_utf8(str(group.get("provider") or ""), 48),
                                  "model": _trim_utf8(str(group.get("model") or ""), 64),
                                  "ok": attempt.ok, "latency_ms": attempt.latency_ms, "reason": attempt.reason})
                if not attempt.ok:
                    _record_fail(idx, group, f"回退探针失败：{attempt.reason or 'probe_failed'}")
                    continue
        with tempfile.TemporaryDirectory(prefix="codist-review-") as directory:
            log_dir = Path(directory)
            path = log_dir / review_lenses.ANSWER_FILE
            raw_prompt = prompt(str(path))
            snap_ctx, is_delta = _prompt_context(raw_prompt)
            exec_result = execute(group, request(log_dir.name, _readonly_prompt(raw_prompt, str(path), channel_name), log_dir, read_only=True))
            if exec_result is not None and not getattr(exec_result, "ok", True):
                _record_fail(idx, group, f"执行失败：{channel_adapter.result_summary(exec_result, root=log_dir)}")
                continue
            candidates = list(channel_adapter.read_channel_outputs(channel_name, exec_result, root=log_dir, max_bytes=review_lenses.MAX_ANSWER_BYTES))
            if channel_name not in ("codex", "agy") and (file_raw := channel_adapter.read_bounded_file(path, root=log_dir, limit=review_lenses.MAX_ANSWER_BYTES)) is not None:
                candidates.append((review_lenses.ANSWER_FILE, file_raw))
            diags: list[str] = []
            for source, raw in candidates:
                extracted, problem = _extract_lenses(raw, strict_shape=not pure_fixture, ctx=snap_ctx, is_delta=is_delta, evaluator=evaluator)
                if extracted is not None:
                    if failures:
                        proof = {**proof, "fallback_from": [item["group_index"] for item in failures]}
                        if isinstance(probe_result, dict):
                            probe_result.setdefault("initial_group_index", primary_idx)
                            probe_result.setdefault("initial_group", probe_result.get("actual_group"))
                            probe_result["actual_group_index"] = idx
                            probe_result["actual_group"] = {
                                **_channel_view({**group, "kind": channel_name}, idx),
                                "group_id": channel_probe.group_id({"vendor": str(group.get("provider") or ""), "model": str(group.get("model") or ""),
                                                                    "effort": str(group.get("effort") or ""), "channel": channel_name}),
                            }
                            probe_result["fallback"] = failures[:MAX_GROUPS]
                            if fb_probes:
                                probe_result["fallback_probes"] = fb_probes[:MAX_GROUPS]
                        print(f"[review_channel] fallback to priority={group.get('priority')} {channel_name}/{group.get('model')} after {len(failures)} failed channel(s): {failures[-1]['reason']}", file=sys.stderr)
                    return extracted, proof
                diags.append(f"{source}: {problem}")
            _record_fail(idx, group, "；".join(diags[:2]) if diags else "无通道输出且未写入 lens-answer.json(0B)")
    if isinstance(probe_result, dict) and fb_probes:
        probe_result["fallback_probes"] = fb_probes[:MAX_GROUPS]
    summary = "；".join(f"[{_tag(item)}] {item['reason']}" for item in failures)
    raise review_lenses.LensError(review_lenses.MISSING, "/lenses", f"通道没提供结构化作答（已尝试 {len(failures)} 路全部失败）：{summary}")


def verify_run_channel(text, proof):
    probe = json.loads(text.partition("```json\n")[2].partition("\n```")[0])["probe"]
    choice = probe["actual_group"]
    if probe["actual_group_index"] != proof["group_index"] or any(choice[key] != proof[key] for key in ("provider", "model")):
        raise review_lenses.LensError(review_lenses.STALE, "/reviewer/channel", "声明通道与探针实际选组不一致")


def rename_no_clobber(source: Path, target: Path) -> None:
    """Commit a file atomically without replacement or a second visible link."""
    if os.name == "nt":
        return os.rename(source, target)
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform == "linux" and hasattr(libc, "renameat2"):
        status = libc.renameat2(-100, os.fsencode(source), -100, os.fsencode(target), 1)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        status = libc.renamex_np(os.fsencode(source), os.fsencode(target), 4)
    else:
        raise OSError("atomic no-replace rename is unavailable")
    if status:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), target)


def publish_run_files(root, candidate, checked_path, publish_batch):
    """Hold the code round lock through the entire publication transaction."""
    if candidate is None:
        return publish_batch()
    lock = checked_path(root, candidate.rsplit("/", 1)[0] + "/.publish.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+b") as handle:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise review_lenses.LensError("E_CAPABILITY", candidate, "同一派发轮次正在发布，稍后重试") from exc
        return publish_batch()


def _already_dispatched(root: str, data: dict[str, Any]) -> tuple[bool | None, tuple[str, str] | None]:
    """该失败记录的这一轮是否已经有 ``review.requested``（避免同一轮重复 tick）。"""
    target_id = dispatch_review_id(data)
    try:
        from .ledger_store import Ledger
        events = Ledger(root).verified_events()
    except Exception as exc:  # noqa: BLE001 - 读不了账本就不能判“没派发”
        return None, ("E_SEGMENT_TAMPERED", f"读账本失败，判不了 {target_id} 是否已派发：{exc.__class__.__name__}: {exc}")
    for event in events:
        if event.get("type") == "review.requested" and isinstance(p := event.get("payload"), dict) and p.get("review_id") == target_id:
            return True, None
    return False, None


def backoff(*, known_codes: Collection[str], root: str, at: str = "") -> dict:
    """读 ``review.failed`` 记录并算到期：``due`` 交给 ``tick`` 重试，未到点只等待。

    - 记录缺 ``retry_after`` 任意一段 → ``E_FIELD_MISSING``（W-05），不继续发起；
    - ``at`` 是命令行注入的带时区 ISO-8601；缺省时读 ``<root>/review-clock.json``，
      两者都没有就 fail-closed（不读墙钟）；
    - 同一 ``(review_id, artifact, artifact_sha256)`` 只按**最新**记录算，旧记录不重放；
    - ``payload.retry_after`` 恒为恰好三段非负整数秒（T07 的严格合同）。
    """
    _check_reject_codes(known_codes)
    if not isinstance(root, str) or not root.strip():
        return _refuse("E_FIELD_MISSING", "缺 root：配置/账本/报告的唯一读取基必须存在")
    now: datetime | None = None
    clock_source = "at"
    if at != "":
        if not isinstance(at, str): return _refuse("E_TYPE_MISMATCH", "at 必须是带时区的 ISO-8601 字符串")
        if (now := _parse_offset(at)) is None: return _refuse("E_FIELD_OUT_OF_RANGE", f"at={at!r} 必须是带时区的 ISO-8601；不读墙钟")
    records: list[tuple[Path, dict[str, Any]]] = []
    for path, data in _failure_records(root):
        if "__problem__" in data: return _refuse(data["__problem__"][0], data["__problem__"][1])
        if findings := _failure_findings(data):
            first = findings[0]
            return _refuse(first["code"], f"{path.name}：{first['path']} {first['message']}", {"record": path.name})
        records.append((path, data))
    if not records:
        return _result(True, payload={"due": [], "waiting": [], "exhausted": [], "dispatched": [], "retry_after": list(RETRY_AFTER),
                                      "records": 0, "clock": at if isinstance(at, str) else "", "clock_source": "at" if at != "" else ""})
    if now is None:
        clock_at, parsed, clock_problem = _clock(root)
        if clock_problem: return _refuse(clock_problem[0], clock_problem[1])
        if parsed is None: return _refuse("E_FIELD_MISSING", f"有退避记录但没有注入时钟（--at 或 {CLOCK_NAME}）：判不了是否到点，不继续发起")
        now, clock_source = parsed, CLOCK_NAME

    latest: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    latest_at: dict[tuple[str, str, str, str], datetime] = {}
    for _path, data in records:
        key = (str(data.get("review_id", "")), str(data.get("artifact", "")), str(data.get("artifact_sha256", "")), str(data.get("config_sha256", "")))
        parsed = _parse_offset(data.get("at"))
        if parsed is None: continue  # pragma: no cover - _failure_findings 已拒绝
        if key not in latest or parsed >= latest_at[key]: latest[key], latest_at[key] = data, parsed
    due: list[str] = []
    waiting, exhausted, dispatched = [], [], []
    for key in sorted(latest):
        data = latest[key]
        attempt, dispatch_id, next_due = int(data["attempt"]), dispatch_review_id(data), _next_due(data)
        if next_due is None:
            exhausted.append({"review_id": dispatch_id, "attempt": attempt, "retry_after": list(data["retry_after"]), "reason": "退避三段（15m/1h/3h）已用尽"}); continue
        already, dispatch_problem = _already_dispatched(root, data)
        if dispatch_problem: return _refuse(dispatch_problem[0], dispatch_problem[1], {"record": key[0]})
        if already: dispatched.append({"review_id": dispatch_id, "attempt": attempt, "retry_after": list(data["retry_after"])}); continue
        if now >= next_due:
            if dispatch_id not in due: due.append(dispatch_id)
        else: waiting.append({"review_id": dispatch_id, "attempt": attempt, "next_due_at": next_due.isoformat(), "retry_after": list(data["retry_after"])})
    return _result(True, payload={"due": sorted(due), "waiting": waiting, "exhausted": exhausted, "dispatched": dispatched,
                                  "retry_after": list(RETRY_AFTER), "records": len(records), "clock": now.isoformat(), "clock_source": clock_source})
