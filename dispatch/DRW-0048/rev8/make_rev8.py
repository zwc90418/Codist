"""生成 DRW-0048 rev8 候选稿：把 `src/codist/worker.py` 加进 T03 写集。

依据：T03 首轮交 `blocked.md`——`worker run --dispatch-target` 匹配清单后**不经裁决**即派工；
离线复现：里程碑已收口、只有历史激活、无现行授权记录时，仍启动了 fake 通道。
根因在 `next._latest_drawing_for` 的 `fallback`（没有开放候选时返回最后一张已注册图，
哪怕它已关闭），于是 `worker._dispatch_route` 拿到的 `facts.current_task` 可以是历史任务。

处置：把这条守卫放进 T03（AC-216/c1 的「只准具有现行 current 写权的确切任务重派；
历史激活不代替授权」本来就是它的验收），而不是另开修复图循环。

rev8 只动三处：
  1. T03 增交付物 D-05（`src/codist/worker.py`）；
  2. T03 `declarations.modified` 增该路径；
  3. EP-03 的调用链穿过 T04 属主的 `worker#main`，按 @5 规则补 `resolution_by: ["T04"]`。

用法（仓库根）：py -X utf8 dispatch/DRW-0048/rev8/make_rev8.py
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import drawing_schema, review_placeholder  # noqa: E402

SOURCE = ROOT / "drawings" / "DRW-0048.md"
OUT = ROOT / "dispatch" / "DRW-0048" / "rev8" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev8.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"

WORKER = "src/codist/worker.py"
D05 = {
    "id": "D-05",
    "kind": "artifact",
    "name": WORKER,
    "shape": "`--dispatch-target` 在探通道前核验现行授权：清单项的 (drawing, task, revision) 必须等于**活的** current 任务（图纸未关闭且该任务由 `task.activated` 取得、未被 `task.completed/accepted/blocked` 终结），并交 `supervisor_judge` 裁决；`next` 的历史 fallback（已关闭图或已终结任务）一律拒。",
    "infrastructure": {"owner": "T03", "reason": "AC-216/c1 的入口守卫：清单不得绕过现行授权"},
    "req_refs": ["REQ-190"],
}


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    if not match:
        raise SystemExit("machine block not found")
    block = json.loads(match.group(1))
    if block["revision"] != 7:
        raise SystemExit(f"expected revision 7, got {block['revision']}")

    block["revision"] = 8
    t03 = next(item for item in block["tasks"] if item["task_id"] == "T03")
    if WORKER not in {item["name"] for item in t03["deliverables"]}:
        t03["deliverables"].append(D05)
    if WORKER not in {entry["path"] for entry in t03["declarations"]["modified"]}:
        t03["declarations"]["modified"].append(
            {"path": WORKER, "reason": "T03：--dispatch-target 入口守卫（现行授权 + 裁决），拒绝历史 fallback"}
        )
    for entry in block["architecture"]["entrypoints"]:
        if entry.get("id") == "EP-03":
            entry["resolution_by"] = ["T04"]

    block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": "0" * 64}
    block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
    digest = block["confirmation"]["drawing_hash"]

    placeholder = review_placeholder.make_placeholder(
        "drawing", "DRW-0048", 8, digest,
        reason="DRW-0048 rev8：T03 增 worker.py 入口守卫（--dispatch-target 不得绕过现行授权 / 历史 fallback）",
        target_milestone="M10A", created_by="supervisor", at=AT,
    )
    PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text[:match.start()] + "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2)
                   + "\n```" + text[match.end():], encoding="utf-8")
    print(json.dumps({"candidate": str(OUT), "revision": 8, "drawing_hash": digest, "at": AT}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
