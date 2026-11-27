# DRW-0030 T01（第 3 轮）：把 `run` 的静默旁路改成无条件判定

## 0. 起点（先读完再动手）

- 上一轮评审只留一条 P1（`F-01`，`supervisor.py:343`）：`run` 在**没有租约环境变量**时跳过鉴权，等于给守护进程入口留了静默旁路。
- 你在报告里列的四条事实我核对了，前三条成立（启动脚本确实以无租约环境拉起 `run`；`tests/test_supervisor_wake` 有 7 处无租约调用；
  `DRW-0039` 只收紧了队列与裁决命令、没动 `run`）。第四条不成立：本仓的正式争议裁决入口
  （`review.adjudicate`）在 M6 是**空实现**，直接报能力不足——所以**这条 P1 只能靠改代码解决**，argue 走不通。
- 所以本轮目标是：**去掉这条静默旁路**，同时不打断既有启动方式与既有回归。

## 1. 本轮要做的事

1. 把 `src/codist/supervisor.py` 的 `_run` 守卫改成**无条件判定**，三种情形分别处理：
   - **带身份**（有租约环境变量）：仍按现规则授权——Worker、Reviewer、旧 epoch 一律拒；
   - **不带身份且该项目已有活动租约（属于别的会话）**：拒，并留一条拒绝事实；
   - **不带身份且没有活动租约**：按「引导新督导」放行，并把这次引导**记成可核事实**（用既有租约 API 与既有事件，不要新造事件类型）。
   判定的实现方式你自己定（例如让 `run` 在引导时绑定本会话租约并在退出时释放或标记过期），但**必须**满足：
   同一项目不会出现两个都自认合法的督导；且任何路径都不存在「既没有身份、也不查租约」的静默放行。
2. 在 `tests/test_supervisor_handover.py` 补用例：① 他人活动租约时 `run` 被拒；② 无活动租约时 `run` 放行（引导）；
   ③ 带 Worker 身份时 `run` 被拒。
3. **既有回归必须零改动通过**：`tests.test_supervisor_wake`（其中 7 处无租约调用 `run` 必须仍然绿）、
   `tests.test_supervisor_queue`、`tests.test_supervisor_budget`、`tests.test_supervisor_lease_guard`。
   这四个模块**不在你的写集里**，一处都不许改；若它们因你的改动变红，说明设计不对，回去改设计。
4. 重跑三门注册门与 `codist.arch check`；跑一轮 baseline 评审，P0 与 P1 清零即发 `READY_TO_ACCEPT`。
5. 红证据行沿用 `run/01-C-01.out`（字节与修改时间不动），两张表的 C-01 行都写成 `run/01-C-01.out`。

## 2. 本轮不许做

- 不许再给任何入口留「没有身份也不查租约」的旁路；不许把守卫降级成提示。
- 不许改 `tests/test_supervisor_wake.py`、`tests/test_supervisor_queue.py`、`tests/test_supervisor_budget.py`、
  `tests/test_supervisor_lease_guard.py` 与 `scripts/`；不许改 `supervisor_wake.py`、`supervisor_queue.py`、图纸、账本、派发事实。
- 不许手造评审记录；不许删用例或跳过。
- 不许执行任何 Git 写操作——提交由督导做。

## 3. 必报

- `_run` 现在的判定规则（三情形各自怎么走）、引导时落了什么事实、退出时怎么处理租约。
- 三门、`codist.arch check`、四个既有回归模块与新用例的退出码与证据文件名。
- `supervisor_lease.py` 与 `supervisor.py` 行数；工作树内零 `lease.json` 的自查结果。
- 评审记录路径、`mode`、P0 与 P1 与开放 P2 计数、结论。

## 只读引用

- dispatch/DRW-0030/T01/report.md
- drawings/DRW-0030.md
- src/codist/supervisor.py
- src/codist/supervisor_lease.py
- tests/test_supervisor_handover.py
- tests/test_supervisor_wake.py
