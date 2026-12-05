# DRW-0040 T01：守护进程入口 `run` 不许有静默旁路

## 0. 起点（先读完再动手）

- 本任务只做一件事：把 `src/codist/supervisor.py` 的 `_run` 守卫从「有身份才鉴权」改成**无条件判定**——
  任何路径都不许出现「既没有身份、也不查租约」的静默放行。
- 上一轮你已经把这条路走不通的原因查清了：`tests/test_worker_entry.py` 的夹具把 `CODIST_HOME` 设在**项目工作树内**，
  而租约硬要求落在仓外，于是直接收紧会打红唤醒 7 处、简报 11 处无租约调用。本图把这几处夹具的运行时目录挪到仓外，
  在同一张图里把守卫与夹具一起收口 —— 就像上一张修补图对队列与预算夹具做过的那样。
- 写集：`src/codist/supervisor.py`、`tests/test_worker_entry.py`、`tests/test_supervisor_loop.py`、新建 `tests/test_supervisor_run_guard.py`。

## 1. 本轮要做的事

1. **先建红证**：新建 `tests/test_supervisor_run_guard.py`，在仓外临时运行时目录里给某项目造一份**属于别的会话的活动租约**，
   然后不带任何租约环境变量调用督导 `run` 入口，断言被拒（非 0 退出、报租约类错误码、零派发事实落账）。
   此时先不改实现，实跑一次把失败输出落盘成红证，然后才动 `src/`。
2. 改 `_run` 守卫，三情形都要有明确判定：带身份按现规则授权；不带身份但项目已有他人活动租约一律拒；
   不带身份且没有活动租约时按「引导新督导」放行，并把这次引导记成可核事实（用既有租约 API 与既有事件，不新造事件类型）。
3. 把 `tests/test_worker_entry.py` 夹具的运行时目录挪到仓外临时目录（`CODIST_HOME` 不再位于 `--root` 之内），
   让继承它的模块满足「租约必须在仓外」；断言一条都不许改。
4. `tests/test_supervisor_loop.py` 的双实例互斥用例只许按实际返回码对齐，断言「第二个实例被拒」这个事实必须保留。
5. 重跑图纸登记的门（含唤醒、简报、队列模块与 `codist.arch check`），退出码如实记录；跑一轮 baseline 评审。
6. P0 与 P1 清零即发 `READY_TO_ACCEPT`，开放 P2 逐条列进交督导落账的清单。

## 2. 红证据行

严格六列：`| C-01 | red | <命令原文> | 1 | run/01-C-01.out | <64 位 sha256> |`；证据格只写 `run/<文件名>.out`，
文件放在**本任务目录下的 `run/`**；先捕获红证再改实现，事后不要覆盖；报告里若还有第二张汇总表，
那张表的 C-01 行也必须写成 `run/01-C-01.out`。

## 3. 本轮不许做

- 不许放宽「租约必须落在仓外」这条硬要求；不许在运行时目录落入工作树时跳过判定（那等于又开一条旁路）。
- 不许删除、跳过或弱化既有断言（夹具只许把运行时目录挪出去；双实例用例只许对齐错误码）。
- 不许改 `supervisor_wake.py`、`supervisor_queue.py`、`channel_adapter.py`、图纸、账本、评审记录、派发事实。
- 不许让 `supervisor.py` 超过 400 行，也不许为腾行数删判据。
- 不许执行任何 Git 写操作——提交由督导做。

## 4. 必报

- `_run` 的三条判定路径、引导时落了什么事实、退出时怎么处理租约。
- 红证与绿证命令、退出码、证据文件名；唤醒、简报、队列、循环模块与 `codist.arch check` 的退出码。
- `supervisor_lease.py` 与 `supervisor.py` 行数；工作树内零 `lease.json` 的自查结果。
- 评审记录路径、`mode`、P0 与 P1 与开放 P2 计数、结论；开放 P2 逐条清单。

## 只读引用

- drawings/DRW-0040.md
- src/codist/supervisor.py
- src/codist/supervisor_lease.py
- tests/test_worker_entry.py
- tests/test_supervisor_loop.py
