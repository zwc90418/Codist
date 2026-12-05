STATUS: blocked

# C10-D5 复审阻塞

只读复审命令退出 1。Codex 初始化进程内 app-server 客户端时收到 Windows 拒绝访问（`os error 5`）。复审结论仍待督导从外层复审。请求与原始输出分别见 `review-task-r1.md` 和 `run/07-review-attempt.out`。

## 改动与验证

- `src/codist/drawing_inputs.py:313` 从通过核验的引用版本正文读取 `handover`。对应正文缺失或核验失败时返回 `[]`。
- `drawings/archive/DRW-0002.rev21.md` 共 212290 字节，与 `10b7f00:drawings/DRW-0002.md` 逐字节一致。revision 为 21，重算的机器块哈希与账本第 99 条一致。17 条交接记录中有 3 条指向 DRW-0005。见 `run/02-archive-restore.out`。
- DRW-0005 改前和改后的 `--stage full` 均退出 0。改后 DRW-0001、0002、0005、0012 的完整检查均退出 0。见 `run/01-before-0005.out`、`run/03-after-0005.out`、`run/04-real-drawings.out`。
- 引用测试改前 61 项通过。两条新回归在旧实现上均失败，分别复现交接边串版和缺失归档时未返回空交接边。修复后 63 项通过。见 `run/05-reference-tests.out`。
- `git diff --check` 退出 0，工作区状态和差异统计见 `run/06-diff.out`。
