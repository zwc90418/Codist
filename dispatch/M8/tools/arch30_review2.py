"""生成 ARCH30 第二轮评审提示词：在 r1 基础上逐条列出五项 P1 的处置。"""

import json
from pathlib import Path

OUT = Path("dispatch/M8/ARCH30")
PRIOR = OUT / "review-r1.json"

DISPOSITION = """
## 上一轮（r1）的五项 P1 与本次处置（**逐条核**，别只看我说改了）

1. `R1_NO_DUE`：5 个保留的例外行现在都带 `due: "M8@2026-12-31"`（双锚格式，`debt_due` 认得），
   与 `owner=supervisor` 一起构成 R1 要求的"owner + 到期日"。请核 `arch/ratchet.json` 每一行。
2. `R1_SILENT_401`：**已删掉四个 ≤400 行文件的预占条目**（`channel_adapter` 400、`drawing_relations` 397、
   `impact_points` 400、`worker` 400）。400 行硬限恢复，第 401 行照旧 `E_ARCH_RATCHET_NEW`。
   现在基线里只有 5 个本就 >400 行的文件带例外。
3. `CAP_BASIS`：文档新增"批准依据"表，逐文件列实测行数、现状基线、批准上限与预计净增依据
   （并按你的要求把实测值改成 2038/616/1371 这类现状数）。
4. `PIN_SCOPE_CHANGED`：删掉"必然 stale"的断言，改成按实际判定：`DRW-0023` 已 `drawing.closed`，
   按收口豁免不重钉；`DRW-0024` 未收口，会被判 `E_ARCH_STALE`，随它的 rev2（`--reason align` 新增重钉任务）
   对齐到 rev30，债务见 `M8B-DRW0024-REV2`。
5. `M8_CLOSE_SKIPS_DEBT`：文档写死收口条件——**M8 收口前必须清掉这 5 条临时 exception**
   （实测已 ≤400 的移出基线、仍超限的按实测收紧并逐项核准），再冻结、授权、注册 rev31。
   这正是让 `due` 真的挡住收口的手段，而不是等 M9 自动撤销。
6. `REGISTER_UNMAPPED`：`review_lenses` 已落盘且由 T02 交付，本版一并转正（共 10 个模块 existing）。

## 请复核的三件事

1. `arch check` 现在退出 0（可只读运行）；`arch/ratchet.json` 与 rev30 快照逐字节相同；标记指向 rev30 快照。
2. 5 条例外与 `grant.recorded#391` 的额度变化一一对应（不再有 401 预占那种静默放行）。
3. 如果仍判 fail，请**只报你确认会误导后续施工或收口的项**，并给出可执行修法；P2/P3 照旧列全。
"""


def main() -> int:
    prior = json.loads(PRIOR.read_text(encoding="utf-8"))
    base = (OUT / "review-prompt-r1.md").read_text(encoding="utf-8")
    header = f"\n\n## r1 结论：`{prior.get('conclusion')}`，共 {len(prior.get('findings') or [])} 条\n"
    (OUT / "review-prompt-r2.md").write_text(base + header + DISPOSITION,
                                            encoding="utf-8", newline="\n")
    print("written", (OUT / "review-prompt-r2.md").as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
