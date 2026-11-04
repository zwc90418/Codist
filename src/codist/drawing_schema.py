"""图纸机器块的常量、结构 / 类型 / 标识 / 确认检查。

结构错在这里一次报全；``drawing.validate_machine`` 看到非空 findings 就短路，
避免后续语义检查在残缺数据上产生噪音（``reqdiscuss/codist/DRAWING.draft.md`` §7.4）。
"""

from __future__ import annotations

import re
from typing import Any, Sequence

from .declarations import check_schema, drawing_hash
from .drawing_codes import drawing_finding

TOP_REQUIRED = (
    "schema", "drawing_id", "revision", "title", "milestone", "prd", "scope",
    "entry", "architecture", "tasks", "forbidden",
)
TOP_KEYS = frozenset(TOP_REQUIRED) | {"confirmation", "handover"}
ARCH_REQUIRED = ("layers", "modules", "forbidden_edges", "ceilings", "entrypoints", "wiring")
ARCH_KEYS = frozenset(ARCH_REQUIRED) | {"resident", "adr"}
TASK_REQUIRED = (
    "task_id", "title", "kind", "depends_on", "prerequisite",
    "steps", "done_when", "deliverables", "expected", "must_not",
    "traces", "touches", "declarations",
)
TASK_KEYS = frozenset(TASK_REQUIRED) | {"order_reason"}
TASK_KINDS = frozenset(
    {"build", "fix", "integration", "baseline", "repair", "fix-only"}
)
CONFIRMERS = frozenset({"operator", "supervisor"})
#: ``@3`` 才允许的交付物字段（REQ-71）；``@1/@2`` 出现即 E_FIELD_UNKNOWN。
ARTIFACT_DELIVERABLE_KEYS = frozenset({"produces", "consumes", "not_consumed"})
#: ``@4`` 才允许的入口字段：指向别的已注册图纸里已登记的入口（DRW-0005 rev5）。
ENTRY_REF_KEYS = frozenset({"drawing_id", "revision", "entrypoint"})
#: ``@5`` 起引用形式多一个**可选**的 ``reason``：引用更早/同里程碑的入口、或本图只消费
#: 一个没有本地承载符号的外部 CLI 时，必须在这里写清引用/消费理由（operator@2026-11-04T19:18
#: 授权）。``@4`` 出现 ``reason`` 仍按未定义字段拒，旧语义不扩。
ENTRY_REF_REASON = "reason"
ENTRY_REF_KEYS_5 = ENTRY_REF_KEYS | {ENTRY_REF_REASON}
REF_SCHEMA_MESSAGE = "ref 是 codist/drawing@4 的引用字段，@1–@3 不接受"

#: ``@6`` 才允许的 ARCH pin（REQ-82 / AC-101）：``architecture.arch{arch_id,revision,hash}``。
#: 形状在结构层判；三方 hash 与模块/层集合由 ``drawing_arch_pin`` 在语义层判。
ARCH_PIN_REQUIRED = ("arch_id", "revision", "hash")
ARCH_PIN_KEYS = frozenset(ARCH_PIN_REQUIRED)
ARCH_PIN_SCHEMA_MESSAGE = "arch 是 codist/drawing@6 的 ARCH pin 字段，@1–@5 不接受"

DRAWING_ID_PATTERN = r"DRW-\d{4}"
MILESTONE_PATTERN = r"M\d{1,2}"
TASK_ID_PATTERN = r"T\d{2}"
ENTRYPOINT_ID_PATTERN = r"EP-\d{2}"
WIRING_ID_PATTERN = r"W-\d{2}"
ADR_ID_PATTERN = r"ADR-\d{3}"
ARCH_ID_PATTERN = r"ARCH-\d{4}"
ARCH_HASH_PATTERN = r"[0-9a-f]{64}"
MAX_TITLE = 80


def is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_str(value: Any) -> bool:
    return isinstance(value, str)


def is_arch_hash(value: Any) -> bool:
    """64 位小写十六进制；ARCH pin / ``arch.registered`` 事件共用同一口径。"""
    return isinstance(value, str) and re.fullmatch(ARCH_HASH_PATTERN, value) is not None


def is_list(value: Any) -> bool:
    return isinstance(value, list)


