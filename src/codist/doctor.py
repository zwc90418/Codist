"""Offline environment preflight and authority for rules/skills checks (REQ-29–31).

Diagnostics do not start a channel or expose credential values. Rules injection
is a separate, explicitly confirmed operation.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import importlib.util
import io
import json
import os
import re
import sys
import zoneinfo
from dataclasses import dataclass
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from typing import Any, Sequence

from .dsh_bridge import _credential_state_text
from . import arch_snapshot, host_selfcheck, review_record_gate, worker_config, worker_runtime, ledger_time_view
from . import agents_config, arch_ratchet, channel_adapter, channel_probe, clock, drawing_archive, ledger_view, next as next_tool, next_model, ratchet_inputs
from .drawing_schema import DRAWING_ID_PATTERN

MISSING_CODE = "E_DOCTOR_MISSING"
MIN_PYTHON = (3, 12)
REPO_PARTS = ("src", "prd", "drawings", "ledger", "docs")
SUMMARY_KEYS = ("interpreter", "package", "repository", "credentials", "host")
WORKER_MODULES = ("channel_probe", "submit", "activation", "dry_run", "teaching")
PREFLIGHT_CODE = "E_FIELD_OUT_OF_RANGE"
PREFLIGHT_MODES = ("worker", "supervisor")
FUTURE_TOLERANCE = timedelta(seconds=5)
_GIT_OID = re.compile(r"[0-9a-fA-F]{40}(?:[0-9a-fA-F]{24})?")


class _DrawingPinError(ValueError):
    def __init__(self, detail: str, fix: str):
        super().__init__(detail)
        self.fix = fix


class _MissingModifiedSourceError(ValueError):
    fix = "声明的 modified 源文件不存在，请先核对写集或把文件补回"


def _read_ratchet(root):
    path = ratchet_inputs.checked_path(root, arch_ratchet.WORKING_BASELINE)
    try:
        rows = json.loads(ratchet_inputs.read_text(path))
    except FileNotFoundError:
        return {}
    if not isinstance(rows, dict):
        raise ValueError(f"{arch_ratchet.WORKING_BASELINE} must be indexed by path")
    return rows


def _effective_line_limit(ratchet, relative):
    if relative not in ratchet:
        return {"value": arch_ratchet.LINE_LIMIT, "source": "default"}
    row = ratchet[relative]
    if not isinstance(row, dict) or type(row.get("lines")) is not int or row["lines"] <= 0:
        raise ValueError(f"{relative}: ratchet lines must be a positive integer")
    if "approval" in row and not arch_ratchet._valid_approval(row["approval"]):
        raise ValueError(f"{relative}: ratchet approval requires nonempty by, at, capability_ref and integer lines > {arch_ratchet.LINE_LIMIT}")
    return {"value": max(row["lines"], row.get("approval", {}).get("lines", 0)), "source": "ratchet"}


def _temp_check(root):
    return f"{channel_adapter.external_temp(root, reject_internal=True)}; writable directory outside {root}"


def _git_marker(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def _git_metadata(path: Path, *, first_line: bool = False) -> str:
    if not path.is_file():
        raise ValueError(f"{path}; expected a Git metadata file")
    with path.open("rb") as handle:
        raw = handle.readline() if first_line else handle.read()
    return os.fsdecode(raw).rstrip("\r\n")


def _git_head_check(git_dir: Path, common_dir: Path) -> None:
    path = git_dir / "HEAD"
    value, seen = _git_metadata(path), set()
    while not _GIT_OID.fullmatch(value):
        ref = value.removeprefix("ref: ")
        if (value == ref or not ref.startswith("refs/") or re.search(r"[\x00-\x20\x7f\\:]", ref)
                or any(part in ("", ".", "..") for part in ref.split("/"))):
            raise ValueError(f"{path}; expected a refs/ target or a 40/64-digit hexadecimal commit")
        if ref in seen:
            raise ValueError(f"{path}; cyclic Git reference {ref}")
        seen.add(ref)
        loose = next((candidate for directory in (git_dir, common_dir) if (candidate := directory / ref).is_file()), None)
        if loose is not None:
            path, value = loose, _git_metadata(loose)
            continue
        packed = common_dir / "packed-refs"
        if packed.is_file():
            with packed.open("rb") as handle:
                for line in handle:
                    oid, _, name = os.fsdecode(line).rstrip("\r\n").partition(" ")
                    if name == ref and _GIT_OID.fullmatch(oid):
                        return
        raise ValueError(f"{path}; unresolved HEAD reference {ref}")


def _git_directory(root):
    for directory in (root, *root.parents):
        marker = directory / ".git"
        if not _git_marker(marker): continue
        if marker.is_dir():
            git_dir = marker.resolve(strict=True)
        else:
            prefix, _, value = _git_metadata(marker, first_line=True).partition(": ")
            if prefix != "gitdir" or not value: raise ValueError(f"{marker}; expected a gitdir: pointer")
            git_dir = (directory / value).resolve(strict=True)
        common_dir = git_dir
        pointer = git_dir / "commondir"
        if _git_marker(pointer):
            value = _git_metadata(pointer)
            if not value or not (git_dir / value).is_dir(): raise ValueError(f"{pointer}; expected a valid common Git directory")
            common_dir = (git_dir / value).resolve(strict=True)
        if root.is_relative_to(git_dir): return None
        if not (common_dir / "objects").is_dir(): raise ValueError(f"{common_dir / 'objects'}; expected a Git objects directory")
        _git_head_check(git_dir, common_dir)
        return git_dir
    return None

def _git_check(root):
    git_dir = _git_directory(root)
    if git_dir is None:
        if any(group["channel"] == "codex" for groups in agents_config.resolve(root).worker.values() for group in groups):
            raise ValueError(f"{root}; a Git worktree is required for the effective codex worker")
        return f"{root}; not applicable (outside a Git worktree and no effective codex worker)"
    for marker in ("MERGE_HEAD", "rebase-merge", "rebase-apply", "CHERRY_PICK_HEAD"):
        if _git_marker(path := git_dir / marker): raise ValueError(f"{path}; found {marker}, expected no merge, rebase or cherry-pick")
    return f"{root}; inside-work-tree=true, no merge, rebase or cherry-pick"


def _review_tls(groups):
    pending = {channel_adapter._identify(group) for group in groups}
    try:
        with channel_adapter._PROBE_LOG.open("rb") as handle:
            size = handle.seek(0, 2)
            handle.seek(max(0, size - 65536))
            lines = handle.read(65536).splitlines()
    except OSError:
        return ""
    diagnoses = set()
    for line in reversed(lines):
        try: row = json.loads(line)
        except (UnicodeError, ValueError, RecursionError): continue
        if not isinstance(row, dict) or not isinstance(key := row.get("group_id"), str) or key not in pending: continue
        pending.remove(key)
        excerpt = row.get("excerpt")
        if row.get("verdict") != "failed" or not isinstance(excerpt, str): continue
        if re.search(r"\bUnknownIssuer\b", excerpt, re.I): diagnoses.add("UnknownIssuer")
        elif re.search(r"(?<![a-z])(?:TLS|SSL|certificate)(?![a-z])", excerpt, re.I): diagnoses.add("other TLS failure")
    return f"; last recorded review probe: {', '.join(sorted(diagnoses))}; use an already healthy review group or the read-only reviewer on a trusted host" if diagnoses else ""


def _review_check(root, mode):
    review = agents_config.resolve(root).review
    roles = ("code",) if mode == "worker" else tuple(review)
    groups = tuple(group for role in roles for group in review.get(role, ()))
    result = channel_probe.probe_serial(groups, channel_adapter.ChannelAdapter()._availability, identify=lambda group: group["channel"])
    detail = f"effective review for {mode} ({', '.join(roles)}); candidates={', '.join(dict.fromkeys(str(g['channel']) for g in groups)) or 'none'}; at least 1 available channel required"
    diagnosis = _review_tls(groups)
    if result.actual_index is None: raise ValueError(detail + diagnosis)
    return f"{detail}; found {result.groups[result.actual_index]['channel']}{diagnosis}"


def _drawing_check(root, active, events):
    latest, closed = {}, set()
    for event in events:
        kind, payload = event["type"], event["payload"]
        if kind == "drawing.validated":
            drawing_id = payload["drawing_id"]
            if drawing_id not in latest or payload["revision"] >= latest[drawing_id]["revision"]:
                latest[drawing_id] = payload
        elif kind == "drawing.closed":
            closed.add(payload["drawing_id"])
        elif kind == "drawing.reopened":
            closed.discard(payload["drawing_id"])
    if not latest:
        return "not applicable (no registered drawings)"
    if active is None:
        if not latest.keys() - closed:
            return "not applicable (only closed drawings)"
        drawing_id = next_tool._latest_drawing_for(events)["drawing_id"]
    else:
        drawing_id = active["id"]
    if not re.fullmatch(DRAWING_ID_PATTERN, drawing_id):
        raise ValueError(f"invalid registered drawing ID: {drawing_id!r}")
    registration = latest[drawing_id]
    revision = registration["revision"]
    name = f"drawings/{drawing_id}.md"
    activate = f"Ask the supervisor to append drawing.activated for {drawing_id} rev{revision} at the current time"
    drawing = next_tool._read_drawing(root, registration)
    detail = f"{name}; registered rev{revision}"
    if active is None:
        detail += "; missing valid drawing.activated"
    elif active["rev"] != revision:
        detail += f"; active rev{active['rev']} is behind"
    if drawing["drift"]:
        archive = (drawing_archive.ARCHIVE_DIR / f"{drawing_id}.rev{revision}.md").as_posix()
        restore = f"From the project root: Copy-Item -LiteralPath '{archive}' -Destination '{name}'"
        fix = f"{restore}; then {activate}" if active is None or active["rev"] != revision else restore
        raise _DrawingPinError(f"{detail}: {drawing['drift']}", fix)
    if active is None or active["rev"] != revision:
        raise _DrawingPinError(detail, activate)
    return f"{name}; body matches drawing.activated rev={revision}"


def _future_check(events, now):
    deadline, anomalies = now + FUTURE_TOLERANCE, ledger_time_view.inspect_time_anomalies(events, at=now)
    detail = f"ledger at <= {deadline.isoformat()} (now={now.isoformat()}, tolerance={FUTURE_TOLERANCE.total_seconds():g}s)"
    if anomalies.future_events:
        raise ValueError(f"{detail}; beyond threshold: " + ", ".join(f"seq={row['seq']} at={row['at']}" for row in anomalies.future_events))
    return f"{detail}; {len(events)} events, none beyond threshold; historical inversions: {len(anomalies.historical_inversions)}"


def _write_set_check(root, mode, events, active, registration, ratchet):
    block, task = next_tool._current_task(root, events)
    if task is None and active is not None and mode == "supervisor":
        block = ledger_view._registered_contract(root, registration)
        facts = {"drawing": {"id": active["id"], "tasks": block["tasks"]},
                 "task_states": next_tool._task_states(events, active["id"]),
                 "accepted_tasks": next_tool._accepted_tasks(events), "skips": next_tool.plan_model.fold_skips(events)}
        task = next_model._ready_task(facts)
    if task is None:
        return f"{mode}: no next task write set", None
    declaration = task.get("declarations", {})
    path_kinds = {(entry if isinstance(entry, str) else entry["path"]): kind
                  for kind in ("created", "modified") for entry in declaration.get(kind, ())}
    measurements, tightest = [], None
    for relative, kind in sorted(path_kinds.items()):
        path = ratchet_inputs.checked_path(root, relative)
        relative = path.relative_to(root).as_posix()
        governed = path.parent == root / "src/codist" and path.match("*.py")
        try:
            text = ratchet_inputs.read_text(path) if governed else path.read_bytes()
            lines = len(text.splitlines())
        except FileNotFoundError as exc:
            if governed and kind == "modified":
                raise _MissingModifiedSourceError(f"{relative}: declared modified source file is missing") from exc
            lines = 0
        except (OSError, UnicodeDecodeError) as exc:
            if governed and kind == "modified":
                raise ValueError(f"{relative}: {exc}") from exc
            raise
        if not governed:
            measurements.append(f"{relative}: 不受 arch 棘轮治理：实测 {lines} 行，未参与判定")
            continue
        limit = _effective_line_limit(ratchet, relative)
        remaining = limit["value"] - lines
        source_detail = "ratchet row" if limit["source"] == "ratchet" else "hard limit"
        measurements.append(f"{relative}: {lines} lines, allowance={limit['value']} lines, "
                            f"remaining={remaining}, source={limit['source']} ({source_detail})")
        if tightest is None or remaining < tightest[0]:
            tightest = remaining, limit
    detail = f"{mode} {block['drawing_id']}/{task['task_id']}; " + ("; ".join(measurements) or "empty write set")
    return detail, tightest


def preflight(root, mode, *, now=None) -> dict:
    """Evaluate the shared dispatch gate without probing live channels or writing project state."""
    if mode not in PREFLIGHT_MODES:
        raise ValueError(f"unknown preflight mode: {mode!r}")
    root, moment = Path(root).resolve(), now if now is not None else clock.utc_now()
    errors = (OSError, ValueError, RuntimeError, TypeError, KeyError)
    checks = []

    def record(check_id, check, fix):
        try:
            detail = check()
        except errors as exc:
            if isinstance(exc, (_DrawingPinError, _MissingModifiedSourceError)):
                fix = exc.fix
            checks.append(dict(id=check_id, code=PREFLIGHT_CODE, ok=False, detail=f"{check_id}: {exc}; fix: {fix}", fix=fix))
        else:
            checks.append(dict(id=check_id, code="", ok=True, detail=f"{check_id}: {detail}", fix=""))

    def interpreter():
        version = ".".join(map(str, sys.version_info[:3]))
        expected = f"Python {version}; required >= {'.'.join(map(str, MIN_PYTHON))} with Asia/Shanghai tzdata"
        if sys.version_info[:2] < MIN_PYTHON:
            raise ValueError(expected)
        try:
            zoneinfo.ZoneInfo("Asia/Shanghai")
        except zoneinfo.ZoneInfoNotFoundError as exc:
            raise ValueError(f"{expected}; zone unavailable") from exc
        return expected

    def wake():
        path = root / "run/supervisor/wake_packet.json"
        try:
            path.lstat()
        except FileNotFoundError:
            return f"{path}: absent"
        raise ValueError(f"{path}: exists, expected absent")

    limit = {"value": arch_ratchet.LINE_LIMIT, "source": "default"}
    try:
        events = next_tool._events(root)
        visible = ledger_time_view.visible_prefix(events, moment, role_filter=next_tool._role_allowed)
        ledger_error = None
    except errors as exc:
        events, visible, ledger_error = [], [], exc

    def active_drawing():
        if ledger_error is not None:
            raise ledger_error
        active, registration, *_ = ledger_view._drawing(visible)
        return active, registration

    def future():
        if ledger_error is not None:
            raise ledger_error
        return _future_check(events, moment)

    def write_set():
        nonlocal limit
        detail, tightest = _write_set_check(root, mode, visible, *active_drawing(), _read_ratchet(root))
        if tightest is not None:
            remaining, limit = tightest
            if remaining < 0:
                raise ValueError(detail)
        return detail

    record("interpreter", interpreter, "Run Python 3.12 or newer and install timezone data: py -3.12 -m pip install tzdata")
    record("temp", lambda: _temp_check(root), "Set TEMP, TMP and TMPDIR to an existing writable directory outside the repository and restart the launcher")
    record("git-worktree", lambda: _git_check(root), "Repair the .git directory or pointer; for a new repository run git init and create an initial commit. Finish or abort any pending merge, rebase or cherry-pick")
    record("review-model", lambda: _review_check(root, mode), "Configure an available review group in .codist/agents.json; install its executable or configure its bridge as needed")
    record("wake-packet", wake, "From the project root, process the wake and archive it: Move-Item -LiteralPath 'run/supervisor/wake_packet.json' -Destination ('run/supervisor/wake_packet.handled-' + (Get-Date -Format yyyyMMddTHHmmss) + '.json')")
    record("drawing-pin", lambda: _drawing_check(root, active_drawing()[0], visible), "Ask the supervisor to verify the drawing registrations and active pin in the ledger")
    record("future-event", future, "Synchronize the system clock; wait until the listed events are within tolerance or escalate invalid timestamps to the supervisor")
    record("arch-fixture-option", lambda: review_record_gate.check_arch_fixture_commands(root, visible, moment.isoformat()), "Check repository command sources and Git availability")
    record("write-set-margin", write_set, "Reduce over-limit files or ask the supervisor for a ratchet baseline update with a complete approval")
    return {"mode": mode, "ok": all(check["ok"] for check in checks), "line_limit": limit, "checks": checks}

# --------------------------------------------------------------------------- #
# 规则块（REQ-29）：四种候选文件、四态判定、按标记替换
# --------------------------------------------------------------------------- #

#: 规则文件的四种候选（按项目实际在用的那个检测；**没有默认值**）。
RULE_CANDIDATES: tuple[str, ...] = ("AGENTS.md", "CLAUDE.md", ".cursorrules", ".github/copilot-instructions.md")
RULES_BEGIN = "<!-- codist-rules:begin -->"
RULES_END = "<!-- codist-rules:end -->"
RULES_VERSION_KEY = "codist-rules-version"
RULES_DIGEST_KEY = "codist-rules-digest"
RULES_VERSION = 2
#: 注入块的正文。改这里就必须同时升 ``RULES_VERSION``，旧块会因此报 STALE。
RULES_BODY = """\
# codist 施工规则（工具注入，勿手改本块）

