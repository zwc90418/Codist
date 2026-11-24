"""把 T04 的裁定二摘要接到 prompt 末尾（幂等）。"""

from pathlib import Path

ADD = """
## 督导裁定二（先读 dispatch/DRW-0024/T04/ruling-2.md）——搬迁方向反了，`review_schema` 一行不改

1. **正确分工**：`review_schema.py`（**domain**）**净 0 一行不改**，继续做纯 `@2` 结构校验；
   `review_report.py`（**service**，≤400）import 它复用纯校验，自己负责报告绑定（束/作答/前报的 path+sha256）、
   派生视图、`--blast`（`changed − declared` + break 栏覆盖）；code finding 的**闭集码表放 `codes.py`**（+185），
   闭集**判定**放 `review_report`；`review.py`（cli）调 `review_report`。
   **domain 不得 import service**——我上一条写反了，作废。
2. **回归命令更正**（我笔误）：不要跑 `tests.test_review_schema`/`tests.test_review_checks`（不存在）。用
   `tests.test_review_report.ReviewReport` + `tests.test_m6_review.ReviewReport/ReviewInput/ReviewGates` +
   `tests.test_review_model tests.test_review_channel tests.test_review_record`。
3. C-01 的红（`E_FIELD_MISSING: --type`）正是要修的入口约束，修完必须绿。
4. 裁定十九仍有效（`reviews/RV-0007.json` + `dispatch/DRW-9997/**` 可写），正例四条硬判据不变。
5. 额度：`review.py` ≤2102、`codes.py` +185、`review_report.py` ≤400、`review_schema.py` **净 0**；
   自评审 0 P1；`arch check` exit 0。
"""

prompt = Path("dispatch/DRW-0024/T04/prompt.md")
text = prompt.read_text(encoding="utf-8")
if "督导裁定二" not in text:
    prompt.write_text(text.rstrip("\n") + "\n" + ADD, encoding="utf-8", newline="\n")
print("prompt bytes", prompt.stat().st_size)
