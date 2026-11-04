"""PRD 版本绑定、失效求交与里程碑门（DRW-0002 / T05）。

三条判定：

- :func:`changed_refs`：两版 PRD 机器块之间新增、删除、改动的 REQ / AC；
- :func:`stale_drawings`：图的 scope 与变更求交，非空即失效。**不追溯历史**：
  旧图读它钉的那一版产物（``drawing_prd.read_prd_block``），不重算历史哈希；
- :func:`check_milestone`：``docs/plan.milestones.json`` 可读 → milestone 存在 →
  前置里程碑已收口（收口器 ``DRW-0003`` 的引导期例外，DEC-10）→ 真升版必须钉最新。

``scan`` 是只读入口：不写账本、不写 ``docs/plan.milestones.json``、不写任何产物。

退出码：0 全绿 / 2 有 findings / 3 输入问题（含参数错误）；参数错误不占用 2。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Sequence

from .canonical import canonical_bytes, prd_hash
from .declarations import schema_version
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
#: 收口器图的引导期例外：只跳「前置未收口」，不跳「未知里程碑」与「钉最新」。
#: 到期 = M1 收口；届时删除整个表（DEC-10）。
BOOTSTRAP: dict[str, str] = {"DRW-0003": "DEC-10"}
BOOTSTRAP_MILESTONE = "M1"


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


def changed_refs(old: dict[str, Any], new: dict[str, Any]) -> dict[str, list[str]]:
    """两版 PRD 之间新增、删除、改动的 REQ / AC，按 id 升序。

    REQ 的改动只认 ``statement``；AC 的改动是 ``criterion`` 或 ``verify`` 任一变化。
    新增与删除都算改动。返回 ``{"req_refs": [...], "ac_refs": [...]}``。
    """
    if not is_dict(old) or not is_dict(new):
        raise TypeError("changed_refs 只接受 PRD 机器块（dict）")
    old_reqs = _keyed(old.get("requirements"), "req_id")
    new_reqs = _keyed(new.get("requirements"), "req_id")
    reqs = set(old_reqs) ^ set(new_reqs)
    for ref in set(old_reqs) & set(new_reqs):
        if canonical_bytes(old_reqs[ref].get("statement")) != canonical_bytes(
            new_reqs[ref].get("statement")
        ):
            reqs.add(ref)

    old_acs = _keyed(old.get("acceptance"), "ac_id")
    new_acs = _keyed(new.get("acceptance"), "ac_id")
    acs = set(old_acs) ^ set(new_acs)
    for ref in set(old_acs) & set(new_acs):
        before, after = old_acs[ref], new_acs[ref]
        if canonical_bytes(before.get("criterion")) != canonical_bytes(
            after.get("criterion")
        ) or canonical_bytes(before.get("verify")) != canonical_bytes(after.get("verify")):
            acs.add(ref)
    return {"req_refs": sorted(reqs), "ac_refs": sorted(acs)}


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


def _stale_findings(
    root: str | Path, drawing_id: str, block: dict[str, Any]
) -> list[dict[str, str]]:
    """单图求交：返回 ``E_PRD_HASH_MISMATCH`` findings（空 = 不失效）。

    ``prd`` / ``scope`` 的形状判不了就退 3（:class:`InputError`），不许静默当成「不失效」。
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
        return []

    new_block, new_findings = read_prd_block(root, {"prd": {"id": prd_id, "rev": latest}})
    if new_block is None or new_findings:
        raise InputError(
            _failure_text(f"{prd_id} rev{latest} 的机器块读不到", new_findings)
        )
    change = changed_refs(old_block, new_block)
    changed = set(change["req_refs"]) | set(change["ac_refs"])
    hit = sorted(scope_refs & changed)
    if not hit:
        return []
    message = (
        f"{drawing_id} 钉 {prd_id} rev{pinned}，rev{pinned}→rev{latest} 的变更命中本图 scope："
        f"{'、'.join(hit)}；需升 revision 重钉 rev{latest}"
    )
    return [drawing_finding("E_PRD_HASH_MISMATCH", "/prd", message)]


def stale_drawings(root: str | Path = ".") -> list[dict[str, str]]:
    """逐图求交：scope 与变更 REQ/AC 相交即失效；结果按图 id 升序。"""
    findings: list[dict[str, str]] = []
    for drawing_id, block in iter_drawings(root):
        findings.extend(_stale_findings(root, drawing_id, block))
    return findings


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
    """里程碑门：plan 可读 → milestone 存在 → 前置收口（含例外）→ 钉最新。"""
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
    block: dict[str, Any], latest: dict[str, int]
) -> list[dict[str, str]]:
    """``@6`` 图纸钉的 ARCH revision 旧于最新已注册 revision → ``E_ARCH_STALE``。

    ``@1``–``@5`` 没有 pin，不判（只读兼容）。pin 缺失/形状不对不在只读扫描里
    重复报：那是注册门的 ``E_ARCH_PIN_*``，``drawing check`` 会给。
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
    return [
        drawing_finding(
            "E_ARCH_STALE",
            "/architecture/arch/revision",
            f"本图钉 {arch_id} rev{pinned}，已注册最新是 rev{newest}；"
            f"需升 drawing revision 重钉 rev{newest}",
        )
    ]


def scan_findings(root: str | Path = ".") -> list[dict[str, str]]:
    """只读扫描：同一图内里程碑 findings 在失效 findings 之前，图 id 升序。

    每个图的顺序：里程碑门 → PRD 失效 → ARCH pin 过期（``@6``）。全部只读，
    不写账本、不写产物。
    """
    findings: list[dict[str, str]] = []
    latest_arch = arch_latest_revisions(root)
    for drawing_id, block in iter_drawings(root):
        check_milestone(block, findings, root)
        findings.extend(_stale_findings(root, drawing_id, block))
        findings.extend(_arch_stale_findings(block, latest_arch))
    return findings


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
        findings = scan_findings(args.root)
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

    _print_findings(findings)
    return 2 if findings else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
