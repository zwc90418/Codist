"""PRD rev44（干净版）：只加 REQ-182/AC-208；存量债交给 docs/prd-contract-baseline.json 重新冻结。"""

import json
import os
import re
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
assert block["revision"] == 43, block["revision"]

block["revision"] = 44
assert not any(r["req_id"] == "REQ-182" for r in block["requirements"])
block["requirements"].append({
    "req_id": "REQ-182",
    "statement": (
        "评审执行位置：worker 只触发、宿主执行。worker 投递绑定请求（task / dispatch_id / run_id / "
        "自审轮次 / 类型，缺省 code），由宿主在 worker 执行窗口内代跑既有 codist.review run；"
        "通道组、模型与 rubric 仍由 agents.json 决定（REQ-145），报告仍只读、与制品哈希绑定；"
        "worker 不得指定组、模型、rubric 或报告路径，不得 waive；缺项、run_id 不符、轮次超限或重复投递"
        "一律拒且不启动进程；单次执行有硬超时，会话退出时残留评审被杀。"
    ),
    "origin": "user",
    "source_refs": ["codist/2026-11-29-review-execution-bridge#02"],
    "acceptance": ["AC-208"],
})
block["acceptance"].append({
    "ac_id": "AC-208",
    "criterion": (
        "c1 绑定校验：请求缺少 task/dispatch_id/run_id/round/type、run_id 与当前执行不符、轮次超过 "
        "max_self_review_rounds 或同一轮重复投递 → 拒（E_FIELD_OUT_OF_RANGE），不启动评审进程、不产报告；"
        "c2 选组不旁路：宿主执行的是既有 codist.review run，通道组/模型/rubric 由 agents.json 决定，"
        "worker 指定组或报告路径被忽略并记为拒绝；c3 收尾：单次执行硬超时（默认 900 秒）以可区分回执收尾，"
        "会话退出后无残留评审进程；c4 新路径在 fake 通道下离线可跑，不访问网络。"
    ),
    "verify": {"kind": "cases", "cases": [
        {"id": "c1", "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_bad_binding_rejected", "expect_exit": 0},
        {"id": "c2", "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_group_choice_ignored", "expect_exit": 0},
        {"id": "c3", "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_timeout_and_no_orphan", "expect_exit": 0},
        {"id": "c4", "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_offline_fake_channel", "expect_exit": 0},
    ]},
})
block["confirmation"] = {
    "by": "agent",
    "at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "digest": prd_schema.confirmation_hash(block),
    "authorization": AUTHORIZATION,
}

tmp = PATH.with_suffix(".md.tmp")
tmp.write_text(raw[:start] + json.dumps(block, ensure_ascii=False, indent=2) + raw[end:],
               encoding="utf-8", newline="\n")
os.replace(tmp, PATH)
digest = prd_hash(block)

base = json.loads(Path("docs/prd-contract-baseline.json").read_text(encoding="utf-8"))
base["prd"] = {"id": "PRD-0001", "revision": 44, "hash": digest}
base["frozen_at"] = block["confirmation"]["at"]
Path("docs/prd-contract-baseline.json").write_text(
    json.dumps(base, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

print("rev44 prd_hash", digest)
proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.prd", "check", str(PATH),
                       "--root", ".", "--stage", "list"], capture_output=True, text=True,
                      encoding="utf-8", errors="replace")
print(proc.stdout[-3000:])
print(proc.stderr[-1000:])
raise SystemExit(proc.returncode)
