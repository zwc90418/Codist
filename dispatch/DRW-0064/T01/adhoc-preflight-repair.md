STATUS: blocked

DRW-0064/T01 的官方 `drawing check` 和 `doctor --preflight supervisor` 均已恢复通过。C-05 通过。C-04 的九类消费者、doctor 历史及未来告警、worker 预算边界断言均通过，全仓 AST 零越界断言仍失败。

## 改动与行数

| 文件 | 行数 | 改动 |
|---|---:|---|
| `src/codist/closure_debt.py:13` | 429 → 428 | 合并同一导入语句内的两行，保留导入顺序。 |
| `src/codist/next.py:15` | 638 → 637 | 移除标准库导入间一处多余空行。 |
| `src/codist/review_debt.py:56` | 1987 → 1985 | 将 `ITEM_KEYS` 的常量表达式收为一行。 |
| `tests/test_ledger_time_view.py:225` | 142 → 424 | 实现 C-04 和 C-05。C-04 逐一调用九类消费者，验证历史倒序与未来事件诊断、预算的 10:00:59/10:01:00 边界和 AST 正反例。C-05 在隔离账本验证冷启动、常驻 tick、裁决的可见前缀，比较活动图、当前任务、已受理集合和收口摘要的规范字节，复测 F-01 的未来异图裸任务。 |

三个生产文件压缩前后 AST 相同。督导预检确认这三个文件的棘轮余量均为 0。

## 命令与证据

使用 `PYTHONPATH=src;.` 和 `PYTHONDONTWRITEBYTECODE=1`。`.out` 原样保存各进程合并后的 stdout 与 stderr。

| 命令 | 退出码 | 输出 | SHA-256 |
|---|---:|---|---|
| `E:\python\python.exe -X utf8 -m unittest tests.test_ledger_time_view.LedgerTimeView.test_single_time_comparison_owner` | 1 | [C-04](run/adhoc-preflight-c04-unittest.out) | `8e4f99d9623eac07b3d564c024faceeb40c24098e815c6a2273e880e96484cf6` |
| `E:\python\python.exe -X utf8 -m unittest tests.test_ledger_time_view.LedgerTimeView.test_all_recovery_paths_share_visible_prefix` | 0 | [C-05](run/adhoc-preflight-c05-unittest.out) | `c71fbcc1f92cd2e0feba9be8fe8998a7eec92ac4e7730dc63665c2674b06e0c3` |
| `E:\python\python.exe -X utf8 -m codist.drawing check drawings/DRW-0064.md` | 0 | [图纸检查](run/adhoc-preflight-drawing-check.out) | `e0ba8b72f361b6f4f71dc78a0b7a570475bdd44e176caad604ba134208475403` |
| `E:\python\python.exe -X utf8 -m codist.doctor --preflight supervisor` | 0 | [督导预检](run/adhoc-preflight-doctor-supervisor.out) | `66fa7586655a566e270520cfd3d4daf4c5b7830365412ccb8774df4fb73d15a3` |

## 阻断与提案

AC-236/c3 的 AST 断言要求时间排序经 `ledger_time_view`。当前草稿中，`src/codist/evidence_waiver.py:181` 直接比较账本 `at` 与核验时刻，`src/codist/dispatch.py:556` 和 `:576` 直接比较 dispatch 事件时间，`src/codist/supervisor_adhoc.py:309` 直接比较将写入 dispatch 事件的开始时间与申请时间。这些文件均在本轮写集外。

AST 扫描按调查 §4.2 同时跟踪时间解析和时钟读取，完整输出还列出 `src/codist/arch_impact.py:1001` 和 `:1033` 的独立授权到期比较、`src/codist/supervisor_loop.py:247` 的运行日志筛选、`src/codist/teaching.py:148` 的教学记录时限。即使后三类独立时间比较另行裁定，账本与 dispatch 比较仍会触发 C-04。

`propose(fix-only)` 请督导授权在相应生产文件中修复这些时间比较，再按原命令复跑 C-04。

## 写入边界

本轮仅编辑上表四个源码和测试文件，另保存四份指定 `.out` 与本回执。保留在途草稿。账本、注册表、PRD、ARCH、计划、图纸、评审、运行状态、原证据和 `gates.log` 均未编辑。未跑全量发现、C-06 全组或宿主评审。没 Git，未暂存或提交。
