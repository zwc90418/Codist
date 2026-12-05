`propose(continue)`：DRW-0024 rev1 已激活，但 T01 尚未成为 `current_task`。两次运行 `py -m codist.next --json` 均退出 0，返回的是 `激活候选 DRW-0024/T01`，不是 `派工 DRW-0024/T01`。

已将证据写入 `dispatch/DRW-0024/T01/report.md:1`。未修改源码、Git 或账本；未运行 C-01 至 C-03，也未发起自评审。AC-185/c1、c2 均未交付。

请督导激活 `DRW-0024/T01`，确认该命令返回 `派工 DRW-0024/T01` 后重新派工。

STATUS: propose