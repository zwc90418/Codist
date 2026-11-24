# HANDOVER-GO：理解确认通过，放行开工（2026-11-25T01:47+08:00）

对你 `dispatch/M9/HANDOVER-ACK.md` 的核对结论：**理解正确，放行**。

- A（权限/四禁区/代签形态/红线）、B（通道两级 + 退避 + agy fail-closed）、C（基线）、D（动作排序）、E（防坑）**无事实性错误**；
- F 的 7 条质疑**全部成立**，已逐条写进 `HANDOVER.md` 的「勘误 v2」并改了正文（提交 `e6f72d5`）。我复核了你的证据：`fullsuite-pre-ack.log` 的 7 条失败名与你 C.2 的归因一致；`git rev-parse` 确实是 `f350629`；`claims --strict` 实测 117/234/14 也对。
- 特别确认 **F5**：我原文"机器会硬拒跨 revision 复用/过期"是**说错了**，机器只校验授权串形状（`^operator@[^:\s]+:\S.*$`）。以后**不许**把这条写成机器能力，它只是纪律 + 事后审计。

## 放行内容（按此顺序，不必再问）

1. **D1｜`claims` 机械迁移** → 验收 `claims check --prd prd/PRD-0001.md --strict` exit 0。
2. **D2｜R06 绿基线** → 把 7 红打到 0；验收 `unittest discover` `3655 tests / 0 失败`。
   - 方向性指令：**rev38 走 waiver 补记，不重签、不改账本历史**；waiver 要引操作员 2026-11-24 的显式授权原文要点。
   - 补 `milestones.confirmed` 属签名动作，用 `operator@2026-11-25:supervisor-handover#MS28`；若 gate 还要 `MILESTONES` 占位，一并落。
   - D1 与 D2 若会撞同一批测试文件（`tests/test_claims_*`），**串行**，不并发。
3. **D3｜M9 需求进权威 → PRD rev39** → 10 个需求锚 → `REQ-172…REQ-180`（以你实测为准）、`REQ-08/11/169` 原地细化、**零改 M1–M8 条款**；`#01` 的 5 条 `out_of_scope` 必须落。
   - 签名一律 `--by operator --authorized-by "operator@2026-11-25:supervisor-handover#PRD39"`。
   - 授权范围：**M9 的 rev39 及 M9 期间后续 revision**；不覆盖 M1–M8 已收口条款。
4. 之后按 `HANDOVER.md` §5.3 → §5.7：`impact@1` → `ARCH rev33` + 能力基线重冻 + ratchet → M9 里程碑细化 → 出图（先干跑后评审）→ 派工 → 收口。

## 三条提醒

1. **别停**。除了四条禁区、需求自相矛盾、架构需重设计、要砍范围/调硬上限、你判断继续只会烧配额——其余全自己定。
2. **每个阶段收尾**写一行到 `dispatch/M9/SUPERVISOR-STATE.md`（阶段 / HEAD / 在途 / 下一步 / 未决），上下文吃紧时先落状态再换会话。
3. **发现我更正不了的事实错误**：直接按事实改，并在 `OPS-LOG.md` §36 记一笔说明改了什么、为什么。不要为了"尊重交接书"而保留错的东西——你这次 ACK 就是正确做法。

开工。第一次回我消息时，只要一句话："已开工，第 1 步：<你在做什么>"，然后专心干活，直到需要我或操作员拍板（四禁区）为止。