- 开工第一步跑 `{python} -m codist.next`：阶段、唯一动作与要加载的 skill 由它判，不凭记忆。
- 一次只加载一片 skill（五片 skill + 一片路由见 `skills/`）；加载两片以上视为阶段判断错误。
- 账本、注册表与进度报告只由工具写：不手改 `ledger/`、`REGISTRY.json`、`docs/PROGRESS.md`。
- 每个阶段先过门禁再进下一阶段；卡住就停下来问人，不绕过门禁、不改校验器求绿。
- 长程目标只由 codist.supervisor 持有：不启用宿主 Goal / `/goal` / 自循环；入队或派工后结束 Turn，不 sleep 硬扛。
- 本块的版本与 digest 要与 `{python} -m codist.rules check` 一致；报 STALE 就停下重新注入。
"""
RULES_STATES = ("OK", "STALE", "DRIFT", "MISSING")
_DIGEST_RE = re.compile(r"[0-9a-f]{64}")


class RuleDecisionRequired(RuntimeError):
    """判断不了规则文件、或首次接入未确认：阻塞并问人，不默认、不落盘。"""

    def __init__(self, message: str, *, code: str = "BLOCK_CONFIRM_REQUIRED") -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class RulesStatus:
    """一次规则块判定的结果；``code`` 非空即拒绝（退出 2）。"""

    state: str
    file: str = ""
    version: int | None = None
    digest: str = ""
    code: str = ""
    message: str = ""


def rules_body() -> str:
    """规则块的正文（去掉模板首尾的空行）：digest 与注入都只认这一个字符串。"""
    return RULES_BODY.strip("\n")


def rules_digest() -> str:
    """当前工具规则正文的 digest；注入与判定都只认这一个值。"""
    return sha256(rules_body().encode("utf-8")).hexdigest()


def render_rules_block(newline: str = "\n") -> str:
    """渲染带版本与 digest 的规则块（末尾恰好一个换行；可跟随目标文件的行尾）。"""
    lines = [
        RULES_BEGIN,
        f"{RULES_VERSION_KEY}: {RULES_VERSION}",
        f"{RULES_DIGEST_KEY}: {rules_digest()}",
        "",
        *rules_body().split("\n"),
        RULES_END,
    ]
    return newline.join(lines) + newline


def _decode_rules(path: Path, label: str) -> tuple[str | None, RulesStatus | None]:
    """严格读规则文件：读不到或不是 UTF-8 一律不可判定，绝不用空串冒充“没有块”。

    ``errors="replace"`` + ``OSError → ""`` 会让注入把读不懂的文件当 MISSING 覆盖掉，
    那是用户内容丢失（codex r1 P1）。所以这里返回 ``(None, 拒绝状态)``，调用方必须阻塞。
    """
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return None, RulesStatus(
            "DRIFT", label, None, "", "",
            f"读不到规则文件（{exc.strerror or exc}）：不可判定，拒绝写入；先查权限",
        )
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError:
        return None, RulesStatus(
            "DRIFT", label, None, "", "E_DOC_BOM",
            "规则文件不是合法 UTF-8：不可判定，拒绝写入；以 UTF-8 重新保存后重试",
        )


def _marker_counts(path: Path) -> tuple[int, int] | None:
    """按字节数标记：编码坏掉也不影响“有没有块”的事实判定；读不到返回 ``None``。"""
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    return raw.count(RULES_BEGIN.encode("utf-8")), raw.count(RULES_END.encode("utf-8"))


def detect_rule_files(root: Path) -> list[Path]:
    """四种候选里真实存在的文件（按 ``RULE_CANDIDATES`` 顺序）。"""
    return [root / name for name in RULE_CANDIDATES if (root / name).is_file()]


def _label(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:  # pragma: no cover - 只在传入树外路径时触发
        return str(path)


def select_rule_file(root: Path) -> tuple[Path | None, str]:
    """选项目实际在用的规则文件；判断不了返回 ``(None, 理由)``。

    判据顺序：唯一候选 → 唯一已有规则块的候选 → 多个候选且只有一份块 → 其余
    一律“判断不了”。**任何分支都不默认 AGENTS.md**（REQ-29 / AC-46）。
    """
    found = detect_rule_files(root)
    names = [_label(root, path) for path in found]
    if not found:
        return None, (
            "项目里没有任何候选规则文件（AGENTS.md / CLAUDE.md / .cursorrules / "
            ".github/copilot-instructions.md）：不默认 AGENTS.md，先问人要把规则块写到哪个文件"
        )
    if len(found) == 1:
        return found[0], f"唯一检测到的规则文件：{names[0]}"
    counts = {path: _marker_counts(path) for path in found}
    unreadable = [path for path, count in counts.items() if count is None]
    if unreadable:
        return None, (
            f"检测到多个候选规则文件（{' / '.join(names)}），其中 "
            f"{' / '.join(_label(root, path) for path in unreadable)} 读不到："
            "判断不了项目实际用哪个，也不许凭猜测写入；先查权限再注入"
        )
    blocked = [path for path, count in counts.items() if count is not None and count[0] > 0]
    if len(blocked) == 1:
        return blocked[0], (
            f"检测到多个候选规则文件（{' / '.join(names)}），只有 "
            f"{_label(root, blocked[0])} 已有 codist 规则块：按已有块判"
        )
    if blocked:
        return None, (
            f"检测到多个候选规则文件（{' / '.join(names)}），其中 "
            f"{' / '.join(_label(root, path) for path in blocked)} 都有规则块："
            "判断不了项目实际用哪个，先问人"
        )
    return None, (
        f"检测到多个候选规则文件（{' / '.join(names)}）且都没有 codist 规则块："
        "判断不了项目实际用哪个，不默认 AGENTS.md，先问人"
    )


def _count_markers(text: str) -> tuple[int, int]:
    return text.count(RULES_BEGIN), text.count(RULES_END)


def _split_meta(inner: str) -> tuple[dict[str, str] | None, str]:
    """把块内文本拆成 ``key: value`` 头与正文；头里出现非键值行即不可判定。"""
    lines = inner.split("\n")
    index = 0
    # 标记后允许有空行（手写的块常见），但头部一旦开始就必须全是键值行。
    while index < len(lines) and not lines[index].strip():
        index += 1
    meta: dict[str, str] = {}
    while index < len(lines) and lines[index].strip():
        key, separator, value = lines[index].partition(":")
        if not separator:
            return None, ""
        meta[key.strip()] = value.strip()
        index += 1
    if index < len(lines) and not lines[index].strip():
        index += 1
    body = "\n".join(lines[index:]).strip("\n")
    return meta, body


def classify_rules_text(text: str, label: str = "") -> RulesStatus:
    """四态判定：无块 MISSING / 一致 OK / 过期 STALE / 形状坏 DRIFT。"""
    # 行尾差异不属于“过期”：判定前统一成 LF（写回时仍保留原文件行尾）。
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    begins, ends = _count_markers(text)
    if begins == 0 and ends == 0:
        return RulesStatus(
            "MISSING", label, None, "", "", f"{label or '规则文件'} 里没有 codist 规则块（未注入）"
        )
    if begins > 1 or ends > 1:
        return RulesStatus(
            "DRIFT", label, None, "", "E_BLOCK_DUPLICATE",
            f"规则块出现了 {max(begins, ends)} 份；重复注入不许留第二份，先人工清成一份",
        )
    if begins != 1 or ends != 1:
        return RulesStatus(
            "DRIFT", label, None, "", "E_BLOCK_MISSING",
            "规则块标记不成对（begin / end 只有一边）：不可判定，按坏块拒",
        )
    start = text.index(RULES_BEGIN) + len(RULES_BEGIN)
    end = text.index(RULES_END)
    if end < start:
        return RulesStatus(
            "DRIFT", label, None, "", "E_BLOCK_MISSING",
            "规则块的 end 标记出现在 begin 之前：不可判定，按坏块拒",
        )
    meta, body = _split_meta(text[start:end])
    if meta is None:
        return RulesStatus(
            "DRIFT", label, None, "", "E_TYPE_MISMATCH",
            f"规则块头部不是 `key: value` 形式（{label or '规则文件'}）：不可判定",
        )
    missing = [
        key for key in (RULES_VERSION_KEY, RULES_DIGEST_KEY) if key not in meta
    ]
    if missing:
        return RulesStatus(
            "DRIFT", label, None, "", "E_FIELD_MISSING",
            f"规则块缺必填字段：{'、'.join(missing)}",
        )
    try:
        version = int(meta[RULES_VERSION_KEY])
    except ValueError:
        return RulesStatus(
            "DRIFT", label, None, "", "E_FIELD_OUT_OF_RANGE",
            f"规则块版本必须是整数，实际 {meta[RULES_VERSION_KEY]!r}",
        )
    digest = meta[RULES_DIGEST_KEY]
    if not _DIGEST_RE.fullmatch(digest):
        return RulesStatus(
            "DRIFT", label, version, digest, "E_FIELD_OUT_OF_RANGE",
            "规则块 digest 必须是 64 位小写十六进制",
        )
    current = rules_digest()
    if version != RULES_VERSION:
        return RulesStatus(
            "STALE", label, version, digest, "",
            f"规则块版本 {version} 与工具当前版本 {RULES_VERSION} 不一致：过期，不静默使用",
        )
    if digest != current:
        return RulesStatus(
            "STALE", label, version, digest, "",
            f"规则块 digest {digest[:12]}… 与工具当前正文 {current[:12]}… 不一致：过期，不静默使用",
        )
    if sha256(body.encode("utf-8")).hexdigest() != digest:
        return RulesStatus(
            "STALE", label, version, digest, "",
            "规则块正文与它自己声明的 digest 不一致（块被改过）：过期，不静默使用",
        )
    return RulesStatus("OK", label, version, digest, "", "规则块与工具当前版本一致")


def check_rules(root: str | Path = ".") -> RulesStatus:
    """读项目实际在用的规则文件并返回四态；判断不了文件时 MISSING + 问人理由。"""
    base = Path(root)
    target, reason = select_rule_file(base)
    if target is None:
        return RulesStatus("MISSING", "", None, "", "", reason)
    label = _label(base, target)
    text, failure = _decode_rules(target, label)
    if failure is not None:
        return failure
    assert text is not None
    status = classify_rules_text(text, label)
    if status.state == "MISSING":
        return RulesStatus("MISSING", status.file, None, "", "", f"{status.message}；{reason}")
    return status


def inject_rules(root: str | Path = ".", *, confirmed: bool = False) -> dict[str, Any]:
    """把规则块写进项目实际在用的文件：按标记精确替换，不留第二份。

    - 判断不了文件 → :class:`RuleDecisionRequired`（``BLOCK_CONFIRM_REQUIRED``），不落盘；
    - 文件读不到 / 不是 UTF-8 → 拒绝写入（不可判定就不许覆盖用户内容）；
    - 首次接入（文件里没有块）且 ``confirmed=False`` → 阻塞，**未确认不开工**；
    - 已有坏块（DRIFT）→ 拒绝，交给人工清理，不猜着替换；
    - 已有块（OK / STALE）→ 原地替换（保留文件原有行尾），重复注入字节相同。
    """
    base = Path(root)
    target, reason = select_rule_file(base)
    if target is None:
        raise RuleDecisionRequired(reason)
    label = _label(base, target)
    text, failure = _decode_rules(target, label)
    if failure is not None:
        raise RuleDecisionRequired(
            f"{failure.message}（{label}）", code=failure.code or "BLOCK_CONFIRM_REQUIRED"
        )
    assert text is not None
    before = classify_rules_text(text, label)
    if before.state == "MISSING" and not confirmed:
        raise RuleDecisionRequired(
            f"首次把规则块写进 {label}（{reason}）：需要项目方确认后才落盘；"
            "确认后带 --confirmed 重跑"
        )
    if before.state == "DRIFT":
        raise RuleDecisionRequired(
            f"{label} 的规则块不可判定（{before.code}）：{before.message}；先人工清理再注入",
            code=before.code or "BLOCK_CONFIRM_REQUIRED",
        )
    newline = "\r\n" if "\r\n" in text else "\n"
    if before.state == "MISSING":
        prefix = text
        if prefix and not prefix.endswith("\n"):
            prefix += newline
        if prefix and not prefix.endswith(("\n\n", "\r\n\r\n")):
            prefix += newline
        new_text = prefix + render_rules_block(newline)
        action = "appended"
    else:
        start = text.index(RULES_BEGIN)
        end = text.index(RULES_END) + len(RULES_END)
        block = render_rules_block(newline).rstrip("\r\n")
        new_text = text[:start] + block + text[end:]
        if not new_text.endswith("\n"):
            new_text += newline
        action = "replaced"
    if new_text.count(RULES_BEGIN) != 1 or new_text.count(RULES_END) != 1:
        raise RuleDecisionRequired(  # pragma: no cover - 防御：替换后仍必须恰好一份
            "注入后仍不是恰好一份规则块：拒绝落盘", code="E_BLOCK_DUPLICATE"
        )
    # 字节写回：保留文件原有行尾，不做换行翻译。
    target.write_bytes(new_text.encode("utf-8"))
    after = classify_rules_text(new_text, label)
    return {
        "path": label,
        "reason": reason,
        "action": action,
        "before": before.state,
        "after": after.state,
        "version": RULES_VERSION,
        "digest": rules_digest(),
    }


# --------------------------------------------------------------------------- #
# skill 清单与漂移自检（REQ-30 / REQ-31）
# --------------------------------------------------------------------------- #

#: 五片 skill（按时刻切：记需求 / 出 PRD / 出图 / 评审 / 督导）与一片路由。
SKILL_SLICES: tuple[tuple[str, str], ...] = (
    ("codist-requirements", "记需求"),
    ("codist-prd", "出 PRD"),
    ("codist-drawing", "出图"),
    ("codist-review", "评审"),
    ("codist-supervisor", "督导"),
)
SKILL_ROUTER: tuple[str, str] = ("codist-router", "路由")
SLICE_MAX_LINES = 200
ROUTER_MAX_LINES = 50
ONE_SLICE_PHRASE = "一次只加载一片"
#: 内联契约正文的形态：码表行、字段表、机器块 schema、字段枚举、JSON 字段示例。
_CONTRACT_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\|\s*`?[EW]_[A-Z0-9_]+`?\s*\|"), "内联码表行"),
    (re.compile(r"\|\s*字段\s*\|\s*(?:类型|必填|约束|默认值)\s*\|"), "内联字段表"),
    (re.compile(r"\|\s*任务键\s*\|\s*(?:写什么|类型|必填)\s*\|"), "内联字段表"),
    (re.compile(r'"schema"\s*:\s*"codist/'), "内联机器块契约"),
    (
        re.compile(
            r'"(?:kind|shape|invariants|produces|consumes|verify|'
            r'deliverables|expected|must_not)"\s*:'
        ),
        "内联契约字段示例",
    ),
    (
        re.compile(
            r"^\s*[-*]\s*`?(?:kind|shape|invariants|produces|consumes)`?\s*[：:]"
        ),
        "内联字段枚举",
    ),
)
_COMMAND_RE = re.compile(
    r"\{(?:python|py|python3)\}\s+-m\s+codist(?:\.([a-z_][a-z0-9_]*))?"
)
_SUBCOMMAND_TAIL = "，。；、）)】]`'"
#: 命令短语的终止符：注释与 shell 连接符之后不属于这条命令。
_STOP_TOKENS = frozenset({"#", "&&", "||", "|", ";", ">", "2>", ">>"})


@dataclass(frozen=True, slots=True)
class SkillEntry:
    """一片 skill 的清单事实；``exists=False`` 时 ``lines`` 为 0。"""

    name: str
    title: str
    kind: str
    path: Path
    rel: str
    exists: bool
    lines: int
    text: str


@dataclass(frozen=True, slots=True)
class CommandRef:
    """skill 正文里的一条 ``{python} -m codist.X`` 引用（``args`` 是模块后的原始 token）。"""

    line: int
    module: str
    args: tuple[str, ...] = ()
    #: 词法错误（未闭合引号、不支持的 shell 写法）；非空即判漂移。
    error: str = ""


@dataclass(frozen=True, slots=True)
class SkillReport:
    entries: list[SkillEntry]
    findings: list[dict[str, str]]
    references: int
    worker_modules: tuple[str, ...] = ()


def _read_skill(path: Path) -> str:
    """skill 是本仓自己的 UTF-8 文本；坏编码按替换读，交给形状检查报。"""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:  # pragma: no cover - 存在性已在 inventory 里判过
        return ""


def skills_inventory(root: str | Path = ".") -> list[SkillEntry]:
    """五片 + 一片路由的清单；顺序固定，不看目录遍历顺序。"""
    base = Path(root)
    rows: list[SkillEntry] = []
    for kind, members in (
        ("slice", SKILL_SLICES),
        ("router", (SKILL_ROUTER,)),
    ):
        for name, title in members:
            path = base / "skills" / name / "SKILL.md"
            exists = path.is_file()
            text = _read_skill(path) if exists else ""
            rows.append(
                SkillEntry(
                    name=name,
                    title=title,
                    kind=kind,
                    path=path,
                    rel=path.relative_to(base).as_posix(),
                    exists=exists,
                    lines=len(text.splitlines()) if exists else 0,
                    text=text,
                )
            )
    return rows


def _strip_token(token: str) -> str:
    return token.strip().rstrip(_SUBCOMMAND_TAIL)


#: shell 的控制符 / 重定向：引号外出现即“这条命令到此为止”。
_CONTROL_CHARS = frozenset(";&|<>")


#: doctor 不模拟 shell：引号外出现这些字符就判漂移（命令必须是一行 plain 命令）。
_SHELL_META = frozenset(";&|<>\\")
#: 双引号内允许的转义（POSIX shell 的子集）。
_QUOTE_ESCAPES = frozenset('"\\$`')


def _split_command_tokens(rest: str, *, literal: bool = False) -> tuple[list[str], str]:
    """把一条命令短语切成 argv；返回 ``(tokens, error)``，``error`` 非空即词法不成立。

    ``literal=True``（代码范围里）不做正文标点裁剪；``literal=False``（散文行）才裁。
    """
    tokens: list[str] = []
    buffer: list[str] = []
    quote = ""
    quoted = False
    started = False
    escape = False

    def flush() -> bool:
        nonlocal buffer, quoted, started
        if not started:
            return True
        token = "".join(buffer)
        if not quoted:
            if token.startswith("#") and not literal:
                return False
            if not literal:
                token = _strip_token(token)
                if not token:
                    return False
        tokens.append(token)
        buffer, quoted, started = [], False, False
        return True

    for char in rest:
        if escape:
            if char not in _QUOTE_ESCAPES:
                return tokens, (
                    f"双引号里的转义 \\{char} 不在支持范围（doctor 不模拟 shell）"
                )
            buffer.append(char)
            escape = False
            started = True
            continue
        if quote:
            if char == quote:
                quote = ""
            elif char == "\\" and quote == '"':
                # 只有双引号有转义；单引号里反斜杠是字面量（r11 P2）。
                escape = True
            else:
                buffer.append(char)
            continue
        if char == "\\":
            return tokens, (
                "命令里有反斜杠转义/续行（doctor 不模拟 shell，命令必须写全一行）"
            )
        if char in ("'", '"'):
            quote = char
            quoted = True
            started = True
            continue
        if char.isspace():
            if not flush():
                return tokens, ""
            continue
        if char in _SHELL_META:
            return tokens, (
                f"命令里有 shell 控制符 {char!r}"
                "（doctor 不模拟 shell，命令必须是一行 plain 命令）"
            )
        buffer.append(char)
        started = True
    if quote or escape:
        return tokens, "命令的引号/转义没有闭合（不可判定，不能补成合法参数）"
    flush()
    return tokens, ""


def _escaped(line: str, index: int) -> bool:
    """这个位置的字符是否被反斜杠转义（前面有奇数个反斜杠；CommonMark 同此）。"""
    count = 0
    while index - 1 - count >= 0 and line[index - 1 - count] == "\\":
        count += 1
    return count % 2 == 1


def skill_commands(text: str) -> list[CommandRef]:
    """抽出每条 ``{python} -m codist.X`` 的模块与**原始 token**。

    契约：skill 里的命令要么单独一行（围栏代码块里），要么包在行内反引号里；
    命令短语取到“行内反引号或行尾”为止，token 一律按字面量处理（不裁正文标点）。
    argparse 语义与 shell 语法边界见 :func:`_split_command_tokens`；
    不支持的写法按漂移报告，不静默改写。
    """
    references: list[CommandRef] = []
    for number, line in enumerate(text.splitlines(), 1):
        for match in _COMMAND_RE.finditer(line):
            module = match.group(1) or "__main__"
            rest = line[match.end():]
            if "`" in rest:
                rest = rest.split("`", 1)[0]
            tokens, error = _split_command_tokens(rest, literal=True)
            references.append(
                CommandRef(number, f"codist.{module}", tuple(tokens), error)
            )
    return references


class _ParserCapture:
    """把目标 CLI 的 ``main`` 跑到 ``parse_args`` 那一刻，截获它构造出来的 parser。

    这样漂移判据用的是**工具自己的 argparse 对象**：未知开关、缺值、非法子命令、
    ``--flag=value``、``--``、唯一前缀缩写、``-h/--help``、负数参数都由 argparse 判，
    不再由 doctor 重写一套语义（r1–r8 的边角分歧都出在那套重写上）。
    """

    def __init__(self) -> None:
        self.parser: argparse.ArgumentParser | None = None

    def __enter__(self) -> "_ParserCapture":
        self._original = argparse.ArgumentParser.parse_args
        capture = self

        def fake(parser_self, args=None, namespace=None):  # noqa: ANN001 - 对齐 argparse
            capture.parser = parser_self
            raise SystemExit(0)

        argparse.ArgumentParser.parse_args = fake
        return self

    def __exit__(self, *exc: object) -> None:
        argparse.ArgumentParser.parse_args = self._original


def _capture_parser(
    module_name: str, argv: list[str]
) -> argparse.ArgumentParser | None:
    """跑 ``module.main(argv)`` 到构造完 parser 为止；拿不到就返回 ``None``。

    ``main`` 在 ``parse_args`` 之前的语句会真的执行（本仓各 CLI 都只做常量与本地准备），
    但解析一发生就抛 ``SystemExit`` 中止，业务逻辑一行都不会跑；stdout/stderr 也收走。
    """
    try:
        module = importlib.import_module(module_name)
    except Exception:  # noqa: BLE001 - 不存在的模块就是漂移，不抛给调用方
        return None
    main = getattr(module, "main", None)
    if not callable(main):
        return None
    with _ParserCapture() as capture:
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            try:
                main(argv)
            except SystemExit:
                pass
            except Exception:  # noqa: BLE001 - 建 parser 前的异常同样按“判不了”处理
                pass
    return capture.parser


def _join(reference: "CommandRef") -> str:
    return " ".join((reference.module, *reference.args))


def _command_problem(reference: "CommandRef") -> str:
    """一条引用与真实 CLI 的差异；空串即被支持。"""
    if reference.error:
        return f"SKILL_DRIFT：{_join(reference)}：{reference.error}"
    argv = list(reference.args)
    module = reference.module
    forwarded = ""
    if module == "codist.__main__" and argv and argv[0] in ("-h", "--help"):
        # 统一入口的 help 在 parse_args 之前就返回，截获不到 parser 但命令是合法的。
        return ""
    if module == "codist.__main__":
        if not argv:
            return f"SKILL_DRIFT：{_join(reference)} 缺子命令"
        forwarded = argv[0]
        parser = _capture_parser(module, [forwarded, *argv[1:]])
        rest = argv[1:]
    else:
        parser = _capture_parser(module, argv)
        rest = argv
    if parser is None:
        return (
            f"SKILL_DRIFT：{module} 不是工具模块或没有可截获的解析器"
            "（skill 指向不存在的命令）"
        )
    sink = io.StringIO()
    with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        try:
            _known, extras = parser.parse_known_args(rest)
        except SystemExit as exc:
            if exc.code in (0, None):
                # ``-h`` / ``--help``：argparse 在任何一层都直接退 0。
                return ""
            return (
                f"SKILL_DRIFT：{_join(reference)} 被真实 CLI 拒绝（exit {exc.code}）"
            )
        except Exception as exc:  # noqa: BLE001 - argparse 的用法错误也走这里
            return (
                f"SKILL_DRIFT：{_join(reference)} 被真实 CLI 拒绝"
                f"（{type(exc).__name__}: {exc}）"
            )
    if extras:
        return (
            f"SKILL_DRIFT：{_join(reference)} 有真实 CLI 不认的参数："
            f"{' '.join(str(item) for item in extras)}"
            "（skill 写的命令工具不认，agent 会绕过去继续往下走）"
        )
    return ""


def _contract_offenders(text: str) -> list[str]:
    """找出被复制进 skill 的契约正文（码表 / 字段表 / 机器块 schema）。"""
    offenders: list[str] = []
    for number, line in enumerate(text.splitlines(), 1):
        for pattern, reason in _CONTRACT_PATTERNS:
            if pattern.search(line):
                offenders.append(f"{number}:{reason}")
    return offenders


def _check_worker_modules(root: Path, findings: list[dict[str, str]]) -> tuple[str, ...]:
    source_dir = Path("src/codist")
    has_source_tree = (root / source_dir).is_dir()
    arch_id = "ARCH-0001"
    arch_path = arch_snapshot.ARCH_DIR / f"{arch_id}.md"
    arch_modules: set[str] | None = None
    if (root / arch_path).exists():
        block = arch_snapshot.read_working_block(root, arch_id)
        rows = block.get("modules") if block is not None else None
        arch_modules = {
            row["id"] for row in rows if isinstance(row, dict) and isinstance(row.get("id"), str)
        } if isinstance(rows, list) else set()
    elif has_source_tree:
        findings.append({
            "code": MISSING_CODE,
            "path": arch_path.as_posix(),
            "message": f"缺少 {arch_id}，无法核对 {len(WORKER_MODULES)} 个 worker 模块的登记",
        })

    wired = []
    for name in WORKER_MODULES:
        module_path = source_dir / f"{name}.py"
        if has_source_tree and not (root / module_path).is_file():
            detail = f"缺少 worker 模块 {name} 的源文件"
        elif not has_source_tree and importlib.util.find_spec(f"codist.{name}") is None:
            detail = f"worker 模块 {name} 不可导入"
        elif arch_modules is not None and name not in arch_modules:
            detail = f"worker 模块 {name} 未在 {arch_id} modules 登记"
        else:
            wired.append(name)
            continue
        findings.append({"code": MISSING_CODE, "path": module_path.as_posix(), "message": detail})
    return tuple(wired)


def check_skills(root: str | Path = ".") -> SkillReport:
    """检查技能切片、命令引用、worker 类型与模块接线。"""
    entries = skills_inventory(root)
    findings: list[dict[str, str]] = []
    for entry in entries:
        limit = ROUTER_MAX_LINES if entry.kind == "router" else SLICE_MAX_LINES
        if not entry.exists:
            findings.append({
                "code": "E_FIELD_MISSING",
                "path": entry.rel,
                "message": (
                    f"缺{'路由片' if entry.kind == 'router' else 'skill 片'}：{entry.name}"
                    "（五片 skill 与一片路由必须齐全）"
                ),
            })
            continue
        if entry.lines > limit:
            findings.append({
                "code": "E_FIELD_OUT_OF_RANGE",
                "path": entry.rel,
                "message": (
                    f"{entry.name} 有 {entry.lines} 行，超过 "
                    f"{'路由 50' if entry.kind == 'router' else '每片 200'} 行上限"
                ),
            })
        if ONE_SLICE_PHRASE not in entry.text:
            findings.append({
                "code": "E_FIELD_MISSING",
                "path": entry.rel,
                "message": "没写「一次只加载一片」：加载两片以上算阶段判断错误",
            })
        offenders = _contract_offenders(entry.text)
        if offenders:
            findings.append({
                "code": "E_FIELD_OUT_OF_RANGE",
                "path": entry.rel,
                "message": (
                    "疑似把契约正文复制进了 skill（码表 / 字段表 / 机器块指向 "
                    f"docs 或校验器）：{', '.join(offenders[:3])}"
                ),
            })
    references = 0
    for entry in entries:
        if not entry.exists:
            continue
        for reference in skill_commands(entry.text):
            references += 1
            problem = _command_problem(reference)
            if problem:
                findings.append({
                    "code": "SKILL_DRIFT",
                    "path": entry.rel,
                    "message": f"第 {reference.line} 行：{problem}",
                })
    findings.extend(
        {"code": MISSING_CODE, "path": path, "message": detail}
        for path, detail in worker_config.skill_drift(root, worker_runtime.worker_events)
    )
    worker_modules = _check_worker_modules(Path(root), findings)
    return SkillReport(entries, findings, references, worker_modules)


# --------------------------------------------------------------------------- #
# 环境自检（既有行为，不变）
# --------------------------------------------------------------------------- #


class _Parser(argparse.ArgumentParser):
    """Argument errors are input errors (exit 3), not environment gaps (exit 2)."""

    def error(self, message: str) -> None:
        raise ValueError("invalid or missing command arguments")


@dataclass(frozen=True, slots=True)
class Check:
    """One item's public state and a credential-free detail string."""

    status: str
    detail: str = ""


