"""impact@2 record for the (PRD rev42, ARCH rev46) pair - the r1 fix-up of the same amendment."""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import impact_cone  # noqa: E402

ROOT = Path(r"F:\codist")
AT = datetime.now().astimezone().isoformat(timespec="seconds")
DEFENSES = ROOT / "dispatch/M9/impact42-defenses.json"
DEFENSES.write_text(json.dumps({
    "contract_break": [
        {
            "kind": "task",
            "target": "DRW-0021/T06",
            "verdict": "no_break",
            "rationale": (
                "DRW-0021/T06 是 M7 已收口的评审合同任务，按旧口径（同派发紧邻上一轮）交付并验收。"
                "rev42 只把前报来源写成「工具按任务发布序取最近一份」：同派发紧邻上一轮仍是合法默认形态，"
                "既有报告、验收用例与已发生的状态转移一字不改；新增的只是跨派发修复轮可沿用同一份前报，"
                "且调用方不得改选、不得跳轮。因此该任务已交付的契约不受破坏。"
            ),
            "evidence": "drawings/DRW-0021.md",
        },
    ],
    "scope_drift": (
        "本版是在 rev41 同一处改动的收尾修订：r1 独立评审判 fail（3 条 P1 + 1 条 P2），逐条落在 rev42："
        "① 口径从「取同任务最近一份」改成「由工具按任务发布序取最近一份，调用方不得改选或跳轮」，"
        "把权威从调用方手里收回；② 裁定 A 落成讨论锚点 #19（取代 #05 的同派发旧口径），REQ-142 的 source_refs 增补该锚点；"
        "③ c11 保留，用例由 T01 修复轮落盘。其余 180 条 REQ 与 206 条 AC 逐字不变，"
        "goal/out_of_scope/undecided 零改动；ARCH 侧无新模块、新层、新边、ADR 或 technology 变更，ARCH 仍 rev46。"
    ),
    "silent_degrade": (
        "没有降级路径：本版不改运行时代码、不改错误码、不放松任何门禁。前报规则在机器上只会更严"
        "（工具定序 + 禁止改选 + 禁止跳轮），接受面不扩大。钉版可逐字节核：rev42 的 prd_hash 是 "
        "442085f355afec584398ef44debed11cad47d555bf4e36f76738d11e393cdc18，注册事件与重签历史都在账本；"
        "契约债基线已按 rev42 重冻（53 条逐条重估，无一条被本次改动修掉）。"
    ),
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("defenses:", DEFENSES.relative_to(ROOT), DEFENSES.stat().st_size, "B")

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "42", "--arch-rev", "46", "--base-prd-rev", "41", "--base-arch-rev", "46",
       "--level", "minor",
       "--summary", "PRD rev42：REQ-142 前报改由工具按任务发布序取最近一份（不得改选或跳轮），补讨论锚点 #19",
       "--rationale", ("r1 独立评审 3 条 P1：最近一份仍可由调用方选定、c11 用例未落、缺讨论锚点；"
                       "rev42 逐条修，ARCH 面零变更。"),
       "--at", AT, "--decided-by", "supervisor", "--milestones", "M9",
       "--capability-ref", "operator@2026-11-27:unattended-M9#REQ142-delta",
       "--defenses", str(DEFENSES.relative_to(ROOT)), "--json"]
env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("impact exit", proc.returncode)
if proc.returncode != 0:
    print((proc.stdout or "")[-2500:])
    print((proc.stderr or "")[-1500:], file=sys.stderr)
    raise SystemExit(1)
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
print("written:", impact_cone.write_record(str(ROOT), record).relative_to(ROOT).as_posix())
