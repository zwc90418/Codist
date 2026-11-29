"""PRD rev47：按 astra r2 的 3×P1 修 REQ-182 与 AC-208（报告/回执路径、rubric 归属）。"""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from codist import prd_schema, review_placeholder
from codist.canonical import prd_hash

PATH = Path("prd/PRD-0001.md")
FENCE = "```codist-prd\n"
AUTHORIZATION = "operator@2026-11-29:prd-shape-repair#PRD44"

raw = PATH.read_text(encoding="utf-8")
start = raw.index(FENCE) + len(FENCE)
end = raw.index("\n```", start)
block = json.loads(raw[start:end])
assert block["revision"] == 46, block["revision"]

REQ182 = (
    "评审执行：worker 触发、宿主执行。worker 写 dispatch/<TASK>/review-request-<N>.json（字段见 AC-208），"
    "宿主窗口内代跑既有 codist.review run，回执写同目录 review-result-<N>.json；"
    "报告仍落 reviews/<dispatch>.json（第 N 轮 -rN），只读并绑制品哈希；组/模型由 agents.json 定，"
    "rubric 沿用 review 的固定 rubric；worker 不得指定组/模型/rubric/报告路径或 waive；"
    "缺项或绑定不符一律拒且不起进程，超时即收尾并杀残留。"
)
assert len(REQ182) <= 300, len(REQ182)
AC208 = (
    "c1 绑定校验：请求缺少 task/dispatch_id/run_id/round，或 run_id 与当前执行不符、轮次超过 "
    "max_self_review_rounds、同一轮重复投递 → 拒（E_FIELD_OUT_OF_RANGE），不启动评审进程、不产报告；"
    "type 可省略（省略即按 code 处理，缺省发生在宿主读取时，因此不算缺项）。"
    "c2 选组不旁路：宿主执行的就是既有 codist.review run——通道组与模型由 agents.json 决定、"
    "rubric 由 review_schema.RUBRIC 固定（不是 agents.json 字段，worker 也无权指定），报告落 "
    "reviews/<dispatch>.json（第 N 轮 -rN）；worker 若携带组/模型/rubric/报告路径字段，宿主忽略该字段、"
    "照常按配置启动评审并在回执里记 ignored_fields（不因这些字段拒绝整次请求，也不采用它们的值）。"
    "c3 收尾：单次执行硬超时（默认 900 秒）以可区分回执收尾，会话退出后无残留评审进程。"
    "c4 新路径在 fake 通道下离线可跑，不访问网络。"
    "四个用例由 DRW-0045/T01 交付，交付前 tests/test_review_bridge.py 尚不存在，本条的用例目标只作"
    "待交付登记（注册门对不可达目标只报警告）。"
)
req = next(item for item in block["requirements"] if item["req_id"] == "REQ-182")
req["statement"] = REQ182
ac = next(item for item in block["acceptance"] if item["ac_id"] == "AC-208")
ac["criterion"] = AC208

block["revision"] = 47
block["confirmation"] = {
    "by": "agent",
    "at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "digest": prd_schema.confirmation_hash(block),
    "authorization": AUTHORIZATION,
}
lines = raw.splitlines(keepends=True)
assert lines[2].startswith("> 版本记录：**rev46**"), lines[2][:40]
lines[2] = lines[2].replace(
    "「机器块除 `revision` / `confirmation.at` / `confirmation.digest` 外与 rev44 逐字相同」",
    "「机器块除 `revision` / `confirmation.at` 外与 rev44 逐字相同」",
)
REV47 = (
    "> 版本记录：**rev47**（2026-11-29）按独立只读评审 r2（`dispatch/M9/REVIEW-PRD46/astra-r1-rev46.md`，"
    "`gpt-6.2-astra`，fail：3 条 P1）改：① P1-1 `REQ-182` 写全三处路径——请求 "
    "`dispatch/<TASK>/review-request-<N>.json`、回执 `review-result-<N>.json`（同目录）、报告 "
    "`reviews/<dispatch>.json`（第 N 轮 `-rN`）；② P1-3 20 条讨论条款补齐 `kind`/`text`/`full_digest`/"
    "`section_digest` 绑定后重判；③ P1-2 rubric 归属改正：组与模型由 `agents.json` 决定，rubric 由 "
    "`review_schema.RUBRIC` 固定（不是配置字段），`AC-208/c2` 同步写明；④ P3 修版本记录里「rev44→45 "
    "`confirmation.digest` 未变」的表述与差异材料按 `rule` 分组。既有 181 REQ / 207 AC 仍逐字不变。"
)
head = "".join(lines[:2]) + REV47 + "\n" + "".join(lines[2:])
start = head.index(FENCE) + len(FENCE)
end = head.index("\n```", start)
tmp = PATH.with_suffix(".md.tmp")
tmp.write_text(head[:start] + json.dumps(block, ensure_ascii=False, indent=2) + head[end:],
               encoding="utf-8", newline="\n")
os.replace(tmp, PATH)
digest = prd_hash(block)

base = json.loads(Path("docs/prd-contract-baseline.json").read_text(encoding="utf-8"))
base["prd"] = {"id": "PRD-0001", "revision": 47, "hash": digest}
base["frozen_at"] = block["confirmation"]["at"]
Path("docs/prd-contract-baseline.json").write_text(
    json.dumps(base, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

placeholder = review_placeholder.make_placeholder(
    "prd", "PRD-0001", 47, digest,
    reason="PRD rev47（按 astra r2 修路径与 rubric 归属）的复审待跑",
    target_milestone="M9",
    created_by="supervisor",
    at=block["confirmation"]["at"],
)
Path("reviews/PRD-0001.rev47.placeholder.json").write_text(
    json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

print("rev47 prd_hash", digest, "req_len", len(REQ182), "ac_len", len(AC208))
proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.prd", "check", str(PATH),
                       "--root", ".", "--stage", "list"], capture_output=True, text=True,
                      encoding="utf-8", errors="replace")
try:
    findings = json.loads(proc.stdout)
except ValueError:
    print(proc.stdout[-800:], proc.stderr[-800:])
    raise SystemExit(1)
blocks_found = [item for item in findings if item.get("severity") == "block"]
print("blocks", len(blocks_found), "warns", len(findings) - len(blocks_found))
for item in blocks_found:
    print(item["code"], item["path"], item["message"][:150])
raise SystemExit(0 if not blocks_found else 1)
