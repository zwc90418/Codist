**P0/P1/P2/P3 全清。** 本轮仅做静态复核，未运行测试套件、未修改文件。

1. **P2-1 已关闭。** [dry-run.md:3](/F:/codist/dispatch/DRW-0016/dry-run.md:3) 的 rev3 完整 hash 已恢复为指定的 `32c48592…`；[rev4 段:40](/F:/codist/dispatch/DRW-0016/dry-run.md:40) 正确绑定 `17433b5f…`，没有互相覆盖。独立重算当前机器块，完整 hash 与用户给定值一致。[干跑门禁:365](/F:/codist/src/codist/drawing_relations.py:365) 接受 **revision 或 hash 前缀**，现在两者均满足；它不核验历史段绑定关系。

2. **P3 已关闭。** [§5:105](/F:/codist/drawings/DRW-0016.md:105) 已限定为“这里的类级目标”，符合 [`method is None`:1162](/F:/codist/src/codist/drawing_checks.py:1162) 直接跳过方法检查的逻辑。显式方法目标对既有文件仍走 AST；声明创建但尚不存在的文件另有豁免。

3. **指定落点未回退。**
   - 图级 pin 为 PRD rev31／ARCH rev17；12 个任务的 PRD pin 与 prerequisites 全部对齐。
   - scope 为 22 REQ／23 AC；T01 认领 AC-141，D-08 未列入 `created`，C-01 已删除，C-05 及其证据绑定齐全。
   - T02 的 action/do/expect、X-01、fail、D-04 均覆盖 c1…c6。
   - T07 主体权限边界、T08 同一输入快照限定均保留；§5 明确 DRW-0019 承接去向及 EP-03 不作为 M6 收口证据。

4. **`amend` 静态推理：除已知时钟阻塞，未发现其他明确拒绝项。** rev3 已注册，`--of 3` 正确；范围仅新增 AC-141、无移出项；12 个任务 ID 不变，账本未见任务冻结事件或 M6／本图收口事实。裸 `amend` 仍因 [_full_findings:1267](/F:/codist/src/codist/drawing.py:1267) 未传 `now`，触发 [授权时钟检查:945](/F:/codist/src/codist/arch_impact.py:945)。注册时仍须按既有方案注入真实当前时钟；本结论不等同于已执行 full/strict 并通过。