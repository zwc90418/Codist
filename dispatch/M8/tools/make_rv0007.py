"""造 AC-23 用的仓库内夹具：`reviews/RV-0007.json` + 它绑定的 code 束。

束放在虚构任务 `DRW-9997/T01` 的规范路径下（不占用真实图纸编号），受审材料只有一份样例文件与一份 diff。
``changed`` 为空 → ``undeclared`` 为空 → ``--blast`` 的覆盖面判据天然满足；非空 undeclared 的拒收
由 T04 的 `test_cli_blast_rejects_unreported` 覆盖（那是负例，写不了仓库夹具里）。
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))

from codist import code_bundle  # noqa: E402

TASK = ("DRW-9997", "T01")
SAMPLE = "dispatch/DRW-9997/T01/sample.py"
DIFF = "dispatch/DRW-9997/T01/task.diff"
REPORT = "reviews/RV-0007.json"
AT = "2026-11-24T02:00:00+08:00"


def main() -> int:
    root = REPO
    (root / SAMPLE).parent.mkdir(parents=True, exist_ok=True)
    (root / SAMPLE).write_text(
        '"""RV-0007 夹具：受审样例。"""\n\n\ndef answer() -> int:\n    return 42\n',
        encoding="utf-8", newline="\n")
    (root / DIFF).write_text(
        "--- a/dispatch/DRW-9997/T01/sample.py\n"
        "+++ b/dispatch/DRW-9997/T01/sample.py\n"
        "@@ -0,0 +1,4 @@\n"
        '+"""RV-0007 夹具：受审样例。"""\n+\n+\n+def answer() -> int:\n',
        encoding="utf-8", newline="\n")
    facts = {"diff_path": DIFF, "arch_check": {"exit": 0}, "tests": {"exit": 0, "cmd": "fixture"}}
    bundle = code_bundle.build_bundle(root, TASK[0], TASK[1], [], [], facts, AT)
    manifest = code_bundle.task_path(bundle.task)
    target = root / manifest
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(bundle.to_bytes())
    raw = target.read_bytes()
    report = {
        "schema": "codist/review@2",
        "type": "code",
        "mode": "baseline",
        "stage": "已完工",
        "input": {
            "artifact": {
                "kind": "code", "id": bundle.task, "rev": 1,
                "label": "DRW-9997/T01 code bundle（AC-23 的 --blast 夹具）",
                "path": manifest,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes_len": len(raw),
            },
            "materials": bundle.materials(),
            "pins": [],
            "rubric": "codist/review-rubric@1",
        },
        "coverage": {"anchors": [], "req_refs": [], "ac_refs": [], "tasks": [bundle.task]},
        "findings": [],
        "exits": [
            {"cmd": "python -m codist.review check reviews/RV-0007 --blast", "exit_code": 0,
             "note": "夹具自检：束与报告逐字节绑定，undeclared 为空"},
        ],
        "conclusion": "pass",
        "reviewer": {"by": "supervisor-fixture", "role": "independent-reviewer",
                     "independence_declared": True},
        "at": AT,
        "brief": "AC-23 的仓库内夹具：一份 type=code 的 @2 报告，绑定 DRW-9997/T01 的 code 束；"
                 "受审材料只有样例文件与 diff，changed 为空所以 undeclared 为空，--blast 只需证明"
                 "「报告与束逐字节绑定、无未报改动」这条正例可过。非空 undeclared 的拒收由 T04 的"
                 "负例用例覆盖，不塞进仓库夹具。",
    }
    path = root / REPORT
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"bundle": manifest, "report": REPORT, "bytes": len(raw)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