def _interpreter() -> Check:
    version = ".".join(str(part) for part in sys.version_info[:3])
    required = f"{MIN_PYTHON[0]}.{MIN_PYTHON[1]}"
    if sys.version_info[:2] >= MIN_PYTHON:
        return Check("ok", version)
    return Check("missing", f"{version} (need >= {required})")


def _package() -> Check:
    try:
        module = importlib.import_module("codist")
    except (ImportError, OSError):
        return Check("missing", "codist cannot be imported")
    version = getattr(module, "__version__", "")
    return Check("ok", version if isinstance(version, str) else "")


def _repository() -> Check:
    missing = [f"{part}/" for part in REPO_PARTS if not (Path.cwd() / part).is_dir()]
    return Check("missing" if missing else "ok", ", ".join(missing))


def _credentials(path: str | None) -> Check:
    """凭据只报 set / unset / shape 三态；值不进任何输出。"""
    if path is not None:
        target = Path(path)
    else:
        home = os.environ.get("DSH_HOME", "")
        if not home:
            return Check("unset", "DSH_HOME unset")
        target = Path(home) / ".credentials.yaml"
    if not target.is_file():
        return Check("unset", "absent")
    try:
        text = target.read_text(encoding="utf-8")
    except UnicodeError:
        return Check("shape", "unparsable")
    except OSError:
        return Check("unset", "unreadable")
    if not host_selfcheck.mapping_shape(text):
        return Check("shape", "unparsable")
    if _credential_state_text(text) == "set":
        return Check("set")
    return Check("unset", "record key absent")


