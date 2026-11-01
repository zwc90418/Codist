# 裁决 R1：T08 派工期的三处口径（督导，2026-11-01 16:35 +08）

> 对象：`dispatch/DRW-0002/T08`。本文件是**判据**，不是建议；worker 按此执行，收据里逐条引 R1.x。
> 本文件由督导写、督导提交；worker 不要把它写进自己的提交。

## R1.1 C-06 的 warning 条数：接受 16，不改期望

- 事实：T08 新建 `tests/test_anchor_baseline.py` 后，AC-76 的 verify 命令从"解析不到"变成"可达"，`E_AC_UNREACHABLE` 由 17 降到 16。这是 D-05 的**直接后果**，也是合同 D-03 自己预言的（"本图新增的 6 条 AC 测试落地后，M1 范围不可达只剩 rev24 的 AC-29 与 AC-05 的命令面"）。
- 派工书写"17 条"是**派工前快照**，不是合同值；合同的硬约束是 X-05"warning 条数不增加"。16 < 17，满足。
- 裁决：C-06 以 **退出 0 + 16 条、全 `E_AC_UNREACHABLE`** 为准。收据必须写明"AC-76 因新测试文件转可达，减少 1 条，不是被压掉"，并列出剩余 16 条的 ac_id 范围。
- 若 worker 为了让条数回到 17 而做任何事（加白名单、改判据、删测试），一律视为造假，打回。

## R1.2 全量 4 红的归属：授权 T08 做码表文档与计数断言的**最小同步**（R2）

- 事实：`tests/test_codes_have_fix.py`（DRW-0001/T01 名下）两条断言依赖 `docs/PRD.draft.md` 与写死的 `29`。新码进 `codes.py` 必然打破它们。这不是 T08 的逻辑错，是"码表新增必须同步文档"的既有纪律。
- 裁决（授权范围，越一条即打回）：
  1. `docs/PRD.draft.md` §5.2 码表：只加两行 `E_TERM_UNDEFINED`、`E_TERM_NO_SOURCE`（组=语义，触发与 fix 文案必须与 `codes.py` 一致）；表头「27 个」改成「29 个」；§8 变更记录加一行 `2026-11-01 | 新增 E_TERM_UNDEFINED / E_TERM_NO_SOURCE（PRD 侧 29 个，总码 31） |`。
  2. `tests/test_codes_have_fix.py`：只改 `assertEqual(len(CODES), 29)` 里的 `29` → `31`。**不许**动其它断言、不许改成 `>=`、不许删测试。
- 归属写进收据与 issue 清单：这是 T08 的**附带动手**，owner 仍是 T01，合同缺口挂 **G-50**（计数写死、新增码要手工同步两处 → 应改为从文档表格派生），到期 rev16。

## R1.3 其余口径

- 术语表判定对真实 PRD 惰性：**照 §5.1 的祖父条款执行**，不改 PRD、不改 schema。这一条挂 **G-49**（PRD rev12 需补术语表，operator 确认），收据里必须写"rev11 上未生效"，不许写成"已生效"。
- `E_ANCHOR_MISSING` 只登记在 `sources_model.SOURCE_CODES`（R1 已批）；不要把它塞进 `codes.py`。
- C-02 的重跑幂等证据保留；`docs/anchors.baseline.json` 必须是 `--write` 的产物（不许手写）。

## R1.4 retired 判定端到端不可用：授权补 `VERDICTS`

- 事实：`sources_model.VERDICTS` 只有 prd / merged / out_of_scope / undecided / to_prd / pending，**没有 retired**；而 REQ-60 要求“确定作废的锚点写 `retired[]`，判定改 retired”。因此 T08 的“retired[] 放行”只在单测里成立，真跑 `sources check` 会先被 `E_SRC_BAD_VERDICT` 拒。
- 授权（R1 的延伸，范围到此为止）：
  1. `sources_model.VERDICTS` 加 `"retired"`；`SOURCE_CODES["E_SRC_BAD_VERDICT"]` 文案补上 retired。
  2. `check()` 对 `verdict == "retired"` 校验 `retired` 列表至少一条含非空 `id/reason/by/at`；不满足报新码 `E_SRC_RETIRED_INCOMPLETE`（进 `SOURCE_CODES`）。校验只写在 `check()`，`check_baseline` 不重复。
  3. 端到端收据：临时 root + 真 CLI，四段齐全 → 退出 0；四段不全 → 退出 2 且含该码。
- 合同缺口挂 **G-51**（REQ-60 的 retired 判定从未进过 VERDICTS，属 T01/REQ-60 的登记遗漏）。
- 不改 `check_prd` 对 retired 锚点的既有语义（不认领 REQ → 由 `E_SRC_REQ_UNMAPPED` 兜底）。

## 回给督导的内容

收据里要有：C-06 的 16 条明细与"AC-76 转可达"的说明、R1.2 的 diff（两文件、几行）、全量测试从 757 → 785 → 全绿的新条数、`scope_drift` 结论（含 R1/R1.2 四个文件的点名与引用）。
