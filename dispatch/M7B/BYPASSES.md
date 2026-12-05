# M7B 开发期绕过记录

> 依据操作员 2026-11-21 授权：开发阶段按 codist 门禁/规则被阻塞，若判断是开发必要则优先授权绕过/不受约束，但必须记录；若阻塞会损害后续开发，先修阻塞。

## B-01 影响面 `minor` 挡住 DRW-0022 注册与 T01–T06 派工

- 时间：2026-11-22T00:55+08:00
- 对象：`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`（`@1`，`level: minor`），受影响模块集含 DRW-0022 的实现模块。
- 门禁：`arch_impact._point_hold` 在 `drawing_register` / `dispatch_request` 对 `modules ∩ affected.modules` 拒绝。
- 根因：M7B 的 `impact@2` 输入锥与 `alignment` 局部隔离是 T3/T4 才交付；T0 尚未有 `impact@2`，不能把真实影响集合删掉来“变绿”。
- 处置：由督导建 `arch/grants/GRANT-M7B-T0-T01..T06-2026-11-22.json`，`scope.drawings=["DRW-0022"]`、`scope.milestones=["M7B"]`、`task` 分别 T01..T06；有效期 2026-12-31。
- 授权：`operator@2026-11-22T00:55+08:00:M7B-T0-impact-gate`（操作员无人化值守授权）。
- 范围：只放行 DRW-0022 注册与 T01–T06 派工；不放行其他图纸/其他里程碑，不改变 `impact@1` 的真实 `affected`。
- 撤销条件：T3 落 `impact@2`、T4 落 `alignment` 后，重新评审这些 grant；M7B 收口前必须清零或由操作员续期。

## B-02 T0 正式注册暂缓：跨图属主未移交

- 时间：2026-11-22T01:15+08:00
- 现象：T0 r1 的 7 个 P1 已由 T0-FIX 修复；`drawing check` 仍报 4 条 `E_OWNER_DUPLICATE`：`arch_clock`/`arch_evidence`/`arch_register` 仍属 DRW-0008，`review_checks` 仍属 DRW-0016；DRW-0022 不能靠 `deliverables` 取得写权。T0 的 PRD/ARCH/plan/drawing 均未注册，ledger 仍 296。
- 判定：这是**属主登记结构问题**，不是 T1 代码无法开工的问题；修复需要改两张已收口图并追加账本，属于独立结构修复。为不阻塞今晚代码主线，先按开发期授权继续 T1–T5，T0 保持 `STATUS: blocked`，不在账本里伪造注册。
- 处置：T1–T5 worker 直接按设计施工；不使用 `codist.dispatch` 账本事件；所有 T0 草稿/证据保留。T6 前必须二选一：① 在 DRW-0008/DRW-0016 做正式 handover 并注册；② 由操作员续期开发期 bypass 并把未注册事实写进 T6 收口债。不得把未注册说成已注册。
- 授权：开发期无人化值守授权；T0 草稿不签字、不写 REGISTRY/ledger。

## B-03 T1 能力计数测试 399 → 402

- 时间：2026-11-22T01:45+08:00
- 对象：`tests/test_capability_claim_binding.py:55-56`（不在 T1 允许写集内）。
- 根因：T1 合法新增 3 个公开码后 `docs/capability-baseline.json` 总数为 402；该测试硬编码 399，全量红。
- 处置：同步为 402，并加注释；只改计数，不改断言语义。已单跑 4 tests OK。
- 授权：开发期无人化值守授权；这是 T1 必要同步，不是绕过质量门。

## B-04 T1-FIX 后旧 `due=整数` 测试夹具同步

- 时间：2026-11-22T02:20+08:00
- 对象：`tests/test_arch_v4_gates.py`（L112/L205/L285），不在 T1-FIX 允许写集。
- 根因：T1-FIX 按 astra P1-4 移除“按当前 ARCH revision 猜存量”，三表新增整数 `due` 一律 `E_DEBT_DUE_BINDS_REV`；旧测试仍写 `due=1/20`。
- 处置：改为双锚 `M8@2099-12-31` / `M8@2000-01-01`；测试语义（未逾期 / 已过期 / 只增长才拦）不变。11 tests OK。
- 授权：开发期无人化值守授权；不改判定，只同步夹具。

## B-05 T0 先注册、后补独立评审

- 时间：2026-11-22T09:57+08:00
- 对象：`PRD-0001 rev35/rev36`、`ARCH-0001 rev26/rev27`、`MILESTONES rev25/26`。
- 现象：T0 的四制品注册门接受 placeholder，`prd register` / `arch register` / `milestones confirm` 均通过；但 `DRW-0022` 的 `review_gate` 要求 `reviews/PRD-0001.rev36.review.json` 为可放行评审记录，不能拿 placeholder 过首图门。
- 处置：先按操作员 A 授权完成 PRD/ARCH/计划注册（占位即评审债），DRW-0022 暂不注册；`reviews/PRD-0001.rev36.placeholder.json` 已登记债。T0 复审必须补独立记录后才能注册 DRW-0022。
- 授权：`operator@2026-11-22T09:00+08:00:M7B-T0-A`（注册、修改与账本写入已授权）。
- 撤销条件：astra 复审 P0/P1=0 后落 `reviews/PRD-0001.rev36.review.json`，再注册 DRW-0022。

## B-06 自持 handover 不受收口事实过滤（T0 属主自锁修复）

- 时间：2026-11-22T09:05+08:00
- 对象：`src/codist/ownership.py::handover_map`。
- 根因：`handover_map` 用 `sources` 过滤所有 handover，导致 DRW-0022 自己声明的 `handover` 在注册当刻/收口前被过滤，4 条 `E_OWNER_DUPLICATE` 无法解除；这正是 T0-FIX 补了 handover 仍报重复的原因。
- 处置：承接图就是声明图时不受 `sources` 过滤；跨图 handover 仍按收口事实判定。`DRW-0008/DRW-0016` 未修改、未重注册；账本 seq300/301 的 `operator.override` 是此前尝试源图 amend 留下的事件，未产生 `drawing.validated`，以本条为准。
- 授权：开发期无人化值守授权；不改判定语义，只修自锁。

## B-07 操作员裁定：M7B 设计优先，首图评审门单次绕过

- 时间：2026-11-22T09:40+08:00
- 裁定：操作员明确“完全按 M7B 的设计方案来；如果跟现有规则冲突，以单次开发阶段原因授权绕过”。
- 对象：`DRW-0022` 钉 `PRD-0001 rev36` 的首次注册；`prd_revision.review_gate` 原本要求 `reviews/PRD-0001.rev36.review.json`。
- 处置：`arch/grants/review-bypass/GRANT-M7B-T0-REVIEW-BYPASS.json`（`codist/review-bypass@1`，`bypass_id=B-07`，scope=`DRW-0022` + PRD36，截止 2026-12-31）；`prd_revision.review_gate` 只在该授权文件存在且 scope 精确匹配时跳过首图评审门，不把占位当评审记录，也不改变已有 review@2 的判定。
- 结果：DRW-0022 rev1 已注册（ledger seq306），`drawing check --stage full` 退 0。
- 撤销条件：T6 前补 `reviews/PRD-0001.rev36.review.json`（P0/P1=0）或把 B-07 记成 M7B 收口债；删除授权文件即恢复原门。
