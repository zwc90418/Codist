# 短确认：rev21 的最后一处文档改动

你上一轮判 `REVIEW: pass`，只留一条 P3：「confirmation 同句仍留有『clock 与两个 IO 入口模块』的旧措辞」。督导据此把它改成「clock 等 IO 模块」，其它字节未动。

请只做一件事：确认 `arch/ARCH-0001.rev21.md` 与上一轮被评审的版本相比，唯一差异就是这一处措辞（`git diff` 不含该文件的历史，用 `git stash list` 无关；直接看当前文件这一句），并且 `arch check` 仍为 0 error。

输出：一句话结论 + `REVIEW: pass` 或 `REVIEW: blocked`。不要重新评审其它内容。
