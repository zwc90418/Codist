"""Build reviews/PRD-0001.rev43.review.json from the three Astra rounds (r1 fail, r2 fail, r3)."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
AT = "2026-11-27T14:20:00+08:00"
PRD = ROOT / "prd/PRD-0001.md"
ROUNDS = [
    ("r1", "rev41", "dispatch/M9/REVIEW-PRD41/astra-r1-rev41.md", "prompt.md",
     "r1 判 fail：最近一份仍可由调用方选定（可跳轮）、c11 用例未落、缺讨论锚点。rev41 因此不作钉版依据。"),
    ("r2", "rev42", "dispatch/M9/REVIEW-PRD41/astra-r2-rev42.md", "prompt-r2.md",
     "r2 判 fail：取代关系指错对象、五条条款缺严格绑定、rev41 的正式收据与原报相反。"),
    ("r3", "rev43", "dispatch/M9/REVIEW-PRD41/astra-r3-rev43.md", "prompt-r3.md",
     "r3 复核 r2 三条 P1 的关闭情况：0 P0/P1/P2，pass-with-notes。c11 指名的用例是本版钉版后由 T01/R30 交付的项，此处按条件留痕。"),
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse(path: Path) -> tuple[str, dict[str, list[str]]]:
    text = path.read_text(encoding="utf-8-sig")
    line = next((ln.strip() for ln in text.splitlines() if ln.strip().upper().startswith("VERDICT")), "")
    verdict = line.split(":", 1)[1].strip().lower() if ":" in line else "unparsed"
    found = {}
    for level in ("P0", "P1", "P2", "P3"):
        match = re.search(rf"^##\s+{level}\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
        rows = [ln.strip()[2:] for ln in match.group(1).splitlines() if ln.strip().startswith("- ")] if match else []
        found[level] = rows
    return verdict, found


block = json.loads(re.search(r"```codist-prd\r?\n(.*?)\r?\n```", PRD.read_text(encoding="utf-8"), re.S).group(1))
reqs = sorted(item["req_id"] for item in block["requirements"])
acs = sorted(item["ac_id"] for item in block["acceptance"])
anchors = sorted({a for item in block["requirements"] for a in item.get("source_refs") or []}
                 | {a for item in block["acceptance"] for a in item.get("source_refs") or []})

exits = []
for name, artifact_label, rel_out, prompt_name, note in ROUNDS:
    path = ROOT / rel_out
    verdict, found = parse(path)
    print(name, verdict, {k: len(v) for k, v in found.items()})
    exits.append({
        "artifact": f"PRD-0001 {artifact_label}",
        "cmd": (f"py -X utf8 scripts/review.py --prompt-file dispatch/M9/REVIEW-PRD41/{prompt_name} "
                "--model gpt-6.2-astra --effort high"),
        "counts": {k: len(v) for k, v in found.items()},
        "file": rel_out,
        "note": note,
        "round": name,
        "verdict": verdict,
    })

last_verdict, last_found = parse(ROOT / ROUNDS[-1][2])
blocking = len(last_found["P0"]) + len(last_found["P1"])
conclusion = last_verdict if last_verdict.startswith("pass") and not blocking else "fail"

materials = {}
for rel in ("prd/PRD-0001.md", "prd/PRD-0001.rev40.json", "prd/PRD-0001.rev41.json", "prd/PRD-0001.rev42.json",
            "prd/PRD-0001.rev43.json", *[item[2] for item in ROUNDS],
            "reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md", "reqdiscuss/codist/claims.json",
            "reqdiscuss/codist/coverage.json", "arch/impacts/PRD-0001.rev43__ARCH-0001.rev46.json",
            "reviews/PRD-0001.rev41.placeholder.json"):
    path = ROOT / rel
    if path.exists():
        materials[rel] = sha(path)
    else:
        print("missing material:", rel)

record = {
    "schema": "codist/review@2",
    "type": "prd",
    "mode": "delta",
    "stage": "已完工",
    "at": AT,
    "brief": (
        "PRD-0001 的 REQ-142 前报口径改动的独立只读静态评审（codex gpt-6.2-astra / high / 只读，未运行测试）："
        "r1（rev41）fail，3 条 P1 + 1 条 P2；r2（rev42）fail，3 条 P1；r3（rev43，逐条纠错后复审）"
        f"{last_verdict}，P0={len(last_found['P0'])} P1={len(last_found['P1'])} "
        f"P2={len(last_found['P2'])} P3={len(last_found['P3'])}。"
    ),
    "conclusion": conclusion,
    "input": {
        "artifact": {
            "kind": "prd",
            "id": "PRD-0001",
            "rev": 43,
            "path": "prd/PRD-0001.md",
            "label": "PRD-0001 rev43（REQ-142 前报由工具按任务发布序取最近一份；AC-167/c11；讨论锚点 #19）",
            "sha256": sha(PRD),
            "bytes_len": PRD.stat().st_size,
        },
        "materials": materials,
        "pins": [],
        "rubric": "codist/review-rubric@1",
    },
    "coverage": {"req_refs": reqs, "ac_refs": acs, "anchors": anchors, "tasks": []},
    "exits": exits,
    "findings": [],
    "reviewer": {"by": "codex gpt-6.2-astra / high / 只读", "independence_declared": True,
                 "role": "independent-reviewer"},
}
target = ROOT / "reviews/PRD-0001.rev43.review.json"
target.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("written:", target.relative_to(ROOT), target.stat().st_size, "B", "conclusion:", conclusion)
