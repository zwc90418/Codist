STATUS: done

- 阶段：4 / M1 施工图纸（`codist/drawing@7`）；最后命令 `codist drawing check drawings/DRW-0001.md` → **0**（rev4，ledger seq8）。下一步：`codist next` 已进入 dispatch 阶段；派工不在本轮范围，未声称“已具备开工条件”。
- 图纸已注册：`drawings/REGISTRY.json` 有 DRW-0001 rev1–rev4 四条；当前 rev4 `6306d928...`。任务 7 / 步骤 30 / AC 13 / case 26 / 交付物 25。
- 门禁调用 11 次（1 次失败仅留错误码注释，10 次有补录行），非零 2：rev1 list（`E_CHECKLIST_DANGLING`、`E_TRACE_REQ_UNCOVERED`、`E_TRACE_AC_UNCOVERED`、`E_WIRING_DANGLING`、`E_CONSUME_OUTSIDE_DEPENDENCY`、`E_AC_UNREACHABLE`）与 rev3 list（`E_DECISION_REOPENED`，恢复 DEC-02 后通过）。首轮失败原始输出未留存，条数未逐条计。
- 自评审 3 轮：r1 P0/P1/P2 = 0/6/6；r2 = 0/5/7；r3 = 0/3/7。rev4 修掉 W-05/W-11 的文案 P2；剩余 3 条 P1 是 @7/skill 合同缺口——red 必须点名并走到真实边，无法表达“测试先失败”的 red；wiring 负例只靠命令文本，无法静态证明触达内部边；skill 称 full 会跑证据命令但实际不跑。已在 T01/DEC-02 与评审报告登记，不冒充修复。
- 与 skill 有关：①@7 red 的真实边要求与“先写能红的测试”冲突且教程未讲；②`resolution_by` 首次触达顺序、`tech` 子集、`triggers` 闭集没有在阶段 4 教程里讲；③task 级 `scope.modules/path_prefix` 不在 @7 字段闭集；④`full` 不执行证据命令；⑤派工提示里的 `codist drawing register` 子命令不存在（skill 本身只列 check）；⑥checklist 的 `REF_TOKEN` 只认两位编号，`AC-101/106/107/108` 会被误判悬空。
- 未证明：沙箱没有 `src/`/`tests/`，未执行任何 steps 命令；无 operator 亲签、无独立无上下文干跑、无正式 review.json（占位是债务）；插件入口 `plugins\codist\bin\codist.cmd` 不写 `run/gates.log`，日志里的调用行是出图后补录并标明来源。
