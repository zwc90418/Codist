"""把 T03 的裁定一摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定一（先读 dispatch/DRW-0024/T03/ruling-1.md）——45 份回放的口径

1. **清单口径**：`tests/fixtures/arch-history-45.json` 收录 `at ≤ DRW-0024 rev1 注册(seq 381, 2026-11-23T22:46:48+08:00)`
   的全部 `codist/review@2` 报告 → 实测 **47** 份（`count: 47`，`ac_reference: 45`，`source` 写 seq/at）。
   **不要为凑 45 挑条目**；回执写明 47 = 45 + 2（哪两份、何时加）。
2. **不追溯**：`pre_gate` 列 `reviews/RV-0007.json` 与 `reviews/ARCH-0001.rev30.review.json`（门禁前已注册）——
   只回放字节，不要求 `rubric.lenses.arch`；新 arch 报告才要求三栏。不许用报告自填 `at` 或"缺栏"认定历史。
3. **权威**：账本没有 review 注册事件，权威就是这份清单（我签发、`capability_ref` 可核），检查器每次重算 sha256 比对。
4. **一个入口**：`arch_rubric.history()`，检查器与 `review_record_gate.py` 共用。
5. 回放逐条：字节 sha256 一致 + 旧 conclusion/findings 原样回放；8 份无 lenses.arch 的历史 arch 报告照旧通过。
6. 额度：`review_rubric.py` 余量 0 → 净额搬迁；`review_checks.py` +6 够接线；C-01 先红再绿；自评审到 0 P1；`arch check` exit 0。
"""

prompt = Path("dispatch/DRW-0024/T03/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定一" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
