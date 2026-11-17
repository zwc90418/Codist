from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document
from codist.drawing_schema import drawing_hash

block, _ = read_document(str(ROOT / "drawings/DRW-0002.md"))
drawing_path = ROOT / "drawings/DRW-0002.md"
raw = drawing_path.read_bytes()


def sha(relative: str) -> str:
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


materials = {}
for relative in (
    "prd/PRD-0001.md",
    "arch/ARCH-0001.md",
    "dispatch/DRW-0002/dry-run.md",
    "dispatch/A1-DRW-0002/prompt.md",
    "dispatch/A1-DRW-0002/review-task-r1.md",
    "dispatch/A1-DRW-0002/review-task-r2.md",
    "dispatch/A1-DRW-0002/review-task-r3.md",
    "dispatch/A1-DRW-0002/review-task-r4.md",
    "dispatch/A1-DRW-0002/review-task-r5.md",
    "dispatch/A1-DRW-0002/review-task-r6.md",
    "dispatch/A1-DRW-0002/codex-r1.md",
    "dispatch/A1-DRW-0002/codex-r2.md",
    "dispatch/A1-DRW-0002/codex-r3.md",
    "dispatch/A1-DRW-0002/codex-r4.md",
    "dispatch/A1-DRW-0002/codex-r5.md",
    "dispatch/A1-DRW-0002/codex-r6.md",
    "reviews/DRW-0002.rev25.review.json",
    "tests/test_negative_cli.py",
    "tests/test_declaration_at2.py",
    "tests/test_decision_record.py",
    "tests/test_contract_e2e.py",
    "tests/test_cli_exit.py",
    "tests/test_drawing_arch_pin.py",
    "tests/test_plan_segments.py",
):
    materials[relative] = sha(relative)

record = {
    "schema": "codist/review@2",
    "type": "drawing",
    "mode": "delta",
    "stage": "已出图未开工",
    "input": {
        "artifact": {
            "kind": "drawing",
            "id": "DRW-0002",
            "rev": 26,
            "label": block["title"],
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes_len": len(raw),
            "path": "drawings/DRW-0002.md",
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
        "anchors": [],
        "req_refs": list(block["scope"]["req_refs"]),
        "ac_refs": list(block["scope"]["ac_refs"]),
        "tasks": [task["task_id"] for task in block["tasks"]],
    },
    "findings": [],
    "exits": [
        {
            "cmd": "Get-Content dispatch/A1-DRW-0002/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\\codist -o dispatch/A1-DRW-0002/codex-r1.md -",
            "exit": 0,
            "out": "dispatch/A1-DRW-0002/codex-r1.md",
            "result": "VERDICT: changes-requested; P0=0 P1=4 P2=1 P3=0",
            "round": "r1",
        },
        {
            "cmd": "Get-Content dispatch/A1-DRW-0002/review-task-r2.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\\codist -o dispatch/A1-DRW-0002/codex-r2.md -",
            "exit": 0,
            "out": "dispatch/A1-DRW-0002/codex-r2.md",
            "result": "VERDICT: changes-requested; P0=0 P1=2 P2=1 P3=1",
            "round": "r2",
        },
        {
            "cmd": "Get-Content dispatch/A1-DRW-0002/review-task-r3.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\\codist -o dispatch/A1-DRW-0002/codex-r3.md -",
            "exit": 0,
            "out": "dispatch/A1-DRW-0002/codex-r3.md",
            "result": "VERDICT: changes-requested; P0=0 P1=1 P2=1 P3=1",
            "round": "r3",
        },
        {
            "cmd": "Get-Content dispatch/A1-DRW-0002/review-task-r4.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\\codist -o dispatch/A1-DRW-0002/codex-r4.md -",
            "exit": 0,
            "out": "dispatch/A1-DRW-0002/codex-r4.md",
            "result": "VERDICT: changes-requested; P0=0 P1=0 P2=1 P3=1",
            "round": "r4",
        },
        {
            "cmd": "Get-Content dispatch/A1-DRW-0002/review-task-r5.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\\codist -o dispatch/A1-DRW-0002/codex-r5.md -",
            "exit": 0,
            "out": "dispatch/A1-DRW-0002/codex-r5.md",
            "result": "VERDICT: pass-with-notes; P0=0 P1=0 P2=0 P3=1",
            "round": "r5",
        },
        {
            "cmd": "Get-Content dispatch/A1-DRW-0002/review-task-r6.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort=high -s read-only -C F:\\codist -o dispatch/A1-DRW-0002/codex-r6.md -",
            "exit": 0,
            "out": "dispatch/A1-DRW-0002/codex-r6.md",
            "result": "VERDICT: pass; P0=0 P1=0 P2=0 P3=0",
            "round": "r6",
        },
    ],
    "conclusion": "pass",
    "reviewer": {
        "by": "codex-gpt-6-astra",
        "role": "独立评审",
        "independence_declared": True,
    },
    "at": "2026-11-17T23:05:00+08:00",
    "brief": (
        "DRW-0002 rev26（drawing@7，M1）delta 只读评审：修 rev25 的 3 P1 + 3 P2，"
        "迁 @7 并重钉 PRD rev33 / ARCH rev19。F-01 负例改由 tests/test_negative_cli.py "
        "起子进程断言退出 2 与首行码；F-02 C-16 断言两个用例逐个 ok 且无 skipped；"
        "F-03 T10 补 REQ-49/AC-65；F-04 正文/表对齐；F-05 T12 约束改写；F-06 层改 service/cli。"
        "376 条 @7 规则清零；86 步干跑在 %TEMP% 副本完成（3030 tests OK）。"
        "codex 六轮：r1 P1×4/P2×1 → r2 P1×2/P2×1/P3×1 → r3 P1×1/P2×1/P3×1 → "
        "r4 P2×1/P3×1 → r5 P3×1 → r6 pass（P0–P3 全 0）。"
    ),
}
path = ROOT / "reviews/DRW-0002.rev26.review.json"
path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("wrote", path, "sha", record["input"]["artifact"]["sha256"], "bytes", len(raw))
