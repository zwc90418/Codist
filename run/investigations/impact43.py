"""impact@2 record for the (PRD rev43, ARCH rev46) pair - the r2 fix-up (text only)."""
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
DEFENSES = ROOT / "dispatch/M9/impact43-defenses.json"
DEFENSES.write_text(json.dumps({
    "contract_break": [
        {
            "kind": "task",
            "target": "DRW-0021/T06",
            "verdict": "no_break",
            "rationale": (
                "DRW-0021/T06 按旧口径（同派发紧邻上一轮）交付并验收。rev43 只改讨论记录与评审收据的表述，"
                "需求正文与验收条目逐字不变：同派发紧邻上一轮仍是默认形态，既有报告、用例与已发生转移不改写。"
            ),
            "evidence": "drawings/DRW-0021.md",
        },
    ],
    "scope_drift": (
        "rev43 是 r2 的三条 P1 纠错，零需求正文改动：①讨论锚点 #19 改为「只取代 #03#c07 的同派发限制」，"
        "并写明 #05 的轮内自审规则一字不动；②#19 的五条条款按切分器补齐 kind/text/摘要绑定，"
        "claims strict 通过；③撤回 rev41 的误建收据（结论写成 pass、绑定空文件摘要），"
        "以 r1 原报的 fail 为准。REQ/AC 计数、范围字段与 53 条契约债均未变，ARCH 仍 rev46。"
    ),
    "silent_degrade": (
        "没有降级路径：本版零代码改动、零判定强度变化；被撤回的只是督导自己误建的一份收据，"
        "撤回方向是让证据更严（原本会被当成 pass 依据）。钉版可核：rev43 的 prd_hash 是 "
        "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181；r1/r2 原报都在 "
        "dispatch/M9/REVIEW-PRD41/ 下逐字节留档。"
    ),
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("defenses:", DEFENSES.relative_to(ROOT), DEFENSES.stat().st_size, "B")

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "43", "--arch-rev", "46", "--base-prd-rev", "42", "--base-arch-rev", "46",
       "--level", "minor",
       "--summary", "PRD rev43：r2 的三条 P1 纠错（取代关系、条款严格绑定、撤回 rev41 误建收据），需求正文不变",
       "--rationale", "r2 判 fail 的三条 P1 都属证据与表述层缺陷；rev43 只纠错不动需求，ARCH 面零变更。",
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
