# RUN12 自评审复审任务书（r3）

你是独立只读评审员（read-only sandbox，工作目录 `F:\codist_run12`）。这是对 r2（`F:\codist\dispatch\RUN12\codex-r2.md`）剩余 2 条作者侧 P1 与 1 条 P2 修正的复审。

## 外部 P0 说明

外部沙箱账本损坏 P0（`F:\codist_run12\ledger\current.jsonl` 3,621 字节/4 行、首行 BOM、第 2/3 行断引号、与 `HEAD.json` `last_seq: 5` 不符）未动；图纸保持未签 `confirmation`、未注册，`worker-report.md` 保持 `STATUS: blocked`。

## 本轮复审重点

请逐条核验 r2 的 2 条 P1 与 1 条 P2 是否完全闭环，并复算哈希与纯检查确认无回归：

1. **r2 P1-1（按被测函数真实返回层对齐负例）**：
   - `W-22`（`ledger_core#payload_report` → `ledger_shapes#violations`）：确认经 `payload_report` 抛出 `EnvelopeError(code="E_LEDGER_SCHEMA")`，不再写成 `E_SEGMENT_TAMPERED`；
   - `W-12`（`ledger#main` → `ledger_core#envelope_report`）与 `W-13`（`ledger#main` → `ledger_core#payload_report`）：确认 4 KiB 归 `envelope_report`（`E_PAYLOAD_TOO_LARGE`），第二事件时钟（`AC-106/c2`）归 M1 扩展后的 `payload_report`（`E_LEDGER_SCHEMA`），且 `T02` `D-01` 已明确声明该职责划分；
   - `W-18`（`ledger_store#Ledger` → `arch_cas#compare_head`）、`W-19`（`ledger_store#Ledger` → `arch_cas#guard_append`）、`W-25`（`ledger_core#allowed_roles` → `ledger_codes#spec`）：确认已点名外层调用与映射边界（`Ledger.append` 将 `CasConflict`→`E_HEAD_MISMATCH`、`PermissionError`→`E_CAPABILITY`、空角色集→`E_CAPABILITY`，且在 `T05` `D-01` 明示该映射），不再在测试中私自翻译底层异常。
2. **r2 P1-2（`EP-06` 公开 SQL/格式输入通道并经 CLI 测试拒写）**：
   - 确认 `EP-06` 的 `invoke` 已公开 `--format table|json` 与 `--sql SELECT_SQL`；
   - 确认 `T07` `D-01`/`D-02` 与 `C-07-04` 明确要求在 `ledger#main` 的 `query` 子命令接入 `--format`/`--sql` 并转交 `ledger#query_fold`；
   - 确认 `W-14` 与 `T08`（`C-08-01`–`C-08-03`）均经公开入口 `codist.ledger query --format/--sql` 验证只读查询与拒写 `UPDATE`/`ALTER`/多语句/持久库写入（退出 2、stderr 首行 `E_CAPABILITY`、零副作用）。
3. **r2 P2-1（报告负例表述精确化）**：
   - 确认 `F:\codist\dispatch\RUN12\worker-report.md` 已明确分开统计「4 条直接 CLI 拒绝命令（含无夹具的 `W-06`）」与「21 条独立负例测试声明」，并明确区分「目标事件未写入（零副作用）」与「REQ-03 越权拒绝（`W-17`/`W-19`/`W-25`）允许留下拒绝证据」。
4. **一致性和现态复核**：核对现稿哈希 `13ed6887a13cbed18ff95264eab739ec7aba3ee6fdc34d57a1d5ff80ff2bf199` 在 `DRW-0001.md`、`placeholder.json`、`dry-run.md`、`worker-report.md`、`receipt.md` 的一致性与纯检查结果，并给出分项结论（作者侧图纸与回执结论及 P0/P1/P2/P3 计数；整轮注册放行态结论）。
