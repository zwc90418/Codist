# DRW-0037 T01：让跨图依赖在运行时认账

## 0. 起点（先读完再动手）

- 这张图修一件很具体的事：**跨图依赖在运行时被一律判未满足**。
  本轮实测：`DRW-0028/T03` 的依赖是 `["T02", "DRW-0025/T05", "DRW-0025/T06"]`，T02 已 accepted、
  `DRW-0025` 的 T05 与 T06 也早已 accepted，但 `next_model._dep_done` 只认本图任务号与「当前图」前缀，
  于是督导报 `E_SUPERVISOR_WAKE_INVALID: no verified ready task` 停机。T02 是督导手工激活才推过去的，
  这条路不能再靠手工。
- 写集：`src/codist/next_model.py`、`src/codist/next.py`、新建 `tests/test_next_cross_deps.py`。
- 判据从账本派生，不许新造状态文件、不许把「别的图存在」当成依赖已满足。

## 1. 本轮要做的事

1. **先建红证**：新建 `tests/test_next_cross_deps.py`，按图纸 C-01 的五条覆盖（跨图已受理、跨图未受理、
   跨图 skipped、未复活 deferred、superseded 多跳改指 + 角色过滤）。**此时先不改实现**，
   实跑一次把失败输出落盘成红证，然后才动 `src/` 两个文件。
2. 改实现：`next._task_states` 加角色过滤（只信事件类型允许的角色，伪造 worker 角色的受理不生效），
   保留合成事件的兼容；`next.collect_facts` 补两项只读事实（别的图已受理集合与 skips）；
   `next_model._dep_done` 与 `_ready_task` 用这两项事实判定跨图依赖。
3. 语义不许放宽：跨图 **accepted 才放行**；**skipped、未复活的 deferred、未受理**一律阻断；
   superseded 按改指多跳追到真实未终止任务，**成环或缺改指一律失败关闭**（不许静默放行）。
4. 重跑图纸 C-02 的四模块回归、C-03 的唤醒与队列回归、C-04 的委派锚回归，退出码如实记录；跑 `codist.arch check`。
5. 跑一轮 baseline 评审（新派发），`--at` 带当时的时区；P0 与 P1 清零即发 `READY_TO_ACCEPT`，
   开放 P2 逐条列进交督导落账的清单。

## 2. 红证据行怎么写（上一张图就栽在这里，照这五条抄）

1. 严格六列，不许加列：`| C-01 | red | <命令原文> | 1 | run/01-C-01.out | <64 位 sha256> |`。
2. 证据格只写 `run/<文件名>.out`，文件放在**本任务目录下的 `run/`**；不许写仓库根的 `run/workers/...`，不许裸文件名。
3. 同一行只许出现一个整数格（退出码）与一个 64 位哈希格，不许加步骤序号等第二个整数。
4. **先捕获红证再改实现**：命令失败时先落盘，再动 `src/`；红证文件事后不要覆盖
   （一覆盖，修改时间就晚于实现改动，验收会判红证失效）。
5. 报告里如果还有第二张汇总表，那张表里的 C-01 行也必须写成 `run/01-C-01.out` —— 同一张报告里只要有一行
   C-01 的形状不合约，整个红证核验就失败。

## 3. 本轮不许做

- 不许改 `supervisor_wake.py`、`supervisor_queue.py`、`plan_model.py`、`drawing_graph.py`、`supervisor.py`。
- 不许改既有用例断言（只许新增 `tests/test_next_cross_deps.py`）。
- 不许为腾行数做纯格式化压行或删判据：`next.py` 不许超过 641 行、`next_model.py` 不许超过 409 行、
  `plan_model.py` 保持 547 行（只减不增）。
- 不许新增 PRD 与 ARCH 条目，不许改图纸、账本、评审记录、派发事实。
- 不许执行任何 Git 写操作——提交由督导做。

## 4. 必报

- 红证与绿证的命令、退出码、证据文件名；C-02、C-03、C-04 的退出码。
- `codist.arch check` 的 `findings`；`next.py` 与 `next_model.py` 的实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论。
- 开放 P2 逐条清单（编号、文件与行、一句话现象）。

## 只读引用

- drawings/DRW-0037.md
- src/codist/next_model.py
- src/codist/next.py
- src/codist/plan_model.py
- reviews/P2-DEBT.json
