r2 的三个具体反例已修复；另发现 **2 条 P1**。以下为静态审查，未运行测试、未使用 Git、未修改文件。

P1（必须修）

- [src/codist/arch_register.py:342](F:/codist/src/codist/arch_register.py:342) — 同一 revision 的冲突事件被静默覆盖，仍可缩小必审差集。  
  evidence: `facts[registered_rev] = registered_hash` 保留最后一个哈希；`review_store._ledger_registrations()` 第 552 行也如此。`verified_events()` 校验链及单条 payload，不检查跨事件版本唯一性。反例：同一 rev1 先后记录 H1（`{REQ-01}`）、H2（`{REQ-01,REQ-02}`），快照及投影对应 H2；提交 rev2 `{REQ-01,REQ-02,REQ-03}` 时，仅覆盖 `REQ-03` 的报告即可通过差集检查，冲突事实未被拒绝。现有 `arch_snapshot` 重建路径反而会拒绝这种冲突。  
  fix: 收集事件时，同 revision 同 hash 可幂等去重，不同 hash 必须抛 `GateInputsUnreadable`；补冲突事件反例，断言拒绝、无新增事件及快照。

- [src/codist/review_store.py:598](F:/codist/src/codist/review_store.py:598) — 通用查询仍允许投影补造注册事实，可放过未注册的上游 pin。  
  evidence: 第 991 行仍取投影与账本版本并集；没有对应事件时，第 598 行继续用投影和快照互证。账本只有 PRD rev19，增加无事件但正文、投影、快照哈希一致的 rev20，再让 ARCH 和报告都钉 rev20：`_check_pins()` 会把它认作最新已注册版本；ARCH 原有 PRD 检查也只核投影和正文，没有补上事件要求。另外，`review_model.previous_revisions()` 第 185 行仍消费该并集，因此其它评审入口仍能得到伪“上一版”。本轮修复只切断了 ARCH 注册差集这一处入口。  
  fix: 注册门及评审轴使用仅由事件确认的版本集合；缺事件时拒绝上游 pin，投影只用于交叉核对。补“投影＋快照一致、无注册事件”的上游拒绝及上一版判定用例。

P0（阻断）、P2（应修）、P3（可选）：本轮无新增。

修复复核结论：

1. **r2 P1 的原反例可关闭。** 新遍历不按 schema 筛选，覆盖无 schema 的 legacy `@2` 和带 snapshot 的 `@3`；上一版选择及快照内容复算均绑定事件哈希。t1d 包含 coverage 拒绝、无事件、无 rev3 快照断言。但冲突事件问题仍须处理。
2. **两条 P2 可关闭。** 显式 `kind` 先判类型；报告坏 pin 被过滤后，合法必需 pin 仍判缺失。`id=[]/{}` 经身份检查拒绝，`rev=True` 经 revision 校验拒绝；未发现“删 pin 就能过”或上述形状继续触发 `TypeError` 的路径。
3. **其余接线成立。** `@2` 统一调用 `gates`；必需 pins 来自本次机器块；legacy 在求值延迟输入前返回。空 scope、路径及快照失败、P0/P1 和 P2 owner/due 检查保留；里程碑未注册版本跳过计划绑定的取舍未变。
4. **验证边界。** 静态未见 PRD 接线回归；未比较历史基线，不能证明 t1–t7 断言或禁止修改的制品此前未变，也不宣称测试通过。

总判：`fail`；**P0=0，P1=2，P2=0**。