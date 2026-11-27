# DRW-0039 T01：督导管理命令在无租约时必须拒

## 0. 起点（先读完再动手）

- 本任务只做一件事：把督导管理命令（队列增删、干预、裁决这类）的租约守卫改成 **fail-closed**——
  **全新项目、没有租约、没有租约环境变量时，一律非 0 退出并落一条拒绝事实**，且拒绝路径零派发事实落账。
- 为什么单独开图：`DRW-0030/T01` 已经把仓外租约、单会话单项目、epoch 防伪都做完了
  （`supervisor_lease.py` 397 行、三门与相邻模块全绿），评审留的那条 P1 就是「还有无租约放行的开关」。
  要按评审收紧，会打红两处**不在那张图写集里**的既有回归夹具——所以本图把守卫与夹具一起收口。
- 写集只有四个文件：`src/codist/supervisor.py`、`tests/test_supervisor_queue.py`、
  `tests/test_supervisor_budget.py`、新建 `tests/test_supervisor_lease_guard.py`。

## 1. 本轮要做的事

1. **先建红证**：新建 `tests/test_supervisor_lease_guard.py`，用隔离的临时运行时根与全新项目，
   不建租约、不设租约环境变量，直接调用督导队列管理命令，断言它非 0 退出、报字段越界、且拒绝路径零派发事实落账。
   此时先不改实现，实跑一次把失败输出落盘成红证，然后才动 `src/`。
2. 收紧守卫：删掉「无租约放行」的开关，无租约一律拒；保留既有可显式注入租约的路径，判定不许放宽。
3. 改两处既有夹具：`tests/test_supervisor_queue.py` 与 `tests/test_supervisor_budget.py` 里无租约调用督导命令的地方，
   一律改成**先建立租约**（或显式注入租约）再调用；**既有断言一处不许改**，也不许跳过用例。
4. 重跑图纸登记的五条 `AC-199` case 与预算模块整模块，退出码如实记录；跑 `codist.arch check`。
5. 跑一轮 baseline 评审（新派发），P0 与 P1 清零即发 `READY_TO_ACCEPT`，开放 P2 逐条列进交督导落账的清单。

## 2. 红证据行怎么写（前面几张图都栽过，照这五条抄）

1. 严格六列，不许加列：`| C-01 | red | <命令原文> | 1 | run/01-C-01.out | <64 位 sha256> |`。
2. 证据格只写 `run/<文件名>.out`，文件放在**本任务目录下的 `run/`**；不许写仓库根的 `run/workers/...`，不许裸文件名。
3. 同一行只许出现一个整数格（退出码）与一个 64 位哈希格。
4. **先捕获红证再改实现**；红证文件事后不要覆盖（覆盖会让修改时间晚于实现改动，验收判红证失效）。
5. 报告里若还有第二张汇总表，那张表的 C-01 行也必须写成 `run/01-C-01.out`。

## 3. 本轮不许做

- 不许保留任何「无租约放行」的开关或环境变量旁路。
- 不许删除或弱化两处既有夹具的断言（只许在夹具里补建租约）；不许用 `skip` 绕过。
- 不许改 `supervisor_lease.py`、`supervisor_wake.py`、`supervisor_queue.py`、图纸、账本、评审记录、派发事实。
- 不许让 `src/codist/supervisor.py` 超过 400 行，也不许为腾行数删判据。
- 不许执行任何 Git 写操作——提交由督导做。

## 4. 必报

- 红证与绿证的命令、退出码、证据文件名；五条 `AC-199` case 与预算模块的退出码；`codist.arch check` 的 `findings`。
- `src/codist/supervisor.py` 实测行数；两处夹具各改了哪几行（只补建租约的说明）。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论；开放 P2 逐条清单。

## 只读引用

- drawings/DRW-0039.md
- src/codist/supervisor.py
- src/codist/supervisor_lease.py
- tests/test_supervisor_queue.py
- tests/test_supervisor_budget.py
- reviews/P2-DEBT.json
