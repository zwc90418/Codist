"""写 reviews/DRW-0003.rev17.review.json（codex r6 pass-with-notes，0 findings）。"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import review_model  # noqa: E402

DRAWING = "drawings/DRW-0003.md"
PRD_HASH = "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"
ARCH_HASH = "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def codex_cmd(round_no: int) -> str:
    return (
        "codex exec --skip-git-repo-check -m gpt-6-astra "
        "-c model_reasoning_effort=high -s read-only -C F:\\codist "
        f"-o dispatch/A1-DRW-0003/codex-r{round_no}.md -"
    )


def main(argv: list[str]) -> int:
    at = argv[0] if argv else ""
    drawing_bytes = (ROOT / DRAWING).read_bytes()
    digest = hashlib.sha256(drawing_bytes).hexdigest()
    axes = review_model.axes(ROOT, "drawing", DRAWING)
    materials = {}
    for path in (
        DRAWING,
        "prd/PRD-0001.md",
        "arch/ARCH-0001.md",
        "dispatch/DRW-0003/dry-run.md",
        "dispatch/A1-DRW-0003/review-task-r6.md",
        "dispatch/A1-DRW-0003/codex-r6.md",
        "reviews/DRW-0003.rev16.review.json",
        "dispatch/A1-DRW-0003/run/dryrun2/summary.json",
        "dispatch/A1-DRW-0003/tools/test_closure_reject.py",
        "dispatch/A1-DRW-0003/tools/test_closure_codes_behavior.py",
        "dispatch/A1-DRW-0003/tools/test_ledger_unchanged.py",
    ):
        materials[path] = sha256(ROOT / path)

    document = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": axes["mode"],
        "stage": axes["stage"],
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": "DRW-0003",
                "rev": 17,
                "label": "M2 收口器：里程碑收口事件、三层判据与冻结门",
                "sha256": digest,
                "bytes_len": len(drawing_bytes),
                "path": DRAWING,
            },
            "pins": [
                {"kind": "prd", "id": "PRD-0001", "rev": 33, "hash": PRD_HASH},
                {"kind": "arch", "id": "ARCH-0001", "rev": 19, "hash": ARCH_HASH},
            ],
            "rubric": "codist/review-rubric@1",
            "materials": materials,
        },
        "coverage": {
            "anchors": [],
            "req_refs": ["REQ-56"],
            "ac_refs": ["AC-72"],
            "tasks": ["T01", "T02", "T03", "T04", "T05", "T06", "T07"],
        },
        "findings": [],
        "exits": [
            {"cmd": codex_cmd(n), "exit": 0} for n in range(1, 7)
        ],
        "conclusion": "pass-with-notes",
        "reviewer": {
            "by": "codex-gpt-6-astra",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": at,
        "brief": (
            "DRW-0003 rev17 独立评审（codex gpt-6-astra，high，只读）六轮：r1 6 条、"
            "r2 4 条、r3 4 条、r4 3 条、r5 1 条全部修完；r6 结论 pass-with-notes，0 findings。"
            "F-01…F-08 逐条真修；@7 迁移 26 步/24 交付物/13 wiring；pin PRD rev33 / ARCH rev19。"
            "后置条件：评审记录落地后在固定输入副本重跑全量并补 C-06/C-07/C-08 收据。"
        ),
    }
    target = ROOT / "reviews" / "DRW-0003.rev17.review.json"
    target.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(digest, len(drawing_bytes), axes["mode"], axes["stage"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