def is_dict(value: Any) -> bool:
    return isinstance(value, dict)


def is_bool(value: Any) -> bool:
    return isinstance(value, bool)


def nonempty(value: Any) -> bool:
    return is_str(value) and bool(value.strip())


def items(value: Any) -> list[dict[str, Any]]:
    return [item for item in value if is_dict(item)] if is_list(value) else []


def strings(value: Any) -> list[str]:
    return [item for item in value if is_str(item)] if is_list(value) else []


def tasks_of(block: dict[str, Any]) -> list[dict[str, Any]]:
    return items(block.get("tasks"))


def arch_of(block: dict[str, Any]) -> dict[str, Any]:
    return block["architecture"] if is_dict(block.get("architecture")) else {}


def e2e_ok(value: Any) -> bool:
    return is_dict(value) and nonempty(value.get("cmd")) and is_int(value.get("expect_exit"))


def run_ok(value: Any) -> bool:
    return (
        is_dict(value)
        and nonempty(value.get("id"))
        and nonempty(value.get("cmd"))
        and is_int(value.get("expect_exit"))
    )


def add(findings: list[dict[str, str]], code: str, path: str, message: str) -> None:
    findings.append(drawing_finding(code, path, message))


def _required(
    obj: dict[str, Any], keys: Sequence[str], path: str, findings: list[dict[str, str]]
) -> None:
    for key in keys:
        if key not in obj:
            add(findings, "E_FIELD_MISSING", f"{path}/{key}", f"缺少字段 {key}")


def _unknown(
    obj: dict[str, Any],
    allowed: frozenset[str],
    path: str,
    findings: list[dict[str, str]],
    messages: dict[str, str] | None = None,
) -> None:
    for key in obj:
        if key not in allowed:
            message = (messages or {}).get(key, f"未定义字段 {key}")
            add(findings, "E_FIELD_UNKNOWN", f"{path}/{key}", message)


def _typed(
    obj: dict[str, Any],
    specs: Sequence[tuple[str, Any, str]],
    path: str,
    findings: list[dict[str, str]],
) -> None:
    for key, predicate, label in specs:
        if key in obj and not predicate(obj[key]):
            add(findings, "E_TYPE_MISMATCH", f"{path}/{key}", f"{key} 必须是{label}")


_TOP_TYPES = (
    ("schema", is_str, "字符串"), ("drawing_id", is_str, "字符串"), ("revision", is_int, "整数"),
    ("title", is_str, "字符串"), ("milestone", is_str, "字符串"), ("prd", is_dict, "对象"),
    ("scope", is_dict, "对象"), ("entry", is_str, "字符串"), ("architecture", is_dict, "对象"),
    ("tasks", is_list, "数组"), ("forbidden", is_list, "数组"), ("confirmation", is_dict, "对象"),
    ("handover", is_list, "数组"),
)
_ARCH_TYPES = (
    ("layers", is_list, "数组"), ("modules", is_list, "数组"),
    ("forbidden_edges", is_list, "数组"), ("ceilings", is_dict, "对象"),
    ("entrypoints", is_list, "数组"), ("wiring", is_list, "数组"),
    ("resident", is_dict, "对象"), ("adr", is_list, "数组"),
)
_TASK_TYPES = (
    ("task_id", is_str, "字符串"), ("title", is_str, "字符串"), ("kind", is_str, "字符串"),
    ("depends_on", is_list, "数组"), ("order_reason", is_str, "字符串"),
    ("prerequisite", is_list, "数组"), ("steps", is_list, "数组"),
    ("done_when", is_dict, "对象"), ("traces", is_dict, "对象"),
    ("touches", is_list, "数组"), ("declarations", is_dict, "对象"),
)


