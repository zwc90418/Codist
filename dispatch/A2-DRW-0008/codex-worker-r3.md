**rev5 草稿已写入，登记仍阻塞。** 图纸已迁至 `codist/drawing@7`，重钉 PRD rev33 和 ARCH rev20，保留 REQ-82..85 / AC-101..104。接线改用本轮实测路径，并撤下已移交的 `drawing` 模块声明。[DRW-0008.md](F:/codist/drawings/DRW-0008.md:5)

十条分句复跑结果为 **9 closed / 1 open**。真实 ARCH CLI 仍以 `block` 和 `root` 调用证据检查器，AC-104.3 继续挂 `G-3`（`supervisor` / `M3`）。14 条定向命令均符合预期退出码，PRD 指定的 ARCH 注册整模块回归留待督导执行。[审计矩阵](F:/codist/dispatch/A2-DRW-0008/run/03-audit-matrix.out:28) · [收据](F:/codist/dispatch/A2-DRW-0008/receipt.md:16)

`--stage list` **退出 2**。督导需更新正式干跑记录、处置 major hold，并补 rev5 评审占位或记录。[第三轮报告](F:/codist/dispatch/A2-DRW-0008/report-r3.md:1) · [校验输出](F:/codist/dispatch/A2-DRW-0008/run/10-r3-check-list.out:1)