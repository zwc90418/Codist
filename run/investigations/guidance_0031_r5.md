# DRW-0031 T01（第 5 轮）：F-02 的根因已由 DRW-0032 修掉，本轮只做复核与放行

## 0. 起点（先读完再动手）

- 上一轮 `propose_pending` 的唯一阻断是 P1 `F-02`（代码 `ARCH_LAYER_VIOLATION`，规则 R18，位置 `supervisor_wake.py:323`）：
  根因是债表的几个写入口（`add_rows`、`set_status`、`close_p2`、`_write_p2`）与提交门各自「读—改—整文件替换」，
  没有共享写锁，交错时旧快照会覆盖刚落账的 P2。
- 该根因**已由独立 repair 图 DRW-0032 修掉并收口**（`task.accepted` seq 796、`drawing.closed` seq 797）：
  `P2-DEBT.json` 现在有共享文件锁、合并写与终点态优先（`open < argued < closed < waived`），写入走原子替换。
- 所以本轮**不许再为 `F-02` 提 repair**，也不要动 `review_debt.py`、`submit.py`、`review.py`——它们不在本任务写集里。
- 上一轮已达成：`F-07` 修掉并由 baseline 评审确认；`supervisor_wake.py` 396 行、`test_p2_debt_gate.py` 399 行。

## 1. 本轮要做的事

1. 重跑七条门并如实记录退出码：`C-01` 保留历史红证（退出 `1`），`C-02`–`C-07` 应全为 `0`。
2. 红步骤证据行保持现在的形状（`| C-01 | run/01-C-01.out | 1（预期） | <64 位 sha256> |`）：
   证据格写 `run/01-C-01.out`，不写裸文件名，也不要在同一行再加第二个整数格；
   `dispatch/DRW-0031/T01/run/01-C-01.out`（sha `ec411c0c…`、7783 字节）的字节与修改时间都不许动。
3. 跑一轮 baseline 评审（`--at` 必须带时区），评审记录落盘在本轮派发名下；结论不是 `fail` 就直接发
   `READY_TO_ACCEPT` 收尾。**不要为清 P2 开第二轮**——开放 P2 由督导验收时落账。
4. 若评审再引用 `F-02`，用已修事实回答：债表写入口现在共享文件锁并合并写，且 `review_debt.py` 与
   `submit.py` 都不在本任务写集。

## 2. 本轮不许做

- 不许改 `review_debt.py`、`submit.py`、`review.py`、图纸、账本、注册表。
- 不许为腾行数删改判据，也不许做纯格式化压缩。
- 不许改写既有评审记录；不许伪造门禁事实或评审结论。

## 3. 行数

- `supervisor_wake.py` ≤ 400 行；`review_schema.py` ≤ 976 行；`test_p2_debt_gate.py` ≤ 400 行。

## 4. 必报

- 七条门各自的退出码与证据文件名；三个文件的实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- 收尾状态（`READY_TO_ACCEPT` 或仍有阻断）与阻断的具体断言。

## 只读引用

- drawings/DRW-0031.md
- src/codist/supervisor_wake.py
- src/codist/review_schema.py
- src/codist/review_debt.py