def check_structure(
    block: dict[str, Any],
    stage: str,
    findings: list[dict[str, str]],
    *,
    as_if_version: int | None = None,
) -> None:
    """全局与容器的结构 / 类型检查；深层字段由各语义检查按专用码报告。

    ``as_if_version`` 替换**整道版本门**（字段闭集与类型规则都按它判），``audit``
    用它按体检规则版本体检老图；不传时按块里声明的版本判（正式 check 的路径）。
    两种情况下 ``check_schema`` 对声明版本本身的判定都照做（未知版本仍报
    ``E_SCHEMA_UNSUPPORTED``）。
    """
    # confirmation 只在 full 阶段由 check_confirmation 判定（E_CONFIRMATION_MISSING），
    # 结构层只做“若存在则类型正确”，否则 list 阶段会被必填字段挡住。
    # scope 缺失由 E_SCOPE_EMPTY 报（§8.1），不走通用的 E_FIELD_MISSING。
    _required(block, tuple(key for key in TOP_REQUIRED if key != "scope"), "", findings)
    _unknown(block, TOP_KEYS, "", findings)
    _typed(block, _TOP_TYPES, "", findings)

    declared = None
    if is_str(block.get("schema")):
        declared = check_schema(block, findings)
    version = as_if_version if as_if_version is not None else declared
    title = block.get("title")
    if is_str(title) and not 1 <= len(title) <= MAX_TITLE:
        add(findings, "E_FIELD_OUT_OF_RANGE", "/title", f"title 长度必须在 1–{MAX_TITLE} 字之间")

    if is_dict(block.get("prd")):
        _check_prd(block["prd"], "/prd", findings)
    if "scope" not in block:
        add(findings, "E_SCOPE_EMPTY", "/scope", "缺少 scope{req_refs:[...],ac_refs:[...]}")
    elif is_dict(block["scope"]):
        _check_scope(block["scope"], "/scope", findings)
    if is_dict(block.get("architecture")):
        _check_architecture(block["architecture"], "/architecture", findings, version)
    if is_list(block.get("tasks")):
        for index, task in enumerate(block["tasks"]):
            _check_task(task, f"/tasks/{index}", findings, version)
    for index, item in enumerate(block["forbidden"] if is_list(block.get("forbidden")) else []):
        if not is_str(item):
            add(findings, "E_TYPE_MISMATCH", f"/forbidden/{index}", "forbidden 条目必须是字符串")
    if is_dict(block.get("confirmation")):
        # 签名对象只做形状；by / drawing_hash 的语义由 check_confirmation 判。
        confirmation = block["confirmation"]
        _required(confirmation, ("at",), "/confirmation", findings)
        _unknown(confirmation, frozenset({"by", "at", "drawing_hash", "capability_ref"}), "/confirmation", findings)
        _typed(
            confirmation,
            (("by", is_str, "字符串"), ("at", is_str, "字符串"),
             ("drawing_hash", is_str, "字符串"), ("capability_ref", is_str, "字符串")),
            "/confirmation",
            findings,
        )


def _check_prd(item: dict[str, Any], path: str, findings: list[dict[str, str]]) -> None:
    _required(item, ("id", "rev", "hash"), path, findings)
    _unknown(item, frozenset({"id", "rev", "hash"}), path, findings)
    _typed(item, (("id", is_str, "字符串"), ("rev", is_int, "整数"), ("hash", is_str, "字符串")), path, findings)


def _check_scope(item: dict[str, Any], path: str, findings: list[dict[str, str]]) -> None:
    _unknown(item, frozenset({"req_refs", "ac_refs"}), path, findings)
    for key, label in (("req_refs", "需求"), ("ac_refs", "验收")):
        value = item.get(key)
        sub = f"{path}/{key}"
        if value is None:
            add(findings, "E_SCOPE_EMPTY", sub, f"scope 缺 {key}；{label}引用必须显式声明")
        elif not is_list(value):
            add(findings, "E_TYPE_MISMATCH", sub, f"{key} 必须是数组")
        elif not value:
            add(findings, "E_SCOPE_EMPTY", sub, f"scope.{key} 为空；本图至少负责 1 条{label}")
        else:
            seen: set[str] = set()
            for index, ref in enumerate(value):
                if not is_str(ref):
                    add(findings, "E_TYPE_MISMATCH", f"{sub}/{index}", "引用必须是字符串")
                elif ref in seen:
                    add(findings, "E_SCOPE_EMPTY", f"{sub}/{index}", f"scope 内重复：{ref}")
                else:
                    seen.add(ref)


