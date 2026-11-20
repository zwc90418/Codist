"""dispatch = 一次 agent 启动（REQ-09 / AC-14）。

    requested.payload = {dispatch_id, kind, target, runner, timeout_s, prompt, fingerprint}
    ended.payload     = {dispatch_id, outcome, exit_code, error_class, excerpt, tier, blocked_code}
一次派工恰好一对事件；同一 dispatch_id 贯穿两条 payload 与 object.id，一次重派=新 id。
耗时只由 pair_duration() 从两条事件的 at 派生，任何事件都不写 duration；now 时钟可注入。
幂等键=dispatch_id：同请求→无副作用 duplicate；不同请求/半对→conflict 拒绝，不补写。
档 1–3 只记 tier，档 4 记 BLOCK_AUTH_REQUIRED（8 码闭集内）；task.blocked 仍由督导写。
截断摘录只放 path+sha256；写账本只经 Ledger.append，一对事件同锁追加。
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from . import flow_model, ledger_store
from .canonical import content_hash

SCHEMA = "codist/dispatch-spec@1"
REQUESTED = "dispatch.requested"
ENDED = "dispatch.ended"
KINDS = frozenset({"worker", "review"})
REQUESTED_OPTIONAL_FIELDS = frozenset({
    "worker_type", "artifact_kind", "stage", "worker_md", "config_digest",
})
#: dsh/claude/codex 来自 PRD §3.4；local 只用于离线夹具与测试通道。
CHANNELS = frozenset({"dsh", "claude", "codex", "local"})
ERROR_CLASSES = frozenset({"provider_overload", "auth", "crash"})
SPEC_FILE = "dispatch.json"
RUNS_DIR = "dispatch-runs"
EXCERPT_LINES = 100
MAX_EXCERPT_BYTES = 64 * 1024
_DISPATCH_ID = re.compile(r"D-[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
_ACTOR = {"role": "supervisor", "id": "codist.dispatch"}
_FAILURE_TIERS = {"timeout": 1, "crash": 2, "provider_overload": 3, "auth": 4}
_BLOCK_CODE = {"auth": "BLOCK_AUTH_REQUIRED"}

class DispatchError(RuntimeError):
    """带分类的派工拒绝；``kind`` = invalid_input / conflict / io。"""

    def __init__(self, kind: str, detail: str) -> None:
        self.kind, self.detail = kind, detail
        super().__init__(f"{kind}: {detail}")


@dataclass(frozen=True, slots=True)
class Runner:
    channel: str
    vendor: str
    model: str

    def as_payload(self) -> dict[str, str]:
        return {"channel": self.channel, "vendor": self.vendor, "model": self.model}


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

    def classify_map(self) -> dict[int, str]:
        return dict(self.classify)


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


def parse_spec(data: object, root: Path) -> DispatchSpec:
    """把 ``dispatch.json``/测试字典转成 :class:`DispatchSpec`；缺字段即拒。"""
    if not isinstance(data, dict):
        raise DispatchError("invalid_input", "dispatch spec 必须是 JSON 对象")
    _require_keys(data, ("dispatch_id", "kind", "target", "runner", "timeout_s", "prompt"),
                  ("schema", "dispatch_id", "kind", "target", "runner", "timeout_s",
                   "prompt", "command", "classify"), "dispatch spec")
    if "schema" in data and data["schema"] != SCHEMA: raise DispatchError("invalid_input", f"dispatch spec schema 必须是 {SCHEMA!r}")
    dispatch_id = data["dispatch_id"]
    if not isinstance(dispatch_id, str) or _DISPATCH_ID.fullmatch(dispatch_id) is None:
        raise DispatchError("invalid_input", f"dispatch_id 不合法：{dispatch_id!r}")
    if not isinstance(data["kind"], str) or data["kind"] not in KINDS:
        raise DispatchError("invalid_input", f"kind 必须是 {sorted(KINDS)} 之一")
    target = data["target"]
    if not isinstance(target, str) or not target.strip():
        raise DispatchError("invalid_input", "target 必须是非空字符串")
    runner = data["runner"]
    if not isinstance(runner, dict):
        raise DispatchError("invalid_input", "runner 必须是对象")
    _require_keys(runner, ("channel", "vendor", "model"),
                  ("channel", "vendor", "model"), "runner")
    if not isinstance(runner["channel"], str) or runner["channel"] not in CHANNELS:
        raise DispatchError("invalid_input", f"runner.channel 必须是 {sorted(CHANNELS)} 之一")
    for key in ("vendor", "model"):
        if not isinstance(runner[key], str) or not runner[key].strip(): raise DispatchError("invalid_input", f"runner.{key} 必须是非空字符串")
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
                        Runner(runner["channel"], runner["vendor"], runner["model"]),
                        timeout_s, relative, sha256_file(source),
                        tuple(command), tuple(sorted(pairs)))


def load_spec(root: str | Path, path: str | Path | None = None) -> DispatchSpec:
    root = Path(root)
    spec_path = Path(SPEC_FILE if path is None else path)
    if not spec_path.is_absolute():
        spec_path = root / spec_path
    try:
        data = json.loads(spec_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise DispatchError("io", f"读不到 dispatch spec：{exc}") from exc
    return parse_spec(data, root)


def requested_payload(spec: DispatchSpec, *, fields: Mapping[str, object] | None = None) -> dict[str, object]:
    optional = dict(fields) if fields is not None else {}
    unexpected = optional.keys() - REQUESTED_OPTIONAL_FIELDS
    if unexpected:
        raise DispatchError("invalid_input", f"fields 含不允许的键：{sorted(map(repr, unexpected))}")
    base = {"dispatch_id": spec.dispatch_id, "kind": spec.kind, "target": spec.target,
            "runner": spec.runner.as_payload(), "timeout_s": spec.timeout_s,
            "prompt": {"path": spec.prompt_path, "sha256": spec.prompt_sha256}}
    base.update(optional)
    fingerprint = content_hash({**base, "command": list(spec.command), "classify": dict(spec.classify)})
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
    try:
        done = subprocess.run(argv, cwd=root, capture_output=True, text=True,
                              encoding="utf-8", errors="replace",
                              timeout=spec.timeout_s, check=False)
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


def _parse_at(value: object, name: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise DispatchError("invalid_input", f"{name} 必须是 UTC ISO-8601 字符串")
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise DispatchError("invalid_input", f"{name} 不是合法 ISO-8601：{value!r}") from exc
    if parsed.tzinfo is None:
        raise DispatchError("invalid_input", f"{name} 必须带时区：{value!r}")
    return parsed


def pair_duration(requested: dict, ended: dict) -> float:
    """**唯一的耗时派生面**：``ended.at - requested.at``（秒）。

    同一 ``dispatch_id``、正确的类型、非倒序时间三者缺一即拒。
    """
    if requested.get("type") != REQUESTED or ended.get("type") != ENDED:
        raise DispatchError("invalid_input", "耗时只能由 dispatch.requested/dispatch.ended 派生")
    first, last = requested.get("payload") or {}, ended.get("payload") or {}
    if not isinstance(first, dict) or not isinstance(last, dict):
        raise DispatchError("invalid_input", "事件 payload 必须是对象")
    if first.get("dispatch_id") != last.get("dispatch_id"):
        raise DispatchError("conflict", "两条事件的 dispatch_id 不一致，不能配对")
    started = _parse_at(requested.get("at"), "requested.at")
    finished = _parse_at(ended.get("at"), "ended.at")
    if finished < started:
        raise DispatchError("invalid_input", "ended.at 早于 requested.at（时间倒序）")
    return (finished - started).total_seconds()


def _find_pair(ledger: "ledger_store.Ledger", dispatch_id: str) -> tuple[dict | None, dict | None]:
    requested: dict | None = None
    ended: dict | None = None
    # 幂等键必须建立在**验证过**的事件上：只验 seq 的读取面会被篡改骗过。
    for event in ledger.verified_events():
        payload = event.get("payload")
        if not isinstance(payload, dict) or payload.get("dispatch_id") != dispatch_id:
            continue
        if event.get("type") == REQUESTED:
            requested = event
        elif event.get("type") == ENDED:
            ended = event
    return requested, ended


def _duplicate_result(spec: DispatchSpec, requested: dict, ended: dict) -> OnceResult:
    if (requested.get("payload") or {}) != requested_payload(spec):
        raise DispatchError("conflict", f"dispatch_id {spec.dispatch_id} 已存在且请求不同，拒绝覆盖")
    payload = ended.get("payload") or {}
    outcome = str(payload.get("outcome", "returned"))
    return OnceResult(spec.dispatch_id, "duplicate", outcome,
                      0 if outcome == "returned" else 1, payload.get("tier"),
                      pair_duration(requested, ended))


def _check_existing(ledger: "ledger_store.Ledger", spec: DispatchSpec) -> OnceResult | None:
    requested, ended = _find_pair(ledger, spec.dispatch_id)
    if requested is None and ended is None:
        return None
    if requested is None or ended is None:
        raise DispatchError("conflict", f"dispatch_id {spec.dispatch_id} 只有半对事件，拒绝补写")
    return _duplicate_result(spec, requested, ended)


def request(
    ledger: "ledger_store.Ledger", spec: DispatchSpec, at: str,
    *, locked: bool = False, fields: Mapping[str, object] | None = None,
) -> dict:
    """``dispatch#request``：写 requested；成对写入由 ``once`` 在同一锁内调用。"""
    payload = requested_payload(spec, fields=fields)
    return ledger.append(REQUESTED, _ACTOR, {"kind": "dispatch", "id": spec.dispatch_id},
                         payload, at=at, locked=locked)
