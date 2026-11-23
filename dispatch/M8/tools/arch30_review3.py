"""生成 ARCH30 第三轮评审提示词：r1 原始题面 + r2 五项处置。"""

import json
from pathlib import Path

OUT = Path("dispatch/M8/ARCH30")

DISPOSITION = """

## 上一轮（r2）的 2 项 P1 + 3 项 P2 与本次处置

1. `PIN_EFFECTIVE_SEQ`：我**撤回**了"两图必然 stale"的说法。文档现在的口径是：
   `drawing_arch_pin._registered_before_latest_arch` 对**注册早于 rev30** 的图豁免，
   所以 `DRW-0023`（已 `drawing.closed`）与 `DRW-0024` rev1（#381）**都不会因本版报 `E_ARCH_STALE`**；
   它们**下一次升版**时才必须对齐 rev30。请你按判定链核这条是不是事实。
2. `ALIGN_MIXES_REPAIR`：采纳。文档把 DRW-0024 拆成**两次升版**：
   **rev2 = align**（只新增重钉任务、只换 pin，普通任务一字不动）；**rev3 = repair**（consumes 等债务）。
   不再把 repairs 塞进 align 版。
3. `GRANT_REF_MISMATCH`：采纳。`approval.capability_ref` 与 `confirmation.capability_ref` 现在统一是
   `#ratchet-rebaseline-rev30b`，与 `grant.recorded#392` 的 `authorization` 逐字相同。
4. `CAP_BASIS_GAP`：采纳。上限按工作树实测收紧为：`drawing.py` 1473→**1560**、`review.py` 2052→**2160**、
   `review_model.py` 617→**660**、`review_schema.py` 976→**1030**、`review_channel.py` 1373→**1430**；
   文档的"批准依据"表逐文件写实测 / 基线 / 上限 / 净增 / 可量化依据（不再有 348 行这种拍脑袋余量）。
5. `REV_NOTE_ORDER`：采纳。`rev30 变更说明` 现在在**文件开头第 3 行**、`rev29` 之前；
   全文换行统一为 CRLF（`arch check` 按字节比对注册快照）。

## 请复核

1. `arch check` 退出 0；`arch/ratchet.json` 与 rev30 快照逐字节相同；标记指向 rev30 快照；
   5 条例外与 `grant.recorded#392` 的额度差额一一对应。
2. 文档对图纸的结论（豁免 + 两次升版拆分）是否与 `drawing_arch_pin` / `alignment` 的实际判定一致。
3. 若仍判 fail，只报**会误导后续施工或收口**的项，并给可执行修法；P2/P3 照旧列全。
"""


def main() -> int:
    base = (OUT / "review-prompt-r1.md").read_text(encoding="utf-8")
    (OUT / "review-prompt-r3.md").write_text(base + DISPOSITION, encoding="utf-8", newline="\n")
    print("written", (OUT / "review-prompt-r3.md").as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
