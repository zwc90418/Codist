# DRW-0031 T01（第 6 轮）：C-07 的拦路问题已由 DRW-0035 修掉，本轮只做复核与放行

## 0. 起点（先读完再动手）

- 上一轮（第 5 轮）的 `C-01`–`C-06` 与 `arch check` 全绿、写集零改动，唯一阻断是
  `C-07` 里那例既有整图预览单读用例（见只读引用）失败：`4 != 1`。
- 该失败**已由独立 repair 图 DRW-0035 修掉并收口**（`task.accepted` seq 814、`drawing.closed` seq 815）：
  债表只读投影收窄成「没有恢复记录时只取一次快照」，既有单读断言恢复通过，债务模块维持 1988 行，
  定稿评审 `pass-with-notes`、P0/P1 与开放 P2 均清零。
- 所以本轮**代码不用再动**，也不许去改那例既有断言或 `review_debt.py`（都不在本任务写集里）。

## 1. 本轮要做的事

1. 重跑七条门并如实记录退出码：`C-01` 保留历史红证（退出 `1`），`C-02`–`C-07` 应全为 `0`
   （`C-07` 是 12 模块专项回归，上轮就是它拦住的，这轮必须确认全绿）。
2. 红步骤证据行保持现在的形状（`| C-01 | run/01-C-01.out | 1（预期） | <64 位 sha256> |`）：
   证据格写 `run/01-C-01.out`，不写裸文件名，也不要在同一行再加第二个整数格；
   `dispatch/DRW-0031/T01/run/01-C-01.out`（sha `ec411c0c…`、7783 字节）的字节与修改时间都不许动。
3. 跑一轮 baseline 评审（`--at` 必须带时区），评审记录落盘在本轮派发名下；结论不是 `fail` 就直接发
   `READY_TO_ACCEPT` 收尾。不要为清 P2 开第二轮——开放 P2 由督导验收时落账。
4. 若评审再引用历史发现，用已修事实回答：债表多写者已同锁合并写（DRW-0032），争议与状态已同锁原子（DRW-0033），
   只读投影已恢复单读（DRW-0035）；这三个模块都不在本任务写集。

## 2. 本轮不许做

- 不许改 `review_debt.py`、`review.py`、`submit.py`、`supervisor_preview.py`、`ledger_view.py`、
  `worker_prompt.py`、图纸、账本、注册表。
- 不许改任何既有用例断言（尤其那例整图预览单读回归）。
- 不许为腾行数删改判据，也不许做纯格式化压缩。

## 3. 行数

- `supervisor_wake.py` ≤ 400 行；`review_schema.py` ≤ 976 行；`test_p2_debt_gate.py` ≤ 400 行。

## 4. 必报

- 七条门各自的退出码与证据文件名；三个文件的实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- `C-07` 的用例总数与通过数（上轮失败那例必须点名说明已通过）。
- 收尾状态（`READY_TO_ACCEPT` 或仍有阻断）与阻断的具体断言。

## 只读引用

- drawings/DRW-0031.md
- src/codist/supervisor_wake.py
- src/codist/review_schema.py
- src/codist/review_debt.py
- tests/test_supervisor_preview.py
