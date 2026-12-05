# R28b：先把手上的半成品修成绿的，再收尾 R28 的两条 P2

## 0. 现状（务必先读）

上一轮在跑到约 14 分钟时因**通道网络中断**（`streamGenerateContent … EOF`，对方标记可重试）中途死掉，工作树留在半成品状态，实测三处必须处理：

1. `src/codist/ledger_view.py` 现在 **403 行**，超过 400 行上限，`codist.arch check` 已判阻断（`E_ARCH_RATCHET_NEW`）。
2. 新增用例 `tests.test_ledger_view.LedgerView.test_r28_f02_review_state_transition_shares_attribution_with_rounds` 报错：它自己追加 `dispatch.ended` 之前没有先追加同 id 的 `dispatch.started`，被账本生命周期校验拒绝。
3. 上一轮的两个改动本身还没有伴随一轮全绿的门禁与评审。

## 1. 本轮任务

1. **把行数收回上限内**：`ledger_view.py` 回到 **不超过 400 行**，只许等量压缩（合并重复分支、抽出都在本文件内的短辅助），不许删除任何既有校验，也不许把逻辑挪到别的模块或放宽判据。
2. **修好那条新用例的前置**：让它按账本真实生命周期先建派工起点再结束派工（用该测试文件里已有的辅助方法，不要手写裸事件）；断言的意图与强度保持不变。
3. **核对 R28 的两条 P2 是否真的达成**（上一轮已动手，可能没写完就断了）：
   - F-01：账本目录项的文件名匹配要按文件系统的文件名语义来判（大小写不敏感平台按不敏感比较），既有“非普通文件/链接”检查一条不许削弱。
   - F-02：任务状态推进与自评轮数统计必须共用同一份归属判定（事件对象、载荷任务号、受审工件路径、关联派工四类来源），坐标冲突只留诊断、不推进任何候选任务的状态。
   - 两条都要有能失败在旧代码上的用例；若上一轮已经有，核对它们真的会在旧实现上红（可用临时改回判据的方式自证一次，改完复原）。
4. 全部门禁与回归重跑一遍，重建任务 diff 与受审束，按既有流程走评审、写回执。

## 2. 收尾

- `C-01` 那条红证据仍用实现之前的历史记录原样保留、按字节复制成本轮副本。
- 回执重写成本轮版本；红证据行保持 `| C-01 | red | 1 | run/01-C-01.out | <历史原件 sha> | 说明 |` 形状。
- 评审：每次评审前在本轮 run 目录下新建一个空目录，把 `TEMP` 与 `TMP` 都指向它；最多 5 次，每次换新目录。
- 行数：`src/codist/ledger_view.py`、`src/codist/supervisor_preview.py`、`src/codist/worker_prompt.py`、`src/codist/supervisor_loop.py`、`src/codist/supervisor.py`、`src/codist/review_lenses.py` 一律不超过 400 行。

## 3. 不许做的

- 不许改唤醒模块与通道模块，不许动冷却窗口，不许改 `tests/test_supervisor_wake.py`。
- 不许改图纸、账本、注册表、注册确认。
- 不许为了让用例通过而放宽任何校验；不许删既有用例；不许伪造评审记录或结论；不许启用宿主长程目标或自循环；回执写完就收尾。

## 4. 必报

- 行数压缩前后的实测行数与压缩点；新用例前置修法一句话。
- 两条 P2 各自是否达成、证据是什么（含“在旧实现上会红”的自证方式与结果）。
- 五个门的退出码与输出文件名；`codist.arch check` 输出原文（`findings` 必须为空）。
- 受审束与 diff 的 sha、预检输出原文（含本轮 run 号）。
- 评审记录路径、结论、逐条发现计数、独立性那一行原文。

## 只读引用

- reviews/D-5baee55ada1f489bb6b3a03d21a46d00.json
- src/codist/ledger_view.py
- src/codist/supervisor_preview.py
- src/codist/ledger_core.py
- tests/test_ledger_view.py
- tests/test_supervisor_preview.py
