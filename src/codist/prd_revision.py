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
from .drawing_codes import DRAWING_CODES, drawing_finding
from .drawing_parse import parse_document as parse_drawing_document
from .drawing_prd import read_prd_block
from .drawing_registry import load_registry as load_drawing_registry
from .drawing_schema import is_dict, is_str
from .ledger_store import Ledger, LedgerError
from .prd_parse import parse_document as parse_prd_document
from .prd_registry import load_registry as load_prd_registry

PLAN_PATH = Path("docs") / "plan.milestones.json"
DRAWING_GLOB = "DRW-*.md"
CLOSED_EVENT = "milestone.closed"
#: 收口器图的引导期例外：只跳「前置未收口」，不跳「未知里程碑」与「钉最新」。
#: 到期日 = M1 收口（DEC-10）。
BOOTSTRAP: dict[str, str] = {"DRW-0003": "DEC-10"}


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
    """单图求交：返回 ``E_PRD_HASH_MISMATCH`` findings（空 = 不失效）。"""
    prd = block.get("prd")
    scope = block.get("scope")
    if not (is_dict(prd) and is_dict(scope)):
        return []
    prd_id = prd.get("id")
    pinned = prd.get("rev")
    if not is_str(prd_id) or not isinstance(pinned, int) or isinstance(pinned, bool):
        return []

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
    scope_refs = set(_str_items(scope.get("req_refs"))) | set(
        _str_items(scope.get("ac_refs"))
    )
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


def _load_plan(root: str | Path) -> tuple[list[dict[str, Any]] | None, str]:
    """读 ``docs/plan.milestones.json``；坏掉返回 (None, 原因)，不许静默跳过。"""
    path = Path(root) / PLAN_PATH
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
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
    return [item for item in milestones if is_dict(item)], ""


def _closed_milestones(root: str | Path) -> tuple[set[str], str]:
    """已收口里程碑集合；账本不可读时返回原因（按未收口处理）。"""
    try:
        events = Ledger(root).events()
    except (LedgerError, OSError) as exc:
        return set(), f"账本不可读：{exc}"
    closed: set[str] = set()
    for event in events:
        if not is_dict(event) or event.get("type") != CLOSED_EVENT:
            continue
        payload = event.get("payload")
        if is_dict(payload) and is_str(payload.get("milestone_id")):
            closed.add(payload["milestone_id"])
    return closed, ""


def _check_new_revision_pins_latest(
    block: dict[str, Any], findings: list[dict[str, str]], root: str | Path
) -> None:
    """真升版（revision > registry 最大 revision）必须钉最新已注册 PRD。"""
    drawing_id = block.get("drawing_id")
    revision = block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
        return
    entries = load_drawing_registry(root)
    revisions = [
        entry["revision"]
        for entry in entries
        if is_dict(entry)
        and entry.get("drawing_id") == drawing_id
        and isinstance(entry.get("revision"), int)
    ]
    if not revisions or revision <= max(revisions):
        # 未注册过的首版没有「升级」事实可比；已注册版本的重复校验不判（REQ-37）。
        return
    prd = block.get("prd")
    if not is_dict(prd) or not is_str(prd.get("id")):
        return
    latest, latest_hash = _latest_prd(root, prd["id"])
    if prd.get("rev") != latest or prd.get("hash") != latest_hash:
        message = (
            f"新 revision 必须钉最新已注册的 PRD rev{latest}"
            f"（{drawing_id} rev{revision} 当前钉 rev{prd.get('rev')}）"
        )
        findings.append(drawing_finding("E_PRD_HASH_MISMATCH", "/prd", message))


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
        if pending and not (is_str(drawing_id) and drawing_id in BOOTSTRAP):
            detail = "；账本不可读，无法确认收口" if ledger_error else ""
            findings.append(
                drawing_finding(
                    "E_MILESTONE_NOT_READY",
                    "/milestone",
                    f"{milestone_id} 的前置里程碑 {'、'.join(pending)} 尚未收口{detail}",
                )
            )
    _check_new_revision_pins_latest(block, findings, root)


def scan_findings(root: str | Path = ".") -> list[dict[str, str]]:
    """只读扫描：同一图内里程碑 findings 在失效 findings 之前，图 id 升序。"""
    findings: list[dict[str, str]] = []
    for drawing_id, block in iter_drawings(root):
        check_milestone(block, findings, root)
        findings.extend(_stale_findings(root, drawing_id, block))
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
    except (LedgerError, OSError, RuntimeError) as exc:
        print(f"codist.prd_revision: 内部错误：{exc}", file=sys.stderr)
        return 3

    _print_findings(findings)
    return 2 if findings else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
