"""Layered runtime configuration shared by review and worker channels."""

from __future__ import annotations

import json
import os
import re
import stat
from collections.abc import Iterator, Mapping
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path
from secrets import token_hex
from types import MappingProxyType
from typing import Any

from . import channel_probe, review_lenses, review_schema, supervisor_config, worker_config
from .canonical import canonical_bytes, content_hash, sha256_hex

REVIEW_TYPES = review_schema.TYPES
WORKER_TYPES = tuple(worker_config._TYPE_MAP)
_IDENTITY_FIELDS = ("channel", "provider", "model", "effort")
_SAFE_IDENTITY = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*(?:/[A-Za-z0-9_][A-Za-z0-9_.-]*)*")
_CREDENTIAL_PREFIX = re.compile(
    r"(?:^|/)(?:sk[-_]|rk[-_]|hf_|gh[pousr]_|github_pat_|glpat[-_]|xox[baprs]-|"
    r"(?:oauth|token|pat|api[-_]key|sess)[-_]|(?:akia|asia)[a-z0-9]{16}|"
    r"aiza[a-z0-9_-]{35}|ya29\.|eyJ[a-z0-9_-]+\.)", re.IGNORECASE,
)
_OPAQUE_IDENTITY = re.compile(r"(?:^|/|[_-])[A-Za-z0-9]{24,}(?:$|/|[_-])")
_UUID_IDENTITY = re.compile(r"(?<![a-f0-9])[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}(?![a-f0-9])", re.IGNORECASE)
_BOOTSTRAP_IDENTITY = re.compile(r"(?<![a-z0-9])[a-z0-9]{6}\.[a-z0-9]{16}(?![a-z0-9])", re.IGNORECASE)
_CHANNELS = channel_probe.CHANNELS | {"agy", "custom-cli", "fake"}
_GROUP_FIELDS = {*_IDENTITY_FIELDS, "project", "timeout_s", "priority", "argv", "read_only"}
_SECTIONS = {"defaults", "review", "worker", "supervisor", "max_self_review_rounds"}

class ConfigError(ValueError):
    def __init__(self, code: str, path: str, message: str) -> None:
        self.code, self.path, self.message = code, path, message
        super().__init__(f"{code}: {path}: {message}")

class ConfigWriteConflict(ConfigError):
    def __init__(self) -> None:
        super().__init__("E_CONFIG_WRITE_CONFLICT", "/agents.json",
                         "replacement completed in the original directory, but the configured directory moved")
@dataclass(frozen=True, slots=True)
class ResolvedConfig:
    review: Mapping[str, tuple[channel_probe.Group, ...]]
    worker: Mapping[str, tuple[channel_probe.Group, ...]]
    max_self_review_rounds: int
    supervisor: supervisor_config.SupervisorConfig
    config_digest: str

    def receipt(self, group: channel_probe.Group) -> dict[str, Any]:
        return {"config_digest": self.config_digest, "actual": _identity(group)}

def _identity(group: channel_probe.Group) -> dict[str, str]:
    return {field: _public_identity(group[field]) for field in _IDENTITY_FIELDS}

def _public_identity(value: str) -> str:
    """Export public identifier syntax, never known credential or opaque identifier forms."""
    if not value:
        return ""
    if (_SAFE_IDENTITY.fullmatch(value) and not _CREDENTIAL_PREFIX.search(value)
            and not _OPAQUE_IDENTITY.search(value) and not _UUID_IDENTITY.search(value)
            and not _BOOTSTRAP_IDENTITY.search(value)):
        return value
    return "[redacted]"

def _digest_view(group: channel_probe.Group) -> dict[str, Any]:
    return {**_identity(group), "timeout_s": group["timeout_s"], "priority": group["priority"]}

def global_path() -> Path:
    home = os.environ.get("CODIST_HOME")
    return (Path(home) if home else Path.home() / ".codist") / "agents.json"

def project_path(root: Path) -> Path:
    return root / ".codist" / "agents.json"

def project_root(project: str, root: Path | None) -> Path:
    if project != "current" or root is not None:
        explicit = Path(project) if project != "current" else root
        if explicit.is_dir():
            return explicit.resolve()
        raise ConfigError("E_FIELD_OUT_OF_RANGE", "/project", "expected an existing project directory")
    start, global_directory = Path.cwd().resolve(), global_path().parent.resolve()
    for candidate in (start, *start.parents):
        marker = candidate / ".codist"
        if (candidate / ".git").exists() or (marker.is_dir() and marker.resolve() != global_directory):
            return candidate
    raise ConfigError("E_FIELD_MISSING", "/project", "project root not found; pass --root")

