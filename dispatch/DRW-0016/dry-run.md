# DRW-0016 干跑记录（rev2，@7 迁移 + REQ-127…139）

本记录绑定 **rev2** 与 `drawing_hash` 前 8 位 **`7eae9716`**（全值 `7eae97166b601a0bb06b485320b0758ae135763dfe31abc24d1c56895b6a5ea9`）。
干跑是注册前的静态自检：解析机器块、跑 `--stage list`、逐项核对 scope / pin / 认领与 @7 形式判据；
它不执行任何 case，也不把施工前应红的测试当通过。

## 干跑口径

1. `py -m codist.drawing check drawings/DRW-0016.rev2.md --stage list` 必须 pass（本记录写完后复跑）。
2. pin 只取注册事实：PRD-0001 rev30（`c2b9b9bb…`）与 ARCH-0001 rev16（`68dbb623…`）。
3. 22 条 AC 各由唯一任务整条认领；每个 `cases[].id` 在本任务某步 `expect` 里以 `AC-xxx/cN` 点名。
4. red 步必须是 `-m unittest` 真测试；wiring `negative` 必须带 `DRAWING_CODES` 闭集里的 `error_code`。
5. 交付物按 `infrastructure{owner,reason}` 登记；新增 `tests/` 路径由 `created` 覆盖。
6. 不执行写操作；注册由 `check --stage full` 与 `amend --reason scope` 完成。

## 缺口与处置

1. 新评审命令 `codist.review` 尚未实现，EP-08 目前没有可执行文件。
2. T07–T12 的 red 探针与 `tests/test_m6_review.py` 尚未创建，施工轮前应保持失败。
3. AC-132/c5 的测试方法（`test_c5_pass_with_notes_registrable`）在工作树里还没有，T02 施工轮补齐。
4. 评审占位已用 `codist.review_placeholder.make_placeholder` 生成，绑定 rev2 与当前 hash。
5. T06 的 traces 借用 REQ-110 / AC-134，仅作基础设施复跑前提，不构成第二认领。

| 编号 | 处置 |
|---|---|
| 1 | 由 T07 交付 `src/codist/review.py` 与 EP-08；本图只声明入口与能力表 |
| 2 | 由 T07–T12 的 `created` 覆盖，施工轮创建后逐组转绿；本图不预跑 |
| 3 | 由 T02 的 D-04 补齐；本图在 AC-132/c5 的 expect 里已点名，执行留给收口 |
| 4 | 已生成 `reviews/DRW-0016.rev2.placeholder.json`，artifact.hash 与当前 drawing_hash 相同 |
| 5 | 保留 rev1 的既有合同；T03 仍是 AC-134 的唯一整条认领人，T06 只回指复跑前提 |

## 结果

- `--stage list`：见 `dispatch/DRW-0016/rev2/receipt.md` 的逐条命令与退出码。
- 未执行任何 case；red 探针保持失败是预期，不是缺口。
