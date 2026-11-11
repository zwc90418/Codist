"""RV-07：把争议裁决合同独立成 REQ-139（M7 实现），REQ-19 只留指针。"""

from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(r"F:\codist")
DOC = ROOT / "reqdiscuss" / "codist" / "2026-11-11-m6-review.md"
PRD = ROOT / "prd" / "PRD-0001.md"

SECTION = """

## 争议裁决合同（M6 只落合同，M7 实现）

findings 争议走三段：机械筛 → 督导判（建议通道不同于 findings 来源）→ **争议方仍反驳才**
`BLOCK_VERDICT_CONFLICT` 问人；督导可发回证据要求自查，那是一次重派。
裁决前任务状态不得改变，裁决后按结论推进。M6 只保留合同与 cases，不实现裁决。
"""

STATEMENT = (
    "findings 争议按三段处理：机械筛 → 督导判（通道不同于 findings 来源）→ 争议方仍反驳才 "
    "BLOCK_VERDICT_CONFLICT 问人；督导可发回证据自查并计一次重派；裁决前任务状态不得改变，"
    "裁决后按结论推进。M6 只保留合同与验收，裁决实现归 M7。"
)

CRITERION = (
    "争议裁决合同：c1 督导裁决后按结论推进；c2 争议方仍反驳才 BLOCK_VERDICT_CONFLICT 问人；"
    "c3 未经督导判即改变任务状态被拒；c4 发回证据自查计一次重派。"
)


def main() -> None:
    text = DOC.read_text(encoding="utf-8")
    if "## 争议裁决合同" not in text:
        DOC.write_text(text.rstrip("\n") + SECTION, encoding="utf-8", newline="\n")

    raw = PRD.read_text(encoding="utf-8")
    match = re.search(r"```codist-prd\n(.*?)\n```", raw, re.S)
    block = json.loads(match.group(1))
    reqs = {item["req_id"]: item for item in block["requirements"]}
    acs = {item["ac_id"]: item for item in block["acceptance"]}

    req19 = reqs["REQ-19"]
    req19["statement"] = (
        "reviewer 通道是全局配置：1–5 组（通道 × 供应商 × 模型）按优先级串行探针，第一个成功即用；"
        "单次评审预算 ≤6 次或 15 分钟，worker ≤3 次或 90 分钟；全失败按 15 分钟 / 1 小时 / 3 小时退避，"
        "退避只产生 retry_after；全失败落 review.failed、不放行；报告记录实际组与提示词哈希。"
        "争议裁决合同独立成条（REQ-139，M7 实现），M8 复用同一配置与探针。"
    )
    assert len(req19["statement"]) <= 300

    if "REQ-139" not in reqs:
        block["requirements"].append({
            "req_id": "REQ-139",
            "statement": STATEMENT,
            "origin": "user",
            "source_refs": ["codist/2026-11-11-m6-review#15"],
            "acceptance": ["AC-164"],
        })
        cases = [
            {"id": f"c{n}", "cmd": f"{{python}} -m unittest tests.test_dispute_contract.Dispute.test_c{n}",
             "expect_exit": 0}
            for n in range(1, 5)
        ]
        block["acceptance"].append({
            "ac_id": "AC-164",
            "criterion": CRITERION,
            "verify": {"kind": "cases", "cases": cases},
        })

    raw = raw[: match.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + raw[match.end(1):]
    PRD.write_text(raw, encoding="utf-8", newline="\n")
    print("reqs", len(block["requirements"]), "acs", len(block["acceptance"]))


if __name__ == "__main__":
    main()