def _read(path: Path, label: str) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except UnicodeError:
        raise ConfigError("E_TYPE_MISMATCH", label, "expected UTF-8 configuration") from None
    except OSError:
        raise ConfigError("E_INTERNAL", label, "cannot read configuration") from None
    return parse(raw, label)

def parse(raw: str, label: str = "agents.json") -> dict[str, Any]:
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise ConfigError("E_TYPE_MISMATCH", label, "invalid JSON") from None
    if not isinstance(data, dict):
        raise ConfigError("E_TYPE_MISMATCH", label, "expected a JSON object")
    return data

def _positive(value: object, path: str) -> int:
    if type(value) is not int:
        raise ConfigError("E_TYPE_MISMATCH", path, "expected an integer")
    if value < 1:
        raise ConfigError("E_FIELD_OUT_OF_RANGE", path, "expected a positive integer")
    return value

def _string(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError("E_TYPE_MISMATCH", path, "expected a nonempty string")
    return value


def _groups(value: object, root: Path, path: str) -> tuple[channel_probe.Group, ...]:
    if not isinstance(value, list):
        raise ConfigError("E_TYPE_MISMATCH", path, "expected a list of groups")
    if not channel_probe.MIN_GROUPS <= len(value) <= channel_probe.MAX_GROUPS:
        raise ConfigError("E_FIELD_OUT_OF_RANGE", path, "expected 1-5 groups")
    groups = []
    priorities = set()
    for index, entry in enumerate(value):
        location = f"{path}/{index}"
        if not isinstance(entry, dict):
            raise ConfigError("E_TYPE_MISMATCH", location, "expected a group object")
        if entry.keys() - _GROUP_FIELDS:
            raise ConfigError("E_FIELD_OUT_OF_RANGE", location, "unrecognized group field")
        missing = (set(_IDENTITY_FIELDS) | {"timeout_s", "priority"}) - entry.keys()
        if missing:
            raise ConfigError("E_FIELD_MISSING", location, f"missing {', '.join(sorted(missing))}")
        group = {field: _string(entry[field], f"{location}/{field}") for field in _IDENTITY_FIELDS}
        if group["channel"] not in _CHANNELS:
            raise ConfigError("E_FIELD_OUT_OF_RANGE", f"{location}/channel", "unknown channel")
        for field in ("timeout_s", "priority"):
            group[field] = _positive(entry[field], f"{location}/{field}")
        if group["priority"] in priorities:
            raise ConfigError("E_FIELD_OUT_OF_RANGE", f"{location}/priority", "duplicate priority")
        priorities.add(group["priority"])
        project = _string(entry.get("project", "current"), f"{location}/project")
        group["project"] = str(root if project == "current" else root / project)
        if "argv" in entry:
            argv = entry["argv"]
            if not isinstance(argv, list) or not argv or any(not isinstance(arg, str) for arg in argv):
                raise ConfigError("E_TYPE_MISMATCH", f"{location}/argv", "expected a nonempty string list")
            group["argv"] = tuple(argv)
        groups.append(MappingProxyType(group | {"read_only": entry["read_only"] is True} if "read_only" in entry else group))
    return channel_probe.ordered_groups(groups)


def _layer(data: dict[str, Any], root: Path, label: str) -> dict[str, Any]:
    if data.keys() - _SECTIONS:
        raise ConfigError("E_FIELD_OUT_OF_RANGE", label, "unrecognized configuration section")
    parsed = review_lenses.review_defaults(data.get("defaults"))
    for key in ("defaults", "review"):
        if key in data and (key != "defaults" or "review_read_only" not in parsed):
            parsed[key] = _groups(data[key], root, f"{label}/{key}")
    if "worker" in data:
        workers = data["worker"]
        if not isinstance(workers, dict):
            raise ConfigError("E_TYPE_MISMATCH", f"{label}/worker", "expected an object of worker roles")
        if workers.keys() - set(WORKER_TYPES):
            raise ConfigError("E_FIELD_OUT_OF_RANGE", f"{label}/worker", "unrecognized worker role")
        parsed["worker"] = {
            role: _groups(workers[role], root, f"{label}/worker/{role}")
            for role in WORKER_TYPES if role in workers
        }
    if "supervisor" in data:
        parsed["supervisor"] = supervisor_config.parse_layer(data["supervisor"], f"{label}/supervisor", error=ConfigError)
    if "max_self_review_rounds" in data:
        parsed["max_self_review_rounds"] = _positive(
            data["max_self_review_rounds"], f"{label}/max_self_review_rounds",
        )
    return parsed


def _legacy_review(root: Path) -> dict[str, tuple[channel_probe.Group, ...]]:
    from . import review_channel

    path = root / review_channel.CONFIG_NAME
    data, raw, problem = review_channel._read_json(path, optional=True, strict_io=True)
    if problem:
        raise ConfigError(problem[0], review_channel.CONFIG_NAME, "cannot load legacy review configuration")
    if data is None:
        return dict.fromkeys(REVIEW_TYPES, ())
    findings = review_channel.config_findings(data)
    if findings:
        raise ConfigError(findings[0]["code"], review_channel.CONFIG_NAME, "invalid legacy review configuration")
    expected = {"config_sha256": sha256_hex(raw), "probe_sha256": review_channel.plan_digest(data)}
    groups = tuple(MappingProxyType({
        "channel": group["kind"], "provider": group.get("provider", ""), "model": group["model"],
        "effort": group["effort"], "project": str(root), "timeout_s": group["timeout_s"],
        "priority": group["priority"], "legacy_probe": MappingProxyType(group.get("probe") or {}),
    }) for group in channel_probe.ordered_groups(data["channels"]))
    choices = {}
    for role in REVIEW_TYPES:
        declaration, problem = review_channel._load_declaration(str(root), role, strict_io=True)
        if problem:
            raise ConfigError(problem[0], review_channel.REUSE_NAME, "invalid legacy reuse declaration")
        if declaration is not None and declaration != expected:
            raise ConfigError("E_FIELD_OUT_OF_RANGE", review_channel.REUSE_NAME, "legacy reuse digest mismatch")
        choices[role] = () if declaration is None and review_channel.missing_reuse_declaration(role) else groups
    return choices


def _legacy_worker(root: Path, role: str) -> tuple[channel_probe.Group, ...]:
    location = f"worker/{role}"
    try:
        legacy = channel_probe.load_worker_plan(root, role)
    except channel_probe.WorkerPlanMissing:
        try:
            mode = (root / "worker").stat().st_mode
        except FileNotFoundError:
            return ()
        except OSError:
            raise ConfigError("E_INTERNAL", location, "cannot read legacy worker configuration") from None
        if not stat.S_ISDIR(mode):
            raise ConfigError("E_INTERNAL", location, "legacy worker configuration parent is not a directory") from None
        return ()
    except OSError:
        raise ConfigError("E_INTERNAL", location, "cannot read legacy worker configuration") from None
    except channel_probe.ChannelConfigError as exc:
        if isinstance(exc.__cause__, OSError):
            raise ConfigError("E_INTERNAL", location, "cannot read legacy worker configuration") from None
        raise ConfigError("E_CHANNEL_CONFIG", location, "invalid legacy worker configuration") from None
    return tuple(MappingProxyType({
        "channel": group["channel"], "provider": group["vendor"], "model": group["model"],
        "effort": group["effort"], "project": str(root), "timeout_s": None,
        "priority": group.get("priority", index),
    }) for index, group in enumerate(legacy.groups, start=1))


def resolve(
    root: str | Path, *, replacement: tuple[str, dict[str, Any]] | None = None, include_legacy: bool = True,
) -> ResolvedConfig:
    """Resolve the explicit project root, optionally validating an unsaved layer."""
    root = Path(root).resolve()
    layers = []
    for scope, path in (("global", global_path()), ("project", project_path(root))):
        data = replacement[1] if replacement and replacement[0] == scope else _read(path, scope)
        layers.append(_layer(data, root, scope))
    base, project = layers
    effective = base | project
    defaults = effective.get("defaults", ())
    review_groups = effective.get("review", defaults)
    review = _legacy_review(root) if include_legacy and not review_groups else dict.fromkeys(REVIEW_TYPES, review_groups)
    if effective.get("review_read_only") is True:
        review = {role: tuple(MappingProxyType({"read_only": True, **group}) for group in groups) for role, groups in review.items()}
    overrides = base.get("worker", {}) | project.get("worker", {})
    worker = {role: overrides.get(role, defaults) for role in WORKER_TYPES}
    if include_legacy:
        worker = {role: groups or _legacy_worker(root, role) for role, groups in worker.items()}
    limit = effective.get("max_self_review_rounds", 3)
    supervisor = supervisor_config.resolve_layers(base.get("supervisor"), project.get("supervisor"))
    digest = content_hash({
        "review": {role: [_digest_view(group) for group in groups] for role, groups in review.items()},
        "worker": {role: [_digest_view(group) for group in groups] for role, groups in worker.items()},
        "max_self_review_rounds": limit,
    } | ({"supervisor": supervisor.view()} if supervisor.present else {}))
    return ResolvedConfig(MappingProxyType(review), MappingProxyType(worker), limit, supervisor, digest)


def _linked(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _directory_identity(path: Path) -> tuple[int, int]:
    info = path.lstat()
    if _linked(info) or not stat.S_ISDIR(info.st_mode):
        raise ConfigError("E_CAPABILITY", "/agents.json", "configuration directory is not a real directory")
    return info.st_dev, info.st_ino


@contextmanager
def _windows_directory(path: Path) -> Iterator[None]:
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    share_read_write = 0x00000001 | 0x00000002
    open_directory_without_following_links = 0x02000000 | 0x00200000
    handle = create(str(path), 0x80000000, share_read_write, None, 3,
                    open_directory_without_following_links, None)
    if handle in (None, ctypes.c_void_p(-1).value):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        _directory_identity(path)
        yield
    finally:
        close(handle)


@contextmanager
def _pin_directory(path: Path) -> Iterator[int | None]:
    """Use non-delete-sharing Windows handles or no-follow POSIX directory descriptors."""
    with ExitStack() as stack:
        parts = path.parts
        current = Path(path.anchor)
        if os.name == "nt":
            stack.enter_context(_windows_directory(current))
            for part in parts[1:]:
                current /= part
                current.mkdir(exist_ok=True)
                stack.enter_context(_windows_directory(current))
            yield None
            return
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        directory_fd = os.open(current, flags)
        stack.callback(os.close, directory_fd)
        for part in parts[1:]:
            try:
                os.mkdir(part, dir_fd=directory_fd)
            except FileExistsError:
                pass
            info = os.stat(part, dir_fd=directory_fd, follow_symlinks=False)
            if _linked(info) or not stat.S_ISDIR(info.st_mode):
                raise ConfigError("E_CAPABILITY", "/agents.json", "configuration directory is not a real directory")
            directory_fd = os.open(part, flags, dir_fd=directory_fd)
            stack.callback(os.close, directory_fd)
        yield directory_fd


def _check_directory(path: Path, identity: tuple[int, int]) -> None:
    try:
        current = _directory_identity(path)
    except OSError:
        current = None
    if current != identity:
        raise ConfigError("E_CAPABILITY", "/agents.json", "configuration directory changed before publishing")


def _publish(path: Path, data: bytes, directory_fd: int | None) -> None:
    """Bind the rename to the same directory; never report success after a detected move."""
    identity = _directory_identity(path.parent)
    if directory_fd is not None:
        info = os.fstat(directory_fd)
        if identity != (info.st_dev, info.st_ino):
            raise ConfigError("E_CAPABILITY", "/agents.json", "configuration directory changed before writing")
    target = path if directory_fd is None else Path(path.name)
    try:
        info = os.stat(target, dir_fd=directory_fd, follow_symlinks=False)
    except FileNotFoundError:
        pass
    else:
        if _linked(info):
            raise ConfigError("E_CAPABILITY", "/agents.json", "linked configuration target is not writable")
    temporary = target.with_name(f".agents-{token_hex(16)}.tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600,
                 dir_fd=directory_fd)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        _check_directory(path.parent, identity)
        os.replace(temporary, target, src_dir_fd=directory_fd, dst_dir_fd=directory_fd)
        try:
            _check_directory(path.parent, identity)
        except ConfigError:
            raise ConfigWriteConflict() from None
    finally:
        try:
            os.unlink(temporary, dir_fd=directory_fd)
        except FileNotFoundError:
            pass


def write(root: str | Path, scope: str, data: dict[str, Any]) -> ResolvedConfig:
    """Validate the replacement layer and atomically publish only agents.json."""
    root = Path(root).resolve()
    if scope not in ("global", "project"):
        raise ConfigError("E_FIELD_OUT_OF_RANGE", "/scope", "expected global or project")
    global_destination = global_path()
    project_destination = project_path(root)
    path = Path(os.path.abspath(global_destination if scope == "global" else project_destination))
    try:
        if project_destination.resolve() == global_destination.resolve():
            raise ConfigError("E_CAPABILITY", "/scope", "project and global configuration destinations overlap")
        resolved = resolve(root, replacement=(scope, data))
        body = canonical_bytes(data) + b"\n"
        with _pin_directory(path.parent) as directory_fd:
            _publish(path, body, directory_fd)
    except (OSError, RuntimeError, UnicodeError):
        raise ConfigError("E_INTERNAL", "/agents.json", "cannot write configuration") from None
    return resolved
