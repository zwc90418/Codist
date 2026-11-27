"""Build reviews/PRD-0001.rev42.review.json from the two Astra rounds (r1 fail on rev41, r2 on rev42).

Structure mirrors reviews/PRD-0001.rev40.review.json: type prd, no lens answers, coverage over the
full REQ/AC set, exits carrying every round, conclusion from the last round.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
AT = "2026-11-27T14:10:00+08:00"
PRD = ROOT / "prd/PRD-0001.md"
R1 = ROOT / "dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md"
R2 = ROOT / "dispatch/M9/REVIEW-PRD41/astra-r2-rev42.md"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse(path: Path) -> tuple[str, dict[str, list[str]]]:
    text = path.read_text(encoding="utf-8-sig")
    line = next((ln.strip() for ln in text.splitlines() if ln.strip().upper().startswith("VERDICT")), "")
    verdict = line.split(":", 1)[1].strip().lower() if ":" in line else "unparsed"
    found = {}
    for level in ("P0", "P1", "P2", "P3"):
        match = re.search(rf"^##\s+{level}\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
        rows = []
        if match:
            rows = [ln.strip()[2:] for ln in match.group(1).splitlines() if ln.strip().startswith("- ")]
        found[level] = rows
    return verdict, found


block = json.loads(re.search(r"```codist-prd\r?\n(.*?)\r?\n```", PRD.read_text(encoding="utf-8"), re.S).group(1))
reqs = sorted(item["req_id"] for item in block["requirements"])
acs = sorted(item["ac_id"] for item in block["acceptance"])
anchors = sorted({a for item in block["requirements"] for a in item.get("source_refs") or []}
                 | {a for item in block["acceptance"] for a in item.get("source_refs") or []})

r1_verdict, r1_found = parse(R1)
r2_verdict, r2_found = parse(R2)
print("r1:", r1_verdict, {k: len(v) for k, v in r1_found.items()})
print("r2:", r2_verdict, {k: len(v) for k, v in r2_found.items()})

materials = {}
for rel in ("prd/PRD-0001.md", "prd/PRD-0001.rev40.json", "prd/PRD-0001.rev41.json", "prd/PRD-0001.rev42.json",
            "dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md", "dispatch/M9/REVIEW-PRD41/astra-r2-rev42.md",
            "reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md", "reqdiscuss/codist/claims.json",
            "reqdiscuss/codist/coverage.json", "arch/impacts/PRD-0001.rev42__ARCH-0001.rev46.json"):
    path = ROOT / rel
    if path.exists():
        materials[rel] = sha(path)
    else:
        print("missing material:", rel)

blocking = len(r2_found["P0"]) + len(r2_found["P1"])
conclusion = "pass" if r2_verdict.startswith("pass") and not blocking else "fail"
record = {
    "schema": "codist/review@2",
    "type": "prd",
    "mode": "delta",
    "stage": "已完工",
    "at": AT,
    "brief": (
        "PRD-0001 的 REQ-142 前报口径改动的独立只读静态评审（codex gpt-6.2-astra / high / 只读，未运行测试）："
        f"r1（rev41）{r1_verdict}，P0={len(r1_found['P0'])} P1={len(r1_found['P1'])} P2={len(r1_found['P2'])}；"
        f"r2（rev42，按 r1 逐条修订后复审）{r2_verdict}，P0={len(r2_found['P0'])} P1={len(r2_found['P1'])} "
        f"P2={len(r2_found['P2'])} P3={len(r2_found['P3'])}。"
    ),
    "conclusion": conclusion,
    "input": {
        "artifact": {
            "kind": "prd",
            "id": "PRD-0001",
            "rev": 42,
            "path": "prd/PRD-0001.md",
            "label": "PRD-0001 rev42（REQ-142 前报由工具按任务发布序取最近一份；AC-167/c11；讨论锚点 #19）",
            "sha256": sha(PRD),
            "bytes_len": PRD.stat().st_size,
        },
        "materials": materials,
        "pins": [],
        "rubric": "codist/review-rubric@1",
    },
    "coverage": {"req_refs": reqs, "ac_refs": acs, "anchors": anchors, "tasks": []},
    "exits": [
        {
            "artifact": "PRD-0001 rev41",
            "cmd": 'py -X utf8 scripts/review.py --prompt-file dispatch/M9/REVIEW-PRD41/prompt.md --model gpt-6.2-astra --effort high',
            "counts": {k: len(v) for k, v in r1_found.items()},
            "file": "dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md",
            "note": "r1 判 fail：最近一份仍可由调用方选定（可跳轮）、c11 用例未落、缺讨论锚点。rev41 因此不作钉版依据，由 rev42 修订。",
            "round": "r1",
            "verdict": r1_verdict,
        },
        {
            "artifact": "PRD-0001 rev42",
            "cmd": 'py -X utf8 scripts/review.py --prompt-file dispatch/M9/REVIEW-PRD41/prompt-r2.md --model gpt-6.2-astra --effort high',
            "counts": {k: len(v) for k, v in r2_found.items()},
            "file": "dispatch/M9/REVIEW-PRD41/astra-r2-rev42.md",
            "note": "r2 复核 r1 三条 P1 + 一条 P2 的关闭情况并判 rev42 能否作钉版依据。",
            "round": "r2",
            "verdict": r2_verdict,
        },
    ],
    "findings": [],
    "reviewer": {"by": "codex gpt-6.2-astra / high / 只读", "independence_declared": True,
                 "role": "independent-reviewer"},
}
target = ROOT / "reviews/PRD-0001.rev42.review.json"
target.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("written:", target.relative_to(ROOT), target.stat().st_size, "B", "conclusion:", conclusion)
