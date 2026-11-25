VERDICT: fail  
COUNTS: P0=0 P1=0 P2=2 P3=0 advisory=1

| R2 项 | 核销状态 | Round 3 结论 |
|---|---|---|
| F07 | 已核销 | `src/codist/ledger_query.py:73` 先读 HEAD，再核对 `stored[seq-1]` 的序号与哈希。`tests/test_ledger_query.py:538` 对 `query` 和 `view --tier 3` 均断言：落后 HEAD 哈希冲突时退出 2、stdout 为空、错误码正确且不写盘。 |
| F08 | 原时序已修，部分核销 | 同段追加不再因新 HEAD 与旧链尾比较而误报；正常追加触发自动轮转时，仍可误报。 |
| F09 | 已核销 | `src/codist/ledger_query.py:190` 拆分完整任务引用，裁定继承解析后的坐标。`tests/test_ledger_query.py:278`、`tests/test_ledger_query.py:315` 分别核对完整与裸 `--task` 均命中申请和裁定。 |
| F03 | 原例已修，部分核销 | 新申请 ID 下，省略 `task_id` 且图纸冲突的申请、裁定均只留在无过滤历史；若同一 ID 已有旧坐标，裁定仍会串入旧任务。 |

**三透镜**
- **biz：** 完整任务引用的漏查已修；冲突申请裁定仍有一条可由账本接受的错归路径。
- **break：** 最新 C-02 至 C-05 收据均为 `OK`。缺 HEAD 冷启动、段尾截断和落后 HEAD 哈希冲突均有对应断言。本轮只读核查，未修改文件，未运行测试或门禁。
- **arch：** `src/codist/ledger_query.py` 392 行，`src/codist/ledger_view.py` 384 行（相对基线净减 16），`src/codist/ledger.py` 143 行，均满足上限。未将外部施工状态或 T02/T03 工作计入缺陷。

**Findings**
- **F08 · P2｜自动轮转仍能把正常追加报成篡改。** `src/codist/ledger_store.py:133` 先枚举段名，再逐段打开。若枚举后写者在 `src/codist/ledger_store.py:335` 触发轮转并完成追加，旧 `current.jsonl` 已归档，却不在读者的段名清单里。读者打开的是以 N+1 开始的新 `current.jsonl`，于 `src/codist/ledger_store.py:120` 因序号不连续拒收，尚未走到新 HEAD 哈希比较。应在确认段清单变化时有界地只读重扫；清单稳定时仍应拒绝真实损坏。契约：`drawings/DRW-0026.md:379`、`drawings/DRW-0026.md:412`。
- **F03 · P2｜冲突申请未使同 ID 的旧坐标失效。** `src/codist/ledger_query.py:258` 只在新坐标有效时更新 `proposals`。先有申请 P 归属 T01，再有同 ID 的冲突申请 P，最后裁定 P：第二条申请不派生 `task`，但 `src/codist/ledger_query.py:261` 仍把裁定归给 T01。申请写入路径未强制 `proposal_id` 唯一。遇到同 ID 的冲突证据时，应把映射标为不确定，而非保留旧值。契约：`drawings/DRW-0026.md:379`、`PRD-0001` AC-195/c1「精准命中」。

**Advisory**
- **A01｜F08 的新测试不能区分修复前后的读序。** `tests/test_ledger_query.py:416` 在真实扫描**之前**完成追加；即使恢复为「先扫再读 HEAD」，两次读取也都会看到 N+1，测试仍会通过。到 `tests/test_ledger_query.py:427` 调用 L1 时，一次性追加标志也已用掉。要锁住原回归，应对两个入口分别在「真实扫描已取到 N、尚未返回」时完成追加，让旧实现失败、新实现通过。