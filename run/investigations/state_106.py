"""Append §10.6 to SUPERVISOR-STATE.md (UTF-8 safe)."""

import io
from pathlib import Path

SECTION = """
## 10.6 2026-11-27 14:50 R31 收尾 + 开 DRW-0031：P2 债口径是「实现比契约严」，用独立 repair 图修

**R31 结果**（`D-22f27879b88d49609fe67bb24ac74cb7`，mode=baseline）：上一轮 3 条 P2（F-03/F-04/F-05）全部修掉，
全量 403 例绿。新一轮只留 **3 条 P2 + 1 条 P3**：

| 编号 | 级别 | 位置 | 问题 |
|---|---|---|---|
| F-01 | P2 | `ledger_view.py:64` | 迟到评审换成「未带 rev 的显式 task 对象」即可绕过同版派发校验，把新版任务从 completed 推回 reviewing |
| F-02 | P2 | `supervisor_preview.py:262` | 注册表读取设了类型/大小限制，紧接着的图纸正文却直接 `read_bytes`：可阻塞督导、无内存上限 |
| F-03 | P2 | `tests/test_supervisor_preview.py:2037` | 全局替换 `os.fstat`，注册表读取会先撞上同一个故障点，断言不再证明「锁准备」分类了异常 |
| F-04 | P3 | `tests/test_supervisor_preview.py:3788` | 注释称硬超时，实际在测试进程内同步调用 CLI，阻塞会挂住测试而不是失败 |

**但根因不在这一轮**：`DRW-0028/T01` 已连续 11 轮「只留 P2/P3 → 判 fail → pause(repair) → 重派 → 再冒 2–4 条新 P2」。
契约（`REQ-143` / `REQ-15` / `REQ-131`，与注册门 `review_checks.py:1425-1427` 一致）写的是
**P0/P1 归零即可、P2 完整列出并由督导落账、收口时才清零**；实现却有三处更严：

1. `review_schema.conclusion_from_findings`：开放 P2 也算 `fail`（D-CH36 引入，非 AC 单测锁住）；
2. `supervisor_wake._advance:288-289`：`severity in ("P0","P1","P2")` 全拦，且不过滤 `status`/豁免；
3. 验收链从不把 P2 写进 `reviews/P2-DEBT.json`（`worker_receipt` 已列 handoff，没人落账）。

按现在的判据，T01 永远收不了口。**处置：开独立 repair 图 DRW-0031**（REQ-173 压栈，closed 后自动弹回主图）——
不改任何门的宽度，只把三处断言拉回契约；`worker_prompt.py` 的 `--at` 提示仍在 `DRW-0028` 写集里，回那张图补。

**DRW-0031 rev1**（`kind=repair`，单任务 T01，写集 4 个文件，与 DRW-0028 在途 16 文件交集为空）：

| 项 | 值 |
|---|---|
| drawing_hash | `0ec3dd1e1d19679ac34032422d91a91fec67ca399f0cc9e5cfb5186f79ff31d3` |
| 钉 | `PRD-0001` rev43 / `ARCH-0001` rev47 |
| 认领 | `REQ-174` / `AC-200`（c1–c4 四条验收命令原样进 steps 3–6） |
| 写集 | `review_schema.py`、`supervisor_wake.py`、`tests/test_p2_debt_gate.py`（新）、`tests/test_review_schema.py` |
| 属主 | `handover` 从 `DRW-0016`（review_schema）与 `DRW-0025`（supervisor_wake）接 T01 写权 |

账本：`drawing.validated` seq 715、`drawing.activated` 716（`supervisor queue add DRW-0031 --repair`）、
`task.activated` 717（14:52:30）。`codist.next` = 派工 `DRW-0031/T01`；R31 唤醒包已归档到
`dispatch/M9/supervisor-runtime-archive/20261127T145151-r31-review/` 并删除，督导已重启等 R32。

**收口路径（写下来给下一轮用）**：

1. DRW-0031/T01 验收 → `drawing close DRW-0031`（`drawing.closed` 后 `drawing_facts.active` 的反向扫描自动回到
   `DRW-0028` rev7，不需要手工补 `drawing.activated`）；
2. 回 `DRW-0028`：补 `worker_prompt.py:386` 的 `--at <带时区 ISO-8601>` 提示，派最后一轮；
   该轮评审必须带 `--at`（否则验收会撞 `E_FIELD_OUT_OF_RANGE: /at`），P2 自动落 `reviews/P2-DEBT.json` 并直通 `task.accepted`；
3. 之后 T02–T04、再 `DRW-0029`/`DRW-0030`（队列里 pending 已就位）。
"""

path = Path("dispatch/M9/SUPERVISOR-STATE.md")
text = path.read_text(encoding="utf-8")
path.write_text(text.rstrip("\n") + "\n" + SECTION, encoding="utf-8")
print("appended", len(SECTION.encode("utf-8")), "bytes; total", path.stat().st_size)
