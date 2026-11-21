**结论：r2 的路径解析和干跑行为符合要求。现有证据证明“找到了 `codex.cmd`”，没有证明“用该路径成功启动了 Codex”。另有一项 P2 提交阻塞：原始日志含仓库规则禁止入库的本机路径。**

指定的 `git diff HEAD` 为空，因为脚本和测试均为未跟踪文件；本次直接审阅了两份工作区文件，并核对了报告、收据与三份运行记录。

- **查找与 argv：通过。** `scripts/review_sandbox.py:36` 依次查找 `codex.cmd` → `codex.exe` → `codex`，首个命中转为绝对路径；全部未命中则抛 `FileNotFoundError`。`tests/test_review_sandbox.py:29` 比较完整 argv，确认只替换首项；`exec -m … -c … -s read-only --skip-git-repo-check -C …`、按传入顺序重复的 `--add-dir`、末尾 `-o … -` 均不变。
- **错误分类与干跑：通过。** `scripts/review_sandbox.py:67` 将输入校验和输入文件操作错误归为 `E_INPUT`、退出 2；找不到 Codex 或启动时抛出 `OSError` 归为 `E_EXEC`、退出 1。子进程成功启动后的退出码原样返回。`--dry-run` 也解析可执行路径，但只打印 argv，不启动子进程、不创建输出文件或父目录。
- **测试与实机证据：自洽。** `run/05` 有 6 条 `ok`，汇总也是 6 项通过。测试覆盖首项替换、三个候选的优先级、全部未命中、缺失时的 `E_EXEC` 和干跑不调用 `subprocess.run`。`run/06` 的首项是绝对路径，我只读复核了它确实是现存文件；`run/07` 的 `[WinError 2]` 来自裸命令对照，不是 r2 失败。mock 适合验证分支，但不能证明真实启动；也没有单测直接让 `subprocess.run` 抛出启动异常。
- **安全边界：**入口未使用 `shell=True`，未读取凭据；prompt 经 stdin 传入，`--add-dir` 默认空，只加入调用者显式指定的目录。需保留一个边界：Windows 可能通过系统 shell 启动 `.cmd`，所以“未设置 `shell=True`”不等于“任意不可信 argv 都安全”。([docs.python.org](https://docs.python.org/3.12/library/subprocess.html))
- **残余分级：**未发现 P0/P1。**P2**：`dispatch/FIX-REVIEW-ENTRY/run/06-dry-run-r2.out:1` 和 `dispatch/FIX-REVIEW-ENTRY/run/07-bare-codex-r2.out:3` 含用户目录或工作区绝对路径；应保留原件供本地核验，仅提交脱敏副本。**P3**：可补一次用 `resolve_codex()` 返回值启动 `--version` 的 Windows 收据，无须发起实际评审。

本次没有跑测试套件、没有改文件、没有写账本。

**不建议督导原样提交；两份日志脱敏后，建议提交 r2。**