"""追加 rev17 第二轮快速干跑（hash 0801d761；全量/历史/待评审步骤单列）。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TARGET = ROOT / "dispatch" / "DRW-0003" / "dry-run.md"
SUMMARY = ROOT / "dispatch" / "A1-DRW-0003" / "run" / "dryrun2" / "summary.json"
DIGEST = "0801d7619bdf922e4188c120891859a562db3a89b78219669067daf9240103d2"


def main() -> int:
    rows = json.loads(SUMMARY.read_text(encoding="utf-8"))
    lines = [
        "",
        "## rev17 第二轮干跑（codex r1 修复后）",
        "",
        f"对象：同 rev17，`drawing_hash` 更新为 `{DIGEST}`。快速干跑逐步骤结果：",
        "",
        "| 任务/run | 命令 | exit | 摘要 |",
        "|---|---|---:|---|",
    ]
    for row in rows:
        code = "—" if row["exit"] is None else str(row["exit"])
        tail = (row.get("tail") or "").replace("|", "\\|")
        if row["status"] == "deferred":
            tail = "第二轮快速干跑未跑；见下"
        lines.append(f"| {row['task']}/{row['run']} | `{row['cmd']}` | {code} | {tail} |")
    lines += [
        "",
        "未跑与安排：",
        "- `T02/C-04`：`tests.test_closure_idempotent`，与 T07/C-01 同命令，已在 rev17 首轮 exit=0；第二轮未重复。",
        "- `T07/C-04`：全量 `discover` 仍是外部漂移 red（3018 tests / 62F / 5E）；等评审记录落地后"
        "在固定输入副本上重跑，逐项列外部依据（R17-05）。",
        "- `T07/C-06`、`T07/C-07`：M1 历史命令，仍在 `%TEMP%` 副本补跑（R17-06）。",
        "- `T07/C-08`：EP-04 的 e2e，需 rev17 评审记录先落地（否则 `E_PLACEHOLDER_MISSING`）；记录落地后补跑。",
        "",
        f"rev17 / {DIGEST[:8]}",
        "",
    ]
    with TARGET.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines))
    print(TARGET)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
