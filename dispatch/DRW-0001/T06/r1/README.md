# T06 实现记录（DRW-0001 rev21）

> 结论：**T06 已实现并通过独立复审判定“能收”**。398 条测试全绿（T07 392 + T06 5 + 1 条干净检出回归）；无 p0/p1；评审指出的 2 条 p2 已在提交前修复。

## 1. 身份与参数

| 项 | 值 |
|---|---|
| 图纸 | `DRW-0001` **rev21**，`drawing_hash = 9b893d82…` |
| PRD | `PRD-0001` **rev8**，`prd_hash = 38f4e15c…` |
| 任务 | `T06`「drawing 与 milestones 的结构损坏出口」，4 步 |
| worker | codex `gpt-6.1-sol` / `xhigh`，主路径 |
| 评审 | DSH 新会话 `deepseek-flash` / `high`，判“能收” |
| 测试 | 392（T07）→ 397（r1）→ **398**（p2 修复后） |

## 2. 实现内容

- `src/codist/drawing.py`：在通用 `(OSError, RuntimeError)` 之前加 `except LedgerError` → 2 + `{code}: {detail}`；`drawing check` 半账本不再 3/traceback。
- `src/codist/milestones.py`：`confirm` 按“`Ledger.events()` 读面 → `append` → 写 `docs/plan.milestones.json`”执行；`LedgerError` → 2，`LedgerBusy` → 4；`check` 分支不读账本；拒绝时不写产物。
- 新增 `tests/test_cli_exit.py`：四条命令（`prd check`、`drawing check`、`milestones confirm`、`plan --check`）在临时副本干净/半账本上的出口；confirm 产物字节保护；check 只读；干净检出无 HEAD 的回归。

## 3. 评审

| 项 | 结论 |
|---|---|
| 总体 | **能收**；无 p0/p1 |
| p2-1 | `test_cli_exit.half_ledger()` 假设 `ledger/HEAD.json` 存在，而它被 `.gitignore` 忽略；干净检出会 7 failures。**已修**：HEAD 缺失时先 `Ledger.last()` 重建，再删 current；新增 `test_half_ledger_rebuilds_missing_ignored_head` |
| p2-2 | `milestones` 的 `except LedgerError` 吞掉 `LedgerBusy`，报成 `E_SEGMENT_TAMPERED` + 2；drawing 是 4。**已修**：先 `except LedgerBusy` → 4 |
| p3-1 | confirm 先 append 再写产物，写失败会留“事件已落账、产物缺失” | 记录；合同顺序未改 |
| p3-2 | `snapshot` 排除 `.lock`，拒绝路径新建 `.lock` 不被断言 | 记录 |
| p3-3 | 工作区 `ledger/.lock` 被 `drawing check` 重建，非账本内容 | 已清理；收口时忽略 |

## 4. 独立复核

| 项 | 结果 |
|---|---|
| C-01 红 | `test_cli_exit` 1；drawing=3，confirm=1 + traceback，符合预期 |
| C-02 | `drawing check drawings/DRW-0001.md` 0 |
| C-03 | `test_cli_exit` 6 条 OK |
| C-04 | `discover` **398 OK** |
| 半账本 | 四条命令均 2，首行 `E_SEGMENT_TAMPERED:`，无 Traceback；`plan.milestones.json` 字节不变、不新建 |
| 干净副本 | 四条命令均 0 |
| 干净检出 | 删除 `ledger/HEAD.json` 后 `half_ledger()` 能重建并保持 2 拒绝 |
| 边界 | `milestones check` 半账本仍 0（不读账本）；`drawing/milestones` 只改 main/confirm，未改 plan/prd/图纸/PRD/账本 |

## 5. 记录

- 合同：`dispatch/DRW-0001/T06/r1/prompt.md`
- worker：`dispatch/DRW-0001/T06/r1/worker.md`
- 评审：`dispatch/DRW-0001/T06/r1/review.md`
- 本轮未 push、未改图纸/PRD/真实账本。
