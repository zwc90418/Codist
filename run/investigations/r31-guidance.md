# R31：四条新发现收尾（升版后的派工 revision 绑定、显式 task 对象解析失败、注册表必须是普通文件、锁故障别冒充竞争）

## 0. 起点

- R30b 把 R29 的三条 P2 全部做完并自证了「旧判据会红」（`review_lenses` 的同派发+紧邻上一轮、`ledger_view` 的回放证据边界、裸任务号的跨图冲突）。门禁与回归全绿，`arch check` 的 `findings` 为空。
- 本轮 baseline 全量重审又开出四条：3 条 P2 + 1 条 P3，全部落在当前图纸已登记的文件里，本轮可以改：
  - `src/codist/ledger_view.py`（400/400 行，**已顶格**）、`src/codist/supervisor_preview.py`（368）、`src/codist/worker_prompt.py`（394）。
- 本轮评审仍是 **baseline**（第 1 轮，不要带 `--prior-review`）。

## 1. 四条修复（每条都要能在旧代码上失败的用例）

1. **升版后的派工评审（`ledger_view.py`，F-01）**：一条评审属于哪次派工，要按**派工发生当时有效的图纸 revision** 绑定，而不是要求「这张图历史上只激活过一个 revision」。现在实现里先把该图所有已激活 revision 累加成集合、只有集合等于当前 revision 单元素时才登记派工，于是同一张图升版一次之后，属于新 revision 的正常派工评审会被整条跳过、任务卡在 completed 不动。改成按事件序号解出「该派工登记那一刻的有效 revision」再比对；升版前后两种派工都要能正确落到 reviewing。
2. **显式 task 对象解析失败（`ledger_view.py`，F-02）**：要区分「没有 task 对象」与「给了 task 对象但它的 id 解析不出来」。后者必须保留冲突诊断、**不计轮次、不改变任何任务状态**，不许退回用事件时活动图补齐图号后当作成功归属；前者维持现有行为。
3. **注册表必须是普通文件（`supervisor_preview.py`，F-03）**：读注册表前除了拒绝链接，还要确认打开的是普通文件（非阻塞打开 + 描述符类型检查 + 限量读取）；POSIX 上把注册表位置误放成 FIFO 时，预览与首派准备必须立刻返回可处理的错误，绝不能阻塞。可参考同仓 `worker_prompt.py` 读 guidance 的写法，口径保持一致。
4. **锁故障不许冒充竞争（`worker_prompt.py`，F-04，P3）**：拿 guidance 锁时只有**真正的锁竞争**才报 busy；其余 I/O 故障要保留底层原因与逻辑路径，让操作员能分辨「该重试」还是「该查存储」。同仓 `supervisor_loop.py` 已有区分竞争与普通 I/O 错误的判据，口径对齐它。

## 2. 行数（硬约束）

- `src/codist/ledger_view.py` **现在正好 400 行**、`src/codist/supervisor_loop.py` 400 行：这两份任何新增行都必须先在**同一个文件内**等量压缩出来；`src/codist/supervisor_preview.py` 368、`src/codist/worker_prompt.py` 394、`src/codist/supervisor.py` 395 也都不许超 400。
- 不许删既有校验、不许放宽判据、不许把校验挪到别的文件绕过行数。

## 3. 收尾

- 重跑五个注册门与既有回归；`C-01` 那条红证据仍用实现之前的历史记录原样保留、按字节复制成本轮副本。
- 按当前工作树重建任务 diff 与受审束，证据路径指向本轮 run 目录并绑定本轮 run 号；回执重写成本轮版本。
- 评审：本轮第 1 轮，**不要带 `--prior-review`**；R30b 报告里的四条未结项要在回执里逐条说明是否达成。
- 每次评审前在本轮 run 目录下新建一个空目录，把 `TEMP` 与 `TMP` 都指向它；最多 5 次，每次换新目录。

## 4. 不许做的

- 不许改唤醒模块与通道模块，不许动冷却窗口，不许改 `tests/test_supervisor_wake.py`。
- 不许改图纸、账本、注册表、注册确认；不许改需求正文，不许改 ARCH 正文。
- 不许为了让用例通过而放宽任何校验；不许删既有用例；不许伪造评审记录或结论；不许启用宿主长程目标或自循环；回执写完就收尾。

## 5. 必报

- 四条各自是否达成、证据是什么，含「旧代码会红」的自证方式与结果。
- 新增用例的完整名字与运行结果；三个文件的实测行数与压缩点。
- 五个门的退出码与输出文件名；`codist.arch check` 输出原文（`findings` 必须为空）。
- 评审：记录路径、`mode` 是否为 `baseline`、逐条发现计数、独立性那一行原文。

## 只读引用

- reviews/D-53b1d269384741dc934f40bb253152e3.json
- src/codist/ledger_view.py
- src/codist/supervisor_preview.py
- src/codist/worker_prompt.py
- src/codist/supervisor_loop.py
- tests/test_ledger_view.py
- tests/test_supervisor_preview.py
- tests/test_worker_contract.py
