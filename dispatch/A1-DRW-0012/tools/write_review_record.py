"""写 `reviews/DRW-0012.rev2.review.json`（codist/review@2）。

所有哈希都从磁盘现算：制品字节、材料清单、pins 取自图纸机器块。
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path("F:/codist")
BLOCK_RE = re.compile(r"```codist-drawing\n(.*?)\n```", re.S)
MATERIALS = (
    "drawings/DRW-0012.md",
    "dispatch/DRW-0012/dry-run.md",
    "dispatch/A1-DRW-0012/review-task-r1.md",
    "dispatch/A1-DRW-0012/codex-r1.md",
    "dispatch/A1-DRW-0012/review-task-r2.md",
    "dispatch/A1-DRW-0012/codex-r2.md",
    "dispatch/A1-DRW-0012/DRW-0012.rev1.md",
    "dispatch/A1-DRW-0012/run/dryrun/summary.json",
    "dispatch/A1-DRW-0012/run/dryrun/second-acceptance.out",
    "dispatch/A1-DRW-0012/run/workspace-scope.out",
    "reviews/DRW-0012.rev1.review.json",
    "arch/ARCH-0001.md",
    "prd/PRD-0001.md",
)

BRIEF = (
    "DRW-0012 rev2 独立评审（codex gpt-6-astra，high，只读）两轮，均在最终字节上判 pass-with-notes，"
    "P0/P1/P2 全 0。6 条 rev1 findings 逐条真修：F-01 23 条 wiring 负例绑已登记 error_code、"
    "W-11～W-15 退出码改实测 2；F-02 --of 只接受上一版，0/2/9 都被 E_REVISION_NOT_MONOTONIC 拒，"
    "C-03 改绑 test_wrong_of_is_refused + CommitAtomicityTest；F-03 T05/C-03 改指 SkipLedgerShapeTest；"
    "F-04 close/reopen 改判单次入口 e2e + 复位前置、可重复证据在 C-01；F-05 提交合同按 ADR-009 改"
    "产物→事件→索引并拆两段；F-06 编号回指自身。@7：19 步三件套、29 交付物索引、3 个既有测试/夹具覆盖、"
    "六层按 ARCH rev19、EP-03/04 重指 rev6 并补出边与 resolution_by、PRD33/ARCH19 重钉。"
    "干跑 19/19 步 + 23/23 负例实跑匹配；E_PAYLOAD_SCHEMA/E_INPUT 两个真码未登记已单列。"
)


def main() -> int:
    raw = (REPO / "drawings" / "DRW-0012.md").read_bytes()
    block = json.loads(BLOCK_RE.search(raw.decode("utf-8")).group(1))
    at = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%dT%H:%M:%S+08:00")
    materials: dict[str, str] = {}
    for relative in MATERIALS:
        path = REPO / relative
        materials[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    record = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": "delta",
        "stage": "已出图未开工",
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": "DRW-0012",
                "rev": 2,
                "label": block["title"],
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes_len": len(raw),
                "path": "drawings/DRW-0012.md",
            },
            "pins": [
                {
                    "kind": "prd",
                    "id": block["prd"]["id"],
                    "rev": block["prd"]["rev"],
                    "hash": block["prd"]["hash"],
                },
                {
                    "kind": "arch",
                    "id": block["architecture"]["arch"]["arch_id"],
                    "rev": block["architecture"]["arch"]["revision"],
                    "hash": block["architecture"]["arch"]["hash"],
                },
            ],
            "rubric": "codist/review-rubric@1",
            "materials": materials,
        },
        "coverage": {
            "anchors": [],
            "req_refs": block["scope"]["req_refs"],
            "ac_refs": block["scope"]["ac_refs"],
            "tasks": [task["task_id"] for task in block["tasks"]],
        },
        "findings": [],
        "exits": [
            {
                "cmd": "codex exec --skip-git-repo-check -m gpt-6-astra "
                       "-c model_reasoning_effort=high -s read-only -C <repo> "
                       "-o dispatch/A1-DRW-0012/codex-r1.md -",
                "exit": 0,
            },
            {
                "cmd": "codex exec --skip-git-repo-check -m gpt-6-astra "
                       "-c model_reasoning_effort=high -s read-only -C <repo> "
                       "-o dispatch/A1-DRW-0012/codex-r2.md -",
                "exit": 0,
            },
        ],
        "conclusion": "pass-with-notes",
        "reviewer": {
            "by": "codex-gpt-6-astra",
            "role": "独立评审",
            "independence_declared": True,
        },
        "at": at,
        "brief": BRIEF,
    }
    assert len(BRIEF) <= 600, len(BRIEF)
    target = REPO / "reviews" / "DRW-0012.rev2.review.json"
    target.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("written", target, target.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
