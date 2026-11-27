# DRW-0030 T01（第 4 轮）：守卫与夹具都已由独立图收口，本轮只补评审

## 0. 起点（先读完再动手）

- 那条 P1（`run` 在无身份时静默放过）已经由独立图 **DRW-0040 修掉并验收关闭**：
  `run` 现在无条件判定（带身份按规则授权；项目已有他人的活动租约则拒；没有活动租约则按引导放行并记事实），
  同时三处夹具的运行时目录已经挪出工作树，唤醒 7 处、简报 11 处无租约调用都走引导路径并保持全绿。
- 你上一轮查出的互斥是对的，那张修补图就是按你给的证据开的。**本任务不需要再改守卫，也不需要再动夹具。**

## 1. 本轮要做的事

1. 重跑三门注册门与 `codist.arch check`，确认在守卫与夹具收口之后仍然全绿（若变红先如实报告）。
2. 跑**一轮 baseline 评审**（新派发），`--at` 带当时的时区；目标是落盘一条有效评审记录。
   主通道失败最多再试一次，随后把失败分类与日志位置写进报告并按协议停手。
3. 评审通过（P0 与 P1 清零）即发 `READY_TO_ACCEPT`；开放 P2 逐条列进交督导落账的清单。
4. 红证行：沿用 `run/01-C-01.out`，**字节与修改时间都不要动**；报告两张表的 C-01 行都写成 `run/01-C-01.out`。

## 2. 本轮不许做

- 不许改 `src/codist/supervisor.py` 的守卫、`tests/test_worker_entry.py`、`tests/test_supervisor_loop.py`、
  `tests/test_supervisor_run_guard.py`（都是已验收关闭的修补图产物）。
- 不许删/跳过任何用例、不许手造评审记录、不许改图纸与账本、不许改通道适配器。
- 不许执行任何 Git 写操作——提交由督导做。

## 3. 必报

- 三门与 `codist.arch check` 的退出码与证据文件名；`supervisor_lease.py` 与 `supervisor.py` 实测行数。
- 评审记录路径、`mode`、P0 与 P1 与开放 P2 计数、结论。
- 若评审失败：两路通道各自最终的 `terminal` 与 `error`、日志文件名与你的判断。
- 开放 P2 逐条清单（编号、文件与行、一句话现象）。

## 只读引用

- dispatch/DRW-0030/T01/report.md
- drawings/DRW-0030.md
- src/codist/supervisor_lease.py
- src/codist/supervisor.py
- tests/test_supervisor_handover.py
