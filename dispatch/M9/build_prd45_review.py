"""把 astra 的 PRD rev45 评审 md 组装成 codist/review@2 记录（不改内容，只做搬运与绑定）。"""

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(".")
MD = Path(sys.argv[1])
ROUND = sys.argv[2] if len(sys.argv) > 2 else "r1"
NOTE = sys.argv[3] if len(sys.argv) > 3 else ""

text = MD.read_text(encoding="utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


verdict_match = re.search(r"^VERDICT:\s*(pass-with-notes|pass|fail)\s*$", text, re.M)
if not verdict_match:
    raise SystemExit(f"找不到 VERDICT 行：{MD}")
verdict = verdict_match.group(1)

counts_match = re.search(r"^COUNTS:\s*(.+)$", text, re.M)
counts = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
if counts_match:
    for level, number in re.findall(r"(P[0-3])\s*=\s*(\d+)", counts_match.group(1)):
        counts[level] = int(number)

findings = []
for line in text.splitlines():
    match = re.match(r"^- \[(P[0-3])\]\s*(.*)$", line.strip())
    if not match:
        continue
    level, rest = match.group(1), match.group(2)
    parts = [part.strip() for part in rest.split("|")]
    location = parts[0] if parts else ""
    body = " | ".join(part for part in parts[1:] if part)
    findings.append({
        "severity": level,
        "code": level,
        "path": location or "/",
        "message": body or rest,
    })

prd_id = "PRD-0001"
revision = 45
body_path = ROOT / "prd" / f"{prd_id}.md"
snap = json.loads((ROOT / "prd" / f"{prd_id}.rev{revision}.json").read_text(encoding="utf-8"))
machine = snap["machine"]
req_refs = [item["req_id"] for item in machine["requirements"]]
ac_refs = [item["ac_id"] for item in machine["acceptance"]]
anchors = sorted(json.loads((ROOT / "reqdiscuss/codist/coverage.json").read_text(encoding="utf-8"))["anchors"])
md_bytes = body_path.read_bytes()

materials = {
    "prd/PRD-0001.md": sha(body_path),
    f"prd/{prd_id}.rev43.json": sha(ROOT / "prd" / f"{prd_id}.rev43.json"),
    f"prd/{prd_id}.rev44.json": sha(ROOT / "prd" / f"{prd_id}.rev44.json"),
    f"prd/{prd_id}.rev45.json": sha(ROOT / "prd" / f"{prd_id}.rev45.json"),
    "dispatch/M9/REVIEW-PRD45/prompt.md": sha(ROOT / "dispatch/M9/REVIEW-PRD45/prompt.md"),
    "dispatch/M9/REVIEW-PRD45/delta.md": sha(ROOT / "dispatch/M9/REVIEW-PRD45/delta.md"),
    MD.as_posix(): sha(MD),
    "reqdiscuss/codist/2026-11-29-review-execution-bridge.md": sha(
        ROOT / "reqdiscuss/codist/2026-11-29-review-execution-bridge.md"),
    "reqdiscuss/codist/coverage.json": sha(ROOT / "reqdiscuss/codist/coverage.json"),
    "reqdiscuss/codist/claims.json": sha(ROOT / "reqdiscuss/codist/claims.json"),
    "docs/prd-contract-baseline.json": sha(ROOT / "docs/prd-contract-baseline.json"),
    "reviews/PRD-0001.rev43.review.json": sha(ROOT / "reviews/PRD-0001.rev43.review.json"),
}

record = {
    "schema": "codist/review@2",
    "type": "prd",
    "mode": "delta",
    "stage": "已完工",
    "at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "brief": (
        f"PRD-0001 rev45 的独立只读静态评审（codex gpt-6.2-astra / high / 只读，未运行测试）："
        f"评审对象 rev43 → rev45 差异（新增 REQ-182 / AC-208 与补写的版本记录行）。"
        f"结论 {verdict}，P0={counts['P0']} P1={counts['P1']} P2={counts['P2']} P3={counts['P3']}。"
        + (f" {NOTE}" if NOTE else "")
    ),
    "conclusion": verdict,
    "input": {
        "artifact": {
            "kind": "prd",
            "id": prd_id,
            "rev": revision,
            "path": f"prd/{prd_id}.md",
            "label": f"PRD-0001 rev45（REQ-182 评审执行位置；AC-208 四个 case；讨论锚点 2026-11-29-review-execution-bridge#01–#03）",
            "sha256": hashlib.sha256(md_bytes).hexdigest(),
            "bytes_len": len(md_bytes),
            "scope": {
                "anchors": [],
                "req_refs": req_refs,
                "ac_refs": ac_refs,
                "tasks": [],
            },
        },
        "materials": materials,
        "pins": [],
        "rubric": "codist/review-rubric@1",
    },
    "coverage": {
        "req_refs": req_refs,
        "ac_refs": ac_refs,
        "anchors": anchors,
        "tasks": [],
    },
    "exits": [{
        "artifact": "PRD-0001 rev45",
        "cmd": "py -X utf8 scripts/review.py --prompt-file dispatch/M9/REVIEW-PRD45/prompt.md --model gpt-6.2-astra --effort high",
        "counts": counts,
        "file": MD.as_posix(),
        "note": NOTE or "独立只读评审：只核对差异与钉版成立性，不运行测试。",
        "round": ROUND,
        "verdict": verdict,
    }],
    "findings": findings,
    "reviewer": {
        "by": "codex gpt-6.2-astra / high / 只读",
        "independence_declared": True,
        "role": "independent-reviewer",
    },
}

out = ROOT / "reviews" / f"{prd_id}.rev{revision}.review.json"
out.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
               encoding="utf-8", newline="\n")
print("wrote", out, "verdict", verdict, "counts", counts, "findings", len(findings))
for item in findings:
    print(" -", item["severity"], item["path"], item["message"][:100])
