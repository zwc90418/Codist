"""PRD rev44：新增 REQ-182 / AC-208（评审执行位置），并按操作员授权代签。"""

import json
import re
from datetime import datetime
from pathlib import Path

from codist import prd_schema, review_placeholder
from codist.canonical import prd_hash

PATH = Path("prd/PRD-0001.md")
raw = PATH.read_text(encoding="utf-8")
m = re.search(r"```codist-prd\n(.*?)\n```", raw, re.S)
block = json.loads(m.group(1))
assert block["revision"] == 43, block["revision"]

block["revision"] = 44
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
        "worker 指定组或报告路径被忽略且记录为拒绝；c3 收尾：单次执行硬超时（默认 900 秒）以可区分回执收尾，"
        "会话退出后无残留评审进程；c4 零回归：AC-176/c1–c4 与 review run 直接路径零改动全绿，新路径在 "
        "fake 通道下离线可跑。"
    ),
    "verify": {
        "kind": "cases",
        "cases": [
            {"id": "c1", "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_bad_binding_rejected", "expect_exit": 0},
            {"id": "c2", "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_group_choice_ignored", "expect_exit": 0},
            {"id": "c3", "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_timeout_and_no_orphan", "expect_exit": 0},
            {"id": "c4", "cmd": "{python} -m unittest tests.test_worker_contract.SelfReview tests.test_review_run_path tests.test_review_bridge", "expect_exit": 0},
        ]
    },
})
block["confirmation"] = {
    "by": "supervisor",
    "at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "digest": prd_schema.confirmation_hash(block),
    "authorization": "operator@2026-11-29:review-bridge#PRD44",
}
digest = prd_hash(block)

path_text = PATH.read_text(encoding="utf-8")
start = path_text.index("```codist-prd") + len("```codist-prd\n")
end = path_text.index("\n```", start)
new_body = json.dumps(block, ensure_ascii=False, indent=2)
updated = path_text[:start] + new_body + path_text[end:]

record = (
    "> 版本记录：**rev44**（2026-11-29）按操作员授权新增一条需求：**REQ-182 评审执行位置——worker 只触发、"
    "宿主执行**（`AC-208` c1–c4）。起因：codex worker 的 `--sandbox workspace-write` 约束子进程，嵌套 codex "
    "连不出网且 `CODEX_HOME` 在工作区外不可写；`network_access=true` 与工作区内 `CODEX_HOME` 均不足以跑通，"
    "后者还会把认证暴露给 worker。正文只增 REQ-182 与 AC-208 两条，既有 181 条需求与 207 条验收**逐字不变**；"
    "授权串 `operator@2026-11-29:review-bridge#PRD44`；讨论锚点 "
    "`reqdiscuss/codist/2026-11-29-review-execution-bridge.md#02`。\n\n"
)
anchor = "> 版本记录：**rev43**"
updated = updated.replace(anchor, record + anchor, 1)
PATH.write_text(updated, encoding="utf-8", newline="\n")

ph = Path("reviews/PRD-0001.rev44.placeholder.json")
ph.write_text(json.dumps(review_placeholder.make_placeholder(
    "prd", "PRD-0001", 44, digest,
    reason="M9 收口班：按操作员授权新增 REQ-182（评审执行位置：worker 只触发、宿主执行）与其 AC-208；"
           "既有 181 条需求与 207 条验收逐字不变。",
    target_milestone="M9",
    created_by="supervisor",
    at=block["confirmation"]["at"],
), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

print("revision", block["revision"], "prd_hash", digest, "placeholder", ph)
