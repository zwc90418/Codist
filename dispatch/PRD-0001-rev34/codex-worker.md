PRD 已更新到 rev34。REQ-77 的第二判据要求两条 REQ 的 `source_refs` 锚点集合相同，且都只指向同一个仅由这两条 REQ 引用的非空 AC 集合。逐字节核对确认，其余 151 条 REQ 和全部 178 条 AC 保持原样。[PRD-0001.md](F:/codist/prd/PRD-0001.md:1044)

签名保留 `by=operator`，授权引用按现有 PRD schema 写入 `authorization`。来源覆盖、主张检查、现有查重测试和操作员签名测试均通过。`prd check` 退出 `2`，因为基线仍锁定 rev33，117 条存量验收问题因此恢复为阻断。两版应用基线前的诊断逐项一致。

完整 diff、命令退出码及 `digest` / `prd_hash` 复算结果见 [report.md](F:/codist/dispatch/PRD-0001-rev34/report.md:1)。