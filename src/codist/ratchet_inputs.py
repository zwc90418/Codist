"""Verified file and ledger inputs for the ARCH ratchet gate."""

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import arch_layers, arch_review, arch_schema, arch_snapshot
from .canonical import sha256_hex as hash_bytes
from .ledger_core import (
    ARCH_MODULE_PROVISIONAL, LedgerError, PayloadSchemaError, ZERO_HASH,
    allowed_roles, effective_arch_registration, provisional_layer_violations, provisional_module_layers, verify_chain,
)
from .ledger_shapes import RATCHET_ARCH


HEAD_SCHEMA = "codist/ledger-head@1"
HEAD_KEYS = frozenset({"schema", "segment", "first_seq", "last_seq", "last_hash"})
_SEGMENT = re.compile(r"segment-([0-9]{6,})\.jsonl\Z")


def _refusal(segment: str, seq: int, detail: str, code: str = "E_SEGMENT_TAMPERED") -> LedgerError:
    return LedgerError(f"{segment} seq={seq}: {detail}", code=code)


def _segment_name(first_seq: int | None = None) -> str:
    stem = "current" if first_seq is None else f"archive/segment-{first_seq:06d}"
    return f"{stem}.jsonl"


def _safe_segment(segment: str) -> bool:
    if segment == _segment_name():
        return True
    if not segment.startswith("archive/"):
        return False
    match = _SEGMENT.fullmatch(segment[8:])
    return match is not None and int(match[1]) > 0 and segment == _segment_name(int(match[1]))


class VerifiedLedgerReader:
    """Read-only ledger IO, shared by the writer and ARCH startup."""

    def __init__(self, root: str | Path) -> None:
        self.dir = Path(root) / "ledger"
        self.path = self.dir / _segment_name()
        self.head_path = self.dir / "HEAD.json"
        self._initializing = False

    def _segments(self) -> list[str]:
        if not self.dir.exists():
            return []
        if not self.path.is_file():
            # register 的外层事务先拿锁，再决定是否写第一条事件。
            # 仅当前持锁实例的新账本初始化允许没有任何段或 HEAD。
            if self._initializing and not self.head_path.exists() and not (self.dir / "archive").exists():
                return []
            raise _refusal(_segment_name(), 1, "当前段缺失")
        if self.path.is_symlink():
            raise _refusal(_segment_name(), 1, "段不能是符号链接")
        archive = self.dir / "archive"
        names = []
        if archive.exists():
            if not archive.is_dir() or archive.is_symlink():
                raise _refusal("archive", 1, "归档目录无效")
            for path in sorted(archive.iterdir(), key=lambda item: item.name):
                name = f"archive/{path.name}"
                if not _safe_segment(name) or not path.is_file() or path.is_symlink():
                    raise _refusal(name, 1, "归档段名或文件无效/重名")
                names.append(name)
        names.sort(key=lambda name: int(_SEGMENT.fullmatch(name[8:])[1]))
        return names + [_segment_name()]

    def _read_segment(self, segment: str, expected: int) -> list[dict[str, Any]]:
        records = []
        try:
            with (self.dir / segment).open("r", encoding="utf-8", newline="") as handle:
                for line in handle:
                    try:
                        event = json.loads(line)
                    except (ValueError, UnicodeError) as exc:
                        raise _refusal(segment, expected, "事件不是合法 JSON") from exc
                    if not isinstance(event, dict):
                        raise _refusal(segment, expected, "事件不是 JSON 对象")
                    seq = event.get("seq")
                    if type(seq) is not int or seq != expected:
                        raise _refusal(segment, expected, f"seq 空洞或重复，实际为 {seq!r}")
                    records.append(event)
                    expected += 1
        except (OSError, UnicodeError) as exc:
            raise _refusal(segment, expected, "段缺失或无法读取 UTF-8") from exc
        if segment != _segment_name() and (not records or segment != _segment_name(records[0]["seq"])):
            raise _refusal(segment, expected - len(records), "段名与首 seq 不符或归档段为空")
        return records

    def _scan(self) -> list[tuple[str, list[dict[str, Any]]]]:
        scanned = []
        expected = 1
        names = self._segments()
        for segment in names:
            records = self._read_segment(segment, expected)
            scanned.append((segment, records))
            expected += len(records)
        head = self._read_head()
        if names and head:
            segment = head["segment"]
            if not _safe_segment(segment):
                raise _refusal("HEAD.json", head["last_seq"], "HEAD.segment 必须是账本内的规范相对段名", "E_HEAD_MISMATCH")
            if segment not in names:
                raise _refusal(segment, head["last_seq"], "HEAD 所指段缺失")
        return scanned

    def events(self) -> list[dict[str, Any]]:
        """按 seq 读取全部段，只验证结构与连续性，不检查哈希链。"""
        return [event for _, records in self._scan() for event in records]

    def _verify_scanned(self, scanned: list[tuple[str, list[dict[str, Any]]]]) -> int:
        expected, previous = 1, ZERO_HASH
        arch_history: dict[str, list[dict[str, Any]]] = {}
        for segment, records in scanned:
            # 逐条定位拒绝，使封套/payload 错误也带真实段名与 seq。
            for event in records:
                try:
                    verify_chain([event], first_seq=expected, prev_hash=previous)
                    if event["type"] == "arch.registered":
                        arch_id = event["payload"]["arch_id"]
                        history = arch_history.setdefault(arch_id, [])
                        history.append(event)
                        effective_arch_registration(history, arch_id)
                    elif event["type"] == ARCH_MODULE_PROVISIONAL:
                        obj, payload = event["object"], event["payload"]
                        history = arch_history.setdefault(obj["id"], [])
                        registration = effective_arch_registration(history, obj["id"])
                        layers, module_layers = provisional_arch_inputs(self.dir.parent, obj, registration)
                        module_layers.update(provisional_module_layers(history, registration))
                        issues = provisional_layer_violations(
                            payload["module"], payload["layer"], layers=layers, module_layers=module_layers,
                        )
                        if issues:
                            raise PayloadSchemaError(f"{ARCH_MODULE_PROVISIONAL}: {'; '.join(issues)}",
                                                     code="E_LEDGER_SCHEMA")
                        history.append(event)
                except PayloadSchemaError as exc:
                    raise _refusal(segment, expected, str(exc), exc.code) from exc
                except (LedgerError, OSError, TypeError, ValueError, KeyError) as exc:
                    raise _refusal(segment, expected, str(exc)) from exc
                previous = event["hash"]
                expected += 1
        return expected - 1

    def verified_events(self) -> list[dict[str, Any]]:
        """旧消费者的全量读取面；无账本仍返回零事件。"""
        scanned = self._scan()
        self._verify_scanned(scanned)
        return [event for _, records in scanned for event in records]

    def _read_head(self) -> dict[str, Any]:
        try:
            head = json.loads(self.head_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeError):
            return {}
        if not isinstance(head, dict) or set(head) != HEAD_KEYS or head.get("schema") != HEAD_SCHEMA:
            return {}
        if (
            not isinstance(head["segment"], str)
            or type(head["first_seq"]) is not int or type(head["last_seq"]) is not int
            or not 1 <= head["first_seq"] <= head["last_seq"]
            or not isinstance(head["last_hash"], str)
            or re.fullmatch(r"[0-9a-f]{64}", head["last_hash"]) is None
        ):
            return {}
        return head


