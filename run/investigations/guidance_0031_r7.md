# DRW-0031 T01（第 7 轮）：F-01 已修好，跑一轮 baseline 评审就能放行

## 0. 起点（先读完再动手）

- 上一轮七门与架构门**全绿**：`C-01` 历史红证保留（退出 `1`），`C-02`–`C-07` 全为 `0`；
  `C-07` 共 379 例、378 通过 + 1 条既有 Windows skip，上轮拦路的整图预览单读用例**已确认通过**。
- 上一轮 baseline 评审开出唯一 P1 `F-01`（`supervisor_wake.py:341`）：争议事件的 `review_id` 在账本形状里是可选字段，
  只读 `payload.review_id` 会漏掉「对象级指向当前报告」的争议事件，把未裁决的 P2 当普通债放行。
  **该修复已在写集内落地**（缺省时回退到 `object.id` 且仅当对象类型是 `review`，显式非空 `review_id` 仍优先），
  文件维持 396 行；相应用例补在 `test_p2_debt_gate.py`，该文件已满 400 行。
- 上一轮为什么停手：修完后要走第 2 轮 delta 复审，但复审工具连续 5 次拒收（它要求旧 finding 的七个字段
  逐字保留，而提示词没写清这一点）。**这是评审工具缺陷，在本任务写集之外，已另行登记修复**。
- 所以本轮**代码不用再动**（除评审真的指出你写集内的缺陷），只需重跑门并跑一轮评审。

## 1. 本轮要做的事

1. 重跑七条门并如实记录退出码：`C-01` 保留历史红证（退出 `1`），`C-02`–`C-07` 应全为 `0`。
2. 红步骤证据行保持现在的形状（`| C-01 | run/01-C-01.out | 1（预期） | <64 位 sha256> |`）：
   证据格写 `run/01-C-01.out`，不写裸文件名，也不要在同一行再加第二个整数格；
   `dispatch/DRW-0031/T01/run/01-C-01.out`（sha `ec411c0c…`）的字节与修改时间都不许动。
3. 跑**一轮 baseline 评审**（`--at` 必须带时区），评审记录落盘在本轮派发名下。新派发天然走 baseline，
   不受上轮 delta 复审缺陷影响。结论不是 `fail` 就直接发 `READY_TO_ACCEPT` 收尾。
4. **若评审又开出新发现**：只允许修本任务写集内的；修完**不要**再走 delta 复审（那会被工具的七字段校验拒收），
   直接写报告并 `propose(continue)` 停手汇报，报告里附上你的改动与打算提交的复审答案 JSON 要点。
5. 若评审重新引用已修事实（争议同锁、债表内多写者同锁、只读投影单读、`review_id` 缺省回退），
   用当前代码回答，不要重复提 repair。

## 2. 本轮不许做

- 不许改 `review_debt.py`、`review.py`、`review_lenses.py`、`channel_adapter.py`、`submit.py`、
  `supervisor_preview.py`、`ledger_view.py`、`worker_prompt.py`、图纸、账本、注册表、评审记录。
- 不许改任何既有用例断言；`test_p2_debt_gate.py` 已满 400 行，不许再往里加行（需要新用例就报给督导）。
- 不许为腾行数删改判据，也不许做纯格式化压缩。

## 3. 行数

- `supervisor_wake.py` ≤ 400（现 396）；`review_schema.py` ≤ 976（现 974）；`test_p2_debt_gate.py` ≤ 400（现 400，已满）。

## 4. 必报

- 七条门各自的退出码与证据文件名；三个文件的实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- `C-07` 用例总数与通过数（点名说明上轮那例单读回归已通过）。
- 收尾状态（`READY_TO_ACCEPT` 或仍有阻断）与阻断的具体断言。

## 只读引用

- drawings/DRW-0031.md
- src/codist/supervisor_wake.py
- src/codist/review_schema.py
- src/codist/review_lenses.py
- tests/test_p2_debt_gate.py
