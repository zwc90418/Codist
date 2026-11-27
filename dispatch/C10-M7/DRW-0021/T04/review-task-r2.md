# 独立复审：DRW-0021/T04 r2

只读复审。先读 `codex-review.md`，核对 4 条 P1 与 1 条 P2 是否修复。**只报**会让 AC-169 失败或让干跑写真实仓库/绕过能力门的 P0/P1；纯加固列 P2。最后 `REVIEW: pass` 或 `REVIEW: block`。

## 对象

- `src/codist/dry_run.py`、`src/codist/dispatch.py`
- `tests/test_worker_contract.py` 的 `DryRun`
- `dispatch/DRW-0021/T04/receipt.md` r2 节、`run/r2-*`

## 核对

1. **只读隔离**：runner 是否在临时副本执行；真实仓库受保护目录是否零变化；临时根是否清理；c4 是否真的尝试写九个目录。
2. **once 旁路**：公开 `dispatch.once(dry_run=True)` 是否 `E_CAPABILITY` 且 runner 0；`dry_run.run` 是否走私有入口。
3. **注册后拒**：同 `(id,rev)` 已有 `drawing.validated` 时，即使传入更早 `at` 是否 `E_DRY_RUN_LATE`；未注册是否允许。
4. **空边界**：`task_boundaries` 是否覆盖全部任务、`criteria_map` 每任务至少一条；空/漏任务是否拒；缺口为空是否允许。
5. **错误码**：写权 runner / once 旁路 `E_CAPABILITY`；写仓库 `E_DRY_RUN_WROTE_REPO`。

## 新问题重点

- 临时副本是否复制了 `ledger/` 并让 `dispatch.once` 读到同一激活状态（干跑豁免激活，但历史/注册时序要读）；
- 临时副本的路径映射是否会把 `dispatch/<图>/dry-run.md` 写进临时根而不是真实根；
- runner 子进程的 cwd 是否真的在临时根；
- 真实仓库快照是否覆盖 runner 可能写的所有目录（含根文件）。