def _host(credentials: str | None) -> Check:
    """当前宿主的只读自检（REQ-59）；跳过时把原因留在 detail 里。"""
    state = host_selfcheck.check(os.environ, credentials=credentials)
    status = state["status"]
    if status == "skipped":
        return Check("skipped", state.get("skip_reason") or "host not configured")
    detail = ", ".join(
        f"{key}: {value}"
        for key, value in state.get("checks", {}).items()
        if value != "ok"
    )
    return Check(status, detail)


def inspect(credentials: str | None = None) -> dict[str, Check]:
    """Run every check once; key order is the stable summary order."""
    return {
        "interpreter": _interpreter(),
        "package": _package(),
        "repository": _repository(),
        "credentials": _credentials(credentials),
        "host": _host(credentials),
    }


def _missing(checks: dict[str, Check]) -> list[str]:
    result: list[str] = []
    for key in SUMMARY_KEYS:
        check = checks[key]
        if check.status in ("ok", "set", "skipped"):
            continue
        result.append(f"{key}: {check.detail}" if check.detail else key)
    return result


def _skipped(checks: dict[str, Check]) -> list[str]:
    return [
        f"{key}: {checks[key].detail}" if checks[key].detail else key
        for key in SUMMARY_KEYS
        if checks[key].status == "skipped"
    ]


