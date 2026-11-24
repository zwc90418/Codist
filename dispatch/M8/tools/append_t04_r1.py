"""把 T04 的裁定一摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定一（先读 dispatch/DRW-0024/T04/ruling-1.md）——RV-0007 正例由你重建

1. **授权**写 `reviews/RV-0007.json` 与 `dispatch/DRW-9997/T01/**`（束 + 样例 + diff）；其余 `reviews/**` 仍禁写。
   我原来那份 `changed=[]`，正例是空的，我认这个错。
2. **正例四条同时满足**：① `changed` 非空、`declared` 空 → `undeclared` 非空；② `rubric.lenses.answer.findings` 里
   至少一条 `lens="break"` 且 `path` 指向该 undeclared；③ 报告与束按字节绑定；④ `check reviews/RV-0007 --blast`
   **不给 `--type`** 退出 0。
3. **负例**：同一个束去掉那条 break finding（或挪到 biz 栏）→ `check --blast` 必须 `E_REVIEW_BLAST_UNREPORTED` 退 2。
   不许用"删掉 undeclared"制造负例。
4. 我验收会独立复算 undeclared、核对 break 覆盖、跑正负两例、且不给 `--type`。
5. 其余不变：AC-20/21/24/25、CLI 位置参数 + `--blast` + 类型推断、额度（review.py ≤2102、review_schema.py ≤1016）、
   自评审 0 P1、`arch check` exit 0。
"""

prompt = Path("dispatch/DRW-0024/T04/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定一" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
