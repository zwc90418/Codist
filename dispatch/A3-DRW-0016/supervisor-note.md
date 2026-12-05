督导提醒（2026-11-17T03:52+08:00）：

1. **不要用任何 Git 写操作**：不许 `git checkout` / `git restore` / `git stash` / `git clean` /
   `git reset`。本轮已经发生一次「账本第 255 条事件被回滚、HEAD 指到不存在的 seq」的事故
   （原因未查明，疑似 worktree 被 Git 恢复）；督导已按链重建 HEAD 并重放了那条 `operator.override`。
   再发生一次就会丢事件。你只需要看文件、跑命令，不需要 Git。
2. 如果你已经跑过任何 Git 写命令，立即在 `blocked.md` 里写明命令与时间（不要隐瞒），然后继续。
3. 其余按原任务书继续；`operator.override`（scope={DRW-0016, revision:5}）已在账本 seq255。
