"""ARCH 机器块：结构与标识校验（REQ-82/92/93/94/95/96）。

只做声明面：块在哪、必填键齐不齐、标识与子结构是否合法。语义（映射、证据、驱动）
由 ``arch_model`` / ``arch_evidence`` / ``arch_drivers`` 各自判，层声明由
``arch_layers`` 判，快照由 ``arch_snapshot`` 判。

schema 版本：

- ``@4`` 是当前可注册版本，追加状态、证据分类、边界反例、目标、差距与迁移。
- ``@3``（M4.2 / REQ-101）：在 ``@2`` 的 ``prd`` pin 之上新增
  ``technology``（11 个设计点）、``build_buy``（造/买）、``confirmation``（签字）
  与可选的 ``rollback_of``；``layers`` 升为对象数组（定义/依赖规则/反例/角色）。
  ``confirmation`` **不进** ``arch_hash``：改签字不改变已注册内容。
- ``@3`` / ``@2`` / ``@1`` 只读兼容：历史块经 :func:`validate_read` 读，
  不套新必填；不得用于新注册。
- 其余版本一律拒绝（不猜）。
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

from .arch_contract import _check_mode, check_v4, finding
from .canonical import content_hash

SCHEMA = "codist/arch@4"
SNAPSHOT_EVENT_SCHEMA = "codist/arch@3"
DECLARED_SCHEMAS = (SNAPSHOT_EVENT_SCHEMA, SCHEMA)
#: 只读兼容的历史 schema；只给 :func:`validate_read`，不允许新注册。
LEGACY_SCHEMAS = frozenset({"codist/arch@1", "codist/arch@2", SNAPSHOT_EVENT_SCHEMA})
BLOCK = re.compile(r"```codist-arch\s*\n(.*?)\n```", re.S)
BASE_REQUIRED = ("schema", "arch_id", "revision", "title", "components", "layers", "modules",
                 "drivers", "adrs")
REQUIRED = BASE_REQUIRED + ("prd", "technology", "build_buy", "confirmation",
                            "target_state", "gaps", "migrations")
ID = re.compile(r"ARCH-\d{4}")
PRD_ID = re.compile(r"PRD-\d{4}")
HASH = re.compile(r"[0-9a-f]{64}")
PRD_KEYS = ("id", "rev", "hash")

#: 11 个设计点（REQ-92，闭集；顺序即文档顺序）。
TECH_POINTS: tuple[tuple[str, str], ...] = (
    ("language_runtime", "语言/运行时"),
    ("framework_libraries", "框架与库"),
    ("oss_reuse", "开源复用"),
    ("frontend_api_boundary", "前后端与 API 边界"),
    ("data_storage", "数据存储"),
    ("deployment_topology", "部署拓扑"),
    ("extension_points", "可扩展/插件点"),
    ("concurrency_model", "并发模型"),
    ("security_boundary", "安全边界"),
    ("observability", "可观测性"),
    ("configuration", "配置方式"),
)
TECH_POINT_IDS = tuple(point for point, _label in TECH_POINTS)
TECH_LABELS = dict(TECH_POINTS)
#: ``point`` → 中文标签的查表（与 :data:`TECH_POINTS` 同源，供闭集判定）。
TECH_POINTS_MAP = dict(TECH_POINTS)

#: 造/买一行的必填键（REQ-93）。
BUILD_BUY_KEYS = ("need", "options", "chosen", "license", "maintenance", "exit_cost",
                  "rejected_reason")

#: 签字人闭集（REQ-95）。
CONFIRM_BY = frozenset({"operator", "supervisor"})
CONFIRMATION_KEYS = frozenset({"by", "at", "capability_ref", "reason"})
#: 层的角色闭集：至少要有一个领域层与一个交付层（REQ-94）。
LAYER_ROLES = frozenset({"domain", "service", "io", "delivery", "other"})
LAYER_REQUIRED_ROLES = ("domain", "delivery")
LAYER_KEYS = frozenset({"id", "role", "definition", "depends_on", "rejects"})


def parse(text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    matches = BLOCK.findall(text)
    if not matches:
        return None, [finding("E_ARCH_BLOCK_MISSING", "/", "没有 codist-arch 机器块")]
    if len(matches) > 1:
        return None, [finding("E_ARCH_BLOCK_DUPLICATE", "/", "机器块只能有一个")]
    try:
        block = json.loads(matches[0])
    except json.JSONDecodeError as exc:
        return None, [finding("E_ARCH_BLOCK_JSON", "/", f"机器块不是合法 JSON：{exc.msg}")]
    if not isinstance(block, dict):
        return None, [finding("E_ARCH_BLOCK_JSON", "/", "机器块必须是对象")]
    return block, []


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def progression_mode_findings(block: dict[str, Any]) -> list[dict[str, str]]:
    if block.get("schema") != SCHEMA:
        return []
    return [dict(item, path="/arch") for item in _check_mode(block)]


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_iso_at(value: Any) -> bool:
    """带时区的 ISO-8601 时间串（时钟只作为输入，不读系统时钟）。"""
    if not isinstance(value, str) or not value.strip():
        return False
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return False
    return parsed.tzinfo is not None


def check_prd_shape(block: dict[str, Any]) -> list[dict[str, str]]:
    """``prd`` 形状：恰好 ``{id,rev,hash}``。"""
    findings: list[dict[str, str]] = []
    prd = block.get("prd")
    if not isinstance(prd, dict):
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd", "prd 必须是 {id,rev,hash} 对象"))
        return findings
    extra = sorted(set(prd) - set(PRD_KEYS))
    if extra:
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd", f"prd 只允许 id/rev/hash，多了 {extra}"))
    for key in PRD_KEYS:
        if key not in prd:
            findings.append(finding("E_ARCH_PRD_SHAPE", f"/prd/{key}", f"prd 缺少 {key}"))
    prd_id = prd.get("id")
    if "id" in prd and (not isinstance(prd_id, str) or not PRD_ID.fullmatch(prd_id)):
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd/id", "prd.id 必须是 PRD-0001 形式"))
    rev = prd.get("rev")
    if "rev" in prd and (not _is_int(rev) or rev < 1):
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd/rev", "prd.rev 必须是正整数"))
    digest = prd.get("hash")
    if "hash" in prd and (not isinstance(digest, str) or not HASH.fullmatch(digest)):
        findings.append(finding("E_ARCH_PRD_SHAPE", "/prd/hash", "prd.hash 必须是 64 位小写十六进制"))
    return findings


def check_technology(block: dict[str, Any]) -> list[dict[str, str]]:
    """11 个设计点：缺项 ``E_ARCH_TECH_MISSING``，形状/理由 ``E_ARCH_TECH_SHAPE``。"""
    findings: list[dict[str, str]] = []
    technology = block.get("technology")
    if not isinstance(technology, list):
        findings.append(finding("E_ARCH_TECH_MISSING", "/technology",
                                "technology 必须是数组，逐项写 11 个设计点"))
        return findings
    seen: dict[str, int] = {}
    for index, item in enumerate(technology):
        path = f"/technology/{index}"
        if not isinstance(item, dict):
            findings.append(finding("E_ARCH_TECH_SHAPE", path, "设计点必须是对象"))
            continue
        point = item.get("point")
        if not isinstance(point, str) or point not in TECH_POINTS_MAP:
            findings.append(finding(
                "E_ARCH_TECH_SHAPE", f"{path}/point",
                f"point 必须是闭集之一：{list(TECH_POINT_IDS)}；实际 {point!r}",
            ))
        else:
            if point in seen:
                findings.append(finding("E_ARCH_TECH_SHAPE", f"{path}/point",
                                        f"设计点 {point} 重复（第 {seen[point]} 项已写）"))
            seen[point] = index
        if not _nonempty(item.get("reason")):
            findings.append(finding("E_ARCH_TECH_SHAPE", f"{path}/reason",
                                    "每个设计点都要写 reason（为什么这么定）"))
        na = item.get("na")
        if na is True:
            if "decision" in item:
                findings.append(finding("E_ARCH_TECH_SHAPE", f"{path}/decision",
                                        "na:true 时不要写 decision（二选一）"))
            continue
        if na is not None and na is not False:
            findings.append(finding("E_ARCH_TECH_SHAPE", f"{path}/na", "na 只能是 true 或省略"))
            continue
        if na is False:
            findings.append(finding("E_ARCH_TECH_SHAPE", f"{path}/na",
                                    "na:false 既不是决定也不是 na：删掉 na 并写 decision"))
            continue
        if not _nonempty(item.get("decision")):
            findings.append(finding("E_ARCH_TECH_SHAPE", f"{path}/decision",
                                    '要么写非空 decision，要么写 na:true + reason'))
    for point in TECH_POINT_IDS:
        if point not in seen:
            findings.append(finding(
                "E_ARCH_TECH_MISSING", "/technology",
                f"缺设计点 {point}（{TECH_LABELS[point]}）：缺项即拒绝注册",
            ))
    return findings


def check_build_buy(block: dict[str, Any]) -> list[dict[str, str]]:
    """造/买：至少一行，每行七个必填键（REQ-93）。"""
    findings: list[dict[str, str]] = []
    rows = block.get("build_buy")
    if not isinstance(rows, list) or not rows:
        findings.append(finding("E_ARCH_BUILD_BUY_MISSING", "/build_buy",
                                "build_buy 必须是非空数组：每个自造/复用决策一行"))
        return findings
    for index, row in enumerate(rows):
        path = f"/build_buy/{index}"
        if not isinstance(row, dict):
            findings.append(finding("E_ARCH_BUILD_BUY_SHAPE", path, "造/买记录必须是对象"))
            continue
        missing = [key for key in BUILD_BUY_KEYS if key not in row]
        extra = sorted(set(row) - set(BUILD_BUY_KEYS))
        if missing or extra:
            findings.append(finding(
                "E_ARCH_BUILD_BUY_SHAPE", path,
                f"造/买一行恰好七个键：缺 {missing}，多 {extra}",
            ))
        options = row.get("options")
        if "options" in row and (not isinstance(options, list) or not options):
            findings.append(finding("E_ARCH_BUILD_BUY_SHAPE", f"{path}/options",
                                    "options 必须是至少一项的数组（被否方案不得删除）"))
        elif isinstance(options, list) and any(not _nonempty(item) for item in options):
            findings.append(finding("E_ARCH_BUILD_BUY_SHAPE", f"{path}/options",
                                    "options 每一项都必须是非空字符串"))
        for key in BUILD_BUY_KEYS:
            if key == "options" or key not in row:
                continue
            value = row.get(key)
            # ``chosen`` 也在 options 里，允许对象 {"id","why"} 之外的字符串形态。
            if key == "chosen" and isinstance(value, dict):
                if not _nonempty(value.get("id")):
                    findings.append(finding("E_ARCH_BUILD_BUY_SHAPE", f"{path}/chosen",
                                            "chosen 对象必须带非空 id"))
                continue
            if not _nonempty(value):
                findings.append(finding("E_ARCH_BUILD_BUY_SHAPE", f"{path}/{key}",
                                        f"{key} 必须是非空字符串"))
    return findings


def check_confirmation(block: dict[str, Any]) -> list[dict[str, str]]:
    """签字：operator 直签，或 supervisor 代签 + capability_ref + 理由（REQ-95）。"""
    findings: list[dict[str, str]] = []
    confirmation = block.get("confirmation")
    if not isinstance(confirmation, dict):
        findings.append(finding("E_ARCH_CONFIRMATION_MISSING", "/confirmation",
                                "必须有 confirmation{by,at}；未签字不得注册"))
        return findings
    extra = sorted(set(confirmation) - CONFIRMATION_KEYS)
    if extra:
        findings.append(finding("E_ARCH_CONFIRMATION_MISSING", "/confirmation",
                                f"confirmation 只允许 {sorted(CONFIRMATION_KEYS)}，多了 {extra}"))
    by = confirmation.get("by")
    if not isinstance(by, str) or by not in CONFIRM_BY:
        findings.append(finding(
            "E_ARCH_CONFIRMATION_BY_INVALID", "/confirmation/by",
            f'by 必须是 "operator" 或 "supervisor"；实际 {by!r}',
        ))
    at = confirmation.get("at")
    if "at" not in confirmation or not is_iso_at(at):
        findings.append(finding("E_ARCH_CONFIRMATION_MISSING", "/confirmation/at",
                                "at 必须是带时区的 ISO-8601 时间串"))
    if by == "supervisor":
        if not _nonempty(confirmation.get("capability_ref")):
            findings.append(finding(
                "E_ARCH_CONFIRMATION_SOURCE", "/confirmation/capability_ref",
                "supervisor 代签必须写 capability_ref（谁授权、什么时候、授权什么）",
            ))
        if not _nonempty(confirmation.get("reason")):
            findings.append(finding("E_ARCH_CONFIRMATION_SOURCE", "/confirmation/reason",
                                    "supervisor 代签必须写非空 reason"))
    return findings


def check_rollback(block: dict[str, Any]) -> list[dict[str, str]]:
    """``rollback_of``：可选正整数，指向被回滚的（更早的）revision。"""
    if "rollback_of" not in block:
        return []
    value = block.get("rollback_of")
    revision = block.get("revision")
    if not _is_int(value) or value < 1:
        return [finding("E_ARCH_ROLLBACK_SHAPE", "/rollback_of",
                        "rollback_of 必须是正整数（被回滚的 revision）")]
    if _is_int(revision) and value >= revision:
        return [finding("E_ARCH_ROLLBACK_SHAPE", "/rollback_of",
                        f"rollback_of={value} 必须小于本次 revision={revision}")]
    return []


def confirmation_of(block: dict[str, Any]) -> dict[str, Any] | None:
    """事件 payload 里的签字摘要（不进内容 hash）。"""
    confirmation = block.get("confirmation")
    if not isinstance(confirmation, dict):
        return None
    summary: dict[str, Any] = {"by": confirmation.get("by"), "at": confirmation.get("at")}
    for key in ("capability_ref", "reason"):
        if _nonempty(confirmation.get(key)):
            summary[key] = confirmation[key]
    return summary


def content_digest(block: dict[str, Any]) -> str:
    """ARCH 内容 hash：``sha256(canonical(块去掉 confirmation))``（与图纸同一口径）。"""
    return content_hash({key: value for key, value in block.items() if key != "confirmation"})


#: 组件需求覆盖（REQ-118）：组件必须带 ``req_refs``；未被任何组件承载的 REQ 只告警。
COMPONENT_REQ_CODE = "E_ARCH_REF_UNKNOWN"
COMPONENT_REQ_MISSING_CODE = "E_ARCH_FIELD_MISSING"
COMPONENT_REQ_WARNING = "W_ARCH_REQ_UNCOVERED"


def warning(code: str, path: str, message: str) -> dict[str, str]:
    """ARCH 侧的 warning finding：只提醒，不单独改变拒绝/放行口径。"""
    return {"code": code, "severity": "warn", "path": path, "message": message}


def check_component_reqs(
    block: dict[str, Any],
    prd_block: dict[str, Any] | None = None,
    *,
    registered: bool = False,
    prd_problem: dict[str, str] | None = None,
) -> list[dict[str, str]]:
    """REQ-118：组件 ``req_refs`` 必填、未知 REQ 拒、未承载 REQ 告警。

    **生效点**：只判**未注册**的新 ARCH 版本（``registered=False``）；已注册版本
    （``ARCH-0001`` rev15）不回扫，``arch check`` 必须仍是 0 block。

    ``prd_block`` 必须是**钉住版本**的 PRD 机器块（调用方按 ``ARCH.prd.rev/hash``
    从注册快照核验）。``prd_block is None`` 时不再静默通过：``prd_problem`` 给出
    具体原因（正文不可读 / 哈希不符），否则报 ``E_ARCH_REQ_UNREADABLE``；同时
    “缺 req_refs”仍照判，只有“未知 REQ / 未承载 REQ”因事实不足不猜。
    """
    if registered:
        return []
    if block.get("schema") != SCHEMA:
        return []
    components = block.get("components")
    if not isinstance(components, list):
        return [finding(COMPONENT_REQ_MISSING_CODE, "/components", "components 必须是数组")]
    known: set[str] | None = None
    if isinstance(prd_block, dict):
        requirements = prd_block.get("requirements")
        if isinstance(requirements, list):
            known = {
                item.get("req_id")
                for item in requirements
                if isinstance(item, dict) and _nonempty(item.get("req_id"))
            }
    findings: list[dict[str, str]] = []
    if prd_block is None:
        if prd_problem is not None:
            findings.append(dict(prd_problem))
        else:
            pinned = block.get("prd") if isinstance(block.get("prd"), dict) else {}
            prd_id = pinned.get("id") if _nonempty(pinned.get("id")) else "PRD-????"
            revision = pinned.get("rev")
            findings.append(finding(
                "E_ARCH_REQ_UNREADABLE",
                "/prd",
                f"读不到钉住的 PRD {prd_id} rev{revision}；未注册 ARCH 不能跳过组件需求覆盖",
            ))
    covered: set[str] = set()
    for index, component in enumerate(components):
        if not isinstance(component, dict):
            continue
        refs = component.get("req_refs")
        if not isinstance(refs, list) or not refs:
            findings.append(finding(
                COMPONENT_REQ_MISSING_CODE,
                f"/components/{index}/req_refs",
                "每个组件必须带非空 req_refs（该组件承载的 REQ 编号）",
            ))
            continue
        for offset, ref in enumerate(refs):
            if not _nonempty(ref):
                findings.append(finding(
                    COMPONENT_REQ_CODE,
                    f"/components/{index}/req_refs/{offset}",
                    "req_refs 的每一项必须是非空 REQ-xx 字符串",
                ))
                continue
            covered.add(ref)
            if known is not None and ref not in known:
                findings.append(finding(
                    COMPONENT_REQ_CODE,
                    f"/components/{index}/req_refs/{offset}",
                    f"{ref} 不在 PRD 的 requirements 里",
                ))
    if known is not None:
        for ref in sorted(known - covered):
            findings.append(warning(
                COMPONENT_REQ_WARNING,
                "/components",
                f"REQ {ref} 没有被任何组件承载；先在某个组件的 req_refs 里认领它",
            ))
    return findings


def validate(
    block: dict[str, Any],
    *,
    allow_legacy: bool = False,
    prd_block: dict[str, Any] | None = None,
    registered: bool | None = None,
    prd_problem: dict[str, str] | None = None,
    require_confirmation: bool = True,
) -> list[dict[str, str]]:
    """当前 schema 的注册/检查校验；``allow_legacy`` 只给只读入口用。

    ``registered`` 是组件 ``req_refs`` 的生效点开关：``None``（默认）不判、
    ``False`` 判未注册的新版本、``True`` 跳过已注册版本。草稿可以不带签字，
    注册仍必须签；提交了签字就校验。
    """
    findings: list[dict[str, str]] = []
    schema = block.get("schema")
    for key in BASE_REQUIRED:
        if key not in block:
            findings.append(finding("E_ARCH_FIELD_MISSING", f"/{key}", f"缺少字段 {key}"))
    if schema == SCHEMA:
        for key in ("prd", "technology", "build_buy", "confirmation"):
            if key == "confirmation" and not require_confirmation:
                continue
            if key not in block:
                findings.append(finding("E_ARCH_FIELD_MISSING", f"/{key}", f"缺少字段 {key}"))
        if "prd" in block:
            findings.extend(check_prd_shape(block))
        findings.extend(check_technology(block))
        findings.extend(check_build_buy(block))
        if require_confirmation or "confirmation" in block:
            findings.extend(check_confirmation(block))
        findings.extend(check_rollback(block))
        findings.extend(check_v4(block))
        if registered is False:
            findings.extend(check_component_reqs(
                block, prd_block, registered=False, prd_problem=prd_problem
            ))
    elif isinstance(schema, str) and schema in LEGACY_SCHEMAS:
        if not allow_legacy:
            findings.append(finding(
                "E_ARCH_SCHEMA", "/schema",
                f"新注册必须 {SCHEMA}；{schema} 只能经 validate_read 只读",
            ))
    else:
        findings.append(finding("E_ARCH_SCHEMA", "/schema",
                                f"schema 必须是 {SCHEMA}（{sorted(LEGACY_SCHEMAS)} 只读兼容）"))
    arch_id = block.get("arch_id")
    if not isinstance(arch_id, str) or not ID.fullmatch(arch_id):
        findings.append(finding("E_ARCH_ID", "/arch_id", "arch_id 必须是 ARCH-0001 形式"))
    revision = block.get("revision")
    if not isinstance(revision, int) or isinstance(revision, bool) or revision < 1:
        findings.append(finding("E_ARCH_REVISION", "/revision", "revision 必须是正整数"))
    for key in ("components", "layers", "modules", "drivers", "adrs"):
        if key in block and not isinstance(block[key], list):
            findings.append(finding("E_ARCH_TYPE", f"/{key}", f"{key} 必须是数组"))
    return findings


def validate_read(block: dict[str, Any]) -> list[dict[str, str]]:
    """只读入口：接受 ``@1``/``@2``/``@3``，不把历史 schema 当错；不校验收紧项。"""
    return validate(block, allow_legacy=True)


def check_prd(block: dict[str, Any], entries: list[dict[str, Any]]) -> list[dict[str, str]]:
    """按 registry 条目核对 ``prd`` pin：存在、hash 相等、且是已登记的最新 rev。"""
    if block.get("schema") not in DECLARED_SCHEMAS:
        return []
    prd = block.get("prd")
    if not isinstance(prd, dict) or check_prd_shape(block):
        return []
    prd_id = prd["id"]
    revision = prd["rev"]
    mine = [entry for entry in entries if isinstance(entry, dict)
            and entry.get("prd_id") == prd_id and _is_int(entry.get("revision"))]
    matched = [entry for entry in mine if entry.get("revision") == revision]
    if not matched:
        return [finding("E_ARCH_PRD_UNKNOWN", "/prd/id",
                        f"prd/REGISTRY.json 没有 {prd_id} rev{revision} 的登记")]
    findings: list[dict[str, str]] = []
    if matched[0].get("prd_hash") != prd["hash"]:
        findings.append(finding(
            "E_ARCH_PRD_HASH", "/prd/hash",
            f"{prd_id} rev{revision} 登记的 prd_hash 是 {matched[0].get('prd_hash')}，与 pin 不符",
        ))
    latest = max(entry["revision"] for entry in mine)
    if revision < latest:
        findings.append(finding(
            "E_ARCH_PRD_NOT_LATEST", "/prd/rev",
            f"{prd_id} 已登记到 rev{latest}；pin 必须钉最新（当前 pin rev{revision}）",
        ))
    return findings
