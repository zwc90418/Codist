"""生成 reviews/PRD-0001.rev49.review.json（覆盖全部 201 REQ / 227 AC 的 @2 记录）。

按 reviews/PRD-0001.rev47.review.json 的既有形状克隆；结论与 findings 来自
dispatch/M10/PRD49/astra-r2.md。只在 astra 判定为 pass / pass-with-notes 且 P0=P1=0 时写盘。
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(".")
TZ = timezone(timedelta(hours=8))
REPORT = ROOT / "dispatch/M10/PRD49/astra-r2.md"
OUT = ROOT / "reviews/PRD-0001.rev49.review.json"
MODEL = "gpt-6.2-astra"
CMD = (
    "py -X utf8 scripts/review.py --prompt-file dispatch/M10/PRD49/review-task-r2.md "
    f"--out dispatch/M10/PRD49/astra-r2.md --model {MODEL} --effort high --timeout 1800"
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    text = REPORT.read_text(encoding="utf-8")
    verdict = re.search(r"^VERDICT:\s*(\S+)", text, re.M)
    counts_line = re.search(r"^COUNTS:\s*(.+)$", text, re.M)
    if verdict is None or counts_line is None:
        raise SystemExit("astra-r2.md 缺 VERDICT/COUNTS 行")
    conclusion = verdict.group(1).strip()
    counts = {k: int(v) for k, v in re.findall(r"(P\d)=(\d+)", counts_line.group(1))}
    if conclusion not in ("pass", "pass-with-notes") or counts.get("P0") or counts.get("P1"):
        raise SystemExit(f"拒绝写记录：verdict={conclusion} counts={counts}")

    body = Path("prd/PRD-0001.md").read_bytes()
    body_sha = hashlib.sha256(body).hexdigest()
    machine = json.loads(Path("prd/PRD-0001.rev49.json").read_text(encoding="utf-8"))["machine"]
    req_refs = [item["req_id"] for item in machine["requirements"]]
    ac_refs = [item["ac_id"] for item in machine["acceptance"]]
    anchors = list(json.loads(Path("reqdiscuss/codist/coverage.json").read_text(encoding="utf-8"))["anchors"])

    coverage_block = text.split("COVERAGE:", 1)[-1]
    if "201" not in coverage_block or "227" not in coverage_block:
        raise SystemExit("COVERAGE 没有声明全版 201 REQ / 227 AC，拒绝把增量报告转成全版收据")
    if "逐条" not in coverage_block and "全版" not in coverage_block:
        raise SystemExit("COVERAGE 没有声明逐条/全版核对，拒绝写记录")

    findings: list[dict[str, str]] = []
    for line in text.splitlines():
        matched = re.match(r"^-\s*\[(P\d)\]\s*(.+)$", line)
        if not matched:
            continue
        parts = [part.strip() for part in matched.group(2).split("|")]
        location = parts[0] if parts else "/"
        message = " | ".join(parts[1:]) if len(parts) > 1 else matched.group(2)
        findings.append({
            "code": "note",
            "message": message,
            "path": location,
            "severity": matched.group(1),
        })

    derived = {key: 0 for key in ("P0", "P1", "P2", "P3")}
    for item in findings:
        derived[item["severity"]] = derived.get(item["severity"], 0) + 1
    for key, value in derived.items():
        if value != counts.get(key, 0):
            raise SystemExit(f"findings 计数与报告不符：{key} 解析={value} 报告={counts.get(key, 0)}")

    materials = {
        "AGENTS.md": sha(Path("AGENTS.md")),
        "dispatch/M10/PRD49/astra-r2.md": sha(REPORT),
        "dispatch/M10/PRD49/report.md": sha(Path("dispatch/M10/PRD49/report.md")),
        "dispatch/DRW-0048/astra-prd48-r1.md": sha(Path("dispatch/DRW-0048/astra-prd48-r1.md")),
        "docs/prd-contract-baseline.json": sha(Path("docs/prd-contract-baseline.json")),
        "prd/PRD-0001.md": body_sha,
        "prd/PRD-0001.rev49.json": sha(Path("prd/PRD-0001.rev49.json")),
        "reqdiscuss/codist/claims.json": sha(Path("reqdiscuss/codist/claims.json")),
        "reqdiscuss/codist/coverage.json": sha(Path("reqdiscuss/codist/coverage.json")),
    }

    record = {
        "at": datetime.now(TZ).isoformat(timespec="seconds"),
        "brief": (
            "PRD-0001 rev49 的独立只读静态评审（codex gpt-6.2-astra / high / 只读，未运行测试）："
            "以 dispatch/DRW-0048/astra-prd48-r1.md 的 11 条 P1 为清单复核 rev49，"
            "coverage 逐项覆盖 201 REQ / 227 AC。"
            f"结论 {conclusion}，P0={counts.get('P0', 0)} P1={counts.get('P1', 0)} "
            f"P2={counts.get('P2', 0)} P3={counts.get('P3', 0)}。"
        ),
        "conclusion": conclusion,
        "coverage": {
            "ac_refs": ac_refs,
            "anchors": anchors,
            "req_refs": req_refs,
            "tasks": [],
        },
        "exits": [{
            "artifact": "PRD-0001 rev49",
            "cmd": CMD,
            "counts": {
                "P0": counts.get("P0", 0),
                "P1": counts.get("P1", 0),
                "P2": counts.get("P2", 0),
                "P3": counts.get("P3", 0),
            },
            "file": "dispatch/M10/PRD49/astra-r2.md",
            "note": f"r2 复核 rev49：{conclusion}。",
            "round": "r2",
            "verdict": conclusion,
        }],
        "findings": findings,
        "input": {
            "artifact": {
                "bytes_len": len(body),
                "id": "PRD-0001",
                "kind": "prd",
                "label": "PRD-0001 rev49",
                "path": "prd/PRD-0001.md",
                "rev": 49,
                "scope": {
                    "ac_refs": ac_refs,
                    "anchors": [],
                    "req_refs": req_refs,
                    "tasks": [],
                },
                "sha256": body_sha,
            },
            "materials": materials,
            "pins": [],
            "rubric": "codist/review-rubric@1",
        },
        "mode": "delta",
        "reviewer": {
            "by": "codex gpt-6.2-astra / high / 只读",
            "independence_declared": True,
            "role": "independent-reviewer",
        },
        "schema": "codist/review@2",
        "stage": "已完工",
        "type": "prd",
    }
    OUT.write_text(
        json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {OUT} conclusion={conclusion} findings={len(findings)} req={len(req_refs)} ac={len(ac_refs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
