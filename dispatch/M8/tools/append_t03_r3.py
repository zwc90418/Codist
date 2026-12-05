"""把 T03 的裁定三摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定三（先读 dispatch/DRW-0024/T03/ruling-3.md）——旧 ARCH 夹具按**范围**授权迁移

1. **范围授权**：凡是为 `type=arch` 评审记录构造夹具的测试工厂，都可迁移——只允许**在夹具建立处补数据**
   （新题面块 `rubric.lenses.arch` 或等价结构）与**为新行为新增断言**。
2. **不许**删用例、改 `skip`、放宽门禁判据、改被测语义、改 `tests/fixtures/arch-history-45.json` 的字节。
   13 项回归必须在**真实文件**上转绿，不许用内存补丁交差。
3. 回执必须给：逐条 `文件:行` + 旧夹具缺什么 + 补了什么 + 为什么不是放宽；13 项失败迁移前后同名命令对照；
   `review_rubric.py` 净减与搬迁清单（旧行段 → `arch_rubric.py`）；自评审最新结论。
4. 写集 = T03 的 created/modified + 上述夹具工厂 + `dispatch/DRW-0024/T03/**`；
   仍禁写 `prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`arch/ratchet.json`。
5. `arch check` 必须 exit 0 且不新增 `E_ARCH_RATCHET*`。
"""

prompt = Path("dispatch/DRW-0024/T03/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定三" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
