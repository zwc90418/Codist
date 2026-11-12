# RUN7 图纸自评审任务（r1）

你是 RUN7 的独立只读评审者。工作目录是沙箱 `E:\codist_run7`，只读、不要修改任何文件；**不要运行测试套件**（会挂死），也不要运行 `codist drawing check` 去“重新注册”。请只读文件、比对证据，给出 P0/P1/P2/P3 findings。

## 背景

- 本轮是冷启动施工链的阶段 4：只写 M1 的第一张施工图纸 `drawings/DRW-0001.md`，schema `codist/drawing@7`。
- 输入已冻结：`prd/PRD-0001.md`（已注册 rev1）、`arch/ARCH-0001.md`（已注册 rev1）、`docs/plan.milestones.json`（已确认）。
- 图纸已通过 `codist drawing check --stage list` 与 `full`，并注册进 `drawings/REGISTRY.json` 与账本 `drawing.validated`（seq 5）。注册不执行证据命令。
- 相关文件：`drawings/DRW-0001.md`、`drawings/DRW-0001.rev1.json`、`drawings/REGISTRY.json`、`run/gates.log`、`docs/progress.md`、`dispatch/DRW-0001/dry-run.md`、`reviews/DRW-0001.rev1.placeholder.json`、`ledger/current.jsonl`、`tool/src/codist/`（合同实现，可读）。
- 作者自述：没有写 `src/`/`tests/` 实现，没有执行任何证据命令；red 是施工时的计划收据，26 个 case 是未来收口判据。

## 评审题目（逐条回答，给证据）

1. **图纸是否忠实**：有没有编造证据、删断言、篡改 red/green、把没跑的测试写成已跑？请抽查步骤的 `intent` / `expect` / `run`、`done_when`、`expected` 与 `dispatch/DRW-0001/dry-run.md` 的自述是否一致。特别看 red 步骤的 `expect_exit=1` 与 `AssertionError` 是否被写成“已执行”。
2. **日志与报告是否一致**：`run/gates.log` 里的调用/退出码/错误码，是否与 `drawings/DRW-0001.md`、`docs/progress.md`、`drawings/REGISTRY.json`、账本事件对得上？有没有手改 `ledger/`、`drawings/REGISTRY.json`、`prd/`、`arch/` 的痕迹？
3. **skill 的 @7 教学缺口**：`plugins/codist/skills/codist-flow/SKILL.md` 与 `docs/DRAWING-CODES.md` §8.21/§8.22 是否漏掉了必须知道的判据？重点核对：
   - red 步骤怎么点名测试（必须是 unittest/tests 探针、必须点名真实调用边、必须写断言 token）；
   - wiring 负例怎么绑 `error_code`（闭集是 `DRAWING_CODES`，里面有没有账本业务码）；
   - AC case 怎么被步骤认领（`AC-xx/cN` 形态、red 整类点名 vs green 逐 case）。
   这类问题属于 skill/合同缺陷，写进报告，不要改 skill。

## 额外要求

- findings 按 P0（阻断/不忠实）、P1（合同误判/可注册但会误导施工）、P2（可改进）、P3（记录）分级；每条给文件与行号/JSON path。
- 如果认为某条判据让一张诚实图无法表达，请点名是哪条判据、卡在哪一步、缺什么。
- 最后给一句结论：`pass` / `pass-with-notes` / `fail`，并列出 P0/P1/P2 计数。
