"""ARCH 确认门的只读证据采集（codex-r2 MS23-08 的修复）。

只读：读 `docs/MILESTONES.draft.md` 机器块与已验证账本事件，调
`codist.milestones.arch_gate_report`，把**原始返回**（findings 原样、gate 原样）由
Python 直接以 UTF-8 写盘——不经 PowerShell 的 stdout 再编码，所以不会再出现
U+FFFD 替换字符。两个 case：

- ``no_now``：不注入 now（与 `confirm` 不传 `--now` 同一条路径）；
- ``now_2026_11_16T02_30``：注入一个**示例**时点，只用于证明「授权在有效期内可放行」；
  正式确认必须用督导确认时的真实时点重判，不能沿用这个固定值绕过到期。

命令：``py dispatch/MILESTONES-REV23/work/arch_gate_probe.py``
输出：``dispatch/MILESTONES-REV23/run/05-arch-gate.json``（原始结构化）与
``05-arch-gate.txt``（同一份数据的可读版，由本脚本生成，不是人工摘要）。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from codist import milestones
from codist.ledger_store import Ledger

ROOT = Path(".")
DRAFT = ROOT / "docs" / "MILESTONES.draft.md"
OUT_JSON = ROOT / "dispatch/MILESTONES-REV23/run/05-arch-gate.json"
OUT_TXT = ROOT / "dispatch/MILESTONES-REV23/run/05-arch-gate.txt"
COMMAND = "py dispatch/MILESTONES-REV23/work/arch_gate_probe.py"
CASES = (
    ("no_now", None),
    ("now_2026_11_16T02_30", "2026-11-16T02:30:00+08:00"),
)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    text = DRAFT.read_text(encoding="utf-8")
    block = json.loads(re.search(
        r"```codist-milestones\n(.*?)\n```", text, re.S
    ).group(1))
    events = list(Ledger(ROOT).verified_events())
    runs = []
    for case, now in CASES:
        findings, gate = milestones.arch_gate_report(block, ROOT, events, now=now)
        runs.append({"case": case, "now": now, "findings": findings, "gate": gate})
    payload = {
        "schema": "codist/arch-gate-probe@1",
        "command": COMMAND,
        "note": (
            "arch_gate_report 的原始返回（findings/gate 原样），本脚本以 UTF-8 直接写盘；"
            "两个 case 的区别只在注入的 now，未改任何仓库文件。"
            "now_2026_11_16T02_30 只是示例时点，正式确认必须用真实确认时点重判。"
        ),
        "runs": runs,
    }
    OUT_JSON.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    lines = [f"command: {COMMAND}", f"note: {payload['note']}"]
    for run in runs:
        lines.append(f"case: {run['case']}  now: {run['now']!r}")
        if not run["findings"]:
            lines.append("  findings: []")
        for item in run["findings"]:
            lines.append(f"  finding {item['code']} {item['path']}: {item['message']}")
        lines.append("  gate: " + json.dumps(run["gate"], ensure_ascii=False, sort_keys=True))
    OUT_TXT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("command:", COMMAND)
    for run in runs:
        kind = (run["gate"] or {}).get("kind")
        print(f"case={run['case']} now={run['now']!r} "
              f"findings={[i['code'] for i in run['findings']]} gate={kind}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
