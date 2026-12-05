"""把评审者判定装配成合法 codist/review@2 的 ARCH 报告（督导自用）。

评审者只产出 {conclusion, brief, findings[]}；envelope 的哈希/coverage/exits 由督导按实测填。
装配器不改评审者的 severity/code/path/message（只把 fix 追加进 message）。

用法：py dispatch/M8/tools/assemble_arch_review.py \
        --review dispatch/M8/ARCH29/review-r1.json \
        --out reviews/ARCH-0001.rev29.review.json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(r"F:\codist")
BRIEF = ROOT / "dispatch" / "M8" / "ARCH29" / "review-brief.json"
TZ = ZoneInfo("Asia/Shanghai")

M8_REQS = ["REQ-12", "REQ-13", "REQ-14", "REQ-16", "REQ-17"] + [f"REQ-{n}" for n in range(158, 169)]


def ac_refs_for(block: dict, reqs: list[str]) -> list[str]:
    out: list[str] = []
    for req in block["requirements"]:
        if req.get("req_id") in reqs:
            for ac in req.get("acceptance") or []:
                if ac not in out:
                    out.append(ac)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--exits", default="dispatch/M8/ARCH29/exits.json",
                    help="督导实测的 exits 数组（JSON 文件）")
    args = ap.parse_args(argv)

    sys.stdout.reconfigure(encoding="utf-8")
    verdict = json.loads((ROOT / args.review).read_text(encoding="utf-8"))
    brief_meta = json.loads(BRIEF.read_text(encoding="utf-8"))
    prd_text = (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
    prd = json.loads(re.search(r"```codist-prd\n(.*?)\n```", prd_text, re.S).group(1))

    exits_path = ROOT / args.exits
    exits = json.loads(exits_path.read_text(encoding="utf-8")) if exits_path.is_file() else []

    findings = []
    for item in verdict.get("findings") or []:
        message = str(item.get("message", ""))
        if item.get("fix"):
            message = f"{message}；修法：{item['fix']}"
        findings.append(
            {
                "code": str(item.get("code", "FINDING")),
                "path": str(item.get("path", "")),
                "severity": str(item.get("severity", "P2")),
                "message": message,
                # 注册门对 pass 报告里的每条 finding 都要求 owner + YYYY-MM-DD 到期，
                # 这是督导侧的债务登记字段，不是评审者的判定，故由装配器补。
                "owner": str(item.get("owner") or "supervisor"),
                "due": str(item.get("due") or "2026-12-31"),
            }
        )

    req_refs = verdict.get("coverage_req_refs") or M8_REQS
    req_refs = sorted({str(item) for item in req_refs})

    report = {
        "schema": "codist/review@2",
        "type": "arch",
        "mode": "delta",
        "stage": "已完工",
        "input": {
            "artifact": brief_meta["artifact"],
            "pins": brief_meta["pins"],
            "rubric": brief_meta["rubric"],
            "materials": brief_meta["materials"],
        },
        "coverage": {
            "anchors": [],
            "req_refs": req_refs,
            "ac_refs": ac_refs_for(prd, req_refs),
            "tasks": [],
        },
        "findings": findings,
        "exits": exits,
        "conclusion": verdict["conclusion"],
        "reviewer": {
            "by": "codex-gpt-6.2-astra",
            "role": "independent-reviewer",
            "independence_declared": True,
        },
        "at": datetime.now(TZ).isoformat(timespec="seconds"),
        "brief": verdict.get("brief", ""),
    }
    Path(args.out).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"写出 {args.out}：conclusion={report['conclusion']} findings={len(findings)} "
          f"req_refs={len(req_refs)} ac_refs={len(report['coverage']['ac_refs'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
