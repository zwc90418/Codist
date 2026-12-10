"""里程碑划分：agent 写提案，校验器写产物，确认落账。

契约与图纸同构：提案是 markdown 加一个 `codist-milestones` 机器块，校验器独占写
``docs/plan.milestones.json``。划分是图纸的输入，没确认就不该出图。

``plan-milestones@2``（M4.2 / REQ-91 / REQ-99）在 ``@1`` 之上加两块：

- ``arch{id,rev,hash}``：里程碑必须引用**已注册且已签字**的 ARCH，pin 的 hash 必须等于
  该 revision 的 ``arch_hash``，且必须是最新已注册 revision；当前对存在未解除的
  影响面 hold 时一律拒绝确认。
- ``scale_hint``：用户给的平均进度 X% 或目标个数，只用来**推导里程碑个数**，
  X% 不是每个里程碑的硬指标。

``codist-milestones@1`` 的草案仍可 ``check``（只读兼容），但 ``confirm`` 只接受 ``@2``：
引入新门的那一轮不许拿旧契约混过去（fail-closed）。

**上游 pin 只认账本里已注册的那一版**（REQ-114 / AC-138）：

- ``check`` 只读，但**必须读账本**：计划钉的 ``prd{id,rev,hash}`` 要与
  ``prd.registered`` 里那一版逐字一致；账本读不到时按不可证拒，不回退工作稿；
- Markdown 工作稿只用于提出新版本：它与自己引用的已注册版本不一致即拒；
- ARCH 的 ``arch.registered`` payload 里的 ``prd`` pin 与 PRD 账本、与计划逐对核对，
  三方任一侧不一致或缺失即拒（不是取其中之一了事）；
- 计划只核「它自己引用的那一版」：钉的版本必须在账本里注册过，且工作稿必须就是
  那一版（同 revision、同 hash）。历史图纸钉住的旧版本按 REQ-37 原样有效，
  不因 PRD 升版要求重钉——那是图纸侧的门，不在本模块。
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

from . import arch_impact, arch_snapshot, doc_facts, drawing_archive, ledger_store, ledger_time_view, plan_inputs, registration_transaction, review_model, supervisor_queue
from .arch_schema import CONFIRM_BY
from .canonical import canonical_bytes, content_hash, prd_hash, sha256_hex
from .ledger_store import Ledger, LedgerBusy, LedgerError
from .plan_model import PLAN_SCHEMA as PLAN_SCHEMA
from .prd_parse import parse_document as parse_prd

SCHEMA = doc_facts.MILESTONES_SCHEMA
#: 只读兼容的历史草案 schema：``check`` 收，``confirm`` 不收。
LEGACY_SCHEMAS = frozenset({"codist/milestones@1"})
FENCE = doc_facts.MILESTONE_FENCE
#: 只读兼容的历史产物 schema。
PLAN_LEGACY_SCHEMAS = frozenset({"codist/plan-milestones@1"})
PLAN_PATH = Path("docs") / "plan.milestones.json"
MILESTONE_ID = r"M\d{1,2}[A-Z]?"
TOP_REQUIRED = ("schema", "prd", "milestones")
MILESTONE_REQUIRED = ("id", "title", "after", "from_state", "to_state", "req_refs")
MILESTONE_KEYS = frozenset(MILESTONE_REQUIRED) | {"status"}
ARCH_KEYS = ("id", "rev", "hash")
SCALE_MODES = ("percent", "target_count", "na")
SCALE_KEYS = frozenset({"mode", "percent", "base", "target", "derived_count", "rationale"})
SCALE_BASE = "req_ac_count"

#: 每个码都必须带可执行的下一步（同 ``codist.codes`` 的约定）。
CODES: dict[str, str] = {
    "E_MS_BLOCK_MISSING": "在正文后加恰好一个 ```codist-milestones 围栏，围栏内放 JSON 对象",
    "E_MS_BLOCK_DUPLICATE": "删掉多余围栏，只保留一个",
    "E_MS_NOT_JSON": "按 JSON 语法修正：去掉注释与尾逗号，检查引号配对",
    "E_MS_SCHEMA_UNKNOWN": '把 schema 改成 "codist/milestones@2"（或对 @1 只做 check）',
    "E_MS_FIELD_MISSING": "按 path 指向的位置补上该字段",
    "E_MS_FIELD_UNKNOWN": "删掉未定义字段，或改成正确字段名",
    "E_MS_ID_FORMAT": "里程碑 id 改成 M1 / M12 形式",
    "E_MS_ID_DUPLICATE": "给重复的里程碑换一个 id，并同步 after 里的引用",
    "E_MS_EMPTY": "里程碑不能是空数组：至少一个，且每个至少覆盖一条 REQ",
    "E_MS_AFTER_UNKNOWN": "after 里只能写已声明的里程碑 id",
    "E_MS_AFTER_SELF": "after 不能指向自己",
    "E_MS_AFTER_CYCLE": "删掉一条 after 打破环，里程碑也是有先后顺序的",
    "E_MS_REQ_UNKNOWN": "req_refs 里只能写 PRD 里存在的 REQ-xx",
    "E_MS_REQ_ORPHAN": "PRD 里有需求没有归属：把它加进某个里程碑的 req_refs",
    "E_MS_REQ_DUP": "一条 REQ 只能归属一个里程碑：从多余的那个里删掉",
    "E_MS_STATE_MISSING": "from_state / to_state 各写一句：这一版从什么状态到什么状态",
    "E_MS_PRD_MISMATCH": "prd 的 id / rev / hash 必须与已注册的 PRD 一致",
    "E_MS_SCHEMA_NOT_REGISTERABLE": (
        'confirm 只接受 "codist/milestones@2"：补 arch 与 scale_hint 后重跑'
    ),
    "E_MS_ARCH_MISSING": '补 arch{"id","rev","hash"}，指向已注册且已签字的 ARCH',
    "E_MS_ARCH_UNKNOWN": "先 arch register 该 (arch_id, revision)，或把 arch.rev 改成已注册版本",
    "E_MS_ARCH_HASH": "arch.hash 必须等于该 revision 的 arch_hash（从 arch/REGISTRY.json 复制）",
    "E_MS_ARCH_STALE": "该 ARCH 已升版：把 arch.rev/hash 重钉到最新已注册 revision 并重新确认",
    "E_MS_ARCH_HOLD": "当前 (prd, arch) 对有未解除的影响面 hold：走四条通道之一再确认",
    "E_MS_SCALE_MISSING": "补 scale_hint{mode,derived_count,rationale}（X% 或目标个数）",
    "E_MS_SCALE_SHAPE": (
        '按 §2.2 修：percent 模式要 percent(1..100)+base:"req_ac_count"；'
        "target_count 模式要 target；na 模式只写 rationale"
    ),
    "E_MS_SCALE_MISMATCH": "derived_count 必须由提示值推导得出，且等于实际里程碑个数",
}


def _finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message, "fix": CODES[code]}


def _arch_finding(code: str, path: str, message: str) -> dict[str, str]:
    """ARCH 侧的码（``E_ARCH_CONFIRMATION_*``）归图纸码表 §8.19，fix 从那里取。"""
    from .drawing_codes import DRAWING_CODES

    spec = DRAWING_CODES.get(code)
    return {"code": code, "severity": "block", "path": path, "message": message,
            "fix": spec.fix if spec is not None else "按 docs/DRAWING-CODES.md §8.19 修"}


def parse_document(text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """解析 ``codist-milestones`` 围栏（唯一实现与诊断在 :mod:`codist.doc_facts`）。"""
    return doc_facts.parse_milestones(text)


def _require(item: dict[str, Any], keys: tuple[str, ...], path: str) -> list[dict[str, str]]:
    return [
        _finding("E_MS_FIELD_MISSING", f"{path}/{key}", f"缺少字段 {key}")
        for key in keys
        if key not in item
    ]


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


# --------------------------------------------------------------------------- #
# 规模提示（REQ-99 / AC-121）
# --------------------------------------------------------------------------- #

def derive_count(scale_hint: dict[str, Any]) -> int | None:
    """由提示值推导里程碑个数：percent → ceil(100/percent)；target_count → target。"""
    mode = scale_hint.get("mode")
    if mode == "percent":
        percent = scale_hint.get("percent")
        if not isinstance(percent, (int, float)) or isinstance(percent, bool):
            return None
        if not 0 < percent <= 100:
            return None
        return max(1, math.ceil(100 / percent))
    if mode == "target_count":
        target = scale_hint.get("target")
        if not _is_int(target) or target < 1:
            return None
        return target
    return None


def check_scale(block: dict[str, Any], milestone_count: int) -> list[dict[str, str]]:
    """``scale_hint`` 形状 + 推导一致；**不**要求每个里程碑都正好 X%。"""
    findings: list[dict[str, str]] = []
    hint = block.get("scale_hint")
    if hint is None:
        return [_finding("E_MS_SCALE_MISSING", "/scale_hint",
                         "缺 scale_hint：至少写 mode 与 derived_count，并说明推导依据")]
    if not isinstance(hint, dict):
        return [_finding("E_MS_SCALE_SHAPE", "/scale_hint", "scale_hint 必须是对象")]
    extra = sorted(set(hint) - SCALE_KEYS)
    missing = sorted({"mode", "derived_count", "rationale"} - set(hint))
    if extra or missing:
        findings.append(_finding("E_MS_SCALE_SHAPE", "/scale_hint",
                                 f"字段不匹配：缺 {missing}，多 {extra}"))
    mode = hint.get("mode")
    if mode not in SCALE_MODES:
        findings.append(_finding("E_MS_SCALE_SHAPE", "/scale_hint/mode",
                                 f"mode 必须是 {list(SCALE_MODES)} 之一"))
    derived = hint.get("derived_count")
    if not _is_int(derived) or derived < 1:
        findings.append(_finding("E_MS_SCALE_SHAPE", "/scale_hint/derived_count",
                                 "derived_count 必须是正整数"))
    if not isinstance(hint.get("rationale"), str) or not hint["rationale"].strip():
        findings.append(_finding("E_MS_SCALE_SHAPE", "/scale_hint/rationale",
                                 "rationale 必须是非空字符串：写清推导依据"))
    if mode == "percent":
        if hint.get("base") != SCALE_BASE:
            findings.append(_finding("E_MS_SCALE_SHAPE", "/scale_hint/base",
                                     f'percent 模式的 base 必须是 "{SCALE_BASE}"'))
        percent = hint.get("percent")
        if not isinstance(percent, (int, float)) or isinstance(percent, bool) or not 0 < percent <= 100:
            findings.append(_finding("E_MS_SCALE_SHAPE", "/scale_hint/percent",
                                     "percent 必须是 (0,100] 的数字"))
        if "target" in hint:
            findings.append(_finding("E_MS_SCALE_SHAPE", "/scale_hint/target",
                                     "percent 模式不要写 target"))
    elif mode == "target_count":
        target = hint.get("target")
        if not _is_int(target) or target < 1:
            findings.append(_finding("E_MS_SCALE_SHAPE", "/scale_hint/target",
                                     "target_count 模式必须写正整数 target"))
        for key in ("percent", "base"):
            if key in hint:
                findings.append(_finding("E_MS_SCALE_SHAPE", f"/scale_hint/{key}",
                                         f"target_count 模式不要写 {key}"))
    elif mode == "na":
        for key in ("percent", "base", "target"):
            if key in hint:
                findings.append(_finding("E_MS_SCALE_SHAPE", f"/scale_hint/{key}",
                                         f"na 模式不要写 {key}"))
    expected = derive_count(hint)
    if expected is not None and _is_int(derived) and derived != expected:
        findings.append(_finding(
            "E_MS_SCALE_MISMATCH", "/scale_hint/derived_count",
            f"derived_count={derived} 与提示值推导出的 {expected} 不一致",
        ))
    if _is_int(derived) and derived != milestone_count:
        findings.append(_finding(
            "E_MS_SCALE_MISMATCH", "/scale_hint/derived_count",
            f"derived_count={derived} 与实际里程碑个数 {milestone_count} 不一致",
        ))
    return findings


# --------------------------------------------------------------------------- #
# 结构与 ARCH 引用
# --------------------------------------------------------------------------- #

def validate(
    block: dict[str, Any], requirements: list[str], *, registering: bool = False
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    schema = block.get("schema")
    if schema == SCHEMA:
        findings.extend(_require(block, TOP_REQUIRED + ("arch", "scale_hint"), ""))
    elif schema in LEGACY_SCHEMAS:
        if registering:
            findings.append(_finding(
                "E_MS_SCHEMA_NOT_REGISTERABLE", "/schema",
                f"confirm 必须 {SCHEMA}；{schema} 只能 check（补齐 arch 与 scale_hint）",
            ))
        findings.extend(_require(block, TOP_REQUIRED, ""))
    else:
        findings.append(_finding("E_MS_SCHEMA_UNKNOWN", "/schema",
                                 f"schema 必须是 {SCHEMA}"))
        findings.extend(_require(block, TOP_REQUIRED, ""))
    if schema == SCHEMA:
        findings.extend(_check_arch_shape(block))
    milestones = block.get("milestones")
    if not isinstance(milestones, list):
        findings.append(_finding("E_MS_FIELD_MISSING", "/milestones", "milestones 必须是数组"))
        return findings
    if not milestones:
        findings.append(_finding("E_MS_EMPTY", "/milestones", "至少一个里程碑"))
        return findings

    known = {req for req in requirements}
    ids: list[str] = []
    owner: dict[str, str] = {}
    for index, item in enumerate(milestones):
        path = f"/milestones/{index}"
        if not isinstance(item, dict):
            findings.append(_finding("E_MS_FIELD_MISSING", path, "里程碑必须是对象"))
            continue
        findings.extend(_require(item, MILESTONE_REQUIRED, path))
        for key in item:
            if key not in MILESTONE_KEYS:
                findings.append(_finding("E_MS_FIELD_UNKNOWN", f"{path}/{key}", f"未定义字段 {key}"))
        mid = item.get("id")
        if isinstance(mid, str):
            if not re.fullmatch(MILESTONE_ID, mid):
                findings.append(_finding("E_MS_ID_FORMAT", f"{path}/id", f"id 不合法：{mid}"))
            if mid in ids:
                findings.append(_finding("E_MS_ID_DUPLICATE", f"{path}/id", f"id 重复：{mid}"))
            ids.append(mid)
        for key in ("title", "from_state", "to_state"):
            value = item.get(key)
            if not isinstance(value, str) or not value.strip():
                findings.append(_finding("E_MS_STATE_MISSING", f"{path}/{key}", f"{key} 不能为空"))
        refs = item.get("req_refs")
        if isinstance(refs, list):
            if not refs:
                findings.append(_finding("E_MS_EMPTY", f"{path}/req_refs", "至少覆盖一条 REQ"))
            for req in refs:
                if req not in known:
                    findings.append(
                        _finding("E_MS_REQ_UNKNOWN", f"{path}/req_refs", f"{req} 不在 PRD 里")
                    )
                    continue
                if req in owner and owner[req] != mid:
                    findings.append(
                        _finding("E_MS_REQ_DUP", f"{path}/req_refs", f"{req} 同时归属 {owner[req]} 与 {mid}")
                    )
                owner.setdefault(req, str(mid))
        after = item.get("after")
        if isinstance(after, list):
            for target in after:
                if target == mid:
                    findings.append(_finding("E_MS_AFTER_SELF", f"{path}/after", "after 指向自己"))
                elif target not in ids and target not in [m.get("id") for m in milestones if isinstance(m, dict)]:
                    findings.append(
                        _finding("E_MS_AFTER_UNKNOWN", f"{path}/after", f"{target} 不是已声明的里程碑")
                    )

    findings.extend(_check_cycles(milestones, findings))
    for req in requirements:
        if req not in owner:
            findings.append(_finding("E_MS_REQ_ORPHAN", "/milestones", f"{req} 没有归属到任何里程碑"))
    if schema == SCHEMA:
        findings.extend(check_scale(block, len(milestones)))
    return findings


def _check_arch_shape(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    arch = block.get("arch")
    if not isinstance(arch, dict):
        return [_finding("E_MS_ARCH_MISSING", "/arch", "arch 必须是 {id,rev,hash}")]
    extra = sorted(set(arch) - set(ARCH_KEYS))
    missing = [key for key in ARCH_KEYS if key not in arch]
    if extra or missing:
        findings.append(_finding("E_MS_ARCH_MISSING", "/arch",
                                 f"arch 只允许 {list(ARCH_KEYS)}：缺 {missing}，多 {extra}"))
    if not isinstance(arch.get("id"), str) or not re.fullmatch(r"ARCH-\d{4}", str(arch.get("id"))):
        findings.append(_finding("E_MS_ARCH_MISSING", "/arch/id", "arch.id 必须是 ARCH-0001 形式"))
    if not _is_int(arch.get("rev")) or arch.get("rev", 0) < 1:
        findings.append(_finding("E_MS_ARCH_MISSING", "/arch/rev", "arch.rev 必须是正整数"))
    digest = arch.get("hash")
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        findings.append(_finding("E_MS_ARCH_MISSING", "/arch/hash",
                                 "arch.hash 必须是 64 位小写十六进制"))
    return findings


def _plan_milestone_ids(block: dict[str, Any]) -> list[str]:
    """被确认 plan 里声明的里程碑 id（排序去重）：里程碑确认一次覆盖整份 plan。"""
    items = block.get("milestones") if isinstance(block, dict) else None
    ids: set[str] = set()
    for item in items or []:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            ids.add(item["id"])
    return sorted(ids)


def arch_gate(
    block: dict[str, Any],
    root: str | Path = ".",
    events: list[dict[str, Any]] | None = None,
    *,
    now: str | None = None,
    milestones: list[str] | None = None,
) -> list[dict[str, str]]:
    """确认门（REQ-91 / AC-110）：已注册、已签字、hash 最新、无未解除 hold。

    兼容旧的 ``findings`` 返回面；需要「被什么放行」的留痕时用
    :func:`arch_gate_report`（两者同一份判定）。
    """
    findings, _gate = arch_gate_report(
        block, root, events, now=now, milestones=milestones
    )
    return findings


def arch_gate_report(
    block: dict[str, Any],
    root: str | Path = ".",
    events: list[dict[str, Any]] | None = None,
    *,
    now: str | None = None,
    milestones: list[str] | None = None,
) -> tuple[list[dict[str, str]], dict[str, Any] | None]:
    """确认门 + 放行来源：``(findings, gate)``。

    ``gate.kind == "grant"`` 表示影响面 hold 是被操作员授权（通道④）放行的，带
    ``grant_id`` / 授权来源（``capability_ref``）/ 到期；它不是「影响面为 none」。
    里程碑上下文取自**被确认的 plan**：``milestones`` 显式给时用它，否则取
    ``block["milestones"][].id``。
    """
    findings: list[dict[str, str]] = []
    arch = block.get("arch")
    if not isinstance(arch, dict):
        return [_finding("E_MS_ARCH_MISSING", "/arch", "arch 必须是 {id,rev,hash}")], None
    arch_id, revision = arch.get("id"), arch.get("rev")
    if not isinstance(arch_id, str) or not _is_int(revision):
        return [_finding("E_MS_ARCH_MISSING", "/arch", "arch 必须写全 id 与 rev")], None
    if events is None:
        from .ledger_store import Ledger as _Ledger
        events = list(_Ledger(root).verified_events())
    registered = arch_impact.registered_arch(events, arch_id)
    payload = registered.get(revision)
    if payload is None:
        findings.append(_finding(
            "E_MS_ARCH_UNKNOWN", "/arch/rev",
            f"账本没有 {arch_id} rev{revision} 的 arch.registered；先 arch register",
        ))
        return findings, None
    if payload.get("arch_hash") != arch.get("hash"):
        findings.append(_finding(
            "E_MS_ARCH_HASH", "/arch/hash",
            f"arch_hash={payload.get('arch_hash')} 与计划里的 {arch.get('hash')} 不符",
        ))
    findings.extend(arch_snapshot.pinned_mode_findings(root, payload))
    latest = max(registered)
    if revision < latest:
        findings.append(_finding(
            "E_MS_ARCH_STALE", "/arch/rev",
            f"{arch_id} 已注册到 rev{latest}；确认必须钉最新（当前 rev{revision}）",
        ))
    confirmation = payload.get("confirmation")
    if not isinstance(confirmation, dict) or confirmation.get("by") not in CONFIRM_BY:
        findings.append(_arch_finding(
            "E_ARCH_CONFIRMATION_MISSING", "/arch/confirmation",
            f"引用的 {arch_id} rev{revision} 没有有效签字；先补 confirmation 并重新 arch register",
        ))
    elif confirmation.get("by") == "supervisor" and (
        not str(confirmation.get("capability_ref") or "").strip()
        or not str(confirmation.get("reason") or "").strip()
    ):
        findings.append(_arch_finding(
            "E_ARCH_CONFIRMATION_SOURCE", "/arch/confirmation",
            "supervisor 代签必须带 capability_ref 与非空理由",
        ))
    prd = block.get("prd") if isinstance(block.get("prd"), dict) else {}
    target_milestones = list(milestones) if milestones is not None else _plan_milestone_ids(block)
    gate_args: dict[str, Any] = {
        "events": events,
        "prd_id": str(prd.get("id") or arch_impact.pair()["prd_id"]),
        "prd_rev": prd.get("rev") if _is_int(prd.get("rev")) else None,
        "arch_id": arch_id,
        "arch_rev": revision,
        "milestones": target_milestones,
        "now": now,
    }
    hold = arch_impact.check_hold(root, "milestone_confirm", **gate_args)
    for item in hold:
        findings.append(_finding("E_MS_ARCH_HOLD", "/arch", item["message"]))
    gate: dict[str, Any] | None = None
    if not hold:
        # hold 已经放行：再从**同一份判定**取「被什么放行」的标签（point_verdict 与
        # check_hold 共用 _point_hold，不各写一套规则）。
        gate = arch_impact.point_verdict(root, "milestone_confirm", **gate_args)["gate"]
    return findings, gate



# --------------------------------------------------------------------------- #
# 上游 pin：只认账本里已注册的那一版（REQ-114 / AC-138）
# --------------------------------------------------------------------------- #

def registered_prd(
    events: list[dict[str, Any]], prd_id: str
) -> dict[int, dict[str, Any]]:
    """账本里该 PRD 的 ``{revision: payload}``；同一版本以最后一条为准。

    **上游事实只认这里**：计划里的 ``prd{id,rev,hash}`` 是「它自己引用的那一版」，
    能不能成立由账本回答（REQ-114）。工作稿只用于提出新版本。
    """
    registered: dict[int, dict[str, Any]] = {}
    for event in events:
        if not isinstance(event, dict) or event.get("type") != "prd.registered":
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict) or payload.get("prd_id") != prd_id:
            continue
        revision = payload.get("revision")
        if _is_int(revision):
            registered[revision] = payload
    return registered


def upstream_pin_findings(
    block: dict[str, Any],
    prd_block: dict[str, Any],
    events: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """计划 / PRD 账本 / ARCH 账本三方 pin 逐对核对（AC-138 c1/c2/c5/c6）。

    - 计划钉的版本在账本里找不到、或 hash 与账本不符 → 拒（c5：读账本里的 pin）；
    - PRD 工作稿与它引用的已注册版本不一致 → 拒（c2：工作稿只能用于提出新版本）；
    - ARCH 注册事件里的 ``prd`` pin 与 PRD 账本不一致 → 拒（c6：不是取其中之一了事）；
    - 任一侧读不到（无注册 / ARCH 事件没有 prd pin）→ 按不可证拒，**不回退工作稿**。
    """
    pin = block.get("prd") if isinstance(block.get("prd"), dict) else {}
    prd_id, revision, digest = pin.get("id"), pin.get("rev"), pin.get("hash")
    if not isinstance(prd_id, str) or not _is_int(revision):
        return []  # 形状错误由 validate() 报，这里不重复
    registered = registered_prd(events, prd_id)
    if not registered:
        return [_finding(
            "E_MS_PRD_MISMATCH", "/prd",
            f"账本里没有 {prd_id} 的任何 prd.registered：上游不可证，"
            "不得把 PRD 工作稿当成已注册事实（先 {python} -m codist.prd register）",
        )]
    payload = registered.get(revision)
    if payload is None:
        return [_finding(
            "E_MS_PRD_MISMATCH", "/prd/rev",
            f"{prd_id} rev{revision} 不在账本已注册版本 {sorted(registered)} 里："
            "计划只能钉已注册的那一版",
        )]
    recorded = payload.get("prd_hash")
    findings: list[dict[str, str]] = []
    if recorded != digest:
        findings.append(_finding(
            "E_MS_PRD_MISMATCH", "/prd/hash",
            f"计划钉的 prd.hash={digest} 与账本 prd.registered rev{revision} 的 "
            f"prd_hash={recorded} 不一致",
        ))
    findings.extend(_working_draft_findings(prd_block, prd_id, revision, recorded))
    findings.extend(_arch_pin_findings(block, events, prd_id, revision, recorded))
    return findings


def _working_draft_findings(
    prd_block: dict[str, Any], prd_id: str, revision: int, recorded: Any
) -> list[dict[str, str]]:
    """工作稿只用于提出新版本：与它引用的已注册版本逐字不一致即拒（B5 / c2）。"""
    if not isinstance(prd_block, dict) or not prd_block:
        return []  # 读不到工作稿已由 ``_prd_context`` 报，不重复
    draft_revision = prd_block.get("revision")
    if draft_revision != revision:
        return [_finding(
            "E_MS_PRD_MISMATCH", "/prd/rev",
            f"PRD 工作稿是 {prd_id} rev{draft_revision}，计划钉的是 rev{revision}："
            "先注册新版本并重钉，或把工作稿退回已注册的那一版",
        )]
    draft_hash = prd_hash(prd_block)
    if draft_hash != recorded:
        return [_finding(
            "E_MS_PRD_MISMATCH", "/prd/hash",
            f"PRD 工作稿与已注册的 rev{revision} 不一致（工作稿 {draft_hash[:12]}…，"
            f"账本 {str(recorded)[:12]}…）：改内容必须先升版注册，工作稿不是上游事实",
        )]
    return []


def _arch_pin_findings(
    block: dict[str, Any],
    events: list[dict[str, Any]],
    prd_id: str,
    revision: int,
    recorded: Any,
) -> list[dict[str, str]]:
    """ARCH 侧 pin：``arch.registered`` payload 里的 ``prd{id,rev,hash}`` 必须与账本一致。"""
    arch = block.get("arch")
    if not isinstance(arch, dict):
        return []  # ``@1`` 草案没有 arch；``@2`` 缺 arch 由 validate() / arch_gate 报
    arch_id, arch_rev = arch.get("id"), arch.get("rev")
    if not isinstance(arch_id, str) or not _is_int(arch_rev):
        return []
    payload = arch_impact.registered_arch(events, arch_id).get(arch_rev)
    if not isinstance(payload, dict):
        return []  # ARCH 未注册由 arch_gate 报 E_MS_ARCH_UNKNOWN
    arch_prd = payload.get("prd")
    if not isinstance(arch_prd, dict):
        return [_finding(
            "E_MS_PRD_MISMATCH", "/arch",
            f"{arch_id} rev{arch_rev} 的注册事件没有 prd pin：三方 pin 核不出（判不了即拒）",
        )]
    a_id, a_rev, a_hash = arch_prd.get("id"), arch_prd.get("rev"), arch_prd.get("hash")
    if (a_id, a_rev, a_hash) == (prd_id, revision, recorded):
        return []  # 三方一致：ARCH 侧钉的就是账本里那一版
    own = registered_prd(events, str(a_id)).get(a_rev) if _is_int(a_rev) else None
    if own is None:
        note = "；该版本在账本里没有注册"
    elif own.get("prd_hash") != a_hash:
        note = f"；账本里该版本的 prd_hash={str(own.get('prd_hash'))[:12]}…"
    else:
        note = ""
    return [_finding(
        "E_MS_PRD_MISMATCH", "/arch",
        f"三方 pin 不一致：PRD 账本已注册 {prd_id} rev{revision}"
        f"（{str(recorded)[:12]}…），ARCH 注册事件钉的是 {a_id} rev{a_rev}"
        f"（{str(a_hash)[:12]}…）{note}",
    )]


def _review_gate(
    root: Path,
    block: dict[str, Any],
    revision: int,
    *,
    path: str | Path | None = None,
    snapshot: bytes | str | None = None,
    now: str | None = None,
    tx: registration_transaction._Transaction | None = None,
) -> list[dict[str, str]]:
    """REQ-100：本次 plan 必须有占位或评审记录（绑在计划内容上，不绑草案措辞）。

    ``@2`` 报告交给 :func:`codist.review_record_gate.gate`（判定只有
    ``review_checks.gates`` 一处）：必需上游 pin 由**本版计划机器块**的 ``prd`` /
    ``arch`` 声明算，``scope.req_refs`` 是计划里所有里程碑 ``req_refs`` 的并集
    （``E_MS_REQ_ORPHAN`` 保证它是 PRD 全集），不再去读尚未写出的已注册快照。
    legacy 占位/记录仍走 ``review_placeholder.require_record``，历史行为不变。

    ``path`` / ``snapshot`` 是确认入口读入的草案字节：门核的字节与随后落盘的计划
    来自同一次读入。
    """
    from . import review_record_gate

    raw = snapshot.encode("utf-8") if isinstance(snapshot, str) else snapshot
    inputs = dict(
        kind="milestones",
        artifact_id=review_model.MILESTONES_ID,
        revision=revision,
        digest=content_hash(plan_document(block)),
        path=path,
        snapshot=raw,
        pins=_upstream_pins(block),
        scope=_review_scope(block),
        legacy_fix="补占位 reviews/MILESTONES.rev<n>.placeholder.json 或本版本的"
                   "评审记录（见 docs/DRAWING-CODES.md §8.19）",
    )
    if tx is not None:
        return tx.verify_receipt(**inputs)
    return review_record_gate.gate(root, **inputs, now=now)


def _upstream_pins(block: dict[str, Any]) -> list[dict[str, Any]]:
    """本版计划声明的必需上游 pin（纯投影在 :mod:`codist.doc_facts`）。"""
    return doc_facts.milestone_upstream_pins(block)


def _review_scope(block: dict[str, Any]) -> dict[str, list[str]]:
    """计划覆盖的 REQ 全集（纯投影在 :mod:`codist.doc_facts`）。"""
    return doc_facts.milestone_review_scope(block)


def check(block: dict[str, Any], prd_block: dict[str, Any], requirements: list[str],
          *, registering: bool = False) -> list[dict[str, str]]:
    findings = validate(block, requirements, registering=registering)
    prd = block.get("prd")
    if isinstance(prd, dict) and prd_block:
        if prd.get("id") != prd_block.get("prd_id") or prd.get("rev") != prd_block.get("revision"):
            findings.append(
                _finding("E_MS_PRD_MISMATCH", "/prd", "钉的 PRD 版本与正文不一致")
            )
        elif prd.get("hash") != prd_hash(prd_block):
            findings.append(_finding("E_MS_PRD_MISMATCH", "/prd/hash", "prd.hash 与重算值不符"))
    return findings


def _check_cycles(milestones: list[Any], findings: list[dict[str, str]]) -> list[dict[str, str]]:
    edges: dict[str, list[str]] = {}
    for item in milestones:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            after = item.get("after")
            edges[item["id"]] = [t for t in after if isinstance(t, str)] if isinstance(after, list) else []
    state: dict[str, int] = {}

    def walk(node: str) -> bool:
        if state.get(node) == 1:
            return True
        if state.get(node) == 2:
            return False
        state[node] = 1
        for nxt in edges.get(node, []):
            if nxt in edges and walk(nxt):
                return True
        state[node] = 2
        return False

    extra: list[dict[str, str]] = []
    for node in edges:
        if walk(node):
            extra.append(_finding("E_MS_AFTER_CYCLE", f"/milestones/{node}/after", "after 成环"))
            break
    return extra


def plan_document(block: dict[str, Any]) -> dict[str, Any]:
    """草案 -> 计划投影（唯一实现在 :mod:`codist.doc_facts`）。"""
    return doc_facts.plan_projection(block)


def next_rev(events: list[dict[str, Any]]) -> int:
    """从账本推导下一次 plan 版本：与文档评审共用 ``review_model.milestone_candidate``。"""
    return review_model.milestone_candidate(events)[1]


def _prd_context(root: Path, prd_path: str = "") -> tuple[dict[str, Any], list[str], list[dict[str, str]]]:
    if prd_path:
        path = Path(prd_path)
        if not path.is_absolute():
            path = root / path
        if not path.exists():
            return {}, [], [_finding("E_MS_PRD_MISMATCH", "/prd", f"找不到指定的 PRD：{prd_path}")]
    else:
        path = root / "prd" / "PRD-0001.md"
    if not path.exists():
        candidates = sorted((root / "prd").glob("*.md"))
        if not candidates:
            return {}, [], [_finding("E_MS_PRD_MISMATCH", "/prd", "没有 PRD 可依据")]
        path = candidates[0]
    block, findings = parse_prd(path.read_text(encoding="utf-8"))
    if block is None or findings:
        return {}, [], [_finding("E_MS_PRD_MISMATCH", "/prd", "PRD 机器块不可用")]
    requirements = [item["req_id"] for item in block.get("requirements", []) if isinstance(item, dict)]
    return block, requirements, []


def gate_line(gate: dict[str, Any] | None) -> str:
    """确认成功时「影响面是被什么放行的」那一行留痕（机器可读前缀 ``gate=``）。

    授权命中时只写 ``gate=grant`` + ``grant_id`` / 授权来源 / 到期，**不写**
    「影响面为 none」——授权放行时影响面等级往往就是 major/minor。
    """
    if not isinstance(gate, dict):
        return ""
    kind = gate.get("kind")
    if kind == "grant":
        return (
            f"影响面 gate=grant（影响面等级 {gate.get('impact')}）"
            f" grant_id={gate.get('grant_id')}"
            f" 授权来源={gate.get('source')}"
            f" 到期={gate.get('expires_at')}"
            f" 命中里程碑={gate.get('milestones')}"
            f" task={gate.get('task')}"
        )
    if kind == "channel":
        return f"影响面 gate=channel{gate.get('channel')}（通道{gate.get('channel')}解除，等级 {gate.get('impact')}）"
    if kind == "none":
        return "影响面 gate=none（影响面等级 none，不需要授权）"
    if kind == "bootstrap":
        return "影响面 gate=bootstrap（自举对不参与阻塞）"
    if kind == "impact":
        return f"影响面 gate=impact（等级 {gate.get('impact')}，按基础规则放行）"
    if kind == "closed":
        return f"影响面 gate=closed（已完工图纸豁免，等级 {gate.get('impact')}）"
    return f"影响面 gate={kind}"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codist.milestones", description="里程碑划分")
    parser.add_argument("command", choices=("propose", "check", "confirm"))
    parser.add_argument("file", nargs="?", default="docs/MILESTONES.draft.md")
    parser.add_argument("--root", default=".")
    parser.add_argument("--prd", default="", help="显式指定 PRD 路径（AC-29 的命令形态）")
    parser.add_argument("--now", default=None, help="影响面授权判定用的带时区时点，早于锁内时点时按锁内时点判定")
    parser.add_argument("--json", action="store_true")
    return parser


def _latest_confirmed(events: list[dict[str, Any]]) -> dict[str, Any] | None:
    latest: dict[str, Any] | None = None
    best = 0
    for ev in events:
        if ev.get("type") != "milestones.confirmed":
            continue
        obj = ev.get("object")
        rev = obj.get("rev") if isinstance(obj, dict) else None
        if type(rev) is int and rev >= best:
            best, latest = rev, ev
    return latest


def _print_findings_cli(findings: list[dict[str, str]], as_json: bool) -> None:
    if as_json:
        print(json.dumps(findings, ensure_ascii=False, indent=2))
        return
    for item in findings:
        print(f"{item['code']} {item['path']}: {item['message']}")
        if fix := item.get("fix"):
            print(f"  fix: {fix}")


def _confirm_payload(plan: dict[str, Any], plan_digest: str) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "prd_id": plan["prd"]["id"], "prd_rev": plan["prd"]["rev"],
        "milestone_count": len(plan["milestones"]), "requirement_count": len(plan["requirement_milestone"]),
        "plan_digest": plan_digest,
    }
    if isinstance(plan.get("arch"), dict):
        payload["arch"] = plan["arch"]
    if isinstance(plan.get("scale_hint"), dict):
        payload["scale_hint"] = {"mode": plan["scale_hint"].get("mode"), "derived_count": plan["scale_hint"].get("derived_count")}
    return payload


def _confirm_plan(
    root: Path, path: Path, args: argparse.Namespace, delegation: tuple[int, dict] | None
) -> tuple[int, dict[str, Any] | None, dict[str, Any] | None, dict[str, Any] | None]:
    """Phase A 锁外准备与不可变快照 → Phase B 锁内中央 write_tx → Phase C 锁外发布当前 plan。"""
    base = root.resolve()
    ledger = Ledger(base)
    pref_vis, expected_head, pref_now = registration_transaction.preflight_visible(ledger)
    prd_block, requirements, prd_findings = _prd_context(base, args.prd)
    raw = path.read_bytes()
    block, parse_findings = parse_document(raw.decode("utf-8"))
    findings = parse_findings or check(block or {}, prd_block, requirements, registering=True) + prd_findings
    if findings or block is None:
        _print_findings_cli(findings, args.json)
        return 2, None, None, None
    plan = plan_document(block)
    plan_digest = sha256_hex(canonical_bytes(plan))
    latest_vis = _latest_confirmed(pref_vis)
    replay_vis = latest_vis if (latest_vis is not None and (latest_vis.get("payload") or {}).get("plan_digest") == plan_digest) else None
    revision = replay_vis["object"]["rev"] if replay_vis is not None else ((latest_vis["object"]["rev"] + 1) if latest_vis is not None else 1)
    gate: dict[str, Any] | None = None
    with ledger_store.visible_read_scope(base, pref_vis):
        if delegation is not None:
            findings = supervisor_queue.plan_confirmation_findings(*delegation, revision, pref_vis, pref_now)
        if not findings:
            findings = upstream_pin_findings(block, prd_block, pref_vis)
        if not findings and block.get("schema") == SCHEMA:
            gate_now = args.now
            if gate_now is not None:
                try:
                    claimed = arch_impact.clock_arg(gate_now)
                except ValueError:
                    pass
                else:
                    gate_now = max(claimed, pref_now).isoformat()
            findings, gate = arch_gate_report(block, base, pref_vis, now=gate_now)
        prep_receipt: registration_transaction.PreparedReceipt | None = None
        snap_path: Path | None = None
        snap_sha: str | None = None
        if not findings:
            if replay_vis is not None:
                doc, err = plan_inputs.verify_plan_snapshot(base, revision, replay_vis["payload"], sha_out=(snap_sha_box := {}))
                if doc is None or err:
                    raise LedgerError(err or "里程碑不可变快照校验失败", code="E_HEAD_MISMATCH")
                snap_path = plan_inputs.plan_snapshot_path(base, revision)
                snap_sha = snap_sha_box["sha256"]
            else:
                prep_receipt = registration_transaction.prepare_receipt(
                    base, kind="milestones", artifact_id=review_model.MILESTONES_ID, revision=revision, digest=content_hash(plan),
                    path=path, snapshot=raw, pins=_upstream_pins(block), scope=_review_scope(block),
                    legacy_fix="补占位 reviews/MILESTONES.rev<n>.placeholder.json 或本版本的评审记录（见 docs/DRAWING-CODES.md §8.19）",
                    events=pref_vis, at=pref_now.isoformat(),
                )
                findings = list(prep_receipt.findings)
    if findings:
        _print_findings_cli(findings, args.json)
        return 2, None, None, None
    if replay_vis is None:
        try:
            snap_path, snap_sha, _ = plan_inputs.write_plan_snapshot(base, revision, plan)
        except drawing_archive.SnapshotConflictError as exc:
            _print_findings_cli([_finding(exc.code, "/revision", exc.detail)], args.json)
            return 2, None, None, None
    payload = _confirm_payload(plan, plan_digest)
    actor = {"role": "validator", "id": "codist.milestones"}
    obj = {"kind": "milestone", "id": "PLAN", "rev": revision}
    cause_seq = delegation[1]["seq"] if delegation is not None else None
    with registration_transaction.begin(base, ledger, entrypoint_id="milestones.confirm", expected_head=expected_head) as tx:
        if tx.cas_conflict is not None:
            raise LedgerError("注册期间账本链尾已改变", code="E_HEAD_MISMATCH")
        visible = tx.events
        latest_lk = _latest_confirmed(visible)
        replay_lk = latest_lk if (latest_lk is not None and (latest_lk.get("payload") or {}).get("plan_digest") == plan_digest) else None
        expected_rev = replay_lk["object"]["rev"] if replay_lk is not None else ((latest_lk["object"]["rev"] + 1) if latest_lk is not None else 1)
        if expected_rev != revision:
            raise LedgerError("注册期间可见里程碑版本已改变", code="E_HEAD_MISMATCH")
        if delegation is not None and (d_err := supervisor_queue.plan_confirmation_findings(*delegation, revision, visible, tx.moment)):
            _print_findings_cli(d_err, args.json)
            return 2, None, None, None
        if pin_err := upstream_pin_findings(block, prd_block, visible):
            _print_findings_cli(pin_err, args.json)
            return 2, None, None, None
        if isinstance(gate, dict) and gate.get("kind") == "grant" and not ledger_time_view.is_unexpired(gate.get("expires_at"), at=tx.moment):
            _print_findings_cli([_finding("E_MS_ARCH_HOLD", "/arch", "影响面授权在锁内提交时刻已到期")], args.json)
            return 2, None, None, None
        if replay_lk is not None:
            if snap_path is None or snap_sha is None:
                raise LedgerError("注册期间可见状态已改变", code="E_HEAD_MISMATCH")
            ok_snap, reason = drawing_archive.verify_bounded_sha256(snap_path, snap_sha)
            if not ok_snap:
                raise LedgerError(reason, code="E_HEAD_MISMATCH")
            outcome = tx.replay_visible("milestones.confirmed", actor, obj, payload, cause_seq=cause_seq)
        else:
            if prep_receipt is None or snap_path is None or snap_sha is None:
                raise LedgerError("注册期间可见状态已改变", code="E_HEAD_MISMATCH")
            if rc_err := tx.approve_prepared_receipt(prep_receipt):
                _print_findings_cli(rc_err, args.json)
                return 2, None, None, None
            ok_snap, reason = drawing_archive.verify_bounded_sha256(snap_path, snap_sha)
            if not ok_snap:
                raise LedgerError(reason, code="E_HEAD_MISMATCH")
            outcome = tx.commit("milestones.confirmed", actor, obj, payload, cause_seq=cause_seq)
        event, _already = registration_transaction.unwrap_registration_outcome(outcome)
        assert tx.view is not None
        visible_after, tx_moment = [ledger_time_view.thaw_value(e) for e in tx.view.visible], tx.moment
    published = plan_inputs.publish_plan_from_events(base, visible_after, target_rev=revision, min_cutoff=tx_moment, read_clock=ledger._read_clock)
    return 0, gate, published, event


def main(argv: list[str] | None = None, *, delegation: tuple[int, dict] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    root = Path(args.root)
    if args.command != "confirm":
        prd_block, requirements, prd_findings = _prd_context(root, args.prd)

    if args.command == "propose":
        if prd_findings:
            print(json.dumps(prd_findings, ensure_ascii=False, indent=2))
            return 3
        print(f"PRD {prd_block['prd_id']} rev{prd_block['revision']}：{len(requirements)} 条需求")
        print("按下面的清单写 docs/MILESTONES.draft.md，每个里程碑一段，别漏 REQ：")
        for item in prd_block["requirements"]:
            print(f"  {item['req_id']}  {item['statement'][:38]}…")
        return 0

    path = root / args.file
    if not path.exists():
        print(f"E_INPUT: 找不到提案文件：{path}", file=sys.stderr)
        return 3
    if args.command == "check":
        block, parse_findings = parse_document(path.read_bytes().decode("utf-8"))
        # ``check`` 只读，但**必须读账本**：上游 pin 的权威在账本里（REQ-114 / AC-138 c5），
        # 账本读不到时按不可证拒，不回退到 Markdown 工作稿（fail-closed）。
        findings = parse_findings or check(
            block or {}, prd_block, requirements, registering=False
        ) + prd_findings
        if not findings:
            try:
                events = Ledger(root).verified_events()
            except LedgerError as exc:
                print(f"{exc.code}: {exc.detail}", file=sys.stderr)
                return 2
            except OSError as exc:
                print(f"E_INPUT: {exc}", file=sys.stderr)
                return 3
            findings = upstream_pin_findings(block or {}, prd_block, events)
        _print_findings_cli(findings, args.json)
        return 2 if findings else 0

    try:
        code, gate, plan, event = _confirm_plan(root, path, args, delegation)
        if code != 0 or plan is None or event is None:
            return code
    except LedgerBusy as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 4
    except LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"E_INPUT: {exc}", file=sys.stderr)
        return 3
    except RuntimeError as exc:
        print(f"E_INTERNAL: {exc}", file=sys.stderr)
        return 3
    if args.json:
        print(json.dumps({"gate": gate, "plan": plan, "event": event}, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        if line := gate_line(gate):
            print(line)
        print(f"已写 {PLAN_PATH}：{len(plan['milestones'])} 个里程碑，{len(plan['requirement_milestone'])} 条需求")
        print(f"账本事件 {event['type']} seq={event['seq']}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
