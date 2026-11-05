P0=0 / P1=0 / P2=1

- **P1-1 已修复**：[冻结门](/F:/codist/src/codist/drawing.py:1073)已消费真实派工契约。纯内存调用真实 `parse_spec/request/end`，输出进入 `revision_delta` 后，修改已派工任务的 `expected`、traces 均报 `E_REVISION_DROPS_ACCEPTED`；未派工任务两项均放行；旧 `task_id` 兼容。接缝测试确实调用真实 producer，未发现用伪造预期自证。
- **P1-2 已修复**：[AC-61](/F:/codist/dispatch/M3/B6/AC-61.md:8)实测一致：pending/completed 直接 accepted 均无出口，reviewing 可进入 accepted；baseline 缺 `must_not` 报 `E_BASELINE_MUST_NOT`，补齐后无 findings。[人工记录](/F:/codist/dispatch/M1/manual.jsonl:12)为 verified，evidence 正确；未依赖历史投影免检。
- **P2-1 尚未完全修复**：[TODO](/F:/codist/docs/TODO.md:15)已登记 B3 四档债务及 owner/M4 到期，但缺明确验收方式；[交接缺口段](/F:/codist/docs/HANDOFF_TWO_MACHINES.md:18)和 [B6 缺口清单](/F:/codist/dispatch/M3/B6/report.md:52)仍漏该项。需同步并补验收判据。
- **P2-2 已修复**：旧摘要已标历史；M3 状态、seq164/165、实际 16 条相对预算 15 条的 **+1** 与账本一致。

只读检查：`ledger verify --full`、`prd_revision scan`、三图 audit 全部退出 **0**；M3 投影与 seq165 payload 一致，重算 evidence/content 摘要匹配。63 项定向只读测试通过；未运行落盘接缝测试、完整套件或禁用命令，工作树状态未变。

未发现未处置 P0/P1