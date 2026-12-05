r4 P1-3 可关闭；P1-1 仅部分修复；P1-2 可列为本任务白名单外观察项，不等于缺陷已修复。

P1（必须修）

- [src/codist/review_checks.py:322](F:/codist/src/codist/review_checks.py:322) — 整类无事件时，真实注册门仍接受纯投影上游，不能仅凭夹具兼容理由关闭。
  evidence: `_check_claimed_binding` 第 1726 行直接调用 `_check_pins`。没有任何 `prd.registered` 时，一致的 PRD 投影、快照和报告 pin 仍可通过第 325–354 行；缺失账本也会得到空事件集。代码没有独立的兼容边界，无法区分离线夹具与缺失注册事实的生产根。t4e 只覆盖“同类已有其他 id 事件”。
  fix: 在白名单内给 `_check_pins` 增加明确的事件必需参数，由 `_check_claimed_binding` 在 `required_pins is not None` 的本次注册路径启用；判定仍集中于该函数。保留历史输入绑定及未传显式 pins 的兼容调用，因而无需修改 c2/c3/c4/c12。新增“整类无事件、仅投影快照”的真实注册入口反例，断言拒绝且不新增事件、快照。

观察（白名单外）

- [src/codist/review_model.py:185](F:/codist/src/codist/review_model.py:185) — 评审轴仍可能把投影中的版本当作真实上一版。
  evidence: `registered_revisions()` 第 991 行仍取投影与事件并集；仅投影登记 rev1 时，rev2 的 `previous_revisions=[1]`，第 336 行据此选择 `delta`。该入口与本任务已修的 ARCH 注册差集不同，且不在文件白名单内。
  fix: 单独登记评审轴修复任务，授权修改 `review_model.py` 或相关读取面，增加纯投影上一版反例。本轮按范围外遗留跟踪，不计本任务 P1，也不将其技术严重性降为 P3。

P0（阻断）、P2（应修）、P3（可选）：无新增。

静态确认：被评制品自身已调用冲突检查，t4f 覆盖空 pins 的冲突反例；统一 `gates`、本次机器块 pins、legacy 延迟读取、空 scope、显式 pin 删除、P2 owner/due 和里程碑未注册版本跳过计划绑定，未见新增问题。

全程只读，未跑测试、未操作 Git、未改文件；未比较历史基线，不能证明 t1–t7 断言及禁止修改对象此前未变。

总判：`fail`；**P0=0，P1=1，P2=0**。