"""Build a throwaway full-stage copy of the repo with a provisional rev4 review.

The real repository is never run at ``--stage full``; this script copies the tree
to %TEMP%, drops a provisional ``codist/review@2`` record bound to the copied
bytes, and prints the copy path so the caller can run the registration gate there.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TZ = timezone(timedelta(hours=8))
IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".venv", "node_modules")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    target = Path(tempfile.gettempdir()) / "codist-drw18-full"
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(ROOT, target, ignore=IGNORE)

    from codist.drawing_parse import parse_document
    from codist.drawing_schema import drawing_hash

    drawing = target / "drawings" / "DRW-0018.md"
    block, errors = parse_document(drawing.read_text(encoding="utf-8"))
    assert block is not None and not errors, errors
    digest = hashlib.sha256(drawing.read_bytes()).hexdigest()
    prd = block["prd"]
    arch = block["architecture"]["arch"]
    tasks = [task["task_id"] for task in block["tasks"]]
    coverage = {
        "anchors": [],
        "req_refs": list(block["scope"]["req_refs"]),
        "ac_refs": list(block["scope"]["ac_refs"]),
        "tasks": tasks,
    }
    materials = {}
    for relative in (
        "drawings/DRW-0018.md",
        "prd/PRD-0001.md",
        "arch/ARCH-0001.md",
        "dispatch/DRW-0018/T03/receipt.md",
        "dispatch/DRW-0018/T03/run6-check.log",
    ):
        materials[relative] = sha256(target / relative)
    record = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": "delta",
        "stage": "已完工",
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": "DRW-0018",
                "rev": block["revision"],
                "label": block["title"],
                "sha256": digest,
                "bytes_len": drawing.stat().st_size,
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
        "coverage": coverage,
        "findings": [],
        "exits": [],
        "conclusion": "pass",
        "reviewer": {
            "by": "provisional-full-check",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": datetime.now(TZ).replace(microsecond=0).isoformat(),
        "brief": (
            "隔离副本里的临时评审记录，只用于在 %TEMP% 演练 rev4 的 --stage full 注册门；"
            "不属于仓库产物，真实评审记录由 codex 评审后落 reviews/DRW-0018.rev4.review.json。"
        ),
    }
    out = target / "reviews" / "DRW-0018.rev4.review.json"
    if out.exists():
        print(target)
        print("review record: copied from repo (not provisional)")
        print("drawing_hash", drawing_hash(block))
        print("file_sha256", digest)
        return 0
    out.write_text(
        json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(target)
    print("drawing_hash", drawing_hash(block))
    print("file_sha256", digest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
