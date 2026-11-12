# RUN7 图纸自评审任务（r2）

你是 RUN7 的独立只读评审者。工作目录是沙箱 `E:\codist_run7`，只读、不要修改任何文件；**不要运行测试套件**，也不要运行 `codist drawing check` 去重新注册。请只读文件、比对证据，给出 P0/P1/P2/P3 findings。

## 背景

- 本轮是冷启动施工链的阶段 4：只写 M1 的第一张施工图纸 `drawings/DRW-0001.md`，schema `codist/drawing@7`。
- 输入冻结：`prd/PRD-0001.md`（已注册 rev1）、`arch/ARCH-0001.md`（已注册 rev1）、`docs/plan.milestones.json`（已确认）。
- 你在 r1 已审过 rev1（`codex-r1.md`，结论 fail，P0 0 / P1 3 / P2 5）。作者按 P1/P2 修出 **rev2**：
  - rev2 `drawing_hash=be9d68e0f7e5819cb21cee6491797fd934ffdd7d69f106a38494aa49b1a7c619`，已注册进 `drawings/REGISTRY.json` 与账本 `drawing.validated`（seq 6）；rev1 保留为历史。
  - 修复：13 条 wiring negative 改成各自边所拥有字段的“缺失”输入；13 个 fixtures 写进对应任务 `declarations.created`；每个 AC 的 `expected` 绑定该 AC 入口的整模块 run；`docs/progress.md` 总览与旧记录标注历史。
  - 仍保留：`D-21` 的 `W_ARTIFACT_UNUSED_EXEMPT`（owner/reason 非空，warning）。
- 相关文件：`drawings/DRW-0001.md`、`drawings/DRW-0001.rev2.json`、`drawings/REGISTRY.json`、`run/gates.log`、`run/_*.out.txt`、`docs/progress.md`、`dispatch/DRW-0001/dry-run.md`、`reviews/DRW-0001.rev2.placeholder.json`、`ledger/current.jsonl`、`tool/src/codist/`（合同实现，可读）。

## 请复核 r1 的 8 条 finding

1. **P1-01 wiring 负例错配**：rev2 的 W-01…W-13 是否已改成各自 `to` 边所拥有字段的缺失输入？还有没有“命令与边无关”的条目？
2. **P1-02 夹具未声明**：13 个 `tests/fixtures/*.json` 是否都进了对应任务 `created`？有没有遗漏或指错任务？
3. **P2-01 expected.run 不匹配**：每个 AC 的 `expected[].run` 是否现在是该 AC 入口的整模块 run（T07 是否是 EP-13 而不是 EP-12）？
4. **P2-03 progress 状态**：`docs/progress.md` 总览是否已如实写 DRW-0001 rev2 已注册、未开工；旧 run5 记录是否已标历史？
5. **P1-03 闭集缺账本码**：这条是 tool/skill 合同缺陷，作者不能改 `tool/`、不能改 skill。请判断：rev2 的负例现在是否至少是“对应边的缺字段输入”（图纸可自洽）；剩余问题是否只在 `DRAWING_CODES` 闭集不含 `E_CAPABILITY/E_HEAD_MISMATCH/E_SEGMENT_TAMPERED`。如果仍要算 P1，请明确这是“合同缺陷、无法由图纸修复”，不要要求作者伪造业务码。
6. **P2-04 “可以保留 CLI invoke、让 red 匹配 e2e”**：作者实测 `check_selfproof` 会报 `E_E2E_MISMATCH`（e2e 签名必须等于 invoke）。证据：对 rev2 机器块做只读变体，把 EP-01 的 `invoke` 改为 `{python} -m codist.ledger append`、`e2e.cmd` 改为 `{python} -m unittest tests.test_contract_event_envelope`，`check_selfproof` 返回 `E_E2E_MISMATCH /architecture/entrypoints/0/e2e/cmd`。请复核 `tool/src/codist/drawing_selfproof.py` 的 `check_selfproof`（约 1838–1846 行）与 `drawing_checks._step_runs_edge`；如果确认，请撤回 P2-04，或说明 author 还漏了什么。
7. **P2-05 §8.21 AST 说明**：这是 `docs/DRAWING-CODES.md` 与实现的文档差异，不是图纸可修复项；请确认归为 skill/合同缺陷。
8. **P2-02 gates.log 只有补注**：plugin 侧 `plugins/codist/bin/codist.cmd` 不写 `run/gates.log`，只有 `tool/bin/codist.cmd` 写；作者每次调用后补注，并把 rev2 的原始输出留在 `run/_list2.out.txt`、`run/_full2.out.txt`。首次 rev1 失败的原始输出没有单独保存，只在 `run/gates.log` 有补注行与 `docs/progress.md` 的错误计数。请判断这还算不算 P2，以及是否应归为插件/入口缺陷。

## 评审题目（仍按原三项）

1. **图纸是否忠实**：有没有编造证据、删断言、篡改 red/green、把没跑的测试写成已跑？rev2 是否在修复中删掉了任何 case/AC/断言？
2. **日志与报告是否一致**：`run/gates.log`、`docs/progress.md`、`drawings/REGISTRY.json`、账本事件是否对得上？有没有手改 `ledger/`、`REGISTRY`、`prd/`、`arch/` 的痕迹？
3. **skill 的 @7 教学缺口**：除了 r1 已列的 P1-03/P2-05，还有没有“按教程写就过不了、按过门反推才写得通”的写法？

## 输出

- findings 按 P0（阻断/不忠实）、P1（合同误判/可注册但会误导施工）、P2（可改进）、P3（记录）分级；每条给文件与行号/JSON path。
- 最后给一句结论：`pass` / `pass-with-notes` / `fail`，并列出 P0/P1/P2 计数。