_SPECS: dict[str, tuple[Sequence[str], frozenset[str], Sequence[tuple[str, Any, str]], str]] = {
    "layers": (
        ("id", "may_depend_on", "must_not_depend_on"),
        frozenset({"id", "may_depend_on", "must_not_depend_on"}),
        (("id", is_str, "字符串"), ("may_depend_on", is_list, "数组"), ("must_not_depend_on", is_list, "数组")),
        "layer",
    ),
    "modules": (
        ("id", "layer", "responsibility", "change_reason"),
        frozenset({"id", "layer", "path_prefix", "responsibility", "change_reason"}),
        (("id", is_str, "字符串"), ("layer", is_str, "字符串"), ("path_prefix", is_str, "字符串"),
         ("responsibility", is_str, "字符串"), ("change_reason", is_str, "字符串")),
        "module",
    ),
    "forbidden_edges": (
        ("from", "to", "reason"),
        frozenset({"from", "to", "reason"}),
        (("from", is_str, "字符串"), ("to", is_str, "字符串"), ("reason", is_str, "字符串")),
        "forbidden_edge",
    ),
    "entrypoints": (
        ("id", "kind", "created_by", "invoke", "auth", "limits"),
        frozenset({"id", "kind", "created_by", "invoke", "auth", "limits", "e2e",
                   "resolution_by", "consumes", "ref"}),
        (("id", is_str, "字符串"), ("kind", is_str, "字符串"), ("created_by", is_str, "字符串"),
         ("invoke", is_str, "字符串"), ("auth", is_str, "字符串"), ("limits", is_dict, "对象"),
         ("e2e", is_dict, "对象"), ("resolution_by", is_str, "字符串"),
         ("consumes", is_list, "数组")),
        "entrypoint",
    ),
    "wiring": (
        ("id", "from", "to", "negative_case"),
        frozenset({"id", "from", "to", "negative_case", "e2e", "negative"}),
        (("id", is_str, "字符串"), ("from", is_str, "字符串"), ("to", is_str, "字符串"),
         ("negative_case", is_str, "字符串"), ("e2e", is_dict, "对象"), ("negative", is_dict, "对象")),
        "wiring",
    ),
    "adr": (
        ("id", "decision", "reversible"),
        frozenset({"id", "decision", "reversible"}),
        (("id", is_str, "字符串"), ("decision", is_str, "字符串"), ("reversible", is_bool, "布尔")),
        "adr",
    ),
}


def _check_entry_ref(
    item: dict[str, Any],
    path: str,
    findings: list[dict[str, str]],
    version: int | None = None,
) -> None:
    """引用形式的 ``ref`` 形状：三键必填、键闭集、类型正确。

    ``@4`` 的键闭集只有三个键；``@5`` 起多一个可选的 ``reason``（引用/消费理由，
    非空字符串；缺省不等于通过——语义层按是否有依赖边判它是否必填）。
    """
    ref = item.get("ref")
    sub = f"{path}/ref"
    if not is_dict(ref):
        add(findings, "E_TYPE_MISMATCH", sub, "ref 必须是对象 {drawing_id,revision,entrypoint}")
        return
    modern = version is not None and version >= 5
    _required(ref, tuple(sorted(ENTRY_REF_KEYS)), sub, findings)
    _unknown(ref, ENTRY_REF_KEYS_5 if modern else ENTRY_REF_KEYS, sub, findings)
    specs: tuple[tuple[str, Any, str], ...] = (
        ("drawing_id", is_str, "字符串"), ("revision", is_int, "整数"),
        ("entrypoint", is_str, "字符串"),
    )
    if modern:
        specs = specs + ((ENTRY_REF_REASON, is_str, "字符串"),)
    _typed(ref, specs, sub, findings)


