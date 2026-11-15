"""Build reviews/DRW-0020.rev1.review.json (codist/review@2) from live facts.

Per supervisor's dispatch/DRW-0020/msg-record.txt §2. Reads the drawing, computes the
artifact digest, pins, coverage and axes; writes the record; validates it.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from codist import drawing_parse, drawing_schema, review_model, review_schema

ROOT = Path(".")
DRAWING = ROOT / "drawings" / "DRW-0020.md"
OUT = ROOT / "reviews" / "DRW-0020.rev1.review.json"

PRD_PIN = {
    "kind": "prd",
    "id": "PRD-0001",
    "rev": 33,
    "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5",
}
ARCH_PIN = {
    "kind": "arch",
    "id": "ARCH-0001",
    "rev": 19,
    "hash": "9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d",
}

raw = DRAWING.read_bytes()
block, errors = drawing_parse.parse_document(raw.decode("utf-8"))
assert block is not None and not errors, errors
digest = drawing_schema.drawing_hash(block)

reqs: set[str] = set()
acs: set[str] = set()
tasks: list[str] = []
for task in block["tasks"]:
    tasks.append(task["task_id"])
    traces = task.get("traces") or {}
    reqs.update(traces.get("req_refs") or [])
    acs.update(traces.get("ac_refs") or [])

axes = review_model.axes(".", "drawing", "drawings/DRW-0020.md")

def material(path: str) -> tuple[str, str]:
    data = Path(path).read_bytes()
    return path, hashlib.sha256(data).hexdigest()

record = {
    "schema": review_schema.SCHEMA,
    "type": "drawing",
    "mode": axes["mode"],
    "stage": axes["stage"],
    "input": {
        "artifact": {
            "kind": "drawing",
            "id": "DRW-0020",
            "rev": 1,
            "label": block["title"],
            "path": "drawings/DRW-0020.md",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes_len": len(raw),
        },
        "pins": [PRD_PIN, ARCH_PIN],
        "rubric": "codist/review-rubric@1",
        "materials": dict([
            material("drawings/DRW-0020.md"),
            material("prd/PRD-0001.md"),
            material("arch/ARCH-0001.md"),
            material("dispatch/DRW-0020/review-task-r7.md"),
            material("dispatch/DRW-0020/run/build_drawing.py"),
        ]),
    },
    "coverage": {
        "anchors": [
            "codist/2026-11-15-m7-worker#03",
            "codist/2026-11-15-m7-worker#04",
            "codist/2026-11-15-m7-worker#09",
            "codist/2026-11-15-m7-worker#10",
            "codist/2026-11-15-m7-worker#11",
            "codist/2026-11-15-m7-worker#12",
            "codist/2026-11-15-m7-worker#15",
        ],
        "req_refs": sorted(reqs),
        "ac_refs": sorted(acs),
        "tasks": tasks,
    },
    "findings": [],
    "exits": [
        {
            "round": "r7",
            "cmd": 'codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" '
                   "-s read-only -C F:/codist -o dispatch/DRW-0020/codex-r7.md -",
            "expect_exit": 0,
            "result": "VERDICT: pass（无 P0/P1/P2；仅 1 条 P3：§2 的 hash 复核示例参数 18 → 已改为 19）",
        }
    ],
    "conclusion": "pass",
    "reviewer": {
        "by": "codex-gpt-6-astra",
        "role": "独立评审",
        "independence_declared": True,
    },
    "at": "2026-11-16T02:58:00+08:00",
    "brief": (
        "7 条 REQ / 7 条 AC / 31 个 case 全被 6 个任务认领并逐条点名；未带入 DRW-0021 的 6 条 REQ。"
        "判据可红可绿：每任务一条 red 探针 + 类级 green，business 与 shape 两条负例分开绑定拒绝码。"
        "模块三层（worker_config io / worker_receipt domain / worker_runtime service）均在 ARCH rev19 内，"
        "7 入口 + 15 条 wiring 全部接在本图 authority 符号上。跨图五处改动各有任务、交付物、验收命令与 sha256；"
        "提交门两条接口的归属写在 §5.3。上游 pin 在施工中途由 rev32/rev18 换到 rev33/rev19（内容逐条相同），"
        "理由与证据在 §2。r7 判 pass。"
    ),
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
               encoding="utf-8", newline="\n")
print("wrote", OUT, len(record["brief"]), "brief chars")
problems = review_schema.validate_report(json.loads(OUT.read_text(encoding="utf-8")))
print("validate:", problems)
print("artifact sha256:", record["input"]["artifact"]["sha256"])
print("digest:", digest)
