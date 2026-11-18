"""影响面 `codist/impact@1`、四个阻塞点的 hold 判定与四条解除通道（REQ-97 / REQ-98）。

三件事在同一个模块里，因为它们共用同一份判据（"当前 (prd_rev, arch_rev) 这一对的影响面"）：

1. **记录**（:func:`validate_record` / :func:`latest_record`）：绑定一对 ``(prd_rev, arch_rev)``，
   同一对**取 ``revision`` 最大的一条生效、不叠加**；重复 ``revision`` 直接拒；
   **缺记录按 major**（fail-closed）；等级闭集 ``none|minor|major``。
2. **确定性 diff 与候选集**（:func:`diff_blocks` / :func:`candidate_set`）：模块增删、换层、
   组件变化、驱动/选型变化，以及"被删/换层模块被哪些已注册图引用"；人只能**加宽**
   ``affected``，不能删；``evidence.diff_sha256`` 必须等于重算值（篡改即拒）。
3. **门**（:func:`check_hold`）：四个阻塞点共用；``none`` 不挡、``minor`` 只挡受影响集合、
   ``major`` 全挡（已完工图纸豁免，重开后恢复），再加通道④的独立任务授权。

生效点（adoption point）：账本里**第一条** ``arch.registered`` 且 payload 带
``schema == "codist/arch@3"`` 的事件。它之前的一切都是 legacy（``@1``/``@2`` 时代、
12 张存量图、plan rev1–9），本模块整段不判 —— 规则不追溯判红。

记录目录：``arch/impacts/``；文件名只是定位提示，**排序一律按记录体里的 ``pair`` 与
``revision``**，不看文件系统顺序。独立任务授权在 ``arch/grants/``；已完工图纸的复验债务在
``arch/impacts/REVERIFY-DEBT.json``。
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import arch_snapshot
from .arch_schema import content_digest, parse as parse_arch
from .canonical import content_hash
from .drawing_parse import parse_document as parse_drawing

SCHEMA = "codist/impact@1"
GRANT_SCHEMA = "codist/impact-grant@1"
DEBT_SCHEMA = "codist/reverify-debt@1"
DIR = Path("arch") / "impacts"
GRANT_DIR = Path("arch") / "grants"
DEBT_PATH = DIR / "REVERIFY-DEBT.json"
LEVELS = ("none", "minor", "major")
AFFECTED_KEYS = ("components", "modules", "milestones", "drawings")
RECORD_KEYS = frozenset(
    {"schema", "pair", "level", "affected", "evidence", "rationale", "decided_by",
     "capability_ref", "at", "revision", "bootstrap", "revert_of"}
)
PAIR_KEYS = frozenset({"prd_id", "prd_rev", "arch_id", "arch_rev"})
EVIDENCE_KEYS = frozenset({"diff_sha256", "summary", "diff", "verified_content"})
GRANT_KEYS = frozenset(
    {"schema", "grant_id", "task", "scope", "owner", "capability_ref", "at", "expires_at",
     "reason"}
)
GRANT_SCOPE_KEYS = frozenset({"drawings", "milestones"})
DEBT_ITEM_KEYS = frozenset({"drawing_id", "revision", "owner", "due", "reason"})
POINTS = ("milestone_confirm", "drawing_register", "dispatch_request", "milestone_close")
#: 自举对：``bootstrap: true`` 只对这一对生效（防止它变成通用豁免）。
BOOTSTRAP_PAIR = {"prd_id": "PRD-0001", "prd_rev": 19,
                  "arch_id": "ARCH-0001", "arch_rev": 4}
_DEFAULT_ARCH = "ARCH-0001"
_DEFAULT_PRD = "PRD-0001"


def finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_iso_at(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return False
    return parsed.tzinfo is not None


def now_iso() -> str:
    """判定入口的**唯一**缺省时钟：带时区的系统时间。

    只由 CLI 在调用判定入口前取一次；domain 不自行读系统时钟（R22 / REQ-98）。
    """
    return datetime.now().astimezone().isoformat()


def clock_arg(value: str) -> str:
    """CLI ``--now`` 的解析器：非法值直接报 usage 错误，不静默回退系统时钟。"""
    if not is_iso_at(value):
        raise ValueError(f"--now {value!r} 不是带时区的 ISO-8601 时间串")
    return value


# --------------------------------------------------------------------------- #
# 记录：路径、加载、"最新一条"
# --------------------------------------------------------------------------- #

def pair(prd_id: str = _DEFAULT_PRD, prd_rev: int = 0,
         arch_id: str = _DEFAULT_ARCH, arch_rev: int = 0) -> dict[str, Any]:
    return {"prd_id": prd_id, "prd_rev": prd_rev, "arch_id": arch_id, "arch_rev": arch_rev}


def pair_key(value: Mapping[str, Any]) -> str:
    return (f"{value.get('prd_id')}.rev{value.get('prd_rev')}"
            f"__{value.get('arch_id')}.rev{value.get('arch_rev')}")


def record_name(value: Mapping[str, Any], revision: int = 1) -> str:
    stem = pair_key(value)
    return f"{stem}.json" if revision == 1 else f"{stem}.r{revision}.json"


def record_path(root: str | Path, value: Mapping[str, Any], revision: int = 1) -> Path:
    return Path(root) / DIR / record_name(value, revision)


def load_records(root: str | Path) -> list[dict[str, Any]]:
    """读 ``arch/impacts/*.json``；只收 ``impact@1``（债务清单等同目录文件不算）。"""
    records, _problems = load_records_with_problems(root)
    return records


def load_records_with_problems(
    root: str | Path,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """同 :func:`load_records`，另外把**读不动或 schema 不对的 json** 报成 findings。

    一个坏文件不能因为"解析失败/版本不认识所以跳过"就变成"这一对没有记录"：那等于把
    major 静默降成 none（甚至让更宽松的旧记录重新生效）。同目录下的复验债务表
    （``codist/reverify-debt@1``）是唯一允许的邻居。
    """
    directory = Path(root) / DIR
    if not directory.is_dir():
        return [], []
    records: list[dict[str, Any]] = []
    problems: list[dict[str, str]] = []
    allowed_others = {DEBT_SCHEMA}
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeError) as exc:
            problems.append(finding(
                "E_IMPACT_SHAPE", "/",
                f"{path.name} 读不动（{exc}）：坏记录不能当成没有记录，按 major 处理",
            ))
            continue
        if not isinstance(data, dict):
            problems.append(finding(
                "E_IMPACT_SHAPE", "/",
                f"{path.name} 不是 JSON 对象：坏记录不能当成没有记录，按 major 处理",
            ))
            continue
        schema = data.get("schema")
        if schema == SCHEMA:
            records.append(data)
        elif schema in allowed_others:
            continue
        else:
            problems.append(finding(
                "E_IMPACT_SHAPE", "/",
                f"{path.name} 的 schema={schema!r} 不是 {SCHEMA}："
                "不认识的记录不能静默丢弃（会让旧记录重新生效），按 major 处理",
            ))
    return records, problems


def write_record(root: str | Path, record: Mapping[str, Any]) -> Path:
    target = record_path(root, record["pair"], int(record.get("revision", 1)))
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.tmp-{os.getpid()}")
    temporary.write_text(
        json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    os.replace(temporary, target)
    return target


def records_for(root: str | Path, value: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [
        record for record in load_records(root)
        if isinstance(record.get("pair"), dict)
        and all(record["pair"].get(key) == value.get(key) for key in PAIR_KEYS)
    ]


def latest_record(
    root: str | Path, value: Mapping[str, Any]
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """同一对里 ``revision`` 最大的那条；重复/非法 ``revision`` 是硬错（不"后者覆盖"）。

    非法 ``revision``（字符串、0、负数）不被跳过：跳过会让"更宽松的旧记录"顶上来，
    等于把 major 静默降级。这里报成 findings，由 :func:`level_state` 退化为 major。
    """
    records = records_for(root, value)
    if not records:
        return None, []
    seen: dict[int, int] = {}
    findings: list[dict[str, str]] = []
    for record in records:
        revision = record.get("revision")
        if not _is_int(revision) or revision < 1:
            findings.append(finding(
                "E_IMPACT_SHAPE", "/revision",
                f"{pair_key(value)} 有一条 revision={revision!r} 的记录：必须是正整数"
                "（非法 revision 不让旧记录生效）",
            ))
            continue
        seen[revision] = seen.get(revision, 0) + 1
    for revision in sorted(seen):
        if seen[revision] > 1:
            findings.append(finding(
                "E_IMPACT_DUP_REVISION", "/revision",
                f"{pair_key(value)} 有 {seen[revision]} 条 revision={revision} 的记录；"
                "同一对里 revision 必须唯一",
            ))
    best = max(
        (record for record in records if _is_int(record.get("revision"))),
        key=lambda record: record["revision"],
        default=None,
    )
    return best, findings


# --------------------------------------------------------------------------- #
# 形状校验
# --------------------------------------------------------------------------- #

def validate_record(
    record: Any, *, value: Mapping[str, Any] | None = None
) -> list[dict[str, str]]:
    """``impact@1`` 的形状（不读盘、不比对 diff）。"""
    findings: list[dict[str, str]] = []
    if not isinstance(record, dict):
        return [finding("E_IMPACT_SHAPE", "/", "影响面记录必须是 JSON 对象")]
    missing = sorted({"schema", "pair", "level", "affected", "evidence", "rationale",
                      "decided_by", "at", "revision"} - set(record))
    extra = sorted(set(record) - RECORD_KEYS)
    if missing or extra:
        findings.append(finding("E_IMPACT_SHAPE", "/",
                                f"记录字段不匹配：缺 {missing}，多 {extra}"))
    if record.get("schema") != SCHEMA:
        findings.append(finding("E_IMPACT_SHAPE", "/schema", f"schema 必须是 {SCHEMA}"))
    record_pair = record.get("pair")
    if not isinstance(record_pair, dict) or set(record_pair) != PAIR_KEYS:
        findings.append(finding("E_IMPACT_SHAPE", "/pair", f"pair 必须恰好是 {sorted(PAIR_KEYS)}"))
    else:
        for key in ("prd_id", "arch_id"):
            if not isinstance(record_pair.get(key), str) or not record_pair[key].strip():
                findings.append(finding("E_IMPACT_SHAPE", f"/pair/{key}",
                                        f"{key} 必须是非空字符串"))
        for key in ("prd_rev", "arch_rev"):
            if not _is_int(record_pair.get(key)) or record_pair[key] < 1:
                findings.append(finding("E_IMPACT_SHAPE", f"/pair/{key}",
                                        f"{key} 必须是正整数"))
        if value is not None and any(record_pair.get(key) != value.get(key) for key in PAIR_KEYS):
            findings.append(finding("E_IMPACT_SHAPE", "/pair",
                                    f"记录绑定 {pair_key(record_pair)}，与本次判定 "
                                    f"{pair_key(value)} 不同；影响面按对生效"))
    level = record.get("level")
    if level not in LEVELS:
        findings.append(finding("E_IMPACT_LEVEL", "/level",
                                f"level 必须是 {list(LEVELS)} 之一；实际 {level!r}"))
    affected = record.get("affected")
    if not isinstance(affected, dict) or set(affected) != set(AFFECTED_KEYS):
        findings.append(finding("E_IMPACT_SHAPE", "/affected",
                                f"affected 必须恰好是 {list(AFFECTED_KEYS)}"))
    else:
        for key in AFFECTED_KEYS:
            values = affected.get(key)
            if not isinstance(values, list) or any(not isinstance(item, str) or not item
                                                   for item in values):
                findings.append(finding("E_IMPACT_SHAPE", f"/affected/{key}",
                                        f"affected.{key} 必须是非空字符串组成的数组"))
                continue
            if values != sorted(set(values)):
                findings.append(finding(
                    "E_IMPACT_AFFECTED_UNSORTED", f"/affected/{key}",
                    f"affected.{key} 必须排序去重（确定性：同一语义只允许一种字节）",
                ))
    evidence = record.get("evidence")
    if not isinstance(evidence, dict) or not {"diff_sha256", "summary"} <= set(evidence):
        findings.append(finding("E_IMPACT_SHAPE", "/evidence",
                                "evidence 必须带 diff_sha256 与 summary"))
    else:
        extra_keys = sorted(set(evidence) - EVIDENCE_KEYS)
        if extra_keys:
            findings.append(finding("E_IMPACT_SHAPE", "/evidence",
                                    f"evidence 多了 {extra_keys}"))
        digest = evidence.get("diff_sha256")
        if not isinstance(digest, str) or len(digest) != 64 or any(
            char not in "0123456789abcdef" for char in digest
        ):
            findings.append(finding("E_IMPACT_SHAPE", "/evidence/diff_sha256",
                                    "diff_sha256 必须是 64 位小写十六进制"))
        if not isinstance(evidence.get("summary"), str) or not evidence["summary"].strip():
            findings.append(finding("E_IMPACT_SHAPE", "/evidence/summary",
                                    "summary 必须是非空字符串"))
        if "diff" in evidence and not isinstance(evidence["diff"], dict):
            findings.append(finding("E_IMPACT_SHAPE", "/evidence/diff", "diff 必须是对象"))
        if "verified_content" in evidence and not isinstance(evidence["verified_content"], bool):
            findings.append(finding("E_IMPACT_SHAPE", "/evidence/verified_content",
                                    "verified_content 必须是布尔值"))
    for key in ("rationale",):
        value_text = record.get(key)
        if not isinstance(value_text, str) or not value_text.strip():
            findings.append(finding("E_IMPACT_SHAPE", f"/{key}", f"{key} 必须是非空字符串"))
    decided_by = record.get("decided_by")
    if decided_by not in ("operator", "supervisor"):
        findings.append(finding("E_IMPACT_SHAPE", "/decided_by",
                                "decided_by 必须是 operator / supervisor"))
    elif decided_by == "supervisor":
        if not isinstance(record.get("capability_ref"), str) or not record["capability_ref"].strip():
            findings.append(finding("E_IMPACT_SHAPE", "/capability_ref",
                                    "supervisor 判定必须写 capability_ref（谁授权）"))
    if "capability_ref" in record and not isinstance(record["capability_ref"], str):
        findings.append(finding("E_IMPACT_SHAPE", "/capability_ref", "capability_ref 必须是字符串"))
    if not is_iso_at(record.get("at")):
        findings.append(finding("E_IMPACT_SHAPE", "/at",
                                "at 必须是带时区的 ISO-8601 时间串（时钟可注入）"))
    revision = record.get("revision")
    if not _is_int(revision) or revision < 1:
        findings.append(finding("E_IMPACT_SHAPE", "/revision", "revision 必须是正整数"))
    if "bootstrap" in record:
        if not isinstance(record["bootstrap"], bool):
            findings.append(finding("E_IMPACT_SHAPE", "/bootstrap", "bootstrap 必须是布尔值"))
        elif record["bootstrap"]:
            if record_pair is None or set(record_pair) != PAIR_KEYS or any(
                record_pair.get(key) != BOOTSTRAP_PAIR[key] for key in PAIR_KEYS
            ):
                findings.append(finding(
                    "E_IMPACT_SHAPE", "/bootstrap",
                    f"bootstrap 只允许自举对 {BOOTSTRAP_PAIR}；其余对必须走正常判定",
                ))
    if "revert_of" in record:
        revert = record["revert_of"]
        if not _is_int(revert) or revert < 1:
            findings.append(finding("E_IMPACT_SHAPE", "/revert_of",
                                    "revert_of 必须是正整数（被回滚的 PRD revision）"))
    return findings


# --------------------------------------------------------------------------- #
# 确定性 diff 与候选集
# --------------------------------------------------------------------------- #

def _module_index(block: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        str(item.get("id")): {
            "component": item.get("component"),
            "layer": item.get("layer"),
        }
        for item in block.get("modules") or []
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }


def _component_ids(block: Mapping[str, Any]) -> set[str]:
    return {
        str(item.get("id"))
        for item in block.get("components") or []
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }


def drawings_index(root: str | Path) -> dict[str, list[str]]:
    """已注册图的 ``drawing_id -> [模块 id]``（读正文机器块，用于算受影响图）。"""
    index: dict[str, list[str]] = {}
    directory = Path(root) / "drawings"
    if not directory.is_dir():
        return index
    for path in sorted(directory.glob("*.md")):
        try:
            block, findings = parse_drawing(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
        if block is None or findings:
            continue
        drawing_id = block.get("drawing_id")
        architecture = block.get("architecture")
        modules = architecture.get("modules") if isinstance(architecture, dict) else None
        if not isinstance(drawing_id, str) or not isinstance(modules, list):
            continue
        ids = [
            str(item.get("id")) for item in modules
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        ]
        index[drawing_id] = sorted(set(ids))
    return index


def diff_blocks(
    base_block: Mapping[str, Any],
    head_block: Mapping[str, Any],
    *,
    drawings: Mapping[str, Iterable[str]] | None = None,
) -> dict[str, Any]:
    """两版 ARCH 的确定性 diff：组件/模块/换层/段落级变化 + 受影响图。"""
    base_modules, head_modules = _module_index(base_block), _module_index(head_block)
    base_components, head_components = _component_ids(base_block), _component_ids(head_block)
    added = sorted(set(head_modules) - set(base_modules))
    removed = sorted(set(base_modules) - set(head_modules))
    relayered = sorted(
        (
            {
                "id": module,
                "from": {
                    "component": base_modules[module]["component"],
                    "layer": base_modules[module]["layer"],
                },
                "to": {
                    "component": head_modules[module]["component"],
                    "layer": head_modules[module]["layer"],
                },
            }
            for module in set(base_modules) & set(head_modules)
            if base_modules[module]["layer"] != head_modules[module]["layer"]
            or base_modules[module]["component"] != head_modules[module]["component"]
        ),
        key=lambda item: item["id"],
    )
    touched = set(removed) | {item["id"] for item in relayered}
    affected_drawings = sorted(
        drawing_id
        for drawing_id, modules in (drawings or {}).items()
        if touched & set(modules)
    )
    flags: list[str] = []
    for name in ("layers", "technology", "build_buy", "drivers"):
        if base_block.get(name) != head_block.get(name):
            flags.append(name)
    if base_components != head_components:
        flags.append("components")
    if added or removed or relayered:
        flags.append("modules")
    return {
        "base": {
            "arch_id": base_block.get("arch_id"),
            "revision": base_block.get("revision"),
            "hash": content_digest(dict(base_block)),
        },
        "head": {
            "arch_id": head_block.get("arch_id"),
            "revision": head_block.get("revision"),
            "hash": content_digest(dict(head_block)),
        },
        "components": {
            "added": sorted(head_components - base_components),
            "removed": sorted(base_components - head_components),
        },
        "modules": {"added": added, "removed": removed, "relayered": relayered},
        "drawings": {"affected": affected_drawings},
        "flags": sorted(flags),
    }


def diff_digest(diff: Mapping[str, Any]) -> str:
    return content_hash(dict(diff))


def candidate_set(diff: Mapping[str, Any]) -> dict[str, set[str]]:
    """从**记录里的 diff** 反推候选集（机器只判可计算项，里程碑不可推导）。"""
    components = diff.get("components") if isinstance(diff.get("components"), dict) else {}
    modules = diff.get("modules") if isinstance(diff.get("modules"), dict) else {}
    affected = diff.get("drawings") if isinstance(diff.get("drawings"), dict) else {}
    return {
        "components": set(components.get("added") or []) | set(components.get("removed") or []),
        "modules": (
            set(modules.get("added") or [])
            | set(modules.get("removed") or [])
            | {str(item.get("id")) for item in modules.get("relayered") or []
               if isinstance(item, dict)}
        ),
        "drawings": set(affected.get("affected") or []),
        "milestones": set(),
    }


def validate_against_record(record: Mapping[str, Any]) -> list[dict[str, str]]:
    """证据与候选集：``diff_sha256`` 自洽、人能加宽不能删、段落级变化必须点名里程碑。"""
    findings: list[dict[str, str]] = []
    evidence = record.get("evidence") if isinstance(record.get("evidence"), dict) else {}
    diff = evidence.get("diff")
    if not isinstance(diff, dict):
        findings.append(finding("E_IMPACT_EVIDENCE", "/evidence/diff",
                                "证据必须内嵌确定性 diff（机器要能复核候选集）"))
        return findings
    for section, keys in (("components", ("added", "removed")),
                          ("modules", ("added", "removed", "relayered")),
                          ("drawings", ("affected",))):
        group = diff.get(section)
        if not isinstance(group, dict):
            findings.append(finding("E_IMPACT_SHAPE", f"/evidence/diff/{section}",
                                    "diff 分组必须是对象"))
            continue
        for key in keys:
            values = group.get(key)
            if key == "relayered":
                valid = isinstance(values, list) and all(
                    isinstance(item, dict) and isinstance(item.get("id"), str) for item in values)
                expected_type = "包含字符串 id 的对象数组"
            else:
                valid = isinstance(values, list) and all(isinstance(item, str) for item in values)
                expected_type = "字符串数组"
            if not valid:
                findings.append(finding("E_IMPACT_SHAPE", f"/evidence/diff/{section}/{key}",
                                        f"{section}.{key} 必须是{expected_type}"))
    if findings:
        return findings
    expected = diff_digest(diff)
    if evidence.get("diff_sha256") != expected:
        findings.append(finding(
            "E_IMPACT_EVIDENCE", "/evidence/diff_sha256",
            f"diff_sha256 与重算值不符（记录 {evidence.get('diff_sha256')}，重算 {expected}）；"
            "diff 或被改过，用 codist.impact diff 重算后整条重写",
        ))
    candidates = candidate_set(diff)
    affected = record.get("affected") if isinstance(record.get("affected"), dict) else {}
    for key in ("components", "modules", "drawings"):
        have = set(affected.get(key) or [])
        missing = sorted(candidates[key] - have)
        if missing:
            findings.append(finding(
                "E_IMPACT_AFFECTED_NARROW", f"/affected/{key}",
                f"候选集里的 {missing} 被删掉了：受影响集合只能加宽，不能删",
            ))
    if diff.get("flags") and not (affected.get("milestones") or []):
        findings.append(finding(
            "E_IMPACT_AFFECTED_NARROW", "/affected/milestones",
            f"diff 的段落级变化 {diff.get('flags')} 必须点名受影响里程碑（不能默认无影响）",
        ))
    return findings


def compute_diff(
    root: str | Path, *, arch_id: str, from_rev: int, to_rev: int,
    events: Iterable[Mapping[str, Any]] | None = None,
    candidate: dict[str, Any] | None = None,
) -> tuple[dict[str, Any] | None, bool]:
    """按内容重算 diff；任一侧内容拿不到 / 与账本 hash 对不上时返回 ``(None, False)``。

    给了 ``events`` 就核对「正文的内容 hash == 该 revision 的 ``arch_hash``」：没有事件引用
    的历史正文（例如物化的 rev3 快照）被改过时，diff 不能"自洽地"重新算出来。
    """
    base_text = arch_snapshot.body_for(root, arch_id, from_rev)
    if base_text is None:
        return None, False
    base_block, base_findings = parse_arch(base_text)
    if candidate is None:
        head_text = arch_snapshot.body_for(root, arch_id, to_rev)
        if head_text is None:
            return None, False
        head_block, head_findings = parse_arch(head_text)
    else:
        head_block, head_findings = candidate, []
    if base_block is None or base_findings or head_block is None or head_findings:
        return None, False
    if events is not None:
        registered = registered_arch(events, arch_id)
        pinned = [(from_rev, base_block)]
        if candidate is None:
            pinned.append((to_rev, head_block))
        for revision, block in pinned:
            payload = registered.get(revision)
            if payload is None:
                return None, False
            if content_digest(dict(block)) != payload.get("arch_hash"):
                return None, False
    return diff_blocks(base_block, head_block, drawings=drawings_index(root)), True


def verify_content(
    root: str | Path, record: Mapping[str, Any],
    events: Iterable[Mapping[str, Any]] | None = None,
    *, candidate: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """记录里的 diff 必须等于按内容重算的值；**拿不到内容就拒**（不猜）。

    前版 revision 以**账本注册历史**为准（``events`` 给了就看事件），不是目录里有什么：
    否则"删掉 rev3 的快照"就等于"rev4 是首版"，空 diff 就能冒充无影响。
    """
    record_pair = record.get("pair") if isinstance(record.get("pair"), dict) else {}
    evidence = record.get("evidence") if isinstance(record.get("evidence"), dict) else {}
    diff = evidence.get("diff") if isinstance(evidence.get("diff"), dict) else None
    arch_id, arch_rev = record_pair.get("arch_id"), record_pair.get("arch_rev")
    if diff is None or not isinstance(arch_id, str) or not _is_int(arch_rev):
        return []
    previous = (
        _previous_registered(events, arch_id, arch_rev)
        if events is not None
        else _previous_revision(root, arch_id, arch_rev)
    )
    if previous is None:
        return []
    recomputed, available = compute_diff(
        root, arch_id=arch_id, from_rev=previous, to_rev=arch_rev, events=events,
        candidate=candidate,
    )
    if not available or recomputed is None:
        return [finding(
            "E_IMPACT_EVIDENCE", "/evidence/diff",
            f"拿不到（或核不过）{arch_id} rev{previous}/rev{arch_rev} 的正文，"
            "diff 无法按内容复核：按不合规处理（先补快照再判定）",
        )]
    if recomputed != diff:
        return [finding(
            "E_IMPACT_EVIDENCE", "/evidence/diff",
            "记录里的 diff 与按内容重算的结果不一致：候选集必须由确定性 diff 得到",
        )]
    return []


def check_rollback_record(
    root: str | Path, block: dict[str, Any], events: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Validate the target, comparison history and prospective pair before committing."""
    prd = block["prd"]
    arch_id, revision, target = block["arch_id"], block["revision"], block["rollback_of"]
    value = pair(prd["id"], prd["rev"], arch_id, revision)
    history = registered_arch(events, arch_id)
    if target not in history:
        return [finding("E_IMPACT_HOLD", "/rollback_of",
                        f"{pair_key(value)}：回滚目标 {arch_id} rev{target} 未在账本注册")]
    previous = max(item for item in history if item < revision)
    for historical in dict.fromkeys((target, previous)):
        payload = history[historical]
        problems = arch_snapshot.verify_payload(root, payload)
        if payload.get("snapshot") is None or problems:
            detail = "；".join(item["message"] for item in problems) or "注册事件缺快照"
            return [finding("E_IMPACT_HOLD", "/rollback_of",
                            f"{pair_key(value)}：无法核验 {arch_id} rev{historical}：{detail}")]
    record, problems = latest_record(root, value)
    _, unreadable = load_records_with_problems(root)
    problems.extend(unreadable)
    if record is not None and not problems:
        problems = validate_record(record, value=value)
        if not problems:
            problems = (validate_against_record(record)
                        + verify_content(root, record, events, candidate=block)
                        + verify_revert(root, record, events))
        if not problems:
            return []
    detail = "；".join(item["message"] for item in problems) or "缺少影响面记录"
    return [finding("E_IMPACT_HOLD", "/rollback_of", f"{pair_key(value)}：{detail}")]


def _previous_registered(
    events: Iterable[Mapping[str, Any]] | None, arch_id: str, revision: int
) -> int | None:
    """账本里同一 ARCH 比 ``revision`` 小的最大已注册 revision（不看文件系统）。"""
    if events is None:
        return None
    lower = [item for item in registered_arch(events, arch_id) if item < revision]
    return max(lower) if lower else None


def _prd_machine_from_body(root: str | Path, prd_id: str) -> dict[str, Any] | None:
    from .prd_parse import parse_document as parse_prd

    path = Path(root) / "prd" / f"{prd_id}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    block, findings = parse_prd(text)
    return None if block is None or findings else block


def _prd_machine_from_artifact(
    root: str | Path, prd_id: str, revision: int
) -> dict[str, Any] | None:
    path = Path(root) / "prd" / f"{prd_id}.rev{revision}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    machine = data.get("machine") if isinstance(data, dict) else None
    return machine if isinstance(machine, dict) else None


def prd_content_key(block: Mapping[str, Any]) -> str:
    """PRD「内容」的判据：去掉 revision 与 confirmation 后的内容 hash。

    ``prd_hash`` 含 revision，所以"新 revision 回滚到旧内容"两版 hash 必然不同；
    回滚通道比的是语义内容（REQ/AC/不做清单/术语表），不是版本号。
    """
    body = {key: value for key, value in block.items()
            if key not in ("revision", "confirmation")}
    return content_hash(body)


def verify_revert(
    root: str | Path, record: Mapping[str, Any],
    events: Iterable[Mapping[str, Any]] | None = None,
) -> list[dict[str, str]]:
    """通道②（PRD 回滚）必须可机器核验。

    三条同时成立才算通道②：
    1. ``revert_of`` 是**已注册**的 PRD revision（账本里有 ``prd.registered``）；
    2. 该 revision 的语义内容（去掉 revision/confirmation 的 hash）等于当前 ``prd/<id>.md``；
    3. 记录的 ``pair.prd_rev`` 就是当前最新的已注册 PRD revision（回滚后的那一版）。

    核验不过 → 记录不合规（按 major）；核验通过却仍判 ``major`` → 等级与证据矛盾。
    """
    revert = record.get("revert_of")
    if revert is None:
        return []
    record_pair = record.get("pair") if isinstance(record.get("pair"), dict) else {}
    prd_id = record_pair.get("prd_id")
    if not isinstance(prd_id, str) or not _is_int(revert):
        return [finding("E_IMPACT_SHAPE", "/revert_of", "revert_of 必须是正整数")]
    if events is not None:
        registered_prd = {
            event["payload"].get("revision")
            for event in events
            if isinstance(event, Mapping) and event.get("type") == "prd.registered"
            and isinstance(event.get("payload"), Mapping)
            and event["payload"].get("prd_id") == prd_id
        }
        if revert not in registered_prd:
            return [finding(
                "E_IMPACT_SHAPE", "/revert_of",
                f"revert_of={revert} 不是已注册的 {prd_id} revision：回滚对象必须真实存在",
            )]
        latest = latest_prd_rev(events, prd_id)
        if latest is not None and record_pair.get("prd_rev") != latest:
            return [finding(
                "E_IMPACT_SHAPE", "/pair/prd_rev",
                f"回滚记录绑的是 PRD rev{record_pair.get('prd_rev')}，"
                f"但最新已注册是 rev{latest}：回滚后的那一版才有资格谈回滚",
            )]
    current = _prd_machine_from_body(root, prd_id)
    older = _prd_machine_from_artifact(root, prd_id, int(revert))
    if current is None or older is None:
        return [finding(
            "E_IMPACT_SHAPE", "/revert_of",
            f"revert_of={revert} 无法核验：读不到 prd/{prd_id}.md 或 "
            f"prd/{prd_id}.rev{revert}.json",
        )]
    # 正文身份：两侧的 revision 与注册 hash 都要对得上账本，否则"伪回滚"能解除 hold。
    from .canonical import prd_hash as compute_prd_hash

    if current.get("revision") != record_pair.get("prd_rev"):
        return [finding(
            "E_IMPACT_SHAPE", "/revert_of",
            f"prd/{prd_id}.md 的 revision={current.get('revision')}，与记录的 "
            f"pair.prd_rev={record_pair.get('prd_rev')} 不一致",
        )]
    if older.get("revision") != revert:
        return [finding(
            "E_IMPACT_SHAPE", "/revert_of",
            f"prd/{prd_id}.rev{revert}.json 里的 machine.revision="
            f"{older.get('revision')}，与 revert_of={revert} 不一致",
        )]
    if events is not None:
        for revision, block in ((record_pair.get("prd_rev"), current), (revert, older)):
            registered_hash = prd_hash_of(events, int(revision), prd_id)
            if registered_hash is None:
                return [finding(
                    "E_IMPACT_SHAPE", "/revert_of",
                    f"{prd_id} rev{revision} 没有已注册事件：回滚两侧都必须是注册过的版本",
                )]
            if compute_prd_hash(block) != registered_hash:
                return [finding(
                    "E_IMPACT_SHAPE", "/revert_of",
                    f"{prd_id} rev{revision} 的正文与账本 prd_hash 不符（{registered_hash}）："
                    "伪回滚不能当回滚",
                )]
    if prd_content_key(current) != prd_content_key(older):
        return [finding(
            "E_IMPACT_SHAPE", "/revert_of",
            f"revert_of={revert} 指向的内容与当前 PRD 不一致：回滚没有真的回滚",
        )]
    if record.get("level") == "major":
        return [finding(
            "E_IMPACT_SHAPE", "/level",
            f"PRD 已回滚到 rev{revert} 的同一内容，却仍判 major：等级与证据矛盾",
        )]
    return []


def _previous_revision(
    root: str | Path, arch_id: str, revision: int
) -> int | None:
    """同一 ARCH 里比 ``revision`` 小的最大已注册 revision（按快照/正文可读性判断）。"""
    candidates: list[int] = []
    directory = Path(root) / "arch"
    if directory.is_dir():
        for path in directory.glob(f"{arch_id}.rev*.md"):
            suffix = path.name[len(arch_id) + 4:-3]
            if suffix.isdigit():
                candidates.append(int(suffix))
    current = directory / f"{arch_id}.md"
    try:
        block, findings = parse_arch(current.read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        block, findings = None, [{}]
    if block is not None and not findings and _is_int(block.get("revision")):
        candidates.append(int(block["revision"]))
    lower = [item for item in candidates if item < revision]
    return max(lower) if lower else None


# --------------------------------------------------------------------------- #
# 账本面：生效点、当前对、等级
# --------------------------------------------------------------------------- #

def adoption_seq(events: Iterable[Mapping[str, Any]] | None) -> int | None:
    """生效点：第一条 ``@3`` 的 ``arch.registered`` 的 seq。"""
    for event in events or ():
        if not isinstance(event, Mapping) or event.get("type") != "arch.registered":
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            continue
        if payload.get("schema") == "codist/arch@3":
            seq = event.get("seq")
            return seq if isinstance(seq, int) else None
    return None


def latest_prd_rev(events: Iterable[Mapping[str, Any]] | None, prd_id: str = _DEFAULT_PRD) -> int | None:
    revisions = [
        event["payload"]["revision"]
        for event in events or ()
        if isinstance(event, Mapping) and event.get("type") == "prd.registered"
        and isinstance(event.get("payload"), Mapping)
        and event["payload"].get("prd_id") == prd_id
        and _is_int(event["payload"].get("revision"))
    ]
    return max(revisions) if revisions else None


def registered_arch(
    events: Iterable[Mapping[str, Any]] | None, arch_id: str = _DEFAULT_ARCH
) -> dict[int, dict[str, Any]]:
    found: dict[int, dict[str, Any]] = {}
    for event in events or ():
        if not isinstance(event, Mapping) or event.get("type") != "arch.registered":
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            continue
        if payload.get("arch_id") != arch_id or not _is_int(payload.get("revision")):
            continue
        found[int(payload["revision"])] = dict(payload)
    return found


def latest_arch_rev(
    events: Iterable[Mapping[str, Any]] | None, arch_id: str = _DEFAULT_ARCH
) -> int | None:
    found = registered_arch(events, arch_id)
    return max(found) if found else None


def prd_hash_of(events: Iterable[Mapping[str, Any]] | None, revision: int,
                prd_id: str = _DEFAULT_PRD) -> str | None:
    for event in events or ():
        payload = event.get("payload") if isinstance(event, Mapping) else None
        if not isinstance(payload, Mapping) or event.get("type") != "prd.registered":
            continue
        if payload.get("prd_id") == prd_id and payload.get("revision") == revision:
            digest = payload.get("prd_hash")
            return digest if isinstance(digest, str) else None
    return None


def level_state(
    root: str | Path,
    events: Iterable[Mapping[str, Any]] | None,
    value: Mapping[str, Any],
) -> dict[str, Any]:
    """当前对的等级：无有效记录 → ``major``（fail-closed）；自举对不参与阻塞。"""
    record, findings = latest_record(root, value)
    _records, load_problems = load_records_with_problems(root)
    findings = findings + load_problems
    if record is None:
        return {
            "level": "major", "record": None, "path": None, "bootstrap": False,
            "missing": True,
            "findings": findings + [finding(
                "E_IMPACT_MISSING", "/level",
                f"{pair_key(value)} 没有影响面记录：按 major 处理（fail-closed）",
            )],
        }
    shape = validate_record(record, value=value) + findings
    content = [] if shape else (
        validate_against_record(record)
        + verify_content(root, record, events)
        + verify_revert(root, record, events)
    )
    problems = shape + content
    return {
        "level": "major" if problems else record.get("level"),
        "record": record,
        "path": record_path(root, value, int(record.get("revision", 1))).as_posix(),
        "bootstrap": bool(record.get("bootstrap")) and not problems,
        "missing": False,
        "problems": problems,
        "findings": problems,
    }


# --------------------------------------------------------------------------- #
# 独立任务授权（通道④）
# --------------------------------------------------------------------------- #

def load_grants_with_problems(
    root: str | Path,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """读 ``arch/grants/*.json``；**读不动或 schema 不对的文件报成 findings，不静默跳过**。

    跳过等于把它当成"没有授权"（``E_IMPACT_HOLD`` 一条，看不出授权写过）：N1 要求
    「授权没命中」与「没有授权」两种失败可区分，所以坏文件必须自己冒出来。
    """
    directory = Path(root) / GRANT_DIR
    if not directory.is_dir():
        return [], []
    grants: list[dict[str, Any]] = []
    problems: list[dict[str, str]] = []
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeError) as exc:
            problems.append(finding(
                "E_IMPACT_GRANT_SHAPE", "/",
                f"{path.name} 读不动（{exc}）：坏授权不能当成没有授权",
            ))
            continue
        if not isinstance(data, dict):
            problems.append(finding(
                "E_IMPACT_GRANT_SHAPE", "/",
                f"{path.name} 不是 JSON 对象：坏授权不能当成没有授权",
            ))
            continue
        if data.get("schema") != GRANT_SCHEMA:
            problems.append(finding(
                "E_IMPACT_GRANT_SHAPE", "/schema",
                f"{path.name} 的 schema={data.get('schema')!r} 不是 {GRANT_SCHEMA}："
                "坏授权不能当成没有授权",
            ))
            continue
        grants.append(data)
    return grants, problems


def load_grants(root: str | Path) -> list[dict[str, Any]]:
    return load_grants_with_problems(root)[0]


def validate_grant(grant: Any) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    if not isinstance(grant, dict):
        return [finding("E_IMPACT_GRANT_SHAPE", "/", "授权记录必须是 JSON 对象")]
    missing = sorted(GRANT_KEYS - set(grant))
    extra = sorted(set(grant) - GRANT_KEYS)
    if missing or extra:
        findings.append(finding("E_IMPACT_GRANT_SHAPE", "/",
                                f"授权字段不匹配：缺 {missing}，多 {extra}"))
    if grant.get("schema") != GRANT_SCHEMA:
        findings.append(finding("E_IMPACT_GRANT_SHAPE", "/schema",
                                f"schema 必须是 {GRANT_SCHEMA}"))
    for key in ("grant_id", "task", "owner", "capability_ref", "reason"):
        value = grant.get(key)
        if not isinstance(value, str) or not value.strip():
            findings.append(finding("E_IMPACT_GRANT_SHAPE", f"/{key}",
                                    f"{key} 必须是非空字符串"))
    scope = grant.get("scope")
    if not isinstance(scope, dict) or set(scope) != GRANT_SCOPE_KEYS:
        findings.append(finding("E_IMPACT_GRANT_SHAPE", "/scope",
                                f"scope 必须恰好是 {sorted(GRANT_SCOPE_KEYS)}"))
    else:
        for key in GRANT_SCOPE_KEYS:
            values = scope.get(key)
            if not isinstance(values, list) or any(
                not isinstance(item, str) or not item for item in values
            ):
                findings.append(finding("E_IMPACT_GRANT_SHAPE", f"/scope/{key}",
                                        f"scope.{key} 必须是非空字符串组成的数组"))
    for key in ("at", "expires_at"):
        if not is_iso_at(grant.get(key)):
            findings.append(finding("E_IMPACT_GRANT_SHAPE", f"/{key}",
                                    f"{key} 必须是带时区的 ISO-8601 时间串"))
    return findings


def _now(value: str | None) -> str:
    if value is None:
        raise ValueError("影响面判定必须注入时钟：传 now=...（不看系统时钟）")
    return value


def active_grants(
    root: str | Path, now: str | None
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """未过期的授权；形状不合法或已过期都不算授权（fail-closed）。

    没有授权文件时不需要时钟；一旦有授权却没有注入 ``now``，**授权按不可用处理**
    （fail-closed：没有时钟就不放行），并报一条 findings，不抛异常把整条门打崩。
    注入了但注入的时钟不是带时区的 ISO-8601 时同理：判不了过期就不放行（不读真实时钟）。
    """
    findings: list[dict[str, str]] = []
    grants, problems = load_grants_with_problems(root)
    if not grants and not problems:
        return [], []
    findings.extend(problems)
    if now is None:
        return [], findings + [finding(
            "E_IMPACT_GRANT_SHAPE", "/expires_at",
            "存在独立任务授权但没有注入时钟：过期判定不可做，授权按不可用处理",
        )]
    if not is_iso_at(now):
        return [], findings + [finding(
            "E_IMPACT_GRANT_SHAPE", "/now",
            f"注入的时钟 {now!r} 不是带时区的 ISO-8601：过期判定不可做，授权按不可用处理",
        )]
    clock = _now(now)
    current = datetime.fromisoformat(clock)
    active: list[dict[str, Any]] = []
    for grant in grants:
        grant_problems = validate_grant(grant)
        if grant_problems:
            findings.extend(grant_problems)
            continue
        expires = datetime.fromisoformat(str(grant["expires_at"]))
        if expires <= current:
            findings.append(finding(
                "E_IMPACT_GRANT_EXPIRED", "/expires_at",
                f"{grant.get('grant_id')} 已于 {grant.get('expires_at')} 到期",
            ))
            continue
        active.append(grant)
    return active, findings


def _milestone_context(
    milestone: str | None, milestones: Iterable[str] | None
) -> list[str]:
    """本次判定的里程碑上下文：一个 ``milestone`` 加一组 ``milestones``，排序去重。

    ``milestone_confirm`` 确认的是整份 plan，一次覆盖 plan 里声明的所有里程碑，
    所以点位需要能传一组 id；收口/派工仍然传单个 ``milestone``。
    """
    wanted: set[str] = set()
    if milestone is not None:
        wanted.add(milestone)
    for item in milestones or ():
        if item is not None:
            wanted.add(item)
    return sorted(wanted)


def grant_allows(
    grants: Iterable[Mapping[str, Any]],
    *,
    task: str | None = None,
    drawing_id: str | None = None,
    milestone: str | None = None,
    milestones: Iterable[str] | None = None,
) -> dict[str, Any] | None:
    """授权只放行它点名的那一项，不清除全局 hold。

    给了 ``task`` 就**只认这一个任务**：同一张图里的另一个任务（``DRW-0009/T02`` 之于
    授权 ``DRW-0009/T01``）不算命中，否则"独立任务授权"会扩成整张图。没给 task 时
    才退回图/里程碑范围（图纸注册、里程碑收口这两个点位拿不到任务号）。

    ``milestones`` 是里程碑上下文（``milestone_confirm`` 一次覆盖整份 plan）：
    ``scope.milestones`` 与它**相交**才算命中，交集为空、过期、形状不合法都不算。
    """
    wanted = _milestone_context(milestone, milestones)
    wanted_set = set(wanted)
    for grant in grants:
        scope = grant.get("scope") if isinstance(grant.get("scope"), dict) else {}
        scoped_drawings = scope.get("drawings") or []
        scoped_milestones = scope.get("milestones") or []
        if task is not None:
            if grant.get("task") != task:
                continue
            if drawing_id is not None and scoped_drawings and drawing_id not in scoped_drawings:
                continue
            if wanted and scoped_milestones and not (wanted_set & set(scoped_milestones)):
                continue
            return grant
        if drawing_id is not None and drawing_id in scoped_drawings:
            return grant
        if wanted and (wanted_set & set(scoped_milestones)):
            return grant
    return None


def _grant_miss_reason(
    grant: Mapping[str, Any],
    *,
    wanted: Iterable[str],
    task: str | None,
    drawing_id: str | None,
    now: str | None,
) -> str:
    """一条授权为什么没命中的可读原因（过期 / 形状坏 / 范围不覆盖 / 对象不符）。"""
    gid = str(grant.get("grant_id") or "<无 grant_id>")
    problems = validate_grant(grant)
    if problems:
        return f"{gid} 形状不合法（{problems[0]['message']}）"
    if now is None:
        return f"{gid} 未注入时钟，过期不可判定（授权按不可用处理）"
    if not is_iso_at(now):
        return f"{gid} 的注入时钟 {now!r} 不可判定（不是带时区的 ISO-8601）"
    try:
        expires = datetime.fromisoformat(str(grant.get("expires_at")))
        current = datetime.fromisoformat(now)
    except (TypeError, ValueError):
        return f"{gid} 的 expires_at 无法解析"
    if expires <= current:
        return f"{gid} 已于 {grant.get('expires_at')} 到期"
    scope = grant.get("scope") if isinstance(grant.get("scope"), dict) else {}
    scoped_drawings = scope.get("drawings") or []
    scoped_milestones = scope.get("milestones") or []
    if task is not None and grant.get("task") != task:
        return f"{gid} 授权的是 {grant.get('task')}，不是 {task}"
    if drawing_id is not None and scoped_drawings and drawing_id not in scoped_drawings:
        return f"{gid} 的 scope.drawings={scoped_drawings} 不含 {drawing_id}"
    if wanted and scoped_milestones and not (set(wanted) & set(scoped_milestones)):
        return f"{gid} 的 scope.milestones={scoped_milestones} 不覆盖 {sorted(set(wanted))}"
    return (
        f"{gid} 的 task={grant.get('task')}、scope.milestones={scoped_milestones}、"
        f"scope.drawings={scoped_drawings} 都不覆盖本次目标"
    )


def _grant_miss_findings(
    root: str | Path,
    *,
    wanted: Iterable[str],
    task: str | None,
    drawing_id: str | None,
    now: str | None,
) -> list[dict[str, str]]:
    """**有**授权但没命中时单列一条：把「授权没命中」与「没有授权」分开报。

    只在存在授权文件（``arch/grants/*.json``）时出现：包括**坏授权文件**（读不动 /
    schema 不对）——它也占着"授权写过"这个事实，不能退化成「没有授权」。一条授权文件
    都没有时保持原来的 ``E_IMPACT_HOLD`` 一条，不额外制造噪音。
    """
    wanted_list = sorted(set(wanted))
    if not wanted_list:
        return []
    grants, problems = load_grants_with_problems(root)
    if not grants and not problems:
        return []
    reasons = [item["message"] for item in problems]
    reasons += [
        _grant_miss_reason(
            grant, wanted=wanted_list, task=task, drawing_id=drawing_id, now=now
        )
        for grant in grants
    ]
    return [finding(
        "E_IMPACT_GRANT_MISS", "/milestone_confirm",
        f"授权未命中（不是「没有授权」）：目标里程碑 {wanted_list} 没有一条授权覆盖它 —— "
        + "；".join(reasons),
    )]


# --------------------------------------------------------------------------- #
# 四个阻塞点
# --------------------------------------------------------------------------- #

# --------------------------------------------------------------------------- #
# 单一判定：等级 + 四条通道 + 四个阻塞点
# --------------------------------------------------------------------------- #

def pair_history(
    events: Iterable[Mapping[str, Any]], prd_id: str, arch_id: str
) -> list[tuple[int, int]]:
    """账本里 ``(prd_rev, arch_rev)`` 的**实际**组合序列（按事件顺序、相邻去重）。

    通道①②③要回答的是"这一次相对上一次已注册的对变了哪一侧"，参照是**上一对**，
    不是固定的自举对：``(22,8) → (23,8)`` 是单边再升版（③），不能因为两侧都大于
    ``(19,4)`` 就误判成①。只读事件，不看文件系统。
    """
    current_prd: int | None = None
    current_arch: int | None = None
    history: list[tuple[int, int]] = []
    for event in events:
        if not isinstance(event, Mapping):
            continue
        payload = event.get("payload")
        if not isinstance(payload, Mapping):
            continue
        kind = event.get("type")
        if kind == "prd.registered" and payload.get("prd_id") == prd_id:
            revision = payload.get("revision")
            if _is_int(revision) and revision >= 1:
                current_prd = int(revision)
        elif kind == "arch.registered" and payload.get("arch_id") == arch_id:
            revision = payload.get("revision")
            if _is_int(revision) and revision >= 1:
                current_arch = int(revision)
        else:
            continue
        if current_prd is not None and current_arch is not None:
            value = (current_prd, current_arch)
            if not history or history[-1] != value:
                history.append(value)
    return history


def held_pair(
    root: str | Path,
    events: Iterable[Mapping[str, Any]],
    value: Mapping[str, Any],
    *,
    prd_id: str = _DEFAULT_PRD,
    arch_id: str = _DEFAULT_ARCH,
) -> dict[str, Any]:
    """被判定对的**参照对**：账本历史里它之前最近一条**有影响记录**的组合。

    "被 hold 的对"是上一份影响记录绑定的对，不是文件系统里最后一个瞬时组合：
    PRD 与 ARCH 分开注册时会出现 ``(20,4)`` 这种中间态，若拿它当参照，一次
    "PRD+ARCH 都升"会被误判成单边升版。没有更早的记录时退回自举对。
    """
    history = pair_history(events, prd_id, arch_id)
    target = (int(value["prd_rev"]), int(value["arch_rev"]))
    fallback = (int(BOOTSTRAP_PAIR["prd_rev"]), int(BOOTSTRAP_PAIR["arch_rev"]))
    if target in history:
        prior = history[:history.index(target)]
    else:
        prior = [item for item in history
                 if item[0] <= target[0] and item[1] <= target[1] and item != target]
    recorded: set[tuple[int, int]] = set()
    for record in load_records(root):
        record_pair = record.get("pair") if isinstance(record.get("pair"), dict) else {}
        if record_pair.get("prd_id") != prd_id or record_pair.get("arch_id") != arch_id:
            continue
        prd_rev, arch_rev = record_pair.get("prd_rev"), record_pair.get("arch_rev")
        if _is_int(prd_rev) and _is_int(arch_rev):
            recorded.add((int(prd_rev), int(arch_rev)))
    candidates = [item for item in prior if item in recorded]
    previous = candidates[-1] if candidates else fallback
    return pair(prd_id, previous[0], arch_id, previous[1])


def _channel_table(
    root: str | Path,
    events: Iterable[Mapping[str, Any]],
    value: Mapping[str, Any],
    state: Mapping[str, Any],
    *,
    target: Mapping[str, Any],
    now: str | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, str]]]:
    """四条通道的可用性：``check_hold`` 与 ``impact status`` 的**同一份**判据。

    - ① 相对上一对两侧都升、且该对判定非 major：解除 ``milestone_confirm``
      （确认是对新对的合法响应；受影响图/里程碑仍要走各自的门）。
    - ② PRD 回滚（``revert_of`` 可机器核验，且整条记录无形状/证据问题）：四个点全放行。
    - ③ 相对上一对只有一侧升（PRD 再升版或 ARCH 回滚成新 revision）且判定非 major：
      四个点全放行。
    - ④ operator 授权的独立任务：只放行授权 scope 命中的那一项，不清除全局 hold。
    """
    level = state["level"]
    missing = bool(state.get("missing"))
    problems = list(state.get("problems") or [])
    newer_prd = value["prd_rev"] > int(target.get("prd_rev", 0))
    newer_arch = value["arch_rev"] > int(target.get("arch_rev", 0))
    record = state.get("record") if isinstance(state.get("record"), dict) else {}
    revert = record.get("revert_of")
    # 形状/证据有问题的记录已被 level_state 降为 major；回滚通道不能替它放行。
    revert_ok = bool(
        not problems and not missing and _is_int(revert)
        and not verify_revert(root, record, events)
    )
    grants, grant_findings = active_grants(root, now)
    channels = [
        {"id": "①", "name": "相对上一对新 PRD + 新 ARCH 均注册且判定非 major",
         "available": bool(newer_prd and newer_arch and level != "major" and not missing),
         "detail": f"当前对 {pair_key(value)} 判定 {level}"},
        {"id": "②", "name": "PRD 回滚（新 revision + revert_of）",
         "available": revert_ok,
         "detail": f"revert_of={revert}（该 rev 的语义内容必须等于当前 PRD，且记录本身有效）"},
        {"id": "③", "name": "单边再升版（PRD 再升版或 ARCH 回滚）且判定非 major",
         "available": bool(newer_prd != newer_arch and level != "major" and not missing),
         "detail": f"PRD rev{value['prd_rev']} / ARCH rev{value['arch_rev']} 判定 {level}"},
        {"id": "④", "name": "operator 授权的独立任务",
         "available": bool(grants),
         "detail": f"{len(grants)} 条未过期授权（只放行授权项，不清除全局 hold）"},
    ]
    return channels, grants, grant_findings


def evaluate_state(
    root: str | Path,
    events: Iterable[Mapping[str, Any]] | None,
    *,
    prd_id: str = _DEFAULT_PRD,
    prd_rev: int | None = None,
    arch_id: str = _DEFAULT_ARCH,
    arch_rev: int | None = None,
    held: Mapping[str, Any] | None = None,
    now: str | None = None,
) -> dict[str, Any] | None:
    """当前（或显式指定）对的**唯一**状态：等级、记录、四条通道、未过期授权。

    返回 ``None`` 表示账本里没有可判定的 ``(prd, arch)``。``check_hold`` 与
    ``channel_states`` / ``status`` 都从这里取数，不再各算一套。
    """
    events = list(events or ())
    resolved_prd = prd_rev if prd_rev is not None else latest_prd_rev(events, prd_id)
    resolved_arch = arch_rev if arch_rev is not None else latest_arch_rev(events, arch_id)
    if resolved_prd is None or resolved_arch is None:
        return None
    value = pair(prd_id, resolved_prd, arch_id, resolved_arch)
    # 参照对：显式 held 优先；否则取账本里这一对之前的实际组合。查询与阻塞判定
    # 都用这一个参照，避免「status 按自举对说可用、check_hold 按自举对又挡住」。
    target = held or held_pair(
        root, events, value, prd_id=prd_id, arch_id=arch_id
    )
    state = level_state(root, events, value)
    channels, grants, grant_findings = _channel_table(
        root, events, value, state, target=target, now=now
    )
    return {
        "pair": value,
        "state": state,
        "channels": channels,
        "grants": grants,
        "grant_findings": grant_findings,
        "held": target,
    }


def _channel_available(decision: Mapping[str, Any], *ids: str) -> bool:
    return any(
        item.get("available") for item in decision["channels"] if item.get("id") in ids
    )


def _point_hold(
    decision: Mapping[str, Any],
    point: str,
    *,
    modules: Iterable[str] | None = (),
    drawing_id: str | None = None,
    drawing_closed: bool = False,
    milestone: str | None = None,
    milestones: Iterable[str] | None = (),
    task: str | None = None,
) -> str | None:
    """某个阻塞点是否被 hold；返回 ``None`` 表示放行，否则返回理由。

    通道①②③④与各点的基础规则都在这里合并：``check_hold`` 只负责把它变成
    finding，``channel_states`` 只负责展示同一份通道表。
    """
    state = decision["state"]
    if state.get("bootstrap"):
        return None
    level = state["level"]
    if level == "none":
        return None
    # ②/③ 是整对解除：四个点都放行。
    if _channel_available(decision, "②", "③"):
        return None
    # ① 只解除里程碑确认：确认后受影响项仍由 close / 图纸门挡。
    if point == "milestone_confirm" and _channel_available(decision, "①"):
        return None
    if grant_allows(
        decision["grants"], task=task, drawing_id=drawing_id,
        milestone=milestone, milestones=milestones,
    ) is not None:
        return None
    record = state.get("record") if isinstance(state.get("record"), dict) else {}
    affected = record.get("affected") if isinstance(record.get("affected"), dict) else {}
    if level == "minor":
        if point == "milestone_confirm":
            # 确认里程碑是对新 (prd, arch) 对的合法响应，不再因受影响集合自锁。
            return None
        if point == "milestone_close":
            if milestone is not None and milestone in (affected.get("milestones") or []):
                return f"里程碑 {milestone} 受影响，先重新确认再收口"
            return None
        if point in ("drawing_register", "dispatch_request"):
            if point == "dispatch_request" and drawing_id is None and (
                affected.get("drawings") or affected.get("modules")
            ):
                return (
                    "派工目标定位不到受影响集合（target 请写 DRW-xxxx 或 DRW-xxxx/Txx），"
                    "无法证明它不受影响"
                )
            if modules is None and (
                affected.get("drawings") or affected.get("modules")
            ):
                return (
                    "读不到本图声明的模块集合（drawings/<id>.md 缺失或机器块不合法），"
                    "无法证明它不受影响"
                )
            touched = sorted(set(modules or ()) & set(affected.get("modules") or []))
            if drawing_id is not None and drawing_id in (affected.get("drawings") or []):
                return f"图纸 {drawing_id} 受影响，必须升版重钉"
            if touched:
                return f"这些模块受影响：{touched}（本图引用了它们）"
            return None
        return None
    # major：除已完工图纸外全挡。
    if point in ("drawing_register", "dispatch_request") and drawing_closed:
        return None
    return "major 判定：未完工制品必须重钉/重确认，阻塞点一律不放行"


def _gate_of(
    decision: Mapping[str, Any],
    point: str,
    allowed: bool,
    *,
    grant: Mapping[str, Any] | None,
    drawing_closed: bool,
    wanted: Iterable[str],
) -> dict[str, Any] | None:
    """「这一点是被什么放行的」：与 ``_point_hold`` 同一份判定，只负责贴标签。

    ``kind=grant`` 时带上 ``grant_id`` / 授权来源（``capability_ref``）/ 到期，
    并显式带上当时的 ``impact`` 等级——授权放行不等于「影响面为 none」。
    """
    state = decision["state"]
    if state.get("bootstrap"):
        return {"kind": "bootstrap"}
    level = state["level"]
    if level == "none":
        return {"kind": "none", "impact": "none"}
    if not allowed:
        return None
    for channel in ("②", "③"):
        if _channel_available(decision, channel):
            return {"kind": "channel", "channel": channel, "impact": level}
    if point == "milestone_confirm" and _channel_available(decision, "①"):
        return {"kind": "channel", "channel": "①", "impact": level}
    if grant is not None:
        scope = grant.get("scope") if isinstance(grant.get("scope"), dict) else {}
        hit = sorted(set(wanted) & set(scope.get("milestones") or []))
        return {
            "kind": "grant",
            "impact": level,
            "grant_id": grant.get("grant_id"),
            "task": grant.get("task"),
            "owner": grant.get("owner"),
            "source": grant.get("capability_ref"),
            "expires_at": grant.get("expires_at"),
            "milestones": hit,
        }
    if point in ("drawing_register", "dispatch_request") and drawing_closed:
        return {"kind": "closed", "impact": level}
    return {"kind": "impact", "impact": level}


def point_verdict(
    root: str | Path,
    point: str,
    *,
    events: Iterable[Mapping[str, Any]] | None = None,
    prd_id: str = _DEFAULT_PRD,
    prd_rev: int | None = None,
    arch_id: str = _DEFAULT_ARCH,
    arch_rev: int | None = None,
    modules: Iterable[str] | None = (),
    drawing_id: str | None = None,
    drawing_closed: bool = False,
    milestone: str | None = None,
    milestones: Iterable[str] | None = None,
    task: str | None = None,
    now: str | None = None,
) -> dict[str, Any]:
    """一个阻塞点的**唯一**判定：``hold``（findings）+ ``gate``（被什么放行）。

    ``check_hold`` 只是它的 ``["hold"]``；里程碑确认需要把「授权命中」这件事实
    留痕（``gate.kind == "grant"``），所以判定与展示从同一个函数派生，不各写一套。
    """
    if point not in POINTS:
        raise ValueError(f"未知阻塞点：{point}（闭集 {list(POINTS)}）")
    if events is None:
        from .ledger_store import Ledger as _Ledger
        # 只验 seq 的读取面会让篡改过的 arch.registered 抹掉生效点：这里用验证过的读取面。
        events = list(_Ledger(root).verified_events())
    wanted = _milestone_context(milestone, milestones)
    if adoption_seq(events) is None:
        return {"hold": [], "gate": {"kind": "bootstrap"}, "grant": None,
                "level": None, "milestones": wanted}
    decision = evaluate_state(
        root, events, prd_id=prd_id, prd_rev=prd_rev,
        arch_id=arch_id, arch_rev=arch_rev, now=now,
    )
    if decision is None:
        return {
            "hold": [finding("E_IMPACT_HOLD", "/",
                             "拿不到当前 (prd, arch) 对：影响面无法判定，按阻塞处理")],
            "gate": None, "grant": None, "level": None, "milestones": wanted,
        }
    why = _point_hold(
        decision, point, modules=modules, drawing_id=drawing_id,
        drawing_closed=drawing_closed, milestone=milestone, milestones=wanted,
        task=task,
    )
    level = decision["state"]["level"]
    grant = None
    if why is None and level != "none" and not decision["state"].get("bootstrap"):
        grant = grant_allows(
            decision["grants"], task=task, drawing_id=drawing_id,
            milestone=milestone, milestones=wanted,
        )
    gate = _gate_of(
        decision, point, why is None, grant=grant,
        drawing_closed=drawing_closed, wanted=wanted,
    )
    hold: list[dict[str, str]] = []
    if why is not None:
        hold.append(finding(
            "E_IMPACT_HOLD", f"/{point}",
            f"{pair_key(decision['pair'])} 的影响面是 {level}：{why}",
        ))
        if point == "milestone_confirm":
            # 有授权但没命中：与「没有授权」分开报，否则操作员会去重写一条已有的授权。
            hold.extend(_grant_miss_findings(
                root, wanted=wanted, task=task, drawing_id=drawing_id, now=now,
            ))
        else:
            # 被挡住时把「授权为什么用不了」（过期/坏形状/缺时钟）一并报出：
            # 它只解释这次 hold，不放行任何东西。
            hold.extend(decision["grant_findings"])
    return {"hold": hold, "gate": gate, "grant": grant, "level": level,
            "milestones": wanted}


def check_hold(
    root: str | Path,
    point: str,
    *,
    events: Iterable[Mapping[str, Any]] | None = None,
    prd_id: str = _DEFAULT_PRD,
    prd_rev: int | None = None,
    arch_id: str = _DEFAULT_ARCH,
    arch_rev: int | None = None,
    modules: Iterable[str] | None = (),
    drawing_id: str | None = None,
    drawing_closed: bool = False,
    milestone: str | None = None,
    milestones: Iterable[str] | None = None,
    task: str | None = None,
    now: str | None = None,
) -> list[dict[str, str]]:
    """阻塞点判定：返回 ``E_IMPACT_HOLD``（block）或空列表。

    - 生效点之前（没有任何 ``@3`` 事件）整段不判；
    - ``none`` 不挡；``minor`` 只挡受影响集合（``milestone_confirm`` 除外：
      确认是对新对的合法响应）；``major`` 全挡（已完工图纸豁免）；
    - 四条通道与 ``impact status`` 同源（:func:`evaluate_state`）；
    - ``milestones`` 是里程碑上下文（``milestone_confirm`` 传被确认 plan 里的 id），
      通道④只放行 ``scope.milestones`` 与它相交的授权；
    - ``modules=None`` 表示"读不到本图的模块集合"：minor 且受影响集合非空时按挡住处理。
    """
    return point_verdict(
        root, point, events=events, prd_id=prd_id, prd_rev=prd_rev,
        arch_id=arch_id, arch_rev=arch_rev, modules=modules,
        drawing_id=drawing_id, drawing_closed=drawing_closed,
        milestone=milestone, milestones=milestones, task=task, now=now,
    )["hold"]



def closed_drawings(events: Iterable[Mapping[str, Any]] | None) -> set[str]:
    """已完工图纸：有 ``drawing.closed`` 且其后没有 ``drawing.reopened``。"""
    state: dict[str, bool] = {}
    for event in events or ():
        if not isinstance(event, Mapping):
            continue
        payload = event.get("payload") if isinstance(event.get("payload"), Mapping) else {}
        drawing_id = payload.get("drawing_id") if isinstance(payload, Mapping) else None
        if not isinstance(drawing_id, str):
            continue
        if event.get("type") == "drawing.closed":
            state[drawing_id] = True
        elif event.get("type") == "drawing.reopened":
            state[drawing_id] = False
    return {drawing_id for drawing_id, closed in state.items() if closed}


# --------------------------------------------------------------------------- #
# 已完工图纸的复验债务
# --------------------------------------------------------------------------- #

def load_debt(root: str | Path) -> dict[str, Any]:
    try:
        data = json.loads((Path(root) / DEBT_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return {"schema": DEBT_SCHEMA, "items": []}
    return data if isinstance(data, dict) else {"schema": DEBT_SCHEMA, "items": []}


def exempted_drawings(
    record: Mapping[str, Any], drawings: Mapping[str, Iterable[str]],
    closed: Iterable[str],
) -> list[str]:
    """受影响但已完工（被豁免）的图纸：豁免不等于免检，必须记复验债务。"""
    affected = record.get("affected") if isinstance(record.get("affected"), dict) else {}
    closed_set = set(closed)
    hit = set(affected.get("drawings") or [])
    for drawing_id, modules in drawings.items():
        if set(modules) & set(affected.get("modules") or []):
            hit.add(drawing_id)
    return sorted(hit & closed_set)


def debt_findings(
    root: str | Path, *, exempted: Iterable[str], drawings: Mapping[str, Iterable[str]],
    record: Mapping[str, Any]
) -> list[dict[str, str]]:
    """豁免的图纸必须有 owner + 到期的复验债务条目。"""
    document = load_debt(root)
    items = document.get("items") if isinstance(document.get("items"), list) else []
    known = {
        item.get("drawing_id"): item for item in items if isinstance(item, dict)
    }
    findings: list[dict[str, str]] = []
    for drawing_id in exempted:
        item = known.get(drawing_id)
        if item is None:
            findings.append(finding(
                "E_IMPACT_DEBT_MISSING", "/items",
                f"{drawing_id} 受影响但已完工（豁免），必须在 "
                f"{DEBT_PATH.as_posix()} 记一条 owner + 到期的复验债务",
            ))
            continue
        problems = [key for key in ("owner", "due", "reason")
                   if not isinstance(item.get(key), str) or not item[key].strip()]
        if problems:
            findings.append(finding(
                "E_IMPACT_DEBT_MISSING", "/items",
                f"{drawing_id} 的复验债务缺 {problems}",
            ))
    del record, drawings
    return findings


# --------------------------------------------------------------------------- #
# 四条解除通道与只读状态
# --------------------------------------------------------------------------- #

def channel_states(
    root: str | Path,
    events: Iterable[Mapping[str, Any]] | None,
    *,
    prd_id: str = _DEFAULT_PRD,
    arch_id: str = _DEFAULT_ARCH,
    held: Mapping[str, Any] | None = None,
    now: str | None = None,
) -> list[dict[str, Any]]:
    """四条合法解除通道各自是否成立（可查询；不放行未经记录的口头豁免）。

    与 :func:`check_hold` 同源：两者都从 :func:`evaluate_state` 取通道表。通道
    「可用」表示它确实能放行它负责的那一项（① 里程碑确认；②/③ 四个点；④ 授权项）。
    """
    decision = evaluate_state(
        root, events, prd_id=prd_id, arch_id=arch_id, held=held, now=now
    )
    if decision is None:
        return [
            {"id": channel, "available": False, "detail": "账本没有可判定的 (prd, arch) 对"}
            for channel in ("①", "②", "③", "④")
        ]
    return decision["channels"]


def status(root: str | Path, *, now: str | None = None) -> dict[str, Any]:
    """只读状态：当前对、等级、受影响集合、已走通道、是否 hold。"""
    from .ledger_store import Ledger as _Ledger

    events = list(_Ledger(root).verified_events())
    adoption = adoption_seq(events)
    prd_rev = latest_prd_rev(events)
    arch_rev = latest_arch_rev(events)
    document: dict[str, Any] = {
        "adoption_seq": adoption,
        "pair": None,
        "level": None,
        "bootstrap": False,
        "affected": {key: [] for key in AFFECTED_KEYS},
        "hold": False,
        "record": None,
        "channels": [],
        "grants": [],
        "findings": [],
    }
    if prd_rev is None or arch_rev is None:
        document["findings"] = [finding("E_IMPACT_MISSING", "/level",
                                        "账本没有 (prd, arch) 对可判定")]
        return document
    if adoption is None:
        # 生效点之前：规则还没开始生效，这个对不判 hold（legacy）。
        document["pair"] = pair(_DEFAULT_PRD, prd_rev, _DEFAULT_ARCH, arch_rev)
        document["level"] = None
        document["note"] = "生效点之前（账本里还没有 @3 的 arch.registered）：影响面规则不判"
        return document
    decision = evaluate_state(root, events, now=now)
    assert decision is not None           # prd_rev/arch_rev 已判过非空
    value, state = decision["pair"], decision["state"]
    record = state.get("record") if isinstance(state.get("record"), dict) else {}
    affected = record.get("affected") if isinstance(record.get("affected"), dict) else {}
    document.update({
        "pair": value,
        "level": state["level"],
        "bootstrap": state["bootstrap"],
        "affected": {key: list(affected.get(key) or []) for key in AFFECTED_KEYS},
        "hold": state["level"] in ("minor", "major") and not state["bootstrap"],
        "record": state.get("path"),
        "channels": decision["channels"],
        "grants": [
            {"grant_id": grant.get("grant_id"), "task": grant.get("task"),
             "scope": grant.get("scope"), "expires_at": grant.get("expires_at")}
            for grant in decision["grants"]
        ],
        "findings": list(state.get("problems") or state.get("findings") or [])
        + list(decision["grant_findings"]),
    })
    return document


def make_record(
    *,
    value: Mapping[str, Any],
    level: str,
    affected: Mapping[str, Any],
    diff: Mapping[str, Any],
    summary: str,
    rationale: str,
    decided_by: str,
    at: str,
    capability_ref: str | None = None,
    revision: int = 1,
    bootstrap: bool = False,
    revert_of: int | None = None,
    verified_content: bool = True,
) -> dict[str, Any]:
    """构造一条记录（集合排序去重，diff 摘要由本函数算，不手写）。"""
    record: dict[str, Any] = {
        "schema": SCHEMA,
        "pair": dict(value),
        "level": level,
        "affected": {
            key: sorted(set(affected.get(key) or [])) for key in AFFECTED_KEYS
        },
        "evidence": {
            "diff_sha256": diff_digest(diff),
            "summary": summary,
            "diff": dict(diff),
            "verified_content": verified_content,
        },
        "rationale": rationale,
        "decided_by": decided_by,
        "at": at,
        "revision": revision,
    }
    if capability_ref is not None:
        record["capability_ref"] = capability_ref
    if bootstrap:
        record["bootstrap"] = True
    if revert_of is not None:
        record["revert_of"] = revert_of
    return record
