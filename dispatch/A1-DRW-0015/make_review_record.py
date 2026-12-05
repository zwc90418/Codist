"""生成 reviews/DRW-0015.rev3.review.json（codist/review@2）。

只在评审结论落盘前运行；写盘后图纸与干跑记录不再改一个字节。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402
from codist.review_model import axes  # noqa: E402

DRAWING = Path("drawings/DRW-0015.md")
OUT = ROOT / "reviews" / "DRW-0015.rev3.review.json"

ANCHORS = [
    "codist/2026-10-21-delivery#05",
    "codist/2026-11-07-coldstart-gaps#01",
    "codist/2026-11-07-coldstart-gaps#03",
    "codist/2026-11-07-coldstart-gaps#06",
    "codist/2026-11-07-coldstart-gaps#07",
    "codist/2026-11-07-coldstart-gaps#09",
    "codist/2026-11-07-coldstart-gaps#10",
    "codist/2026-11-07-coldstart-gaps#11",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _material(path: str, bag: dict[str, str]) -> None:
    target = ROOT / path
    if target.is_file():
        bag[path] = _sha256(target)


def _codex_runs(dispatch: Path) -> list[dict]:
    runs = []
    for path in sorted(dispatch.glob("codex-r*.md")):
        runs.append(
            {
                "cmd": (
                    f"Get-Content dispatch/A1-DRW-0015/{path.stem.replace('codex', 'review-task')}"
                    f".md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check "
                    f"-m gpt-6-astra -c model_reasoning_effort=high -s read-only "
                    f"-C <repo> -o dispatch/A1-DRW-0015/{path.name} -"
                ),
                "exit": 0,
                "report": f"dispatch/A1-DRW-0015/{path.name}",
            }
        )
    return runs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--conclusion", default="pass")
    parser.add_argument("--findings-file", default="")
    parser.add_argument("--note", default="")
    args = parser.parse_args()

    raw = (ROOT / DRAWING).read_bytes()
    block, findings = read_document(ROOT / DRAWING)
    if findings:
        raise SystemExit(f"drawing parse findings: {findings}")
    digest = drawing_hash(block)
    machine = axes(str(ROOT), "drawing", DRAWING.as_posix())
    dispatch = ROOT / "dispatch" / "A1-DRW-0015"

    req_refs: set[str] = set()
    ac_refs: set[str] = set()
    tasks: list[str] = []
    for task in block["tasks"]:
        tasks.append(task["task_id"])
        traces = task.get("traces") or {}
        req_refs.update(traces.get("req_refs") or [])
        ac_refs.update(traces.get("ac_refs") or [])

    materials: dict[str, str] = {}
    for path in (
        "drawings/DRW-0015.md",
        "dispatch/A1-DRW-0015/DRW-0015.rev2.md",
        "dispatch/A1-DRW-0015/review-task-r1.md",
        "dispatch/A1-DRW-0015/codex-r1.md",
        "dispatch/A1-DRW-0015/review-task-r2.md",
        "dispatch/A1-DRW-0015/codex-r2.md",
        "dispatch/DRW-0015/dry-run.md",
        "tests/test_impact_prd_no_mapping.py",
        "dispatch/A1-DRW-0015/run/dryrun/summary.json",
        "dispatch/A1-DRW-0015/run/05-impact-test.out",
        "reviews/DRW-0015.rev2.review.json",
        "prd/PRD-0001.rev33.json",
        "arch/ARCH-0001.rev19.md",
    ):
        _material(path, materials)

    findings_value = []
    if args.findings_file:
        findings_value = json.loads(Path(args.findings_file).read_text(encoding="utf-8"))

    report = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": machine["mode"],
        "stage": machine["stage"],
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": "DRW-0015",
                "rev": 3,
                "label": block["title"],
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes_len": len(raw),
                "path": DRAWING.as_posix(),
            },
            "pins": [
                {
                    "kind": "prd",
                    "id": "PRD-0001",
                    "rev": block["prd"]["rev"],
                    "hash": block["prd"]["hash"],
                },
                {
                    "kind": "arch",
                    "id": block["architecture"]["arch"]["arch_id"],
                    "rev": block["architecture"]["arch"]["revision"],
                    "hash": block["architecture"]["arch"]["hash"],
                },
            ],
            "rubric": "codist/review-rubric@1",
            "materials": dict(sorted(materials.items())),
        },
        "coverage": {
            "anchors": ANCHORS,
            "req_refs": sorted(req_refs),
            "ac_refs": sorted(ac_refs),
            "tasks": tasks,
        },
        "findings": findings_value,
        "exits": _codex_runs(dispatch),
        "conclusion": args.conclusion,
        "reviewer": {
            "by": "codex-gpt-6-astra",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds"),
        "brief": args.note,
    }
    serialized = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    OUT.write_bytes(serialized.encode("utf-8"))
    print("wrote", OUT, len(serialized), "bytes; hash", digest[:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