def _check_items(
    value: Any,
    path: str,
    key: str,
    findings: list[dict[str, str]],
    version: int | None = None,
) -> None:
    required, allowed, specs, label = _SPECS[key]
    messages: dict[str, str] | None = None
    if key == "entrypoints":
        if version is None or version < 3:
            # ``consumes`` 是 @3 的产物闭包字段；@1/@2 出现它仍按未定义字段拒绝，
            # 不许把新 schema 的语义悄悄扩到旧版本（R12 / C-1）。
            allowed = allowed - {"consumes"}
        if version is None or version < 4:
            # ``ref`` 是 @4 才登记的引用形式；@1–@3 不接受，也不改它们的必填形状。
            allowed = allowed - {"ref"}
            messages = {"ref": REF_SCHEMA_MESSAGE}
    if not is_list(value):
        return
    for index, item in enumerate(value):
        sub = f"{path}/{index}"
        if not is_dict(item):
            add(findings, "E_TYPE_MISMATCH", sub, f"{label} 必须是对象")
            continue
        item_required, item_specs = required, specs
        ref_form = key == "entrypoints" and "ref" in item and (
            version is not None and version >= 4
        )
        if ref_form:
            _check_entry_ref(item, sub, findings, version)
            # 引用形式没有本图创建者与 invoke：它们由语义层按 E_ENTRY_REF_CONFLICT
            # 判，缺 resolution_by 也由同一码报，所以这里不设必填、也不设字符串类型。
            item_required = tuple(
                name for name in required if name not in ("created_by", "invoke")
            )
            item_specs = tuple(spec for spec in specs if spec[0] != "resolution_by")
        elif key == "entrypoints" and version is not None and version >= 5:
            # 创建形式的 ``@5`` 用有序数组；类型在下面按版本单独判，不套字符串规则。
            item_specs = tuple(spec for spec in specs if spec[0] != "resolution_by")
        _required(item, item_required, sub, findings)
        _unknown(item, allowed, sub, findings, messages)
        _typed(item, item_specs, sub, findings)
        if key == "entrypoints" and not ref_form and version is not None and version >= 5:
            # ``@5`` 的创建形式入口：多跳用有序字符串数组（解析顺序即数组顺序）；
            # 单跳保留 ``@4`` 的字符串写法（只读兼容，语义仍按链校验）。``@1–@4``
            # 不接受数组，语义不扩到旧版本（R12 / C-1）。
            if "resolution_by" in item:
                resolution = item["resolution_by"]
                array_ok = is_list(resolution) and all(
                    nonempty(entry) for entry in resolution
                )
                if not array_ok and not nonempty(resolution):
                    add(
                        findings,
                        "E_TYPE_MISMATCH",
                        f"{sub}/resolution_by",
                        "resolution_by 必须是非空字符串数组（@5 起有序，解析顺序即数组顺序）"
                        "或单跳的字符串形式",
                    )
        if key == "layers":
            for ref_key in ("may_depend_on", "must_not_depend_on"):
                refs = item.get(ref_key)
                if is_list(refs) and any(not is_str(ref) for ref in refs):
                    add(findings, "E_TYPE_MISMATCH", f"{sub}/{ref_key}", "数组元素必须是字符串")


def _check_architecture(
    item: dict[str, Any],
    path: str,
    findings: list[dict[str, str]],
    version: int | None = None,
) -> None:
    modern = version is not None and version >= 6
    required = ARCH_REQUIRED + (("arch",) if modern else ())
    allowed = ARCH_KEYS | ({"arch"} if modern else set())
    messages = None if modern else {"arch": ARCH_PIN_SCHEMA_MESSAGE}
    specs = _ARCH_TYPES + ((("arch", is_dict, "对象"),) if modern else ())
    _required(item, required, path, findings)
    _unknown(item, allowed, path, findings, messages)
    _typed(item, specs, path, findings)
    if modern and is_dict(item.get("arch")):
        _check_arch_pin_shape(item["arch"], f"{path}/arch", findings)
    for key in ("layers", "modules", "forbidden_edges", "entrypoints", "wiring", "adr"):
        _check_items(item.get(key), f"{path}/{key}", key, findings, version)


