# R29：修复轮改走增量评审（delta），先把工作树恢复成绿

## 0. 起点与口径变更

- 上一轮（R28）在跑到约 14 分钟时因通道网络中断半途死掉，工作树留在半成品状态。
- **本轮起评审口径变了（操作员裁定 A）**：同一任务的后续修复轮不再做全量评审，改为按**上一轮报告**做增量评审。评审命令必须带 `--prior-review` 加文末只读引用里第一条路径（原样拼成 `--prior-review <该路径>`）；不带会被工具以「前报缺失」为由拒绝。
- 增量评审的硬要求（工具会逐条校验）：
  - 上一轮未结项必须逐条按**原 id** 复核，坐标（path/line/end_line）、code、message、lens 原样沿用，**不许改行号也不许换成新条目**；核对结论写进 `recheck`。
  - 只有本轮 diff 的**新增行**才能新增 P1/P2；旧行上的存量问题只能按 P3 记，或者作为旧条目复核。
  - 一条旧未结项都不许漏：漏一条整份作答被拒。

## 1. 先恢复成绿（三处，必须先做完）

1. `src/codist/ledger_view.py` 现在 **403 行**，超过 400 行上限；只许**等量压缩**（合并重复分支或抽出本文件内的短辅助），不许删除既有校验、不许放宽判据。
2. 新增用例 `tests.test_ledger_view.LedgerView.test_r28_f02_review_state_transition_shares_attribution_with_rounds` 报错：它追加 `dispatch.ended` 之前没先建同 id 的 `dispatch.started`；用该测试文件里已有的辅助方法补前置，断言意图与强度不变。
3. 三样证据跑齐并贴原文：`tests.test_ledger_view`、`tests.test_supervisor_preview`、`codist.arch check`（`findings` 必须为空）。

## 2. 再收尾两条 P2（上一轮没写完的部分）

1. **账本目录项的文件名语义**：匹配目录项时按文件系统的文件名语义判断（大小写不敏感平台按不敏感比较），取条目同样按该语义；既有“非普通文件/链接”检查一条不许削弱，错误路径仍指向真实文件名。
2. **状态推进与轮数统计共用同一份归属判定**：事件对象、载荷任务号、受审工件路径、关联派工四类来源合在一处判定；坐标冲突只保留诊断、不推进任何候选任务的状态；四类一致时状态照常推进。
3. 两条都要有能失败在旧代码上的用例；若已有用例，自证一次“改回旧判据会红”（改完复原）。

## 3. 收尾

- 重跑五个注册门与既有回归；`C-01` 那条红证据仍用实现之前的历史记录原样保留、按字节复制成本轮副本。
- 按当前工作树重建任务 diff 与受审束，证据路径指向本轮 run 目录并绑定本轮 run 号。
- 回执重写成本轮版本；红证据行保持 `| C-01 | red | 1 | run/01-C-01.out | <历史原件 sha> | 说明 |` 形状。
- 评审：每次评审前在本轮 run 目录下新建一个空目录，把 `TEMP` 与 `TMP` 都指向它；最多 5 次，每次换新目录；**每次都必须带上面那条 `--prior-review`**。
- 行数：`src/codist/ledger_view.py`、`src/codist/supervisor_preview.py`、`src/codist/worker_prompt.py`、`src/codist/supervisor_loop.py`、`src/codist/supervisor.py`、`src/codist/review_lenses.py` 一律不超过 400 行。

## 4. 不许做的

- 不许改唤醒模块与通道模块，不许动冷却窗口，不许改 `tests/test_supervisor_wake.py`。
- 不许改图纸、账本、注册表、注册确认；不许改评审工具本身（本轮口径已由督导改好）。
- 不许为了让用例通过而放宽任何校验；不许删既有用例；不许伪造评审记录或结论；不许启用宿主长程目标或自循环；回执写完就收尾。

## 5. 必报

- 行数压缩前后的实测行数与压缩点；新用例前置修法一句话。
- 两条 P2 各自是否达成、证据是什么（含“在旧实现上会红”的自证方式与结果）。
- 五个门的退出码与输出文件名；`codist.arch check` 输出原文（`findings` 必须为空）。
- 评审：记录路径、`mode` 字段是否为 `delta`、`input.prior.path` 原文、旧未结项的复核条数、逐条发现计数、独立性那一行原文。

## 只读引用

- reviews/D-5baee55ada1f489bb6b3a03d21a46d00.json
- src/codist/ledger_view.py
- src/codist/supervisor_preview.py
- tests/test_ledger_view.py
- tests/test_supervisor_preview.py
