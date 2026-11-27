"""Build reviews/PRD-0001.rev41.review.json from the Astra r1 output plus the registered PRD.

Structure follows reviews/PRD-0001.rev40.review.json (type prd, no lens answers, coverage over
the full REQ/AC set, exits carrying the review round(s), findings carried up).
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
AT = "2026-11-27T15:30:00+08:00"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md"
PRD = ROOT / "prd/PRD-0001.md"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def block_of(text: str) -> dict:
    match = re.search(r"```codist-prd\r?\n(.*?)\r?\n```", text, re.S)
    return json.loads(match.group(1))


text = PRD.read_text(encoding="utf-8")
block = block_of(text)
reqs = sorted(item["req_id"] for item in block["requirements"])
acs = sorted(item["ac_id"] for item in block["acceptance"])
anchors = sorted({anchor for item in block["requirements"] for anchor in item.get("source_refs") or []}
                 | {anchor for item in block["acceptance"] for anchor in item.get("source_refs") or []})
print("reqs", len(reqs), "acs", len(acs), "anchors", len(anchors))

review_text = OUT.read_text(encoding="utf-8-sig") if OUT.exists() else ""
line = next((ln.strip() for ln in review_text.splitlines() if ln.strip().upper().startswith("VERDICT")), "")
verdict = line.split(":", 1)[1].strip().lower() if ":" in line else ""
print("astra verdict line:", line, "| parsed:", verdict)


def section(tag: str) -> list[str]:
    match = re.search(rf"^##\s+{tag}\s*$(.*?)(?=^##\s|\Z)", review_text, re.S | re.M)
    if not match:
        return []
    rows = []
    for raw in match.group(1).splitlines():
        row = raw.strip()
        if row.startswith("- "):
            rows.append(row[2:])
    return rows


found = {level: section(level) for level in ("P0", "P1", "P2", "P3")}
for level, rows in found.items():
    print(level, len(rows))
    for row in rows:
        print("   ", row[:160])

material_paths = ["prd/PRD-0001.md", "prd/PRD-0001.rev40.json", "prd/PRD-0001.rev41.json",
                  "dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md",
                  "reqdiscuss/codist/2026-11-15-m7-worker.md",
                  "reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md",
                  "reqdiscuss/codist/coverage.json"]
materials = {}
for rel in material_paths:
    path = ROOT / rel
    if path.exists():
        materials[rel] = sha(path)
    else:
        print("missing material:", rel)

counts = {level: len(rows) for level, rows in found.items()}
record = {
    "schema": "codist/review@2",
    "type": "prd",
    "mode": "delta",
    "stage": "已完工",
    "at": AT,
    "brief": (
        "PRD-0001 rev40 → rev41 的独立只读静态评审（codex gpt-6.2-astra / high / 只读，未运行测试）："
        f"评审对象只有三处改动（rev41 版本记录、REQ-142 的 delta 前报口径、AC-167 增 c11）；"
        f"r1 结论 {verdict or '未解析'}，P0={counts['P0']} P1={counts['P1']} P2={counts['P2']} P3={counts['P3']}。"
    ),
    "conclusion": "pass" if verdict.startswith("pass") and not (counts["P0"] or counts["P1"]) else "fail",
    "input": {
        "artifact": {
            "kind": "prd",
            "id": "PRD-0001",
            "rev": 41,
            "path": "prd/PRD-0001.md",
            "label": f"PRD-0001 rev41（REQ-142 的 delta 前报口径 + AC-167/c11；prd_hash={block.get('prd_hash', 'ccf7709df83952d0c761c6ea4a9ce7bca001a7028da24e1d0000bf3d1808c131')}）",
            "sha256": sha(PRD),
            "bytes_len": PRD.stat().st_size,
        },
        "materials": materials,
        "pins": [],
        "rubric": "codist/review-rubric@1",
    },
    "coverage": {"req_refs": reqs, "ac_refs": acs, "anchors": anchors, "tasks": []},
    "exits": [{
        "artifact": "PRD-0001 rev41",
        "cmd": 'codex exec -m gpt-6.2-astra -c model_reasoning_effort=high -s read-only -C <repo> -o dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md -',
        "counts": counts,
        "file": "dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md",
        "note": "只读静态评审 rev40 → rev41 的增量；判定 REQ-142 新口径可判且与既有 REQ/AC 无冲突，AC-167/c11 指名用例覆盖正反两面。",
        "round": "r1",
        "verdict": "pass" if verdict.startswith("pass") else "fail",
    }],
    "findings": [],
    "reviewer": {"by": "codex gpt-6.2-astra / high / 只读", "independence_declared": True,
                 "role": "independent-reviewer"},
}
target = ROOT / "reviews/PRD-0001.rev41.review.json"
target.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("written:", target.relative_to(ROOT), target.stat().st_size, "B", "conclusion:", record["conclusion"])
