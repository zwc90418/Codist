C10-ARCH23 r2 的代码修复已完成，80 项定向测试全部通过。交付状态为 `blocked`，因为独立 astra 复审启动时被 Windows 拒绝访问，待督导在外层会话复审。 [report-r2.md](F:/codist/dispatch/C10-ARCH23/report-r2.md:1)

- `check` 和 `register` 现在按基线来源版本复核授权。过期或撤销会阻断，五条历史 `operator@…` 审批保留兼容。回归测试覆盖了仅改审批引用、父版推进后提交旧候选，以及模块漏登记。
- 移除临时投影后，rev22 按预期退出 `2`。除模块漏登记、导入未归层外，还暴露三条旧归层下的越层导入。rev23 草稿唯一的阻断是缺少 bootstrap grant，正式注册后 `arch check` 应恢复退出 `0`。
- 三个模块分别为 331、476、34 行，均符合上限。`git diff --check` 通过，完整输出已归档到报告所列收据。