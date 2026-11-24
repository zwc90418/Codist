"""把 T03 的裁定二摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定二（先读 dispatch/DRW-0024/T03/ruling-2.md）

1. **实测 9 份不是 8 份**：清单写 `"arch_without_lenses": 9`，**按实测写**，回执说明"AC 写 8、实测 9"的差异；
   测试断言 `>= 8` 且这 9 份逐条按原字节回放、结论不变。
2. **写集增加 `src/codist/review_record_gate.py`**（229/400，余量 171）：允许在**同一次读取**里把 `(path, sha256)`
   与解析对象一起下传，不重读、不靠内容相同去猜字节相同；与 `arch_rubric.history()` 共用同一入口，别复制清单逻辑。
3. **授权写 `dispatch/DRW-0024/T03/**`**（回执、自评审 JSON、中间证据）；`dispatch/` 其它部分仍禁写。
4. 其余不变：C-01 先红再绿、六步全跑、`review_rubric.py` 净额搬迁、`review_checks.py` +6、自评审 0 P1、`arch check` exit 0。
"""

prompt = Path("dispatch/DRW-0024/T03/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定二" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