def _print_human(checks: dict[str, Check]) -> None:
    for key in SUMMARY_KEYS:
        check = checks[key]
        suffix = f" ({check.detail})" if check.detail else ""
        print(f"{key}: {check.status}{suffix}")


def _print_json(checks: dict[str, Check], missing: list[str], *, cards: list[dict[str, str]]) -> None:
    payload = {key: checks[key].status for key in SUMMARY_KEYS}
    payload["missing"] = missing
    payload["skipped"] = _skipped(checks)
    if cards:
        payload["worker_cards"] = cards
    print(json.dumps(payload, ensure_ascii=False))


# --------------------------------------------------------------------------- #
# 命令面：--skills / --rules
# --------------------------------------------------------------------------- #


def _rules_command(root: Path, *, confirmed: bool, as_json: bool) -> int:
    if as_json:
        try:
            result = inject_rules(root, confirmed=confirmed)
        except RuleDecisionRequired as exc:
            print(json.dumps({"ok": False, "code": exc.code, "detail": str(exc)},
                             ensure_ascii=False))
            return 2
        print(json.dumps(dict(result, ok=True), ensure_ascii=False))
        return 0
    status = check_rules(root)
    if status.code:
        print(f"{status.code}: {status.message}（{status.file or '规则文件'}）", file=sys.stderr)
        return 2
    try:
        result = inject_rules(root, confirmed=confirmed)
    except RuleDecisionRequired as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 2
    print(f"规则文件: {result['path']}（{result['reason']}）")
    print(f"动作: {result['action']}；状态: {result['before']} -> {result['after']}")
    print(f"版本: {result['version']}")
    print(f"digest: {result['digest']}")
    return 0


