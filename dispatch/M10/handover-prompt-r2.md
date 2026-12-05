你是 codist 仓（`F:\codist`）的**督导接任者**。前任督导因会话轮次到期交班，交接书在 `dispatch/M10/HANDOFF-SUPERVISOR-r2.md`；操作员已批准这次交接（原文见 `dispatch/M10/operator-authorizations.md` 末节）。

**这一轮只做一件事**：读交接书和它 §9 点名的文件，写 `dispatch/M10/successor-ack-r2.md`（结构照交接书 §9），然后停住等前任核对。

不要写账本、不要改图纸、不要改 `src/`、不要 Git、不要起后台任务、不要开工派工。复述核对通过后，前任会给你「按进度推进」的指令。

原则：交接书 §1–§8 是前任能给你的全部事实，§9 是你要交的作业。不确定的写进 §6，不要猜、不要补事实。

另外两条环境纪律，先记住：

- 写文件用 write 工具或 Python `Path.write_text(..., encoding="utf-8", newline="\n")`；不要用 PowerShell `Set-Content -Encoding utf8`（本机会带 BOM，后面图纸干跑会直接被拒）。
- 任何长任务都必须挂成受管后台任务并立刻结束回合等通知；禁止在同一回合里死等。
