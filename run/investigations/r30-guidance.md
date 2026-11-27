# R30：三条 P2 收尾（前报回到同派发口径、回放只用当时已有的派发证据、裸任务对象的图号来源）

## 0. 起点（先读，含一条坏消息）

- 上一轮（14:00–14:10）的 R30 在评审那一步被本地硬门禁拦住（`arch check` 报 `E_ARCH_PRD_NOT_LATEST`，PRD 已 rev43 而 ARCH 还钉 rev40；顺带 `E_ARCH_MODULE_UNMAPPED`）。**已由督导在账实层修好**：ARCH rev47 把 `supervisor_preview` 转 existing 并把 PRD pin 换到 rev43，`arch check` 现在 `findings` 为空。你不许改 ARCH、不许为了让门禁过而降级任何检查；若再报 `E_ARCH_*`，写进回执的未达成段并 propose。
- R29 的增量评审已生效：报告 `mode=delta`，上一轮那两条未结项按原 id 复核为 resolved；本轮这**三条 P2 是 R29 自己引入的**，必须在本轮关掉。
- 合同侧：REQ-142 的前报口径已升到 PRD rev43（「按任务发布序取最近一份，工具定，不得改选或跳轮」），并新增了 AC-167 的 c11。**但这条口径本轮还实现不了**：它要落在 `src/codist/review.py` 与 `src/codist/review_report.py`，而本图（DRW-0028）在 T01 派发之后任务追溯指针已冻结，无法再升版把这两个文件登记进改动清单（新 revision 又必须钉最新 PRD，两条规则互相锁死）。所以：
  - 本轮**只做能落在已登记文件里的收敛**：把前报绑回「同派发 + 紧邻上一轮」，跨派发 delta 暂时不做；
  - 这条缺口要写进回执的「未达成」段并说清原因，由督导上报，不许假装做过。
- 本轮允许改的文件只有这些（都在当前图纸版本里登记过）：`src/codist/review_lenses.py`、`tests/test_review_lenses.py`、`src/codist/ledger_view.py`、`tests/test_ledger_view.py`。**不许**碰 `src/codist/review.py`、`src/codist/review_report.py`：它们没被登记，改了会在评审的改动面校验里被拦下来。

## 1. 三条修复（各要一条能在旧代码上失败的用例）

1. **前报绑定（收敛，不是新增能力）**：`_prior_findings` 必须同时要求——前报属于本任务；前报的 `dispatch_id` 等于本轮派发；前报轮次恰好是本轮轮次减一。三者缺一条就拒，报文说清缺哪条。**不许**给「更早一轮或另一派发的前报」开口子；不许改 `prior_path` 已经接受的路径形状（正式报告与同任务上一轮候选都保留）。
2. **回放的证据边界**：状态折叠判一条评审属于谁时，只许用**处理到该评审序号时已经出现**的派发证据。后来追加的 `dispatch.ended` 不许追溯改变更早评审的归属：先有一条已完成的任务、一条指向它的派发与评审，再在末尾追加同派发但任务号不同的结束事件，先前那条评审的状态不得回退。
3. **裸任务对象的图号来源**：对象只有裸任务号（不带图号）时，「事件发生时的活动图」必须作为对象来源参与归属冲突判定；制品指向另一张图的同名任务时，要保留跨图冲突诊断、不推进任何候选任务；一张图内没有歧义时行为不变。

第 1 条要有用例证明「同派发上一轮被接受、另一派发的前报被拒、跳轮被拒」；第 2、3 条要各补一条新用例（放 `tests/test_ledger_view.py`），并各做一次「把判据改回旧写法会红、改完复原」的自证。

## 2. 行数（硬约束，三个文件都贴在线上）

- `src/codist/ledger_view.py` 现在 398 行、`src/codist/review_lenses.py` 现在 400 行、`tests/test_ledger_view.py` 与 `tests/test_review_lenses.py` 也按既有分段上限。
- 任何新增行必须先在**同一个文件内**等量压缩出来，不许删既有校验、不许放宽判据、不许把校验挪到别的文件绕过行数。
- 其余照旧：`src/codist/supervisor_preview.py`、`src/codist/worker_prompt.py`、`src/codist/supervisor_loop.py`、`src/codist/supervisor.py` 一律不超过 400 行。

## 3. 收尾

- 重跑五个注册门与既有回归；`C-01` 那条红证据仍用实现之前的历史记录原样保留、按字节复制成本轮副本。
- 按当前工作树重建任务 diff 与受审束，证据路径指向本轮 run 目录并绑定本轮 run 号；回执重写成本轮版本。
- 本轮评审是 **baseline**（前报不跨派发，工具会按第 1 轮处理）：不要带 `--prior-review`，硬带会被第 1 条的校验拒掉；R29 报告里的三条未结项要在回执里逐条说明是否达成，评审本身按第 1 轮口径重审一次。
- 每次评审前在本轮 run 目录下新建一个空目录，把 `TEMP` 与 `TMP` 都指向它；最多 5 次，每次换新目录。

## 4. 不许做的

- 不许改唤醒模块与通道模块，不许动冷却窗口，不许改 `tests/test_supervisor_wake.py`。
- 不许改图纸、账本、注册表、注册确认；不许改需求正文；不许改 `src/codist/review.py`、`src/codist/review_report.py`、`tests/test_review_report.py`。
- 不许为了让用例通过而放宽任何校验；不许删既有用例；不许伪造评审记录或结论；不许启用宿主长程目标或自循环；回执写完就收尾。

## 5. 必报

- 三条 P2 各自是否达成、证据是什么，含「旧代码会红」的自证方式与结果。
- 新增用例的完整名字与运行结果；文件压缩前后的实测行数与压缩点。
- 五个门的退出码与输出文件名；`codist.arch check` 输出原文（`findings` 必须为空）。
- **未达成项**：跨派发 delta（AC-167/c11 的行为面）为什么没做、被哪两条规则锁住、需要谁来解开。
- 评审：记录路径、`mode` 是否为 `baseline`、逐条发现计数、独立性那一行原文。

## 只读引用

- reviews/D-3c33dccd118c49fdabf033d6a421ba5a.json
- src/codist/ledger_view.py
- src/codist/review_lenses.py
- tests/test_ledger_view.py
- tests/test_review_lenses.py