def end(ledger: "ledger_store.Ledger", spec: DispatchSpec, outcome: Outcome, excerpt: dict[str, str], at: str, *, locked: bool = False) -> dict:
    """``dispatch#end``：写 ended；与 request 共享同一 ``dispatch_id``。"""
    return ledger.append(ENDED, _ACTOR, {"kind": "dispatch", "id": spec.dispatch_id},
                         ended_payload(spec, outcome, excerpt), at=at, locked=locked)
def _dispatch_target(target: str) -> tuple[str | None, str]:
    """把派工 target 拆成 ``(drawing_id|None, task)``。

    支持 ``DRW-0009``、``DRW-0009/T01``、``T01`` 三种写法。前两种能定位到图，
    影响面的 minor 判定要靠这个图号；``Txx`` 定位不到图，由门按"无法证明不受影响"处理。
    """
    text = target.strip()
    match = re.fullmatch(r"(DRW-\d{4})(?:/(T\d{2}))?", text)
    if match is not None:
        return match.group(1), text
    return None, text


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


def _drawing_closed_reason(
    ledger: "ledger_store.Ledger", spec: DispatchSpec
) -> str | None:
    """REQ-73：已收口的图不得再派工（重开后恢复）。

    只看本图 ``drawing.closed`` / ``drawing.reopened`` 的先后；没有收口事件就不拦。
    事件读取失败按 ``DispatchError`` 向上抛，不把“读不到”当成“未收口”。
    """
    drawing_id, _task = _dispatch_target(spec.target)
    if not drawing_id:
        return None
    closed: dict[str, Any] | None = None
    reopened: dict[str, Any] | None = None
    for event in ledger.verified_events():
        if not isinstance(event, dict):
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict) or payload.get("drawing_id") != drawing_id:
            continue
        if event.get("type") == "drawing.closed":
            closed = event
        elif event.get("type") == "drawing.reopened":
            reopened = event
    if closed is None:
        return None
    if reopened is not None and isinstance(reopened.get("seq"), int) and isinstance(
        closed.get("seq"), int
    ) and reopened["seq"] >= closed["seq"]:
        return None
    return (
        f"E_SCOPE_FROZEN: {drawing_id} 已收口（seq {closed.get('seq')}）；"
        "收口后不得再派工，要改先走 drawing.reopened 授权重开"
    )


