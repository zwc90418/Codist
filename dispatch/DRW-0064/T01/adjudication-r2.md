# DRW-0064/T01 rev2 propose(repair) 裁决

## 结论

worker 的阻塞成立：rev2 把 `dispatch/M9/ledger_task_event.py` 写入声明与全局 `dispatch/**` 禁写并列，`ownership.declaration_issues` 和 `ownership.judge_file` 都先判 forbidden，声明不能覆盖禁写。批准一次有界修图续派，不是受理。

## 修复选择

不删除或放宽 `dispatch/**`，而把生命周期 helper 迁移到 `scripts/ledger_task_event.py`：

- T01 新建并迁移该脚本，保留生效前 `--at` 兼容、生效后锁内盖章、dry-run 零写入。
- 旧 `dispatch/M9/ledger_task_event.py` 保留为历史，不再作为生效后的受支持入口。
- T02 的显式谱系承接参数改在 `scripts/ledger_task_event.py` 上实现。
- AC-236、C-01–C-08、九消费者、AST 门与其它写集不变。

## 证据

- `blocked.md` rev2 段：`ownership.is_forbidden` 命中 `dispatch/**`，`declaration_issues` 返回 `E_SCOPE_DECL_INVALID`，`judge_file` 返回 `E_SCOPE_DRIFT`。
- 督导复核 `ownership.py:864-878/1065-1068`：forbidden 是声明前置门，确实不认 writes 例外。
- 本轮 `denylist.json` 为零产品代码改动；C-01–C-08 未运行。

## 后续

DRW-0064 rev3 只改 helper 的归属路径与对应 T01/T02 声明；登记后重新激活 T01，再派工。仍须独立 astra @2 与督导复跑，P0/P1 未清零不得受理或开 T02。
