# DRW-0029/T05 第二轮要点（集成收口续跑）

## 本班职责

把上一轮剩下的四条收干净：一条 P1 是唤醒投递与 committed 的顺序，一条 P2 是并发复检用错了版本号；
另外两条（双权威预算、改写事件指纹）的根因已由 DRW-0041/T01 在 `supervisor_authority.py` 里修好并已验收，
你现在要做的是**删掉自己那边的绕行补丁，改成复用它的公共读者**。

## 具体要做的事

1. 删掉 `_sanitize_overrides` 这类「先把无效授权串改写成空串再下传」的补丁，改为直接调用 `supervisor_authority` 新暴露的公共预算读者 `effective_amend_budget(ordered, drawing_id)`；裁决指纹必须绑原始事件，不许绑改写后的副本。
2. 唤醒投递与 committed 的顺序：投递位被占用、`_write_wake_safe` 返回空时，**不许**把裁决 journal 写成 committed；保持可重试态（下一次同键重放要能补发），并且不许覆盖已占位的那张包。
3. 并发复检：第一次读账本时同时记下**物理头序号**与按 `at` 过滤后的业务快照，复检用物理头、业务判定用过滤后的快照，别拿两个不同口径的序号互相比。
4. 上一轮的 9 个注册门与 158 项回归要继续全绿；行数上限不变。

## 硬约束

- `supervisor.py` 已经 400 行：先腾再增，不许为腾行删判据；`supervisor_converge.py` 还剩 11 行余量。
- 只改本任务声明的文件；`supervisor_authority.py` 已验收，**不许再动**。
- 不放宽四禁区、冻结字段与预算拦截；不加任何旁路。
- 红证在首次改实现之前采集、mtime 早于实现文件、原样保留。
- 评审必须带当前时刻的时区时间戳（`review run` 的 `--at`），缺了会写成 unspecified 而被验收拒绝。
- 报告只能在评审落盘后写；不执行任何 Git 写操作。

## 只读引用

- src/codist/supervisor.py
- src/codist/supervisor_converge.py
- src/codist/supervisor_authority.py
- tests/test_supervisor_converge.py