def _check_arch_pin_shape(
    item: dict[str, Any], path: str, findings: list[dict[str, str]]
) -> None:
    """``@6`` 的 ARCH pin 形状：id / 正整数 revision / 64 位小写十六进制 hash。

    三方一致（pin、``arch.registered`` 事件、``arch/<id>.md`` 重算值）与
    模块/层集合是语义门，由 ``drawing_arch_pin.check_arch_pin`` 判；这里只拒形状。
    """
    _required(item, ARCH_PIN_REQUIRED, path, findings)
    _unknown(item, ARCH_PIN_KEYS, path, findings)
    _typed(
        item,
        (("arch_id", is_str, "字符串"), ("revision", is_int, "整数"), ("hash", is_str, "字符串")),
        path,
        findings,
    )
    arch_id = item.get("arch_id")
    if is_str(arch_id) and not re.fullmatch(ARCH_ID_PATTERN, arch_id):
        add(findings, "E_ID_FORMAT", f"{path}/arch_id", "arch_id 必须是 ARCH-0001 形式")
    revision = item.get("revision")
    if is_int(revision) and revision < 1:
        add(findings, "E_FIELD_OUT_OF_RANGE", f"{path}/revision", "ARCH revision 必须是正整数")
    digest = item.get("hash")
    if is_str(digest) and not is_arch_hash(digest):
        add(
            findings,
            "E_FIELD_OUT_OF_RANGE",
            f"{path}/hash",
            "arch.hash 必须是 64 位小写十六进制",
        )


def _check_task(
    item: Any,
    path: str,
    findings: list[dict[str, str]],
    version: int | None = None,
) -> None:
    if not is_dict(item):
        add(findings, "E_TYPE_MISMATCH", path, "task 必须是对象")
        return
    _required(item, TASK_REQUIRED, path, findings)
    _unknown(item, TASK_KEYS, path, findings)
    _typed(item, _TASK_TYPES, path, findings)
    if is_str(item.get("kind")) and item["kind"] not in TASK_KINDS:
        add(
            findings,
            "E_TYPE_MISMATCH",
            f"{path}/kind",
            "kind 只能是 build / fix / integration / baseline / repair / fix-only",
        )
    if version is None or version < 3:
        # 版本门控：@3 的产物字段不许悄悄扩到 @1/@2；结构层直接拒绝。
        for position, deliverable in enumerate(items(item.get("deliverables"))):
            for key in sorted(ARTIFACT_DELIVERABLE_KEYS & set(deliverable)):
                add(
                    findings,
                    "E_FIELD_UNKNOWN",
                    f"{path}/deliverables/{position}/{key}",
                    f"{key} 是 codist/drawing@3 的产物字段，@1/@2 不接受",
                )
    title = item.get("title")
    if is_str(title) and not 1 <= len(title) <= MAX_TITLE:
        add(findings, "E_FIELD_OUT_OF_RANGE", f"{path}/title", f"title 长度必须在 1–{MAX_TITLE} 字之间")


