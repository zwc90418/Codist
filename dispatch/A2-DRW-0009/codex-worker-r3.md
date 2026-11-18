A2-R1-01 / A2-R1-02 已修复，[报告](/F:/codist/dispatch/A2-DRW-0009/report.md:1) 已更新为 `STATUS: done`。旧签字稿已原样归档，工作稿已移除 `confirmation`，待你重签。

- 生成器按 AC 派生交付物并记录无法推导的缺口。定向测试直接断言原始 stdout 中 `tests/test_scaffold_gate.py` 回指 AC-86；临时根注册正例使用生成的交付物。
- 图纸已写明：临时根恰好新增一条与候选匹配的 `drawing.validated`；缺依赖时报 `E_ENTRY_UNREACHABLE`，且无注册写入。验收语义未变。
- 6 项定向测试通过；C-01 / C-02 / W-01 / W-02 退出码为 `0 / 0 / 2 / 0`；list 退出 `2`，唯一发现为 `E_PLACEHOLDER_MISSING`。证据已重采，rev1/rev2 字节不变。
- 新 `drawing_hash`：`4324391cdfbf59b8df9674e7f8871ad2b926884f3e8e2a0e784bba7a57f62bf6`
- Markdown：`9201` 字节；SHA-256：`d55c6c9bdab732c870cb8e72810e2912f7cf7d67512c2da5374a0242faf9b3e6`

未签字、未注册仓库图纸、未操作 Git、未跑全量测试、未发起评审。