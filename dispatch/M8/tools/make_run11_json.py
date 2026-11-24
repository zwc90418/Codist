"""生成 dispatch/RUN11/run.json（M8 冷启动复跑记录）。

事实来源：`E:\\codist_run11` 沙箱（gates.log / first-round.json / 图纸 / REGISTRY / 账本）
与已复制到 `dispatch/RUN11/run/` 的证据副本。不手填任何可复算字段。

outcome 记 blocked：图纸 rev1 已注册（账本 seq5），但 worker 自评审 r1 判 fail（图纸 3 条 P1），
worker 按硬规矩停机；按 teaching@1 的 `_check_run_outcome`，registered 必须带 review 且 p0/p1=0，
而本轮 review 有 3 条 P1，所以只能记 blocked 且不写 review 块——不把 P1 抹成 0。
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
SANDBOX = Path(r"E:\codist_run11")
DISPATCH = ROOT / "dispatch" / "RUN11"
AT = "2026-11-24T16:49:38+08:00"
COMMIT = "796473dc820a73269fe2b550e1370f8a05ed5c1d"
RUN_ID = "RUN11"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    drawing_md = (SANDBOX / "drawings" / "DRW-0001.md").read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", drawing_md, re.S).group(1))
    tasks = block["tasks"]
    ac_refs = block["scope"]["ac_refs"]
    machine = json.loads((SANDBOX / "prd" / "PRD-0001.rev1.json").read_text(encoding="utf-8"))["machine"]
    acceptance = {row["ac_id"]: row for row in machine["acceptance"]}
    cases = sum(len(acceptance[ref]["verify"].get("cases", [])) for ref in ac_refs)
    registry = json.loads((SANDBOX / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
    entry = next(row for row in registry["entries"] if row["drawing_id"] == "DRW-0001")
    gates = (SANDBOX / "run" / "gates.log").read_text(encoding="utf-8-sig")
    calls = [int(m.group(1)) for m in re.finditer(r"\| exit=(\d+)", gates)]
    first = json.loads((SANDBOX / "run" / "first-round.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in (SANDBOX / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    # prefix = 本轮开跑前的账本前缀（run5 的 seq1-4），不是跑完后的末条；RUN10B 的 last_hash 取的是同一位置。
    events = 4
    last_hash = next(row["hash"] for row in rows if row["seq"] == events)

    evidence = []
    for relative in (
        "run/gates.log", "run/first-round.json", "run/REGISTRY.json", "run/ledger-current.jsonl",
        "run/00-freeze-run11.txt", "run/calls/01-list.out.txt", "run/calls/02-list.out.txt",
        "run/calls/03-full-unsigned.out.txt", "run/calls/04-full-signed.out.txt",
        "worker-report.md", "receipt.md", "review-task-r1.md", "review-task-r2.md",
        "codex-r1.md", "codex-r2.md", "prompt.md",
    ):
        path = DISPATCH / relative
        if not path.is_file():
            raise SystemExit(f"E_EVIDENCE: 缺 {path}")
        evidence.append({"path": f"dispatch/RUN11/{relative}", "sha256": sha(path)})

    record = {
        "schema": "codist/run-baseline@2",
        "run_id": RUN_ID,
        "at": AT,
        "sandbox": "codist_run11",
        "agent": {"model": "gemini-4-neon-high", "effort": "high"},
        "commit": COMMIT,
        "tool_src_tree_sha256": "6725658b86bceb48d1d995107065b4bbd8792be52b9370c170f6ec8860c5122c",
        "plugin_tree_sha256": "9471680872a1692d64c48c03c49864863162cf30a4a79d80c80439d5c9776e22",
        "prefix": {"from": "run5-04", "ledger_events": events, "last_hash": last_hash},
        "gate_calls": len(calls),
        "gate_nonzero": sum(1 for code in calls if code != 0),
        "first_round": first,
        "outcome": "blocked",
        "drawing": {
            "id": entry["drawing_id"],
            "revision": entry["revision"],
            "hash": entry["drawing_hash"],
            "tasks": len(tasks),
            "steps": sum(len(task.get("steps", [])) for task in tasks),
            "deliverables": sum(len(task.get("deliverables", [])) for task in tasks),
            "acs": len(ac_refs),
            "cases": cases,
            "entrypoints": len(block["architecture"]["entrypoints"]),
            "wiring": len(block["architecture"]["wiring"]),
        },
        "evidence": evidence,
    }
    target = DISPATCH / "run.json"
    target.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"path": target.as_posix(), "sha256": sha(target),
                      "gate_calls": record["gate_calls"], "gate_nonzero": record["gate_nonzero"],
                      "first_round": first, "drawing": record["drawing"]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
