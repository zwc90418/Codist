"""把 T04 的裁定六摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定六（先读 dispatch/DRW-0024/T04/ruling-6.md）

1. **轮次证据不许回退**：认定"第 N 轮已发布"的唯一证据是 `reviews/` 里的正式报告 + 其 `input.run{dispatch_id,round}`
   与本次派发一致 + 字节摘要匹配；报告绑定的**当轮束快照**必须存在且匹配，缺了即 `E_REVIEW_RECORD_STALE`。
   验收/放行**按当前最高轮**判：最高轮证据缺失 → **拒**，**不许**回退到较早轮仍通过。用例要造"第 N 轮候选被删、
   第 N-1 轮完好"的夹具，断言**拒**。
2. **授权改 `src/codist/review_checks.py:1458`** 及对应回归（余量 +14）：公开注册判据不得因报告在冻结清单里短路；
   判据 = 删掉清单文件后注册判据结论不变。余量不够就把纯判定搬进 `review_report.py`（263/400），`review_checks` 只留调用。
3. `true` 与 `1` 必须严格区分（`type(x) is int`，别用 `isinstance`）。
4. 签收：自评审 **0 P1**（P2 逐条列）+ 七步 + AC-23 正负例 + 160 项回归 + `review_schema` 净 0 + `arch check` exit 0。
"""

prompt = Path("dispatch/DRW-0024/T04/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定六" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
