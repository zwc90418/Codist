"""Write reviews/DRW-0018.rev4.review.json from the final drawing + review exits.

The record binds the **file bytes** of drawings/DRW-0018.md (task requirement),
plus the block's PRD/ARCH pins. Exit entries are read from
``dispatch/A1-DRW-0018/run/review_exits.json`` so a re-review only changes that
file plus this record, never the drawing.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.review_model import axes

ROOT = Path(__file__).resolve().parents[3]
DRAWING = ROOT / "drawings" / "DRW-0018.md"
OUT = ROOT / "reviews" / "DRW-0018.rev4.review.json"
EXITS = Path(__file__).resolve().parent / "review_exits.json"
TZ = timezone(timedelta(hours=8))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    text = DRAWING.read_text(encoding="utf-8")
    block, errors = parse_document(text)
    assert block is not None and not errors, errors
    machine = axes(ROOT, "drawing", "drawings/DRW-0018.md")
    assert machine["revision"] == block["revision"] == 4, machine
    prd = block["prd"]
    arch = block["architecture"]["arch"]
    exits = json.loads(EXITS.read_text(encoding="utf-8")) if EXITS.exists() else []
    materials = {}
    for relative in (
        "drawings/DRW-0018.md",
        "prd/PRD-0001.md",
        "arch/ARCH-0001.md",
        "reviews/DRW-0018.rev3.review.json",
        "dispatch/A1-DRW-0018/review-task-r1.md",
        "dispatch/A1-DRW-0018/review-task-r2.md",
        "dispatch/A1-DRW-0018/codex-r1.md",
        "dispatch/A1-DRW-0018/codex-r2.md",
        "dispatch/DRW-0018/dry-run.md",
        "dispatch/DRW-0018/T03/receipt.md",
        "dispatch/DRW-0018/T03/run6-check.log",
        "dispatch/A1-DRW-0018/run/04-full-copy.out",
    ):
        path = ROOT / relative
        if path.exists():
            materials[relative] = sha256(path)
    record = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": machine["mode"],
        "stage": machine["stage"],
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": block["drawing_id"],
                "rev": block["revision"],
                "label": block["title"],
                "sha256": sha256(DRAWING),
                "bytes_len": DRAWING.stat().st_size,
                "path": "drawings/DRW-0018.md",
            },
            "pins": [
                {"kind": "prd", "id": prd["id"], "rev": prd["rev"], "hash": prd["hash"]},
                {
                    "kind": "arch",
                    "id": arch["arch_id"],
                    "rev": arch["revision"],
                    "hash": arch["hash"],
                },
            ],
            "rubric": "codist/review-rubric@1",
            "materials": materials,
        },
        "coverage": {
            "anchors": [],
            "req_refs": list(block["scope"]["req_refs"]),
            "ac_refs": list(block["scope"]["ac_refs"]),
            "tasks": [task["task_id"] for task in block["tasks"]],
        },
        "findings": [],
        "exits": exits,
        "conclusion": "pass",
        "reviewer": {
            "by": "codex-gpt-6-astra",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": datetime.now(TZ).replace(microsecond=0).isoformat(),
        "brief": (
            "DRW-0018 rev4（drawing@7）delta 评审：只修 rev3 补审 3 条 P2 并迁 @7。"
            "F1 把 X-01/X-02/X-03 分别绑到跑整个测试类的 C-10/C-16/C-17，X-03/D-06 改五条；"
            "F2 把 C-05 降级为兼容性证据，注册门迁到 EP-02，并补隔离副本真实入口正反探针 C-20/W-02；"
            "F3 把夹具迁移表、skill 核对与 RUN6 收据写进 T03 done_when.materials。"
            "PRD 重钉 rev33、ARCH 重钉 rev19，任务/步骤/scope 未作无关改动。codex gpt-6-astra 只读评审。"
        ),
    }
    OUT.write_text(
        json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("written", OUT)
    print("stage", record["stage"], "mode", record["mode"])
    print("sha256", record["input"]["artifact"]["sha256"])
    print("bytes_len", record["input"]["artifact"]["bytes_len"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
