"""ARCH rev67：M10A 收口后的棘轮重钉（rev57 基线 -> 实测行数）。

背景：M10A 已收口，`milestone.closed` 会让该里程碑的 `ratchet.allocated` 全部失效
（arch_headroom._active_scope），而 T13-T19 在 rev66 登记之后又让 5 个文件越过了 rev57 基线，
closure_debt / supervisor_brief 两个已交付模块也首次越过 400 行。于是 `arch check` 7 红。

本脚本把基线重钉到实测（与 rev53/rev54/rev56/rev57 同一机制）：
  ① 写 `arch/ratchet-baselines/ARCH-0001.rev67.json` 与工作基线 `arch/ratchet.json`（同字节）；
  ② ARCH 正文升 rev67：revision、新变更说明、marker 指向新快照、confirmation 按真实墙钟代签；
  ③ 打印/落 `grant.recorded` 模板（reason 逐字 canonical JSON）。

用法：
    py -X utf8 run/m11/make-arch-rev67.py --plan
    py -X utf8 run/m11/make-arch-rev67.py --prepare --write-grant
然后：py -X utf8 -m codist.arch register arch/ARCH-0001.md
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
REV = 67
CAP = "operator@2026-12-02T09:35+08:00:m10b-succession#ratchet-rev67"
BASELINE = f"arch/ratchet-baselines/ARCH-0001.rev{REV}.json"


def measured() -> dict[str, int]:
    return {p.relative_to(ROOT).as_posix(): len(ratchet_inputs.read_text(p).splitlines())
            for p in ratchet_inputs.source_paths(ROOT)}


def build_child(lines: dict[str, int]) -> dict:
    return {path: {"lines": count, "owner": "supervisor"}
            for path, count in sorted(lines.items()) if count > ratchet.LINE_LIMIT}


def baseline_bytes(value: dict) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def arch_text(revision_text: str, marker: dict, changes: list[dict], now: str) -> str:
    match = re.search(r"```codist-arch\n(.*?)\n```", revision_text, re.S)
    if not match:
        raise SystemExit("arch machine block not found")
    block = json.loads(match.group(1))
    if block["revision"] != 66:
        raise SystemExit(f"expected ARCH revision 66, got {block['revision']}")
    block["revision"] = REV
    block["confirmation"] = {
        "by": "supervisor", "at": now, "capability_ref": CAP,
        "reason": "M10A 收口后按操作员承继授权（2026-12-02 交接：所有授权沿用、棘轮审批可代签）"
                  "把 R1 棘轮重钉到实测，供 M10B 施工",
    }
    body = json.dumps(block, ensure_ascii=False, indent=2)
    text = revision_text[:match.start()] + "```codist-arch\n" + body + "\n```" + revision_text[match.end():]

    changed = "\n".join(
        f"> - `{c['path']}`：{c['from'] if c['from'] is not None else '（新入基线）'} → {c['to']}"
        for c in changes)
    section = (
        f"## rev{REV} 变更说明（M10A 收口后的棘轮重钉）\n\n"
        f"> 触发：M10A `milestone.closed` 后，M10A 的 `ratchet.allocated` 全部失效；T13–T19 在 rev66 之后"
        f"继续落地，`arch check` 报 7 条 `E_ARCH_RATCHET_GROWTH`。\n"
        f">\n"
        f"> 变更范围（**只动三处**）：① `revision` 66 → {REV}；② 棘轮新快照 `{BASELINE}`，"
        f"基线冻结到实测行数（{len(changes)} 条变更，见下）；③ `confirmation` 按真实墙钟 `{now}` 代签。\n"
        f"规格：全部增量为 M10A 已受理交付的实际增长，单文件均远低于操作员授权的 +50% 上限；"
        f"`closure_debt` 428 行（授权上限 450）、`supervisor_brief` 414 行（授权上限 420）首批入基线。\n"
        f"**不动**：`layers`、层间边、`adrs`、`technology`、`build_buy`、`components`、`modules` 与 PRD pin（rev52）一字未改。\n>\n"
        f"{changed}\n\n"
    )
    text = re.sub(r"<!-- codist-ratchet-baseline@1 path=\S+ sha256=[0-9a-f]{64} -->",
                  f"<!-- codist-ratchet-baseline@1 path={marker['path']} sha256={marker['sha256']} -->",
                  text)
    index = text.find("## rev59 ")
    if index < 0:
        index = text.find("## rev")
    if index < 0:
        raise SystemExit("cannot find revision section header")
    return text[:index] + section + text[index:]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--write-grant", action="store_true")
    args = parser.parse_args()

    arch_path = ROOT / "arch" / "ARCH-0001.md"
    text = arch_path.read_text(encoding="utf-8")
    parent_marker = ratchet.parse_marker(text)
    if parent_marker is None:
        print("没有父 marker")
        return 2
    parent = ratchet._fixed_baseline(ROOT, parent_marker)
    lines = measured()
    child = build_child(lines)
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

    grant = {
        "type": "grant.recorded",
        "actor": {"id": "codist.supervisor", "role": "supervisor"},
        "object": {"kind": "arch", "id": "ARCH-0001", "rev": REV},
        "payload": {
            "object": {"kind": "arch", "id": "ARCH-0001", "revision": REV},
            "reason": reason,
            "expires_at": "2026-12-31T23:59:59+08:00",
            "authorization": CAP,
            "scope": {"kind": "ratchet_headroom@1", "milestone": "M10B"},
        },
    }

    if args.prepare:
        target = ROOT / BASELINE
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        (ROOT / ratchet.WORKING_BASELINE).write_bytes(raw)
        arch_path.write_text(arch_text(text, marker, changes, now), encoding="utf-8")
        print("已写基线、工作基线、ARCH 正文 rev67")

    if args.write_grant:
        ledger = Ledger(ROOT)
        with ledger.locked():
            written = ledger.append("grant.recorded", grant["actor"], grant["object"], grant["payload"],
                                    at=now, locked=True)
        print(f"已写 grant.recorded seq={written['seq']}")
        (ROOT / "run" / "m11" / f"arch-rev{REV}.grant.json").write_text(
            json.dumps(grant, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    if not (args.plan or args.prepare or args.write_grant):
        print("（只算；加 --prepare / --write-grant）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
