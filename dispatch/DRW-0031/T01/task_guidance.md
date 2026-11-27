# DRW-0031 T01（第 8 轮）：两轮评审的 P1 都已在写集内修好，跑一轮 baseline 评审放行

## 0. 起点（先读完再动手）

- 连续两轮 baseline 评审各开出 1 条 P1，**都已在写集内修好、七门与架构门全绿**：
  1. 第 6 轮 `F-01`：争议事件的 `review_id` 在账本形状里可选，只读 `payload.review_id` 会漏掉
     「对象级指向当前报告」的争议事件 → 已补回退（仅当对象类型是 `review`），显式非空仍优先。
  2. 第 7 轮 `F-01`：`fid` 大小写别名（`review argue` 写入 `f-01`、报告里是 `F-01`）在派工侧精确匹配下会被静默跳过 →
     已改成「精确命中优先、回退大小写索引、歧义时强制暂停且绝不静默跳过」（`supervisor_wake.py` 398 行 ≤ 400）。
- 两轮的修复都已重跑 `C-02`–`C-07` 与 `arch check` 全绿，并重建了受审代码束。
- 本轮**代码不用再动**（除评审真的指出你写集内的缺陷）。评审若指出「新逻辑缺仓内回归用例」，
  按 P2 记债即可：`test_p2_debt_gate.py` 已满 400 行，**不许**为加用例改它，也不许新建未声明的用例文件。

## 1. 本轮要做的事

1. 重跑七条门并如实记录退出码：`C-01` 保留历史红证（退出 `1`），`C-02`–`C-07` 应全为 `0`。
2. 红步骤证据行保持现在的形状（`| C-01 | run/01-C-01.out | 1（预期） | <64 位 sha256> |`）：
   证据格写 `run/01-C-01.out`，不写裸文件名，也不要在同一行再加第二个整数格；
   `dispatch/DRW-0031/T01/run/01-C-01.out`（sha `ec411c0c…`）的字节与修改时间都不许动。
3. 跑**一轮 baseline 评审**（`--at` 必须带时区），评审记录落盘在本轮派发名下。结论不是 `fail` 就直接发
   `READY_TO_ACCEPT` 收尾。
4. **若评审又开出新发现**：只允许修本任务写集内的；修完**不要**走 delta 复审（工具七字段校验会拒收），
   直接写报告并 `propose(continue)` 停手汇报，报告里写明改了哪几行、打算怎么验证。

## 2. 本轮不许做

- 不许改 `review_debt.py`、`review.py`、`review_lenses.py`、`channel_adapter.py`、`submit.py`、
  `supervisor_preview.py`、`ledger_view.py`、`worker_prompt.py`、图纸、账本、注册表、评审记录。
- 不许改任何既有用例断言；不许新建未在本任务声明的用例文件；`test_p2_debt_gate.py` 已满 400 行不许再加行。
- 不许为腾行数删改判据，也不许做纯格式化压缩。

## 3. 行数

- `supervisor_wake.py` ≤ 400（现 398）；`review_schema.py` ≤ 976（现 974）；`test_p2_debt_gate.py` ≤ 400（现 400，已满）。

## 4. 必报

- 七条门各自的退出码与证据文件名；三个文件的实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- `C-07` 用例总数与通过数（点名说明单读回归与争议匹配相关用例的状态）。
- 收尾状态（`READY_TO_ACCEPT` 或仍有阻断）与阻断的具体断言。

## 只读引用

- drawings/DRW-0031.md
- src/codist/supervisor_wake.py
- src/codist/review_schema.py
- src/codist/review_debt.py
- tests/test_p2_debt_gate.py
