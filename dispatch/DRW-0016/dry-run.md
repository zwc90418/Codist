# DRW-0016 干跑记录（rev3，@7 repair：T12 四个消费面）

本记录绑定 **rev3** 与 `drawing_hash` 前 8 位 **`32c48592`**（全值 `32c4859231b8cef36dd0f9d5b84ca9a0a5a426afcd4c177589b0b623546d3447`）。
干跑是注册前的静态自检：解析机器块、跑 `--stage list`、逐项核对 scope / pin / 认领与 @7 形式判据；
它不执行任何 case，也不把施工前应红的测试当通过。

## 干跑口径

1. `py -m codist.drawing check drawings/DRW-0016.rev3.md --stage list` 必须 pass（本记录写完后复跑）。
2. pin 只取注册事实：PRD-0001 rev30（`c2b9b9bb…`）与 ARCH-0001 rev16（`68dbb623…`）。
3. 22 条 AC 各由唯一任务整条认领；每个 `cases[].id` 在本任务某步 `expect` 里以 `AC-xxx/cN` 点名。
4. red 步必须是 `-m unittest` 真测试；wiring `negative` 必须带 `DRAWING_CODES` 闭集里的 `error_code`。
5. 交付物按 `infrastructure{owner,reason}` 登记；新增 `tests/` 路径由 `created` 覆盖。
6. 不执行写操作；注册由 `amend --reason repair --of 2` 完成（本轮用同一 `amend_file` 入口注入
   `drawing check --now` 同款时钟，绕开 amend CLI 缺 `--now` 的工具缺陷；授权本身仍由 `active_grants` 校验）。

## 缺口与处置

1. T12 只有 `EP-08 → review#gates`，dispatch/registration/closure 没有各自可解析的消费边。
2. `dispatch` 的真实入口是 API `dispatch.once()`，没有 CLI；不能为它伪造一条派工命令。
3. `C-06` 的 `expect` 仍写 `review_model#gates`，与 D-01/D-07 的 service 共享门不一致。
4. 正文第 79 行把已存在的 AC-140/c8 写成待补，第 1087/1123 行仍写 c1…c7。
5. AC-132/c5 的 PRD criterion 与命令名冲突，属上游 PRD rev30 文本债。

| 编号 | 处置 |
|---|---|
| 1 | 已处置：W-31 改为 `dispatch#once → review_checks#gates`，W-32/W-33 改为 `closure#run_cases` / `prd_registration#write_confirmation → review_checks#gates`，W-26 保留 `EP-08 → review#gates`，W-35 补 `review#gates → review_checks#gates`；每条边都有 e2e + 带码 negative。 |
| 2 | 已处置：新增 `dispatch` 模块与 `EP-09`（kind=api，invoke/e2e 都是 T12 直接调 `once` 的消费者测试）；W-34 把 API 入口接到 `dispatch#once`，不伪造 CLI。 |
| 3 | 已处置：`C-06` 的 do/expect/action 改成直接调 `dispatch.once`、`prd_registration.write_confirmation`、`closure.run_cases`，并明确共享门是 `review_checks#gates`；D-07…D-10 落到具体模块与符号。 |
| 4 | 已处置：正文改为 AC-140/c8 已有真实测试（T01 点名），T01 的 C-01/C-04 改为 c1…c8；机器块里已注册的 scope/AC 认领未动。 |
| 5 | 已登记：本轮不改 `prd/`；在 `dispatch/DRW-0016/rev3/receipt.md` 的未证明事项保留，等 PRD rev31 处置。 |

## 结果

- `--stage list`：见 `dispatch/DRW-0016/rev3/receipt.md` 的逐条命令与退出码。
- 未执行任何 case；red 探针保持失败是预期，不是缺口。

## rev4 干跑（2026-11-12）

绑定 **rev4** 与 `drawing_hash` 前 8 位 **`17433b5f`**（全值 `17433b5f00a88fb1d331c3b0abe482ce83f82ee2aad081f5de5e41e74238423c`）。
干跑报告：[dispatch/DRW-0016/rev4-dryrun/report.md](dispatch/DRW-0016/rev4-dryrun/report.md)
（注册前完成，REQ-44）。本节逐条给「采纳 / 不采纳 + 理由」。

| # | 报告要点 | 结论 | 理由 |
|---|---|---|---|
| 1 | 图级与 12 个任务的 pin 仍是 rev30/rev16（报告 §4.1 #1/#2） | 采纳 | 全部换 rev31 / rev17，`check_traces` 要求逐字段相等，漏一处即拒 |
| 2 | 12 个 `prerequisite` 仍是 `prd_registered(PRD-0001,30)`（#3） | 采纳 | 前提与 pin 两处事实必须一致，统一到 31 |
| 3 | C-05 会触发两条 `E_CREATED_COVERAGE`（§3.2、风险 P1） | 采纳 | T01 加 D-08 `tests/test_m5b_checks.py` + `infrastructure.owner=T01`；不用 `created`，文件是既有的 |
| 4 | T02 只把 `expect` 改到 c1…c6 会 false-green（§3.3、风险 P1） | 采纳判据、测试留施工轮 | action/do/expect/X-01/fail/D-04 全部对齐 c1…c6，并点名两个新方法；本图不写 `tests/` |
| 5 | C-01 自指，M6 收口永远缺一条证据（风险 P0） | 采纳诊断，不采纳包装方案 | 合同判定**直接删步**：`_is_closure_run` 按命令身份跳过，`-m unittest` 包装只是把自指藏进子进程，还把 M5C 历史收口绑成 M6 证据；沙箱夹具超出本图认领。AC-140 证据由 C-04（`CasesExecution` c1…c8）与历史收口收据（M5C seq229）承担 |
| 6 | EP-03 与 W-07/W-08 的 `closure check --milestone M6` 残余自指（风险 P3） | 部分采纳 | EP-03 的 invoke 与 e2e 都改为 `tests.test_audit_fixes.CasesExecution`：删掉 C-01 后 `E_WIRING_UNWALKED` 要求有步骤走到 invoke，而把 `closure check` 写回步骤违反自指禁令；`E_E2E_MISMATCH` 又要求 invoke/e2e 同签名。`closure check` 只留在 W-07 负例与正文说明，明确不作为 M6 收口证据 |
| 7 | T07 / T08 的文字比 rev31 弱/强（风险 P3） | 采纳 | T07 补 REQ-127 主体边界；T08 的「逐字节可复现」限定到「同一输入快照下报告本身的校验与序列化」 |
| 8 | 12 条横切 AC 没有去向（风险 P2） | 采纳 | §5 写明由 DRW-0019 承接，owner=supervisor、到期=M6 收口前，本图不认领 |
| 9 | T01 的 C-01 若保留要补 expected X-04（§3.3） | 不采纳 | C-01 已整步删除，没有可绑的 run；本轮按合同只加 X-03（C-05） |
| 10 | `docs/MILESTONES.draft.md` 的旧计数（§4.1 #17） | 不采纳 | 不在本轮写权（`docs/MILESTONES.draft.md` 禁写），且不是 DRW-0016 的签名阻塞；记在 rev4 收据的残留 |
| 11 | 方法级 AST 不会拦住不存在的 `ManualPolicy`（§3.2） | 采纳为已知边界 | `drawing check` 只认文件级覆盖；类是否存在靠 unittest 运行与 M6 逐 case 收口。§5 已写明；注册收据与施工轮的逐 case 收据随后据实记录 |
