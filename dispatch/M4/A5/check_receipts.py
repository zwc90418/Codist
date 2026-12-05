"""交叉核对 8 份收据的 §1 表格与 closure/summary 事实源（只读）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TASKS = [f"T0{i}" for i in range(1, 9)]


def main() -> int:
    closure = json.loads((ROOT / "docs/closure/M4.json").read_text(encoding="utf-8"))
    summary = json.loads(
        (ROOT / "dispatch/M4/A5/logs/summary.json").read_text(encoding="utf-8"))
    evidence = {(e["task"], e["id"]): e for e in closure["evidence"]
                if e.get("drawing") == "DRW-0014"}
    records = {(r["task"], r["id"]): r for r in summary["records"]}
    seen: list[tuple[str, str]] = []
    problems: list[str] = []
    for task in TASKS:
        path = ROOT / "dispatch/DRW-0014" / task / "receipt.md"
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.startswith("| C-"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) != 8:
                problems.append(f"{task}: 列数 {len(cells)} != 8: {line[:60]}")
                continue
            cid, cmd, expect, actual, rerun, sha, match, ac = cells
            seen.append((task, cid))
            item, rec = evidence.get((task, cid)), records.get((task, cid))
            if item is None or rec is None:
                problems.append(f"{task}/{cid}: closure 或 summary 缺这条")
                continue
            if cmd.strip("`") != item["cmd"].replace("{python}", "py -3"):
                problems.append(f"{task}/{cid}: 命令原文与 closure 不一致")
            if (expect, actual) != (str(item["expect_exit"]), str(item["actual_exit"])):
                problems.append(f"{task}/{cid}: expect/closure exit 不符")
            if rerun.strip("*") != str(rec["rerun_exit"]):
                problems.append(f"{task}/{cid}: 复跑 exit 与 summary 不符")
            if sha.strip("`") != rec["output_sha256"]:
                problems.append(f"{task}/{cid}: hash 与 summary 不符")
            want = ("一致" if rec["output_sha256"] == item["output_sha256"]
                    else "**不一致**（见 §4）")
            if match != want:
                problems.append(f"{task}/{cid}: 一致性标注不符（{match} vs {want}）")
            if not ac:
                problems.append(f"{task}/{cid}: AC 列空")
    print(f"收据表格行数 {len(seen)}，去重 {len(set(seen))}，closure 条数 {len(evidence)}")
    missing = sorted(set(evidence) - set(seen))
    extra = sorted(set(seen) - set(evidence))
    if missing:
        problems.append(f"漏条：{missing}")
    if extra:
        problems.append(f"多条：{extra}")
    for problem in problems:
        print("PROBLEM:", problem)
    print("PASS" if not problems else f"FAIL（{len(problems)} 项）")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
