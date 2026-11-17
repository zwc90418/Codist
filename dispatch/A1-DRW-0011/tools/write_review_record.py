"""Write ``reviews/DRW-0011.rev2.review.json`` (``codist/review@2``).

Hashes are computed from the bytes on disk at write time, so this must run only after
``drawings/DRW-0011.md`` and ``dispatch/DRW-0011/dry-run.md`` are final (the record
freezes both).  Run from the repo root::

    py dispatch/A1-DRW-0011/tools/write_review_record.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing_parse import parse_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402
from codist.review_model import axes  # noqa: E402

DRAWING = ROOT / "drawings" / "DRW-0011.md"
TARGET = ROOT / "reviews" / "DRW-0011.rev2.review.json"
PRD = {
    "kind": "prd",
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
}
ARCH = {
    "kind": "arch",
    "id": "ARCH-0001",
    "rev": 19,
    "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d",
}
AT = "2026-11-18T03:16:30+08:00"
MATERIALS = (
    "drawings/DRW-0011.md",
    "dispatch/DRW-0011/dry-run.md",
    "dispatch/A1-DRW-0011/review-task-r1.md",
    "dispatch/A1-DRW-0011/codex-r1.md",
    "dispatch/A1-DRW-0011/review-task-r2.md",
    "dispatch/A1-DRW-0011/codex-r2.md",
    "reviews/DRW-0011.rev1.review.json",
    "arch/ARCH-0001.md",
    "prd/PRD-0001.md",
)
CODEX = (
    "codex exec --skip-git-repo-check -m gpt-6-astra "
    "-c model_reasoning_effort=high -s read-only -C <repo> "
    "-o dispatch/A1-DRW-0011/codex-r{n}.md -"
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    raw = DRAWING.read_bytes()
    block, problems = parse_document(raw.decode("utf-8"))
    if block is None or problems:
        raise SystemExit(f"write_review_record: unreadable block: {problems}")
    if block.get("drawing_id") != "DRW-0011" or block.get("revision") != 2:
        raise SystemExit("write_review_record: expected DRW-0011 rev2")
    machine = axes(ROOT, "drawing", "drawings/DRW-0011.md")
    materials = {}
    for label in MATERIALS:
        path = ROOT / label
        if not path.is_file():
            raise SystemExit(f"write_review_record: missing material {label}")
        materials[label] = sha(path.read_bytes())
    tasks = [task["task_id"] for task in block["tasks"]]
    req_refs = sorted({ref for task in block["tasks"]
                       for ref in task["traces"]["req_refs"]})
    ac_refs = sorted({ref for task in block["tasks"]
                      for ref in task["traces"]["ac_refs"]})
    brief = (
        "DRW-0011 rev2 独立评审（codex gpt-6-astra，high，只读）两轮：r1 结论 pass-with-notes"
        "（P0/P1/P2=0，2 条 P3 都是证据路径与并行会话工作区噪声），r2 复核后结论 pass、"
        "P0/P1/P2/P3 全清。5 条 rev1 findings 逐条真修：F-01 13 条 wiring 负例绑 error_code 且"
        "内部边改行为负例、F-02 T02 增 C-03 闭集外码 CLI 反例、F-03 T04 must_not 拆成 post 队列"
        "与督导 poll 两条、F-04 service 只依赖 domain、F-05 原子发布统一 os.link。@7 迁移 17 步"
        "do/intent/expect、8 个交付物生产索引、2 个既有夹具覆盖、PRD rev33/ARCH rev19 重钉；"
        "干跑 17/17 步与 13/13 条负例实跑匹配。flow/note 真码不在 code_registry 的登记项已在"
        "negative_case 与 report.md 写明。"
    )
    document = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": machine["mode"],
        "stage": machine["stage"],
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": "DRW-0011",
                "rev": 2,
                "label": block["title"],
                "sha256": sha(raw),
                "bytes_len": len(raw),
                "path": "drawings/DRW-0011.md",
            },
            "pins": [dict(PRD), dict(ARCH)],
            "rubric": "codist/review-rubric@1",
            "materials": materials,
        },
        "coverage": {
            "anchors": [],
            "req_refs": req_refs,
            "ac_refs": ac_refs,
            "tasks": tasks,
        },
        "findings": [],
        "exits": [
            {"cmd": CODEX.format(n=1), "exit": 0},
            {"cmd": CODEX.format(n=2), "exit": 0},
        ],
        "conclusion": "pass",
        "reviewer": {
            "by": "codex-gpt-6-astra",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": AT,
        "brief": brief,
    }
    if len(brief) > 600:
        raise SystemExit(f"write_review_record: brief {len(brief)} > 600")
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {TARGET} ({TARGET.stat().st_size} bytes)")
    print(f"drawing_hash={drawing_hash(block)}")
    print(f"artifact sha256={document['input']['artifact']['sha256']} bytes={len(raw)}")
    print(f"stage={machine['stage']} mode={machine['mode']} brief_chars={len(brief)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
