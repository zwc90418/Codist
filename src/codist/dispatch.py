"""dispatch = 一次 agent 启动（REQ-09 / AC-14）。

    requested.payload = {dispatch_id, kind, target, runner, timeout_s, prompt, fingerprint}
    ended.payload     = {dispatch_id, outcome, exit_code, error_class, excerpt, tier, blocked_code}
一次派工记录 requested → started → ended，同一 dispatch_id 贯穿三条事件。重派使用新 id。
单轮耗时由 started.at → ended.at 派生。旧两事件在只读回放时沿用 pair_duration()。
幂等键=dispatch_id：同请求已完成则返回 duplicate，发现尚未完成或请求冲突则拒绝。
档 1–3 只记 tier，档 4 记 BLOCK_AUTH_REQUIRED（8 码闭集内）；task.blocked 仍由督导写。
截断摘录只放 path+sha256。runner 前提交启动事件，runner 在账本锁外运行。
"""

from __future__ import annotations
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from contextlib import nullcontext
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from . import activation, channel_probe, flow_model, ledger_core, ledger_store, worker_runtime
from .canonical import content_hash
from .cross_dispatch_prior import select_cross_dispatch_prior as select_cross_dispatch_prior
from .worker_runtime import DispatchError, check_axes, require_initiator, require_stage, single_artifact
SCHEMA = "codist/dispatch-spec@1"
REQUESTED = ledger_core.DISPATCH_REQUESTED
STARTED = ledger_core.DISPATCH_STARTED
DEFERRED = ledger_core.DISPATCH_DEFERRED
ENDED = ledger_core.DISPATCH_ENDED
KINDS, _AXES = frozenset({"worker", "review"}), ("worker_type", "artifact_kind", "stage")
DRY_RUN_AXES = ("code", "drawing", "drawing")
REQUESTED_OPTIONAL_FIELDS = frozenset((*_AXES, "worker_md", "config_digest"))
#: dsh/claude/codex 来自 PRD §3.4；local 只用于离线夹具与测试通道。
CHANNELS = channel_probe.CHANNELS
ERROR_CLASSES = frozenset({"provider_overload", "auth", "crash"})
SPEC_FILE, RUNS_DIR = "dispatch.json", "dispatch-runs"
EXCERPT_LINES, MAX_EXCERPT_BYTES = 100, 64 * 1024
_DISPATCH_ID = re.compile(r"D-[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
_ACTOR = {"role": "supervisor", "id": "codist.dispatch"}
_CLI_ACTOR = {"role": "operator", "id": "codist.flow"}
_FAILURE_TIERS, _BLOCK_CODE = {"timeout": 1, "crash": 2, "provider_overload": 3, "auth": 4}, {"auth": "BLOCK_AUTH_REQUIRED"}

@dataclass(frozen=True, slots=True)
class Runner:
    channel: str
    vendor: str
    model: str
    effort: str | None = None
    readonly: bool = False
    run_id: str | None = None
    group_id: str | None = None

    def as_payload(self) -> dict[str, str | None]:
        payload = {"channel": self.channel, "vendor": self.vendor, "model": self.model}
        if self.effort is not None:
            payload["effort"] = self.effort
        return payload if self.run_id is None else payload | {"run_id": self.run_id, "group_id": self.group_id}


@dataclass(frozen=True, slots=True)
class DispatchSpec:
    dispatch_id: str
    kind: str
    target: str
    runner: Runner
    timeout_s: int
    prompt_path: str
    prompt_sha256: str
    command: tuple[str, ...] = ()
    classify: tuple[tuple[int, str], ...] = ()
    worker_type: str | None = None
    artifact_kind: str | None = None
    stage: str | None = None
    drawing_id: str | None = None
    drawing_revision: int | None = None

    def classify_map(self) -> dict[int, str]:
        return dict(self.classify)


@dataclass(frozen=True, slots=True)
class _TargetInfo:
    text: str
    drawing_id: str | None
    code_like: bool


@dataclass(frozen=True, slots=True)
class RawResult:
    exit_code: int | None
    output: str = ""
    timed_out: bool = False
    failure: str | None = None


@dataclass(frozen=True, slots=True)
class Outcome:
    outcome: str
    exit_code: int | None
    error_class: str | None
    tier: int | None
    blocked_code: str | None


@dataclass(frozen=True, slots=True)
class OnceResult:
    dispatch_id: str
    status: str
    outcome: str
    exit_code: int
    tier: int | None
    duration_s: float
    output: str | None = None


def sha256_file(path: Path) -> str:
    """按字节算文件 sha256（不做换行归一）。"""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError as exc:
        raise DispatchError("io", f"读不到 {path.name}: {exc}") from exc


def _relative_posix(value: object, name: str) -> str:
    if not isinstance(value, str) or not value:
        raise DispatchError("invalid_input", f"{name} 必须是非空字符串")
    text = value.replace("\\", "/")
    if text.startswith("/") or re.match(r"^[A-Za-z]:", text):
        raise DispatchError("invalid_input", f"{name} 必须是仓库相对路径：{value!r}")
    if any(part in {"", ".", ".."} for part in text.split("/")):
        raise DispatchError("invalid_input", f"{name} 含空段/./..：{value!r}")
    return text


def _require_keys(data: dict, required: Sequence[str], allowed: Sequence[str], where: str) -> None:
    missing, extra = sorted(set(required) - set(data)), sorted(set(data) - set(allowed))
    if missing or extra:
        raise DispatchError("invalid_input", f"{where} 字段不匹配：缺 {missing}，多 {extra}")


def _require_dispatch_id(dispatch_id: object) -> str:
    if not isinstance(dispatch_id, str) or _DISPATCH_ID.fullmatch(dispatch_id) is None:
        raise DispatchError("invalid_input", f"dispatch_id 不合法：{dispatch_id!r}")
    return dispatch_id


def parse_spec(data: object, root: Path) -> DispatchSpec:
    """把 ``dispatch.json``/测试字典转成 :class:`DispatchSpec`；缺字段即拒。"""
    if not isinstance(data, dict):
        raise DispatchError("invalid_input", "dispatch spec 必须是 JSON 对象")
    _require_keys(data, ("dispatch_id", "kind", "target", "runner", "timeout_s", "prompt"),
                  ("schema", "dispatch_id", "kind", "target", "runner", "timeout_s",
                   "prompt", "command", "classify", "artifacts", "drawing_id", "drawing_revision", *_AXES),
                  "dispatch spec")
    if "schema" in data and data["schema"] != SCHEMA: raise DispatchError("invalid_input", f"dispatch spec schema 必须是 {SCHEMA!r}")
    dispatch_id = _require_dispatch_id(data["dispatch_id"])
    worker_type = data.get("worker_type")
    artifact_kind = data.get("artifact_kind")
    if "artifacts" in data and single_artifact(data["artifacts"]) != artifact_kind:
        raise DispatchError("invalid_input", "E_FIELD_OUT_OF_RANGE: artifacts must match artifact_kind")
    stage = data.get("stage")
    drawing_id, drawing_revision = data.get("drawing_id"), data.get("drawing_revision")
    if drawing_id is not None and not isinstance(drawing_id, str):
        raise DispatchError("invalid_input", "E_TYPE_MISMATCH: drawing_id must be a string")
    if drawing_revision is not None and type(drawing_revision) is not int:
        raise DispatchError("invalid_input", "E_TYPE_MISMATCH: drawing_revision must be an integer")
    if "stage" in data:
        require_stage(stage)
    if "worker_type" in data and (not isinstance(worker_type, str) or not worker_type.strip()):
        raise DispatchError("invalid_input", "E_TYPE_MISMATCH: worker_type must be a nonempty string")
    if "artifact_kind" in data:
        single_artifact([artifact_kind])
    if not isinstance(data["kind"], str) or data["kind"] not in KINDS:
        raise DispatchError("invalid_input", f"kind 必须是 {sorted(KINDS)} 之一")
    target = data["target"]
    if not isinstance(target, str) or not target.strip():
        raise DispatchError("invalid_input", "target 必须是非空字符串")
    runner = data["runner"]
    if not isinstance(runner, dict):
        raise DispatchError("invalid_input", "runner 必须是对象")
    _require_keys(runner, ("channel", "vendor", "model"),
                  ("channel", "vendor", "model", "readonly"), "runner")
    if not isinstance(runner["channel"], str) or runner["channel"] not in CHANNELS:
        raise DispatchError("invalid_input", f"runner.channel 必须是 {sorted(CHANNELS)} 之一")
    for key in ("vendor", "model"):
        if not isinstance(runner[key], str) or not runner[key].strip(): raise DispatchError("invalid_input", f"runner.{key} 必须是非空字符串")
    readonly = runner.get("readonly", False)
    if type(readonly) is not bool:
        raise DispatchError("invalid_input", "runner.readonly 必须是布尔值")
    timeout_s = data["timeout_s"]
    if type(timeout_s) is not int or timeout_s <= 0:
        raise DispatchError("invalid_input", "timeout_s 必须是正整数")
    prompt = data["prompt"]
    prompt_path = prompt if isinstance(prompt, str) else None
    if isinstance(prompt, dict):
        _require_keys(prompt, ("path",), ("path",), "prompt")
        prompt_path = prompt["path"]
    if prompt_path is None: raise DispatchError("invalid_input", "prompt 必须是路径字符串或 {path}")
    relative = _relative_posix(prompt_path, "prompt.path")
    source = root / relative
    if not source.is_file():
        raise DispatchError("invalid_input", f"prompt 文件不存在：{relative}")
    command = data.get("command", ())
    if not isinstance(command, (list, tuple)) or any(
            not isinstance(item, str) or not item for item in command):
        raise DispatchError("invalid_input", "command 必须是字符串数组")
    classify = data.get("classify", {})
    if not isinstance(classify, dict):
        raise DispatchError("invalid_input", "classify 必须是 {退出码: 错误分类} 对象")
    pairs: list[tuple[int, str]] = []
    for key, value in classify.items():
        try:
            code = int(key)
        except (TypeError, ValueError):
            raise DispatchError("invalid_input", f"classify 键必须是整数退出码：{key!r}")
        if not isinstance(value, str) or value not in ERROR_CLASSES:
            raise DispatchError("invalid_input", f"classify 错误分类不在闭集里：{value!r}")
        pairs.append((code, value))
    return DispatchSpec(dispatch_id, str(data["kind"]), target,
                        Runner(runner["channel"], runner["vendor"], runner["model"], readonly=readonly),
                        timeout_s, relative, sha256_file(source),
                        tuple(command), tuple(sorted(pairs)),
                        worker_type=worker_type, artifact_kind=artifact_kind, stage=stage,
                        drawing_id=drawing_id, drawing_revision=drawing_revision)


def _read_spec(root: Path, path: str | Path | None) -> dict:
    spec_path = Path(SPEC_FILE if path is None else path)
    if not spec_path.is_absolute():
        spec_path = root / spec_path
    try:
        data = json.loads(spec_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise DispatchError("io", f"读不到 dispatch spec：{exc}") from exc
    if not isinstance(data, dict):
        raise DispatchError("invalid_input", "dispatch spec 必须是 JSON 对象")
    return data


def load_spec(root: str | Path, path: str | Path | None = None) -> DispatchSpec:
    root = Path(root)
    return parse_spec(_read_spec(root, path), root)


def requested_payload(spec: DispatchSpec, *, fields: Mapping[str, object] | None = None) -> dict[str, object]:
    optional = dict(fields) if fields is not None else {}
    unexpected = optional.keys() - REQUESTED_OPTIONAL_FIELDS
    if unexpected:
        raise DispatchError("invalid_input", f"fields 含不允许的键：{sorted(map(repr, unexpected))}")
    base = {"dispatch_id": spec.dispatch_id, "kind": spec.kind, "target": spec.target,
            "runner": spec.runner.as_payload(), "timeout_s": spec.timeout_s,
            "prompt": {"path": spec.prompt_path, "sha256": spec.prompt_sha256}}
    base.update(optional)
    for axis in _AXES:
        value = getattr(spec, axis)
        if value is None:
            continue
        if axis in optional and optional[axis] != value:
            raise DispatchError("conflict", f"fields cannot override spec.{axis}")
        base[axis] = value
    identity = {**base, "command": list(spec.command), "classify": dict(spec.classify)}
    if spec.drawing_id is not None or spec.drawing_revision is not None:
        identity.update(drawing_id=spec.drawing_id, drawing_revision=spec.drawing_revision)
    fingerprint = content_hash(identity)
    return {**base, "fingerprint": fingerprint}


def ended_payload(spec: DispatchSpec, outcome: Outcome, excerpt: dict[str, str]) -> dict[str, object]:
    """ended 的 payload；没有任何耗时字段。"""
    return {"dispatch_id": spec.dispatch_id, "outcome": outcome.outcome,
            "exit_code": outcome.exit_code, "error_class": outcome.error_class,
            "excerpt": dict(excerpt), "tier": outcome.tier,
            "blocked_code": outcome.blocked_code}


def failure_tier(error_class: str | None) -> tuple[int, str | None]:
    """失败分类 → (档位, blocked 码)；档 1–3 的码必须是 None。"""
    if not isinstance(error_class, str) or error_class not in _FAILURE_TIERS:
        raise DispatchError("invalid_input", f"未知错误分类：{error_class!r}")
    code = _BLOCK_CODE.get(error_class)
    if code is not None and code not in flow_model.BLOCKED_CODES:
        raise DispatchError("invalid_input", f"blocked 码不在 8 码闭集里：{code!r}")
    return _FAILURE_TIERS[error_class], code


def classify_result(spec: DispatchSpec, raw: RawResult) -> Outcome:
    """把 runner 原始返回归到 returned/timeout/error 与四档。"""
    if raw.timed_out:
        tier, code = failure_tier("timeout")
        return Outcome("timeout", None, None, tier, code)
    if raw.failure is not None:
        tier, code = failure_tier("crash")
        return Outcome("error", None, "crash", tier, code)
    if raw.exit_code == 0:
        return Outcome("returned", 0, None, None, None)
    error_class = spec.classify_map().get(raw.exit_code, "crash")
    tier, code = failure_tier(error_class)
    return Outcome("error", raw.exit_code, error_class, tier, code)


def _command_runner(spec: DispatchSpec, root: Path) -> RawResult:
    """真实运行：``{python}`` 换成当前解释器，其余参数原样。"""
    argv = [sys.executable if item == "{python}" else item for item in spec.command]
    round_limit = worker_runtime.round_limit_s(spec.worker_type, legacy_limit_s=spec.timeout_s)
    env = None if spec.runner.effort is None else {
        **os.environ, **{f"CODIST_RUNNER_{key.upper()}": value for key, value in spec.runner.as_payload().items()},
    }
    if spec.runner.readonly:
        env = {**(os.environ if env is None else env), "CODIST_RUNNER_READONLY": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run(argv, cwd=root, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=min(spec.timeout_s, round_limit), check=False, env=env)
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or ""
        if isinstance(output, bytes):
            output = output.decode("utf-8", "replace")
        return RawResult(None, output, timed_out=True)
    except OSError as exc:
        return RawResult(None, str(exc), failure="crash")
    output = done.stdout or ""
    if done.stderr:
        output = f"{output}\n{done.stderr}" if output else done.stderr
    return RawResult(done.returncode, output)


def write_excerpt(root: Path, dispatch_id: str, output: str) -> dict[str, str]:
    """把截断摘录原子写到 ``dispatch-runs/<id>/excerpt.txt``，返回 {path, sha256}。"""
    directory = root / RUNS_DIR / dispatch_id
    lines = output.splitlines()
    text = "\n".join(lines[:EXCERPT_LINES]) + ("\n" if len(lines) > EXCERPT_LINES else "")
    data = text.encode("utf-8")
    if len(data) > MAX_EXCERPT_BYTES:
        data = data[:MAX_EXCERPT_BYTES].decode("utf-8", "ignore").encode("utf-8")
    try:
        directory.mkdir(parents=True, exist_ok=True)
        temporary = directory / f".excerpt-{os.getpid()}.tmp"
        with temporary.open("wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, directory / "excerpt.txt")
    except OSError as exc:
        raise DispatchError("io", f"写摘录失败：{exc}") from exc
    return {"path": f"{RUNS_DIR}/{dispatch_id}/excerpt.txt",
            "sha256": hashlib.sha256(data).hexdigest()}


def pair_duration(requested: dict, ended: dict) -> float:
    """按旧两事件口径读取 requested → ended 耗时（秒）。"""
    return worker_runtime.dispatch_duration(requested, ended, anchor=REQUESTED)


def _duplicate_result(
    spec: DispatchSpec, requested: dict, started: dict | None, ended: dict,
    *, fields: Mapping[str, object] | None = None,
) -> OnceResult:
    if (requested.get("payload") or {}) != requested_payload(spec, fields=fields):
        raise DispatchError("conflict", f"dispatch_id {spec.dispatch_id} 已存在且请求不同，拒绝覆盖")
    payload = ended.get("payload") or {}
    outcome = str(payload.get("outcome", "returned"))
    duration = (pair_duration(requested, ended) if started is None else
                worker_runtime.dispatch_duration(started, ended, anchor=STARTED))
    return OnceResult(spec.dispatch_id, "duplicate", outcome,
                      0 if outcome == "returned" else 1, payload.get("tier"),
                      duration)


def _check_existing(
    ledger: "ledger_store.Ledger", spec: DispatchSpec, *, fields: Mapping[str, object] | None = None,
) -> OnceResult | None:
    events = worker_runtime.dispatch_events(ledger.verified_events(), spec.dispatch_id)
    if events.requested is None:
        return None
    if events.ended is None:
        raise DispatchError("conflict", f"dispatch_id {spec.dispatch_id} 尚未完成，拒绝重复派发")
    return _duplicate_result(spec, events.requested, events.started, events.ended, fields=fields)


def request(
    ledger: "ledger_store.Ledger", spec: DispatchSpec, at: str | None,
    *, locked: bool = False, fields: Mapping[str, object] | None = None,
    actor: dict[str, str] | None = None,
) -> dict:
    """追加 requested，进入等待启动的状态。"""
    initiator = _ACTOR if actor is None else actor
    require_initiator(ledger, initiator, REQUESTED, spec.dispatch_id)
    payload = requested_payload(spec, fields=fields)
    return ledger.append(REQUESTED, initiator, {"kind": "dispatch", "id": spec.dispatch_id},
                         payload, at=at, locked=locked)


def end(ledger: "ledger_store.Ledger", spec: DispatchSpec, outcome: Outcome, excerpt: dict[str, str], at: str | None,
        *, locked: bool = False, actor: dict[str, str] | None = None) -> dict:
    """追加 ended，在同一把锁下核对同一 dispatch_id 的 started。"""
    initiator = _ACTOR if actor is None else actor
    require_initiator(ledger, initiator, ENDED, spec.dispatch_id)
    with nullcontext() if locked else ledger.locked():
        events = worker_runtime.dispatch_events(ledger.verified_events(), spec.dispatch_id)
        ledger_core.require_dispatch_started(spec.dispatch_id, events.started)
        if events.ended is not None:
            raise DispatchError("conflict", f"dispatch_id {spec.dispatch_id} 已结束")
        return ledger.append(ENDED, initiator, {"kind": "dispatch", "id": spec.dispatch_id},
                             ended_payload(spec, outcome, excerpt), at=at, locked=True)


def _normalize_target(target: str) -> _TargetInfo:
    text = target.strip()
    segments = text.split("/")
    if (":" in text or "\\" in text or text.startswith((".", "/"))
            or any(segment in ("", ".", "..") for segment in segments)):
        raise DispatchError("invalid_input", f"E_FIELD_OUT_OF_RANGE: invalid target path in {target!r}")
    first = segments[0]
    if re.fullmatch(r"DRW-\d+", first, re.IGNORECASE):
        return _TargetInfo(text, first.upper(), True)
    code_like = any(segment.upper().startswith("DRW-") for segment in segments)
    return _TargetInfo(text, None, code_like)


def _dispatch_target(target: str) -> tuple[str | None, str]:
    """解析影响面门使用的完整任务范围。"""
    normalized = _normalize_target(target)
    text = normalized.text
    _, separator, task = text.partition("/")
    drawing_id = normalized.drawing_id
    if (drawing_id is None or len(drawing_id) != len("DRW-0000")
            or (separator and re.fullmatch(r"T\d{2}", task) is None)):
        return None, text
    return drawing_id, f"{drawing_id}{separator}{task}"


def _drawing_modules(root: str | Path, drawing_id: str) -> list[str] | None:
    """目标图纸声明的模块集合；**确认不了就返回 ``None``**（不能当成"没有模块"）。

    影响面 ``minor`` 的模块级判据要靠它：文件缺失、机器块坏、``architecture`` 缺失、
    ``modules`` 不是数组、或数组里有条目缺 id，都算"无法确认"（fail-closed）；
    只有**明确声明了空数组**才是"这张图没有模块"。
    """
    path = Path(root) / "drawings" / f"{drawing_id}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    from .drawing_parse import parse_document
    block, findings = parse_document(text)
    if block is None or findings:
        return None
    architecture = block.get("architecture")
    if not isinstance(architecture, dict):
        return None
    modules = architecture.get("modules")
    if not isinstance(modules, list):
        return None
    ids: list[str] = []
    for item in modules:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            return None
        ids.append(item["id"])
    return sorted(set(ids))


def impact_gate(root: str | Path, spec: DispatchSpec, *, now: str | None = None) -> None:
    """REQ-98 的「派工请求」阻塞点：影响面 hold 挡住就不派工（fail-closed）。

    只在生效点（账本里第一条 ``@3`` 的 ``arch.registered``）之后判；**账本读不了直接拒**
    （不把"读不到"当成"没生效"）。
    """
    from . import arch_impact

    try:
        # 影响面判定读的是**验证过**的事件：只验 seq 的读取面会让篡改过的
        # ``arch.registered.payload.schema`` 把"生效点"抹掉，从而误放行。
        events = ledger_store.Ledger(root).verified_events()
    except (ledger_store.LedgerError, OSError) as exc:
        detail = getattr(exc, "detail", str(exc))
        code = getattr(exc, "code", "E_LEDGER_BUSY")
        raise DispatchError(
            "io", f"{code}: 账本不可读（{detail}）：影响面无法判定，拒绝派工"
        ) from exc
    drawing_id, task = _dispatch_target(spec.target)
    modules = _drawing_modules(root, drawing_id) if drawing_id is not None else []
    findings = arch_impact.check_hold(
        root,
        "dispatch_request",
        events=events,
        drawing_id=drawing_id,
        task=task,
        modules=modules if modules is not None else None,
        now=now,
    )
    if findings:
        detail = "；".join(f"{item['code']} {item['path']}: {item['message']}" for item in findings)
        raise DispatchError("conflict", f"派工被影响面 hold 挡住：{detail}")


def review_gate(root: str | Path, *, now: str | None = None) -> None:
    """REQ-131 派工门：**只认 P0/P1 已清**（P2 债不阻塞派工）。

    判据只有 :func:`codist.review_checks.gates` 一处；这里只负责把拒绝转成
    :class:`DispatchError`。被拒时**一条 ``dispatch.requested`` 都不写**。
    ``now`` 是派工请求时点：operator 豁免是否过期由它判（不读墙钟）。
    """
    from . import review_checks

    result = review_checks.gates(root, now=now)["dispatch"]
    if result["verdict"] != "fail":
        return
    detail = "；".join(
        f"{item['code']} {item['path']}: {item['message']}"
        for item in result["findings"]
    )
    raise DispatchError("conflict", f"派工门拒绝：{detail}")


def _write_gate(store: ledger_store.Ledger, clock: Callable[[], str]):
    legacy = None if store.monotonic_writes() else clock()
    at, visible, physical = store.gate_view(lambda: worker_runtime.parse_event_at(legacy, "clock"))
    return legacy if legacy is not None else ledger_store.ledger_time_view.format_effective_at(at), at, visible, physical


def _request_gates(root: str | Path, spec: DispatchSpec, store: ledger_store.Ledger, *, clock: Callable[[], str], drawing_store=None):
    now, at, visible, physical = _write_gate(store, clock)
    if drawing_store is not None:
        physical = drawing_store.verified_events()
        visible = ledger_store.ledger_time_view.visible_prefix(physical, at)
    if reason := _drawing_closed_reason(store, spec, visible=visible, physical=physical):
        raise DispatchError("conflict", reason)
    review_gate(root, now=now)
    impact_gate(root, spec, now=now)
    return now, visible, physical


def check_request_gates(root: str | Path, spec: DispatchSpec, store: ledger_store.Ledger, *, clock: Callable[[], str], drawing_store=None) -> str:
    return _request_gates(root, spec, store, clock=clock, drawing_store=drawing_store)[0]


def _drawing_closed_reason(
    ledger: "ledger_store.Ledger", spec: DispatchSpec, *, visible=None, physical=None,
) -> str | None:
    """REQ-73：只有可见的重开能解除收口限制。"""
    drawing_id = _normalize_target(spec.target).drawing_id
    if drawing_id is None:
        return None
    prefix = ledger.verified_events() if visible is None else visible
    def matches(row, *kinds):
        return row["type"] in kinds and row["payload"].get("drawing_id") == drawing_id
    _, hidden = ledger_store.ledger_time_view.classify_suffix(
        physical or (), prefix, relevant=lambda row: matches(row, "drawing.closed"))
    last = next((row for row in reversed(prefix) if matches(row, "drawing.closed", "drawing.reopened")), None)
    closed = hidden or (last if last and last["type"] == "drawing.closed" else None)
    if closed is None:
        return None
    return f"E_SCOPE_FROZEN: {drawing_id} 已收口（seq {closed.get('seq')}）；收口后不得再派工，要改先走 drawing.reopened 授权重开"


def _check_start_time(requested_at: str, started_at: str) -> None:
    start = worker_runtime.parse_event_at(started_at, "started.at")
    requested = worker_runtime.parse_event_at(requested_at, "requested.at")
    if ledger_store.ledger_time_view.is_before(start, requested):
        raise DispatchError("invalid_input", "started.at 早于 requested.at（时间倒序）")


def _probe_request(
    store: ledger_store.Ledger, spec: DispatchSpec, plan: channel_probe.WorkerPlan,
    probe: channel_probe.Transport, initiator: dict[str, str], requested_at: str,
    clock: Callable[[], str],
) -> tuple[DispatchSpec, dict] | None:
    decision = channel_probe.probe_serial(plan.groups, probe)
    try:
        plan.verify_selection(decision)
    except channel_probe.ChannelPriorityError as exc:
        raise DispatchError("conflict", str(exc)) from exc
    with store.locked():
        at, _, _, _ = _write_gate(store, clock)
        obj = {"kind": "dispatch", "id": spec.dispatch_id}
        index = decision.actual_index
        if index is None:
            deferred = worker_runtime.parse_event_at(at, "deferred.at")
            requested = worker_runtime.parse_event_at(requested_at, "requested.at")
            if ledger_store.ledger_time_view.is_before(deferred, requested):
                raise DispatchError("invalid_input", "deferred.at 早于 requested.at（时间倒序）")
            store.append(DEFERRED, initiator, obj, {
                "dispatch_id": spec.dispatch_id, "worker_type": spec.worker_type,
                "artifact_kind": spec.artifact_kind, "stage": spec.stage,
                "tried_groups": [attempt.group_id for attempt in decision.attempts], "reason": "no_channel",
            }, at=store.legacy_stamp(at), locked=True)
            return None
        _check_start_time(requested_at, at)
        group = plan.groups[index]
        selected = Runner(**{field: group[field] for field in channel_probe.GROUP_FIELDS},
                          readonly=spec.runner.readonly)
        started = store.append(STARTED, initiator, obj, {
            "dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256,
            "group_id": decision.attempts[index].group_id, "config_digest": plan.config_digest,
            "runner": selected.as_payload(),
        }, at=store.legacy_stamp(at), locked=True)
        return replace(spec, runner=selected), started


def once(
    root: str | Path,
    *,
    spec: DispatchSpec | None = None,
    spec_path: str | Path | None = None,
    runner: Callable[[DispatchSpec, Path], RawResult] | None = None,
    probe: channel_probe.Transport | None = None,
    now: Callable[[], str] | None = None,
    ledger: "ledger_store.Ledger | None" = None,
    expected_stage: str | None = None,
    actor: dict[str, str] | None = None,
) -> OnceResult:
    """跑一次派工并记录生命周期。三轴派发由督导传入工具给出的 expected_stage。

    已解析 spec 的调用来自受信任的内部调用方。按路径读取的入口默认是直接 CLI，
    受信任的文件调用方须显式提供督导 actor。顺序重复同一 id 无副作用。
    """
    return _execute(
        root, spec=spec, spec_path=spec_path, runner=runner, probe=probe, now=now,
        ledger=ledger, expected_stage=expected_stage, actor=actor, dry_run=False,
    )


def _execute(
    root: str | Path,
    *,
    dry_run: bool,
    spec: DispatchSpec | None = None,
    spec_path: str | Path | None = None,
    runner: Callable[[DispatchSpec, Path], RawResult] | None = None,
    probe: channel_probe.Transport | None = None,
    now: Callable[[], str] | None = None,
    ledger: "ledger_store.Ledger | None" = None,
    expected_stage: str | None = None,
    actor: dict[str, str] | None = None,
) -> OnceResult:
    if dry_run and ledger is None:
        raise ledger_core.CapabilityError("dry-run dispatch requires an isolated ledger")
    root = Path(root)
    if not root.is_dir():
        raise DispatchError("invalid_input", f"root 不存在：{root}")
    if spec is not None and spec_path is not None:
        raise DispatchError("invalid_input", "spec 与 spec_path 只能二选一")
    initiator = dict(actor if actor is not None else (_CLI_ACTOR if spec is None else _ACTOR))
    clock_source = None if now is None else lambda: worker_runtime.parse_event_at(now(), "clock")
    store = ledger or ledger_store.Ledger(root, clock_source=clock_source)
    if spec is None:
        data = _read_spec(root, spec_path)
        if not dry_run and tuple(data.get(axis) for axis in _AXES) == DRY_RUN_AXES:
            raise ledger_core.CapabilityError("dry-run dispatch requires codist.dry_run.run")
        require_initiator(store, initiator, REQUESTED, _require_dispatch_id(data.get("dispatch_id")))
        spec = parse_spec(data, root)
    else:
        if not dry_run and tuple(getattr(spec, axis) for axis in _AXES) == DRY_RUN_AXES:
            raise ledger_core.CapabilityError("dry-run dispatch requires codist.dry_run.run")
        require_initiator(store, initiator, REQUESTED, _require_dispatch_id(spec.dispatch_id))
    if dry_run:
        if spec.runner.readonly is not True:
            raise ledger_core.CapabilityError("dry-run dispatch requires a read-only runner")
        if spec.kind != "worker" or tuple(getattr(spec, axis) for axis in _AXES) != DRY_RUN_AXES:
            raise DispatchError("invalid_input", "E_FIELD_OUT_OF_RANGE: dry run requires a read-only code worker on a drawing")
        if expected_stage is None:
            expected_stage = "drawing"
    has_axes = expected_stage is not None or any(getattr(spec, axis) is not None for axis in _AXES)
    target_info = _normalize_target(spec.target)
    target_drawing = target_info.drawing_id
    if target_info.code_like and target_drawing is None:
        raise DispatchError("invalid_input", f"E_FIELD_OUT_OF_RANGE: invalid target drawing in {spec.target!r}")
    if dry_run and target_drawing is not None and target_drawing != spec.drawing_id:
        raise DispatchError("invalid_input", "E_FIELD_OUT_OF_RANGE: dry-run target does not match drawing_id")
    if not has_axes:
        replay = _check_existing(store, spec)
        if replay is not None:
            return replay
    if has_axes:
        check_axes(spec.worker_type, spec.artifact_kind, spec.stage, expected_stage, enforce_write=not dry_run)
    elif spec.drawing_id is not None or target_drawing is not None:
        raise DispatchError("invalid_input", "E_DISPATCH_NO_STAGE: code dispatch requires the three axes")
    worker_type = spec.worker_type
    use_worker_plan = worker_type is not None and (
        not dry_run or probe is not None
        or any((root / "worker" / f"{name}.json").exists() for name in (worker_type, "default"))
    )
    try:
        plan = channel_probe.load_worker_plan(root, worker_type) if use_worker_plan else None
    except channel_probe.ChannelConfigError as exc:
        raise DispatchError("invalid_input", str(exc)) from exc
    if probe is not None and plan is None:
        raise DispatchError("invalid_input", "E_CHANNEL_CONFIG: worker probe requires a channel plan")
    fields = None if plan is None else {"config_digest": plan.config_digest}
    existing = _check_existing(store, spec, fields=fields)
    if existing is not None:
        return existing
    clock = now or ledger_store.utc_now_ms
    run = runner or (_command_runner if spec.command else None)
    with store.locked():
        raced = _check_existing(store, spec, fields=fields)
        if raced is not None:
            return raced
        requested_at, visible, physical = _request_gates(root, spec, store, clock=clock, drawing_store=ledger_store.Ledger(root) if dry_run else None)
        if run is None:
            raise DispatchError("invalid_input", "spec 没有 command；离线测试请注入 runner")
        started_payload = {"dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256}
        ledger_core.validate_payload(STARTED, started_payload)
        if type(spec.timeout_s) is not int or spec.timeout_s <= 0:
            raise DispatchError("invalid_input", "timeout_s 必须是正整数")
        started_at = requested_at if plan is not None or store.monotonic_writes() else clock()
        _check_start_time(requested_at, started_at)
        need_active = not dry_run and (spec.artifact_kind == "code" or target_drawing is not None)
        if need_active and (target_drawing is None or target_drawing == spec.drawing_id) and activation.has_hidden_activation(visible, physical, spec.drawing_id, spec.drawing_revision):
            raise activation.ActivationError("E_DRAWING_NOT_ACTIVE", f"drawing {spec.drawing_id!r} revision {spec.drawing_revision!r} is not active")
        request(store, spec, store.legacy_stamp(requested_at), locked=True, actor=initiator, fields=fields)
        if need_active:
            if target_drawing is not None and target_drawing != spec.drawing_id:
                raise activation.ActivationError("E_DRAWING_NOT_ACTIVE", f"target drawing {target_drawing!r} does not match {spec.drawing_id!r}")
            activation.require_active(root, spec.drawing_id, spec.drawing_revision, events=visible)
        if plan is None:
            started = store.append(STARTED, initiator, {"kind": "dispatch", "id": spec.dispatch_id},
                                   started_payload, at=store.legacy_stamp(started_at), locked=True)
    if plan is not None:
        started_dispatch = _probe_request(
            store, spec, plan, probe if probe is not None else channel_probe.default_transport,
            initiator, requested_at, clock,
        )
        if started_dispatch is None:
            return OnceResult(spec.dispatch_id, "deferred", "deferred", 1, None, 0.0)
        spec, started = started_dispatch
    try:
        raw = run(spec, root)
    except (TimeoutError, subprocess.TimeoutExpired):
        raw = RawResult(None, timed_out=True)
    except Exception as exc:
        raw = RawResult(None, type(exc).__name__, failure="crash")
    outcome = classify_result(spec, raw)
    with store.locked():
        finished_at, _, _, _ = _write_gate(store, clock)
        budget = worker_runtime.round_budget(started, {"type": ENDED, "at": finished_at, "payload": ended_payload(spec, outcome, {})},
                                           worker_type=spec.worker_type, legacy_limit_s=spec.timeout_s)
        if budget.timed_out and outcome.outcome != "timeout":
            outcome = classify_result(spec, RawResult(None, timed_out=True))
        excerpt = {} if dry_run else write_excerpt(root, spec.dispatch_id, raw.output)
        end(store, spec, outcome, excerpt, store.legacy_stamp(finished_at), locked=True, actor=initiator)
    return OnceResult(spec.dispatch_id, "recorded", outcome.outcome,
                      0 if outcome.outcome == "returned" else 1, outcome.tier, budget.duration_s,
                      raw.output if dry_run else None)


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        self.exit(2, f"E_USAGE: {message}\n")


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] == "activate":
        end_of_options = arguments.index("--") if "--" in arguments else len(arguments)
        flags = {arg.partition("=")[0] for arg in arguments[1:end_of_options]}
        if flags.isdisjoint({"-h", "--help"}):
            missing = [flag for flag in ("--drawing-id", "--revision") if flag not in flags]
            if missing:
                print(f"E_FIELD_MISSING: {', '.join(missing)}", file=sys.stderr)
                return 2
    parser = _ArgumentParser(prog="codist.dispatch")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("activate")
    command.add_argument("--drawing-id", required=True)
    command.add_argument("--revision", type=int, required=True)
    command.add_argument("--at")
    command.add_argument("--root", type=Path, default=Path("."))
    try:
        args = parser.parse_args(arguments)
    except SystemExit as exc:
        return int(exc.code)
    try:
        activation.activate(args.root, args.drawing_id, args.revision, actor=_ACTOR, at=args.at)
    except (activation.ActivationError, ledger_core.LedgerError, ledger_store.ledger_time_view.EventTimeError) as exc:
        detail = f"{exc.path}: {exc.message}" if isinstance(exc, ledger_store.ledger_time_view.EventTimeError) else exc.detail
        print(f"{exc.code}: {detail}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

