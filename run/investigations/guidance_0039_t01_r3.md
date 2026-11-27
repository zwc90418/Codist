# DRW-0039 T01（第 3 轮）：评审已过，只修「夹具不隔离」导致的门挂起

## 0. 起点（先读完再动手）

- 上一轮已经通过评审（结论 `pass-with-notes`、0 条 finding，评审记录见只读引用）；
  代码侧（`supervisor.py` 384 行、守卫无放行开关）与八条门当时全绿。
- 但**验收重跑绿色门时 `C-08`（预算模块）在督导进程内先失败再挂住**，同一个模块在我这边独立跑是
  15 条用例 22 秒全绿。差异只有一个：当时**有一个真实督导在跑并持有真实运行目录的租约**。
  最可能的原因：你给两处既有夹具补建租约时用了默认运行目录（真实 `CODIST_HOME`），于是它与在跑的督导抢同一把租约锁，
  先失败后挂起。

## 1. 本轮要做的事

1. **定位并修掉不隔离**：让 `tests/test_supervisor_queue.py` 与 `tests/test_supervisor_budget.py` 的夹具
   一律在**临时运行目录**里建租约（显式把 `CODIST_HOME` 指向临时目录，或在租约 API 上显式传运行根），
   绝不碰真实运行目录；`tests/test_supervisor_lease_guard.py` 同样检查一遍。
2. **给出能复现「有督导在跑」的验证**：在默认运行目录里**预先放一份租约**（模拟督导在线），再跑
   `tests.test_supervisor_budget` 与 `tests.test_supervisor_queue`，必须仍然全绿且**不等待**（记录耗时）。
   这条验证替代「真的开着督导去跑测试」，因为后者会改动共享状态。
3. 重跑八条注册门与 `codist.arch check`，退出码如实记录；`src/codist/supervisor.py` 行数一并记。
4. 不需要重跑评审（上一轮的评审记录已通过且代码语义不变）；若你判断必须重跑，按协议先报告再跑。
5. 收尾：八门全绿 + 隔离验证通过，就发 `READY_TO_ACCEPT`，并把「夹具隔离」这条写进报告。

## 2. 红证据行

沿用上一轮那份 `run/01-C-01.out`（字节与修改时间都不要动），收据里按它现有哈希记；
报告里两张表的 C-01 行都必须写成 `run/01-C-01.out`（上一轮的教训：第二张表写成两个路径并列会让红证解析失败）。

## 3. 本轮不许做

- 不许为了绕过挂起而删用例、加 `skip`、放宽断言，或把门命令改小（门是图纸登记的，不能改）。
- 不许改 `supervisor_lease.py`、`supervisor_wake.py`、图纸、账本、评审记录、派发事实。
- 不许在真实运行目录里留下租约文件或临时目录（跑完自查一遍）。
- 不许执行任何 Git 写操作——提交由督导做。

## 4. 必报

- 两处夹具各改了什么（怎么把运行根隔离到临时目录）；隔离验证的命令、耗时与结果。
- 八条门与 `codist.arch check` 的退出码与证据文件名；`src/codist/supervisor.py` 实测行数。
- 真实运行目录里有没有留下租约/临时文件的检查结果。

## 只读引用

- dispatch/DRW-0039/T01/report.md
- drawings/DRW-0039.md
- src/codist/supervisor.py
- src/codist/supervisor_lease.py
- tests/test_supervisor_queue.py
- tests/test_supervisor_budget.py
- tests/test_supervisor_lease_guard.py
