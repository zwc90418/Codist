"""图纸声明语言的闭集、schema 版本表与注册门禁（REQ-61 / AC-77…AC-80）。

三件事各只有一个权威：

- ``DECLARATION_KEYS``：``declarations`` 的键是 21 键闭集。未登记键报
  ``E_DECL_UNKNOWN``；新增一类声明必须同时交出 REQ/AC、可复跑收据与一次
  schema 版本升位，缺一件报 ``E_DECL_NOT_REGISTERED``。
- ``SCHEMA_VERSIONS``：``@1`` 只读兼容（不判闭集），``@2`` 起判闭集；``@7`` 是
  最新可注册版本（六条 @7 静态规则），也是**首次注册的唯一版本**（REQ-126）；
  ``@6`` 及以下只读兼容。未知值报 ``E_SCHEMA_UNSUPPORTED``。
- ``register_check``：门禁只对**首次注册**生效：已注册 = 有效账本链里有同
  ``(drawing_id, revision)`` 且 hash 匹配的 ``drawing.validated`` 事件；
  ``REGISTRY`` 只是索引，冲突报 ``E_REGISTRY_MISMATCH``（以账本为准）。首次
  注册必须 ``@7`` 且六项齐全，缺一项报 ``E_CHECK_MISSING``；已注册的 ``@6``
  图只读、可审计、可收口，不追溯判红。``--require-checks`` 不看注册表，任何
  full 都要求六项齐全。六项的模块表与延迟导入在 CLI 层的 ``drawing.py``
  （``CHECK_MODULES``），domain 不依赖 io。

本模块是 domain 层纯函数：不读文件、不碰账本；调用方把事件、registry 条目与
缺件清单传进来。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from .canonical import canonical_bytes, content_hash
from .drawing_codes import drawing_finding

LATEST_SCHEMA = 7
#: 首次注册的下限：``@7`` 是唯一可首次注册的版本（REQ-126 / AC-151）。
#: ``@6`` 及以下只读兼容——已注册的旧版本仍可读、可审计、可收口，不追溯判红；
#: 未注册的 ``(drawing_id, revision)`` 用 ``@6`` 首次注册一律拒。
MIN_REGISTERABLE_SCHEMA = 7
SCHEMA_VERSIONS: dict[str, int] = {
    "codist/drawing@1": 1,
    "codist/drawing@2": 2,
    # @3 追加入图自证与交付物追溯（REQ-62/REQ-69）：声明层不变，判定层加严。
    # REQ-71 的产物字段（deliverables[].produces/consumes/not_consumed、
    # entrypoints[].consumes）属于交付物/入口契约，**不进** DECLARATION_KEYS；
    # @1/@2 出现这些字段按 E_FIELD_UNKNOWN 拒绝，只有 @3 接受它们。
    "codist/drawing@3": 3,
    # @4 只加「引用既有入口」（DRW-0005 rev5）：entrypoints[] 可以用 ref 指向别的
    # 已注册图纸里已登记的入口。声明层不变，判定层加严；@1–@3 出现 ref 仍按
    # E_FIELD_UNKNOWN 拒绝，不把 @4 的语义扩到旧版本（R12 / C-1）。
    "codist/drawing@4": 4,
    # @5 只加「有序多跳解析链」（REQ-90 / AC-109，PRD rev17）：创建形式的入口可以用
    # resolution_by 字符串数组按链路顺序声明多个外部属主；@1–@4 的字符串语义一字
    # 不改，首次注册必须 @5。
    "codist/drawing@5": 5,
    # @6 只加「ARCH 钉版本」（REQ-82 / AC-101）：新注册必须在
    # architecture.arch{arch_id,revision,hash} 里钉住一份**已注册**的 ARCH，
    # 且模块/层集合必须落在该 ARCH 内。@1–@5 缺 pin 仍按声明版本只读兼容；
    # @5 出现 arch 仍按 E_FIELD_UNKNOWN 拒（R12 / C-1），旧语义不扩。
    "codist/drawing@6": 6,
    # @7 加「施工步骤红绿意图 / 交付物生产索引 / 创建覆盖 / 技术选型子集 /
    # 接线可达 / 触发器闭集」六条静态规则（REQ-117…123）：步骤必须写
    # do / intent(red|green) / expect，交付物必须有 produces 或
    # infrastructure{owner,reason}。六条规则只对 @7 生效，@1–@6 只读兼容、
    # 不回扫（探针实测 15 张图 418 步里 0 步带这三键，回溯会让全部旧图失效）。
    "codist/drawing@7": 7,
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
#: M7B T4（B-08）：@7 可选声明键，不改动 21 键存量闭集与旧版语义。
V7_OPTIONAL_KEYS: dict[str, DeclarationKey] = {"retires": _key("REQ-155", "AC-181", 7, "tests/test_alignment_flow.py")}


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


def check(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    root: Any = ".",
    *,
    as_if_version: int | None = None,
) -> None:
    """``@2`` 起判声明闭集；``@1`` 只读兼容、不判闭集。

    ``root`` 是注册口传入的项目根（F6 的统一签名）；本检查是纯声明判定，用不到它。
    ``as_if_version`` 只改版本门（``audit`` 按 ``@4`` 体检老图用），不改块。
    """
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    if version is None or version < 2:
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
            if key not in DECLARATION_KEYS and not (version >= 7 and key in V7_OPTIONAL_KEYS):
                findings.append(
                    drawing_finding(
                        "E_DECL_UNKNOWN",
                        f"/tasks/{position}/declarations/{key}",
                        f"未登记的声明键：{key}；先按三件套登记，或删掉它",
                    )
                )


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
    if key in DECLARATION_KEYS or key in V7_OPTIONAL_KEYS:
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

    if (
        schema_version(block.get("schema")) is None
        or schema_version(block.get("schema")) < MIN_REGISTERABLE_SCHEMA
    ):
        findings.append(
            drawing_finding(
                "E_CHECK_MISSING",
                "/schema",
                f"首次注册必须是 codist/drawing@{LATEST_SCHEMA}；"
                f"@{MIN_REGISTERABLE_SCHEMA - 1} 及以下只读兼容，不用于新注册",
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


def effective_task_schema(
    task: Mapping[str, Any], parent_snapshot: Mapping[str, Any] | None, revision: int | None,
    *, top_version: int | None = LATEST_SCHEMA, findings: list[dict[str, str]] | None = None,
    task_path: str = "/tasks/0",
) -> int | None:
    """REQ-157：老图 amend 升顶层 @7 时，未改动历史任务可带显式 ``legacy_schema``（纯判定，不读盘）。"""
    if "legacy_schema" not in task:
        return top_version
    out = findings if findings is not None else []
    path = f"{task_path}/legacy_schema"
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 2:
        out.append(drawing_finding("E_FIELD_UNKNOWN", path, "rev1 新图禁用 legacy_schema；仅老图 amend（revision >= 2）的历史任务可用"))
        return top_version
    if top_version is not None and top_version < LATEST_SCHEMA:
        out.append(drawing_finding("E_FIELD_UNKNOWN", path, "legacy_schema 只允许在 codist/drawing@7 顶层图中使用"))
        return top_version
    raw = task.get("legacy_schema")
    if not isinstance(raw, str):
        out.append(drawing_finding("E_TYPE_MISMATCH", path, "legacy_schema 必须是字符串"))
        return top_version
    legacy_ver = schema_version(raw)
    if legacy_ver is None:
        out.append(drawing_finding("E_SCHEMA_UNSUPPORTED", path, f"legacy_schema={raw!r} 不是已登记的图纸 schema 版本"))
        return top_version
    ceiling = top_version if top_version is not None else LATEST_SCHEMA
    if legacy_ver >= ceiling:
        out.append(drawing_finding("E_FIELD_OUT_OF_RANGE", path, f"legacy_schema 必须低于顶层版本 @{ceiling}；实际 {raw}"))
        return top_version
    if not isinstance(parent_snapshot, Mapping) or not isinstance(parent_snapshot.get("tasks"), list):
        out.append(drawing_finding("E_LEGACY_TASK_MODIFIED", path, "缺少可核验的父快照，无法证明 legacy_schema 任务未被改动"))
        return top_version
    parent_schema = schema_version(parent_snapshot.get("schema"))
    if parent_schema is None:
        out.append(drawing_finding("E_LEGACY_TASK_MODIFIED", path, "父快照缺少可核验的已注册图纸 schema，无法证明 legacy_schema 未冒报"))
        return top_version
    if parent_schema != legacy_ver:
        out.append(drawing_finding("E_LEGACY_TASK_MODIFIED", path, f"legacy_schema={raw} 与父快照版本 @{parent_schema} 不一致"))
        return top_version
    task_id = task.get("task_id")
    parent_task = next((i for i in parent_snapshot["tasks"] if isinstance(i, Mapping) and i.get("task_id") == task_id), None)
    if parent_task is None:
        out.append(drawing_finding("E_LEGACY_TASK_MODIFIED", path, f"父快照中不存在任务 {task_id!r}；新增任务不得声明 legacy_schema"))
        return top_version
    stripped = {k: v for k, v in task.items() if k != "legacy_schema"}
    parent_stripped = {k: v for k, v in parent_task.items() if k != "legacy_schema"}
    if canonical_bytes(stripped) != canonical_bytes(parent_stripped):
        out.append(drawing_finding(
            "E_LEGACY_TASK_MODIFIED", path,
            f"任务 {task_id} 去掉 legacy_schema 后与父快照同名任务不一致；改动过的任务必须去掉 legacy_schema 并按 @{ceiling} 校验",
        ))
        return top_version
    return legacy_ver


def task_versions(
    block: Mapping[str, Any], parent_snapshot: Mapping[str, Any] | None,
    *, version: int | None = None, findings: list[dict[str, str]] | None = None,
) -> list[int | None]:
    top = version if version is not None else schema_version(block.get("schema"))
    rev = block.get("revision")
    tasks = block.get("tasks") if isinstance(block.get("tasks"), list) else []
    return [
        effective_task_schema(t, parent_snapshot, rev, top_version=top, findings=findings, task_path=f"/tasks/{i}")
        if isinstance(t, Mapping) else top
        for i, t in enumerate(tasks)
    ]


def _ac_index(prd_block: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if isinstance(prd_block, dict):
        for item in prd_block.get("acceptance") or ():
            if isinstance(item, dict) and isinstance(item.get("ac_id"), str):
                result.setdefault(item["ac_id"].upper(), item)
    return result


def _verify_kind(ac: dict[str, Any]) -> Any:
    return ac["verify"].get("kind") if isinstance(ac.get("verify"), dict) else None


def _case_ids(ac: dict[str, Any]) -> list[str]:
    if _verify_kind(ac) != "cases":
        return []
    cases = ac["verify"].get("cases") if isinstance(ac.get("verify"), dict) else ()
    return [c["id"] for c in (cases or ()) if isinstance(c, dict) and isinstance(c.get("id"), str)]


def _claimed_acs(task: dict[str, Any]) -> list[str]:
    values = task["traces"].get("ac_refs") if isinstance(task.get("traces"), dict) else None
    return [v for v in values if isinstance(v, str)] if isinstance(values, list) else []
