# DRW-0001 图级干跑记录

REQ-44 要求：图纸签署前必须有一次干跑，记录按图归档，且早于 `confirmation.at`。

| 轮次 | 图纸 | 时间 | 方式 | 结果 |
|---|---|---|---|---|
| 1 | rev1 | 2026-10-22 09:5x | codex 只读图、只说计划 | 报 3 处自相矛盾，改 rev2 |
| 2 | rev2 | 2026-10-22 20:06–20:15 | codex 在隔离副本真实现 T01 | 六步全过、246 测试；报 1 处真缺口，改 rev3 |
| 3 | rev3 | 2026-10-22 20:2x | 三路独立评审 | 17 条，改 rev4/rev5 |
| 4 | rev7 | 2026-10-22 21:0x | 三路独立评审（带定性） | 19 条，改 rev8 + PRD rev3 |
| 5 | rev8 | 2026-10-22 21:2x | 三路独立评审 | 18 条，改 rev9 + PRD rev4 |

原始记录：`dispatch/DRW-0001/T01/`（派工与 worker 回执）、`dispatch/DRW-0001/T01/review*/`（评审原文）。

**本轮（rev9）签署前的干跑结论**：rev8 被三路都判"不能直接派工"，卡点集中在 rotate 顺序、T01/T04 任务顺序、X-02 自相矛盾。rev9 已逐条处置；处置清单见提交 `codist: PRD rev4 + drawing rev9`。

## r3 派工干跑（rev18 → rev19）

T01 rev18 在独立 DSH 会话里真跑了一遍（`dispatch/DRW-0001/T01/r3/README.md`）：C-00…C-07、C-09、C-10、W-02/03/04 全过，**C-08 与 C-11 卡住**。原因不是实现错，是图纸与 PRD 都缺一块：

| 缺口 | 处置 |
|---|---|
| `tests/test_prd_register.py` 只删 `current.jsonl`、保留 `HEAD.json`，在新语义下等于篡改；而它属于 `prd`，T01 手上只有 import_only | PRD rev7 补 REQ-51 的前缀属主规则；rev19 把 `prd` 的属主给 T01，并把夹具改成删整个 `ledger/` |
| 四条读账本的命令把结构损坏漏成 3「内部错误」或 traceback | PRD rev7 新增 REQ-54；rev19 由 T01（prd）、T04（plan）、T06（drawing/milestones）分别补出口，T06 交一条覆盖四条的收据 |
| DSH 会话新建只在 `docs/DSH-BRIDGE.md` 里，没有需求也没有收据 | PRD rev7 新增 REQ-55；rev19 新增 T07，交付物落在主路径 `src/codist/dsh_bridge.py` |

## rev19 三路独立评审（rev19 → rev20）

rev19 签完立刻做了独立评审（codex 一路、一个不知情会话一路；claude 那路本轮无输出）。两路重合的六条，加上各自独有的四条，处置在 rev20：

| 发现（两路重合） | 处置 |
|---|---|
| T04 要改 `plan.py`，但 `plan` 既不在 `architecture.modules` 也没有属主 | rev20 补 `plan` 模块与 `plan#main`，W-08 改成 `EP-04 → plan#main → plan_model#load_events`（新增 W-24） |
| `milestones check` 全程不读账本，"半账本上 check 退出 2"不可达 | rev20 把出口改到 `confirm` 路径，并要求先过读取面再落盘（拒绝时不许留下新的 `plan.milestones.json`） |
| T02 的 D-02/D-03 要改 T01 的 `allowed_roles` 与 `verify` | rev20 把它们改成"消费 T01 的交付 + 自己的收据"，不再改那两个符号 |
| `ledger_codes` 有模块无属主（REQ-43 的模块可达） | rev20 给 T01 加 `ledger_codes#spec` 与 W-23 |
| T05 的测试文件规则写成"精确同名"，与 REQ-51 的前缀规则打架 | rev20 改成"最长模块名前缀"，夹具从 `prd.py` 换成 `drawing.py`（后者仍只在 import_only 里） |
| T07 的失败码缺离线夹具，`C-02` 在本机会先撞 `E_DSH_AUTH` | rev20 加 `--credentials` / `--workspace` 与固定密钥夹具，四类失败各有 CLI 收据 |

另加四条各自的：T01 的 D-01 补"`ledger/` 不存在按零事件返回"（否则重建路径与 D-14 夹具打架）；D-06 与 D-11 的旧格式用例落点统一到 `test_ledger_split`；T05 的 `C-04` 改用 `undeclared.diff`（它原来跑 `drawing check`，那个入口由 T06 创建，违反 REQ-43 的"不许用后置入口"）；T03 补 X-05…X-07，`C-12` 断言事件数不变。

## rev20 复审（rev20 → rev21）

rev20 签完立即复审（codex 一路）。它报的四条全部成立，其中第一条是 rev19 我自己引出来的：

| 发现 | 处置 |
|---|---|
| 越界规则②的"有 wiring 关系"按文件判，T01 因为 W-18/W-19 顺带把 `drawing.py`、`milestones.py` 整文件认领，`import_only` 形同虚设 | rev21 改成按符号判："只有与本任务某条 authority 符号直接相连的边"才算；T05 的 D-01 同步 |
| `recover` 的分支④写"首尾对不上即拒"，把最普通的崩溃（事件已落盘、HEAD 没更新）也拒了 | rev21 改成"落在链的范围外才拒；落在范围内只按链重建"，X-01 补这条断言 |
| W-22 仍要求不读账本的 `milestones check` 报半账本错误 | rev21 改成 `confirm`，并写明 `check` 不能当证据 |
| T02 的 C-02 动作还写着"实现能力登记与 verify 加固"，与"只消费"冲突 | rev21 改成"实现 recover；能力表与 verify 归 T01，这一步只验证已被消费" |


