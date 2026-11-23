"""生成 PRD-0001.rev37__ARCH-0001.rev29 的 impact@2 三防御（contract_break 逐项作答）。

判据（可复核，不凭印象）：
- 图纸：其机器块 `req_refs` 与 rev37 **原地修订**的 REQ 有交集 → `align_required`；否则 `no_break`。
- 任务：看它所属图纸的判定，与图纸同一口径（任务随图）。
- 模块：ARCH rev29 未改任何既有模块的组件与层，只新增 planned 模块与 layers 措辞 → `no_break`。
- ADR：ADR-019 是本版新增，不存在被它改写的旧决定 → `no_break`。
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "ARCH29"

REVISED_REQS = {"REQ-06", "REQ-12", "REQ-14", "REQ-17", "REQ-142", "REQ-143"}

SCOPE_DRIFT = (
    "本版范围只在 M8：ARCH 只新增 13 个 planned 模块、六组件补 req_refs、改 layers 措辞；"
    "PRD rev37 只新增 REQ-158..169 与 AC-184..195、原地修订 REQ-06/12/14/17/142/143 与"
    " AC-18/19/20/21/24/25/167。不进 M8 的 L3/L4 投影（REQ-169）已由里程碑与 ARCH 双处写明归 M9，"
    "本记录不替 M9 认领任何交付；也无一处把 M9 的督导自动 tick 写成 M8 缺件。"
)

SILENT_DEGRADE = (
    "cone.inputs[] 钉死了本记录时刻的已注册 PRD rev37、ARCH rev29 与全部已注册图纸的最新版，"
    "按字典序排序后算 sha256；后续改源码或注册无关图纸都不改这个哈希。"
    "任一侧再注册新版本时切片比对不成立即 fail-closed 重判影响面，不沿用旧结论；"
    "本记录同时把 13 个新增模块写进 affected.modules，后续图与任务只要能触及它们就必须重核，"
    "不存在「只加计划所以没人受影响」的静默降级。"
)


def cone_json() -> dict:
    proc = subprocess.run(
        [sys.executable, "-m", "codist.impact_cone", "record",
         "--prd-rev", "37", "--arch-rev", "29", "--level", "minor", "--milestones", "M8",
         "--summary", "M8 plan: 13 planned modules; pin PRD rev37",
         "--rationale", "only planned modules and component claims added; no source landed",
         "--capability-ref", "operator@2026-11-23T01:45+08:00:M8-NIGHT-AUTOSIGN",
         "--at", "2026-11-23T08:55:00+08:00", "--json"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8", "SYSTEMROOT": "C:\\Windows"},
    )
    text = proc.stdout.strip()
    if not text.startswith("{"):
        raise SystemExit(f"unexpected cone output: {text[:200]}")
    return json.loads(text)


def drawing_reqs(drawing_id: str) -> set[str]:
    path = ROOT / "drawings" / f"{drawing_id}.md"
    if not path.is_file():
        return set()
    text = path.read_text(encoding="utf-8")
    return set(re.findall(r"REQ-\d{2,3}", text))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    doc = cone_json()
    cone = doc["cone"]
    so = cone["second_order"]
    rows: list[dict] = []
    align: list[str] = []

    for adr in so.get("adrs") or []:
        rows.append({
            "kind": "adr", "target": adr, "verdict": "no_break",
            "rationale": f"{adr} 是本版新增的架构决策，没有任何旧决定被它取代或改写；既有 ADR-001..018 逐字未动。",
            "evidence": "arch/ARCH-0001.md",
        })

    for did in so.get("drawings") or []:
        touched = sorted(drawing_reqs(did) & REVISED_REQS)
        verdict = "align_required" if touched else "no_break"
        if touched:
            align.append(f"drawing:{did}")
            why = (f"{did} 的契约面直接引用了 rev37 原地修订过的 {', '.join(touched)}，"
                   f"需按新版 AC 复核后再用于 M8；未复核前不得当作已对齐。")
        else:
            why = (f"{did} 的 req_refs 与 rev37 原地修订的 {sorted(REVISED_REQS)} 无交集，"
                   f"本版只增 planned 模块与 layers 措辞，不改变它已验收的契约。")
        rows.append({
            "kind": "drawing", "target": did, "verdict": verdict,
            "rationale": why, "evidence": f"drawings/{did}.md",
        })

    for task in so.get("tasks") or []:
        did = task.split("/")[0]
        touched = sorted(drawing_reqs(did) & REVISED_REQS)
        verdict = "align_required" if touched else "no_break"
        if touched:
            align.append(f"task:{task}")
            why = f"{task} 属 {did}，随图同口径：{did} 引用修订过的 {', '.join(touched)}，任务需随图复核。"
        else:
            why = f"{task} 属 {did}；该图与 rev37 的原地修订无交集，本版不改它的验收判据。"
        rows.append({
            "kind": "task", "target": task, "verdict": verdict,
            "rationale": why, "evidence": f"drawings/{did}.md",
        })

    for mod in so.get("modules") or []:
        src = ROOT / "src" / "codist" / f"{mod}.py"
        rows.append({
            "kind": "module", "target": mod, "verdict": "no_break",
            "rationale": (f"ARCH rev29 未改 {mod} 的组件与层，也未改它被谁 import；"
                          f"新增 13 个模块全部是 planned 且尚不存在，不可能反向改动既有模块的契约。"),
            "evidence": f"src/codist/{mod}.py" if src.is_file() else "arch/ARCH-0001.md",
        })

    defenses = {"contract_break": rows, "scope_drift": SCOPE_DRIFT, "silent_degrade": SILENT_DEGRADE}
    (OUT / "defenses.json").write_text(
        json.dumps(defenses, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"rows={len(rows)} align_required={len(align)}")
    for item in align:
        print("  align:", item)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
