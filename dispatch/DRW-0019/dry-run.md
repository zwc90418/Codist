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

## rev5 干跑（2026-11-17，补审 5 条 findings 后）

本段绑定 **rev5** 与 `drawing_hash` 前 8 位 **`9deb2cf7`**
（全值 `9deb2cf71b5fceed452bc1ea7c5e9a0d28b15dcb32cca132517376aae1bccebf`）。
干跑在 **`%TEMP%\codist-rev5-dryrun` 的仓库副本**里逐任务逐步骤执行；真仓库不跑
任何会写夹具的命令（C-07/C-08 会写 `tests/fixtures/review-channel/*/reviews/` 与
夹具账本，只在副本里发生）。`{python}` 按当前解释器展开。

### 逐步骤 cmd / exit / 摘要

| 任务 | 步骤 | cmd | 期望 exit | 实际 exit | 一致 | 首行 / 摘要 |
|---|---|---|---|---|---|---|
| T01 | C-01 | `{python} -m unittest tests.review_debt.open_p2.Probe.test_c1_list_open` | 1 | 1 | OK | F |
| T01 | C-02 | `{python} -m unittest tests.test_findings.P2Debt` | 0 | 0 | OK | .......... |
| T01 | C-03 | `{python} -m codist.findings --severity p2 --open` | 0 | 0 | OK | p2 共 0 条（只含未关闭） |
| T01 | C-04 | `{python} -m unittest tests.test_review_policy.ReviewPrompt` | 0 | 0 | OK | .. |
| T01 | C-05 | `{python} -m unittest tests.review_debt.closure_gate.Probe.test_c1_p2_open_rejected` | 1 | 1 | OK | F |
| T01 | C-06 | `{python} -m unittest tests.test_review_closure` | 0 | 0 | OK | ........... |
| T01 | C-07 | `{python} -m codist.closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed` | 0 | 0 | OK | M6 判据：L0 1 REQ / 1 AC；L1 1 任务证据 / 1 AC 证据 |
| T02 | C-01 | `{python} -m unittest tests.review_channel.probe.Probe.test_c1_group_bounds` | 1 | 1 | OK | F |
| T02 | C-02 | `{python} -m unittest tests.test_review_channel.Channel` | 0 | 0 | OK | ..... |
| T02 | C-03 | `{python} -m unittest tests.review_channel.reuse.Probe.test_c1_reuse_digest` | 1 | 1 | OK | F |
| T02 | C-04 | `{python} -m unittest tests.test_review_channel.Reuse` | 0 | 0 | OK | .. |
| T02 | C-05 | `{python} -m unittest tests.review_channel.backoff.Probe.test_c1_retry_after` | 1 | 1 | OK | F |
| T02 | C-06 | `{python} -m unittest tests.test_review_channel.Backoff` | 0 | 0 | OK | .... |
| T02 | C-07 | `{python} -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok` | 0 | 0 | OK | review run: type=drawing … report=drawing.*.report.md |
| T02 | C-08 | `{python} -m codist.review tick --root tests/fixtures/review-channel/retry-due` | 0 | 0 | OK | review tick: … due=1 landed=1 ledger=present |
| T02 | C-09 | `{python} -m unittest tests.test_review_channel.Reuse.test_c3_code_review_via_unified_entry` | 0 | 0 | OK | . |
| T02 | C-10 | `{python} -m unittest tests.test_review_channel.Negatives` | 0 | 0 | OK | .................. |
| T02 | C-11 | `{python} -m unittest tests.test_review_channel.TickEvidence` | 0 | 0 | OK | . |
| T02 | C-12 | `{python} -m unittest tests.review_channel.probe.Probe.test_c2_single_round_wall_budget` | 1 | 1 | OK | F（red：wall 预算尚无执行点） |
| T02 | C-13 | `{python} -m unittest tests.test_review_channel.Budget` | 0 | 0 | OK | ... |
| T03 | C-01 | `{python} -m unittest tests.doctor.rules_check.Probe.test_c1_stale_version` | 1 | 1 | OK | F |
| T03 | C-02 | `{python} -m unittest tests.test_rules_injection.RuleCheck` | 0 | 0 | OK | ......... |
| T03 | C-03 | `{python} -m codist.rules check` | 0 | 0 | OK | 规则块状态: MISSING |
| T03 | C-04 | `{python} -m unittest tests.test_rules_injection.RuleBlock` | 0 | 0 | OK | ............. |
| T03 | C-05 | `{python} -m unittest tests.plan.check.Probe.test_c1_byte_equal` | 1 | 1 | OK | F |
| T03 | C-06 | `{python} -m unittest tests.test_plan_report.ProgressReport` | 0 | 0 | OK | ....... |
| T03 | C-07 | `{python} -m codist.plan --check` | 0 | 2 | **不一致** | E_PROGRESS_STALE: docs\PROGRESS.md 与派生结果不一致 |
| T03 | C-08 | `{python} -m unittest tests.test_plan_report.StaleReport` | 0 | 0 | OK | .... |
| T03 | C-09 | `{python} -m unittest tests.test_plan_report.ReportShape` | 0 | 0 | OK | ..... |
| T03 | C-10 | `{python} -m unittest tests.doctor.skills_check.Probe.test_c1_skill_drift` | 1 | 1 | OK | F |
| T03 | C-11 | `{python} -m unittest tests.test_skills_inventory` | 0 | 0 | OK | 63 tests OK |
| T03 | C-12 | `{python} -m codist.doctor --skills` | 0 | 0 | OK | skills 清单（五片 + 一片路由…） |
| T03 | C-13 | `{python} -m unittest tests.test_skills_inventory.SkillTeaching` | 0 | 0 | OK | ... |

