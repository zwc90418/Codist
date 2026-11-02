"""里程碑划分：agent 写提案，校验器写产物，确认落账。

契约与图纸同构：提案是 markdown 加一个 `codist-milestones` 机器块，校验器独占写
``docs/plan.milestones.json``。划分是图纸的输入，没确认就不该出图。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from .canonical import prd_hash
from .ledger_core import EVENT_TYPES
from .ledger_store import Ledger, LedgerBusy, LedgerError
from .prd_parse import parse_document as parse_prd

SCHEMA = "codist/milestones@1"
FENCE = "codist-milestones"
PLAN_SCHEMA = "codist/plan-milestones@1"
PLAN_PATH = Path("docs") / "plan.milestones.json"
MILESTONE_ID = r"M\d{1,2}"
TOP_REQUIRED = ("schema", "prd", "milestones")
MILESTONE_REQUIRED = ("id", "title", "after", "from_state", "to_state", "req_refs")
MILESTONE_KEYS = frozenset(MILESTONE_REQUIRED) | {"status"}

#: 每个码都必须带可执行的下一步（同 ``codist.codes`` 的约定）。
CODES: dict[str, str] = {
    "E_MS_BLOCK_MISSING": "在正文后加恰好一个 ```codist-milestones 围栏，围栏内放 JSON 对象",
    "E_MS_BLOCK_DUPLICATE": "删掉多余围栏，只保留一个",
    "E_MS_NOT_JSON": "按 JSON 语法修正：去掉注释与尾逗号，检查引号配对",
    "E_MS_SCHEMA_UNKNOWN": '把 schema 改成 "codist/milestones@1"',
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
}


def _finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message, "fix": CODES[code]}


def parse_document(text: str) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    findings: list[dict[str, str]] = []
    fences = text.count("```" + FENCE)
    if fences == 0:
        return None, [_finding("E_MS_BLOCK_MISSING", "/", "没有 codist-milestones 机器块")]
    if fences > 1:
        return None, [_finding("E_MS_BLOCK_DUPLICATE", "/", "机器块出现了不止一次")]
    body = text.split("```" + FENCE, 1)[1]
    raw = body.split("```", 1)[0]
    try:
        block = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, [_finding("E_MS_NOT_JSON", "/", f"机器块不是合法 JSON：{exc.msg}")]
    if not isinstance(block, dict):
        return None, [_finding("E_MS_NOT_JSON", "/", "机器块必须是 JSON 对象")]
    return block, findings


def _require(item: dict[str, Any], keys: tuple[str, ...], path: str) -> list[dict[str, str]]:
    return [
        _finding("E_MS_FIELD_MISSING", f"{path}/{key}", f"缺少字段 {key}")
        for key in keys
        if key not in item
    ]


def validate(block: dict[str, Any], requirements: list[str]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    if block.get("schema") != SCHEMA:
        findings.append(_finding("E_MS_SCHEMA_UNKNOWN", "/schema", f"schema 必须是 {SCHEMA}"))
    findings.extend(_require(block, TOP_REQUIRED, ""))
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
    milestone_map: dict[str, str] = {}
    milestones = []
    for item in block["milestones"]:
        refs = item.get("req_refs") or []
        for req in refs:
            milestone_map[req] = item["id"]
        milestones.append(
            {
                "id": item["id"],
                "scope": item.get("title", ""),
                "after": item.get("after", []),
                "from_state": item.get("from_state", ""),
                "to_state": item.get("to_state", ""),
            }
        )
    return {
        "schema": PLAN_SCHEMA,
        "prd": block["prd"],
        "milestones": milestones,
        "requirement_milestone": dict(sorted(milestone_map.items())),
    }


def next_rev(events: list[dict[str, Any]]) -> int:
    """从账本推导下一次 plan 版本：已有 ``milestones.confirmed`` 的最大 ``object.rev`` +1。

    确认事件只由 validator 写，所以 rev 只可能由本模块递增；账本里还没有确认事件时
    从 1 开始。不是整数或小于 1 的 rev 不参与推导（写者不会产生它，篡改由账本校验拒绝）。
    """
    revisions: list[int] = []
    for event in events:
        if event.get("type") != "milestones.confirmed":
            continue
        obj = event.get("object")
        if not isinstance(obj, dict):
            continue
        rev = obj.get("rev")
        if isinstance(rev, int) and not isinstance(rev, bool) and rev >= 1:
            revisions.append(rev)
    return max(revisions, default=0) + 1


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


def check(block: dict[str, Any], prd_block: dict[str, Any], requirements: list[str]) -> list[dict[str, str]]:
    findings = validate(block, requirements)
    prd = block.get("prd")
    if isinstance(prd, dict) and prd_block:
        if prd.get("id") != prd_block.get("prd_id") or prd.get("rev") != prd_block.get("revision"):
            findings.append(
                _finding("E_MS_PRD_MISMATCH", "/prd", "钉的 PRD 版本与正文不一致")
            )
        elif prd.get("hash") != prd_hash(prd_block):
            findings.append(_finding("E_MS_PRD_MISMATCH", "/prd/hash", "prd.hash 与重算值不符"))
    return findings


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codist.milestones", description="里程碑划分")
    parser.add_argument("command", choices=("propose", "check", "confirm"))
    parser.add_argument("file", nargs="?", default="docs/MILESTONES.draft.md")
    parser.add_argument("--root", default=".")
    parser.add_argument("--prd", default="", help="显式指定 PRD 路径（AC-29 的命令形态）")
    parser.add_argument("--json", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    root = Path(args.root)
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
    block, parse_findings = parse_document(path.read_text(encoding="utf-8"))
    findings = parse_findings or check(block or {}, prd_block, requirements) + prd_findings

    if args.command == "check" or findings:
        if args.json:
            print(json.dumps(findings, ensure_ascii=False, indent=2))
        else:
            for item in findings:
                print(f"{item['code']} {item['path']}: {item['message']}")
                print(f"  fix: {item['fix']}")
        return 2 if findings else 0

    try:
        ledger = Ledger(root)
        # 先过读取面；账本读取与追加的拒绝都必须发生在写产物之前。
        events = ledger.events()
        plan = plan_document(block)
        event = ledger.append(
            "milestones.confirmed",
            {"role": "validator", "id": "codist.milestones"},
            {"kind": "milestone", "id": "PLAN", "rev": next_rev(events)},
            {
                "prd_id": plan["prd"]["id"],
                "prd_rev": plan["prd"]["rev"],
                "milestone_count": len(plan["milestones"]),
                "requirement_count": len(plan["requirement_milestone"]),
            },
        )
        target = root / PLAN_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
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
    print(f"已写 {PLAN_PATH}：{len(plan['milestones'])} 个里程碑，{len(plan['requirement_milestone'])} 条需求")
    print(f"账本事件 {event['type']} seq={event['seq']}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