def _skills_command(root: Path) -> int:
    report = check_skills(root)
    if report.findings:
        first, *rest = report.findings
        print(f"{first['code']}: {first['path']} {first['message']}", file=sys.stderr)
        for finding in rest:
            print(f"{finding['code']}: {finding['path']} {finding['message']}",
                  file=sys.stderr)
        return 2
    print("skills 清单（五片 skill + 一片路由；每片 <=200 行，路由 <=50 行）：")
    for entry in report.entries:
        limit = ROUTER_MAX_LINES if entry.kind == "router" else SLICE_MAX_LINES
        state = f"{entry.lines} 行" if entry.exists else "缺失"
        print(f"  {entry.kind:6} {entry.name:20} {state:>6}（上限 {limit}）  {entry.title}")
    print(f"一次只加载一片：加载两片以上视为阶段判断错误。")
    print(f"命令核对：{report.references} 条 {{python}} -m codist.* 引用全部被工具支持。")
    print(f"worker 模块：{' '.join(report.worker_modules)}")
    return 0


def _print_card_findings(findings: list[dict[str, str]], *, stream: Any) -> None:
    for item in findings:
        print(f"{item['code']} {item['path']}: {item['message']}；fix: {item['fix']}", file=stream)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _Parser(prog="{python} -m codist.doctor")
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    parser.add_argument("--credentials", default=None, help="explicit credentials file")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--preflight", choices=PREFLIGHT_MODES, help="evaluate the dispatch environment without starting a channel")
    group.add_argument("--skills", action="store_true",
                       help="列五片 skill 与路由，并核对 skill 引用的命令（REQ-30/31）")
    group.add_argument("--rules", action="store_true",
                       help="检测项目实际在用的规则文件并注入规则块（REQ-29）")
    group.add_argument("--worker-cards", action="store_true",
                       help="只检查 worker 作战卡的 60 行与内容门禁（AC-192）")
    parser.add_argument("--confirmed", action="store_true",
                        help="首次注入已获项目方确认（只与 --rules 一起用）")
    parser.add_argument("--root", default=".", help="技能、规则和 worker 作战卡的项目根")
    try:
        args = parser.parse_args(argv)
    except ValueError:
        print("E_USAGE: invalid arguments", file=sys.stderr)
        return 3
    if args.confirmed and not args.rules:
        print("E_USAGE: --confirmed 只能与 --rules 一起用", file=sys.stderr)
        return 3

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    root = Path(args.root)
    if args.preflight:
        result = preflight(root, args.preflight)
        if args.json:
            print(json.dumps(result, ensure_ascii=False))
        else:
            for check in result["checks"]:
                print(f"{check['code'] or 'OK'} {check['detail']}")
        return 0 if result["ok"] else 2
    if args.skills:
        return _skills_command(root)
    if args.rules:
        return _rules_command(root, confirmed=args.confirmed, as_json=args.json)

    cards = []
    if args.worker_cards or (root / "worker").exists() or (root / "src/codist/worker_config.py").is_file():
        from .teaching_cards import MAX_LINES, check_worker_cards

        cards = check_worker_cards(root)
        if args.worker_cards:
            if args.json:
                print(json.dumps(cards, ensure_ascii=False))
            elif cards:
                _print_card_findings(cards, stream=sys.stderr)
            else:
                print(f"worker 作战卡通过（每张 ≤{MAX_LINES} 行）")
            return 2 if cards else 0

    checks = inspect(args.credentials)
    missing = _missing(checks)
    if args.json:
        _print_json(checks, missing, cards=cards)
    else:
        _print_human(checks)
        _print_card_findings(cards, stream=sys.stderr)
    if missing:
        print(f"{MISSING_CODE}: {'; '.join(missing)}", file=sys.stderr)
        return 2
    return 2 if cards else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
