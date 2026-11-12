STATUS: done

# DRW-0016 rev3 报告

- **注册**：rev3 已注册，`drawing.validated` seq **231**，`reason=repair`，
  `drawing_hash=32c4859231b8cef36dd0f9d5b84ca9a0a5a426afcd4c177589b0b623546d3447`（前 8 位 `32c48592`）。
  scope（22 REQ / 22 AC）、12 个任务与 milestone M6 未动；证据见 `receipt.md` §6 与 `scope-vs-rev2.txt`。
- **P1 已修**：共享门统一到 `review_checks#gates`；补了三条消费者独立边
  `dispatch#once`、`prd_registration#write_confirmation`、`closure#run_cases → review_checks#gates`，
  CLI 面保留 `EP-08 → review#gates → review_checks#gates`；新增 `dispatch` 模块与 API 入口 `EP-09`
  （不伪造派工 CLI）。T12 交付物落到 D-07…D-10 的模块符号；C-06 改为直接调
  `dispatch.once` / `write_confirmation` / `run_cases`。
- **P3 已修**：正文 AC-140/c8 改为“已有真实测试、不是待补”；T01 的 C-01/C-04 从 c1…c7 改为 c1…c8。
- **绑定**：dry-run 写 `rev3` + `32c48592`；占位 `reviews/DRW-0016.rev3.placeholder.json`
  的 hash 与当前 `drawing_hash` 相同，`created_by=supervisor`。
- **验证**：`check drawings/DRW-0016.md` pass；`check drawings/DRW-0016.rev3.md --stage list` pass；
  `impact status` 退出 0（授权仍有效）。全量测试 **2530 条 0 失败（OK，289.408s）**，见 `receipt.md` §1 #14 / `full-suite.log`。
- **未证明 / 残留**：① `amend` CLI 无 `--now`，本轮注册用同一 `amend_file` 入口注入时钟（已披露）；
  ② AC-132/c5 的 PRD 文本债（上游 P2）仍开，等 PRD rev31；③ T07–T12 的测试与 red 探针尚未创建；
  ④ wiring negative 的码只做了静态绑定；⑤ P1 新增 `dispatch` 使派生影响面记录必须按“只加宽不缩”补一项，
  本轮只改 `arch/impacts/...r2.json` 的 `affected.modules`（一行，未改 ARCH 正文/等级/授权），见 receipt §7.7。
- **自评审**：`codex-r1.md` 只读一轮（不跑测试套件）：P0/P1 无、P3 已关闭；唯一 P2 是上游
  AC-132/c5（本轮写权外），未跑 r2，原文与结论见 `codex-r1.md`。
