"""把 T04 的裁定十接到 prompt 末尾，并落一份 ruling-10.md（两者幂等）。"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

ADD = """## 督导裁定十（第 11 轮）

1. **两个新红是 P1，不是 P2。** 我在 HEAD 工作树逐个实跑过：
   - `tests.test_worker_contract.ReviewEntry.test_c5`：HEAD `OK`，现在 `FAIL`（`len(reports)==0`）。
   - `tests.test_agents_config.test_configured_review_limit_blocks_next_run_before_channel`：
     HEAD 6 例全 `OK`，现在 `review.run` 返回 2（还在产 Markdown `delta.report.md`）。
   判据固定：**HEAD 绿、现在红的测试一律 P1**。"旧测试""不在原写集""消费者未迁移"都不是理由。
2. 写集补充授权：`tests/test_agents_config.py`（只此一个文件，其他写集不变）。
3. 两条都必须**迁移**，不许删、不许 skip、不许放宽断言：
   - `test_c5`：从 `run` 回执里读正式报告路径 → 直接解析那份 JSON → 保留 `@2`/`type`/`artifact.kind`
     断言；"缺 mode/stage/coverage/pins 被拒"的负例一字不改。
   - `test_configured_review_limit_blocks_next_run_before_channel`：finding 码换闭集内的；
     第一轮产出的正式 JSON 用来绑定第二轮（不要自造 Markdown）；第三轮断言拒码 + 通道未被调用 +
     产物字节不变。
4. **报告交接方式（流程，不是代码）**：`run_worker` 用 `codex -o` 把**你最后一条聊天消息**写进
   `report.md`。所以最后一条消息必须是**完整回执本体**（七步证据表、AC-23/24/25、回归计数、
   P0/P1/P2 列举），结尾 `STATUS: done`；在会话里另外写 `report.md` 会被你自己的最后一条消息覆盖。
5. **自检硬门**：写 `STATUS: done` 之前必须实跑并贴出 exit：
   `tests.test_worker_contract`、`tests.test_agents_config`、`tests.test_m6_review`、
   `tests.test_review_report`、`tests.test_submit_review_report`、`tests.test_code_bundle`、
   `tests.test_review_channel`、`tests.test_review_lenses`、`tests.test_arch_rubric`——**全 `OK`**。
   任一条红，不许写 `STATUS: done`；写 `STATUS: propose` 并说明差什么。
6. 四项 P2 仍是债，不在本轮；但 P2 #3/#4 说的"旧测试仍失败"必须在本轮**消失**。
   其余签收条件（`review_schema.py` 逐字节不变、`arch check` 退出 0、不写 Git/账本）不变。
"""

r10 = ROOT / "dispatch/DRW-0024/T04/ruling-10.md"
if not r10.exists():
    r10.write_text(ADD, encoding="utf-8", newline="\n")

prompt = ROOT / "dispatch/DRW-0024/T04/prompt.md"
text = prompt.read_text(encoding="utf-8")
if "督导裁定十" not in text:
    prompt.write_text(text.rstrip("\n") + "\n\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