def read_baseline_bytes(path: Path) -> bytes:
    return path.read_bytes()


def read_text(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def source_paths(root: Path) -> list[Path]:
    return sorted(path for path in (root / "src/codist").glob("*.py") if path.is_file())


def baseline_paths(root: Path) -> list[Path]:
    directory = checked_path(root, "arch/ratchet-baselines")
    return sorted(path.relative_to(root.resolve()) for path in directory.glob("*.json") if path.is_file())


def checked_path(root: Path, relative: str) -> Path:
    root = root.resolve()
    target = root / relative
    try:
        resolved = target.resolve()
    except RuntimeError as exc:
        raise ValueError(f"{relative} 无法解析为固定路径") from exc
    if not target.is_relative_to(root) or ".." in target.parts or resolved != target:
        raise ValueError(f"{relative} 不是固定的仓库内路径")
    return target


_MARKER = re.compile(rf"<!-- codist-ratchet-baseline@1 path=(arch/ratchet-baselines/{RATCHET_ARCH}\.rev[1-9][0-9]*\.json) sha256=([0-9a-f]{{64}}) -->")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
_WORKING_BASELINE = "arch/ratchet.json"


def _registered_arch_snapshot(root: Path, payload: dict[str, Any]) -> tuple[dict[str, Any], str]:
    arch_id, revision, snapshot = payload["arch_id"], payload["revision"], payload["snapshot"]
    path = arch_snapshot.snapshot_rel(arch_id, revision)
    if snapshot["path"] != path:
        raise ValueError(f"expected registered ARCH snapshot {path}")
    raw = read_baseline_bytes(checked_path(root, path))
    if hash_bytes(raw) != snapshot["sha256"]:
        raise ValueError(f"registered ARCH snapshot {path} sha256 mismatch")
    text = raw.decode("utf-8")
    block, findings = arch_schema.parse(text)
    if (block is None or findings or block.get("arch_id") != arch_id or block.get("revision") != revision
            or arch_schema.content_digest(block) != payload["arch_hash"]):
        raise ValueError(f"registered ARCH snapshot {path} does not match the event")
    return block, text


def provisional_arch_inputs(root: Path, obj: dict[str, Any], registration: dict[str, Any] | None
                            ) -> tuple[set[str], dict[str, str]]:
    if obj.get("kind") != "arch" or not isinstance(obj.get("id"), str) or type(obj.get("rev")) is not int:
        raise ValueError(f"{ARCH_MODULE_PROVISIONAL} requires an ARCH object with id and revision")
    if registration is None or registration["actor"]["role"] not in allowed_roles("arch.registered"):
        raise ValueError(f"no verified ARCH registration precedes {ARCH_MODULE_PROVISIONAL}")
    payload = registration["payload"]
    if obj["rev"] != payload["revision"]:
        raise PayloadSchemaError(
            f"{ARCH_MODULE_PROVISIONAL} requires the current registered ARCH revision {payload['revision']}",
            code="E_LEDGER_SCHEMA",
        )
    if payload.get("snapshot") is None:
        raise ValueError(f"no registered ARCH snapshot for {obj['id']} rev{obj['rev']}")
    block, _ = _registered_arch_snapshot(root, payload)
    return arch_layers.declared_layers(block), {row["id"]: row["layer"] for row in block["modules"]}


def _registered_baseline(root: Path, events: list[dict[str, Any]]) -> dict[str, Any]:
    registration = effective_arch_registration(events, RATCHET_ARCH)
    if registration is None:
        return {}
    payload = registration["payload"]
    if payload.get("snapshot") is None:
        return {}
    _, text = _registered_arch_snapshot(root, payload)
    marker = _snapshot_marker(text)
    if marker is None:
        return {}
    path, digest = marker
    raw = read_baseline_bytes(checked_path(root, path))
    if hash_bytes(raw) != digest:
        raise ValueError(f"registered baseline {path} sha256 mismatch")
    if hash_bytes(read_baseline_bytes(checked_path(root, _WORKING_BASELINE))) != digest:
        raise ValueError(f"{_WORKING_BASELINE} sha256 does not match the registered baseline")
    rows = json.loads(raw)
    if not isinstance(rows, dict):
        raise ValueError(f"registered baseline {path} must be an object keyed by source path")
    return rows


def _snapshot_marker(text: str) -> tuple[str, str] | None:
    marker = None
    fence = ""
    for line in text.splitlines():
        if re.search(r"<!--\s*codist-ratchet-baseline\b", line):
            match = _MARKER.fullmatch(line)
            if fence or marker is not None or match is None:
                raise ValueError("registered ARCH snapshot must have at most one canonical prose baseline marker")
            marker = (match[1], match[2])
        if delimiters := _FENCE.fullmatch(line):
            if not fence:
                fence = delimiters[1]
            elif delimiters[1].startswith(fence) and not delimiters[2].strip():
                fence = ""
    return marker


CONFIG_SECTIONS = frozenset({"defaults", "review", "worker", "supervisor", "max_self_review_rounds", "arch"})


class ConfigError(ValueError):
    def __init__(self, code: str, path: str, message: str) -> None:
        self.code, self.path, self.message = code, path, message
        super().__init__(f"{code}: {path}: {message}")


def project_path(root: Path) -> Path:
    return root / ".codist" / "agents.json"


def read_agent_config(path: Path, label: str) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except UnicodeError:
        raise ConfigError("E_TYPE_MISMATCH", label, "expected UTF-8 configuration") from None
    except OSError:
        raise ConfigError("E_INTERNAL", label, "cannot read configuration") from None
    return parse_agent_config(raw, label)

def parse_agent_config(raw: str, label: str = "agents.json", *,
          validate_arch: Callable[[dict[str, Any]], object] | None = None) -> dict[str, Any]:
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        raise ConfigError("E_TYPE_MISMATCH", label, "invalid JSON") from None
    if not isinstance(data, dict):
        raise ConfigError("E_TYPE_MISMATCH", label, "expected a JSON object")
    if data.keys() - CONFIG_SECTIONS:
        raise ConfigError("E_FIELD_OUT_OF_RANGE", label, "unrecognized configuration section")
    if "arch" in data:
        if not isinstance(data["arch"], dict):
            raise ConfigError("E_TYPE_MISMATCH", f"{label}/arch", "expected an object")
        if validate_arch is not None:
            validate_arch(data["arch"])
    return data


def line_limit_context(root: Path, *, events: list[dict[str, Any]] | None = None) -> tuple[int, dict[str, Any]]:
    """Resolve the project limit from registered baseline evidence and live source sizes."""
    section = read_agent_config(project_path(root), ".codist/agents.json").get("arch", {})
    rows = _registered_baseline(root, VerifiedLedgerReader(root).verified_events() if events is None else events)
    largest = max((len(read_text(path).splitlines()) for path in source_paths(root)
                   if not arch_review.valid_baseline_row(rows.get(path.relative_to(root).as_posix()))), default=0)
    return arch_review.resolve_line_limit(section, non_exempt_max=largest), rows


def effective_line_limit(root: Path, *, events: list[dict[str, Any]] | None = None) -> int:
    return line_limit_context(root, events=events)[0]
