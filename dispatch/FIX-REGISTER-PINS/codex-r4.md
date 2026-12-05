r3 P1-A 的 ARCH 差集路径已修复；P1-B 尚不能关闭。静态复核发现以下 3 条 P1。

P1（必须修）

- [src/codist/review_checks.py:295](F:/codist/src/codist/review_checks.py:295) — 无事件回退仍允许生产注册门接受投影补造的上游。
  evidence: helper 第 192 行先按 `artifact_id` 过滤，因此回退条件实际是“该 `(kind,id)` 无事件”，不是“该 kind 无事件”。账本已有 `PRD-0001`，仅为 `PRD-0002` 添加一致的投影、快照及 pin，仍进入旧分支并通过。完全缺失账本目录时，`verified_events()` 也返回空表，继续回退。
  fix: 注册门必须要求每个上游具有对应注册事件；夹具兼容不能自动成为生产放行条件。若既有约束无法同时满足，应报告约束冲突，不能以缺事件推定兼容模式。

- [src/codist/review_model.py:185](F:/codist/src/codist/review_model.py:185) — r3 指出的伪“上一版”路径仍未修复。
  evidence: `_registered_revisions()` 仍调用 `review_store.registered_revisions()`，后者第 991 行取投影与事件并集。无注册事件、仅投影登记 rev1 时，评审 rev2 会得到 `previous_revisions=[1]`，并在第 336 行判为 `delta`，绕过首版必须 `baseline` 的约束。
  fix: 评审轴使用经冲突检查的事件版本集合；补“仅投影存在上一版”的轴判定用例。当前文件白名单不允许修改该入口时，应明确列为阻塞项。

- [src/codist/review_checks.py:348](F:/codist/src/codist/review_checks.py:348) — 新 helper 未覆盖被评制品自身，冲突注册事件仍可通过通用输入绑定。
  evidence: `_check_artifact_content()` 直接调用 `registered_content_hash()`；其底层 `_ledger_registrations()` 第 552 行仍然 last-wins。具体反例：PRD 同一 revision 有 H1、H2 两条事件，投影和快照对应 H2，报告绑定 H2 字节；PRD 的必需 pins 为 `[]`，因此不会经过新 helper，`bind_inputs()` 的内容检查可接受矛盾事实。
  fix: 被评制品自身也必须经过统一的事件冲突检查；补上述 PRD 空上游场景，断言绑定失败。

P0（阻断）、P2（应修）、P3（可选）：无新增。

复核认可项：

- 新 helper 确实允许同 rev、同 hash 幂等去重，拒绝不同 hash、bool revision 和非法 hash。实际抛出的账本读取、链验证异常会转成拒绝；**账本目录不存在不属于该异常路径**。
- t1e 包含拒绝、无新增事件、无 rev2 快照断言；t4d 覆盖同一 PRD 已有 rev19、伪造 rev20 的具体反例。
- 四处接线仍统一使用 `gates`；必需 pins 来自本次机器块；legacy 在延迟读盘前返回。空 scope、显式 pin 删除、P2 owner/due、图纸绑定及里程碑前置态处理未见新增问题。

全程只读，未跑测试、未执行 Git、未改文件；未比较历史基线，不能证明 t1–t7 或禁止修改的制品此前未变。

总判：`fail`；**P0=0，P1=3，P2=0**。