### 缺口与逐条处置

编号在 rev5 内唯一；每条都有落点或明确顺延，没有“已读未处置”：

| 编号 | 缺口 | 处置 |
|---|---|---|
| G-rev5-01 | T02 C-12 以 exit 1 退出：`review_channel.probe` 只校验 `budget` 配置，未执行单轮 900s wall 上限 | 已登记为 F3 的红合同（C-12 + `tests/review_channel/probe.py::test_c2`）；转绿归 T02 修复轮，本图与 `Budget` 都不声称 wall 半边已通过 |
| G-rev5-02 | REQ-19 的 worker 侧重试预算「3 次 / 累计 90 分钟」不在本图 | 顺延到 M7 的 DRW-0020/DRW-0021；交接条件见 §7（同一配置、同一 `RETRY_AFTER`、同一返回结构，不复制常量），本图不写 M7 实现 |
| G-rev5-03 | T03 C-07 `plan --check` exit 2（`E_PROGRESS_STALE`）：仓库 `docs/PROGRESS.md` 落后于派生结果 | 属仓库状态，不是 AC-42 产品失败：C-06 已证逐字节可复现，副本里 `plan --write` 后 `plan --check` 退出 0；本 worker 写集不含 `docs/`，不手改；督导在 rev5 注册后跑 `plan --write` 再以 C-07 收据收口 |
| G-rev5-04 | T02 C-09 的 `--type code` 依赖 T07 的统一入口支持 `code`（PRD rev33 REQ-127） | 本轮实测支持（C-09 exit 0、C-04 两轮摘要相同）；若后续回归，停住并由 DRW-0016 repair，本图不代改 `review.py` |
| G-rev5-05 | F1 只改了 `skills/codist-prd/SKILL.md`；评审片 / 督导片的同款措辞未改 | 本图允许写集只含 prd 片；教学合同已由 prd 片承载、C-13 对照进证据；review/supervisor 措辞顺延到 M7 的 skill 整理，不冒充已改 |
| G-rev5-06 | C-08 的 CLI 仍以仓库相对路径 `tests/fixtures/review-channel/retry-due` 为 root；单独复跑会写夹具 | 证据只在副本根执行（本段即 `%TEMP%` 副本）；“请求确实新增 + 第二次幂等”由 C-11 的独立副本断言，不以 C-08 的 exit 0 冒充 |
| G-rev5-07 | C-07/C-09 会在被评 root 的 `reviews/` 下落报告（副本里发生） | 真仓库不跑这两条；副本执行后只读摘要，不把副本产物回写仓库 |

### 结论

- 33 条步骤中 **32 条** 的 exit 与图内期望一致：**9 条 red** 按设计 exit 1，
  **23 条 green** exit 0；另 1 条 green（T03 C-07）exit 2，见下条。
- 唯一不一致是 G-rev5-03 的仓库状态（T03 C-07 `E_PROGRESS_STALE`）；已在上面给出
  可执行处置，不手改 `docs/`、不改判据。
- “red 按设计 exit 1”只表示红合同成立、失败原因与断言一致，**不表示该能力已实现**；
  C-12 的 wall 预算仍未转绿。
- 干跑没有向真仓库写任何夹具 / 账本 / `docs/PROGRESS.md`；所有写操作发生在
  `%TEMP%\codist-rev5-dryrun` 副本内。
- 本段绑定 rev5 与 `drawing_hash` 前 8 位 `9deb2cf7`；若图纸再改，本段必须重跑。
