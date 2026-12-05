"""DRW-0045 草稿纠错：pin 到 PRD rev45、补 worker_prompt 接线、修 step expect、deliverables 回指 REQ-182。"""

import json
from pathlib import Path

PATH = Path("dispatch/M9/DRAW-0045/DRW-0045.draft.md")
FENCE = "```codist-drawing\n"
PRD_HASH = "e5c333f1c71a7132d8bf8202c9c2c4b9dfec78c199c3ef10ce29a772da098b1c"

text = PATH.read_text(encoding="utf-8")
start = text.index(FENCE) + len(FENCE)
end = text.index("\n```", start)
prose, block = text[:start], json.loads(text[start:end])

# ---- 正文 ----
prose = prose.replace("（REQ-151 / AC-176）", "（REQ-182 / AC-208）")
prose = prose.replace("REQ-151 的边界一条不少", "REQ-182 的边界一条不少")
prose = prose.replace(
    "| 需求 | `REQ-151`（自评审由 worker 触发、通道/模型/rubric 由配置决定、报告只读绑定哈希） |",
    "| 需求 | `REQ-182`（评审执行位置：worker 只触发、宿主执行；通道/模型/rubric 仍由 agents.json 决定，报告只读绑定哈希） |",
)
prose = prose.replace(
    "| 验收 | `AC-176`（c1 worker 选组拒、c2 改报告拒、c3 哈希绑定、c4 waive 拒） |",
    "| 验收 | `AC-208`（c1 绑定校验、c2 选组不旁路、c3 超时收尾、c4 fake 通道离线可跑） |",
)
prose = prose.replace(
    "| PRD | `PRD-0001` rev43（`72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181`） |",
    f"| PRD | `PRD-0001` rev45（`{PRD_HASH}`） |",
)
prose = prose.replace(
    "   AC-176 的字节篡改与 waive 拒收一条不放宽。",
    "   AC-208/c2 的选组不旁路与 AC-176 既有用例（字节篡改、waive 拒收）一条不放宽。",
)
prose = prose.replace(
    "4. **不回归**：AC-176 c1–c4 与 `review run` 直接路径零改动全绿；新路径可离线复跑。",
    "4. **不回归**：AC-176 c1–c4 与 `review run` 直接路径只当回归跑道（一行不改、全绿）；新路径可离线复跑。",
)

# ---- 机器块 ----
block["title"] = block["title"].replace("（REQ-151 / AC-176）", "（REQ-182 / AC-208）")
block["prd"] = {"id": "PRD-0001", "rev": 45, "hash": PRD_HASH}
arch = block["architecture"]
for module in arch["modules"]:
    module["change_reason"] = module["change_reason"].replace("REQ-151 / AC-176", "REQ-182 / AC-208")

wiring = {edge["id"]: edge for edge in arch["wiring"]}
wiring["W-01"]["negative_case"] = wiring["W-01"]["negative_case"]
wiring["W-02"]["negative_case"] = wiring["W-02"]["negative_case"].replace(
    "（AC-176/c1 不因新路径放宽）", "（AC-208/c1、c2 不因新路径放宽）")
wiring["W-04"] = {
    "id": "W-04",
    "from": "entrypoint:EP-01",
    "to": "worker_prompt#render_worker_prompt",
    "negative_case": "提示词的自审段落必须只写「写请求 → 等回执 → 读结论」三步：出现「在轮内直接跑 review run」或允许 worker 自选通道组/模型/rubric/报告路径，即视为契约破坏；无请求时宿主零进程。",
    "e2e": {"cmd": "{python} -m unittest tests.test_review_bridge", "expect_exit": 0},
    "negative": {
        "cmd": "{python} -m unittest tests.test_review_bridge.HostReview.test_bad_binding_rejected",
        "expect_exit": 0,
        "error_code": "E_FIELD_OUT_OF_RANGE",
    },
}
arch["wiring"] = [wiring[key] for key in ("W-01", "W-02", "W-03", "W-04")]

task = block["tasks"][0]
task["declarations"]["authority_of"] = [
    "review_channel#HostReview",
    "worker#execute_prepared",
    "worker_prompt#render_worker_prompt",
]
task["traces"]["prd"] = {"id": "PRD-0001", "rev": 45, "hash": PRD_HASH}
for deliverable in task["deliverables"]:
    deliverable["req_refs"] = ["REQ-182"]

steps = task["steps"]
steps[0]["expect"] = (
    "C-01 退出 1：经 entrypoint:EP-01 与 W-04 进入 tests/test_review_bridge，"
    "失败信息点名 test_bad_binding_rejected（AC-208/c1）等断言；红证在首次改实现前采集。"
)
steps[2]["expect"] = (
    "C-03 退出 0：既有 SelfReview 用例与 review run 直接路径零改动全绿；"
    "新路径在 fake 通道下离线跑通、不访问网络（AC-208/c4）。"
)
expected = {item["id"]: item for item in task["expected"]}
expected["X-02"]["assert"] = expected["X-02"]["assert"].replace(
    "AC-176/c2 的字节篡改拒收不因新路径放宽。",
    "AC-208/c2 的选组不旁路与 AC-176/c2 的字节篡改拒收不因新路径放宽。",
)
expected["X-04"]["assert"] = expected["X-04"]["assert"].replace(
    "AC-176/c1–c4 用例零改动全绿",
    "AC-176/c1–c4 用例只当回归跑道、零改动全绿",
)

body = json.dumps(block, ensure_ascii=False, indent=2)
PATH.write_text(prose + body + text[end:], encoding="utf-8", newline="\n")
print("draft patched:", PATH.stat().st_size)
