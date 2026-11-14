# DRW-0019 干跑记录（rev1）

本记录绑定 **rev1** 与 `drawing_hash` 前 8 位 **`2f17b432`**
（全值 `2f17b43241e55117da32896fe19bd592ca059fe8325c5608c2d45070952ee2b1`）。
干跑是注册前的静态自检：解析机器块、跑 `--stage list`、逐项核对 pin / scope / 认领与
`@7` 形式判据；它不执行任何 case，也不把施工前应红的测试当通过。

## 干跑口径

1. `py -m codist.drawing check drawings/DRW-0019.md --stage list` 必须 pass（本记录写完后复跑）。
2. pin 只取注册事实：PRD-0001 rev31（`f90f4a5e…`）与 ARCH-0001 rev17（`aa524085…`）。
3. 12 条 AC 各由唯一任务整条认领；只有 AC-27/AC-28 是 `cases` 型，其 8 个 case 全部在 T02
   的 `expect` 里点名。
4. 每个任务都有 red→green 成对步骤；red 是 `-m unittest` 真测试，wiring 负例都带
   `DRAWING_CODES` 闭集里的 `error_code`。
5. 交付物按 `infrastructure{owner,reason}` 登记；新建 `src/`、`tests/` 路径由 `created` 覆盖。
6. 不执行写操作；注册由 `drawing check --stage full` 完成。若被 `E_IMPACT_HOLD` 挡住，
   按合同停在那里，不改 grant、不改影响面记录。

## 缺口与处置

1. 12 条 AC 的实现全不存在（`codist.findings`、`codist.rules`、`tests/test_review_channel.py`、
   `tests/test_review_closure.py` 等），green 步骤现在会失败。
2. `review_channel` 与 DRW-0016 T12 是同一个文件，两图各认领不同符号（`argue_event` 对
   `probe`/`backoff`/`reuse`），没有文件级互斥声明。
3. AC-40 / AC-43 / AC-46 / AC-47 是 manual AC；本图只交机器半，人工记录要督导在 M6
   收口前填。
4. 本图模块含 `review_channel`，落在 PRD rev31 / ARCH rev17 的 minor 影响面里；operator
   授权 `GRANT-M5C-M6-2026-11-12` 的 `scope.drawings` 只有 `DRW-0016`。
5. `plan --check` 现有运行码 `E_PROGRESS_STALE` 不在 `DRAWING_CODES` 闭集；wiring 负例
   必须绑已登记码。
6. 首次注册还缺占位、本干跑记录与 full 阶段的确认签名。

| 编号 | 处置 |
|---|---|
| 1 | 已登记：每个任务保留 red 步骤并在 `report.md` 写明施工轮转绿；本图不声称任何 case 已通过 |
| 2 | 已登记：施工顺序约定“谁先建谁写文件，后建者只改自己符号区段”，两图都不独占整文件；写进图 §5 与收据 |
| 3 | 已登记：`dispatch/M6/manual.jsonl` 四条记录由 T03 `created`，状态标为 unverified；`by`/`at`/`evidence` 留督导填，本图不代填 |
| 4 | 已登记：按合同停在 `E_IMPACT_HOLD`，交 `dispatch/DRW-0019/grant-draft.json` 与一条 propose(repair)，不绕过 |
| 5 | 已登记：负例改绑已登记的 `E_DOC_BOM`（报告输入的编码拒绝），`E_PROGRESS_STALE` 未登记写进 report 的未证明事项，不新增码 |
| 6 | 已处置：占位 `reviews/DRW-0019.rev1.placeholder.json` 与本记录已写；confirmation 由生成脚本按当前内容 hash 写入 |

## 结果

- `--stage list`：见 `dispatch/DRW-0019/gates.log` 与 `receipt.md` 的逐条命令与退出码。
- 未执行任何 case；red 探针保持失败是预期，不是缺口。

## rev2 干跑（自评审 r1 后，2026-11-12）

绑定 **rev2** 与 `drawing_hash` 前 8 位 **`9bb5fdb7`**
（全值 `9bb5fdb74fbb207c56609f7b2c14c8c88c948618b2ae53fe1e98c93438606a93`）。
rev2 只修 r1 的 P2/P3，不动 scope / milestone / 任务 id / 依赖拓扑：

- 新增 EP-16 / W-16 与 C-14（red）/ C-15（green），补 AC-42 “合法编码但内容过期必须拒”；
- C-04 / C-10 的 green 引用改到 EP-14 / EP-15；
- 新增 D-12 `skills/`，五片 skill + router 分别进 `created` / `modified`；
- `dispatch/M6/manual.jsonl` 进 T03 `created`，统一写 `status=open`（即未验证）；
- §4 补码语义合同，§6 逐条写 r1 处置；收口接缝在 D-06 与 §6 写明。

rev2 的注册门禁与事件见 `gates.log` #8 起。rev1 的事件与 `reviews/DRW-0019.rev1.placeholder.json`
保留，不被 rev2 覆盖。

## rev3 干跑（自评审 r2 后，2026-11-12）

绑定 **rev3** 与 `drawing_hash` 前 8 位 **`4216a19c`**
（全值 `4216a19c7d3aef2e886d8ccbcc3c7d2cb48fd3abf28cf797dd5e4558f08ea725`）。
rev3 只修 r2 的两条声明形状与收口接缝，不动 scope / milestone / 任务 id / AC：

- 从 T03 `created` 移除 `dispatch/M6/manual.jsonl`（证据不冒充实现创建，避开 `forbidden`）；
- 删除 `modified`，五片 skill + router 改走 `created`（五份新建；出图片复用既有
  `skills/codist-drawing/SKILL.md`）；
- T01/D-06 补接缝测试合同：调真实 `closure.run_cases` + 注入假下游执行器；
- r2 的负例码残留写进 `report.md` 的未证明事项，不新增码、不把判据改弱。

rev1 / rev2 的事件与占位都保留。

## rev4 干跑（2026-11-14）

本稿 **rev4** 的完整干跑记录在 `dispatch/DRW-0019/rev4/dry-run.md`，绑定 `drawing_hash`
前 8 位 **`6ad86773`**（全值 `6ad867735236f3cdfc03efefc25f201e8b5aa1ed2db272af8b8d7dec091b5272`）。rev4 只改入口 / 接线 / 步骤：
入口 16 → 7、接线/负例 16 → 8，`invoke` / `e2e.cmd` / `negative.cmd` 的 `-m unittest`
计数为 0。上面 1–6 号缺口按 rev4 口径重述如下（不覆盖 rev1 的原始处置）：

| 编号 | 处置 |
|---|---|
| 1 | 已登记（rev4）：12 条 AC 仍未实现，red 探针保持失败；本图不声称任何 case 已通过 |
| 2 | 已登记（rev4）：`review_channel` 仍与 DRW-0016 T12 同文件，本图只认领 `probe`/`backoff`/`reuse`，不改 `argue_event` |
| 3 | 已登记（rev4）：AC-40/43/46/47 是 manual，本图不挂入口；人工记录仍由督导在 M6 收口前填 |
| 4 | 已登记（rev4）：`E_IMPACT_HOLD` 预期仍在，注册按 `amend --no-strict` 的既有口径；不绕过 grant |
| 5 | 已登记（rev4）：负例按已登记码绑定，`E_PROGRESS_STALE`/`E_SKILL_DRIFT`/`E_RULE_STALE` 未登记写进 report，不新造码 |
| 6 | 已登记（rev4）：占位已落 `reviews/DRW-0019.rev4.placeholder.json`，注册由 `amend --of 3` 完成 |
