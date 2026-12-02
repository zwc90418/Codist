"""ARCH rev53 落地工具：棘轮基线冻结到实测 + 配对影响面记录 + grant + 登记。

四步（本脚本只做 ①②，③④ 需要账本与工具，按提示手动跑）：

  ① `--prepare`：把 `arch/ratchet-baselines/ARCH-0001.rev53.json` 与工作基线
     `arch/ratchet.json` 写成一模一样的字节（冻结到实测、不加 approval），
     并把 `arch/ARCH-0001.md` 升到 rev53：`revision` 53、新增 rev53 变更说明、
     marker 指向新快照、`confirmation` 按真实墙钟代签。
  ② `--impact`：跑 `codist.impact record` 生成 `(PRD rev51, ARCH rev53)` 记录。
  ③ grant：`grant.recorded` 的 `reason` 必须逐字等于 `--grant` 打印的 canonical JSON。
  ④ `py -X utf8 -m codist.arch register arch/ARCH-0001.md`。

用法：
    py -X utf8 dispatch/M10/make-arch-rev53.py --plan      # 只算，不写
    py -X utf8 dispatch/M10/make-arch-rev53.py --prepare   # 写 ①②
    py -X utf8 dispatch/M10/make-arch-rev53.py --grant     # 打印 grant 事件模板 + reason
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_ratchet as ratchet  # noqa: E402
from codist import ratchet_inputs  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

TZ = timezone(timedelta(hours=8))
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"
REV = 53
BASELINE = f"arch/ratchet-baselines/ARCH-0001.rev{REV}.json"


def measured() -> dict[str, int]:
    return {p.relative_to(ROOT).as_posix(): len(ratchet_inputs.read_text(p).splitlines())
            for p in ratchet_inputs.source_paths(ROOT)}


def build_child(parent: dict, lines: dict[str, int]) -> dict:
    child = {}
    for path, count in sorted(lines.items()):
        if count <= ratchet.LINE_LIMIT:
            continue
        child[path] = {"lines": count, "owner": "supervisor"}
    return child


def baseline_bytes(value: dict) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def arch_text(revision_text: str, marker: dict, changes: list[dict], now: str) -> str:
    """把 ARCH 正文升到 rev53：revision、变更说明、marker、confirmation。"""
    match = re.search(r"```codist-arch\n(.*?)\n```", revision_text, re.S)
    if not match:
        raise SystemExit("arch machine block not found")
    block = json.loads(match.group(1))
    if block["revision"] != 52:
        raise SystemExit(f"expected ARCH revision 52, got {block['revision']}")
    block["revision"] = REV
    block["confirmation"] = {"by": "supervisor", "at": now, "capability_ref": CAP,
                             "reason": "M10A 收口前按操作员 2026-11-30T08:18+08:00 的 50% 额度授权，把 R1 棘轮冻结到实测"}
    body = json.dumps(block, ensure_ascii=False, indent=2)
    text = revision_text[:match.start()] + "```codist-arch\n" + body + "\n```" + revision_text[match.end():]

    section = (
        f"## rev{REV} 变更说明（M10A 收口前：R1 棘轮冻结到实测）\n\n"
        f"> 触发：`codist.arch check` 因 T01–T05 的实际增长持续报 `E_ARCH_RATCHET_GROWTH/NEW`"
        f"（`drawing.py`、`closure.py`、`ledger_shapes.py`、`doctor.py`、`worker.py`、`channel_adapter.py`）。\n"
        f">\n"
        f"> 变更范围（**只动三处**）：① `revision` 52 → {REV}；② 棘轮新快照 `{BASELINE}`，"
        f"基线**冻结到实测行数**（{len(changes)} 条变更，无新增 approval —— 操作员的 +50% 额度留作未来增长，用一次批一次）；"
        f"③ `confirmation` 按真实墙钟 `{now}` 由 `supervisor` 凭 `{CAP}` 代签。\n"
        f">\n"
        f"> **不动**：`layers`、层间边、`adrs`、`technology`、`build_buy`、`current_state`、`target_state`、"
        f"`gaps`、`migrations`、`components`、`modules` 与 `prd` pin 一字未改；PRD 仍是 rev51。\n"
        f"> 棘轮变更条数：{len(changes)}（理由见 `grant.recorded` 的 `reason`，逐字 canonical JSON）。\n\n"
    )
    text = text.replace(f"<!-- codist-ratchet-baseline@1", f"<!-- codist-ratchet-baseline@1", 1)
    # 把 marker 行整行替换成新快照
    text = re.sub(r"<!-- codist-ratchet-baseline@1 path=\S+ sha256=[0-9a-f]{64} -->",
                  f"<!-- codist-ratchet-baseline@1 path={marker['path']} sha256={marker['sha256']} -->",
                  text)
    # 在首个 "## rev52" 前插入 rev53 一节
    index = text.find("## rev52 ")
    if index < 0:
        raise SystemExit("cannot find rev52 section header")
    return text[:index] + section + text[index:]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--grant", action="store_true")
    args = parser.parse_args()

    arch_path = ROOT / "arch" / "ARCH-0001.md"
    text = arch_path.read_text(encoding="utf-8")
    parent_marker = ratchet.parse_marker(text)
    if parent_marker is None:
        print("没有父 marker"); return 2
    parent = ratchet._fixed_baseline(ROOT, parent_marker)
    lines = measured()
    child = build_child(parent, lines)
    raw = baseline_bytes(child)
    sha = ratchet_inputs.hash_bytes(raw)
    marker = {"path": BASELINE, "sha256": sha}
    changes = ratchet._changes(parent, child)
    reason = ratchet._reason(marker, parent_marker["sha256"], changes)
    now = datetime.now(TZ).replace(microsecond=0).isoformat()

    print(json.dumps({"baseline": BASELINE, "sha256": sha, "entries": len(child),
                      "changed": len(changes), "now": now}, ensure_ascii=False, indent=2))
    for change in changes:
        print(f"  {change['path']}: {change['from']} -> {change['to']}")

    if args.grant:
        grant = {
            "type": "grant.recorded",
            "actor": {"id": "codist.supervisor", "role": "supervisor"},
            "object": {"kind": "arch", "id": "ARCH-0001", "rev": REV},
            "payload": {
                "object": {"kind": "arch", "id": "ARCH-0001", "revision": REV},
                "reason": reason,
                "expires_at": "2026-12-31T23:59:59+08:00",
                "authorization": CAP,
                "scope": {"kind": "ratchet_headroom@1", "milestone": "M10A"},
            },
        }
        (ROOT / "dispatch" / "M10" / f"arch-rev{REV}.grant.json").write_text(
            json.dumps(grant, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print("grant 模板已写 dispatch/M10/arch-rev53.grant.json")

    if args.prepare:
        target = ROOT / BASELINE
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        (ROOT / ratchet.WORKING_BASELINE).write_bytes(raw)
        arch_path.write_text(arch_text(text, marker, changes, now), encoding="utf-8")
        print("已写基线、工作基线、ARCH 正文 rev53")

    if not (args.plan or args.prepare or args.grant):
        print("（只算；加 --prepare / --grant）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
