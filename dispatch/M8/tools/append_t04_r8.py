"""把 T04 的裁定八摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定八（先读 dispatch/DRW-0024/T04/ruling-8.md）

1. **绑定不设第二权威**：`rubric.lenses{dispatch_id,round}` 就是绑定来源，**不要**再加 `input.run`。
   裁定六里那个名字只是我起的名，不是新字段要求。判据：删掉任一处，校验仍成立或显式失败。
2. **授权改 `src/codist/review_channel.py:1235`**（余量 +44）与发布中断回归：**正式 JSON 在同一发布锁内最后落位**，
   不变量 = "正式 JSON 可见 ⟺ 整批已提交"，保留 no-clobber 与整批回滚。
3. **三态都要用例**：① 停在提交点前 = 未发布（不许因此放行）；② 停在提交点后 = 已发布（候选缺失不退）；
   ③ 已发布后候选被删 = 按最高轮判 **拒**，不许降级到上一轮。
4. 不许靠调字典顺序绕过锁，必须走同一条加锁发布路径。
5. 修完自评审 **0 P1**（P2 逐条列）；七步 + AC-23 正负例 + 双跑一致 + `review_schema` 净 0 + `arch check` 0。
"""

prompt = Path("dispatch/DRW-0024/T04/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定八" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
