"""把 T04 的裁定三摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定三（先读 dispatch/DRW-0024/T04/ruling-3.md）

1. **授权改 `src/codist/submit.py`**（基线 690 / 批准 800）与 `tests/test_submit*.py`：
   `accept_code` 必须与 `review check` 走**同一条链**（同一闭集码表、同一套作答/前报重验）；
   判据 = 同一束同一报告在两处入口给出同一结论，不许一处校验一处放行。回执给两处结论对照。
2. **旧 `RV-0007` 字节另存**（不许改历史）：清单里那条的 sha256 **不改不删**，把旧字节另存为
   `tests/fixtures/arch-history/RV-0007.json`，清单条目改指向该路径（字节不变）；`reviews/RV-0007.json`
   保留为新的非空正例，不回滚。回执写明"旧路径 → 新路径、sha256 未变"。
3. **`tests/test_review_lenses.py:108`** 允许修正：闭集外测试码要能证明"被拒"，不许用会被拒的输入断言通过；
   只改测试输入或新增断言，不放宽闭集判据。
4. **你自评审的 7 项 P1 按你的判据全修**，修完自评审必须 **0 P1**（P2 可留但逐条列）。
5. 额度：review.py ≤2102、review_report.py ≤400、codes.py +185、review_schema.py 净 0、submit.py ≤800；
   `arch check` exit 0 且无新增 `E_ARCH_RATCHET*`。
"""

prompt = Path("dispatch/DRW-0024/T04/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定三" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
