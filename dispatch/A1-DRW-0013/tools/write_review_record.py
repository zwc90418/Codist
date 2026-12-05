"""写 reviews/DRW-0013.rev2.review.json（codist/review@2）。"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document  # noqa: E402
from codist.declarations import drawing_hash  # noqa: E402
from codist.review_model import axes  # noqa: E402

DRAWING = ROOT / "drawings" / "DRW-0013.md"
OUT = ROOT / "reviews" / "DRW-0013.rev2.review.json"


def sha(path: str) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def main() -> int:
    block, findings = read_document(DRAWING)
    if block is None or findings:
        raise SystemExit(f"drawing does not parse: {findings}")
    data = DRAWING.read_bytes()
    machine = axes(str(ROOT), "drawing", "drawings/DRW-0013.md")
    materials = {path: sha(path) for path in [
        "drawings/DRW-0013.md",
        "dispatch/DRW-0013/dry-run.md",
        "dispatch/A1-DRW-0013/DRW-0013.rev1.md",
        "dispatch/A1-DRW-0013/review-task-r1.md",
        "dispatch/A1-DRW-0013/codex-r1.md",
        "dispatch/A1-DRW-0013/review-task-r2.md",
        "dispatch/A1-DRW-0013/codex-r2.md",
        "dispatch/A1-DRW-0013/prd-review.md",
        "dispatch/A1-DRW-0013/run/dryrun/summary.json",
        "dispatch/A1-DRW-0013/run/negatives/summary.json",
        "dispatch/A1-DRW-0013/run/negatives/W-06.removal-red.out",
        "dispatch/A1-DRW-0013/run/negatives/W-20.entry.out",
        "dispatch/A1-DRW-0013/run/negatives/W-20.disconnected.out",
        "dispatch/A1-DRW-0013/run/git-status.out",
        "dispatch/A1-DRW-0013/run/prd-scope-equality.out",
        "dispatch/A1-DRW-0013/tools/probe_w20.py",
        "reviews/DRW-0013.rev1.review.json",
        "reviews/PRD-0001.rev17.review.json",
        "arch/ARCH-0001.md",
        "prd/PRD-0001.md",
    ]}
    record = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": machine["mode"],
        "stage": machine["stage"],
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": "DRW-0013",
                "rev": 2,
                "label": "DRW-0013 M3 治理与评审判据：能力棘轮、升版影响面、评估器与评审门",
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes_len": len(data),
                "path": "drawings/DRW-0013.md",
            },
            "pins": [
                {"kind": "prd", "id": "PRD-0001", "rev": 33,
                 "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"},
                {"kind": "arch", "id": "ARCH-0001", "rev": 19,
                 "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"},
            ],
            "rubric": "codist/review-rubric@1",
            "materials": materials,
        },
        "coverage": {
            "anchors": [
                "codist/2026-11-01-m2-executability#02",
                "codist/2026-11-01-m2-executability#05",
                "codist/2026-11-01-m2-executability#07",
                "codist/2026-11-02-architecture#10",
                "codist/2026-11-02-prd-validation#06",
                "codist/2026-11-02-prd-validation#07",
                "codist/2026-11-02-prd-validation#08",
                "codist/2026-11-02-prd-validation#09",
            ],
            "req_refs": ["REQ-63", "REQ-66", "REQ-68", "REQ-78",
                         "REQ-79", "REQ-80", "REQ-81", "REQ-89"],
            "ac_refs": ["AC-82", "AC-85", "AC-87", "AC-97",
                        "AC-98", "AC-99", "AC-100", "AC-108"],
            "tasks": ["T01", "T02", "T03", "T04", "T05", "T06", "T07"],
        },
        "findings": [],
        "exits": [
            {
                "cmd": "Get-Content dispatch/A1-DRW-0013/review-task-r1.md -Raw -Encoding UTF8 | "
                       "codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high "
                       "-s read-only -C <repo> -o dispatch/A1-DRW-0013/codex-r1.md -",
                "exit": 0,
                "report": "dispatch/A1-DRW-0013/codex-r1.md",
            },
            {
                "cmd": "Get-Content dispatch/A1-DRW-0013/review-task-r2.md -Raw -Encoding UTF8 | "
                       "codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high "
                       "-s read-only -C <repo> -o dispatch/A1-DRW-0013/codex-r2.md -",
                "exit": 0,
                "report": "dispatch/A1-DRW-0013/codex-r2.md",
            },
        ],
        "conclusion": "pass",
        "reviewer": {
            "by": "codex-gpt-6-astra",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat(),
        "brief": (
            "DRW-0013 rev2 独立评审（codex gpt-6-astra，high，只读）两轮：r1 fail（P2×2）指出"
            "F2 报告口径仍与实际分支冲突、W-20 负例未证明入口接线；作者按建议只改图纸/干跑并新增"
            "probe_w20.py（check_file→check_milestone→review_gate 的 entry/disconnected 对照）、"
            "补 run/git-status.out、修 W-13 的 T03/C-01 与 T04/D-02 的 ARCH rev19；r2 pass，"
            "P0/P1/P2/P3 全 0。图纸 93209 字节、sha256 4e29c3dc…、drawing_hash a695503e…；"
            f"stage={machine['stage']}、mode={machine['mode']}。"
        ),
    }
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {OUT} stage={record['stage']} mode={record['mode']} brief={len(record['brief'])}")
    print(f"drawing_hash={drawing_hash(block)} bytes={len(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
