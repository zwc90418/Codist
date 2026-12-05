# DRW-0030 T01（第 2 轮）：守卫已被独立图收紧，本轮只补评审

## 0. 起点（先读完再动手）

- 你上一轮把租约这套做完了（仓外租约、原子写、拒链接、单会话单项目、epoch 单调、`lease_key` 常量时间核验、
  拒绝落一条拒绝事实；`supervisor_lease.py` 397 行、`supervisor.py` 386 行、`tests/test_supervisor_handover.py` 488 行），
  三门与相邻回归当时全绿。评审留的最后一条 P1 是「队列管理与裁决命令仍带无租约放行开关」。
- **那条 P1 已经由独立图修掉并验收关闭**：守卫现在无条件 fail-closed（`allow_unleased` 参数与放行分支已删除），
  两处既有回归夹具也改成在隔离的临时运行目录里建租约。所以本轮**不需要再动守卫**。

## 1. 本轮要做的事

1. 重跑三门注册门与 `codist.arch check`，确认在守卫收紧之后仍然全绿（若某门变红，先如实报告再动）。
2. 跑**一轮 baseline 评审**（新派发），`--at` 带当时的时区；目标是落盘一条有效评审记录。
   主通道若失败最多再试一次，然后把失败分类与日志位置写进报告，按协议停手。
3. 评审通过（P0 与 P1 清零）即发 `READY_TO_ACCEPT`；开放 P2 逐条列进交督导落账的清单。
4. 红证据行：沿用上一轮那份 `run/01-C-01.out`，**字节与修改时间都不要动**，收据里按它现有哈希记；
   报告里两张表的 C-01 行都必须写成 `run/01-C-01.out`（写成两个路径并列会让红证解析失败）。

## 2. 本轮不许做

- 不许再改 `src/codist/supervisor.py` 的守卫（那是已验收关闭的独立图产物）；确有必要改，先报告再动。
- 不许改两处既有回归夹具与守卫用例（`tests/test_supervisor_queue.py`、`tests/test_supervisor_budget.py`、
  `tests/test_supervisor_lease_guard.py`）。
- 不许手造评审记录，不许把失败日志当评审结论；不许改图纸、账本、派发事实。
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