def once(
    root: str | Path,
    *,
    spec: DispatchSpec | None = None,
    spec_path: str | Path | None = None,
    runner: Callable[[DispatchSpec, Path], RawResult] | None = None,
    now: Callable[[], str] | None = None,
    ledger: "ledger_store.Ledger | None" = None,
) -> OnceResult:
    """跑一次派工并成对追加；顺序重复同一 id 无副作用。
    并发提交不是支持路径（督导单写者；锁内复检只保证不出现第二对事件）。"""
    root = Path(root)
    if not root.is_dir():
        raise DispatchError("invalid_input", f"root 不存在：{root}")
    if spec is not None and spec_path is not None:
        raise DispatchError("invalid_input", "spec 与 spec_path 只能二选一")
    spec = spec or load_spec(root, spec_path)
    clock = now or ledger_store.utc_now_ms
    store = ledger or ledger_store.Ledger(root)
    existing = _check_existing(store, spec)
    if existing is not None:
        return existing
    # REQ-73：已收口的图不得再派工；拦在 runner 与 requested 之前。
    closed_reason = _drawing_closed_reason(store, spec)
    if closed_reason is not None:
        raise DispatchError("conflict", closed_reason)
    started = clock()
    # 派工门在 runner 之前判：P0/P1 未清时既不跑命令，也不写 requested。
    # 用 requested.at 同一个时点判豁免到期（不多消耗一次时钟调用）。
    review_gate(root, now=started)
    run = runner or (_command_runner if spec.command else None)
    if run is None:
        raise DispatchError("invalid_input", "spec 没有 command；离线测试请注入 runner")
    # 阻塞点在"请求"这一步判，用的时钟就是 requested.at（不额外消耗一次时钟调用）。
    impact_gate(root, spec, now=started)
    raw = run(spec, root)
    outcome = classify_result(spec, raw)
    finished = clock()
    duration = pair_duration(
        {"type": REQUESTED, "at": started, "payload": {"dispatch_id": spec.dispatch_id}},
        {"type": ENDED, "at": finished, "payload": {"dispatch_id": spec.dispatch_id}})
    with store.locked():
        raced = _check_existing(store, spec)
        if raced is not None:
            return raced
        excerpt = write_excerpt(root, spec.dispatch_id, raw.output)
        request(store, spec, started, locked=True)
        end(store, spec, outcome, excerpt, finished, locked=True)
    return OnceResult(spec.dispatch_id, "recorded", outcome.outcome,
                      0 if outcome.outcome == "returned" else 1, outcome.tier, duration)

