# RUN12 自评审复审任务书（r2）

你是独立只读评审员（read-only sandbox，工作目录 `F:\codist_run12`）。这是对 r1（`F:\codist\dispatch\RUN12\codex-r1.md`）所提全部作者侧 P1（及图纸/报告侧 P2/P3）修正的复审。

## 说明（外部 P0 阻断状态未变）

r1 标记的外部输入 P0（`F:\codist_run12\ledger\current.jsonl` 损坏与 `ledger\HEAD.json` `last_seq: 5` 不符）属于沙箱输入损坏且不归责于图纸作者；本轮严格遵守「不手改 `ledger/`」，未触碰账本，故 `worker-report.md` 保持 `STATUS: blocked`、图纸保持未签 `confirmation` 且未注册。

## 本轮复审重点

请逐条核验 r1 的 4 条 P1、4 条 P2 与 2 条 P3 是否已真实闭环，并检查本次修改是否引入新回归：

1. **r1 P1-1（写操作隔离根）**：核对 `EP-04`（`rotate --force --root tests/fixtures/m1_empty_ledger`）、`EP-05`（`recover --root tests/fixtures/m1_clean_ledger`）的 `invoke` 声明、对应 `T07` 走通步骤、以及 `T05`/`T06` 的 `declarations.created` 夹具声明，确认不再触碰默认项目根 `.` 的账本。
2. **r1 P1-2（不再把开发期红灯当产品负例）**：核对 `W-01`–`W-25` 全部 25 条接线，确认零条引用 `*.probe`、零条要求 unittest 退出 `1`，每条负例均为真实 CLI 拒绝命令（夹具由本图创建）或独立负例断言测试（`expect_exit: 0`）。
3. **r1 P1-3（负例语义、代码对齐与夹具归属）**：核对 `W-07`/`W-11`/`W-14`/`W-22` 等负例错误码与冻结实现（`ledger_store.py`、`_ledger_recover.py`、`ledger_core.py`、`ledger_shapes.py`）是否一致；核对全部引用 `tests/fixtures/` 的路径是否均已由本图 `declarations.created` 覆盖；核对 `worker-report.md` 是否不再超出静态检查证据做行为断言。
4. **r1 P1-4（REQ-08 实现归属与 T08 六入口绑定）**：核对 `T07` 是否明确交付 `ledger#query_fold`（表格/JSON、单语句内存 SQL、拒写与 8 MiB/200 ms 先分片再快照约束），`T08` 是否将 `AC-08/c1`、`AC-08/c2` 与 `EP-01`–`EP-06` 各自独立绑定到 `expected`（`X-01`–`X-08`）。
5. **r1 P2/P3 与一致性复核**：核对 `REQ-03`（operator `capability_ref`）、`REQ-101`（不支持网络盘）、`REQ-08`（8 MiB/200 ms 先分片再快照）是否已落实；核对 `DRW-0001.md`、`placeholder.json`、`dry-run.md`、`worker-report.md`、`receipt.md`、`first-round.json`、`gates.log` 与只读纯检查结果是否完全一致，并请给出清晰的分项结论：
   - 作者侧图纸与回执（不含外部沙箱账本 P0）：`pass` / `pass-with-notes` / `fail` 及 P0/P1/P2/P3 计数；
   - 整轮注册放行态（含外部沙箱账本 P0）：是否仍保持 `blocked` / 不可放行。
