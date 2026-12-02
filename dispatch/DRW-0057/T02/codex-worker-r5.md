T02 r5 已修复并通过自证：子进程退出 `42` 而父测试未查收，外层必退 `42`；只有显式声明并核对同一次启动的实际退出码，外层才可成功。子进程实际退出 `0` 但留下拒绝标记，外层仍失败。

- 四个指定套件共 **64 项通过**。C-07 经真实收口执行器退出 `0`，`isolation_violation=False`。
- C-07 核验用例单跑退出 `0`：`& $Python -X utf8 -m unittest tests.test_m10_runtime.RuntimeDefects.test_c07_runs_through_closure`。按正本声明复跑的完整命令见 `dispatch/DRW-0057/T02/report-r5.md:31`。
- 隔离模块仍为 **143 行**，无越界写入，未放宽既有断言。逐条证据和行数表见 `dispatch/DRW-0057/T02/report-r5.md:5`；独立回评未跑。