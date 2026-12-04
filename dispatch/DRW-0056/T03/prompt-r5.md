# DRW-0056/T03 · r5：对象时点不可判定时必须继续 fail-closed

R3 复审（`dispatch/DRW-0056/T03/carbon-r3.md`）判 **fail，P0=0 / P1=1 / P2=0**。R2 的三条 P1 **已全部关闭**（它逐条重放确认）。
本轮只有一条新放行路径，且**就落在你新建的统一解析器里**：

## P1：`review_inputs.py:118` —— 时点不可判定时把绑定来源切回调用方

```python
applies = ledger_required and review_schema.is_offset_time(object_at)
```

已有 10:00 的生效事件、缺 `doc_review_host@1` 绑定时：`now=12:00+08:00` → `E_REVIEW_RECORD_STALE /input/doc_receipt/exec`；
**仅把 `now` 换成 `None`（即默认值）、`"bad"`、无时区的 `"12:00"`，三次全部 `pass`、findings 为空。**
因为 `applies=False` 后绑定来源退回调用方，而 `required=True` 照样成立 → 调用方自洽的摘要就能过门。

**这是 fail-open，不是精确度问题。** 要改成：

1. **`ledger_required` 为真时（即该对象落在生效点之后），`applies` 必须为真，与 `object_at` 是否可解析无关。**
   时点不可判定 ⇒ 无法建立账本绑定 ⇒ `trusted_exec=None`、`author=None`、`need_exec=True`，
   让注册门在 `/input/doc_receipt/exec`（或 `/input/doc_receipt`）**stale**；**不得**回退到调用方绑定。
2. 时点可解析时行为不变（正常取账本绑定；生效前仍可用调用方摘要复核历史收据）。
3. 把这条不变量补进 docstring，成为第三句：
   **「时点不可判定时按‘已生效但无法证明’处理：一律 stale，绝不采信调用方绑定。」**

## 反例（四种不可判定时点各一条，必须全部 stale）

| # | `object_at` | 期望 |
|---|---|---|
| F1 | `None`（省略参数） | stale（`/input/doc_receipt/exec`） |
| F2 | `"bad"` | stale |
| F3 | 无时区 `"2026-11-14T12:00:00"` | stale |
| F4 | 未来时间 `"2030-01-01T00:00:00+08:00"` | 按生效后处理（取账本绑定；无绑定则 stale） |

**回归不许破**：R2/R3 的两条正例——① 12:00 对象 + 13:00 生效事件的历史收据仍 `pass`；② 13:00 生效、14:00 对象、
账本绑定齐备 + 完整原生收据仍 `pass`；③ 显式/自动前版路径同码同 loader 次数（E1）仍成立。

**变异**：`run/t03-r5/mutations.py` 至少 4 条（F1/F2/F3 各一条“把 apples 判定放宽回调用方”的变异 + F4 一条
“生效后不取账本绑定”的变异），每条都要 `expected_red=True`，且是改**生产代码**（不是改测试）。

## 预算与禁令

`review_checks.py` 1804/1817、`review.py` 2089/2105、`review_inputs.py` 371/400、`doc_review.py` 386/400，
净增都在余量内；不许压行、不许删注释。不碰禁写集（`ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、
`prd/**`、`reviews/**`、`OWNERS.json`、`.codist/agents.json`）；不 commit/stash/checkout；真实账本零写入。

## 验收（证据落 `run/t03-r5/`）

C-1 `-m unittest tests.test_doc_review_run`（≥78 + 4 条新例）· C-2 `test_m6_review + test_m8_review_formal_guard`（≥69）·
C-3 五套回归（≥93）· C-4 变异 4/4 `expected_red=True` · C-5 `arch check` 0 · C-6 `drawing check --stage full` pass ·
C-7 `git diff --check` 0 · C-8 行数表 · C-9 禁写集 `git status` 为空。

报告 `dispatch/DRW-0056/T03/report-r5.md`（首行 `STATUS: done`）：判定式改成什么（`file:line` 前后对比）、
四条反例、变异证据、回归正例、行数表、C-1…C-9、未做项。
