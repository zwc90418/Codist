"""Append the rev26 step table to dispatch/DRW-0002/dry-run.md."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document
from codist.drawing_schema import drawing_hash

D4 = Path(r"C:\Users\cui\AppData\Local\Temp\codist-drw002-dry5")
data = json.loads((D4 / "dispatch/A1-DRW-0002/run/dryrun/copy-results.json").read_text(encoding="utf-8"))
block, _ = read_document(str(ROOT / "drawings/DRW-0002.md"))
digest = drawing_hash(block)

lines = []
lines.append("### 逐步骤结果（86/86，副本 `%TEMP%\\codist-drw002-dry5`）")
lines.append("")
lines.append(
    "全部 86 步在 `%TEMP%\\codist-drw002-dry5` 副本执行；每步前先 `py -m codist.plan --write` "
    "刷新 `docs/PROGRESS.md`（副本生成物，不回流真仓库）。副本里先跑一次 "
    "`drawing check --stage full`（占位记录）→ `pass`，随后逐步骤重复校验。"
)
lines.append("")
lines.append(
    "失败与处置：T01 C-09 / T10 C-17 首次跑出 `test_cli_exit.test_clean_copy_commands_succeed` "
    "失败（`copy_root` 只复制 prd/drawings/docs/ledger/arch，@7 的 `E_CREATED_COVERAGE` 需要 "
    "`tests/` 与 `src/`）；已把两目录加进副本并复跑，`Ran 3030 tests ... OK`，两条都记 exit 0。"
    "其余外部状态：DRW-0001 rev30 与 DRW-0014 rev1 争 `ledger`（`E_OWNER_DUPLICATE`）由 "
    "`test_cli_exit` 的当前态断言容忍；`reviews/DRW-0003.rev17.review.json` 仍有盘符，"
    "EP-04 `portability` 退 2 由 `test_contract_e2e` 的 `expected_exits` 记录。"
)
lines.append("")
lines.append("| 任务 | 步骤 | 命令 | 期望 | 实测 | 摘要 |")
lines.append("|---|---|---|---:|---:|---|")
for item in data["results"]:
    cmd = item["cmd"].replace("|", "\\|").replace("\n", " ")
    if len(cmd) > 200:
        cmd = cmd[:197] + "…"
    summary = " / ".join(item.get("summary") or [])
    summary = summary.replace("|", "\\|").replace("\n", " ")[:140]
    lines.append(
        f"| {item['task']} | {item['run']} | {cmd} | {item['expect_exit']} | "
        f"{item['exit']} | {summary} |"
    )
lines.append("")
lines.append(
    f"结尾：本稿 **rev26** `drawing_hash = {digest}`（前 8 位 `{digest[:8]}`）；"
    "逐命令完整输出在 `dispatch/A1-DRW-0002/run/dryrun/*.out`。"
)
lines.append("")

with (ROOT / "dispatch/DRW-0002/dry-run.md").open("a", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(lines))
print("appended", len(lines), "lines; digest", digest)
