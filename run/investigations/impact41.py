"""Write the impact@2 record for the (PRD rev41, ARCH rev46) pair.

Only the PRD pin moves: REQ-142's delta-prior clause was amended (repair rounds reuse
the task's most recent report) plus AC-167/c11. No ARCH surface changes.
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import impact_cone  # noqa: E402

ROOT = Path(r"F:\codist")
AT = datetime.now().astimezone().isoformat(timespec="seconds")
DEFENSES = ROOT / "dispatch/M9/impact41-defenses.json"
DEFENSES.write_text(json.dumps({
    "contract_break": [
        {
            "kind": "task",
            "target": "DRW-0021/T06",
            "verdict": "no_break",
            "rationale": (
                "DRW-0021/T06 是 M7 已收口的评审合同任务，它按旧口径（同派发紧邻上一轮）交付并已验收。"
                "本次只把 REQ-142 的前报来源从「同派发上份」放宽到「同任务最近一份（可跨派发、不得跳轮）」，"
                "是新增可用路径，不是替换：同派发紧邻上一轮仍然合法，既有报告与验收用例一字不改，"
                "已完成的转移与历史评审记录都不改写。因此该任务已交付的契约不受破坏。"
            ),
            "evidence": "drawings/DRW-0021.md",
        },
    ],
    "scope_drift": (
        "本版只改 PRD rev41 的一条需求口径：REQ-142 的 delta 前报从「同派发同任务上份落盘报告」改为"
        "「同任务最近一份（可跨派发、不跳轮）」，并给 AC-167 增 c11 覆盖该口径；其余 180 条 REQ 与 206 条 AC "
        "逐字不变，goal/out_of_scope/undecided 零改动。ARCH 侧没有新模块、新层、新层间边、ADR 或 technology 变更，"
        "ARCH 仍 rev46，所以本条 impact 只把钉住的 PRD 从 rev40 挪到 rev41。口子来自操作员 2026-11-27 的裁定 A"
        "（修复轮沿用增量评审、不做全量重审）：旧口径下每次修复都是新派发，前报绑定只认同派发，"
        "导致 27 轮代码评审全部退回 baseline 全量重审；新口径把「不得跳轮」写成硬约束，"
        "跳轮或指定更早一轮仍被拒。"
    ),
    "silent_degrade": (
        "没有降级路径：本版不改任何运行时判定代码、错误码或门禁强度，也不放松既有校验。"
        "评审工具的绑定检查只会更严（前报必须是该任务最近一份已落盘报告，跳轮与指定更早一轮都被拒），接受面不变。"
        "钉版证据可逐字节核：PRD rev41 的 prd_hash 是 "
        "ccf7709df83952d0c761c6ea4a9ce7bca001a7028da24e1d0000bf3d1808c131，注册事件在账本，"
        "确认签名由操作员授权（operator@2026-11-27:unattended-M9#REQ142-delta）。"
    ),
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("defenses:", DEFENSES.relative_to(ROOT), DEFENSES.stat().st_size, "B")

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "41", "--arch-rev", "46", "--base-prd-rev", "40", "--base-arch-rev", "46",
       "--level", "minor",
       "--summary", "PRD rev41：REQ-142 的 delta 前报改为「同任务最近一份（可跨派发、不跳轮）」，AC-167 增 c11",
       "--rationale", ("操作员 2026-11-27 裁定 A：修复轮（新派发）沿用增量评审，避免每轮把整个任务 diff 全量重审；"
                       "口径只动一条需求与一条验收，ARCH 面零变更。"),
       "--at", AT, "--decided-by", "supervisor", "--milestones", "M9",
       "--capability-ref", "operator@2026-11-27:unattended-M9#REQ142-delta",
       "--defenses", str(DEFENSES.relative_to(ROOT)), "--json"]
import os
env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("impact exit", proc.returncode)
if proc.returncode != 0:
    print((proc.stdout or "")[-3000:])
    print((proc.stderr or "")[-3000:], file=sys.stderr)
    raise SystemExit(1)
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
print("record base_pair:", json.dumps(record.get("cone", {}).get("base_pair"), ensure_ascii=False))
print("written:", impact_cone.write_record(str(ROOT), record).relative_to(ROOT).as_posix())
