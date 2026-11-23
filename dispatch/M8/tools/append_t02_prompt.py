"""把 T02 的裁定九摘要接到 prompt 末尾（幂等：已含"裁定九"则跳过）。"""

from pathlib import Path

ADD = """
## 督导裁定九（先读 dispatch/DRW-0024/T02/ruling-9.md；裁定七的「review_model 不许改」作废）

1. **授权 `review_model.py` 等量替换**（净 ≤ 0，仍 617 上限）：`type=code` 的 `mode` = 注入 `prior_report`
   则 `delta`，未注入则 `baseline`；形状不合法 → `E_FIELD_OUT_OF_RANGE`，**不许**降级 baseline、不许 glob 猜。
2. **权威输入**：前报 = 调用方显式 `--prior-review <path>`（读文件算 sha256 注入）；轮次 = 账本里该任务
   `review.requested` 条数 + 1；delta_diff 哈希 = 束里的 `diff_hash`（不重算）。
3. **c3 生产接缝已落**：`dispatch/M8/tools/build_code_bundle.py` 跑门禁并把 `arch_check.exit` / `tests.exit`
   写进 `code_facts`；`review run` 只读只校验，缺键 → `E_FIELD_MISSING` 且 0 次调用，红 → 退出非 0 且 0 次调用。
   你的 c3 用临时根夹具束验这两条。
4. 额度不变：`review.py` ≤+14、`review_channel.py` ≤+18、`review_lenses.py` ≤400、`review_model.py` 净 ≤0；
   `channel_adapter.py`/`code_bundle.py` 仍不许改。
"""

prompt = Path("dispatch/DRW-0024/T02/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定九" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
