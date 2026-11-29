"""把 astra 的 PRD 评审 md 组装成 codist/review@2 记录（参数：md 路径 / rev / round / 备注）。"""

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(".")
MD = Path(sys.argv[1])
REV = int(sys.argv[2])
ROUND = sys.argv[3] if len(sys.argv) > 3 else "r1"
NOTE = sys.argv[4] if len(sys.argv) > 4 else ""
PRD_ID = "PRD-0001"

text = MD.read_text(encoding="utf-8")
verdict_match = re.search(r"^VERDICT:\s*(pass-with-notes|pass|fail)\s*$", text, re.M)
if not verdict_match:
    raise SystemExit(f"找不到 VERDICT：{MD}")
verdict = verdict_match.group(1)
counts = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
counts_match = re.search(r"^COUNTS:\s*(.+)$", text, re.M)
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
    findings.append({
        "severity": level,
        "code": level,
        "path": parts[0] or "/",
        "message": " | ".join(part for part in parts[1:] if part) or rest,
    })


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


body_path = ROOT / "prd" / f"{PRD_ID}.md"
snap_path = ROOT / "prd" / f"{PRD_ID}.rev{REV}.json"
machine = json.loads(snap_path.read_text(encoding="utf-8"))["machine"]
req_refs = [item["req_id"] for item in machine["requirements"]]
ac_refs = [item["ac_id"] for item in machine["acceptance"]]
anchors = sorted(json.loads((ROOT / "reqdiscuss/codist/coverage.json").read_text(encoding="utf-8"))["anchors"])
md_bytes = body_path.read_bytes()

materials = {f"prd/{PRD_ID}.md": sha(body_path), snap_path.as_posix(): sha(snap_path),
             MD.as_posix(): sha(MD)}
for extra in ("reqdiscuss/codist/2026-11-29-review-execution-bridge.md", "reqdiscuss/codist/coverage.json",
              "reqdiscuss/codist/claims.json", "docs/prd-contract-baseline.json", "AGENTS.md"):
    path = ROOT / extra
    if path.is_file():
        materials[extra] = sha(path)

record = {
    "schema": "codist/review@2",
    "type": "prd",
    "mode": "delta",
    "stage": "已完工",
    "at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "brief": (
        f"PRD-0001 rev{REV} 的独立只读静态评审（codex gpt-6.2-astra / high / 只读，未运行测试）："
        f"{NOTE or '评审本轮改动与钉版成立性'}。结论 {verdict}，"
        f"P0={counts['P0']} P1={counts['P1']} P2={counts['P2']} P3={counts['P3']}。"
    ),
    "conclusion": verdict,
    "input": {
        "artifact": {
            "kind": "prd", "id": PRD_ID, "rev": REV, "path": f"prd/{PRD_ID}.md",
            "label": f"{PRD_ID} rev{REV}",
            "sha256": hashlib.sha256(md_bytes).hexdigest(), "bytes_len": len(md_bytes),
            "scope": {"anchors": [], "req_refs": req_refs, "ac_refs": ac_refs, "tasks": []},
        },
        "materials": materials, "pins": [], "rubric": "codist/review-rubric@1",
    },
    "coverage": {"req_refs": req_refs, "ac_refs": ac_refs, "anchors": anchors, "tasks": []},
    "exits": [{
        "artifact": f"PRD-0001 rev{REV}",
        "cmd": f"py -X utf8 scripts/review.py --prompt-file {MD.parent.as_posix()}/prompt.md "
               "--model gpt-6.2-astra --effort high",
        "counts": counts, "file": MD.as_posix(),
        "note": NOTE or "独立只读评审。", "round": ROUND, "verdict": verdict,
    }],
    "findings": findings,
    "reviewer": {"by": "codex gpt-6.2-astra / high / 只读", "independence_declared": True,
                 "role": "independent-reviewer"},
}
out = ROOT / "reviews" / f"{PRD_ID}.rev{REV}.review.json"
out.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
               encoding="utf-8", newline="\n")
print("wrote", out, "verdict", verdict, counts, "findings", len(findings))
