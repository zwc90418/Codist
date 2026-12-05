**完成情况**

- 完成三处读盘迁移，新增 `sources_inputs`。
- `drawing_relations` 使用 `drawing_inputs.read_repo_drawing` 和 `dry_run_input`，见 `src/codist/drawing_inputs.py:24`、`src/codist/drawing_relations.py:387`。
- `sources_model` 使用排序后的项目、文档和 coverage 输入，保留缺失、`null`、坏 JSON 的原有语义，见 `src/codist/sources_inputs.py:16`、`src/codist/sources_model.py:89`。
- `drawing_arch_pin` 使用 `arch_snapshot.read_working_block` 和原始字节读取，CRLF 字节保真，见 `src/codist/arch_snapshot.py:288`、`src/codist/drawing_readers.py:138`。

**验证**

- 迁移前定向测试通过 108 项，见 `dispatch/C10-B1/run/01-baseline.out`。
- 迁移后回归测试通过 114 项，见 `dispatch/C10-B1/run/03-regression.out`。
- `DRW-0005` relations 与一个真实 coverage verdict 前后输出逐字一致，见 `dispatch/C10-B1/run/05-real-post.out`、`dispatch/C10-B1/run/06-real-pre-fixed.out`。
- ARCH 检查出现预期的 3 条 `E_ARCH_MODULE_UNMAPPED`，见 `dispatch/C10-B1/run/08-arch-check.out`。
- `git diff --check` 通过，未创建提交，也未修改 ARCH、PRD、ledger、drawings、reviews 或 docs。

**交付**

- 回执见 `dispatch/C10-B1/report.md`。
- 自评审见 `dispatch/C10-B1/review-task-r1.md`。
- 当前状态为 `blocked`，原因是任务禁止嵌套 `codex exec`，外部督导复审需由上层会话发起，记录在 `dispatch/C10-B1/blocked.md`。
- 工作区原有的 C10-A1 未提交改动已保留。