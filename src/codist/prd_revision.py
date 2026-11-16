"""PRD 版本绑定、失效求交与里程碑门（DRW-0002 / T05；DRW-0013 / T02/T04）。

四条判定：

- :func:`changed_refs`：两版 PRD 机器块之间新增、删除、改动的 REQ / AC；REQ 侧认
  statement / acceptance 链接 / source_refs / glossary / out_of_scope 五类（前一类加
  后四类），AC 侧认 criterion / verify 两类，合起来是 REQ-66 的七类影响面；
- :func:`impact_report`：逐类列出受影响的 REQ / AC（只增不减）；
- :func:`stale_drawings`：图的 scope 与变更求交，非空即失效。**不追溯历史**：
  旧图读它钉的那一版产物（``drawing_prd.read_prd_block``），不重算历史哈希；
- :func:`scan_report`：只读扫描的完整判定面。**已收口图不追溯**（REQ-37 / A5 D4）：
  某图 ``(id, rev, drawing_hash)`` 已被收口（显式 ``drawing.closed``，或它所属的
  ``milestone`` 已收口）且它的 ``prd`` pin 正是注册时（``drawing.validated``）的
  历史 pin 时，这条 pin 是历史事实，不再报 ``E_PRD_HASH_MISMATCH``，改列进
  ``historical``；没收口、收口哈希对不上、或 pin 不是注册时的 pin 仍照旧报错。
- :func:`check_milestone`：``docs/plan.milestones.json`` 可读 → milestone 存在 →
  前置里程碑已收口（收口器 ``DRW-0003`` 的引导期例外，DEC-10）→ 真升版必须钉最新。

``review_gate`` 是 REQ-78/79/80/81 的阻断路径（服务层负责读盘与编排，纯判定在
``checklist`` / ``prd_duplicates`` / ``arch_review``）。

``scan`` 是只读入口：不写账本、不写 ``docs/plan.milestones.json``、不写任何产物。
``--impact`` 或「正文版本尚未注册」时，在既有 findings 之后追加 impact 段。

退出码：0 全绿 / 2 有 findings / 3 输入问题（含参数错误）；参数错误不占用 2。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from .canonical import canonical_bytes, prd_hash, sha256_hex
from .declarations import schema_version
from .drawing_arch_pin import stale_between
from .arch_impact import adoption_seq
from .drawing_codes import DRAWING_CODES, drawing_finding
from .drawing_parse import parse_document as parse_drawing_document
from .drawing_prd import read_prd_block
from .drawing_registry import load_registry
from .drawing_schema import arch_of, drawing_hash, is_dict, is_int, is_str
from .ledger_store import Ledger, LedgerError
from .prd_parse import parse_document as parse_prd_document
from .prd_registry import load_registry as load_prd_registry

PLAN_PATH = Path("docs") / "plan.milestones.json"
DRAWING_GLOB = "DRW-*.md"
CLOSED_EVENT = "milestone.closed"
#: 图级收口/重开：与 ``drawing.close_drawing`` / ``drawing.reopen_drawing`` 同名事件。
DRAWING_CLOSED_EVENT = "drawing.closed"
DRAWING_REOPENED_EVENT = "drawing.reopened"
#: 收口器图的引导期例外：只跳「前置未收口」，不跳「未知里程碑」与「钉最新」。
#: 到期 = M1 收口；届时删除整个表（DEC-10）。
BOOTSTRAP: dict[str, str] = {"DRW-0003": "DEC-10"}
BOOTSTRAP_MILESTONE = "M1"
#: PRD-0001 rev17 的 M3 临时评审记录容器；M4 迁 ``review.jsonl`` 后删除这个开关。
REVIEW_DIR = "reviews"
PLACEHOLDER_SCHEMA = "codist/placeholder@1"


class InputError(RuntimeError):
    """输入缺失或坏掉；命令行按退 3 处理（不是校验拒绝）。"""


def _keyed(items: Any, key: str) -> dict[str, dict[str, Any]]:
    """把 PRD 的 requirements / acceptance 数组按 id 收成映射；坏条目跳过。"""
    result: dict[str, dict[str, Any]] = {}
    if not isinstance(items, list):
        return result
    for item in items:
        if is_dict(item) and is_str(item.get(key)):
            result[item[key]] = item
    return result


def _changed_keys(old: dict[str, Any], new: dict[str, Any]) -> dict[str, list[str]]:
    """七类影响的逐类明细；每类都只放受影响的 REQ / AC id。"""
    old_reqs = _keyed(old.get("requirements"), "req_id")
    new_reqs = _keyed(new.get("requirements"), "req_id")
    removed = set(old_reqs) - set(new_reqs)
    added = set(new_reqs) - set(old_reqs)
    common = set(old_reqs) & set(new_reqs)

    def reqs_changed(key: str) -> set[str]:
        return {
            ref for ref in common
            if canonical_bytes(old_reqs[ref].get(key)) != canonical_bytes(new_reqs[ref].get(key))
        }

    old_acs = _keyed(old.get("acceptance"), "ac_id")
    new_acs = _keyed(new.get("acceptance"), "ac_id")
    ac_removed = set(old_acs) - set(new_acs)
    ac_added = set(new_acs) - set(old_acs)
    ac_common = set(old_acs) & set(new_acs)

    categories: dict[str, set[str]] = {
        "statement": set(removed) | set(added),
        "acceptance": reqs_changed("acceptance"),
        "source_refs": reqs_changed("source_refs"),
        "criterion": ac_removed | ac_added,
        "verify": set(),
        "glossary": set(),
        "out_of_scope": set(),
    }
    for ref in common:
        if canonical_bytes(old_reqs[ref].get("statement")) != canonical_bytes(
            new_reqs[ref].get("statement")
        ):
            categories["statement"].add(ref)
    for ref in ac_common:
        before, after = old_acs[ref], new_acs[ref]
        if canonical_bytes(before.get("criterion")) != canonical_bytes(after.get("criterion")):
            categories["criterion"].add(ref)
        if canonical_bytes(before.get("verify")) != canonical_bytes(after.get("verify")):
            categories["verify"].add(ref)

    # glossary：术语增删或定义变化。受影响 REQ = 正文提到该术语的 REQ；
    # 没有任何 REQ 提及时视为 PRD 级影响，点名覆盖本版全部 REQ。
    old_terms = _glossary_terms(old.get("glossary"))
    new_terms = _glossary_terms(new.get("glossary"))
    changed_terms = {term for term in set(old_terms) | set(new_terms)
                     if old_terms.get(term) != new_terms.get(term)}
    if changed_terms:
        hit = {ref for ref in new_reqs
               if isinstance(new_reqs[ref].get("statement"), str)
               and any(term in new_reqs[ref]["statement"] for term in changed_terms)}
        categories["glossary"] = hit or set(new_reqs)
    # out_of_scope：不做清单变化是 PRD 级影响，覆盖本版全部 REQ。
    if canonical_bytes(old.get("out_of_scope")) != canonical_bytes(new.get("out_of_scope")):
        categories["out_of_scope"] = set(new_reqs) | set(removed)

    result = {name: sorted(refs) for name, refs in categories.items()}
    return result


def _glossary_terms(value: Any) -> dict[str, str]:
    result: dict[str, str] = {}
    for item in value if isinstance(value, list) else []:
        if isinstance(item, dict) and is_str(item.get("term")):
            result[item["term"]] = canonical_bytes(item).decode("utf-8")
    return result


def impact_report(old: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    """REQ-66 七类影响面：逐类列 req_refs，另给 AC 侧的 criterion / verify 明细。"""
    if not is_dict(old) or not is_dict(new):
        raise TypeError("impact_report 只接受 PRD 机器块（dict）")
    categories = _changed_keys(old, new)
    req_categories = ("statement", "acceptance", "source_refs", "glossary", "out_of_scope")
    ac_categories = ("criterion", "verify")
    req_refs = sorted({ref for name in req_categories for ref in categories[name]})
    ac_refs = sorted({ref for name in ac_categories for ref in categories[name]})
    return {
        "categories": categories,
        "req_refs": req_refs,
        "ac_refs": ac_refs,
    }


def changed_refs(old: dict[str, Any], new: dict[str, Any]) -> dict[str, list[str]]:
    """两版 PRD 之间新增、删除、改动的 REQ / AC，按 id 升序。

    REQ 侧认 statement / acceptance 链接 / source_refs / glossary / out_of_scope；
    AC 侧认 criterion 或 verify 任一变化。新增与删除都算改动。
    返回 ``{"req_refs": [...], "ac_refs": [...]}``。
    """
    report = impact_report(old, new)
    return {"req_refs": report["req_refs"], "ac_refs": report["ac_refs"]}


def _str_items(value: Any) -> list[str]:
    return [item for item in value if is_str(item)] if isinstance(value, list) else []


def _failure_text(context: str, findings: list[dict[str, str]]) -> str:
    detail = "；".join(
        f"{item.get('code')} {item.get('path')}: {item.get('message')}" for item in findings
    )
    return f"{context}（{detail}）" if detail else context


def _read_prd_body(root: str | Path, prd_id: str) -> dict[str, Any]:
    """读正文 ``prd/<id>.md`` 的机器块；缺失或不可解析 → :class:`InputError`。"""
    path = Path(root) / "prd" / f"{prd_id}.md"
    if not path.is_file():
        raise InputError(f"读不到 prd/{prd_id}.md")
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"prd/{prd_id}.md 无法读取：{exc}") from exc
    block, findings = parse_prd_document(text)
    if block is None or findings:
        raise InputError(_failure_text(f"prd/{prd_id}.md 无法解析", findings))
    return block


def _latest_prd(root: str | Path, prd_id: str) -> tuple[int, str | None]:
    """最新已注册 PRD 版本：registry 里该 id 的最大 revision；registry 缺失退回正文。"""
    entries = load_prd_registry(root)
    best: dict[str, Any] | None = None
    for entry in entries:
        if not is_dict(entry) or entry.get("prd_id") != prd_id:
            continue
        revision = entry.get("revision")
        if not isinstance(revision, int) or isinstance(revision, bool):
            continue
        if best is None or revision > best["revision"]:
            best = entry
    if best is not None:
        return best["revision"], best.get("prd_hash")
    body = _read_prd_body(root, prd_id)
    revision = body.get("revision")
    if not isinstance(revision, int) or isinstance(revision, bool):
        raise InputError(f"prd/{prd_id}.md 的 revision 不是整数")
    return revision, prd_hash(body)


def _read_drawing(path: Path) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"{path.name} 无法读取：{exc}") from exc
    block, findings = parse_drawing_document(text)
    if block is None or findings:
        raise InputError(_failure_text(f"{path.name} 无法解析机器块", findings))
    return block


def iter_drawings(root: str | Path = ".") -> list[tuple[str, dict[str, Any]]]:
    """按图 id 升序枚举 ``drawings/DRW-*.md``（不看 ``drawings/REGISTRY.json``）。"""
    base = Path(root)
    if not base.is_dir():
        raise InputError(f"项目根不存在或不是目录：{base}")
    directory = base / "drawings"
    if not directory.is_dir():
        raise InputError(f"drawings/ 目录不存在：{directory}")
    paths = sorted(directory.glob(DRAWING_GLOB), key=lambda item: item.stem)
    return [(path.stem, _read_drawing(path)) for path in paths]


def _ledger_events(root: str | Path) -> list[dict[str, Any]]:
    """只读账本事件；缺失/坏掉返回空表（扫描不因此退 3，也不写盘）。

    空表意味着「没有可核的收口事实」：已收口豁免不会成立，失效图照旧报错
    （fail-closed，不把读不到账本当成「已收口」）。
    """
    try:
        return Ledger(root).verified_events()
    except (LedgerError, OSError, ValueError, RuntimeError):
        return []


def _closed_milestone_ids(events: list[dict[str, Any]]) -> set[str]:
    """已验证事件里的已收口里程碑 id（与 :func:`closed_milestones` 同一口径）。"""
    closed: set[str] = set()
    for event in events:
        if not is_dict(event) or event.get("type") != CLOSED_EVENT:
            continue
        payload = event.get("payload")
        if is_dict(payload) and is_str(payload.get("milestone_id")):
            closed.add(payload["milestone_id"])
    return closed


def _registered_prd_pin(
    events: list[dict[str, Any]], drawing_id: str, revision: Any, digest: str
) -> dict[str, str] | None:
    """账本里该图这一版**注册时**的 ``prd`` pin（``drawing.validated`` 的 payload）。

    找不到精确命中的 ``(drawing_id, revision, drawing_hash)`` 就返回 ``None``：
    当前磁盘块不是那次注册的内容，不能声称它的 pin 是历史事实。
    """
    if not is_int(revision):
        return None
    for event in events:
        if not is_dict(event) or event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        if (payload.get("drawing_id"), payload.get("revision"),
                payload.get("drawing_hash")) != (drawing_id, revision, digest):
            continue
        prd = payload.get("prd")
        if not is_dict(prd):
            return None
        prd_id, prd_rev, prd_hash_value = prd.get("id"), prd.get("rev"), prd.get("hash")
        if not is_str(prd_id) or not is_int(prd_rev) or not is_str(prd_hash_value):
            return None
        return {"id": prd_id, "rev": prd_rev, "hash": prd_hash_value}
    return None


def _drawing_closed_source(
    events: list[dict[str, Any]],
    drawing_id: str,
    revision: Any,
    digest: str,
    block: dict[str, Any],
    closed_milestones: set[str],
) -> str | None:
    """该图这一版是否已收口；返回收口事实来源，未收口返回 ``None``。

    两种机器事实都认（本仓真实账本只有后者，见 ``drawing._milestone_frozen``）：

    - ``drawing.closed`` 精确命中 ``(drawing_id, revision, drawing_hash)``，且其后
      没有 ``drawing.reopened``；
    - 图所属 ``milestone`` 已收口（``milestone.closed``）：里程碑收口即冻结本图，
      与 ``drawing._milestone_frozen`` 同一口径。
    """
    if not is_int(revision):
        return None
    last_closed_seq = -1
    last_reopened_seq = -1
    matched = False
    for event in events:
        if not is_dict(event):
            continue
        payload = event.get("payload")
        if not is_dict(payload) or payload.get("drawing_id") != drawing_id:
            continue
        seq = event.get("seq") if isinstance(event.get("seq"), int) else -1
        if event.get("type") == DRAWING_CLOSED_EVENT:
            if (payload.get("revision"), payload.get("drawing_hash")) == (revision, digest):
                matched = True
                last_closed_seq = max(last_closed_seq, seq)
        elif event.get("type") == DRAWING_REOPENED_EVENT:
            last_reopened_seq = max(last_reopened_seq, seq)
    if matched and last_closed_seq > last_reopened_seq:
        return DRAWING_CLOSED_EVENT
    milestone = block.get("milestone")
    if is_str(milestone) and milestone in closed_milestones:
        return CLOSED_EVENT
    return None


def _historical_record(
    *,
    drawing_id: str,
    block: dict[str, Any],
    digest: str,
    prd_id: str,
    pinned: int,
    latest: int,
    hit: list[str],
    source: str,
) -> dict[str, Any]:
    """一条「已收口图不追溯」的机器记录（只读扫描输出用；不含时间戳）。"""
    return {
        "drawing_id": drawing_id,
        "revision": block.get("revision"),
        "drawing_hash": digest,
        "milestone": block.get("milestone"),
        "prd": {"id": prd_id, "rev": pinned, "hash": block["prd"].get("hash")},
        "latest_prd_rev": latest,
        "changed_refs": list(hit),
        "closure": source,
        "reason": "已收口图不追溯：注册时的历史 pin 原样有效（REQ-37 / A5 D4）",
    }


def _stale_verdict(
    root: str | Path,
    drawing_id: str,
    block: dict[str, Any],
    *,
    events: list[dict[str, Any]],
    closed_milestones: set[str],
) -> tuple[list[dict[str, str]], dict[str, Any] | None, dict[str, Any] | None]:
    """单图求交：返回 ``(findings, historical, stale)``。

    ``findings`` 非空 = 未处置的影响面（``E_PRD_HASH_MISMATCH``）；``historical``
    非空 = 已收口且 pin 是注册时历史 pin，这条 pin 不再算影响面；``stale`` 是
    同一条 finding 的结构化记录。``historical`` 与 ``stale`` 互斥。
    """
    prd = block.get("prd")
    scope = block.get("scope")
    if not is_dict(prd):
        raise InputError(f"{drawing_id}: prd 缺失或不是对象")
    if not is_dict(scope):
        raise InputError(f"{drawing_id}: scope 缺失或不是对象")
    prd_id = prd.get("id")
    pinned = prd.get("rev")
    if not is_str(prd_id) or not prd_id.strip():
        raise InputError(f"{drawing_id}: prd.id 必须是非空字符串")
    if not isinstance(pinned, int) or isinstance(pinned, bool):
        raise InputError(f"{drawing_id}: prd.rev 必须是整数")
    scope_refs: set[str] = set()
    for key in ("req_refs", "ac_refs"):
        values = scope.get(key)
        if not isinstance(values, list):
            raise InputError(f"{drawing_id}: scope.{key} 必须是数组")
        for item in values:
            if not is_str(item):
                raise InputError(f"{drawing_id}: scope.{key} 含非字符串条目 {item!r}")
            scope_refs.add(item)

    old_block, old_findings = read_prd_block(root, block)
    if old_block is None or old_findings:
        raise InputError(
            _failure_text(f"{drawing_id} 钉住的 {prd_id} rev{pinned} 读不到", old_findings)
        )
    latest, _ = _latest_prd(root, prd_id)
    if pinned == latest:
        return [], None, None

    new_block, new_findings = read_prd_block(root, {"prd": {"id": prd_id, "rev": latest}})
    if new_block is None or new_findings:
        raise InputError(
            _failure_text(f"{prd_id} rev{latest} 的机器块读不到", new_findings)
        )
    change = changed_refs(old_block, new_block)
    changed = set(change["req_refs"]) | set(change["ac_refs"])
    hit = sorted(scope_refs & changed)
    if not hit:
        return [], None, None
    try:
        digest = drawing_hash(block)
    except (TypeError, ValueError, KeyError):
        digest = ""
    if digest:
        registered = _registered_prd_pin(events, drawing_id, block.get("revision"), digest)
        pin = {"id": prd_id, "rev": pinned, "hash": prd.get("hash")}
        if registered == pin:
            source = _drawing_closed_source(
                events, drawing_id, block.get("revision"), digest, block, closed_milestones,
            )
            if source is not None:
                return [], _historical_record(
                    drawing_id=drawing_id, block=block, digest=digest,
                    prd_id=prd_id, pinned=pinned, latest=latest, hit=hit, source=source,
                ), None
    message = (
        f"{drawing_id} 钉 {prd_id} rev{pinned}，rev{pinned}→rev{latest} 的变更命中本图 scope："
        f"{'、'.join(hit)}；需升 revision 重钉 rev{latest}"
    )
    stale = {
        "drawing_id": drawing_id,
        "revision": block.get("revision"),
        "drawing_hash": digest,
        "prd": {"id": prd_id, "rev": pinned, "hash": prd.get("hash")},
        "latest_prd_rev": latest,
        "changed_refs": list(hit),
    }
    return [drawing_finding("E_PRD_HASH_MISMATCH", "/prd", message)], None, stale


def _stale_findings(
    root: str | Path, drawing_id: str, block: dict[str, Any]
) -> list[dict[str, str]]:
    """单图求交的 finding 面（兼容旧调用面；收口豁免与 :func:`scan_report` 同一判据）。"""
    events = _ledger_events(root)
    findings, _historical, _stale = _stale_verdict(
        root, drawing_id, block,
        events=events, closed_milestones=_closed_milestone_ids(events),
    )
    return findings


def stale_drawings(root: str | Path = ".") -> list[dict[str, str]]:
    """逐图求交：scope 与变更 REQ/AC 相交即失效；结果按图 id 升序。

    已收口且 pin 是注册时历史 pin 的图不报（列进 :func:`scan_report` 的
    ``historical``）；这是 REQ-37「不追溯历史图纸」的机器出口。
    """
    events = _ledger_events(root)
    closed = _closed_milestone_ids(events)
    findings: list[dict[str, str]] = []
    for drawing_id, block in iter_drawings(root):
        item, _historical, _stale = _stale_verdict(
            root, drawing_id, block, events=events, closed_milestones=closed,
        )
        findings.extend(item)
    return findings


def scan_report(root: str | Path = ".") -> dict[str, Any]:
    """只读扫描的完整判定面：``findings`` / ``stale_drawings`` / ``historical``。

    ``findings`` 是全部阻断项（里程碑门 → PRD 失效 → ARCH pin 过期）；
    ``stale_drawings`` 只是 ``E_PRD_HASH_MISMATCH`` 的结构化记录；
    ``historical`` 是「已收口图不追溯」被豁免掉的图（REQ-37 / A5 D4），
    它们不出现在 ``findings`` / ``stale_drawings`` 里。三者都按图 id 升序。
    """
    findings: list[dict[str, str]] = []
    stale: list[dict[str, Any]] = []
    historical: list[dict[str, Any]] = []
    latest_arch = arch_latest_revisions(root)
    events = _ledger_events(root)
    closed = _closed_milestone_ids(events)
    for drawing_id, block in iter_drawings(root):
        check_milestone(block, findings, root)
        item, old, stale_record = _stale_verdict(
            root, drawing_id, block, events=events, closed_milestones=closed,
        )
        findings.extend(item)
        if stale_record is not None:
            stale.append(stale_record)
        if old is not None:
            historical.append(old)
        findings.extend(_arch_stale_findings(block, latest_arch, root, events))
    return {
        "findings": findings,
        # ``gaps`` 与 ``findings`` 是同一份阻断项：派工合同按这个名字验收，
        # 保留两个键是为了让机器消费者与既有 ``scan_findings`` 都不用改口径。
        "gaps": findings,
        "stale_drawings": stale,
        "historical": historical,
    }


def _requirement_milestone(root: str | Path) -> dict[str, str]:
    """读 plan 的 REQ→里程碑映射；读不到返回空（plan 的健康由 ``_load_plan`` 报）。"""
    try:
        data = json.loads((Path(root) / PLAN_PATH).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    mapping = data.get("requirement_milestone") if is_dict(data) else None
    return {key: value for key, value in mapping.items()
            if is_str(key) and is_str(value)} if is_dict(mapping) else {}


def _load_plan(root: str | Path) -> tuple[list[dict[str, Any]] | None, str]:
    """读并严格校验 ``docs/plan.milestones.json``；坏掉返回 (None, 原因)。

    坏编码是输入问题（``InputError`` → 退 3）；缺文件/坏 JSON/坏形状是
    ``E_MILESTONE_UNKNOWN`` 的 finding（不许静默跳过）。
    """
    path = Path(root) / PLAN_PATH
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise InputError(f"docs/plan.milestones.json 不是合法 UTF-8：{exc}") from exc
    except OSError as exc:
        return None, f"读不到 docs/plan.milestones.json：{exc}"
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, f"docs/plan.milestones.json 不是合法 JSON：{exc.msg}"
    if not is_dict(data):
        return None, "docs/plan.milestones.json 不是 JSON 对象"
    milestones = data.get("milestones")
    if not isinstance(milestones, list):
        return None, "docs/plan.milestones.json 的 milestones 不是数组"
    if not milestones:
        return None, "docs/plan.milestones.json 的 milestones 是空数组"
    ids: list[str] = []
    for index, item in enumerate(milestones):
        if not is_dict(item):
            return None, f"milestones[{index}] 不是对象"
        milestone_id = item.get("id")
        if not is_str(milestone_id) or not milestone_id.strip():
            return None, f"milestones[{index}]/id 缺失或不是非空字符串"
        if milestone_id in ids:
            return None, f"milestones[{index}]/id 重复：{milestone_id}"
        ids.append(milestone_id)
    declared = set(ids)
    for index, item in enumerate(milestones):
        if "after" not in item:
            return None, f"milestones[{index}]/after 缺失"
        after = item.get("after")
        if not isinstance(after, list):
            return None, f"milestones[{index}]/after 不是字符串数组"
        for position, target in enumerate(after):
            if not is_str(target):
                return None, f"milestones[{index}]/after/{position} 不是字符串"
            if target == item["id"]:
                return None, f"milestones[{index}]/after 指向自己"
            if target not in declared:
                return None, f"milestones[{index}]/after 引用未声明的 {target}"
    return [dict(item) for item in milestones], ""


def closed_milestones(root: str | Path = ".") -> set[str]:
    """已收口里程碑：只认账本**验证过**的 ``milestone.closed`` 事件。

    唯一消费者口径：取 ``payload.milestone_id``，同一 id 的多条事件按集合去重。
    缺事件、账本缺失或验证不通过都返回空集——「没有事件」不等于「已收口」。
    不读 ``docs/closure/*.json``：那是投影，事件才是权威。
    """
    closed, _ = _closed_milestones(root)
    return closed


def _closed_milestones(root: str | Path) -> tuple[set[str], str]:
    """已收口里程碑集合：只认账本**验证过**的读取面；不可验证时按未收口处理。

    ``check_milestone`` 需要其中错误文本，所以这里保留 ``(set, error)`` 形态；
    公开口径见 :func:`closed_milestones`。
    """
    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError) as exc:
        return set(), f"账本未通过验证，无法确认收口：{exc}"
    closed: set[str] = set()
    for event in events:
        if not is_dict(event) or event.get("type") != CLOSED_EVENT:
            continue
        payload = event.get("payload")
        if is_dict(payload) and is_str(payload.get("milestone_id")):
            closed.add(payload["milestone_id"])
    return closed, ""


def _ledger_drawing_state(
    root: str | Path, drawing_id: str, revision: int, digest: str
) -> tuple[bool, bool, bool, set[int]]:
    """账本里的图版本事实：(可读, 精确命中 (id,rev,hash), 同 rev 已登记, 已登记 rev 集合)。"""
    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError):
        return False, False, False, set()
    exact = same_revision = False
    revisions: set[int] = set()
    for event in events:
        if not is_dict(event) or event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if not is_dict(payload) or payload.get("drawing_id") != drawing_id:
            continue
        value = payload.get("revision")
        if not isinstance(value, int) or isinstance(value, bool):
            continue
        revisions.add(value)
        if value == revision:
            same_revision = True
            if payload.get("drawing_hash") == digest:
                exact = True
    return True, exact, same_revision, revisions


def _check_new_revision_pins_latest(
    block: dict[str, Any], findings: list[dict[str, str]], root: str | Path
) -> None:
    """真升版必须钉最新已注册 PRD；「已确认版本」只认账本 ``drawing.validated``（F1）。"""
    drawing_id = block.get("drawing_id")
    revision = block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
        return
    prd = block.get("prd")
    if not is_dict(prd) or not is_str(prd.get("id")):
        return
    readable, exact, same_revision, revisions = _ledger_drawing_state(
        root, drawing_id, revision, drawing_hash(block)
    )
    if not readable:
        # 账本健康由注册门禁负责；这里不判，也不新报码。
        return
    if exact:
        return  # 历史已确认版本（REQ-37）：registry 索引滞后不影响
    if same_revision:
        return  # 同 rev 改写：E_REVISION_REWRITTEN 由 drawing.py 判，不重复实现
    if not revisions or revision <= max(revisions):
        return  # 首版收窄（G-32）/ 已登记过的旧版本重复校验
    latest, latest_hash = _latest_prd(root, prd["id"])
    if prd.get("rev") != latest or prd.get("hash") != latest_hash:
        message = (
            f"新 revision 必须钉最新已注册的 PRD rev{latest}"
            f"（{drawing_id} rev{revision} 当前钉 rev{prd.get('rev')}）"
        )
        findings.append(drawing_finding("E_PRD_HASH_MISMATCH", "/prd", message))


def _check_scope_within_milestone(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    root: str | Path,
    milestone_id: str,
) -> None:
    """REQ-65 第一向：图的 scope 必须是本图 milestone 的 REQ 子集（AC-84 第一分句）。

    跨到别的里程碑的 REQ 一律拒收：它是那张图的验收面，不是这张图的。
    plan 里查不到的 REQ 不在这里报（``E_TRACE_UNKNOWN``/``E_SRC_*`` 已有归属）。
    """
    mapping = _requirement_milestone(root)
    scope = block.get("scope")
    refs = scope.get("req_refs") if is_dict(scope) else None
    if not is_dict(mapping) or not isinstance(refs, list):
        return
    if _already_registered(block, root):
        # 历史版本不追溯：已注册的图钉的是当时的 plan；拿今天的划分去否定它，
        # 会让所有旧图永远无法再校验（REQ-37 的同一口径）。新 revision 才判。
        return
    for offset, ref in enumerate(refs):
        owner = mapping.get(ref) if is_str(ref) else None
        if is_str(owner) and owner != milestone_id:
            findings.append(
                drawing_finding(
                    "E_TRACE_OUT_OF_SCOPE",
                    f"/scope/req_refs/{offset}",
                    f"{ref} 属于里程碑 {owner}，不在本图 milestone {milestone_id} 的划分里",
                )
            )


def _already_registered(block: dict[str, Any], root: str | Path) -> bool:
    """``(drawing_id, revision, drawing_hash)`` 已在 registry 或账本里即为历史版本。"""
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
        return False
    try:
        digest = drawing_hash(block)
        entries = load_registry(root)
    except (OSError, ValueError, TypeError, KeyError):
        entries = []
    for entry in entries:
        if (is_dict(entry) and entry.get("drawing_id") == drawing_id
                and entry.get("revision") == revision
                and entry.get("drawing_hash") == digest):
            return True
    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError, ValueError, RuntimeError):
        return False
    return any(
        is_dict(event) and event.get("type") == "drawing.validated"
        and is_dict(event.get("payload"))
        and event["payload"].get("drawing_id") == drawing_id
        and event["payload"].get("revision") == revision
        and event["payload"].get("drawing_hash") == digest
        for event in events
    )


def check_milestone(
    block: dict[str, Any], findings: list[dict[str, str]], root: str | Path = "."
) -> None:
    """里程碑门：plan 可读 → milestone 存在 → 前置收口（含例外）→ 钉最新。

    已注册的历史版本不追溯（REQ-37 同一口径）：计划后面插入的新前置里程碑
    不得把先前已注册的图判成「不可开工」。只有新 revision 才走前置收口门。
    """
    if _already_registered(block, root):
        return
    milestones, error = _load_plan(root)
    if milestones is None:
        findings.append(
            drawing_finding(
                "E_MILESTONE_UNKNOWN",
                "/milestone",
                f"读不到已确认的里程碑划分（{error}）；不得静默跳过",
            )
        )
        return
    by_id = {item["id"]: item for item in milestones if is_str(item.get("id"))}
    milestone_id = block.get("milestone")
    if not is_str(milestone_id) or milestone_id not in by_id:
        findings.append(
            drawing_finding(
                "E_MILESTONE_UNKNOWN",
                "/milestone",
                f"milestone {milestone_id!r} 不在已确认划分里（{'、'.join(sorted(by_id))}）",
            )
        )
        _check_new_revision_pins_latest(block, findings, root)
        return

    after = _str_items(by_id[milestone_id].get("after"))
    if after:
        closed, ledger_error = _closed_milestones(root)
        pending = [item for item in after if item not in closed]
        drawing_id = block.get("drawing_id")
        exempt = (
            is_str(drawing_id)
            and BOOTSTRAP.get(drawing_id) == "DEC-10"
            and set(pending) == {BOOTSTRAP_MILESTONE}
            and BOOTSTRAP_MILESTONE not in closed
        )
        if pending and not exempt:
            detail = f"；{ledger_error}" if ledger_error else ""
            findings.append(
                drawing_finding(
                    "E_MILESTONE_NOT_READY",
                    "/milestone",
                    f"{milestone_id} 的前置里程碑 {'、'.join(pending)} 尚未收口{detail}",
                )
            )
    _check_scope_within_milestone(block, findings, root, milestone_id)
    _check_new_revision_pins_latest(block, findings, root)
    review_gate(block, findings, root)


def arch_latest_revisions(root: str | Path = ".") -> dict[str, int]:
    """只读：每个 ``arch_id`` 已注册的最新 revision（只看验证过的账本事件）。

    缺失/坏账本按“没有已注册 ARCH”处理，返回空表；这不让扫描退 3，也不写盘。
    pin 是否过期由 :func:`_arch_stale_findings` 判；注册门的 fail-closed 由
    ``drawing_arch_pin`` 负责（这里只做体检报告）。
    """
    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError):
        return {}
    latest: dict[str, int] = {}
    for event in events:
        if not is_dict(event) or event.get("type") != "arch.registered":
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        arch_id, revision = payload.get("arch_id"), payload.get("revision")
        if not is_str(arch_id) or not is_int(revision):
            continue
        latest[arch_id] = max(latest.get(arch_id, revision), revision)
    return latest


def _arch_stale_findings(
    block: dict[str, Any],
    latest: dict[str, int],
    root: str | Path = ".",
    events: list[dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    """``@6`` 图纸钉的 ARCH revision 旧于最新已注册 revision → ``E_ARCH_STALE``。

    ``@1``–``@5`` 没有 pin，不判（只读兼容）。pin 缺失/形状不对不在只读扫描里
    重复报：那是注册门的 ``E_ARCH_PIN_*``，``drawing check`` 会给。

    **生效点之后**按 M4.2 的口径（督导 §3.2）判：pin 的内容 hash 与最新内容 hash 不同、
    影响面要求本图调整、且本图在生效点之后注册/升版，三条同时成立才报；生效点之前
    保持历史口径（只看版本号），不清算旧图。
    """
    version = schema_version(block.get("schema"))
    if version is None or version < 6:
        return []
    pin = arch_of(block).get("arch")
    if not is_dict(pin):
        return []
    arch_id, pinned = pin.get("arch_id"), pin.get("revision")
    if not is_str(arch_id) or not is_int(pinned):
        return []
    newest = latest.get(arch_id)
    if newest is None or pinned >= newest:
        return []
    if events is not None and adoption_seq(events) is not None:
        if not stale_between(block, root, events, arch_id=arch_id,
                             pinned_revision=pinned, newest=newest):
            return []
    return [
        drawing_finding(
            "E_ARCH_STALE",
            "/architecture/arch/revision",
            f"本图钉 {arch_id} rev{pinned}，已注册最新是 rev{newest}；"
            f"需升 drawing revision 重钉 rev{newest}",
        )
    ]


def scan_impact(root: str | Path = ".") -> dict[str, Any] | None:
    """只读：当前正文版本尚未注册时，算出上一已注册版本 → 正文的七类影响面。

    没有「待注册的新版本」时返回 ``None``（不回看历史升版，避免把已收口的影响面
    每次重报）；当前正文读不到、或上一版产物缺失时也返回 ``None``，由既有
    findings / 输入检查报。返回值不含时间戳与机器路径，按 REQ/AC id 排序。
    """
    base = Path(root)
    body: dict[str, Any] | None = None
    for path in sorted((base / "prd").glob("*.md")):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        block, findings = parse_prd_document(text)
        if block is not None and not findings:
            body = block
            break
    if body is None:
        return None
    prd_id, revision = body.get("prd_id"), body.get("revision")
    if not is_str(prd_id) or not is_int(revision):
        return None
    latest, latest_hash = _latest_prd(base, prd_id)
    if revision <= latest:
        return None
    old_block, old_findings = read_prd_block(
        base, {"prd": {"id": prd_id, "rev": latest, "hash": latest_hash}}
    )
    if old_block is None or old_findings:
        return None
    report = impact_report(old_block, body)
    report.update({"prd_id": prd_id, "from_rev": latest, "to_rev": revision})
    return report


def _prd_registered_event(root: str | Path, prd_id: str, revision: int) -> dict[str, Any] | None:
    """账本里第一条命中 ``(prd_id, revision)`` 的 ``prd.registered`` 事件。"""
    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError, ValueError, RuntimeError):
        return None
    for event in events:
        payload = event.get("payload") if is_dict(event) else None
        if (is_dict(event) and event.get("type") == "prd.registered"
                and is_dict(payload) and payload.get("prd_id") == prd_id
                and payload.get("revision") == revision):
            return event
    return None


def prd_is_registered(root: str | Path, prd_id: str, revision: int) -> bool:
    """``(prd_id, revision)`` 是否已注册：registry 或账本 ``prd.registered`` 任一命中。"""
    try:
        entries = load_prd_registry(root)
    except (RuntimeError, OSError, ValueError):
        entries = []
    if any(
        is_dict(entry) and entry.get("prd_id") == prd_id
        and entry.get("revision") == revision
        for entry in entries
    ):
        return True
    return _prd_registered_event(root, prd_id, revision) is not None


def prd_registration_at(root: str | Path, prd_id: str, revision: int) -> str | None:
    """``(prd_id, revision)`` 的注册时刻：先读 registry，再读账本**事件顶层** ``at``。

    账本事件的 ``at`` 在封套顶层，不在 ``payload`` 里；旧实现读 ``payload["at"]``
    会让“已注册但时间读不到”伪装成“未注册”，从而跳过复核时点比较。
    """
    try:
        entries = load_prd_registry(root)
    except (RuntimeError, OSError, ValueError):
        entries = []
    for entry in entries:
        if (is_dict(entry) and entry.get("prd_id") == prd_id
                and entry.get("revision") == revision and is_str(entry.get("at"))):
            return entry["at"]
    event = _prd_registered_event(root, prd_id, revision)
    if event is None:
        return None
    if is_str(event.get("at")):
        return event["at"]
    payload = event.get("payload")
    return payload.get("at") if is_dict(payload) and is_str(payload.get("at")) else None


def _registered_drawing_pins(root: str | Path) -> set[tuple[str, int]]:
    """已被注册的图钉住的 ``(prd_id, revision)`` 集合。

    两条来源都只认已注册事实：

    - ``drawings/DRW-*.md`` 当前块与 ``drawings/REGISTRY.json`` / 账本
      ``drawing.validated`` 精确命中 ``(id, rev, hash)``；
    - 账本 ``drawing.validated`` 事件的 ``payload.prd{id,rev}``：历史版本已经被历史
      图覆盖，不能拿今天的当前块去否定它（REQ-37 的不追溯）。
    """
    pins: set[tuple[str, int]] = set()
    try:
        drawings = iter_drawings(root)
    except InputError:
        drawings = []
    for _drawing_id, block in drawings:
        if not _already_registered(block, root):
            continue
        prd = block.get("prd")
        if is_dict(prd) and is_str(prd.get("id")) and is_int(prd.get("rev")):
            pins.add((prd["id"], prd["rev"]))
    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError, ValueError, RuntimeError):
        return pins
    for event in events:
        if not is_dict(event) or event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        prd = payload.get("prd") if is_dict(payload) else None
        if is_dict(prd) and is_str(prd.get("id")) and is_int(prd.get("rev")):
            pins.add((prd["id"], prd["rev"]))
    return pins


def _m4_placeholder_waiver(root: str | Path, prd_id: str, revision: int) -> bool:
    """M4 过渡：adoption 之前注册的 PRD 版本，可用匹配的占位替代首图评审记录。

    仅限 ``prd.registered`` seq 早于 ``arch_impact.adoption_seq``（账本第一条 ``@3``
    ARCH）的版本；adoption 之后的 PRD 版本仍必须有正式评审记录。占位必须绑定该版本
    注册事件里的 ``prd_hash``。这是 REQ-100 的占位在“PRD 首图评审门”上的临时形态，
    债务见 ``reviews/REVIEW-DEBT.json``；账本读不到时 fail-closed（不放行）。
    """
    try:
        events = Ledger(root).verified_events()
    except (LedgerError, OSError, ValueError, RuntimeError):
        return False
    adoption = adoption_seq(events)
    if adoption is None:
        return False
    registered_hash: str | None = None
    seq: int | None = None
    for event in events:
        if event.get("type") != "prd.registered":
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        if payload.get("prd_id") != prd_id or payload.get("revision") != revision:
            continue
        if is_int(event.get("seq")):
            seq = event["seq"]
        digest = payload.get("prd_hash")
        registered_hash = digest if is_str(digest) else None
    if seq is None or seq >= adoption or registered_hash is None:
        return False
    path = Path(root) / REVIEW_DIR / f"{prd_id}.rev{revision}.placeholder.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return False
    if not is_dict(data) or data.get("schema") != PLACEHOLDER_SCHEMA:
        return False
    artifact = data.get("artifact")
    if not is_dict(artifact):
        return False
    return (
        artifact.get("kind") == "prd"
        and artifact.get("id") == prd_id
        and artifact.get("rev") == revision
        and artifact.get("hash") == registered_hash
    )


def _review_fix_hint(prd_id: str, revision: int) -> str:
    """首图评审门的两条可执行补法；两种形状缺一都不放行。"""
    return (
        f"fix（二选一）：① 补 @2 报告 {REVIEW_DIR}/{prd_id}.rev{revision}.review.json："
        f"coverage.req_refs / coverage.ac_refs 覆盖 {prd_id} rev{revision} 的全部 REQ/AC，"
        "conclusion 为 pass 或 pass-with-notes，input.artifact 绑定 "
        f"prd/{prd_id}.md 的当前字节（sha256 + bytes_len）；"
        f"② 或补 legacy 记录 {REVIEW_DIR}/{prd_id}.rev{revision}.review.json："
        "顶层 artifact{kind,id,rev,hash}，且含 atomicity / architecture / "
        "architecture_novice / capabilities / blind_extraction 段，"
        "reviewer.read_prd / read_first_extraction 为 false"
    )


def _registration_fault_hint(prd_id: str, revision: int) -> str:
    """注册事实/快照损坏的恢复路径；补评审记录修不好这类故障。"""
    return (
        f"fix：先恢复 {prd_id} rev{revision} 的注册事实——确认 prd/REGISTRY.json 与账本 "
        f"prd.registered 可读且 prd_hash 一致；若 prd/{prd_id}.rev{revision}.json 损坏，"
        "从可信注册内容恢复该快照并重算 prd_hash，再重跑门禁。"
        "评审记录不是这条故障的修法；注册事实恢复后仍按 @2 覆盖或 legacy 记录二选一"
    )


def _registration_missing_hint(prd_id: str, revision: int) -> str:
    """PRD 版本尚未注册时的修复路径。"""
    return (
        f"fix：先注册 {prd_id} rev{revision}（prd register / prd confirm），"
        "让 prd/REGISTRY.json 与账本 prd.registered 有这一版；注册后仍按 "
        "@2 覆盖或 legacy 记录二选一"
    )


def _body_fault_hint(prd_id: str) -> str:
    """工作稿字节读不到时的修复路径。"""
    return (
        f"fix：先恢复 prd/{prd_id}.md 的当前字节（或把报告重新绑到现存字节），"
        "再按 @2 覆盖或 legacy 记录二选一"
    )


def _registered_prd_machine(
    root: str | Path, prd_id: str, revision: int
) -> tuple[dict[str, Any] | None, str]:
    """读 ``prd/<id>.rev<n>.json`` 的已注册机器块；**不退回工作稿**。

    ``@2`` 的 coverage 必须逐项核到「已注册的那一版」：``prd/<id>.md`` 是可改的
    工作稿，同一路径下的内容随时可能换掉；机器块只认注册产物里的 ``machine``，
    并用同文件的 ``prd_hash`` 与 :func:`codist.review_store.registered_content_hash`
    交叉核对——快照自洽但与注册事实不同同样拒绝。
    """
    path = Path(root) / "prd" / f"{prd_id}.rev{revision}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"读不到已注册 PRD 机器块 {path.name}（{exc}）"
    machine = data.get("machine") if is_dict(data) else None
    if not is_dict(machine):
        return None, f"{path.name} 缺 machine 机器块"
    if machine.get("prd_id") != prd_id or machine.get("revision") != revision:
        return None, (
            f"{path.name} 的 machine 是 {machine.get('prd_id')} "
            f"rev{machine.get('revision')}，不是 {prd_id} rev{revision}"
        )
    digest = prd_hash(machine)
    declared = data.get("prd_hash")
    if not is_str(declared) or declared != digest:
        return None, (
            f"{path.name} 的 prd_hash={declared!r} 与 machine 重算值 {digest} 不符："
            "注册产物内容与机器块不一致，不能当覆盖基准"
        )
    from . import review_store

    try:
        registered = review_store.registered_content_hash(
            root, "prd", prd_id, revision,
        )
    except (
        review_store.StoreError, OSError, RuntimeError, ValueError, TypeError, KeyError,
    ) as exc:
        detail = getattr(exc, "detail", str(exc))
        return None, f"注册事实不可核（{type(exc).__name__}: {detail}）"
    if registered != digest:
        return None, (
            f"{path.name} 的 machine 重算值 {digest} 与注册内容哈希 {registered} 不符："
            "快照自洽但与注册事实不同，不能当覆盖基准"
        )
    return machine, ""


def _machine_refs(machine: dict[str, Any]) -> tuple[list[str], list[str]]:
    """已注册机器块里的全部 REQ / AC id（升序，坏条目跳过）。"""
    return (
        sorted(_keyed(machine.get("requirements"), "req_id")),
        sorted(_keyed(machine.get("acceptance"), "ac_id")),
    )


def _coverage_gap_findings(
    record: dict[str, Any],
    prd_id: str,
    revision: int,
    req_refs: list[str],
    ac_refs: list[str],
) -> list[dict[str, str]]:
    """``@2`` 的 ``coverage`` 必须逐项覆盖该版本的**全部** REQ/AC。

    这是 legacy ``/blind_extraction`` 的机器等价物：评审者独立列出的覆盖必须完整，
    缺一项就拒；**不从报告自己的 coverage 反推范围**（范围只来自已注册机器块）。
    """
    coverage = record.get("coverage")
    view = coverage if is_dict(coverage) else {}
    hint = _review_fix_hint(prd_id, revision)
    findings: list[dict[str, str]] = []
    for field, refs, label in (
        ("req_refs", req_refs, "REQ"),
        ("ac_refs", ac_refs, "AC"),
    ):
        raw = view.get(field)
        if not isinstance(raw, list):
            findings.append(drawing_finding(
                "E_DECISION_INCOMPLETE",
                f"/review/coverage/{field}",
                f"REQ-81：coverage.{field} 必须是字符串数组（当前 "
                f"{type(raw).__name__}），缺这一面的逐项覆盖就不得注册。{hint}",
            ))
            continue
        listed = {item for item in raw if is_str(item)}
        missing = [ref for ref in refs if ref not in listed]
        if not missing:
            continue
        findings.append(drawing_finding(
            "E_DECISION_INCOMPLETE",
            f"/review/coverage/{field}",
            f"REQ-81：{prd_id} rev{revision} 的 {label} 没有被报告的 "
            f"coverage.{field} 逐项覆盖，缺 {'、'.join(missing)}；"
            f"评审者独立列出的覆盖必须完整，缺一项就不得注册。{hint}",
        ))
    return findings


def _is_gate_coverage_duplicate(item: dict[str, Any]) -> bool:
    """gate 的“coverage 少一项”与本地逐项覆盖报的是同一事实，只去重这一种。

    不能按 ``/coverage*`` 整片过滤：coverage 的类型/格式错误（例如
    ``req_refs=1``）必须原样透出，否则拒绝会丢掉具体原因。
    """
    path = item.get("path")
    message = item.get("message")
    return (
        item.get("code") == "E_FIELD_MISSING"
        and path in ("/coverage/req_refs", "/coverage/ac_refs")
        and is_str(message)
        and "没有被 coverage 覆盖" in message
    )


def _review2_gate_findings(
    root: str | Path,
    prd_id: str,
    revision: int,
    record: dict[str, Any],
) -> list[dict[str, str]]:
    """``codist/review@2`` 报告的首图评审判定（fail-closed）。

    判定面：

    - ``coverage.req_refs`` / ``coverage.ac_refs`` 逐项覆盖**已注册** PRD 机器块的
      全部 REQ/AC；
    - 结论 / 字节绑定 / P0–P3 三道门都走 :func:`codist.review_checks.gates` 这一处
      判定（``required_pins=[]``：PRD 没有上游 pin）；只接受
      :data:`codist.review_schema.PASSING_CONCLUSIONS`；
    - ``artifact`` 的 ``sha256`` / ``bytes_len`` 按当前 ``prd/<id>.md`` 字节核
      （``@2`` 的绑定口径），不按快照文件字节。
    """
    from . import review_checks, review_schema, review_store

    hint = _review_fix_hint(prd_id, revision)
    findings: list[dict[str, str]] = []
    try:
        revisions = review_store.registered_revisions(root, "prd", prd_id)
    except (
        review_store.StoreError, OSError, RuntimeError, ValueError, TypeError, KeyError,
    ) as exc:
        detail = getattr(exc, "detail", str(exc))
        findings.append(drawing_finding(
            "E_DECISION_INCOMPLETE", "/review/artifact",
            f"REQ-81：PRD 注册事实读取失败（{type(exc).__name__}: {detail}）："
            f"@2 的 coverage 不能拿不可核的注册事实当覆盖基准。"
            f"{_registration_fault_hint(prd_id, revision)}",
        ))
        return findings
    if revision not in revisions:
        findings.append(drawing_finding(
            "E_DECISION_MISSING", "/review/artifact",
            f"REQ-81：{prd_id} rev{revision} 没有已注册事实（已注册 {revisions}）；"
            f"@2 的 coverage 不能拿未注册内容当覆盖基准。"
            f"{_registration_missing_hint(prd_id, revision)}",
        ))
        return findings
    machine, problem = _registered_prd_machine(root, prd_id, revision)
    if machine is None:
        findings.append(drawing_finding(
            "E_DECISION_INCOMPLETE", "/review/artifact",
            f"REQ-81：@2 报告的 coverage 只能对**已注册** PRD 机器块逐项核，"
            f"但{problem}；缺这一版的可核范围就不得注册。"
            f"{_registration_fault_hint(prd_id, revision)}",
        ))
        return findings
    req_refs, ac_refs = _machine_refs(machine)
    findings.extend(
        _coverage_gap_findings(record, prd_id, revision, req_refs, ac_refs)
    )
    body_path = Path(root) / "prd" / f"{prd_id}.md"
    try:
        data = body_path.read_bytes()
    except OSError as exc:
        findings.append(drawing_finding(
            "E_DECISION_INCOMPLETE", "/review/artifact",
            f"REQ-81：读不到 prd/{prd_id}.md 的当前字节（{exc}），"
            f"@2 的 sha256/bytes_len 无从核对。{_body_fault_hint(prd_id)}",
        ))
        return findings
    artifact = {
        "kind": "prd",
        "id": prd_id,
        "rev": revision,
        "label": f"{prd_id} rev{revision}",
        "path": f"prd/{prd_id}.md",
        "sha256": sha256_hex(data),
        "bytes_len": len(data),
        "scope": {
            "anchors": [],
            "req_refs": req_refs,
            "ac_refs": ac_refs,
            "tasks": [],
        },
    }
    try:
        result = review_checks.gates(
            root, report=record, artifact=artifact, required_pins=[],
        )
    except (OSError, ValueError, TypeError, RuntimeError, KeyError) as exc:
        findings.append(drawing_finding(
            "E_DECISION_INCOMPLETE", "/review",
            f"REQ-81：@2 报告的注册门判定失败（{type(exc).__name__}: {exc}）；"
            f"判不了即拒。{hint}",
        ))
        return findings
    verdict = result.get("registration") if is_dict(result) else None
    if not is_dict(verdict) or not is_str(verdict.get("verdict")):
        actual = verdict.get("verdict") if is_dict(verdict) else None
        findings.append(drawing_finding(
            "E_DECISION_INCOMPLETE", "/review",
            f"REQ-81：@2 报告的注册门没有返回可核结论"
            f"（verdict={actual!r}）；判不了即拒。{hint}",
        ))
        return findings
    gate_findings = verdict.get("findings")
    if not isinstance(gate_findings, list):
        findings.append(drawing_finding(
            "E_DECISION_INCOMPLETE", "/review",
            f"REQ-81：@2 报告的注册门 findings 形状坏"
            f"（{type(gate_findings).__name__}，不是数组）；判不了即拒。{hint}",
        ))
        return findings
    if verdict["verdict"] in review_schema.PASSING_CONCLUSIONS:
        return findings
    for item in gate_findings:
        if not is_dict(item):
            continue
        # coverage 缺项已按 E_DECISION_INCOMPLETE 逐项报过；gate 的同一批缺项不重复报，
        # 避免同一事实出现两种码。类型/格式错误仍原样透出。
        if _is_gate_coverage_duplicate(item):
            continue
        path = item.get("path")
        code = item.get("code")
        if not is_str(code) or code not in DRAWING_CODES:
            code = "E_DECISION_INCOMPLETE"
        message = item.get("message")
        if not is_str(message) or not message.strip():
            message = "@2 报告没有通过注册门"
        findings.append(drawing_finding(
            code,
            path if is_str(path) and path else "/review",
            f"{message}；{hint}",
        ))
    if not findings:
        # fail 且没有任何可核的拒绝项（coverage 缺项已在上面按逐项覆盖报过）：
        # 仍要 block，不许把“拒绝”返回成空列表。
        findings.append(drawing_finding(
            "E_DECISION_INCOMPLETE", "/review",
            f"REQ-81：@2 报告没有通过注册门（verdict={verdict.get('verdict')!r}）；"
            f"判不了即拒。{hint}",
        ))
    return findings


def review_gate(
    block: dict[str, Any], findings: list[dict[str, str]], root: str | Path = "."
) -> None:
    """REQ-78/79/80/81 的阻断路径：**该 PRD 版本还没有已注册图钉它时才要求评审记录**。

    判据（与 REQ-37 的“不追溯历史”同一口径）：

    - 候选图自己已注册（registry/账本精确命中 id/rev/hash）→ 跳过；
    - 任一**已注册图**的 ``prd{id,rev}`` 等于候选钉的版本 → 该版本已被历史覆盖，跳过；
    - 否则（包括“PRD 已注册、但还没有任何已注册图钉它”的正常首图场景）→ 必须有
      ``reviews/<PRD>.rev<n>.review.json``，缺失即 ``E_DECISION_MISSING``。

    这条门 **fail-closed**：容器目录不存在同样按“缺记录”拒绝，不允许用“没有
    ``reviews/``”把门整扇关掉。

    记录形状分两条路，各自保持原判定：

    - ``codist/review@2``（:data:`codist.review_schema.SCHEMA`）：走
      :func:`_review2_gate_findings`——结论 / 字节绑定 / P0–P3 由
      ``review_checks.gates`` 判，``coverage.req_refs`` / ``coverage.ac_refs``
      逐项覆盖**已注册** PRD 机器块的全部 REQ/AC（legacy ``/blind_extraction``
      的机器等价物）；不再要求 legacy 模板段；
    - legacy 形状（``codist/prd-review@1`` / ``codist/review@1``）：保持原来的
      顶层 ``artifact`` + ``atomicity`` / ``architecture`` / ``capabilities`` /
      ``blind_extraction`` 判定（历史 PRD 版本不因此判红）。三组判定委托
      ``evaluate`` 的同一批包装函数，注册口与报告口不会各写一套。
      ``registration_at`` 从 ``prd/REGISTRY.json``（或账本 ``prd.registered``）
      注入，用来判独立抽取是否早于注册。
    """
    prd = block.get("prd")
    if not is_dict(prd) or not is_str(prd.get("id")) or not is_int(prd.get("rev")):
        return
    prd_id, revision = prd["id"], prd["rev"]
    if _already_registered(block, root):
        return
    if (prd_id, revision) in _registered_drawing_pins(root):
        return
    path = Path(root) / REVIEW_DIR / f"{prd_id}.rev{revision}.review.json"
    if not path.is_file():
        # M4 过渡：rev19 这类 adoption 之前注册的 PRD 版本只有占位（M5 才补正式评审）。
        if _m4_placeholder_waiver(root, prd_id, revision):
            return
        findings.append(drawing_finding(
            "E_DECISION_MISSING", "/prd",
            f"REQ-78/79/80/81：{prd_id} rev{revision} 还没有任何已注册图钉它，"
            f"但没有独立评审记录 {REVIEW_DIR}/{path.name}；缺记录不得注册。"
            f"{_review_fix_hint(prd_id, revision)}",
        ))
        return
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        findings.append(drawing_finding(
            "E_BLOCK_NOT_JSON", "/prd",
            f"评审记录 {path.name} 无法读取：{exc}",
        ))
        return
    except ValueError as exc:
        findings.append(drawing_finding(
            "E_BLOCK_NOT_JSON", "/prd",
            f"评审记录 {path.name} 不是合法 JSON：{exc}",
        ))
        return
    if not is_dict(record):
        findings.append(drawing_finding(
            "E_TYPE_MISMATCH", "/prd", "评审记录必须是 JSON 对象"))
        return

    from . import review_schema

    if record.get("schema") == review_schema.SCHEMA:
        # ``codist/review@2``：不再要求 legacy 模板段；用机器可核的等价判据
        # （结论 + 逐项 coverage + 字节绑定）走 ``review_checks.gates`` 同一处判定。
        findings.extend(_review2_gate_findings(root, prd_id, revision, record))
        return

    from .evaluate import (
        review_gate_architecture,
        review_gate_atomicity,
        review_gate_capabilities,
    )

    prd_block, prd_findings = read_prd_block(root, block)
    requirements = (prd_block or {}).get("requirements") or []
    try:
        drawings = [item for _drawing_id, item in iter_drawings(root)]
    except InputError:
        drawings = []
    drawing_id = block.get("drawing_id")
    if not any(item.get("drawing_id") == drawing_id for item in drawings):
        drawings.append(block)

    artifact = record.get("artifact")
    if not is_dict(artifact):
        findings.append(drawing_finding(
            "E_DECISION_INCOMPLETE", "/review/artifact",
            "REQ-78/79/80/81：评审记录缺 artifact{kind,id,rev,hash}"))
    else:
        if artifact.get("id") != prd_id or artifact.get("rev") != revision:
            findings.append(drawing_finding(
                "E_DECISION_INCOMPLETE", "/review/artifact",
                f"评审记录覆盖 {artifact.get('id')} rev{artifact.get('rev')}，"
                f"与图纸的 {prd_id} rev{revision} 不一致"))
        if is_dict(prd_block) and artifact.get("hash") != prd_hash(prd_block):
            findings.append(drawing_finding(
                "E_PRD_HASH_MISMATCH", "/review/artifact/hash",
                "REQ-78/79/80/81：评审记录的 artifact.hash 必须等于 PRD 机器块重算值"))

    registered = prd_is_registered(root, prd_id, revision)
    registration_at = prd_registration_at(root, prd_id, revision)
    checks = (
        ("REQ-78", review_gate_atomicity(record, requirements)),
        ("REQ-79", review_gate_architecture(record, requirements, drawings)["findings"]),
        ("REQ-80/81", review_gate_capabilities(
            record, drawings, registered=registered,
            registration_at=registration_at,
        )["findings"]),
    )
    for label, items in checks:
        for item in items:
            message = item["message"]
            if not any(tag in message for tag in ("REQ-78", "REQ-79", "REQ-80",
                                                  "REQ-81", "REQ-89")):
                message = f"{label}：{message}"
            findings.append(drawing_finding(item["code"], item["path"], message))


def _print_impact(report: dict[str, Any]) -> None:
    """impact 段：只输出确定性字段，按类别与 id 排序。"""
    print(f"impact: {report['prd_id']} rev{report['from_rev']}→rev{report['to_rev']}")
    categories = report.get("categories") or {}
    for name in ("statement", "criterion", "verify", "acceptance",
                 "source_refs", "glossary", "out_of_scope"):
        refs = categories.get(name) or []
        print(f"  {name}: {', '.join(refs) if refs else '-'}")
    print(f"  changed_refs: req={', '.join(report.get('req_refs') or []) or '-'}"
          f"; ac={', '.join(report.get('ac_refs') or []) or '-'}")


def scan_findings(root: str | Path = ".") -> list[dict[str, str]]:
    """只读扫描的阻断项（:func:`scan_report` 的 ``findings``）。

    每个图的顺序：里程碑门 → PRD 失效 → ARCH pin 过期（``@6``）。已收口图的历史
    pin 不进 findings（见 :func:`scan_report` 的 ``historical``）。全部只读，不写
    账本、不写产物。
    """
    return scan_report(root)["findings"]


def _print_historical(historical: list[dict[str, Any]]) -> None:
    """人读的 ``historical`` 段；没有豁免时一行都不打印（干净输出仍是 ``pass``）。"""
    if not historical:
        return
    print(f"historical: {len(historical)} 张已收口图不追溯（REQ-37 / A5 D4）")
    for item in historical:
        changed = "、".join(item.get("changed_refs") or [])
        prd = item.get("prd") or {}
        print(
            f"  {item.get('drawing_id')} rev{item.get('revision')} "
            f"钉 {prd.get('id')} rev{prd.get('rev')}（最新 rev{item.get('latest_prd_rev')}）"
            f" milestone={item.get('milestone')} closure={item.get('closure')} "
            f"changed={changed or '-'}"
        )


def _print_findings(findings: list[dict[str, str]]) -> None:
    if not findings:
        print("pass")
        return
    for item in findings:
        print(f"{item['code']} {item['path']}: {item['message']}")
        print(f"  fix: {DRAWING_CODES[item['code']].fix}")


class _ArgumentParser(argparse.ArgumentParser):
    """用法错误返回 3，不占用 2（2 表示校验拒绝）。"""

    def error(self, message: str) -> None:  # pragma: no cover - argparse 调用
        raise ValueError(message)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="{python} -m codist.prd_revision")
    subcommands = parser.add_subparsers(dest="command", required=True)
    scan = subcommands.add_parser("scan", help="只读扫描失效图与未就绪里程碑")
    scan.add_argument("--root", default=".", help="项目根目录（drawings / prd / docs 相对它定位）")
    scan.add_argument("--impact", action="store_true",
                      help="在既有 findings 之后追加七类升版影响面（REQ-66）")
    scan.add_argument("--json", action="store_true",
                      help="机器输出：findings / stale_drawings / historical")
    try:
        args = parser.parse_args(argv)
    except ValueError as exc:
        parser.print_usage(sys.stderr)
        print(f"codist.prd_revision: {exc}", file=sys.stderr)
        return 3

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    try:
        report = scan_report(args.root)
    except InputError as exc:
        print(f"codist.prd_revision: 输入不可用：{exc}", file=sys.stderr)
        return 3
    except UnicodeError as exc:
        # UnicodeDecodeError 是 ValueError 子类，不接住会以退 1 逃出 0/2/3。
        print(f"codist.prd_revision: 输入不可用：文件不是合法 UTF-8（{exc}）", file=sys.stderr)
        return 3
    except (LedgerError, OSError, RuntimeError) as exc:
        print(f"codist.prd_revision: 内部错误：{exc}", file=sys.stderr)
        return 3

    findings = report["findings"]
    try:
        impact = scan_impact(args.root)
    except (InputError, UnicodeError, OSError, RuntimeError):
        impact = None
    if args.json:
        # 一次调用一份可解析结果：影响面并在同一个对象里。
        if impact is not None:
            report["impact"] = impact
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        _print_findings(findings)
        _print_historical(report["historical"])
        if impact is not None:
            _print_impact(impact)
        elif args.impact:
            print("impact: none")
    return 2 if findings else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
