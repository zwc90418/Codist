"""ARCH rev53 收尾：把已落盘的 `grant` 模块转正，并登记一条时钟例外。

背景（`arch check` 实测）：
  - `W_ARCH_PLANNED_MATERIALIZED`：`src/codist/grant.py` 已落盘但 ARCH 仍标 planned →
    「转正前禁止 arch register 与收口」，所以 rev53 必须把它转 existing（rev48 也是这样转正的）。
  - `E_ARCH_CLOCK_READ src/codist/grant.py:136`：`self.now()` 的 `self.now` 是构造时注入的
    可调用时钟（默认 `clock.utc_now`），不是隐式系统时钟；按形态判是误报，走
    `arch/clock-allowlist.json` 的限期例外（R1：例外必须有 owner 与到期日）。

用法：py -X utf8 dispatch/M10/rev53-promote-and-allow.py [--write]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_schema  # noqa: E402

TZ = timezone(timedelta(hours=8))
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"
ARCH = ROOT / "arch" / "ARCH-0001.md"
ALLOW = ROOT / "arch" / "clock-allowlist.json"
ENTRY = {
    "path": "src/codist/grant.py",
    "line": 136,
    "owner": "supervisor",
    "reason": "self.now 是 GrantCli 构造时注入的可调用时钟（默认 clock.utc_now），不是隐式系统时钟读取；按调用形态判属误报",
    "due": "M10B@2027-03-31",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()

    text = ARCH.read_text(encoding="utf-8")
    match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    block = json.loads(match.group(1))
    if block["revision"] != 53:
        raise SystemExit(f"expected ARCH revision 53, got {block['revision']}")
    promoted = []
    for module in block["modules"]:
        if module["id"] == "grant" and module.get("status") == "planned":
            module["status"] = "existing"
            promoted.append("grant")
    now = datetime.now(TZ).replace(microsecond=0).isoformat()
    block["confirmation"] = {"by": "supervisor", "at": now, "capability_ref": CAP,
                             "reason": "M10A 收口前：棘轮冻结到实测 + M10A 已交付模块 grant 转正"}
    rows = json.loads(ALLOW.read_text(encoding="utf-8")) if ALLOW.exists() else []
    if not any(row.get("path") == ENTRY["path"] and row.get("line") == ENTRY["line"] for row in rows):
        rows.append(ENTRY)
    print(json.dumps({"promoted": promoted, "allowlist_rows": len(rows), "at": now}, ensure_ascii=False, indent=2))
    if not args.write:
        print("（dry-run；加 --write 才写）")
        return 0
    ALLOW.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ARCH.write_text(text[:match.start()] + "```codist-arch\n" + json.dumps(block, ensure_ascii=False, indent=2)
                    + "\n```" + text[match.end():], encoding="utf-8")
    print("已写 clock-allowlist.json 与 ARCH 正文（grant → existing）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
