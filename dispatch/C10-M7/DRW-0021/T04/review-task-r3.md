# 独立复审：DRW-0021/T04 r3（收敛）

只读复审。先读 `codex-review-r2.md`，核对 3 条 P1 是否修复。**只报**会让 AC-169 失败或让干跑写真实仓库/绕过能力门的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/dry_run.py`、`src/codist/dispatch.py`
- `tests/test_worker_contract.py` 的 `DryRun`
- `dispatch/DRW-0021/T04/receipt.md` r3 节、`run/r3-*`

## 核对

1. 真实根绝对路径写入：是否先快照、后被还原并 `E_DRY_RUN_WROTE_REPO`；原文件字节是否恢复；测试是否用真实根绝对路径。
2. 公开 `once` 是否已删除 dry_run 参数/令牌；三轴直派是否 `E_CAPABILITY`，runner 0；`dry_run.run` 是否走私有 `_execute`。
3. 注册锁：`dry_run.run` 是否在真实 Ledger 写锁内复查 `drawing.validated` 并写回报；注册先取锁时是否 `E_DRY_RUN_LATE` 且不覆盖。
4. 临时副本是否仍只读执行、成功回报写真实根、其他 AC-169 不退化。

## 输出

P0/P1/P2 + 行号；最后一行 `REVIEW: pass` 或 `REVIEW: block`。