def check_ids(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    """标识格式与同类重复；引用一致性由各语义检查负责。"""
    drawing_id = block.get("drawing_id")
    if is_str(drawing_id) and not re.fullmatch(DRAWING_ID_PATTERN, drawing_id):
        add(findings, "E_ID_FORMAT", "/drawing_id", "drawing_id 必须是 DRW-0001 形式")
    milestone = block.get("milestone")
    if is_str(milestone) and not re.fullmatch(MILESTONE_PATTERN, milestone):
        add(findings, "E_ID_FORMAT", "/milestone", "milestone 必须是 M1 / M12 形式")
    architecture = block["architecture"] if is_dict(block.get("architecture")) else {}
    groups = (
        ("task_id", TASK_ID_PATTERN, "T01", "/tasks", block.get("tasks")),
        ("id", ENTRYPOINT_ID_PATTERN, "EP-01", "/architecture/entrypoints", architecture.get("entrypoints")),
        ("id", WIRING_ID_PATTERN, "W-01", "/architecture/wiring", architecture.get("wiring")),
        ("id", ADR_ID_PATTERN, "ADR-001", "/architecture/adr", architecture.get("adr")),
    )
    for key, pattern, example, path, items in groups:
        if not is_list(items):
            continue
        seen: set[str] = set()
        for index, item in enumerate(items):
            if not is_dict(item) or not is_str(item.get(key)):
                continue
            value = item[key]
            sub = f"{path}/{index}/{key}"
            if not re.fullmatch(pattern, value):
                add(findings, "E_ID_FORMAT", sub, f"{key} 必须是 {example} 形式")
            if value in seen:
                add(findings, "E_ID_DUPLICATE", sub, f"{key} 重复：{value}")
            else:
                seen.add(value)

    entrypoints = architecture.get("entrypoints")
    if is_list(entrypoints):
        for index, item in enumerate(entrypoints):
            if not is_dict(item):
                continue
            ref = item.get("ref")
            if not is_dict(ref):
                continue
            drawing_id = ref.get("drawing_id")
            if is_str(drawing_id) and not re.fullmatch(DRAWING_ID_PATTERN, drawing_id):
                add(
                    findings,
                    "E_ID_FORMAT",
                    f"/architecture/entrypoints/{index}/ref/drawing_id",
                    "ref.drawing_id 必须是 DRW-0001 形式",
                )
            entrypoint = ref.get("entrypoint")
            if is_str(entrypoint) and not re.fullmatch(ENTRYPOINT_ID_PATTERN, entrypoint):
                add(
                    findings,
                    "E_ID_FORMAT",
                    f"/architecture/entrypoints/{index}/ref/entrypoint",
                    "ref.entrypoint 必须是 EP-01 形式",
                )


def check_revision(
    block: dict[str, Any],
    entries: Sequence[dict[str, Any]] | None,
    findings: list[dict[str, str]],
    *,
    ledger_confirms: bool = False,
) -> None:
    """版本唯一性：无条目必须 1；同版本看 hash；否则必须 max+1。

    ``ledger_confirms`` 为真表示账本已确认同 ``(drawing_id, revision, drawing_hash)``：
    ``REGISTRY`` 只是索引，索引缺失或过期不得反过来要求 rev1 / 报单调性错。
    registry 的旧 hash 只是索引过期，交给注册门禁报 ``E_REGISTRY_MISMATCH``，不再
    重复报 ``E_REVISION_REWRITTEN``。
    """
    revision = block.get("revision")
    if not is_int(revision):
        return
    if revision < 1:
        add(findings, "E_REVISION_NOT_MONOTONIC", "/revision", "revision 必须 ≥ 1")
        return
    if entries is None:
        return
    drawing_id = block.get("drawing_id")
    current = drawing_hash(block)
    mine = [entry for entry in entries if is_dict(entry) and entry.get("drawing_id") == drawing_id]
    versions = [entry["revision"] for entry in mine if is_int(entry.get("revision"))]
    stored = next((entry for entry in mine if entry.get("revision") == revision), None)
    if stored is not None:
        if stored.get("drawing_hash") != current and not ledger_confirms:
            add(findings, "E_REVISION_REWRITTEN", "/revision",
                f"{drawing_id} rev{revision} 已存在且 drawing_hash 不同；同版本不许改写")
        return
    if ledger_confirms:
        # 账本已确认这一版：registry 缺失只是索引滞后，不是版本错。
        return
    if not versions:
        if revision != 1:
            add(findings, "E_REVISION_NOT_MONOTONIC", "/revision", "首次校验必须是 revision 1")
        return
    latest = max(versions)
    if revision != latest + 1:
        add(findings, "E_REVISION_NOT_MONOTONIC", "/revision",
            f"revision 必须是 {latest + 1}（registry 最大版本 {latest}）")


def check_confirmation(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    """正式校验的签名检查：谁签、代签授权、签名是否覆盖当前内容。"""
    confirmation = block.get("confirmation")
    if not is_dict(confirmation):
        add(findings, "E_CONFIRMATION_MISSING", "/confirmation",
            "正式校验必须带 confirmation（operator 或 supervisor 代签）")
        return
    by = confirmation.get("by")
    if by not in CONFIRMERS:
        add(findings, "E_CONFIRMATION_BY_INVALID", "/confirmation/by",
            "图纸署名只能是 operator 或 supervisor")
    elif by == "supervisor":
        capability = confirmation.get("capability_ref")
        if not is_str(capability) or not capability.strip():
            add(findings, "E_CONFIRMATION_BY_INVALID", "/confirmation/capability_ref",
                "supervisor 代签必须带非空 capability_ref")
    claimed = confirmation.get("drawing_hash")
    actual = drawing_hash(block)
    if not is_str(claimed) or claimed != actual:
        add(findings, "E_CONFIRMATION_STALE", "/confirmation/drawing_hash",
            f"confirmation.drawing_hash 与重算值不符；当前值是 {actual}")
