from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
files = [
    "drawings/DRW-0014.md",
    "arch/ARCH-0001.rev19.md",
    "prd/PRD-0001.md",
    "prd/PRD-0001.rev33.json",
    "dispatch/DRW-0014/dry-run.md",
    "dispatch/A1-DRW-0014/DRW-0014.rev1.md",
    "dispatch/A1-DRW-0014/review-task-r1.md",
    "dispatch/A1-DRW-0014/codex-r1.md",
    "dispatch/A1-DRW-0014/run/probe-final.json",
    "dispatch/A1-DRW-0014/run/dryrun/summary.json",
    "dispatch/A1-DRW-0014/run/negatives/summary.json",
    "reviews/DRW-0014.rev1.review.json",
]
materials = {
    path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in files
}
drawing = (ROOT / "drawings/DRW-0014.md").read_bytes()
record = {
    "schema": "codist/review@2",
    "type": "drawing",
    "mode": "delta",
    "stage": "已出图未开工",
    "input": {
        "artifact": {
            "kind": "drawing",
            "id": "DRW-0014",
            "rev": 2,
            "label": "M4 设计链架构门与评审占位（追溯合同）",
            "sha256": hashlib.sha256(drawing).hexdigest(),
            "bytes_len": len(drawing),
            "path": "drawings/DRW-0014.md",
        },
        "pins": [
            {
                "kind": "prd",
                "id": "PRD-0001",
                "rev": 33,
                "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
            },
            {
                "kind": "arch",
                "id": "ARCH-0001",
                "rev": 19,
                "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d",
            },
        ],
        "rubric": "codist/review-rubric@1",
        "materials": materials,
    },
    "coverage": {
        "anchors": [
            "codist/2026-11-01-m2-executability#11",
            "codist/2026-11-05-architecture-milestones#02",
            "codist/2026-11-05-architecture-milestones#03",
            "codist/2026-11-05-architecture-milestones#04",
            "codist/2026-11-05-architecture-milestones#05",
            "codist/2026-11-05-architecture-milestones#06",
            "codist/2026-11-05-architecture-milestones#07",
            "codist/2026-11-05-architecture-milestones#08",
            "codist/2026-11-05-architecture-milestones#09",
            "codist/2026-11-05-architecture-milestones#10",
            "codist/2026-11-05-architecture-milestones#11",
            "codist/2026-11-05-architecture-milestones#12",
            "codist/2026-11-05-architecture-milestones#13",
            "codist/2026-11-05-architecture-milestones#14",
        ],
        "req_refs": [
            "REQ-72", "REQ-91", "REQ-92", "REQ-93", "REQ-94", "REQ-95",
            "REQ-96", "REQ-97", "REQ-98", "REQ-99", "REQ-100", "REQ-101",
        ],
        "ac_refs": [
            "AC-91", "AC-110", "AC-111", "AC-112", "AC-113", "AC-114",
            "AC-115", "AC-116", "AC-117", "AC-118", "AC-119", "AC-120",
            "AC-121", "AC-122", "AC-123", "AC-124", "AC-125",
        ],
        "tasks": ["T01", "T02", "T03", "T04", "T05", "T06", "T07", "T08"],
    },
    "findings": [],
    "exits": [
        {
            "cmd": "Get-Content dispatch/A1-DRW-0014/review-task-r1.md -Raw -Encoding UTF8 | "
                   "codex exec --skip-git-repo-check -m gpt-6-astra "
                   "-c model_reasoning_effort=high -s read-only -C F:\\codist "
                   "-o dispatch/A1-DRW-0014/codex-r1.md -",
            "exit": 0,
            "report": "dispatch/A1-DRW-0014/codex-r1.md",
        }
    ],
    "conclusion": "pass",
    "reviewer": {
        "by": "codex-gpt-6-astra",
        "role": "独立评审",
        "independence_declared": True,
    },
    "at": "2026-11-18T07:29:00+08:00",
    "brief": (
        "DRW-0014 rev2 独立评审（codex gpt-6-astra，reasoning high，-s read-only）："
        "结论 pass，P0/P1/P2/P3 全 0。逐条核实 rev1 的 F1/F2/F3/F4 已真修、"
        "ledger#main 从 T08 移交 T07、@7 形状（44 步 / 41 wiring / 15 入口 / 48 交付物）与 "
        "PRD rev33 / ARCH rev19 pin 自洽；干跑 44 步、41 条负例均有 exit 与证据。"
        "图纸 drawing_hash=fa9746bd…、md sha256 55e29785…、124242 字节；"
        "stage=已出图未开工、mode=delta。"
    ),
}
path = ROOT / "reviews/DRW-0014.rev2.review.json"
path.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8", newline="\n")
print("wrote", path, "artifact", record["input"]["artifact"])
