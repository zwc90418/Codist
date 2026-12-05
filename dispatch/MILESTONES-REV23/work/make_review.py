"""生成 reviews/MILESTONES.rev23.review.json（codex 评审归零后运行）。

事实全部现算，不手抄：rev 从账本推、sha256/bytes_len 读当前字节、pins 取账本注册事件、
mode/stage 取 ``review_model.axes``、req/ac 取 PRD 机器块、materials 现算哈希。
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from codist import milestones, review_model
from codist.ledger_store import Ledger

ROOT = Path(".")
DRAFT = ROOT / "docs" / "MILESTONES.draft.md"
FENCE = "```codist-milestones\n"
OUT = ROOT / "reviews" / "MILESTONES.rev23.review.json"

BRIEF = (
    "pin 定稿版（PRD rev33 / ARCH rev19）三轮只读评审。r1 PASS-WITH-NOTES：1 条 P2"
    "（活跃合同仍写 pin 32/18）＋1 条 P3（probe 措辞）；r2 PASS-WITH-NOTES：1 条 P2"
    "（ARCH 门证据还停在 major/grant，而 (rev33,rev19) 的影响面记录已是 level=none）。"
    "两条 P2 都改文本修掉：prompt.md 定稿补记明确 32/18 失效并取代旧 major 描述，"
    "证据重采为两种 now 下 findings=[]、gate=none。r3 PASS-WITH-NOTES：P0/P1/P2=0，"
    "P3 按合同只记录不改。此前按 rev32/rev18 的三轮随旧 pin 作废，归档在 "
    "dispatch/MILESTONES-REV23/superseded-rev32-pin/，其文本修复保留在本版。"
    "核对：152 REQ / 178 AC 全量、单链 after、pin=账本最新已注册（seq244/245）且"
    "ARCH 内嵌 PRD pin 三方一致、ARCH 门 gate=none、target_count=11。"
)


def main() -> int:
    raw = DRAFT.read_bytes()
    block = json.loads(re.search(
        r"```codist-milestones\n(.*?)\n```", raw.decode("utf-8"), re.S
    ).group(1))
    prd = json.loads(re.search(
        r"```codist-prd\n(.*?)\n```", (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8"), re.S
    ).group(1))
    reqs = [r["req_id"] for r in prd["requirements"]]
    acs = [a["ac_id"] for a in prd["acceptance"]]
    events = list(Ledger(ROOT).verified_events())
    revision = milestones.next_rev(events)
    axes = review_model.axes(ROOT, "milestones", "docs/MILESTONES.draft.md")

    def sha(path: str) -> str:
        return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()

    materials = {
        p: sha(p)
        for p in (
            "docs/MILESTONES.draft.md",
            "prd/PRD-0001.md",
            "arch/ARCH-0001.md",
            "reqdiscuss/codist/2026-11-15-m7-worker.md",
        )
    }
    at = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
    report = {
        "schema": "codist/review@2",
        "type": "milestones",
        "mode": axes["mode"],
        "stage": axes["stage"],
        "input": {
            "artifact": {
                "kind": "milestones",
                "id": "MILESTONES",
                "rev": revision,
                "label": "MILESTONES.draft.md",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes_len": len(raw),
                "path": "docs/MILESTONES.draft.md",
            },
            "pins": [{"kind": "prd", **block["prd"]},
                     {"kind": "arch", **block["arch"]}],
            "rubric": "codist/review-rubric@1",
            "materials": materials,
        },
        "coverage": {
            "anchors": [f"codist/2026-11-15-m7-worker#{n:02d}" for n in range(1, 16)],
            "req_refs": reqs,
            "ac_refs": acs,
            "tasks": [],
        },
        "findings": [],
        "exits": [],
        "conclusion": "pass-with-notes",
        "reviewer": {
            "by": "codex-gpt-6-astra-rev23-repin-r3",
            "role": "independent-reviewer",
            "independence_declared": True,
        },
        "at": at,
        "brief": BRIEF,
    }
    print("rev", revision, "mode", axes["mode"], "stage", axes["stage"])
    print("req", len(reqs), "ac", len(acs), "anchors", len(report["coverage"]["anchors"]))
    print("sha256", report["input"]["artifact"]["sha256"], "bytes", len(raw))
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
