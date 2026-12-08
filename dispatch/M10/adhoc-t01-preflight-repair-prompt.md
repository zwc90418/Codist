# DRW-0064/T01 在途草稿预检修复（官方 adhoc 施工）

你是 codist 代码 worker。本班职责：只修复 DRW-0064/T01 保留草稿造成的预检阻断，使官方 `drawing check` 与 `doctor --preflight supervisor` 恢复可通过；不是受理，不写 Git，不派工，不冒充评审，不启动嵌套 agent。

## 权威与边界

- 权威：PRD-0001 rev53 REQ-210/AC-236、DRW-0064 rev3、ARCH-0001 rev75、plan rev42。
- 必读：`AGENTS.md`、`docs/roles/WORKER.md`、`dispatch/DRW-0064/T01/prompt.md`、`dispatch/DRW-0064/T01/task_guidance.md`、本目录 `adjudication-r6.md`。
- 当前产品和测试草稿是 T01 未完成交付，保留并继续，不得撤回或当成他人 WIP。
- 本轮只准修改以下四个文件：
  1. `src/codist/closure_debt.py`
  2. `src/codist/next.py`
  3. `src/codist/review_debt.py`
  4. `tests/test_ledger_time_view.py`
- 不得改其它生产/测试文件、账本、注册表、图纸、评审、运行状态或 Git。

## 必须完成

1. 将 `closure_debt.py` 从 429 行降至 ≤428 行，`next.py` 从 638 行降至 ≤637 行，`review_debt.py` 从 1987 行降至 ≤1985 行。只做最小、语义等价的压缩（例如移除多余空行、简化冗余表达式）；不得删断言、改判据、堆多语句或改变行为。
2. 在 `tests/test_ledger_time_view.py` 真实实现图纸已引用但当前缺失的两个方法，不得 stub/skip/expectedFailure：
   - `LedgerTimeView.test_single_time_comparison_owner`：覆盖 AC-236/c3 的九类消费者经唯一模块、AST 零越界、doctor 历史/未来告警保留，并锁定 `worker_budget` 10:00:59 False / 10:01:00 True 边界。
   - `LedgerTimeView.test_all_recovery_paths_share_visible_prefix`：覆盖 AC-236/c4 的 10:01->[1]、10:02->[1,2,3]，冷启/常驻/裁决同前缀，关键折叠逐字节不变，DRW-0063 F-01 不再复现。
3. 运行并保存真实输出：
   - `E:\python\python.exe -X utf8 -m unittest tests.test_ledger_time_view.LedgerTimeView.test_single_time_comparison_owner`
   - `E:\python\python.exe -X utf8 -m unittest tests.test_ledger_time_view.LedgerTimeView.test_all_recovery_paths_share_visible_prefix`
   - `E:\python\python.exe -X utf8 -m codist.drawing check drawings/DRW-0064.md`
   - `E:\python\python.exe -X utf8 -m codist.doctor --preflight supervisor`
   输出写入 `dispatch/DRW-0064/T01/run/adhoc-preflight-*.out`。
4. 写 `dispatch/DRW-0064/T01/adhoc-preflight-repair.md`：逐文件改动、行数、命令/退出码/输出 SHA-256、未碰路径、明确没 Git。若阻断，首行 `STATUS: blocked` 并写清卡点；若完成，首行 `STATUS: done`。

## 禁止

- 不跑全量 `unittest discover`，不运行 C-06 全组，不启动宿主评审。
- 不改 C-01–C-08 命令或退出码，不留 force/环境变量后门。
- 不修改 T01 禁改路径，不手改账本/注册表/图纸机器块/评审报告。
- 完成后结束，不启用宿主 Goal 或自循环。
