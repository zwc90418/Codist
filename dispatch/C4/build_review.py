"""生成 ``reviews/ARCH-0001.rev20.review.json``（``codist/review@2``）。

输入：
- ``arch/ARCH-0001.md``（**已签字**的候选；``confirmation`` 不进 arch_hash）
- ``dispatch/C4/findings.json``（可选）：``[{"id","severity","summary","message","owner","due","path"}]``
- ``--conclusion`` / ``--brief-file``：评审结论与摘要正文

只写 ``reviews/ARCH-0001.rev20.review.json``，不碰账本、不注册。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_schema  # noqa: E402

ARCH = ROOT / "arch" / "ARCH-0001.md"
REV19 = ROOT / "arch" / "ARCH-0001.rev19.md"
OUT = ROOT / "reviews" / "ARCH-0001.rev20.review.json"

MATERIALS = [
    "arch/ARCH-0001.md",
    "arch/ARCH-0001.rev19.md",
    "arch/ratchet.json",
    "arch/clock-allowlist.json",
    "dispatch/C4/review-task.md",
    "dispatch/C4/review-r1.md",
    "dispatch/C4/review-task-r2.md",
    "dispatch/C4/review-r2.md",
    "dispatch/C4/review-task-r3.md",
    "dispatch/C4/review-r3.md",
    "dispatch/C4/review-task-r4.md",
    "dispatch/C4/review-r4.md",
    "dispatch/C4/review-task-r5.md",
    "dispatch/C4/review-r5.md",
    "dispatch/C4/review-task-r6.md",
    "dispatch/C4/review-r6.md",
    "dispatch/C4/review-task-r7.md",
    "dispatch/C4/review-r7.md",
    "dispatch/C4/review-task-r8.md",
    "dispatch/C4/review-r8.md",
    "dispatch/C4/review-task-r9.md",
    "dispatch/C4/review-r9.md",
    "dispatch/C4/review-task-r10.md",
    "dispatch/C4/review-r10.md",
    "dispatch/C4/review-task-r11.md",
    "dispatch/C4/review-r11.md",
    "dispatch/C4/receipt.md",
    "dispatch/C4/report-r4.md",
    "dispatch/C4/report-r5.md",
    "dispatch/C4/report-r6.md",
    "dispatch/C4/report-r7.md",
    "dispatch/C4/report-r8.md",
    "dispatch/C4/report-r9.md",
    "dispatch/C4/report-r10.md",
    "dispatch/C4/report-r11.md",
    "dispatch/C4/report-r12.md",
    "dispatch/C4/report-r13.md",
    "dispatch/C4/report-r14.md",
    "dispatch/C4/report-r15.md",
    "dispatch/C4/brief.md",
    "dispatch/C4/run/02-gate-probes.out",
    "dispatch/C4/run/03-arch-check-after.out",
    "dispatch/C4/run/04-target-tests.out",
    "dispatch/C4/run/05-clock-scan.out",
    "dispatch/C4/run/06-module-completeness.out",
    "dispatch/C4/run/07-pair-through-entry.out",
    "dispatch/C4/run/08-json-split.out",
    "dispatch/C4/run/09-target-tests.out",
    "dispatch/C4/run/10-ratchet-baseline.out",
    "dispatch/C4/run/11-code-registry.out",
]

EXITS = [
    ("python -m codist.arch check arch/ARCH-0001.md", 0, "0 阻塞；warning 走 warnings 分栏，见 run/03-arch-check-after.out"),
    ("python -m codist.arch check arch/ARCH-0001.md --placeholder", 2,
     "唯一阻塞 E_PLACEHOLDER_MISSING（注册前必须落评审记录；本记录即该前置）"),
    ("python -m unittest tests.test_arch_schema tests.test_arch_schema_versions tests.test_arch_evidence "
     "tests.test_arch_drivers tests.test_arch_layers tests.test_arch_layers_declared tests.test_arch_register "
     "tests.test_arch_models_declared tests.test_arch_v4_gates tests.test_arch_cli_json tests.test_arch_review "
     "tests.test_arch_e2e tests.test_arch_confirmation tests.test_arch_build_buy tests.test_arch_rollback "
     "tests.test_arch_snapshot tests.test_arch_selection tests.test_arch_impact_gate tests.test_arch_novice "
     "tests.test_milestone_arch_gate tests.test_drawing_arch_pin tests.test_flow_note_codes", 0,
     "见 run/04-target-tests.out"),
    ("codex exec -m gpt-6.2-astra -c model_reasoning_effort=high -s read-only", 0,
     "五轮独立只读复评（review-r1…r5）：r1 P1=8/P2=2；r2 复核 4 关 4 未关 + 新 P1；"
     "r3 复核 5 关 + 2 新 P1；r4 两条时钟 P1；r5 复核本轮修复"),
]


def digest(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes_len": len(raw)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--conclusion", required=True, choices=["pass", "pass-with-notes", "fail"])
    parser.add_argument("--brief-file", required=True)
    parser.add_argument("--findings-file", default=str(ROOT / "dispatch/C4/findings.json"))
    args = parser.parse_args()

    raw = ARCH.read_bytes()
    block = json.loads(raw.decode("utf-8").split("```codist-arch\n", 1)[1].split("\n```", 1)[0])
    if "confirmation" not in block:
        raise SystemExit("ARCH 还没签字：先跑 dispatch/C4/sign_arch.py")
    arch_hash = arch_schema.content_digest(block)
    findings_path = Path(args.findings_file)
    findings = json.loads(findings_path.read_text(encoding="utf-8")) if findings_path.is_file() else []

    record = {
        "schema": "codist/review@2",
        "type": "arch",
        "mode": "delta",
        "stage": "已完工",
        "input": {
            "artifact": {
                "kind": "arch",
                "id": "ARCH-0001",
                "rev": 20,
                "label": "ARCH-0001 rev20（codist/arch@4 + AC-101..104 门接线）",
                "path": "arch/ARCH-0001.md",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes_len": len(raw),
            },
            "pins": [
                {
                    "kind": "prd",
                    "id": "PRD-0001",
                    "rev": 33,
                    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
                }
            ],
            "rubric": "codist/review-rubric@1",
            "materials": {
                rel: hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
                for rel in MATERIALS
                if (ROOT / rel).is_file()
            },
        },
        "coverage": {
            "anchors": [
                "codist/2026-11-02-architecture#03",
                "codist/2026-11-02-architecture#04",
                "codist/2026-11-02-architecture#05",
                "codist/2026-11-02-architecture#06",
            ],
            "req_refs": [
                "REQ-03", "REQ-04", "REQ-07", "REQ-09", "REQ-10", "REQ-28", "REQ-39", "REQ-40",
                "REQ-42", "REQ-43", "REQ-44", "REQ-46", "REQ-68", "REQ-70",
                "REQ-82", "REQ-83", "REQ-84", "REQ-85",
            ],
            "ac_refs": ["AC-101", "AC-102", "AC-103", "AC-104"],
            "tasks": [],
        },
        "findings": findings,
        "exits": [
            {"cmd": cmd, "exit_code": code, "note": note} for cmd, code, note in EXITS
        ],
        "conclusion": args.conclusion,
        "reviewer": {
            "by": "codex-gpt-6.2-astra",
            "role": "independent-reviewer",
            "independence_declared": True,
        },
        "at": datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat(),
        "brief": Path(args.brief_file).read_text(encoding="utf-8").strip(),
    }
    OUT.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({"written": str(OUT.relative_to(ROOT)), "arch_hash": arch_hash,
                      "findings": len(findings), "conclusion": args.conclusion,
                      "materials": len(record["input"]["materials"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
