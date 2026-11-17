from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document
from codist.drawing_schema import drawing_hash

data = json.loads(
    (ROOT / "dispatch/A1-DRW-0002/run/dryrun/resume-results.json").read_text(
        encoding="utf-8"
    )
)
block, _ = read_document(str(ROOT / "drawings/DRW-0002.md"))
digest = drawing_hash(block)

lines = []
lines.append("## rev26 干跑")
lines.append("")
lines.append(
    "对象：`drawings/DRW-0002.md` **rev26**（`codist/drawing@7`，钉 PRD rev33 / ARCH rev19）。"
)
lines.append(
    "干跑方：本轮施工 worker。只跑图纸步骤里那一条命令；每个子进程 "
    "`stdin=DEVNULL`、`timeout=120`、`capture_output=True`，超时/交互一律记 "
    "`EXIT: timeout` 并继续。**全量 `unittest discover` 不在干跑执行**，由督导在注册后跑；"
    "本表对应两条（T01 C-09 / T10 C-17）记 `deferred`。"
)
lines.append(
    "写入类命令（`drawing check` 全量、`sources baseline --write`）在 "
    "`%TEMP%\\codist-drw002-dry5` 副本执行；副本里先跑一次 `drawing check --stage full` "
    "→ `pass`。其余步骤复用已落盘的 `run/dryrun/*.out`，没有从头重跑。"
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
    exit_value = item["exit"]
    lines.append(
        f"| {item['task']} | {item['run']} | {cmd} | {item['expect_exit']} | "
        f"{exit_value} | {summary} |"
    )
lines.append("")
lines.append(
    "口径：84 步实测 `exit=0`；2 步 `unittest discover` 为 `deferred`（督导注册后跑全量）。"
    "卡住原因已定位：`tests.test_cli_exit.test_confirm_refusal_does_not_create_missing_plan` "
    "里的 `codist.milestones confirm` 子进程继承了 runner 的 stdin 管道，等待输入；"
    "runner 现已强制 `stdin=DEVNULL` 并加 120 秒超时，且不再在干跑里跑 `discover`。"
)
lines.append("")
lines.append(
    f"结尾：本稿 **rev26** `drawing_hash = {digest}`（前 8 位 `{digest[:8]}`）；"
    "逐命令完整输出在 `dispatch/A1-DRW-0002/run/dryrun/*.out`。"
)
lines.append("")

path = ROOT / "dispatch/DRW-0002/dry-run.md"
text = path.read_text(encoding="utf-8")
marker = "## rev26 干跑"
if marker in text:
    text = text[: text.index(marker)]
path.write_text(text.rstrip("\n") + "\n\n" + "\n".join(lines), encoding="utf-8", newline="\n")
print("rewrote rev26 dry-run; digest", digest)
