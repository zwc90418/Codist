DRW-0009 rev3 本轮收口完成，[报告](F:/codist/dispatch/A2-DRW-0009/report.md:1) 已标记 `STATUS: done`，`blocked.md` 已删除。

- [干跑记录](F:/codist/dispatch/DRW-0009/dry-run.md:29) 仅追加 rev3，rev1/rev2 字节未变。两步干跑和两条接线负例均符合预期；[只读门禁](F:/codist/dispatch/A2-DRW-0009/run/01-check-list.out:1) 退出 `2`，只剩允许保留的 `E_PLACEHOLDER_MISSING`。
- AC-86 的[定向测试](F:/codist/dispatch/A2-DRW-0009/run/02-target-tests.out:1) 共 5 项通过。骨架补齐后在临时根真实注册，新增一条 `drawing.validated`；删掉 T02 的依赖后，正式入口报 `E_ENTRY_UNREACHABLE`，不写事件或注册产物。

图纸字节和验收语义未变。未给仓库图纸签字或注册，未发起评审、跑全量测试或操作 Git。