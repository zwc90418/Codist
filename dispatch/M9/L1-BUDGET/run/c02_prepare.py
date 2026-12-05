"""C-02 probe: run real worker.prepare against repository DRW-0027/T02."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))

from codist import drawing_parse, ledger_view, worker


def main() -> int:
    now = datetime.now(timezone.utc)
    l1 = ledger_view.build_tier(ROOT, 1, now=now)
    prepared = worker.prepare(ROOT, lambda: now, dispatch_id="D-PROBE-T02", run_id="probe-t02")
    drawing, findings = drawing_parse.parse_document((ROOT / "drawings" / "DRW-0027.md").read_text(encoding="utf-8"))
    assert not findings, findings
    forbidden = sorted(set(drawing.get("forbidden", ())))
    t02 = next(t for t in drawing["tasks"] if t["task_id"] == "T02")

    prompt_bytes = len(prepared.prompt.encode("utf-8"))
    print(f"target={prepared.route['target']} task_kind={prepared.route['task_kind']}")
    print(f"l1_bytes={prepared.l1_bytes} (<=1024: {prepared.l1_bytes <= 1024})")
    print(f"prompt_bytes={prompt_bytes}")
    print(f"L1: {l1.decode('utf-8')}")

    authority_line = next(line for line in prepared.prompt.splitlines() if line.startswith("Authority: "))
    authority = json.loads(authority_line.removeprefix("Authority: "))
    print(f"Authority.forbidden count={len(authority['forbidden'])} matches_drawing={authority['forbidden'] == forbidden}")
    print(f"Authority.current_task.id={authority['current_task']['task_id']} title={authority['current_task']['title']}")
    print("--- grep forbidden entries in prepared.prompt ---")
    missing = []
    for entry in forbidden:
        found = entry in prepared.prompt
        print(f"  [{'OK' if found else 'MISSING'}] {entry}")
        if not found:
            missing.append(entry)
    required_tokens = [
        ("task_id", "T02"),
        ("task_state", '"state":"current"'),
        ("task_goal", t02["title"]),
        ("prd_id", drawing["prd"]["id"]),
        ("arch_id", drawing["architecture"]["arch"]["arch_id"]),
        ("drawing_id", "DRW-0027"),
        ("milestone", drawing["milestone"]),
    ]
    print("--- grep required identity tokens in prepared.prompt ---")
    for label, token in required_tokens:
        found = token in prepared.prompt
        print(f"  [{'OK' if found else 'MISSING'}] {label}: {token}")
        if not found:
            missing.append(label)
    return 0 if not missing and prepared.l1_bytes <= 1024 else 2


if __name__ == "__main__":
    raise SystemExit(main())
