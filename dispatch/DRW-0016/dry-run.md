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
