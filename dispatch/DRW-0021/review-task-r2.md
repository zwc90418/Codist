# DRW-0021 rev1 复审（第二轮）

第一轮评审（`dispatch/DRW-0021/codex-r1.md`）判 fail（P0=0 P1=4 P2=6 P3=1）。本轮只改图纸，
逐条请复审：是否真的修掉了，以及有没有引入新的合同矛盾。**只读：不要跑测试、不要写文件。**

## 第一轮的处置（都已落进 `drawings/DRW-0021.md`）

- **P1-1（W-03/W-06 负例绑错码）**：不再把 AC 点名的 `E_STAGE_SKIP` / `E_DRAWING_NOT_ACTIVE`
  伪装成别的码。W-03 改成 `Lifecycle.test_c4` + `E_REVIEW_RECORD_STALE`；W-06 改成
  `codist.dispatch activate --drawing …`（缺 `--revision`）+ `E_FIELD_MISSING`；AC 原义保留在
  `expected`，新码未登记写进 §7.1。
- **P1-2（激活事件登记排到后继任务）**：`drawing.activated` 的闭集/能力表登记从 T06 搬进 **T03**
  （D-05 `ledger_core.py`，EP-09 的 `created_by` 也改成 T03）；T06 只做回归。
- **P1-3（漏 `ledger_shapes` 形状表）**：T03 新增 D-06 `src/codist/ledger_shapes.py` 交付物；
  该模块不在 ARCH rev18 的模块表里，图不声明它，只登记交付归宿（§6 已写明）。
- **P1-4（deferred 带「实际组」）**：T01 的 D-02 拆开两种 payload：`started` 带组 id/effort/
  config_digest/prompt_sha256；`deferred` 只有派发身份 + `tried_groups` + `reason`。
- **P2-1（W-11 码与字段名）**：改绑 `E_LEDGER_SCHEMA`，字段写 `drawing.rev`。
- **P2-2（W-01/W-13/W-14 负例）**：W-13 改成非督导 `activate`（与 W-05 同 `to`，共用命令）；
  W-14 改成「只有旧版激活时派新版本」；W-01 的 `negative_case` 改成「配置内错序」。
- **P2-3（教学门首次基线）**：T05 D-01 与 X-01 显式区分首次（M7 用冷启动复跑作基线）与后续
  （与上轮撞墙计数对比）。
- **P2-4（T02 接缝）**：D-02 明确 Submit 类内另补三条不占 case 编号的接缝测试：review type 不匹配、
  缺收据、config 摘要与 `dispatch.requested` 不一致。
- **P2-5（与 REQ-19 同一实现）**：T01 D-01 与 `must_not[0]` 写清 `channel_probe` 是唯一探针实现、
  `review_channel` 只做调用适配且本图不改它的符号。
- **P2-6（T06 X-02 绑错证据）**：X-02 改绑 C-10（Regression 类），C-09 只回归既有账本 schema。
- **P3-1（模块数 10→9）**：正文改成 9 个模块，并说明 `review_checks` / `ledger_shapes` 只被消费或
  只登记交付归宿，不声明为模块。

## 仍然存在的上游阻塞（不是本图能改的，别当新 finding）

`drawing check` 的 11 条 block finding 全部来自三处**本 worker 无写权**的路径，已写进 §7 与
`blocked.md`：`reviews/DRW-0021.rev1.placeholder.json` 缺失、`arch/impacts/…rev32__…rev18.json`
缺失、`prd_revision.review_gate` 读不了 `@2` 形状的 `reviews/PRD-0001.rev32.review.json`。

## 请回答

1. 上面 11 条处置是否逐条成立；有没有「改了字面、判据没落地」的。
2. 改动是否引入新的矛盾：T03 现在同时交付 `activation` + `ledger_core` + `ledger_shapes`，
   T06 只做回归与 doctor/docs，`EP-09` 由 T03 创建、T06 执行——顺序、creator、wiring 是否自洽。
3. 6 条 REQ / 6 条 AC / 36 个 case 的覆盖是否仍然完整（T06 的回归锚是否仍只点名 AC-170/175）。
4. 输出格式同第一轮：`P? | 位置 | 问题 | 为什么违反合同 | 建议改法`，最后一行给结论与计数。
