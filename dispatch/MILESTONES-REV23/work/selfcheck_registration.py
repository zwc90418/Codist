"""落盘后自检：`reviews/MILESTONES.rev23.review.json` 能不能过里程碑注册门的 `@2` 分支。

只读；与 `confirm` 走同一处判定（`review_record_gate.gate` → `review_checks.gates`）：
- 一条路调用 ``milestones._review_gate``（确认入口用的那个函数，返回失败 findings）；
- 另一条路把同一份 artifact/scope/pins 直接交给 ``review_checks.gates``，取
  ``registration.verdict`` 原文（报告要写「实际值」，不写推断值）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from codist import milestones, review_checks, review_record_gate
from codist.ledger_store import Ledger

ROOT = Path(".")
DRAFT = ROOT / "docs" / "MILESTONES.draft.md"
REVIEW = ROOT / "reviews" / "MILESTONES.rev23.review.json"
OUT = ROOT / "dispatch" / "MILESTONES-REV23" / "run" / "08-review-gate-selfcheck.txt"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    raw = DRAFT.read_bytes()
    block, parse_findings = milestones.parse_document(raw.decode("utf-8"))
    revision = milestones.next_rev(list(Ledger(ROOT).verified_events()))
    report = json.loads(REVIEW.read_text(encoding="utf-8"))

    gate_findings = milestones._review_gate(
        ROOT, block, revision, path=DRAFT, snapshot=raw,
    )
    artifact, problems = review_record_gate._artifact(
        ROOT, kind="milestones", artifact_id="MILESTONES", revision=revision,
        path=DRAFT, snapshot=raw, scope=milestones._review_scope(block),
    )
    verdict = review_checks.gates(
        ROOT, report=report, artifact=artifact,
        required_pins=milestones._upstream_pins(block),
    )["registration"]
    lines = [
        f"revision={revision}",
        f"parse_findings={parse_findings}",
        f"artifact_problems={problems}",
        f"artifact={json.dumps(artifact, ensure_ascii=False, sort_keys=True)}",
        f"review_gate_findings={json.dumps(gate_findings, ensure_ascii=False)}",
        f"registration.verdict={verdict['verdict']}",
        f"registration.findings={json.dumps(verdict['findings'], ensure_ascii=False)}",
        f"registration.blocking={json.dumps(verdict['blocking'], ensure_ascii=False)}",
        f"registration.debt={json.dumps(verdict['debt'], ensure_ascii=False)}",
        f"registration.table={json.dumps(verdict['table'], ensure_ascii=False, sort_keys=True)}",
    ]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[5])
    print(lines[4])
    return 0 if verdict["verdict"] in ("pass", "pass-with-notes") else 1


if __name__ == "__main__":
    raise SystemExit(main())
