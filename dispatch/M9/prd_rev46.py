"""PRD rev46：按 astra r1 的 4×P1 + 3×P2 修订 REQ-182/AC-208 与版本记录（不改既有 181 REQ / 207 AC）。"""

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
assert block["revision"] == 45, block["revision"]

REQ182 = (
    "评审执行位置：worker 触发、宿主执行。worker 写 dispatch/<TASK>/review-request-<N>.json"
    "（task/dispatch_id/run_id/round/type，缺省 code），宿主在执行窗口代跑既有 codist.review run，"
    "回执写 review-result-<N>.json；通道/模型/rubric 仍由 agents.json 决定，报告只读、绑制品哈希；"
    "worker 不得指定组/模型/rubric/报告路径，不得 waive；缺项、run_id 不符、超轮次或重复投递一律拒且不起进程；"
    "单次执行有硬超时，退出时杀残留评审。"
)
AC208 = (
    "c1 绑定校验：请求缺少 task/dispatch_id/run_id/round，或 run_id 与当前执行不符、轮次超过 "
    "max_self_review_rounds、同一轮重复投递 → 拒（E_FIELD_OUT_OF_RANGE），不启动评审进程、不产报告；"
    "type 可省略（省略即按 code 处理，缺省发生在宿主读取时，因此不算缺项）。"
    "c2 选组不旁路：宿主执行的是既有 codist.review run，通道组/模型/rubric 由 agents.json 决定；"
    "worker 若携带组/模型/rubric/报告路径字段，宿主忽略该字段、照常按配置启动评审并在回执里记 "
    "ignored_fields（不因这些字段拒绝整次请求，也不采用它们的值）。"
    "c3 收尾：单次执行硬超时（默认 900 秒）以可区分回执收尾，会话退出后无残留评审进程。"
    "c4 新路径在 fake 通道下离线可跑，不访问网络。"
    "四个用例由 DRW-0045/T01 交付，交付前 tests/test_review_bridge.py 尚不存在，本条的用例目标只作"
    "待交付登记（注册门对不可达目标只报警告）。"
)
assert len(REQ182) <= 300, len(REQ182)

req = next(item for item in block["requirements"] if item["req_id"] == "REQ-182")
req["statement"] = REQ182
ac = next(item for item in block["acceptance"] if item["ac_id"] == "AC-208")
ac["criterion"] = AC208

block["revision"] = 46
block["confirmation"] = {
    "by": "agent",
    "at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "digest": prd_schema.confirmation_hash(block),
    "authorization": AUTHORIZATION,
}

lines = raw.splitlines(keepends=True)
assert lines[2].startswith("> 版本记录：**rev45**"), lines[2][:40]
lines[2] = lines[2].replace(
    "机器块除 `revision` 外与 rev44 逐字相同",
    "机器块除 `revision` / `confirmation.at` / `confirmation.digest` 外与 rev44 逐字相同",
)
lines[3] = lines[3].replace(
    "27 条存量 manual 与只读命令类验收**不改**",
    "存量验收债 53 条（28 `manual_fields` / 13 `readonly_command` / 12 `two_criteria`）**不改**",
)
REV46 = (
    "> 版本记录：**rev46**（2026-11-29）按独立只读评审 r1（`dispatch/M9/REVIEW-PRD45/astra-r1-rev45.md`，"
    "`gpt-6.2-astra`，fail：4 条 P1 + 3 条 P2）改：① P1-1 `REQ-182` 补请求/回执路径与 `type` 缺省口径；"
    "② P1-2 `AC-208/c1` 把「缺 type」移出必拒项、`c2` 写明「忽略字段并记 `ignored_fields`、不拒整次请求」；"
    "③ P1-3 讨论文档 12 条判定缺绑定字段 → 按 `codist.claims init` 重建骨架后重判（20 条）；"
    "④ P1-4 新增 `#04` 锚点，把操作员拒绝的「忽略规则的跳过态」记为 `out_of_scope` 并写明三条理由；"
    "⑤ P2 修版本记录的两处不实表述（「逐字相同」漏了 `confirmation`、「27 条」应为 53 条）；"
    "⑥ P2-8 `AC-208` 写明四个用例由 DRW-0045/T01 交付、交付前只作待交付登记。既有 181 REQ / 207 AC 仍逐字不变。"
)
head = "".join(lines[:2]) + REV46 + "\n" + "".join(lines[2:])
start = head.index(FENCE) + len(FENCE)
end = head.index("\n```", start)

tmp = PATH.with_suffix(".md.tmp")
tmp.write_text(head[:start] + json.dumps(block, ensure_ascii=False, indent=2) + head[end:],
               encoding="utf-8", newline="\n")
os.replace(tmp, PATH)
digest = prd_hash(block)

base = json.loads(Path("docs/prd-contract-baseline.json").read_text(encoding="utf-8"))
base["prd"] = {"id": "PRD-0001", "revision": 46, "hash": digest}
base["frozen_at"] = block["confirmation"]["at"]
Path("docs/prd-contract-baseline.json").write_text(
    json.dumps(base, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

placeholder = review_placeholder.make_placeholder(
    "prd", "PRD-0001", 46, digest,
    reason="PRD rev46（按 astra r1 修订 REQ-182/AC-208）的复审待跑",
    target_milestone="M9",
    created_by="supervisor",
    at=block["confirmation"]["at"],
)
Path("reviews/PRD-0001.rev46.placeholder.json").write_text(
    json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

print("rev46 prd_hash", digest, "req_len", len(REQ182), "ac_len", len(AC208))
proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.prd", "check", str(PATH),
                       "--root", ".", "--stage", "list", "--json"], capture_output=True, text=True,
                      encoding="utf-8", errors="replace")
try:
    findings = json.loads(proc.stdout)
except ValueError:
    print(proc.stdout[-1500:], proc.stderr[-800:])
    raise SystemExit(1)
blocks_found = [item for item in findings if item.get("severity") == "block"]
print("blocks", len(blocks_found), "warns", len(findings) - len(blocks_found))
for item in blocks_found:
    print(item["code"], item["path"], item["message"][:160])
raise SystemExit(0 if not blocks_found else 1)
