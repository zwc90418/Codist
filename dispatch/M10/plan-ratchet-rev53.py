"""R1 棘轮 rev53 候选基线生成器（只读 + 只写 dispatch/M10/ 下的候选文件）。

背景：`arch check` 现在红 4 条——`drawing.py` 1519→1650、`closure.py` 1438→1476、
`ledger_shapes.py` 443→517（增长无审批）、`worker.py` 403 未入基线。操作员 2026-11-30T08:18+08:00
授权：单个文件增长 ≤ 基线 +50%，由督导逐例裁量；ARCH 升版时机由督导自排。

本脚本只做「算」，不做「登记」：
  1. 用 rev52 marker 校验基线字节格式（复算 sha 必须等于 marker 里的 sha）；
  2. 实测全仓源码行数；
  3. 生成 rev53 候选基线（含 growth 审批行）；
  4. 打印 marker 行、changes、`grant.recorded` 的精确 reason 与事件模板。

真正登记（三个动作，缺一不可）：
  1. 把候选基线落到 `arch/ratchet-baselines/ARCH-0001.rev53.json`；
  2. ARCH 正文升 rev53 并把 marker 指向它（另需 ARCH 评审记录，`arch register` 默认判占位）；
  3. 先写 `grant.recorded`（object={arch, ARCH-0001, 53}，reason 逐字照本脚本输出，
     expires_at 必须晚于登记时刻），再 `py -X utf8 -m codist.arch register arch/ARCH-0001.md`。

用法：
    py -X utf8 dispatch/M10/plan-ratchet-rev53.py            # 只打印
    py -X utf8 dispatch/M10/plan-ratchet-rev53.py --emit     # 另把候选基线写进 dispatch/M10/
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_ratchet as ratchet  # noqa: E402
from codist import ratchet_inputs  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

TZ = timezone(timedelta(hours=8))
OWNER = "supervisor"
CAPABILITY = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"

# 本版需要预留增长余量的文件（默认空）：rev53 的定位是「把已发生的增长冻结到实测」，
# 不是「提前发放额度」。操作员 2026-11-30T08:18+08:00 授权的「单文件 ≤ +50%」是**未来**
# 增长的上限，用一次批一次（批的时候把文件加进这个元组，approval.lines = ceil(实测 × 1.5)）。
# 现在没有待批的：T04 的越线文件都已经长完了，冻结到实测即可让 arch check 转绿。
GROWTH = ()


def measured_lines() -> dict[str, int]:
    return {path.relative_to(ROOT).as_posix(): len(ratchet_inputs.read_text(path).splitlines())
            for path in ratchet_inputs.source_paths(ROOT)}


def baseline_bytes(baseline: dict) -> bytes:
    """与已注册 rev52 快照同格式：2 空格缩进、键排序、UTF-8、结尾换行。"""
    return (json.dumps(baseline, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit", action="store_true", help="把候选基线与事件模板写进 dispatch/M10/")
    parser.add_argument("--revision", type=int, default=53)
    args = parser.parse_args()

    arch_text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    parent_marker = ratchet.parse_marker(arch_text)
    if parent_marker is None:
        print("没有 rev52 marker，无法取父基线"); return 2
    parent = ratchet._fixed_baseline(ROOT, parent_marker)
    parent_sha = parent_marker["sha256"]
    working = ratchet_inputs.read_baseline_bytes(ROOT / ratchet.WORKING_BASELINE)
    print(f"父基线 {parent_marker['path']} sha={parent_sha[:16]}… 条目 {len(parent)}")
    print(f"工作基线 arch/ratchet.json sha={ratchet_inputs.hash_bytes(working)[:16]}… "
          f"（与父基线{'一致' if ratchet_inputs.hash_bytes(working) == parent_sha else '不一致'}）")

    measured = measured_lines()
    child: dict[str, dict] = {}
    stamp = datetime.now(TZ).replace(microsecond=0).isoformat()
    for path, lines in sorted(measured.items()):
        if lines <= ratchet.LINE_LIMIT:
            continue
        row: dict = {"lines": lines, "owner": OWNER}
        if path in GROWTH:
            row["approval"] = {"by": "supervisor", "at": stamp, "capability_ref": CAPABILITY,
                               "lines": -(-lines * 3 // 2)}
        child[path] = row

    raw = baseline_bytes(child)
    sha = ratchet_inputs.hash_bytes(raw)
    path = f"arch/ratchet-baselines/ARCH-0001.rev{args.revision}.json"
    marker = {"path": path, "sha256": sha}
    changes = ratchet._changes(parent, child)
    reason = ratchet._reason(marker, parent_sha, changes)

    print(f"\n候选基线 {path}")
    print(f"  sha256 = {sha}")
    print(f"  条目 {len(child)}（父 {len(parent)}），超 400 行文件 {len(child)}")
    print(f"  marker 行：<!-- codist-ratchet-baseline@1 path={path} sha256={sha} -->")
    print("\nchanges（父 → 子：允许行数）：")
    for change in changes:
        print(f"  {change['path']}: {change['from']} → {change['to']}")
    print("\n增长审批（operator 50% 额度）：")
    for name, row in child.items():
        if "approval" in row:
            print(f"  {name}: 实测 {row['lines']} → 上限 {row['approval']['lines']} "
                  f"(+{row['approval']['lines'] - row['lines']})")
    print("\n--- grant.recorded 事件（reason 必须逐字一致）---")
    event = {
        "type": "grant.recorded",
        "object": {"kind": "arch", "id": "ARCH-0001", "rev": args.revision},
        "payload": {
            "object": {"kind": "arch", "id": "ARCH-0001", "revision": args.revision},
            "reason": reason,
            "expires_at": "2026-12-31T23:59:59+08:00",
            "authorization": CAPABILITY,
            "scope": {"kind": "ratchet_headroom@1", "milestone": "M10A"},
        },
    }
    print(json.dumps(event, ensure_ascii=False, indent=2, sort_keys=True))

    if args.emit:
        target = ROOT / "dispatch" / "M10" / f"ratchet-rev{args.revision}.json"
        target.write_bytes(raw)
        print(f"\n已写候选基线 {target.relative_to(ROOT).as_posix()}（{len(raw)} B）")
        (ROOT / "dispatch" / "M10" / f"ratchet-rev{args.revision}.grant.json").write_text(
            json.dumps(event, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"已写事件模板 dispatch/M10/ratchet-rev{args.revision}.grant.json")
    else:
        print("\n（未落盘；加 --emit 才写 dispatch/M10/ 候选）")

    if not changes:
        print("\n注意：changes 为空 → 只是收紧/冻结，无需 grant 授权；但注册门仍要求 gate 通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
