"""impact@2 record for (PRD rev43, ARCH rev47) - ARCH pure pin refresh on the PRD side."""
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
DEFENSES = ROOT / "dispatch/M9/impact47-defenses.json"
DEFENSES.write_text(json.dumps({
    "contract_break": [
        {
            "kind": "task",
            "target": "DRW-0021/T06",
            "verdict": "no_break",
            "rationale": (
                "ARCH rev47 是纯钉版：只把 ARCH.prd 从 rev40 换到 rev43，模块/层/层间边/ADR/technology/"
                "build_buy/ratchet 基线一字未改。DRW-0021/T06 已交付的评审契约按旧口径验收，"
                "行为与验收用例都不受影响。"
            ),
            "evidence": "drawings/DRW-0021.md",
        },
    ],
    "scope_drift": (
        "不适用：rev47 没有增删需求、组件、模块、层或层间边，也没有改目标态；改的只有 ARCH 对 PRD 的钉版版本"
        "（rev40 → rev43）与 confirmation。PRD 侧的改动（REQ-142 前报口径、AC-167/c11、讨论锚点 #19）已在 "
        "rev43 定稿并过 r3 独立评审（pass-with-notes）。"
    ),
    "silent_degrade": (
        "没有降级路径：本版零代码改动、零门禁强度变化；棘轮基线 marker 保持 rev46 快照（内容零变化），"
        "所以不会放宽任何行数上限。钉版可核：ARCH rev47 的内容摘要与 PRD rev43 的 prd_hash "
        "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181 一起进注册事件。"
    ),
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("defenses:", DEFENSES.relative_to(ROOT), DEFENSES.stat().st_size, "B")

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "43", "--arch-rev", "47", "--base-prd-rev", "43", "--base-arch-rev", "46",
       "--level", "none",
       "--summary", "ARCH rev47：纯钉版，只把 ARCH 钉住的 PRD 从 rev40 换到 rev43（模块/层/边/ADR/technology 零改动）",
       "--rationale", "PRD 升到 rev43 后 arch check 报 E_ARCH_PRD_NOT_LATEST；按既有纯钉版先例只挪 pin，不动架构面。",
       "--at", AT, "--decided-by", "supervisor", "--milestones", "M9",
       "--capability-ref", "operator@2026-11-27:unattended-M9#REQ142-delta",
       "--defenses", str(DEFENSES.relative_to(ROOT)), "--json"]
env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("impact exit", proc.returncode)
if proc.returncode != 0:
    print((proc.stdout or "")[-2500:])
    print((proc.stderr or "")[-1200:], file=sys.stderr)
    raise SystemExit(1)
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
print("written:", impact_cone.write_record(str(ROOT), record).relative_to(ROOT).as_posix())
