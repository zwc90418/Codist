# DRW-0039 T01（第 2 轮，只补评审）：代码与八门已完成，跑一轮 baseline 评审收口

## 0. 起点（先读完再动手）

- **代码侧已经完成，不要重做**：上一轮把督导管理命令的租约守卫改成无条件 fail-closed
  （删掉 `allow_unleased` 参数与无租约放行分支，`src/codist/supervisor.py` 实测 384 行），
  新建 `tests/test_supervisor_lease_guard.py` 覆盖无租约拒收与显式建租约后放行，
  并只改了两处既有夹具的 `setUp` 与夹具构造来补建租约（既有断言零改动）。
- 八条注册门 `C-01`–`C-08`、`codist.arch check`（`findings=[]`）与 10 个相邻回归模块（137 条用例）上一轮全部通过；
  工作树内零 `lease.json`。
- 上一轮唯一没成的事是**评审落盘**：主通道 `codex/gpt-6.2-astra` 三次都以
  `terminal_state_unverifiable` 与 `receipt_unverifiable` 收尾（其中一次 spool 里根本没有 `output.json`，
  stderr 是 `root agent idle; waiting for 1 background task(s) to finish`），备通道 `agy` 只回了尾部回执、
  没给 `lenses` 结构化作答。这属通道侧抖动，不是本轮代码的问题。

## 1. 本轮要做的事

1. 重跑八条注册门与 `codist.arch check`，确认仍然全绿（**不要改代码**；若某门变红，先如实报告再动）。
2. 跑**一轮 baseline 评审**（新派发），`--at` 带当时的时区；目标是落盘一条有效评审记录。
   若主通道再失败，**最多再试一次**，然后把失败分类、退出码、spool 目录与日志位置写进报告，按协议停手。
3. 评审通过（P0 与 P1 清零）就发 `READY_TO_ACCEPT`；开放 P2 逐条列进交督导落账的清单。
4. 红证据行沿用上一轮那份（`run/01-C-01.out`，字节与修改时间都不要动），收据里按它现有哈希记。

## 2. 本轮不许做

- 不许为了「让评审过」去改判据、删用例或改既有断言。
- 不许手造评审记录，也不许把上一轮的失败日志当作评审结论。
- 不许改 `supervisor_lease.py`、`supervisor_wake.py`、`supervisor_queue.py`、通道适配器、图纸、账本、评审记录。
- 不许执行任何 Git 写操作——提交由督导做。

## 3. 必报

- 八条门与 `codist.arch check` 的退出码与证据文件名；`src/codist/supervisor.py` 实测行数。
- 评审记录路径、`mode`、P0 与 P1 与开放 P2 计数、结论。
- 若评审再次失败：两路通道各自最终返回的 `terminal` 与 `error`、spool 目录、日志文件名，以及你判断的原因。
- 开放 P2 逐条清单（编号、文件与行、一句话现象）。

## 只读引用

- dispatch/DRW-0039/T01/report.md
- drawings/DRW-0039.md
- src/codist/supervisor.py
- tests/test_supervisor_lease_guard.py
- reviews/P2-DEBT.json
