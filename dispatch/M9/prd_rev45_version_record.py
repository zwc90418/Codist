"""PRD rev45：补 rev44 漏写的版本记录行（正文机器块除 revision 外与 rev44 逐字相同）。"""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from codist import prd_schema
from codist.canonical import prd_hash

PATH = Path("prd/PRD-0001.md")
FENCE = "```codist-prd\n"
AUTHORIZATION = "operator@2026-11-29:prd-shape-repair#PRD44"

raw = PATH.read_text(encoding="utf-8")
start = raw.index(FENCE) + len(FENCE)
end = raw.index("\n```", start)
block = json.loads(raw[start:end])
assert block["revision"] == 44, block["revision"]

REV45 = (
    "> 版本记录：**rev45**（2026-11-29）只补 rev44 漏写的版本记录行：机器块除 `revision` 外与 rev44 逐字相同，"
    "需求正文、验收条目、confirmation 的 `authorization` 不变（同一授权 `operator@2026-11-29:prd-shape-repair#PRD44`）。"
)
REV44 = (
    "> 版本记录：**rev44**（2026-11-29）按操作员授权（`operator@2026-11-29:prd-shape-repair#PRD44`）只做形态修复："
    "新增 REQ-182（评审执行位置：worker 只触发、宿主执行）与 AC-208（c1 绑定校验 / c2 选组不旁路 / c3 超时收尾 / "
    "c4 fake 通道离线可跑），既有 181 REQ / 207 AC 语义逐字不变；27 条存量 manual 与只读命令类验收**不改**，"
    "按 `docs/prd-contract-baseline.json` 重新冻结 pin（条目不变）；讨论锚点见 "
    "`reqdiscuss/codist/2026-11-29-review-execution-bridge.md`（#01 背景 / #02 决策 / #03 边界）。"
)
lines = raw.splitlines(keepends=True)
assert lines[2].startswith("> 版本记录：**rev43**"), lines[2][:40]
head = "".join(lines[:2]) + REV45 + "\n" + REV44 + "\n" + "".join(lines[2:])
start = head.index(FENCE) + len(FENCE)
end = head.index("\n```", start)
block = json.loads(head[start:end])
assert block["revision"] == 44, block["revision"]

block["revision"] = 45
block["confirmation"] = {
    "by": "agent",
    "at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "digest": prd_schema.confirmation_hash(block),
    "authorization": AUTHORIZATION,
}

tmp = PATH.with_suffix(".md.tmp")
tmp.write_text(head[:start] + json.dumps(block, ensure_ascii=False, indent=2) + head[end:],
               encoding="utf-8", newline="\n")
os.replace(tmp, PATH)
digest = prd_hash(block)

base = json.loads(Path("docs/prd-contract-baseline.json").read_text(encoding="utf-8"))
base["prd"] = {"id": "PRD-0001", "revision": 45, "hash": digest}
base["frozen_at"] = block["confirmation"]["at"]
Path("docs/prd-contract-baseline.json").write_text(
    json.dumps(base, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

print("rev45 prd_hash", digest)
proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.prd", "check", str(PATH),
                       "--root", ".", "--stage", "list"], capture_output=True, text=True,
                      encoding="utf-8", errors="replace")
print(proc.stdout[-3000:])
print(proc.stderr[-1000:])
raise SystemExit(proc.returncode)
