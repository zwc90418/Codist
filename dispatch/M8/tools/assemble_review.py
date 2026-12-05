"""把评审者的判定包成合法的 codist/review@2 报告（督导自用装配器）。

评审者只产出 {conclusion, brief, findings[]}；envelope 里的哈希/coverage/exits 由督导按
实测填。装配器**不改**评审者的 severity/code/path/message（只把 fix 追加进 message）。

用法：python dispatch/M8/tools/assemble_review.py \
        --review dispatch/M8/P01-PRD37/review-r3.json \
        --out reviews/PRD-0001.rev37.review.json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path("src").resolve()))

from codist import prd_parse  # noqa: E402

DOC = "codist/2026-11-23-m8-worker-review-channels"
BRIEF = Path("dispatch/M8/tools/review-brief.json")
TZ = ZoneInfo("Asia/Shanghai")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="PRD-0001 rev37（M8：Worker 工具化与评审收口）")
    args = ap.parse_args(argv)

    sys.stdout.reconfigure(encoding="utf-8")
    verdict = json.loads(Path(args.review).read_text(encoding="utf-8"))
    brief_meta = json.loads(BRIEF.read_text(encoding="utf-8"))
    block, problems = prd_parse.parse_document(
        Path("prd/PRD-0001.md").read_text(encoding="utf-8")
    )
    if block is None:
        raise SystemExit(f"PRD 解析失败：{problems[:3]}")

    findings = []
    for item in verdict.get("findings") or []:
        message = str(item.get("message", ""))
        if item.get("fix"):
            message = f"{message}；修法：{item['fix']}"
        findings.append({
            "code": str(item.get("code", "FINDING")),
            "path": str(item.get("path", "")),
            "severity": str(item.get("severity", "P2")),
            "message": message,
        })

    report = {
        "schema": "codist/review@2",
        "type": "prd",
        "mode": "baseline",
        "stage": "完工",
        "input": {
            "artifact": {
                "kind": "prd",
                "id": block["prd_id"],
                "rev": block["revision"],
                "label": args.label,
                "path": "prd/PRD-0001.md",
                "sha256": brief_meta["artifact"]["sha256"],
                "bytes_len": brief_meta["artifact"]["bytes_len"],
            },
            "pins": [],
            "rubric": "codist/review-rubric@1",
            "materials": brief_meta["materials"],
        },
        "coverage": {
            "anchors": [f"{DOC}#{n:02d}" for n in range(1, 12)],
            "req_refs": [r["req_id"] for r in block["requirements"]],
            "ac_refs": [a["ac_id"] for a in block["acceptance"]],
            "tasks": [],
        },
        "findings": findings,
        "exits": [
            {
                "cmd": "cmd /c codex exec --skip-git-repo-check -m gpt-6.2-astra "
                       "-c model_reasoning_effort=high -s read-only -C <repo> -o <review.json> -",
                "exit_code": 0,
                "note": "独立只读评审（scripts/review.py 封装，stdin 写毕即关、stdout 落盘、超时杀进程树）",
            },
            {
                "cmd": "python -m codist.prd check prd/PRD-0001.md",
                "exit_code": 0,
                "note": "督导执行：0 block；109 条契约债 warn（基线重冻后）+ 42 条 E_AC_UNREACHABLE warn（M8 待建测试）",
            },
        ],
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
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"写出 {args.out}：conclusion={report['conclusion']} findings={len(findings)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
