**STATUS: blocked。** [DRW-0009](F:/codist/drawings/DRW-0009.md:3) 已迁至 `codist/drawing@7` rev3，重钉 PRD rev33 和 ARCH rev19，未改变验收语义。两步干跑、两条接线负例均符合预期，4 个定向测试通过。

[只读门禁](F:/codist/dispatch/A2-DRW-0009/run/01-check-list.out:1) 退出 `2`。除允许的 `E_PLACEHOLDER_MISSING` 外，还报 `E_DRY_RUN_OPEN`：门禁只认 `dispatch/DRW-0009/dry-run.md`，该文件不在本轮写权限内。请督导将 rev3 的实跑证据追加到该文件后重跑门禁。

AC-86 已验证生成器只读、输出逐字节一致，以及缺依赖被图检查拒绝；**补齐后实际注册成功仍未验证**。退出码和哈希见 [报告](F:/codist/dispatch/A2-DRW-0009/report.md:1)，证据索引见 [收据](F:/codist/dispatch/A2-DRW-0009/receipt.md:1)。未签字、未注册、未写 Git。