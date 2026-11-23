"""把 T02 的裁定十摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定十（先读 dispatch/DRW-0024/T02/ruling-10.md；裁定五/六/九里"从通道输出解析正文"的部分作废）

1. **作答是一份文件**：`review run` 在题面里给写死路径 `<log_dir>/lens-answer.json`，要求通道把三栏作答
   **写成 JSON 文件**；`execute` 恰好一次；返回后**只读那个文件**。不读 stdout、不读 last-message、
   不解析 stream-json（`thread.started`、`receipt_unverifiable` 因此都不相干）。
2. 文件缺失/不是对象/三栏不全 → **空作答** → 缺栏拒收（AC-18/c2），message 要能看出"通道没提供结构化作答"。
   **不许**静默通过，**不许**退回解析 stdout。
3. `channel_adapter.py` 仍不许改（余量 0）；`log_dir`/`prompt`/`read_only` 都是 `ExecRequest` 既有字段。
4. 假通道：`tests/review_fakes.py` 的假 Adapter 在 `execute` 里按 `request.log_dir` 写 `lens-answer.json`
   （完整/缺栏/坏 JSON 三套），返回 `ExecResult(ok=True, terminal="succeeded", exit_code=0)` 并计数。
5. c1 计数照旧：预筛绿 1 次、红 0 次；C-01 改完必须变成"计数 1、文件被读到、三栏齐、`check` 接收"。
6. 额度不变：`review.py` ≤+14、`review_channel.py` ≤+18、`review_lenses.py` ≤400、`review_model.py` 净 ≤0。
"""

prompt = Path("dispatch/DRW-0024/T02/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定十" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
