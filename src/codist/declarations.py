"""图纸声明语言的闭集、schema 版本表与注册门禁（REQ-61 / AC-77…AC-80）。

三件事各只有一个权威：

- ``DECLARATION_KEYS``：``declarations`` 的键是 21 键闭集。未登记键报
  ``E_DECL_UNKNOWN``；新增一类声明必须同时交出 REQ/AC、可复跑收据与一次
  schema 版本升位，缺一件报 ``E_DECL_NOT_REGISTERED``。
- ``SCHEMA_VERSIONS``：``@1`` 只读兼容（不判闭集），``@2`` 起判闭集；未知值
  报 ``E_SCHEMA_UNSUPPORTED``。
- ``CHECK_MODULES``：注册口按这张表延迟导入后置检查器。门禁只对**首次注册**
  生效：已注册 = 有效账本链里有同 ``(drawing_id, revision)`` 且 hash 匹配的
  ``drawing.validated`` 事件；``REGISTRY`` 只是索引，冲突报
  ``E_REGISTRY_MISMATCH``（以账本为准）。首次注册必须 ``@2`` 且六项齐全，
  缺一项报 ``E_CHECK_MISSING``；``--require-checks`` 不看注册表，任何 full
  都要求六项齐全。

本模块是 domain 层纯函数：不读文件、不碰账本；调用方把事件、registry 条目与
缺件清单传进来。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from .canonical import content_hash
from .drawing_codes import drawing_finding

LATEST_SCHEMA = 2
SCHEMA_VERSIONS: dict[str, int] = {
    "codist/drawing@1": 1,
    "codist/drawing@2": 2,
}


@dataclass(frozen=True, slots=True)
class DeclarationKey:
    """一个已登记声明键的三件套：谁要求它、哪条收据证明、何时升位。"""

    req_refs: tuple[str, ...]
    ac_refs: tuple[str, ...]
    since_schema: int
    receipt: str


def _key(
    req: str, ac: str, since: int, receipt: str = "tests/test_declaration_model.py"
) -> DeclarationKey:
    return DeclarationKey((req,), (ac,), since, receipt)


# 21 键闭集，顺序即文档顺序。forced 不在表里：@2 图里出现即 E_DECL_UNKNOWN。
DECLARATION_KEYS: dict[str, DeclarationKey] = {
    "authority_of": _key("REQ-61", "AC-78", 1),
    "import_only": _key("REQ-61", "AC-78", 1),
    "writes": _key("REQ-61", "AC-78", 1),
    "created": _key("REQ-61", "AC-78", 1),
    "materialized": _key("REQ-61", "AC-78", 1),
    "generated": _key("REQ-61", "AC-78", 1),
    "modified": _key("REQ-61", "AC-78", 1),
    "owners": _key("REQ-61", "AC-78", 2),
    "decisions": _key("REQ-61", "AC-79", 2),
    "decision_refs": _key("REQ-61", "AC-79", 2),
    "checklist": _key("REQ-61", "AC-80", 2),
    "idempotency": _key("REQ-61", "AC-80", 1),
    "concurrency": _key("REQ-61", "AC-80", 1),
    "time": _key("REQ-61", "AC-77", 1),
    "config": _key("REQ-61", "AC-77", 1),
    "states": _key("REQ-61", "AC-77", 1),
    "new_types": _key("REQ-61", "AC-77", 1),
    "determinism": _key("REQ-61", "AC-80", 1),
    "retire": _key("REQ-61", "AC-77", 1),
    "contracts": _key("REQ-61", "AC-77", 1),
    "error_taxonomy": _key("REQ-25", "AC-35", 1),
}


@dataclass(frozen=True, slots=True)
class CheckModule:
    """注册链上的一个检查器：模块名 + 模块内函数名。"""

    module: str
    attr: str


# 六项：声明闭集、八问、裁决记录、关系层、里程碑门、属主派生。
CHECK_MODULES: tuple[CheckModule, ...] = (
    CheckModule("declarations", "check"),
    CheckModule("checklist", "check"),
    CheckModule("decision", "check"),
    CheckModule("drawing_relations", "check_relations"),
    CheckModule("prd_revision", "check_milestone"),
    CheckModule("ownership", "check_registration"),
)


def drawing_hash(block: dict[str, Any]) -> str:
    """``sha256(canonical(机器块去掉 confirmation))``；签名不进哈希。"""
    return content_hash({key: value for key, value in block.items() if key != "confirmation"})


def schema_version(value: Any) -> int | None:
    """取 schema 版本号；未知值返回 ``None``，由调用方报 E_SCHEMA_UNSUPPORTED。"""
    return SCHEMA_VERSIONS.get(value) if isinstance(value, str) else None


def check_schema(block: dict[str, Any], findings: list[dict[str, str]]) -> int | None:
    """校验 schema 值；不属于版本表时报 E_SCHEMA_UNSUPPORTED。"""
    value = block.get("schema")
    version = schema_version(value)
    if isinstance(value, str) and version is None:
        supported = " / ".join(sorted(SCHEMA_VERSIONS, key=SCHEMA_VERSIONS.get))  # type: ignore[arg-type]
        findings.append(
            drawing_finding(
                "E_SCHEMA_UNSUPPORTED",
                "/schema",
                f"schema 必须是已登记版本之一：{supported}",
            )
        )
    return version


def check(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    """``@2`` 起判声明闭集；``@1`` 只读兼容、不判闭集。"""
    if schema_version(block.get("schema")) != LATEST_SCHEMA:
        return
    tasks = block.get("tasks")
    if not isinstance(tasks, list):
        return
    for position, task in enumerate(tasks):
        if not isinstance(task, dict):
            continue
        declarations = task.get("declarations")
        if not isinstance(declarations, dict):
            continue
        for key in declarations:
            if key not in DECLARATION_KEYS:
                findings.append(
                    drawing_finding(
                        "E_DECL_UNKNOWN",
                        f"/tasks/{position}/declarations/{key}",
                        f"未登记的声明键：{key}；先按三件套登记，或删掉它",
                    )
                )


def load_checker(spec: CheckModule):
    """延迟导入一个检查器；模块不存在或不暴露该函数时返回 ``None``。"""
    import importlib

    try:
        module = importlib.import_module(f".{spec.module}", __package__)
    except ModuleNotFoundError as exc:
        if exc.name in {f"codist.{spec.module}", spec.module}:
            return None
        raise
    function = getattr(module, spec.attr, None)
    return function if callable(function) else None


def run_attached_checks(
    block: dict[str, Any], findings: list[dict[str, str]]
) -> list[str]:
    """按 ``CHECK_MODULES`` 调用已就位的检查器，返回缺失的模块名列表。"""
    missing: list[str] = []
    for spec in CHECK_MODULES:
        function = load_checker(spec)
        if function is None:
            missing.append(spec.module)
            continue
        function(block, findings)
    return missing


def validate_new_key(
    key: str,
    *,
    req_refs: Iterable[str] = (),
    ac_refs: Iterable[str] = (),
    receipt: str = "",
    since_schema: int | None = None,
) -> list[dict[str, str]]:
    """新增声明键的三件套判定；缺任何一件报 E_DECL_NOT_REGISTERED。

    “一次 schema 版本升位”按 ``since_schema`` 必须大于当前最新版判定——闭集
    已经登记过 ``@2``，新增键只能落在 ``@3`` 或更高。
    """
    findings: list[dict[str, str]] = []
    path = f"/declarations/{key}"
    if key in DECLARATION_KEYS:
        findings.append(
            drawing_finding("E_DECL_NOT_REGISTERED", path, f"声明键 {key} 已在闭集里，不需要新增")
        )
        return findings
    if not tuple(req_refs) and not tuple(ac_refs):
        findings.append(
            drawing_finding("E_DECL_NOT_REGISTERED", path, f"新增键 {key} 必须同时挂一条 REQ 或 AC")
        )
    if not receipt.strip():
        findings.append(
            drawing_finding("E_DECL_NOT_REGISTERED", path, f"新增键 {key} 必须给一条可复跑收据")
        )
    if since_schema is None or since_schema <= LATEST_SCHEMA:
        findings.append(
            drawing_finding(
                "E_DECL_NOT_REGISTERED",
                path,
                f"新增键 {key} 必须随一次 schema 版本升位（since_schema > {LATEST_SCHEMA}）",
            )
        )
    return findings


def _event_payload(events: Iterable[dict[str, Any]] | None, drawing_id: Any, revision: Any):
    if events is None:
        return None
    for event in events:
        if not isinstance(event, dict) or event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        if payload.get("drawing_id") == drawing_id and payload.get("revision") == revision:
            return payload
    return None


def _registry_entry(entries: Iterable[dict[str, Any]] | None, drawing_id: Any, revision: Any):
    if entries is None:
        return None
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        if entry.get("drawing_id") == drawing_id and entry.get("revision") == revision:
            return entry
    return None


def register_check(
    block: dict[str, Any],
    *,
    events: Iterable[dict[str, Any]] | None,
    entries: Iterable[dict[str, Any]] | None,
    missing: Iterable[str],
    require_checks: bool,
    findings: list[dict[str, str]],
) -> None:
    """注册门禁：账本是注册事实，registry 只是索引。"""
    drawing_id = block.get("drawing_id")
    revision = block.get("revision")
    current = drawing_hash(block)
    payload = _event_payload(events, drawing_id, revision)
    entry = _registry_entry(entries, drawing_id, revision)
    ledger_hash = payload.get("drawing_hash") if payload is not None else None

    if payload is not None and entry is not None and entry.get("drawing_hash") != ledger_hash:
        findings.append(
            drawing_finding(
                "E_REGISTRY_MISMATCH",
                "/revision",
                f"registry 记的 hash 与账本事件不符；以账本为准（{ledger_hash}）",
            )
        )
    elif payload is None and entry is not None:
        findings.append(
            drawing_finding(
                "E_REGISTRY_MISMATCH",
                "/revision",
                "registry 有这一版、账本却没有 drawing.validated 事件；以账本为准并拒绝",
            )
        )

    registered = payload is not None and ledger_hash == current
    absent = list(missing)
    if registered:
        if require_checks:
            for module in absent:
                findings.append(
                    drawing_finding(
                        "E_CHECK_MISSING",
                        "/schema",
                        f"--require-checks 要求六项检查齐全：缺 {module}",
                    )
                )
        return

    if schema_version(block.get("schema")) != LATEST_SCHEMA:
        findings.append(
            drawing_finding(
                "E_CHECK_MISSING",
                "/schema",
                f"首次注册必须是 codist/drawing@{LATEST_SCHEMA}；@1 只读兼容，不用于新注册",
            )
        )
    for module in absent:
        findings.append(
            drawing_finding(
                "E_CHECK_MISSING",
                "/schema",
                f"首次注册要求六项检查齐全：缺 {module}",
            )
        )
